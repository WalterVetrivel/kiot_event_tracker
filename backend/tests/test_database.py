import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.db import DATABASE_NAME, make_engine, update_tables
from app.models import Activity, Base, Club, Department, Event, User
from app.seed import add_sample_data, back_up_database, is_empty, reset

DEMO_DAY = date(2026, 12, 22)


@pytest.fixture
def engine(tmp_path: Path):
    engine = make_engine(tmp_path / "data")
    update_tables(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def seeded(engine: Engine) -> Engine:
    with Session(engine) as session, session.begin():
        add_sample_data(session)
    return engine


def contents(engine: Engine) -> dict[str, list]:
    with engine.connect() as connection:
        return {
            name: connection.execute(text(f'SELECT * FROM "{name}"')).all()
            for name in inspect(engine).get_table_names()
            if not name.startswith("chunk_search")
        }


def test_classes_match_the_tables(engine: Engine) -> None:
    database = inspect(engine)
    for table in Base.metadata.sorted_tables:
        real = {c["name"]: c["nullable"] for c in database.get_columns(table.name)}
        described = {c.name: c.nullable for c in table.columns}
        # SQLite reports primary keys as nullable, although they cannot be empty here.
        keys = {c.name for c in table.primary_key}
        assert real.keys() == described.keys(), table.name
        for column in real.keys() - keys:
            assert real[column] == described[column], f"{table.name}.{column}"


def test_updating_twice_is_harmless(seeded: Engine) -> None:
    before = contents(seeded)
    update_tables(seeded)
    assert contents(seeded) == before


EVENT = (
    "INSERT INTO events (title, start_date, end_date, host_department_id, created_by, version,"
    " state, return_reason) VALUES "
)


@pytest.mark.parametrize(
    "statement",
    [
        EVENT + "('Ends before it starts', '2027-02-02', '2027-02-01', 1, 1, 1, 'pending', NULL)",
        EVENT + "('No reason given', '2027-02-02', '2027-02-02', 1, 1, 1, 'returned', NULL)",
        EVENT + "('Unknown state', '2027-02-02', '2027-02-02', 1, 1, 1, 'lost', NULL)",
        EVENT + "('Unknown host', '2027-02-02', '2027-02-02', 99, 1, 1, 'pending', NULL)",
        EVENT + "('  ', '2027-02-02', '2027-02-02', 1, 1, 1, 'pending', NULL)",
        "INSERT INTO clubs (name) VALUES ('scintel')",
        "INSERT INTO departments (code, name) VALUES ('cse', 'Again')",
        "INSERT INTO event_members (event_id, user_id, role) VALUES (1, 20, 'in_charge')",
        "INSERT INTO documents (event_id, type, original_name, stored_name, mime_type, size_bytes,"
        " sha256, participant_count, uploaded_by)"
        " VALUES (1, 'report', 'a', 'a', 'a', 1, 'a', 40, 1)",
    ],
)
def test_bad_data_is_refused(seeded: Engine, statement: str) -> None:
    with seeded.connect() as connection, pytest.raises(IntegrityError):
        connection.execute(text(statement))


def test_two_people_editing_one_event(seeded: Engine) -> None:
    with Session(seeded) as first, Session(seeded) as second:
        mine, theirs = first.get(Event, 1), second.get(Event, 1)
        assert mine and theirs and mine.version == 1
        mine.title = "Changed first"
        first.commit()
        assert mine.version == 2
        theirs.title = "Changed second"
        with pytest.raises(StaleDataError):
            second.commit()


def test_file_text_search_follows_the_passages(seeded: Engine) -> None:
    found = text("SELECT count(*) FROM chunk_search WHERE chunk_search MATCH 'robot'")
    with seeded.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO documents (id, event_id, type, original_name, stored_name, mime_type,"
                " size_bytes, sha256, uploaded_by)"
                " VALUES (1, 1, 'report', 'a', 'a', 'a', 1, 'b', 1)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO document_chunks (document_id, page, position, text, embedding)"
                " VALUES (1, 1, 0, 'Students built robots', x'00')"
            )
        )
        assert connection.scalar(found) == 1
        connection.execute(text("DELETE FROM documents"))
        assert connection.scalar(found) == 0


