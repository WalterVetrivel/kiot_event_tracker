"""Every rule about events: who sees them, who may change them, and what a change does.

Web routes and assistant tools both call these functions, so a rule is written once.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, case, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm.exc import StaleDataError

from app.dates import academic_year, academic_year_dates, today
from app.errors import ApiError
from app.models import (
    Activity,
    Category,
    Club,
    Department,
    Document,
    Event,
    EventMember,
    User,
    event_clubs,
    event_departments,
    missing_documents,
    utc_now,
    utc_text,
)

RESTORE_DAYS = 30
ACTIONS = (
    "edit",
    "delete",
    "resubmit",
    "approve",
    "return",
    "set_in_charge",
    "set_members",
    "files",
    "restore",
)


# Who may do what


def allowed_actions(person: User, event: Event) -> list[str]:
    creator = event.created_by == person.id
    hod = event.host_department.hod_user_id == person.id
    role = next((m.role for m in event.members if m.user_id == person.id), None)
    in_charge = role == "in_charge"

    if event.deleted_at:
        return ["restore"] if hod and event.deleted_at > restore_limit() else []

    allowed: set[str] = set()
    if hod:
        allowed.add("delete")
    if event.state == "approved":
        if hod or in_charge:
            allowed |= {"edit", "set_members"}
        if hod:
            allowed.add("set_in_charge")
        if hod or role:
            allowed.add("files")
    elif creator:
        allowed |= {"edit", "delete"}
        if event.state == "returned":
            allowed.add("resubmit")
    if event.state == "pending" and hod:
        allowed |= {"edit", "approve", "return"}
    return [action for action in ACTIONS if action in allowed]


def restore_limit() -> str:
    return utc_text(datetime.now(UTC) - timedelta(days=RESTORE_DAYS))


def hosted_by(person: User) -> ColumnElement[bool]:
    return Event.host_department_id.in_(
        select(Department.id).where(Department.hod_user_id == person.id)
    )


def visible_to(person: User) -> ColumnElement[bool]:
    """Everyone sees approved events. Others are for their creator and the host HOD."""
    return and_(
        Event.deleted_at.is_(None),
        or_(Event.state == "approved", Event.created_by == person.id, hosted_by(person)),
    )


def recently_deleted(person: User) -> ColumnElement[bool]:
    return and_(Event.deleted_at > restore_limit(), hosted_by(person))


def get_event(db: Session, person: User, event_id: int) -> Event:
    event = db.scalar(
        select(Event).where(Event.id == event_id, or_(visible_to(person), recently_deleted(person)))
    )
    if event is None:
        raise ApiError(404, "not_found", "This event does not exist, or you cannot see it.")
    return event


def require(person: User, event: Event, action: str) -> None:
    if action in allowed_actions(person, event):
        return
    hod = event.host_department.hod_user_id == person.id
    needs_state = {
        "approve": hod,
        "return": hod,
        "resubmit": event.created_by == person.id,
        "restore": hod,
        "set_in_charge": hod,
        "set_members": hod,
        "files": hod,
    }
    if needs_state.get(action):
        raise ApiError(409, "wrong_state", WRONG_STATE.get(action, "This is not possible now."))
    raise ApiError(403, "not_allowed", "You cannot do this for this event.")


WRONG_STATE = {
    "approve": "This event is not waiting for approval.",
    "return": "This event is not waiting for approval.",
    "resubmit": "This event has not been sent back.",
    "restore": "This event is not in the deleted list.",
    "set_in_charge": "Approve the event before choosing its team.",
    "set_members": "Approve the event before choosing its team.",
    "files": "Files can be added once the event is approved.",
}


class VersionConflict(Exception):
    """Someone saved this event first. The route answers with the event as it is now."""

    def __init__(self, event_id: int) -> None:
        self.event_id = event_id


def start_change(
    db: Session, person: User, event_id: int, action: str, version: int | None
) -> Event:
    event = get_event(db, person, event_id)
    require(person, event, action)
    if version is not None and event.version != version:
        raise VersionConflict(event_id)
    return event


def save(db: Session, event: Event) -> Event:
    """Saves with a version check, even when only a list such as the team changed."""
    event.updated_at = utc_now()
    flag_modified(event, "updated_at")
    event_id = event.id
    try:
        db.commit()
    except StaleDataError:
        db.rollback()
        raise VersionConflict(event_id) from None
    return event


def log(
    db: Session,
    event: Event,
    person: User,
    action: str,
    before: Any | None = None,
    after: Any | None = None,
    via_assistant: bool = False,
) -> None:
    db.add(
        Activity(
            event_id=event.id,
            user_id=person.id,
            action=action,
            before=before,
            after=after,
            via_assistant=via_assistant,
        )
    )


# Adding and editing

LABELLED = ("title", "start_date", "end_date", "departments", "clubs", "category", "venue")


def snapshot(event: Event) -> dict[str, Any]:
    """The event's details in words, for the activity log."""
    return {
        "title": event.title,
        "start_date": event.start_date.isoformat(),
        "end_date": event.end_date.isoformat(),
        "departments": [d.code for d in event.departments],
        "clubs": [c.name for c in event.clubs],
        "category": event.category.name if event.category else None,
        "venue": event.venue,
    }


