from datetime import timedelta

import pytest

from app.dates import academic_year, today
from tests.helpers import (
    ANITHA,
    ARUN,
    CSE,
    CSE_HOD,
    DIVYA,
    EEE_HOD,
    IT,
    IT_HOD,
    KARTHIK,
    SURESH,
    code,
)


def test_a_new_event_waits_for_the_hod(people) -> None:
    event = people(KARTHIK).add("Robotics Workshop", club_ids=[4])
    assert event["state"] == "pending"
    assert event["host_department"] == {"id": 1, "name": "CSE"}
    assert event["clubs"] == [{"id": 4, "name": "SCINTEL"}]
    assert event["hod"]["name"] == "Mr. T. Karthikeyan"
    assert event["team"] == {"in_charge": None, "members": []}
    assert set(event["files"].values()) == {"not_due"}
    assert event["when"] == "upcoming"

    queue = people(CSE_HOD).get("/events/queue").json()
    assert event["id"] in [item["id"] for item in queue["to_approve"]]
    assert "Robotics Workshop" in people(KARTHIK).titles(scope="sent")
    assert "Robotics Workshop" not in people(DIVYA).titles()
    assert code(people(KARTHIK).get("/events/queue")) == (403, "not_allowed")


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"title": "  ab "}, "title"),
        ({"title": "x" * 201}, "title"),
        ({"start_date": "soon"}, "start_date"),
        ({"end_date": "2020-01-01"}, "end_date"),
        ({"start_date": "0202-01-01"}, "start_date"),
        ({"department_ids": []}, "department_ids"),
        ({"department_ids": [IT]}, "department_ids"),
        ({"department_ids": [CSE, 99]}, "department_ids"),
        ({"club_ids": [99]}, "club_ids"),
    ],
)
def test_mistakes_are_named_by_field(people, change: dict, field: str) -> None:
    day = today().isoformat()
    body = {"title": "Workshop", "start_date": day, "end_date": day, "department_ids": [CSE]}
    response = people(KARTHIK).send("POST", "/events", body | change)
    assert code(response) == (422, "validation_failed")
    assert list(response.json()["error"]["fields"]) == [field]
    assert "Workshop" not in people(KARTHIK).titles(scope="sent")


def test_two_people_editing_one_event(people) -> None:
    hod, karthik = people(CSE_HOD), people(KARTHIK)
    event = karthik.add()
    path = f"/events/{event['id']}"
    first = hod.send("PATCH", path, {"version": 1, "venue": "Main Auditorium"}).json()
    assert first["version"] == 2

    late = karthik.send("PATCH", path, {"version": 1, "title": "My new title"})
    assert code(late) == (409, "version_conflict")
    current = late.json()["error"]["current"]
    assert (current["version"], current["venue"]) == (2, "Main Auditorium")
    assert current["can"] == ["edit", "delete"]
    assert karthik.event(event["id"])["title"] == "Test event"


@pytest.mark.parametrize("change", [{"club_ids": [4]}, {"department_ids": [CSE, IT]}])
def test_changing_only_a_list_also_moves_the_version(people, change: dict) -> None:
    event = people(KARTHIK).add()
    changed = people(KARTHIK).send("PATCH", f"/events/{event['id']}", {"version": 1, **change})
    assert changed.json()["version"] == 2


def test_the_activity_log_shows_what_changed(people) -> None:
    hod = people(CSE_HOD)
    event = hod.add()
    path = f"/events/{event['id']}"
    changes = {"version": 1, "venue": "Main Auditorium", "category_id": 1, "title": "Test event"}
    changed = hod.send("PATCH", path, changes).json()
    latest = changed["activity"][0]
    assert latest["action"] == "updated"
    assert latest["by"]["name"] == "Mr. T. Karthikeyan"
    assert latest["before"] == {"category": None, "venue": None}
    assert latest["after"] == {"category": "Workshop", "venue": "Main Auditorium"}

    # Saving without a change leaves the event and its log alone.
    same = hod.send("PATCH", path, {"version": 2, "venue": "Main Auditorium"}).json()
    assert same["version"] == 2 and len(same["activity"]) == 2
    assert hod.send("PATCH", path, {"version": 2, "venue": ""}).json()["venue"] is None
    assert hod.send("PATCH", path, {"version": 3, "title": None}).status_code == 422


def test_approving_with_a_team(people) -> None:
    event = people(KARTHIK).add()
    path = f"/events/{event['id']}"
    hod = people(CSE_HOD)
    response = hod.send("POST", f"{path}/approve", {"version": 1, "member_ids": [ARUN]})
    assert code(response) == (422, "validation_failed")
    assert hod.event(event["id"])["state"] == "pending"

    body = {"version": 1, "in_charge_id": DIVYA, "member_ids": [ARUN, DIVYA, SURESH]}
    approved = hod.send("POST", f"{path}/approve", body).json()
    assert approved["state"] == "approved" and approved["version"] > 1
    assert approved["team"]["in_charge"]["name"] == "Divya Natarajan"
    assert [m["name"] for m in approved["team"]["members"]] == ["Arun Prakash", "Suresh Babu"]
    assert "Test event" in people(SURESH).titles(scope="mine")
    # The person who added it is not on the team, so it is not one of their events.
    assert "Test event" not in people(KARTHIK).titles(scope="mine")


