"""Reports list every event that meets the conditions, and say what could not be checked."""

import io
from datetime import date

import docx
import openpyxl
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import reports as routes
from app.main import create_app
from app.models import Event, ResourcePerson
from app.services import report_files, reports
from app.services.reports import Row, SpeakerRow, Verdict
from tests.helpers import CSE, CSE_HOD, DIVYA, KARTHIK, Person, code

LAST_SEMESTER = {"from": "2026-01-01", "to": "2026-06-30", "when": "past"}


@pytest.fixture
def person(read, build_dir) -> Person:
    return Person(create_app(read, build_dir), KARTHIK)


def make(person: Person, question: str = "A question", **conditions) -> dict:
    body = {"question": question, "conditions": conditions}
    response = person.send("POST", "/reports", body)
    assert response.status_code == 201, response.text
    return response.json()


def run(person: Person, **conditions) -> dict:
    report = make(person, **conditions)
    response = person.send("POST", f"/reports/{report['id']}/run")
    assert response.status_code == 202, response.text
    return response.json()


def test_industry_report_matches_the_known_answer(person):
    report = run(person, **LAST_SEMESTER, resource_person_type="industry")
    assert report["status"] == "ready"
    result = report["result"]
    found = [
        (row["title"], row["start_date"], [(p["name"], p["organisation"]) for p in row["people"]])
        for row in result["rows"]
    ]
    assert found == [
        ("Cloud Careers Talk", "2026-01-23", [("Asha Menon", "Example Cloud Ltd")]),
        (
            "Cloud Skills Workshop",
            "2026-02-18",
            [("Asha Menon", "Example Cloud Ltd"), ("Vivek Anand", "Example Cloud Ltd")],
        ),
    ]
    source = result["rows"][0]["people"][0]["source"]
    assert (source["document"], source["page"]) == ("Cloud-Careers-Talk-profile.png", 1)
    # The seminar has no profile, and nobody has confirmed the lecture's speaker.
    assert {(e["title"], e["reason"]) for e in result["not_checked"]} == {
        ("Internet of Things Seminar", "no_profile"),
        ("Lean Manufacturing Guest Lecture", "not_confirmed"),
    }
    assert result["checked"] == result["total"] == 2


@pytest.mark.parametrize(
    "conditions",
    [
        {"department_ids": [CSE], "category_ids": [1], "when": "past"},
        {"missing": "attendance"},
        {"faculty_ids": [DIVYA], "when": "upcoming"},
        {"club_ids": [1, 2]},
    ],
)
def test_conditions_combine(person, conditions):
    """Compares with the same question asked of each event."""
    titles = {row["title"] for row in run(person, **conditions)["result"]["rows"]}
    everything = person.get("/events", page_size=100).json()["items"]

    def meets(event) -> bool:
        team = event["team"]
        ids = {
            "department_ids": {d["id"] for d in event["departments"]},
            "club_ids": {c["id"] for c in event["clubs"]},
            "category_ids": {event["category"]["id"]} if event["category"] else set(),
            "faculty_ids": {p["id"] for p in [*team["members"], team["in_charge"]] if p},
        }
        return (
            event["state"] == "approved"
            and conditions.get("when") in (None, event["when"])
            and all(ids[n] & set(v) for n, v in conditions.items() if n in ids)
            and ("missing" not in conditions or event["files"][conditions["missing"]] == "missing")
        )

    assert titles == {event["title"] for event in everything if meets(event)}
    assert titles


def test_only_events_the_person_may_see(person, read):
    with Session(read) as db:
        event = db.scalar(select(Event).where(Event.title == "Cloud Careers Talk"))
        event.state = "pending"
        db.commit()
    report = run(person, **LAST_SEMESTER, resource_person_type="industry")
    assert [row["title"] for row in report["result"]["rows"]] == ["Cloud Skills Workshop"]


def test_reports_are_private_and_can_run_again(person, read, build_dir):
    report = run(person, **LAST_SEMESTER, resource_person_type="industry")
    path = f"/reports/{report['id']}"
    other = Person(create_app(read, build_dir), CSE_HOD)
    for response in (
        other.get(path),
        other.send("POST", f"{path}/run"),
        other.send("DELETE", path),
    ):
        assert code(response) == (404, "not_found")
    assert other.get("/reports").json() == []

    with Session(read) as db:
        lecture = db.scalar(select(ResourcePerson).where(ResourcePerson.name == "Prabhu Shankar"))
        lecture.confirmed_by = KARTHIK
        db.commit()
    again = person.send("POST", f"{path}/run").json()
    assert len(again["result"]["rows"]) == 3
    changed = {"conditions": {**LAST_SEMESTER, "resource_person_type": "government"}}
    again = person.send("POST", f"{path}/run", changed).json()
    assert {row["title"] for row in again["result"]["rows"]} == {"Women in Engineering Meet"}
    assert person.get("/reports").json()[0]["found"] == 1
    assert person.send("DELETE", path).status_code == 204
    assert person.get("/reports").json() == []


def test_wrong_conditions_are_refused(person):
    wrong = [
        {"from": "2026-06-30", "to": "2026-01-01"},
        {"department_ids": [999]},
        {"resource_person_type": "alien"},
        {"nonsense": 1},
    ]
    for conditions in wrong:
        response = person.send("POST", "/reports", {"question": "Why?", "conditions": conditions})
        assert code(response) == (422, "validation_failed")


# Conditions that only the files can answer