def find_all(db: Session, model: type, ids: Iterable[int], field: str) -> list:
    wanted = set(ids)
    found = db.scalars(select(model).where(model.id.in_(wanted)).order_by(model.id)).all()
    if len(found) != len(wanted):
        raise ApiError(
            422,
            "validation_failed",
            "Check the highlighted fields.",
            {field: "One of these is not in the list any more. Choose again."},
        )
    return list(found)


def apply_changes(db: Session, event: Event, changes: dict[str, Any]) -> None:
    fields: dict[str, str] = {}
    for name in ("title", "start_date", "end_date"):
        if name in changes:
            setattr(event, name, changes[name])
    if "venue" in changes:
        event.venue = changes["venue"] or None
    if "category_id" in changes:
        category_id = changes["category_id"]
        event.category = (
            find_all(db, Category, [category_id], "category_id")[0] if category_id else None
        )
    if "department_ids" in changes:
        event.departments = find_all(db, Department, changes["department_ids"], "department_ids")
    if "club_ids" in changes:
        event.clubs = find_all(db, Club, changes["club_ids"], "club_ids")

    for name in ("start_date", "end_date"):
        if not 2000 <= getattr(event, name).year <= 2100:
            fields[name] = "Check the year."
    if not fields and event.end_date < event.start_date:
        fields["end_date"] = "The end date must be on or after the start date."
    if event.host_department not in event.departments:
        fields["department_ids"] = (
            f"{event.host_department.code} hosts this event, so it must stay selected."
        )
    if fields:
        raise ApiError(422, "validation_failed", "Check the highlighted fields.", fields)


def create_event(
    db: Session, person: User, details: dict[str, Any], via_assistant: bool = False
) -> Event:
    host = person.department
    if host.hod_user_id is None:
        raise ApiError(409, "wrong_state", "Your department has no HOD to approve events.")
    event = Event(
        host_department=host,
        creator=person,
        state="approved" if host.hod_user_id == person.id else "pending",
    )
    with db.no_autoflush:
        apply_changes(db, event, details)
    db.add(event)
    db.flush()
    log(db, event, person, "created", after=snapshot(event), via_assistant=via_assistant)
    db.commit()
    return event


def change_details(
    db: Session, event: Event, person: User, changes: dict[str, Any], via_assistant: bool
) -> bool:
    before = snapshot(event)
    with db.no_autoflush:
        apply_changes(db, event, changes)
    after = snapshot(event)
    changed = [name for name in LABELLED if before[name] != after[name]]
    if not changed:
        return False
    log(
        db,
        event,
        person,
        "updated",
        {name: before[name] for name in changed},
        {name: after[name] for name in changed},
        via_assistant,
    )
    return True


