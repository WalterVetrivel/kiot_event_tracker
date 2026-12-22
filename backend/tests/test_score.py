"""The 20 questions fit the sample data, so a wrong answer is the model's own."""

import subprocess
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, DocumentPage, Event

# `app.score` holds the date still, which must not reach the other tests.
CHECK = """
from app.score import QUESTIONS, Answer, problem_with
assert len(QUESTIONS) == 20
place = QUESTIONS[2]
good = Answer("It was in Seminar Hall 1 [1].", ["Blood Donation Camp"])
assert problem_with(place, good) is None
assert "lacks" in problem_with(place, Answer("The lab", good.sources))
assert "cite" in problem_with(place, Answer(good.text, ["Pongal Celebration"]))
report = QUESTIONS[-1]
assert problem_with(report, Answer(reports=[{**report.report, "when": None}])) is None
assert problem_with(report, Answer("Two events"))
assert problem_with(QUESTIONS[-2], Answer("The records do not have it.")) is None
assert problem_with(QUESTIONS[-2], Answer("Arun Prakash won it."))
for question in QUESTIONS:
    print(question.source or "")
"""


def test_the_questions_match_the_sample_data(read):
    done = subprocess.run(
        [sys.executable, "-c", CHECK], capture_output=True, text=True, encoding="utf-8"
    )
    assert done.returncode == 0, done.stderr
    sources = {line for line in done.stdout.splitlines() if line}
    with Session(read) as db:
        assert sources <= set(db.scalars(select(Event.title)))
        for title, words in {
            "Bridge Design Contest": "87 kilograms",
            "Cloud Foundations Bootcamp": "average score was 74",
            "Python for Data Analysis": "rainfall",
            "Technical Symposium 2026": "23 colleges",
        }.items():
            pages = db.scalars(
                select(DocumentPage.text)
                .join(Document, Document.id == DocumentPage.document_id)
                .join(Event, Event.id == Document.event_id)
                .where(Event.title == title)
            )
            assert words in " ".join(" ".join(pages).split())