class StandInChecker:
    attendance = False

    def __init__(self, answers) -> None:
        self.answers = answers
        self.asked = []

    def check(self, condition, event, passages):
        self.asked.append(event)
        assert all(p.type != "attendance" for p in passages)
        return self.answers(event, passages)


@pytest.fixture
def checked(person, monkeypatch):
    """Runs a report with a stand-in for the model, in the same thread."""

    class Now:
        def __init__(self, target, args, daemon) -> None:
            self.start = lambda: target(*args)

    monkeypatch.setattr(routes.threading, "Thread", Now)

    def go(answers, **conditions):
        checker = StandInChecker(answers)
        monkeypatch.setattr(routes, "checker_for", lambda _: checker)
        report = run(person, **LAST_SEMESTER, text_condition="asked for more time", **conditions)
        return person.get(f"/reports/{report['id']}").json(), checker

    return go


def test_text_condition_keeps_only_quoted_events(checked):
    def answers(event, passages):
        report = next((p for p in passages if p.type == "report"), None)
        if event == "Cloud Skills Workshop":
            return Verdict(True, report, "Students asked for a longer session,")
        if event == "Technical Symposium 2026":
            return Verdict(True, report, "Everybody wanted a longer session")  # Made up
        return Verdict(False)

    report, checker = checked(answers)
    result = report["result"]
    assert [row["title"] for row in result["rows"]] == ["Cloud Skills Workshop"]
    source = result["rows"][0]["source"]
    assert source["quote"] == "Students asked for a longer session,"
    assert source["document"] == "Cloud-Skills-Workshop-report.docx"
    not_checked = {e["title"]: e["reason"] for e in result["not_checked"]}
    assert not_checked == {"Technical Symposium 2026": "not_quoted"}
    assert result["checked"] == result["total"] - 1 == len(checker.asked) - 1


def test_a_limit_lists_the_rest_as_not_checked(checked):
    asked = []

    def answers(event, passages):
        asked.append(event)
        if len(asked) == 3:
            return Verdict(False, problem="ai_limit", stop=True)
        return Verdict(False)

    report, checker = checked(answers)
    assert report["status"] == "ready"
    assert len(checker.asked) == 3
    result = report["result"]
    assert result["checked"] == 2
    assert len(result["not_checked"]) == result["total"] - 2
    assert {e["reason"] for e in result["not_checked"]} == {"ai_limit"}


def test_text_condition_needs_a_model(person):
    report = make(person, **LAST_SEMESTER, text_condition="asked for more time")
    response = person.send("POST", f"/reports/{report['id']}/run")
    assert code(response) == (503, "ai_unavailable")
    assert person.get(f"/reports/{report['id']}").json()["status"] == "draft"
    body = {**LAST_SEMESTER, "text_condition": "x"}
    assert person.send("POST", "/reports/count", body).json()["events"] > 5


def test_a_stopped_app_does_not_leave_reports_running(person, read):
    report = make(person)
    with Session(read) as db:
        db.get(reports.Report, report["id"]).status = "running"
        db.commit()
    assert code(person.send("POST", f"/reports/{report['id']}/run")) == (409, "wrong_state")
    reports.stop_unfinished(read)
    after = person.get(f"/reports/{report['id']}").json()
    assert (after["status"], after["result"]["error"]) == (
        "failed",
        "The app was stopped. Run it again.",
    )
    assert person.send("POST", f"/reports/{report['id']}/run").json()["status"] == "ready"


# Files


def test_word_and_excel(person):
    report = run(person, **LAST_SEMESTER, resource_person_type="industry")
    path = f"/reports/{report['id']}/file"
    excel = person.get(path, format="xlsx")
    assert "A%20question.xlsx" in excel.headers["content-disposition"]
    book = openpyxl.load_workbook(io.BytesIO(excel.content))
    assert book.sheetnames == ["Report", "Could not be checked", "About"]
    rows = list(book["Report"].iter_rows(values_only=True))
    assert rows[0][0] == "Event"
    assert [(row[0], row[4]) for row in rows[1:]] == [
        ("Cloud Careers Talk", "Asha Menon"),
        ("Cloud Skills Workshop", "Asha Menon"),
        ("Cloud Skills Workshop", "Vivek Anand"),
    ]
    assert rows[1][-1] == "Cloud-Careers-Talk-profile.png, page 1"

    word = docx.Document(io.BytesIO(person.get(path, format="docx").content))
    assert word.tables[0].cell(1, 0).text == "Cloud Careers Talk"
    assert word.tables[1].cell(1, 2).text == "No resource person profile"
    assert code(person.get(path, format="pdf")) == (422, "validation_failed")


def test_a_draft_has_no_file(person):
    path = f"/reports/{make(person)['id']}/file"
    assert code(person.get(path, format="docx")) == (409, "wrong_state")


def test_formulas_and_odd_characters_stay_text():
    row = Row(
        event_id=1,
        title="=HYPERLINK(1)",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 2),
        department="CSE",
        departments=["CSE"],
        people=[
            SpeakerRow(
                name="+A\x0b1", designation=None, organisation="@x", type="other", source=None
            )
        ],
        missing=[],
        source=None,
    )
    result = reports.Result(rows=[row])
    book = openpyxl.load_workbook(
        io.BytesIO(report_files.as_excel("=1+1", ["-2"], "today", result))
    )
    cells = [cell for sheet in book for line in sheet.iter_rows() for cell in line if cell.value]
    assert "=HYPERLINK(1)" in [cell.value for cell in cells]
    assert {cell.data_type for cell in cells} == {"s"}
    assert report_files.as_word("=1+1\x00", ["-2"], "today", result)