def update_event(
    db: Session,
    person: User,
    event_id: int,
    version: int,
    changes: dict[str, Any],
    via_assistant: bool = False,
) -> Event:
    event = start_change(db, person, event_id, "edit", version)
    if not change_details(db, event, person, changes, via_assistant):
        return event
    return save(db, event)


def delete_event(
    db: Session, person: User, event_id: int, version: int, via_assistant: bool = False
) -> None:
    event = start_change(db, person, event_id, "delete", version)
    event.deleted_at = utc_now()
    log(db, event, person, "deleted", via_assistant=via_assistant)
    save(db, event)


def restore_event(db: Session, person: User, event_id: int) -> Event:
    event = start_change(db, person, event_id, "restore", None)
    event.deleted_at = None
    log(db, event, person, "restored")
    return save(db, event)


# Approval


def approve_event(
    db: Session,
    person: User,
    event_id: int,
    version: int,
    in_charge_id: int | None = None,
    member_ids: Iterable[int] = (),
    via_assistant: bool = False,
) -> Event:
    event = start_change(db, person, event_id, "approve", version)
    event.state = "approved"
    log(db, event, person, "approved", via_assistant=via_assistant)
    if in_charge_id is not None:
        replace_team(db, event, person, in_charge_id, member_ids, via_assistant)
    elif list(member_ids):
        raise no_in_charge()
    return save(db, event)


def return_event(
    db: Session,
    person: User,
    event_id: int,
    version: int,
    reason: str,
    via_assistant: bool = False,
) -> Event:
    event = start_change(db, person, event_id, "return", version)
    event.state = "returned"
    event.return_reason = reason
    log(db, event, person, "returned", after={"reason": reason}, via_assistant=via_assistant)
    return save(db, event)


def resubmit_event(
    db: Session, person: User, event_id: int, version: int, changes: dict[str, Any]
) -> Event:
    event = start_change(db, person, event_id, "resubmit", version)
    change_details(db, event, person, changes, via_assistant=False)
    event.state = "pending"
    event.return_reason = None
    log(db, event, person, "resubmitted")
    return save(db, event)


# Team


def no_in_charge() -> ApiError:
    return ApiError(
        422,
        "validation_failed",
        "Choose the in-charge.",
        {"in_charge_id": "Choose the in-charge."},
    )


def set_team(
    db: Session,
    person: User,
    event_id: int,
    version: int,
    in_charge_id: int | None,
    member_ids: Iterable[int],
    via_assistant: bool = False,
) -> Event:
    event = start_change(db, person, event_id, "set_members", version)
    current = event.in_charge.id if event.in_charge else None
    if in_charge_id != current:
        require(person, event, "set_in_charge")
    if in_charge_id is None:
        raise no_in_charge()
    if not replace_team(db, event, person, in_charge_id, member_ids, via_assistant):
        return event
    return save(db, event)


def find_team(db: Session, event: Event, in_charge_id: int, ids: set[int]) -> dict[int, User]:
    already = {member.user_id for member in event.members}
    people = {u.id: u for u in db.scalars(select(User).where(User.id.in_(ids)))}
    for user_id in ids:
        user = people.get(user_id)
        if user is None or not (user.active or user_id in already):
            field = "in_charge_id" if user_id == in_charge_id else "member_ids"
            raise ApiError(
                422,
                "validation_failed",
                "Check the team.",
                {field: "This person is not in the list any more. Choose again."},
            )
    return people


def replace_team(
    db: Session,
    event: Event,
    person: User,
    in_charge_id: int,
    member_ids: Iterable[int],
    via_assistant: bool,
) -> bool:
    ids = {in_charge_id, *member_ids}
    before = team_in_words(event)
    people = find_team(db, event, in_charge_id, ids)
    # The old team goes first, because the table never holds two in-charges at once.
    with db.no_autoflush:
        old = {member.user_id: member.role for member in event.members}
        new = {i: "in_charge" if i == in_charge_id else "member" for i in ids}
        if old == new:
            return False
        event.members.clear()
        try:
            db.flush()
        except StaleDataError:
            db.rollback()
            raise VersionConflict(event.id) from None
        event.members = [EventMember(user=people[i], role=role) for i, role in new.items()]
    log(db, event, person, "team_changed", before, team_in_words(event), via_assistant)
    return True


