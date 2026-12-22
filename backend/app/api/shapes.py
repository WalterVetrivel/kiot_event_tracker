"""What events look like when they are sent to the browser."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.dates import academic_year, today
from app.models import Activity, Document, Event, ResourcePerson, User
from app.services import events as rules

FileState = Literal["added", "missing", "not_due", "not_needed"]
FileType = Literal["circular", "profile", "attendance", "report", "other"]
PersonType = Literal["industry", "academic", "government", "other"]


class Ref(BaseModel):
    id: int
    name: str


class Team(BaseModel):
    in_charge: Ref | None
    members: list[Ref]


class Files(BaseModel):
    circular: FileState
    profile: FileState
    attendance: FileState
    report: FileState


class EventOut(BaseModel):
    id: int
    title: str
    start_date: date
    end_date: date
    academic_year: int
    host_department: Ref
    departments: list[Ref]
    clubs: list[Ref]
    category: Ref | None
    venue: str | None
    state: Literal["pending", "returned", "approved"]
    return_reason: str | None
    when: Literal["upcoming", "past"]
    created_by: Ref
    team: Team
    files: Files
    version: int
    can: list[str]


class EventList(BaseModel):
    items: list[EventOut]
    total: int
    page: int


class Queue(BaseModel):
    to_approve: list[EventOut]
    to_allocate: list[EventOut]


class DocumentOut(BaseModel):
    id: int
    event_id: int
    type: FileType
    name: str
    size_bytes: int
    participant_count: int | None
    index_status: Literal["queued", "reading", "ready", "check_text", "failed"]
    index_error: str | None
    uploaded_by: Ref
    uploaded_at: str


class ResourcePersonOut(BaseModel):
    id: int
    name: str
    designation: str | None
    organisation: str | None
    type: PersonType
    document_id: int | None
    confirmed: bool


class ActivityOut(BaseModel):
    id: int
    action: str
    by: Ref
    at: str
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    via_assistant: bool


class EventDetails(EventOut):
    hod: Ref | None
    documents: list[DocumentOut]
    resource_persons: list[ResourcePersonOut]
    activity: list[ActivityOut]


class CalendarEvent(BaseModel):
    id: int
    title: str
    start_date: date
    end_date: date
    kind: Literal["waiting", "upcoming", "complete", "missing"]


def person_ref(person: User) -> Ref:
    return Ref(id=person.id, name=person.name)


def event_fields(event: Event, person: User, missing: set[str], added: set[str]) -> dict[str, Any]:
    in_charge = event.in_charge

    def file_state(kind: str) -> FileState:
        if kind in added:
            return "added"
        if kind in missing:
            return "missing"
        if kind == "profile" and event.category and not event.category.needs_resource_person:
            return "not_needed"
        return "not_due"

    return {
        "id": event.id,
        "title": event.title,
        "start_date": event.start_date,
        "end_date": event.end_date,
        "academic_year": academic_year(event.start_date),
        "host_department": Ref(id=event.host_department.id, name=event.host_department.code),
        "departments": [Ref(id=d.id, name=d.code) for d in event.departments],
        "clubs": [Ref(id=c.id, name=c.name) for c in event.clubs],
        "category": Ref(id=event.category.id, name=event.category.name) if event.category else None,
        "venue": event.venue,
        "state": event.state,
        "return_reason": event.return_reason,
        "when": "past" if event.end_date < today() else "upcoming",
        "created_by": person_ref(event.creator),
        "team": Team(
            in_charge=person_ref(in_charge) if in_charge else None,
            members=[person_ref(user) for user in event.helpers],
        ),
        "files": Files(
            **{kind: file_state(kind) for kind in ("circular", "profile", "attendance", "report")}
        ),
        "version": event.version,
        "can": rules.allowed_actions(person, event),
    }


def describe_all(db: Session, person: User, events: list[Event]) -> list[EventOut]:
    missing = rules.missing_types(db, events)
    added = rules.added_types(db, events)
    return [EventOut(**event_fields(e, person, missing[e.id], added[e.id])) for e in events]


def describe(db: Session, person: User, event: Event) -> EventDetails:
    missing = rules.missing_types(db, [event])[event.id]
    added = rules.added_types(db, [event])[event.id]
    hod = event.host_department.hod
    return EventDetails(
        **event_fields(event, person, missing, added),
        hod=person_ref(hod) if hod else None,
        documents=[describe_document(document) for document in event.documents],
        resource_persons=[describe_resource_person(p) for p in event.resource_persons],
        activity=[describe_activity(entry) for entry in event.activity],
    )


def describe_document(document: Document) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        event_id=document.event_id,
        type=document.type,
        name=document.original_name,
        size_bytes=document.size_bytes,
        participant_count=document.participant_count,
        index_status=document.index_status,
        index_error=document.index_error,
        uploaded_by=person_ref(document.uploader),
        uploaded_at=document.uploaded_at,
    )


def describe_resource_person(person: ResourcePerson) -> ResourcePersonOut:
    return ResourcePersonOut(
        id=person.id,
        name=person.name,
        designation=person.designation,
        organisation=person.organisation,
        type=person.type,
        document_id=person.document_id,
        confirmed=person.confirmed_by is not None,
    )


def describe_activity(entry: Activity) -> ActivityOut:
    return ActivityOut(
        id=entry.id,
        action=entry.action,
        by=person_ref(entry.user),
        at=entry.created_at,
        before=entry.before,
        after=entry.after,
        via_assistant=entry.via_assistant,
    )


def describe_for_calendar(event: Event, missing: set[str]) -> CalendarEvent:
    if event.state == "pending":
        kind = "waiting"
    elif missing:
        kind = "missing"
    elif event.end_date < today():
        kind = "complete"
    else:
        kind = "upcoming"
    return CalendarEvent(
        id=event.id,
        title=event.title,
        start_date=event.start_date,
        end_date=event.end_date,
        kind=kind,
    )
