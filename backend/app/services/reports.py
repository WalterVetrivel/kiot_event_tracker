"""Reports: every event that meets a set of conditions, with where each answer came from."""

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Engine, exists, func, or_, select, update
from sqlalchemy.orm import Session, selectinload

from app.dates import in_words, today
from app.errors import ApiError
from app.models import (
    Category,
    Club,
    Department,
    Document,
    DocumentPage,
    Event,
    Report,
    ResourcePerson,
    User,
    event_clubs,
    missing_documents,
    utc_now,
)
from app.services import events as rules
from app.services import search

PASSAGES_PER_EVENT = 4
SOURCES = ("report", "profile", "circular", "other", "attendance")


class Conditions(BaseModel):
    """An empty list or None means that anything is accepted."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    first: date | None = Field(default=None, alias="from")
    last: date | None = Field(default=None, alias="to")
    when: Literal["past", "upcoming"] | None = None
    department_ids: list[int] = Field(default=[], max_length=50)
    club_ids: list[int] = Field(default=[], max_length=50)
    category_ids: list[int] = Field(default=[], max_length=50)
    faculty_ids: list[int] = Field(default=[], max_length=50)
    resource_person_type: Literal["industry", "academic", "government", "other"] | None = None
    missing: Literal["any", "circular", "profile", "attendance", "report"] | None = None
    text_condition: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def tidy(self) -> "Conditions":
        if self.first and self.last and self.last < self.first:
            raise ValueError("The last date must be on or after the first date.")
        self.text_condition = (self.text_condition or "").strip() or None
        return self

    def saved(self) -> dict[str, Any]:
        return self.model_dump(mode="json", by_alias=True)


class Source(BaseModel):
    document_id: int
    document: str
    page: int
    quote: str | None = None


class SpeakerRow(BaseModel):
    name: str
    designation: str | None
    organisation: str | None
    type: str
    source: Source | None


class Row(BaseModel):
    event_id: int
    title: str
    start_date: date
    end_date: date
    department: str
    departments: list[str]
    people: list[SpeakerRow]
    missing: list[str]
    source: Source | None


class NotChecked(BaseModel):
    event_id: int
    title: str
    start_date: date
    reason: Literal[
        "no_profile", "not_confirmed", "no_files", "not_quoted", "ai_limit", "ai_failed"
    ]


class Result(BaseModel):
    checked: int = 0
    total: int = 0
    rows: list[Row] = []
    not_checked: list[NotChecked] = []
    error: str | None = None


# Matching. No model is involved, so no event can be skipped.


def matching(person: User, wanted: Conditions, any_speaker: bool = False):
    """Approved events that meet the conditions. File text is checked separately."""
    query = select(Event).where(rules.visible_to(person), Event.state == "approved")
    if wanted.first:
        query = query.where(Event.start_date >= wanted.first)
    if wanted.last:
        query = query.where(Event.start_date <= wanted.last)
    if wanted.when == "past":
        query = query.where(Event.end_date < today())
    elif wanted.when == "upcoming":
        query = query.where(Event.end_date >= today())
    if wanted.department_ids:
        query = query.where(or_(*map(rules.joins_department, wanted.department_ids)))
    if wanted.club_ids:
        query = query.where(
            exists().where(
                event_clubs.c.event_id == Event.id, event_clubs.c.club_id.in_(wanted.club_ids)
            )
        )
    if wanted.category_ids:
        query = query.where(Event.category_id.in_(wanted.category_ids))
    if wanted.faculty_ids:
        query = query.where(or_(*map(rules.on_team, wanted.faculty_ids)))
    if wanted.missing:
        lacks = exists().where(missing_documents.c.event_id == Event.id)
        if wanted.missing != "any":
            lacks = lacks.where(missing_documents.c.type == wanted.missing)
        query = query.where(lacks)
    if wanted.resource_person_type and not any_speaker:
        query = query.where(confirmed_speaker(wanted.resource_person_type))
    return query.order_by(Event.start_date, Event.id)


def confirmed_speaker(kind: str | None = None):
    found = exists().where(
        ResourcePerson.event_id == Event.id, ResourcePerson.confirmed_by.is_not(None)
    )
    return found.where(ResourcePerson.type == kind) if kind else found


def count_events(db: Session, person: User, wanted: Conditions) -> int:
    return db.scalar(select(func.count()).select_from(matching(person, wanted).subquery())) or 0


def without_speaker_details(db: Session, person: User, wanted: Conditions) -> list[NotChecked]:
    """Past events that should have a profile but have no confirmed person, so nobody knows
    whether they belong in the report."""
    query = (
        matching(person, wanted, any_speaker=True)
        .outerjoin(Event.category)
        .where(Event.end_date < today(), ~confirmed_speaker())
        .where(or_(Event.category_id.is_(None), Category.needs_resource_person))
        .options(selectinload(Event.documents), selectinload(Event.resource_persons))
    )
    return [
        not_checked(
            event,
            "not_confirmed"
            if event.resource_persons or any(d.type == "profile" for d in event.documents)
            else "no_profile",
        )
        for event in db.scalars(query)
    ]


def not_checked(event: Event, reason: str) -> NotChecked:
    return NotChecked(
        event_id=event.id, title=event.title, start_date=event.start_date, reason=reason
    )


def describe_row(db: Session, event: Event, missing: set[str], wanted: Conditions) -> Row:
    people = [
        person
        for person in event.resource_persons
        if person.confirmed_by
        and (not wanted.resource_person_type or person.type == wanted.resource_person_type)
    ]
    files = {document.id: document for document in event.documents}
    main = min(event.documents, key=lambda d: SOURCES.index(d.type), default=None)
    return Row(
        event_id=event.id,
        title=event.title,
        start_date=event.start_date,
        end_date=event.end_date,
        department=event.host_department.code,
        departments=[department.code for department in event.departments],
        people=[
            SpeakerRow(
                name=person.name,
                designation=person.designation,
                organisation=person.organisation,
                type=person.type,
                source=name_source(db, files.get(person.document_id), person.name),
            )
            for person in people
        ],
        missing=[kind for kind in SOURCES if kind in missing],
        source=Source(document_id=main.id, document=main.original_name, page=1) if main else None,
    )


def name_source(db: Session, document: Document | None, name: str) -> Source | None:
    if document is None:
        return None
    page = db.scalar(
        select(func.min(DocumentPage.page)).where(
            DocumentPage.document_id == document.id,
            DocumentPage.text.icontains(name, autoescape=True),
        )
    )
    return Source(document_id=document.id, document=document.original_name, page=page or 1)


# Conditions that only the file text can answer


@dataclass(frozen=True)
class Verdict:
    meets: bool
    passage: search.Passage | None = None
    quote: str | None = None
    problem: str | None = None  # A reason for "Could not be checked"
    stop: bool = False  # The limit is reached, so the other events cannot be checked either


class Checker(Protocol):
    """Asks a model about one event. It says whether attendance sheets may be shown to it."""

    attendance: bool

    def check(self, condition: str, event: str, passages: list[search.Passage]) -> Verdict: ...


def quote_is_in(quote: str, passage: str) -> bool:
    """Ignores spacing, capitals and punctuation, which models often change."""

    def plain(words: str) -> str:
        return " ".join(re.findall(r"\w+", words.lower()))

    return len(plain(quote)) >= 3 and f" {plain(quote)} " in f" {plain(passage)} "


# Saved reports


def get_report(db: Session, person: User, report_id: int) -> Report:
    report = db.get(Report, report_id)
    if report is None or report.user_id != person.id:
        raise ApiError(404, "not_found", "This report does not exist, or it is not yours.")
    return report


def saved_reports(db: Session, person: User) -> list[Report]:
    return list(
        db.scalars(select(Report).where(Report.user_id == person.id).order_by(Report.id.desc()))
    )


def create_report(db: Session, person: User, question: str, wanted: Conditions) -> Report:
    check_lists(db, wanted)
    report = Report(user_id=person.id, question=question, conditions=wanted.saved())
    db.add(report)
    db.commit()
    return report


def check_lists(db: Session, wanted: Conditions) -> None:
    for model, name in (
        (Department, "department_ids"),
        (Club, "club_ids"),
        (Category, "category_ids"),
        (User, "faculty_ids"),
    ):
        rules.find_all(db, model, getattr(wanted, name), name)


def start_report(db: Session, person: User, report_id: int, wanted: Conditions | None) -> Report:
    """Marks the report as running. Two runs at once would mix their results."""
    report = get_report(db, person, report_id)
    if wanted is not None:
        check_lists(db, wanted)
        report.conditions = wanted.saved()
    started = db.execute(
        update(Report)
        .where(Report.id == report_id, Report.status != "running")
        .values(status="running", result=None, finished_at=None)
    )
    if not started.rowcount:
        db.rollback()
        raise ApiError(409, "wrong_state", "This report is already running.")
    db.commit()
    return report


def run_report(engine: Engine, report_id: int, checker: Checker | None = None) -> None:
    """Fills in the result. With a text condition it saves its progress after each event."""
    try:
        with Session(engine) as db:
            report = db.get(Report, report_id)
            person = db.get(User, report.user_id)
            wanted = Conditions.model_validate(report.conditions)
            result = build_result(db, person, wanted, checker, report_id)
            status = "failed" if result.error else "ready"
    except Exception:
        finish(
            engine, report_id, "failed", Result(error="The report could not be made. Try again.")
        )
        raise
    finish(engine, report_id, status, result)


def build_result(
    db: Session, person: User, wanted: Conditions, checker: Checker | None, report_id: int
) -> Result:
    events = db.scalars(
        matching(person, wanted).options(
            *rules.LISTED, selectinload(Event.documents), selectinload(Event.resource_persons)
        )
    ).all()
    missing = rules.missing_types(db, events)
    result = Result(total=len(events))
    if wanted.resource_person_type:
        result.not_checked = without_speaker_details(db, person, wanted)
    if not wanted.text_condition:
        result.rows = [describe_row(db, event, missing[event.id], wanted) for event in events]
        result.checked = len(events)
        return result

    stopped = None
    for event in events:
        verdict = stopped or check_event(db, person, event, wanted.text_condition, checker)
        if verdict.stop:
            stopped = verdict
        if verdict.problem:
            result.not_checked.append(not_checked(event, verdict.problem))
        else:
            result.checked += 1
        if verdict.meets and verdict.passage:
            row = describe_row(db, event, missing[event.id], wanted)
            row.source = Source(
                document_id=verdict.passage.document_id,
                document=verdict.passage.document,
                page=verdict.passage.page,
                quote=verdict.quote,
            )
            result.rows.append(row)
        db.rollback()  # Lets go of the read, so progress can be saved and others can write.
        save_progress(db.get_bind(), report_id, result)
    return result


def check_event(
    db: Session, person: User, event: Event, condition: str, checker: Checker
) -> Verdict:
    passages = search.search_documents(
        db,
        person,
        condition,
        attendance=checker.attendance,
        event_id=event.id,
        count=PASSAGES_PER_EVENT,
    )
    if not passages:
        return Verdict(False, problem="no_files")
    verdict = checker.check(condition, event.title, passages)
    if verdict.meets and not (
        verdict.passage and quote_is_in(verdict.quote or "", verdict.passage.text)
    ):
        return Verdict(False, problem="not_quoted")
    return verdict


def save_progress(engine: Engine, report_id: int, result: Result) -> None:
    with Session(engine) as db, db.begin():
        db.execute(
            update(Report)
            .where(Report.id == report_id)
            .values(result=result.model_dump(mode="json"))
        )


def finish(engine: Engine, report_id: int, status: str, result: Result) -> None:
    with Session(engine) as db, db.begin():
        db.execute(
            update(Report)
            .where(Report.id == report_id)
            .values(status=status, result=result.model_dump(mode="json"), finished_at=utc_now())
        )


def stop_unfinished(engine: Engine) -> None:
    """Reports that were running when the app stopped."""
    with Session(engine) as db:
        running = db.scalars(select(Report.id).where(Report.status == "running")).all()
    for report_id in running:
        finish(engine, report_id, "failed", Result(error="The app was stopped. Run it again."))


# In words


def conditions_in_words(db: Session, wanted: Conditions) -> list[str]:
    def names(model, column, ids: list[int]) -> str:
        found = db.scalars(select(column).where(model.id.in_(ids)).order_by(model.id))
        return " or ".join(found)

    words = []
    if wanted.first and wanted.last:
        words.append(f"From {in_words(wanted.first)} to {in_words(wanted.last)}")
    elif wanted.first:
        words.append(f"From {in_words(wanted.first)}")
    elif wanted.last:
        words.append(f"Up to {in_words(wanted.last)}")
    if wanted.when:
        words.append(f"{wanted.when.capitalize()} events")
    if wanted.department_ids:
        words.append(f"Department: {names(Department, Department.code, wanted.department_ids)}")
    if wanted.club_ids:
        words.append(f"Club: {names(Club, Club.name, wanted.club_ids)}")
    if wanted.category_ids:
        words.append(f"Category: {names(Category, Category.name, wanted.category_ids)}")
    if wanted.faculty_ids:
        words.append(f"Faculty: {names(User, User.name, wanted.faculty_ids)}")
    if wanted.resource_person_type:
        words.append(f"Resource person from: {wanted.resource_person_type}")
    if wanted.missing:
        lacking = "any file" if wanted.missing == "any" else wanted.missing
        words.append(f"Missing: {lacking}")
    if wanted.text_condition:
        words.append(f"Files say: {wanted.text_condition}")
    return words or ["All approved events"]
