from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.api.deps import Database, SignedIn
from app.api.shapes import (
    CalendarEvent,
    EventDetails,
    EventList,
    EventOut,
    Queue,
    describe,
    describe_all,
    describe_for_calendar,
)
from app.errors import ApiError
from app.models import User
from app.services import events as rules

router = APIRouter(tags=["events"])

Text = StringConstraints(strip_whitespace=True)
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
Venue = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]
Scope = Literal["mine", "department", "all"]


class NewEvent(BaseModel):
    title: Title
    start_date: date
    end_date: date
    department_ids: list[int]
    club_ids: list[int] = []
    category_id: int | None = None
    venue: Venue | None = None


class Changes(BaseModel):
    """Only the fields that are sent are changed."""

    version: int
    title: Title | None = None
    start_date: date | None = None
    end_date: date | None = None
    department_ids: list[int] | None = None
    club_ids: list[int] | None = None
    category_id: int | None = None
    venue: Venue | None = None

    @field_validator("title", "start_date", "end_date", "department_ids", "club_ids")
    @classmethod
    def not_empty(cls, value: Any) -> Any:
        """Leaving a field out is fine, but these cannot be cleared."""
        if value is None:
            raise ValueError("This is needed.")
        return value

    def changed(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.model_fields_set - {"version"}}


class Approval(BaseModel):
    version: int
    in_charge_id: int | None = None
    member_ids: list[int] = []


class Return(BaseModel):
    version: int
    reason: Reason


class TeamChange(BaseModel):
    version: int
    in_charge_id: int | None
    member_ids: list[int]


class EventFilters(BaseModel):
    scope: Literal["mine", "department", "all", "sent"] = "all"
    when: Literal["upcoming", "past"] | None = None
    q: Annotated[str, Text] = Field(default="", max_length=200)
    academic_year: int | None = Field(default=None, ge=2000, le=2100)
    department: int | None = None
    club: int | None = None
    category: int | None = None
    faculty: int | None = None
    role: Literal["in_charge", "member"] | None = None  # Used together with faculty
    missing: Literal["any", "circular", "profile", "attendance", "report"] | None = None
    deleted: bool = False
    sort: Literal["nearest", "title", "missing"] = "nearest"
    page: int = Field(default=1, ge=1, le=10_000)
    page_size: int = Field(default=50, ge=1, le=100)


@router.get("/events")
def list_events(
    db: Database, person: SignedIn, filters: Annotated[EventFilters, Query()]
) -> EventList:
    found, total = rules.find_events(db, person, rules.Filters(**filters.model_dump()))
    return EventList(items=describe_all(db, person, found), total=total, page=filters.page)


@router.post("/events", status_code=201)
def add_event(db: Database, person: SignedIn, body: NewEvent) -> EventDetails:
    return describe(db, person, rules.create_event(db, person, body.model_dump()))


@router.get("/events/queue")
def event_queue(db: Database, person: SignedIn) -> Queue:
    to_approve, to_allocate = rules.queue(db, person)
    return Queue(
        to_approve=describe_all(db, person, to_approve),
        to_allocate=describe_all(db, person, to_allocate),
    )


@router.get("/events/{event_id}")
def read_event(db: Database, person: SignedIn, event_id: int) -> EventDetails:
    return describe(db, person, rules.get_event(db, person, event_id))


@router.patch("/events/{event_id}")
def change_event(db: Database, person: SignedIn, event_id: int, body: Changes) -> EventDetails:
    event = rules.update_event(db, person, event_id, body.version, body.changed())
    return describe(db, person, event)


@router.delete("/events/{event_id}", status_code=204)
def delete_event(db: Database, person: SignedIn, event_id: int, version: int) -> None:
    rules.delete_event(db, person, event_id, version)


@router.post("/events/{event_id}/approve")
def approve_event(db: Database, person: SignedIn, event_id: int, body: Approval) -> EventDetails:
    event = rules.approve_event(
        db, person, event_id, body.version, body.in_charge_id, body.member_ids
    )
    return describe(db, person, event)


@router.post("/events/{event_id}/return")
def return_event(db: Database, person: SignedIn, event_id: int, body: Return) -> EventDetails:
    event = rules.return_event(db, person, event_id, body.version, body.reason)
    return describe(db, person, event)


@router.post("/events/{event_id}/resubmit")
def resubmit_event(db: Database, person: SignedIn, event_id: int, body: Changes) -> EventDetails:
    event = rules.resubmit_event(db, person, event_id, body.version, body.changed())
    return describe(db, person, event)


@router.post("/events/{event_id}/restore")
def restore_event(db: Database, person: SignedIn, event_id: int) -> EventDetails:
    return describe(db, person, rules.restore_event(db, person, event_id))


@router.put("/events/{event_id}/team")
def set_team(db: Database, person: SignedIn, event_id: int, body: TeamChange) -> EventDetails:
    event = rules.set_team(db, person, event_id, body.version, body.in_charge_id, body.member_ids)
    return describe(db, person, event)


@router.get("/calendar")
def calendar(
    db: Database,
    person: SignedIn,
    first: Annotated[date, Query(alias="from")],
    last: Annotated[date, Query(alias="to")],
    scope: Scope = "all",
) -> list[CalendarEvent]:
    if not 0 <= (last - first).days <= 400:
        raise ApiError(422, "validation_failed", "Ask for up to 400 days at a time.")
    found = rules.events_between(db, person, first, last, scope)
    missing = rules.missing_types(db, found)
    return [describe_for_calendar(event, missing[event.id]) for event in found]


@router.get("/calendar/{day}")
def calendar_day(db: Database, person: SignedIn, day: date, scope: Scope = "all") -> list[EventOut]:
    """The events on one day, with the details that lists show."""
    return describe_all(db, person, rules.events_between(db, person, day, day, scope))


def conflict(db: Database, person: User, event_id: int) -> ApiError:
    """The answer when someone else saved first, with the event as it is now."""
    event = rules.get_event(db, person, event_id)
    return ApiError(
        409,
        "version_conflict",
        "Someone else changed this event while you had it open.",
        current=describe(db, person, event),
    )
