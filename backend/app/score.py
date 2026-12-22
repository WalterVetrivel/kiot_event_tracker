"""`python -m app.score` asks the assistant 20 questions and checks each answer and its source.

It uses its own copy of the sample data, so nothing in the app changes. The date is held at
22 December 2026, which the sample events were made for.
"""

import argparse
import asyncio
import re
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import app.dates

app.dates.today = lambda: date(2026, 12, 22)  # Before the other modules take it from there.

# ruff: disable[E402]
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.assistant import chat
from app.assistant.models import local_models
from app.config import get_settings
from app.db import make_engine, update_tables
from app.errors import ApiError
from app.models import ChatMessage, Event, Report, User
from app.seed import add_sample_data
from app.services import reading, search
from app.services.meaning import meaning

# ruff: enable[E402]

PASS_MARK = 18
LONGEST_WAIT = 15 * 60
HOD = "Mr. T. Karthikeyan"


@dataclass(frozen=True)
class Question:
    text: str
    # Every one of these patterns must be in the answer.
    words: Sequence[str] = ()
    # The event that must be among the sources.
    source: str | None = None
    # What the report must look for, when the question needs one.
    report: dict[str, Any] = field(default_factory=dict)


QUESTIONS = [
    Question(
        "How many people attended the Cloud Skills Workshop?", ["72"], "Cloud Skills Workshop"
    ),
    Question(
        "Who is the in-charge of the Technical Symposium 2027?",
        ["Arun Prakash"],
        "Technical Symposium 2027",
    ),
    Question("Where was the Blood Donation Camp held?", ["Seminar Hall 1"], "Blood Donation Camp"),
    Question(
        "When is the Mobile App Design Sprint?", [r"22\D.*(Jan|2027)"], "Mobile App Design Sprint"
    ),
    Question(
        "Which clubs are part of the Pongal Celebration?", ["Synergy Squad"], "Pongal Celebration"
    ),
    Question(
        "Which files does the Project Expo 2026 lack?",
        ["attendance", "report"],
        "Project Expo 2026",
    ),
    Question(
        "Which events are waiting for my approval?",
        ["Git and GitHub Basics", "Open Source Contribution Day"],
        "Git and GitHub Basics",
    ),
    Question(
        "Why was the Weekend Coding Marathon sent back?",
        ["internal assessment"],
        "Weekend Coding Marathon",
    ),
    Question(
        "Which events in the academic year 2026-27 is Suresh Babu the in-charge of?",
        ["Cybersecurity Awareness Session"],
        "Cybersecurity Awareness Session",
    ),
    Question(
        "What did students ask for after the Bridge Design Contest?",
        ["marks"],
        "Bridge Design Contest",
    ),
    Question(
        "How many units of blood did the Blood Donation Camp collect?",
        ["118"],
        "Blood Donation Camp",
    ),
    Question(
        "What won first prize at the Smart Campus Hackathon?",
        ["water tank"],
        "Smart Campus Hackathon",
    ),
    Question(
        "How much weight did the strongest model bridge hold?", ["87"], "Bridge Design Contest"
    ),
    Question(
        "How many websites did students publish at the Web Development Bootcamp?",
        [r"32|thirty-two"],
        "Web Development Bootcamp",
    ),
    Question(
        "Who spoke at the Solar Power Design Seminar, and where do they work?",
        ["Malathi Sundar", "District Energy Office"],
        "Solar Power Design Seminar",
    ),
    Question(
        "How many colleges sent students to the Technical Symposium 2026?",
        [r"23|twenty-three"],
        "Technical Symposium 2026",
    ),
    Question(
        "In which event did students study rainfall data?", ["Python"], "Python for Data Analysis"
    ),
    Question(
        "What was the average score in the practice test at the cloud bootcamp?",
        ["74"],
        "Cloud Foundations Bootcamp",
    ),
    Question(
        "Who won the chess tournament in 2025?",
        [r"\b(no|not|n[o']t|cannot|could ?n[o']t|don['’]t)\b"],
    ),
    Question(
        "Which events last semester had industry resource persons?",
        report={"from": "2026-01-01", "to": "2026-06-30", "resource_person_type": "industry"},
    ),
]