def test_changing_the_team(people) -> None:
    hod, divya = people(CSE_HOD), people(DIVYA)
    event = hod.add()
    path = f"/events/{event['id']}/team"
    assert event["id"] in [e["id"] for e in hod.get("/events/queue").json()["to_allocate"]]

    team = {"version": 1, "in_charge_id": DIVYA, "member_ids": [ARUN]}
    assert hod.send("PUT", path, team).json()["version"] == 2
    assert event["id"] not in [e["id"] for e in hod.get("/events/queue").json()["to_allocate"]]

    # The in-charge chooses members, but cannot replace themselves.
    swap = {"version": 2, "in_charge_id": ARUN, "member_ids": [DIVYA]}
    assert code(divya.send("PUT", path, swap)) == (403, "not_allowed")
    members = {"version": 2, "in_charge_id": DIVYA, "member_ids": [ARUN, ANITHA]}
    assert divya.send("PUT", path, members).json()["version"] == 3

    # The HOD can swap the in-charge with a member.
    changed = hod.send("PUT", path, swap | {"version": 3}).json()
    assert changed["team"]["in_charge"]["id"] == ARUN
    assert changed["team"]["members"] == [{"id": DIVYA, "name": "Divya Natarajan"}]
    assert changed["activity"][0]["before"]["in_charge"] == "Divya Natarajan"

    assert code(hod.send("PUT", path, swap | {"version": 3})) == (409, "version_conflict")
    nobody = {"version": 4, "in_charge_id": 99, "member_ids": []}
    assert hod.send("PUT", path, nobody).status_code == 422


def test_faculty_counts_are_for_one_academic_year(people) -> None:
    hod = people(CSE_HOD)

    def count(year: int) -> int:
        rows = hod.get("/faculty", academic_year=year).json()
        return next(row["event_count"] for row in rows if row["id"] == KARTHIK)

    # Web Development Bootcamp, Python for Data Analysis and Cloud Careers Talk
    assert count(2025) == 3
    event = hod.add()
    year = academic_year(today() + timedelta(days=30))
    before = count(year)
    team = {"version": 1, "in_charge_id": KARTHIK, "member_ids": []}
    hod.send("PUT", f"/events/{event['id']}/team", team)
    assert count(year) == before + 1
    hod.send("DELETE", f"/events/{event['id']}?version=2")
    assert count(year) == before


def test_new_names_are_added_once(people) -> None:
    karthik = people(KARTHIK)
    found = karthik.send("POST", "/clubs", {"name": " scintel "})
    assert found.status_code == 200 and found.json() == {"id": 4, "name": "SCINTEL"}
    added = karthik.send("POST", "/clubs", {"name": "Robotics   Club"})
    assert added.status_code == 201 and added.json()["name"] == "Robotics Club"
    assert karthik.send("POST", "/clubs", {"name": "ROBOTICS CLUB"}).json() == added.json()

    by_code = karthik.send("POST", "/departments", {"name": "cse"})
    by_name = karthik.send("POST", "/departments", {"name": "information technology"})
    assert (by_code.status_code, by_code.json()["id"]) == (200, CSE)
    assert (by_name.status_code, by_name.json()["id"]) == (200, IT)
    new = karthik.send("POST", "/departments", {"name": "MBA"})
    assert new.status_code == 201
    joint = karthik.add(department_ids=[CSE, new.json()["id"]])
    assert [d["name"] for d in joint["departments"]] == ["CSE", "MBA"]
    assert karthik.send("POST", "/clubs", {"name": " "}).status_code == 422


# Finding events


def test_each_person_sees_their_own_events(people) -> None:
    year = {"academic_year": 2025}
    assert set(people(DIVYA).titles(scope="mine", **year)) == {
        "Web Development Bootcamp",
        "Cloud Skills Workshop",
        "Women in Engineering Meet",
    }
    joined = people(IT_HOD).titles(scope="department", **year)
    assert set(joined) == {
        "Web Development Bootcamp",
        "Network Fundamentals Workshop",
        "Cloud Skills Workshop",
        "Technical Symposium 2026",
        "Database Design with Oracle",
    }
    assert len(people(ANITHA).titles(**year)) == 14


@pytest.mark.parametrize(
    ("words", "title"),
    [
        ("lean MANUFACTURING", "Lean Manufacturing Guest Lecture"),
        ("structures", "Bridge Design Contest"),
        ("cisco network", "Network Fundamentals Workshop"),
        ("mechanical sathya", "Lean Manufacturing Guest Lecture"),
        ("prakash visit", "Visit to Mettur Thermal Power Station"),
        ("opening-slides", "Smart Campus Hackathon"),
    ],
)
def test_search_covers_every_named_field(people, words: str, title: str) -> None:
    assert title in people(ANITHA).titles(q=words, when="past")