def test_missing_files_follow_the_category(seeded: Engine) -> None:
    with seeded.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT e.title, group_concat(m.type) FROM missing_documents m"
                " JOIN events e ON e.id = m.event_id GROUP BY e.id"
            )
        )
        missing = {title: set(types.split(",")) for title, types in rows}
    assert missing["Web Development Bootcamp"] == {"circular", "profile", "attendance", "report"}
    assert missing["Project Expo 2026"] == {"circular", "attendance", "report"}
    assert "Weekend Coding Marathon" not in missing


def test_sample_lists(seeded: Engine) -> None:
    with Session(seeded) as session:
        departments = session.scalars(select(Department)).all()
        assert [d.code for d in departments] == (
            ["CSE", "EEE", "ECE", "Mech", "Civil", "IT", "CSBS", "AI&DS", "ECX"]
        )
        assert departments[0].hod and departments[0].hod.name == "Mr. T. Karthikeyan"
        assert all(d.hod and d.hod.department_id == d.id for d in departments)
        people = session.scalars(select(User)).all()
        assert len(people) == 28
        assert all(p.email.endswith("@kiot.example") for p in people)
        assert len(session.scalars(select(Club)).all()) == 8


def test_sample_events_cover_every_case(seeded: Engine) -> None:
    with Session(seeded) as session:
        events = session.scalars(select(Event)).all()
        assert len(events) == 45
        assert len({e.title for e in events}) == 45
        hosted = Counter(e.host_department.code for e in events)
        assert len(hosted) == 9 and min(hosted.values()) >= 3
        assert {c.name for e in events for c in e.clubs} == {
            c.name for c in session.scalars(select(Club))
        }
        for event in events:
            assert date(2025, 7, 1) <= event.start_date <= event.end_date <= date(2027, 6, 30)
            assert event.host_department in event.departments
            assert not event.members or event.state == "approved"

        past = [e for e in events if e.end_date < DEMO_DAY]
        assert past and all(e.members for e in past)
        assert {e.state for e in events} == {"pending", "returned", "approved"}
        assert any(e.state == "approved" and not e.members for e in events)

        actions = session.scalars(select(Activity)).all()
        assert all(a.created_at < "2026-12-22" for a in actions)
        assert {a.event_id for a in actions} == {e.id for e in events}


def test_reset_gives_the_same_data_every_time(seeded: Engine) -> None:
    original = contents(seeded)
    with seeded.begin() as connection:
        connection.execute(text("UPDATE events SET title = 'Changed'"))
        connection.execute(text("INSERT INTO clubs (name) VALUES ('Extra')"))
    reset(seeded)
    assert contents(seeded) == original


def test_failed_reset_keeps_the_old_data(seeded: Engine, monkeypatch) -> None:
    original = contents(seeded)

    def fail(session: Session) -> None:
        raise RuntimeError

    monkeypatch.setattr("app.seed.add_sample_data", fail)
    with pytest.raises(RuntimeError):
        reset(seeded)
    assert contents(seeded) == original


def test_backup_holds_the_old_data(seeded: Engine, tmp_path: Path) -> None:
    backup = back_up_database(tmp_path / "data")
    assert backup and backup.parent == tmp_path / "data" / "backups"
    reset(seeded)
    with closing(sqlite3.connect(backup)) as copy:
        assert copy.execute("SELECT count(*) FROM events").fetchone() == (45,)
    assert back_up_database(tmp_path) is None
    assert not (tmp_path / DATABASE_NAME).exists()


def test_empty_database_is_recognised(engine: Engine) -> None:
    with Session(engine) as session:
        assert is_empty(session)
        add_sample_data(session)
        assert not is_empty(session)