@dataclass
class Answer:
    text: str = ""
    sources: list[str] = field(default_factory=list)
    reports: list[dict[str, Any]] = field(default_factory=list)


def problem_with(question: Question, answer: Answer) -> str | None:
    """Why the answer is wrong, or None when it is right."""
    if question.report:
        if any(question.report.items() <= made.items() for made in answer.reports):
            return None
        return "it did not prepare the right report"
    missing = [w for w in question.words if not re.search(w, answer.text, re.I | re.S)]
    if missing:
        return f"the answer lacks {' and '.join(missing)}"
    if question.source and question.source not in answer.sources:
        return f"it did not cite {question.source}"
    return None


async def ask(engine: Engine, person_id: int, question: str) -> Answer:
    text = ""
    found = Answer()
    async for kind, data in chat.answer(engine, person_id, question, []):
        if kind == "text":
            text += data["delta"]
        elif kind == "clear":
            text = ""
        elif kind == "error":
            raise ApiError(503, data["code"], data["message"], retry_after=data.get("retry_after"))
        elif kind == "citations":
            with Session(engine) as db:
                ids = [source["event_id"] for source in data]
                found.sources = list(db.scalars(select(Event.title).where(Event.id.in_(ids))))
        elif kind == "done":
            with Session(engine) as db:
                reports = db.scalars(select(Report).where(Report.id.in_(data["reports"])))
                found.reports = [report.conditions for report in reports]
    found.text = text
    return found


async def ask_patiently(engine: Engine, person_id: int, question: str) -> Answer:
    """Waits for Groq's limits, which are counted by the minute and by the day."""
    for _ in range(5):
        try:
            return await ask(engine, person_id, question)
        except ApiError as error:
            wait = getattr(error, "retry_after", None)
            if error.code != "ai_limit" or not wait or wait > LONGEST_WAIT:
                raise
            print(f"    Waiting {wait} seconds for Groq's limit", flush=True)
            await asyncio.sleep(wait + 1)
    raise ApiError(503, "ai_limit", "Groq's limit was reached five times in a row.")


def score(engine: Engine, person_id: int, questions: Sequence[Question]) -> int:
    right = 0
    for number, question in enumerate(questions, start=1):
        # Each question starts a new chat, so no answer helps another.
        with Session(engine) as db, db.begin():
            db.execute(delete(ChatMessage).where(ChatMessage.user_id == person_id))
        answer = asyncio.run(ask_patiently(engine, person_id, question.text))
        problem = problem_with(question, answer)
        right += problem is None
        print(f"{'Wrong' if problem else 'Right'}  {number}. {question.text}", flush=True)
        if problem:
            print(f"    Because {problem}. The answer was: {' '.join(answer.text.split())}")
    return right


def prepare(folder: Path, mode: str, model: str | None) -> tuple[Engine, int]:
    engine = make_engine(folder)
    update_tables(engine)
    with Session(engine) as db, db.begin():
        add_sample_data(db)
    print("Reading the sample files", flush=True)
    while reading.read_next(engine):
        pass
    if meaning.load(get_settings().data_dir / "models"):
        while search.add_meanings(engine):
            pass
    with Session(engine) as db, db.begin():
        person = db.scalars(select(User).where(User.name == HOD)).one()
        person.ai_mode, person.local_model = mode, model
        return engine, person.id


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.score", description=__doc__)
    parser.add_argument("--model", help="an installed Ollama model. Leave it out to use Groq")
    chosen = parser.parse_args().model
    try:
        if chosen and chosen not in (installed := asyncio.run(local_models())):
            print(f"Choose one of these models: {', '.join(installed) or 'none is installed'}")
            return 2
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            engine, person_id = prepare(Path(folder), "ollama" if chosen else "groq", chosen)
            try:
                right = score(engine, person_id, QUESTIONS)
            finally:
                engine.dispose()
    except ApiError as error:
        print(error.message)
        return 2
    print(f"\n{chosen or get_settings().groq_model}: {right} of {len(QUESTIONS)} right")
    return 0 if right >= PASS_MARK else 1


if __name__ == "__main__":
    sys.exit(main())
