"""Changes the assistant prepared, which wait for the person to approve them.

Preparing one only reads events and saves a row in `proposals`. The change itself is made by
`approve`, which only the approve route calls.
"""

import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.dates import in_words
from app.errors import ApiError
from app.models import Event, Proposal, StagedFile, User, utc_now, utc_text
from app.services import events as rules
from app.services import files

WAIT = timedelta(hours=24)
LABELS = {
    "title": "Title",
    "start_date": "Starts",
    "end_date": "Ends",
    "departments": "Departments",
    "clubs": "Clubs",
    "category": "Category",
    "venue": "Venue",
}


@contextmanager
def read_only(engine: Engine) -> Iterator[Session]:
    """A session in which the database itself refuses every change."""
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA query_only = ON")
        try:
            with Session(connection, autoflush=False) as db:
                yield db
        finally:
            connection.rollback()
            connection.exec_driver_sql("PRAGMA query_only = OFF")


# Preparing


def shown(name: str, value: Any) -> str | None:
    if value in (None, "", []):
        return None
    if name in ("start_date", "end_date"):
        return in_words(date.fromisoformat(value))
    return ", ".join(value) if isinstance(value, list) else str(value)


def differences(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "field": LABELS[name],
            "before": shown(name, before.get(name)),
            "after": shown(name, after[name]),
        }
        for name in LABELS
        if (before.get(name) or None) != (after[name] or None)
    ]


def prepare(
    engine: Engine, person_id: int, tool: str, event_id: int | None, values: dict[str, Any]
) -> Proposal:
    """Checks the change as if it were made now, and saves it for the person to decide."""
    with read_only(engine) as db:
        person = db.get(User, person_id)
        event = rules.get_event(db, person, event_id) if event_id is not None else None
        # Kept because the check below tries the new values on the event in memory.
        version = event.version if event else None
        summary, changes = CHECKS[tool](db, person, event, values)
    proposal = Proposal(
        id=f"p_{secrets.token_urlsafe(9)}",
        user_id=person_id,
        tool=tool,
        arguments={"values": values, "summary": summary, "changes": changes},
        event_id=event_id,
        event_version=version,
        expires_at=utc_text(datetime.now(UTC) + WAIT),
    )
    with Session(engine, expire_on_commit=False) as db:
        db.add(proposal)
        db.commit()
    return proposal


def with_dates(values: dict[str, Any]) -> dict[str, Any]:
    return {
        name: date.fromisoformat(value)
        if name in ("start_date", "end_date") and isinstance(value, str)
        else value
        for name, value in values.items()
    }


def check_create(db: Session, person: User, _, values: dict) -> tuple[str, list]:
    host = person.department
    if host.hod_user_id is None:
        raise ApiError(409, "wrong_state", "Your department has no HOD to approve events.")
    event = Event(host_department=host)
    rules.apply_changes(db, event, with_dates(values))
    if len(event.title.strip()) < 3 or len(event.title) > 200:
        raise ApiError(422, "validation_failed", "The title needs 3 to 200 characters.")
    after = rules.snapshot(event)
    return f"Add “{event.title}”", differences({}, after)


def check_update(db: Session, person: User, event: Event, values: dict) -> tuple[str, list]:
    rules.require(person, event, "edit")
    title, before = event.title, rules.snapshot(event)
    rules.apply_changes(db, event, with_dates(values))
    if len(event.title.strip()) < 3 or len(event.title) > 200:
        raise ApiError(422, "validation_failed", "The title needs 3 to 200 characters.")
    changes = differences(before, rules.snapshot(event))
    if not changes:
        raise ApiError(422, "validation_failed", "The event already has these details.")
    return f"Change “{title}”", changes


def check_delete(db: Session, person: User, event: Event, values: dict) -> tuple[str, list]:
    rules.require(person, event, "delete")
    return f"Delete “{event.title}”", []


def check_review(db: Session, person: User, event: Event, values: dict) -> tuple[str, list]:
    if values["decision"] == "return":
        rules.require(person, event, "return")
        reason = values.get("reason") or ""
        if not 3 <= len(reason) <= 1000:
            raise ApiError(422, "validation_failed", "Give the reason for sending it back.")
        return f"Send back “{event.title}”", [{"field": "Reason", "before": None, "after": reason}]
    rules.require(person, event, "approve")
    changes = []
    if values.get("in_charge_id") is not None:
        changes = team_changes(db, event, values["in_charge_id"], values.get("member_ids") or [])
    elif values.get("member_ids"):
        raise rules.no_in_charge()
    return f"Approve “{event.title}”", changes


def check_team(db: Session, person: User, event: Event, values: dict) -> tuple[str, list]:
    rules.require(person, event, "set_members")
    if values["in_charge_id"] != (event.in_charge.id if event.in_charge else None):
        rules.require(person, event, "set_in_charge")
    changes = team_changes(db, event, values["in_charge_id"], values["member_ids"])
    if not changes:
        raise ApiError(422, "validation_failed", "The event already has this team.")
    return f"Set the team for “{event.title}”", changes


def team_changes(db: Session, event: Event, in_charge_id: int, member_ids: list[int]) -> list:
    people = rules.find_team(db, event, in_charge_id, {in_charge_id, *member_ids})
    before = rules.team_in_words(event)
    members = sorted(people[i].name for i in set(member_ids) - {in_charge_id})
    after = {"in_charge": people[in_charge_id].name, "members": members}
    return [
        {"field": label, "before": shown("", before[name]), "after": shown("", after[name])}
        for name, label in (("in_charge", "In-charge"), ("members", "Members"))
        if before[name] != after[name]
    ]


