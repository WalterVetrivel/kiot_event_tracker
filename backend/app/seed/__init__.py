"""Fills the database with the demo's sample data."""

import hashlib
import io
import shutil
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app.db import DATABASE_NAME
from app.models import (
    Activity,
    Category,
    Club,
    Department,
    Document,
    Event,
    EventMember,
    ResourcePerson,
    User,
)
from app.seed.documents import sample_documents
from app.seed.events import EVENTS, SampleEvent
from app.seed.files import FILES
from app.seed.people import CATEGORIES, CLUBS, DEPARTMENTS
from app.services.files import files_folder, recognise

# The day the sample data was written for. No sample action is dated after it.
DEMO_DAY = date(2026, 12, 21)


def is_empty(session: Session) -> bool:
    return session.scalar(select(Department.id).limit(1)) is None


def add_sample_data(session: Session) -> None:
    departments: dict[str, Department] = {}
    people: dict[str, User] = {}
    for code, name, hod, faculty in DEPARTMENTS:
        department = departments[code] = Department(code=code, name=name)
        for person in [hod, *faculty]:
            people[person] = User(name=person, email=sample_email(person), department=department)
        session.add(department)
        session.flush()
        department.hod = people[hod]

    clubs = {name: Club(name=name) for name in CLUBS}
    categories = {n: Category(name=n, needs_resource_person=needed) for n, needed in CATEGORIES}
    session.add_all([*clubs.values(), *categories.values()])
    session.flush()

    for sample in EVENTS:
        add_event(session, sample, departments, clubs, categories, people)


def add_event(
    session: Session,
    sample: SampleEvent,
    departments: dict[str, Department],
    clubs: dict[str, Club],
    categories: dict[str, Category],
    people: dict[str, User],
) -> None:
    joined = [departments[code] for code in split(sample.departments)]
    host = joined[0]
    hod = host.hod
    creator = people[sample.added_by] if sample.added_by else hod
    team = [people[name] for name in split(sample.team)]

    added = min(sample.start_date - timedelta(days=30), DEMO_DAY - timedelta(days=3))
    decided = added + timedelta(days=2)
    decided_at = at_nine(decided)
    event = Event(
        title=sample.title,
        start_date=sample.start_date,
        end_date=sample.start_date + timedelta(days=sample.days - 1),
        host_department=host,
        category=categories[sample.category] if sample.category else None,
        venue=sample.venue,
        state=sample.state,
        return_reason=sample.reason,
        creator=creator,
        departments=joined,
        clubs=[clubs[name] for name in split(sample.clubs)],
        members=[
            EventMember(user=person, role="member" if i else "in_charge")
            for i, person in enumerate(team)
        ],
        created_at=at_nine(added),
        updated_at=at_nine(added) if sample.state == "pending" else decided_at,
    )
    session.add(event)
    session.flush()

    def log(action: str, person: User, when: str, after: dict | None = None) -> None:
        session.add(
            Activity(
                event_id=event.id, user_id=person.id, action=action, after=after, created_at=when
            )
        )
        session.flush()  # Keeps the rows in the order they happened.

    log("created", creator, at_nine(added), {"title": event.title})
    if sample.state == "returned":
        log("returned", hod, decided_at, {"reason": sample.reason})
    elif sample.state == "approved" and creator is not hod:
        log("approved", hod, decided_at)
    if team:
        log(
            "team_changed",
            hod,
            decided_at,
            {"in_charge": team[0].name, "members": [person.name for person in team[1:]]},
        )
    add_files(session, event, team)


def add_files(session: Session, event: Event, team: list[User]) -> None:
    """Saves the event's sample files. The app reads their text once it is running."""
    documents = sample_documents(event.title)
    if not documents:
        return
    details = FILES[event.title]
    folder = files_folder(session)
    folder.mkdir(parents=True, exist_ok=True)
    profile = None
    for number, sample in enumerate(documents, start=1):
        kind = recognise(io.BytesIO(sample.content))
        before = sample.type == "circular"
        day = event.start_date - timedelta(days=12) if before else event.end_date
        day = min(day if before else day + timedelta(days=4), DEMO_DAY)
        person = team[number % len(team)]
        stored = folder / f"sample-{event.id:02}-{number}.{kind.ending}"
        stored.write_bytes(sample.content)
        document = Document(
            event_id=event.id,
            type=sample.type,
            original_name=sample.name,
            stored_name=stored.name,
            mime_type=kind.mime_type,
            size_bytes=len(sample.content),
            sha256=hashlib.sha256(sample.content).hexdigest(),
            participant_count=details.participants if sample.type == "attendance" else None,
            uploaded_by=person.id,
            uploaded_at=at_nine(day),
        )
        session.add(document)
        session.flush()
        if sample.type == "profile":
            profile = document
        session.add(
            Activity(
                event_id=event.id,
                user_id=person.id,
                action="file_added",
                after={"type": sample.type, "name": sample.name},
                created_at=at_nine(day),
            )
        )
    for speaker in details.speakers:
        session.add(
            ResourcePerson(
                event_id=event.id,
                name=speaker.name,
                designation=speaker.designation,
                organisation=speaker.organisation,
                type=speaker.type,
                document_id=profile.id if profile else None,
                confirmed_by=None if details.unconfirmed else team[0].id,
            )
        )
        session.flush()


def split(names: str) -> list[str]:
    return [name.strip() for name in names.split(",") if name.strip()]


def sample_email(name: str) -> str:
    """Addresses ending in .example can never receive mail."""
    words = [word for word in name.lower().split() if not word.endswith(".")]
    return ".".join(words) + "@kiot.example"


def at_nine(day: date) -> str:
    """Nine in the morning in India, written in UTC like every other recorded time."""
    return f"{day.isoformat()}T03:30:00Z"


def back_up_database(data_dir: Path) -> Path | None:
    """Copies the database, and the uploaded files into a folder beside the copy."""
    source = data_dir / DATABASE_NAME
    if not source.is_file():
        return None
    folder = data_dir / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"before-reset-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    with closing(sqlite3.connect(source)) as old, closing(sqlite3.connect(target)) as new:
        old.backup(new)
    files = data_dir / "files"
    if files.is_dir():
        shutil.copytree(files, target.with_name(f"{target.stem}-files"))
    return target


def reset(engine: Engine) -> None:
    """Replaces everything in one transaction, so a failure leaves the old data in place."""
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        # Rows point at each other, so links are checked at the end instead of row by row.
        connection.exec_driver_sql("PRAGMA defer_foreign_keys = ON")
        for table in tables(connection):
            connection.execute(text(f'DELETE FROM "{table}"'))
        with Session(connection, join_transaction_mode="rollback_only") as session:
            add_sample_data(session)
            session.commit()


def tables(connection) -> list[str]:
    rows = connection.exec_driver_sql(
        "SELECT name FROM sqlite_schema WHERE type = 'table'"
        " AND name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"
        " AND name NOT LIKE 'chunk\\_search%' ESCAPE '\\' AND name <> 'alembic_version'"
    )
    return [name for (name,) in rows]