def test_symbols_in_a_search_are_ordinary_letters(people) -> None:
    assert people(ANITHA).titles(q="%") == []
    assert people(ANITHA).titles(q="_") == []
    assert people(ANITHA).titles(q="'; DROP") == []


def test_filters_combine(people) -> None:
    someone = people(ANITHA)
    year = {"academic_year": 2025}
    assert set(someone.titles(club=1, **year)) == {"Cloud Careers Talk", "Cloud Skills Workshop"}
    assert someone.titles(club=1, faculty=DIVYA, **year) == ["Cloud Skills Workshop"]
    assert someone.titles(club=1, faculty=DIVYA, department=2, **year) == []
    assert someone.titles(category=6, **year) == ["Technical Symposium 2026"]
    assert someone.titles(missing="circular", **year) == ["Database Design with Oracle"]
    assert set(someone.titles(missing="any", **year)) == {
        "Network Fundamentals Workshop",
        "Blood Donation Camp",
        "Internet of Things Seminar",
        "Database Design with Oracle",
    }


def test_sorting(people) -> None:
    hod = people(CSE_HOD)
    for title, days in (("Later", 40), ("Sooner", 20), ("Just over", -2), ("Long over", -9)):
        hod.add(title, days)
    order = [t for t in hod.titles(scope="department") if t in ("Later", "Sooner")]
    assert order == ["Sooner", "Later"]
    assert hod.titles(scope="department", when="past")[:1] == ["Just over"]
    by_name = hod.titles(academic_year=2025, sort="title")
    assert by_name == sorted(by_name, key=str.lower)
    # These have no files at all, so more are missing than for any sample event.
    assert hod.titles(sort="missing")[:2] == ["Just over", "Long over"]


def test_pages(people) -> None:
    hod = people(CSE_HOD)
    first = hod.get("/events", academic_year=2025, page_size=10).json()
    second = hod.get("/events", academic_year=2025, page_size=10, page=2).json()
    assert (first["total"], len(first["items"]), len(second["items"])) == (14, 10, 4)
    assert not {e["id"] for e in first["items"]} & {e["id"] for e in second["items"]}
    assert hod.get("/events", page_size=101).status_code == 422


def test_an_event_is_past_only_after_its_last_day(people) -> None:
    hod = people(CSE_HOD)
    assert hod.add("Ends today", -1, 2)["when"] == "upcoming"
    assert hod.add("Ended yesterday", -2, 2)["when"] == "past"


def test_years_with_events(people) -> None:
    years = people(CSE_HOD).get("/academic-years").json()
    assert {2025, 2026, academic_year(today())} <= set(years)
    assert years == sorted(years, reverse=True)


def test_the_calendar_finds_events_that_touch_the_dates(people) -> None:
    hod, karthik = people(CSE_HOD), people(KARTHIK)

    def titles(person, first: str, last: str, scope: str) -> list[str]:
        found = person.get("/calendar", **{"from": first, "to": last, "scope": scope}).json()
        return [event["title"] for event in found]

    # 2 to 6 November 2026
    assert titles(hod, "2026-11-06", "2026-11-19", "department") == ["Research Paper Writing FDP"]
    assert titles(hod, "2026-11-07", "2026-11-19", "department") == []
    assert titles(people(EEE_HOD), "2026-11-02", "2026-11-02", "department") == []
    assert titles(people(EEE_HOD), "2026-11-02", "2026-11-02", "all") != []

    day = (today() + timedelta(days=30)).isoformat()
    karthik.add("Waiting")
    assert "Waiting" in titles(karthik, day, day, "mine")
    assert "Waiting" in titles(hod, day, day, "department")
    assert "Waiting" not in titles(people(DIVYA), day, day, "all")
    assert hod.get("/calendar", **{"from": "2020-01-01", "to": "2026-01-01"}).status_code == 422


def test_the_events_of_one_day(people) -> None:
    hod = people(CSE_HOD)

    def titles(day: str) -> list[str]:
        found = hod.get(f"/calendar/{day}", scope="department").json()
        return [event["title"] for event in found]

    assert titles("2026-11-06") == ["Research Paper Writing FDP"]
    assert titles("2026-11-07") == []
    assert hod.get("/calendar/2026-02-30").status_code == 422


def test_the_events_of_one_person_by_role(people) -> None:
    def ids(**role: str) -> set[int]:
        found = people(CSE_HOD).get("/events", faculty=DIVYA, page_size=100, **role).json()
        for event in found["items"]:
            leads = (event["team"]["in_charge"] or {}).get("id") == DIVYA
            assert not role or leads == (role["role"] == "in_charge")
        return {event["id"] for event in found["items"]}

    leading, helping = ids(role="in_charge"), ids(role="member")
    assert leading and helping
    assert leading | helping == ids()


def test_everything_needs_a_signed_in_person(client) -> None:
    for path in ("/events", "/events/1", "/events/queue", "/clubs", "/faculty", "/documents/1"):
        assert client.get(f"/api{path}").status_code == 401, path