def team_in_words(event: Event) -> dict[str, Any]:
    return {
        "in_charge": event.in_charge.name if event.in_charge else None,
        "members": [user.name for user in event.helpers],
    }


# Finding events


@dataclass(frozen=True)
class Filters:
    scope: str = "all"
    when: str | None = None
    q: str = ""
    academic_year: int | None = None
    department: int | None = None
    club: int | None = None
    category: int | None = None
    faculty: int | None = None
    role: str | None = None
    missing: str | None = None
    first: date | None = None
    last: date | None = None
    state: str | None = None
    deleted: bool = False
    sort: str = "nearest"
    page: int = 1
    page_size: int = 50


def on_team(user_id: int, role: str | None = None) -> ColumnElement[bool]:
    found = exists().where(EventMember.event_id == Event.id, EventMember.user_id == user_id)
    return found.where(EventMember.role == role) if role else found


def joins_department(department_id: int) -> ColumnElement[bool]:
    return exists().where(
        event_departments.c.event_id == Event.id,
        event_departments.c.department_id == department_id,
    )


def in_scope(person: User, scope: str) -> ColumnElement[bool]:
    match scope:
        case "mine":
            return on_team(person.id)
        case "department":
            return joins_department(person.department_id)
        case "sent":
            return and_(Event.created_by == person.id, Event.state != "approved")
    return Event.id.is_not(None)


def contains_word(word: str) -> ColumnElement[bool]:
    def has(column) -> ColumnElement[bool]:
        return column.icontains(word, autoescape=True)

    return or_(
        has(Event.title),
        has(Event.venue),
        exists().where(
            event_departments.c.event_id == Event.id,
            event_departments.c.department_id == Department.id,
            or_(has(Department.code), has(Department.name)),
        ),
        exists().where(
            event_clubs.c.event_id == Event.id, event_clubs.c.club_id == Club.id, has(Club.name)
        ),
        exists().where(
            EventMember.event_id == Event.id, EventMember.user_id == User.id, has(User.name)
        ),
        exists().where(Document.event_id == Event.id, has(Document.original_name)),
    )


def matching(person: User, filters: Filters) -> Select[tuple[Event]]:
    query = select(Event)
    if filters.deleted:
        query = query.where(recently_deleted(person))
    else:
        query = query.where(visible_to(person), in_scope(person, filters.scope))
    if filters.when == "past":
        query = query.where(Event.end_date < today())
    elif filters.when == "upcoming":
        query = query.where(Event.end_date >= today())
    for word in filters.q.split():
        query = query.where(contains_word(word))
    if filters.academic_year is not None:
        first, last = academic_year_dates(filters.academic_year)
        query = query.where(Event.start_date.between(first, last))
    if filters.first is not None:
        query = query.where(Event.start_date >= filters.first)
    if filters.last is not None:
        query = query.where(Event.start_date <= filters.last)
    if filters.state is not None:
        query = query.where(Event.state == filters.state)
    if filters.department is not None:
        query = query.where(joins_department(filters.department))
    if filters.club is not None:
        query = query.where(
            exists().where(
                event_clubs.c.event_id == Event.id, event_clubs.c.club_id == filters.club
            )
        )
    if filters.category is not None:
        query = query.where(Event.category_id == filters.category)
    if filters.faculty is not None:
        query = query.where(on_team(filters.faculty, filters.role))
    if filters.missing:
        missing = exists().where(missing_documents.c.event_id == Event.id)
        if filters.missing != "any":
            missing = missing.where(missing_documents.c.type == filters.missing)
        query = query.where(missing)
    return query


def nearest_first() -> list[ColumnElement]:
    """Upcoming events from the soonest, then past events from the latest."""
    past = Event.end_date < today()
    day = func.julianday(Event.start_date)
    return [past, case((past, -day), else_=day), Event.id]