def check_file(db: Session, person: User, event: Event, values: dict) -> tuple[str, list]:
    rules.require(person, event, "files")
    staged = files.get_staged(db, person, values["staged_file_id"])
    count = files.check_participants(values["type"], values.get("participant_count"))
    files.check_new(db, event, staged.sha256)
    changes = [
        {"field": "File", "before": None, "after": staged.original_name},
        {"field": "Type", "before": None, "after": FILE_TYPES[values["type"]]},
    ]
    if count is not None:
        changes.append({"field": "Participants", "before": None, "after": str(count)})
    return f"Add a file to “{event.title}”", changes


FILE_TYPES = {
    "circular": "Circular",
    "profile": "Resource person profile",
    "attendance": "Attendance",
    "report": "Report",
    "other": "Other",
}
CHECKS = {
    "create_event": check_create,
    "update_event": check_update,
    "delete_event": check_delete,
    "review_event": check_review,
    "assign_team": check_team,
    "upload_document": check_file,
}


# Deciding


def waiting(db: Session, person: User) -> list[Proposal]:
    query = select(Proposal).where(
        Proposal.user_id == person.id,
        Proposal.state == "waiting",
        Proposal.expires_at > utc_now(),
    )
    return list(db.scalars(query.order_by(Proposal.expires_at)))


def decide(db: Session, person: User, proposal_id: str, state: str) -> None:
    """Only one click can win, because the row must still be waiting."""
    decided = db.execute(
        update(Proposal)
        .where(
            Proposal.id == proposal_id,
            Proposal.user_id == person.id,
            Proposal.state == "waiting",
            Proposal.expires_at > utc_now(),
        )
        .values(state=state, decided_at=utc_now())
    )
    if decided.rowcount:
        return
    proposal = db.get(Proposal, proposal_id)
    if proposal is None or proposal.user_id != person.id:
        raise ApiError(404, "not_found", "This card does not exist, or it is not yours.")
    message = {
        "approved": "This was already approved.",
        "rejected": "This was already rejected.",
    }.get(proposal.state, "This has expired. Ask the assistant to prepare it again.")
    raise ApiError(409, "wrong_state", message)


def approve(
    engine: Engine, person_id: int, proposal_id: str, edited: dict[str, Any] | None = None
) -> int | None:
    """Marks the proposal and makes the change in one transaction. Returns the event's id."""
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        # The service functions commit. Here that only ends a savepoint, so a failure after it
        # still undoes everything.
        with Session(connection, join_transaction_mode="create_savepoint") as db:
            person = db.get(User, person_id)
            decide(db, person, proposal_id, "approved")
            proposal = db.get(Proposal, proposal_id)
            tool, event_id, version = proposal.tool, proposal.event_id, proposal.event_version
            values = proposal.arguments["values"]
            if edited is not None:
                if tool != "create_event":
                    raise ApiError(422, "validation_failed", "Only a new event can be edited.")
                values = edited
            if tool != "create_event" and event_id is None:
                raise ApiError(404, "not_found", "This event does not exist any more.")
            db.commit()

            used = None
            match tool:
                case "create_event":
                    event = rules.create_event(db, person, with_dates(values), via_assistant=True)
                    event_id = event.id
                    db.execute(
                        update(Proposal).where(Proposal.id == proposal_id).values(event_id=event_id)
                    )
                    db.commit()
                case "update_event":
                    rules.update_event(
                        db, person, event_id, version, with_dates(values), via_assistant=True
                    )
                case "delete_event":
                    rules.delete_event(db, person, event_id, version, via_assistant=True)
                case "review_event" if values["decision"] == "return":
                    rules.return_event(
                        db, person, event_id, version, values["reason"], via_assistant=True
                    )
                case "review_event":
                    rules.approve_event(
                        db,
                        person,
                        event_id,
                        version,
                        values.get("in_charge_id"),
                        values.get("member_ids") or [],
                        via_assistant=True,
                    )
                case "assign_team":
                    rules.set_team(
                        db,
                        person,
                        event_id,
                        version,
                        values["in_charge_id"],
                        values["member_ids"],
                        via_assistant=True,
                    )
                case "upload_document":
                    staged = files.get_staged(db, person, values["staged_file_id"])
                    used = files.files_folder(db) / staged.stored_name
                    if not used.is_file():
                        raise ApiError(404, "not_found", "The attached file is missing.")
                    with used.open("rb") as file:
                        files.add_document(
                            db,
                            person,
                            event_id,
                            file,
                            staged.original_name,
                            values["type"],
                            values.get("participant_count"),
                            via_assistant=True,
                        )
                    db.execute(delete(StagedFile).where(StagedFile.id == staged.id))
                    db.commit()
    if used:
        files.remove_stored(used)
    return None if tool == "delete_event" else event_id


def reject(db: Session, person: User, proposal_id: str) -> None:
    decide(db, person, proposal_id, "rejected")
    db.commit()


def reject_all(db: Session, person: User) -> None:
    """Runs inside the caller's transaction."""
    db.execute(
        update(Proposal)
        .where(Proposal.user_id == person.id, Proposal.state == "waiting")
        .values(state="rejected", decided_at=utc_now())
    )


def link(db: Session, ids: list[str], message_id: int) -> None:
    db.execute(update(Proposal).where(Proposal.id.in_(ids)).values(message_id=message_id))


def current_state(proposal: Proposal) -> str:
    """Counts a card as expired at once, not only after the daily clean-up."""
    late = proposal.state == "waiting" and proposal.expires_at <= utc_now()
    return "expired" if late else proposal.state
