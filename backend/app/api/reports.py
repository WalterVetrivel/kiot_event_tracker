import re
import threading
from datetime import datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, StringConstraints

from app.api.deps import Database, SignedIn
from app.assistant.models import model_for
from app.assistant.reading import ModelChecker
from app.dates import INDIA, in_words
from app.errors import ApiError
from app.models import Report, User
from app.services import report_files, reports
from app.services.files import OFFICE
from app.services.reports import Conditions, Result

router = APIRouter(prefix="/reports", tags=["reports"])

QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)
]


class NewReport(BaseModel):
    question: QuestionText
    conditions: Conditions = Conditions()


class Run(BaseModel):
    """Leave the conditions out to run the report again as it is."""

    conditions: Conditions | None = None


class ReportSummary(BaseModel):
    id: int
    question: str
    status: Literal["draft", "running", "ready", "failed"]
    created_at: str
    finished_at: str | None
    found: int | None


class ReportOut(ReportSummary):
    conditions: Conditions
    in_words: list[str]
    result: Result | None


class Count(BaseModel):
    events: int


def summary(report: Report) -> dict[str, Any]:
    ready = report.status == "ready" and report.result
    return {
        "id": report.id,
        "question": report.question,
        "status": report.status,
        "created_at": report.created_at,
        "finished_at": report.finished_at,
        "found": len(report.result["rows"]) if ready else None,
    }


def describe(db: Database, report: Report) -> ReportOut:
    wanted = Conditions.model_validate(report.conditions)
    return ReportOut(
        **summary(report),
        conditions=wanted,
        in_words=reports.conditions_in_words(db, wanted),
        result=Result.model_validate(report.result) if report.result else None,
    )


@router.get("")
def list_reports(db: Database, person: SignedIn) -> list[ReportSummary]:
    return [ReportSummary(**summary(report)) for report in reports.saved_reports(db, person)]


@router.post("", status_code=201)
def add_report(db: Database, person: SignedIn, body: NewReport) -> ReportOut:
    return describe(db, reports.create_report(db, person, body.question, body.conditions))


@router.post("/count")
def count_events(db: Database, person: SignedIn, body: Conditions) -> Count:
    """How many events meet the conditions, before their files are read. A text condition
    takes one request to the model for each of them."""
    return Count(events=reports.count_events(db, person, body))


@router.get("/{report_id}")
def read_report(db: Database, person: SignedIn, report_id: int) -> ReportOut:
    return describe(db, reports.get_report(db, person, report_id))


@router.delete("/{report_id}", status_code=204)
def delete_report(db: Database, person: SignedIn, report_id: int) -> None:
    db.delete(reports.get_report(db, person, report_id))
    db.commit()


@router.post("/{report_id}/run", status_code=202)
def run_report(
    request: Request, db: Database, person: SignedIn, report_id: int, body: Run | None = None
) -> ReportOut:
    """Without a text condition the result is ready at once."""
    wanted = body.conditions if body else None
    current = wanted or Conditions.model_validate(
        reports.get_report(db, person, report_id).conditions
    )
    checker = checker_for(person) if current.text_condition else None
    report = reports.start_report(db, person, report_id, wanted)
    engine = request.app.state.engine
    if checker:
        threading.Thread(
            target=reports.run_report, args=[engine, report_id, checker], daemon=True
        ).start()
    else:
        db.rollback()
        reports.run_report(engine, report_id)
        db.refresh(report)
    return describe(db, report)


def checker_for(person: User) -> ModelChecker:
    return ModelChecker(model_for(person))


@router.get("/{report_id}/file", response_class=Response)
def save_report(
    db: Database,
    person: SignedIn,
    report_id: int,
    format: Annotated[Literal["docx", "xlsx"], Query()],
) -> Response:
    report = reports.get_report(db, person, report_id)
    if report.status != "ready":
        raise ApiError(409, "wrong_state", "Run the report first.")
    made, kind = {
        "docx": (report_files.as_word, f"{OFFICE}.wordprocessingml.document"),
        "xlsx": (report_files.as_excel, f"{OFFICE}.spreadsheetml.sheet"),
    }[format]
    content = made(
        report.question,
        reports.conditions_in_words(db, Conditions.model_validate(report.conditions)),
        in_words(datetime.fromisoformat(report.finished_at).astimezone(INDIA).date()),
        Result.model_validate(report.result),
    )
    name = re.sub(r"[^\w \-]", "", report.question).strip()[:80] or "Report"
    return Response(
        content,
        media_type=kind,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}.{format}",
            "Cache-Control": "no-store",
        },
    )