def find_events(db: Session, person: User, filters: Filters) -> tuple[list[Event], int]:
    query = matching(person, filters)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    order = nearest_first()
    if filters.sort == "title":
        order = [func.lower(Event.title), Event.id]
    elif filters.sort == "missing":
        count = (
            select(func.count())
            .select_from(missing_documents)
            .where(missing_documents.c.event_id == Event.id)
            .scalar_subquery()
        )
        order = [count.desc(), *order]
    query = query.order_by(*order).options(*LISTED)
    query = query.limit(filters.page_size).offset((filters.page - 1) * filters.page_size)
    return list(db.scalars(query)), total


# Loads what a list of events shows in a few queries, instead of a few for each event.
LISTED = (
    selectinload(Event.host_department),
    selectinload(Event.category),
    selectinload(Event.creator),
    selectinload(Event.departments),
    selectinload(Event.clubs),
    selectinload(Event.members).selectinload(EventMember.user),
)


def queue(db: Session, person: User) -> tuple[list[Event], list[Event]]:
    """What the HOD needs to do: events to approve, and events with no in-charge."""
    if person.department.hod_user_id != person.id:
        raise ApiError(403, "not_allowed", "Only an HOD has events to approve.")
    hosted = select(Event).where(Event.deleted_at.is_(None), hosted_by(person)).options(*LISTED)
    hosted = hosted.order_by(Event.start_date, Event.id)
    has_in_charge = exists().where(
        EventMember.event_id == Event.id, EventMember.role == "in_charge"
    )
    to_approve = db.scalars(hosted.where(Event.state == "pending"))
    to_allocate = db.scalars(hosted.where(Event.state == "approved", ~has_in_charge))
    return list(to_approve), list(to_allocate)


def events_between(db: Session, person: User, first: date, last: date, scope: str) -> list[Event]:
    """Events that touch these dates. Events that were sent back are left out."""
    chosen = in_scope(person, scope)
    if scope == "mine":  # Also shows what the person has sent to their HOD.
        chosen = or_(chosen, in_scope(person, "sent"))
    query = (
        select(Event)
        .where(visible_to(person), chosen, Event.state != "returned")
        .where(Event.start_date <= last, Event.end_date >= first)
        .order_by(Event.start_date, Event.end_date.desc(), Event.id)
    )
    return list(db.scalars(query.options(*LISTED)))


def missing_types(db: Session, events: Iterable[Event]) -> dict[int, set[str]]:
    ids = [event.id for event in events]
    missing: dict[int, set[str]] = {event_id: set() for event_id in ids}
    rows = db.execute(
        select(missing_documents.c.event_id, missing_documents.c.type).where(
            missing_documents.c.event_id.in_(ids)
        )
    )
    for event_id, kind in rows:
        missing[event_id].add(kind)
    return missing


def added_types(db: Session, events: Iterable[Event]) -> dict[int, set[str]]:
    ids = [event.id for event in events]
    added: dict[int, set[str]] = {event_id: set() for event_id in ids}
    rows = db.execute(
        select(Document.event_id, Document.type).where(Document.event_id.in_(ids)).distinct()
    )
    for event_id, kind in rows:
        added[event_id].add(kind)
    return added


def academic_years(db: Session, person: User) -> list[int]:
    """Years that have events this person can see, and always the current one."""
    days = db.scalars(select(Event.start_date).where(visible_to(person)).distinct())
    return sorted({academic_year(day) for day in days} | {academic_year(today())}, reverse=True)


def faculty_counts(db: Session, year: int | None = None) -> list[tuple[User, int]]:
    """Everyone who can be on a team, with how many events each has in the academic year."""
    counted = [Event.id == EventMember.event_id, Event.deleted_at.is_(None)]
    if academic_year is not None:
        counted.append(Event.start_date.between(*academic_year_dates(academic_year)))
    query = (
        select(User, func.count(Event.id))
        .outerjoin(EventMember, EventMember.user_id == User.id)
        .outerjoin(Event, and_(*counted))
        .where(User.active)
        .group_by(User.id)
        .order_by(User.department_id, User.name)
    )
    return [(user, count) for user, count in db.execute(query)]
