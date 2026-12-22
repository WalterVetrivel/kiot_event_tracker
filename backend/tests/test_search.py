"""Search inside files, with a small stand-in for the model that compares meanings."""

import hashlib
import re

import numpy
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import Document, DocumentChunk, DocumentPage, Event, User
from app.services import search
from app.services.meaning import meaning
from tests.helpers import ARUN, CSE_HOD, DIVYA, KARTHIK, SURESH, Person

SAME = {"attendees": "participants", "lengthier": "longer", "speaker": "resource"}


class StandInModel:
    """Marks the longer words in 384 places, after swapping words that mean the same."""

    def embed(self, texts):
        for words in texts:
            vector = numpy.zeros(384)
            for word in re.findall(r"\w{5,}", words.lower()):
                word = SAME.get(word, word)
                vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 384] = 1
            yield vector / (numpy.linalg.norm(vector) or 1)

    def query_embed(self, question):
        return self.embed([question])


@pytest.fixture
def by_meaning(monkeypatch):
    monkeypatch.setattr(meaning, "model", StandInModel())


def find(engine, question, person=KARTHIK, attendance=True, **more):
    with Session(engine) as db:
        return search.search_documents(
            db, db.get(User, person), question, attendance=attendance, **more
        )


def test_long_pages_are_cut_with_an_overlap():
    words = [f"w{n}" for n in range(700)]
    passages = [part.split() for part in search.split_page(" ".join(words))]
    assert [len(part) for part in passages] == [300, 300, 180]
    assert passages[0][-40:] == passages[1][:40]
    assert passages[-1][-1] == "w699"
    assert search.split_page("one\ntwo") == ["one\ntwo"]
    assert len(search.split_page(" ".join(words[:300]))) == 1
    assert search.split_page("  ") == []


@pytest.mark.parametrize(
    ("phrase", "document"),
    [
        ("strongest bridge held 87 kilograms", "Bridge-Design-Contest-report.docx"),
        ("water tank alarm", "Smart-Campus-Hackathon-report.docx"),
        ("three years of rainfall data", "Python-for-Data-Analysis-report.pdf"),  # A scan
        ("cloud systems for banks and hospitals", "Cloud-Careers-Talk-profile.png"),  # A scan
        ("rooftop solar system is sized", "Solar-Power-Design-Seminar-circular.jpg"),  # Turned
        ("Show it to the judges in four minutes", "Smart-Campus-Hackathon-opening-slides.pptx"),
    ],
)
def test_phrases_find_the_right_file(read, by_meaning, phrase, document):
    while search.add_meanings(read):
        pass
    found = find(read, phrase)
    assert document in [passage.document for passage in found[:2]]
    assert len(found) == 5


def test_slides_name_the_page(read):
    first = find(read, "choose a problem on the campus, build for 24 hours")[0]
    assert (first.document, first.page) == ("Smart-Campus-Hackathon-opening-slides.pptx", 2)
    assert first.event == "Smart Campus Hackathon"


def test_meaning_finds_other_words(read, by_meaning):
    with Session(read) as db:
        document = db.scalar(
            select(Document).where(Document.original_name == "Cloud-Skills-Workshop-report.docx")
        )
        search.replace_passages(db, document.id, [(3, "Participants wanted longer sessions")])
        db.commit()
        document_id = document.id
        # Leaves only words that the passage does not have.
        assert not search.by_words(db, "attendees lengthier", lambda query: query)
    assert not find(read, "attendees lengthier")
    while search.add_meanings(read):
        pass
    best = find(read, "attendees lengthier sessions")[0]
    assert (best.document_id, best.page) == (document_id, 3)


def test_symbols_cannot_break_a_search(read):
    for question in ['"', "NEAR(", "a* OR b:c ^d -e", "'; DROP TABLE events; --", "", "   ?"]:
        find(read, question)


def test_attendance_is_left_out_when_asked(read, by_meaning):
    while search.add_meanings(read):
        pass
    names = "Aarthi Bharath Chitra attendance participants CSE year II"
    assert "attendance" in {p.type for p in find(read, names)}
    assert "attendance" not in {p.type for p in find(read, names, attendance=False)}
    assert not find(read, names, attendance=False, file_type="attendance")


def test_filters(read):
    with Session(read) as db:
        event = db.scalar(select(Event).where(Event.title == "Cloud Skills Workshop"))
    found = find(read, "cloud students", event_id=event.id, file_type="report")
    assert [p.document for p in found] == ["Cloud-Skills-Workshop-report.docx"]


def test_only_files_the_person_may_read(read):
    with Session(read) as db:
        event = db.scalar(select(Event).where(Event.title == "Bridge Design Contest"))
        event.state = "pending"
        db.commit()
    phrase = "strongest bridge held 87 kilograms"
    for person in (ARUN, SURESH, CSE_HOD, DIVYA):
        assert "Bridge Design Contest" not in {p.event for p in find(read, phrase, person)}


def test_corrected_text_is_searched_and_removed_files_are_not(read, build_dir):
    person = Person(create_app(read, build_dir), CSE_HOD)
    first = find(read, "every student set up a virtual machine")[0]
    body = {"page": 1, "text": "A pelican visited the workshop."}
    assert person.send("PATCH", f"/documents/{first.document_id}/text", body).status_code == 200
    assert find(read, "pelican")[0].document_id == first.document_id
    assert first.document_id not in {
        p.document_id for p in find(read, "every student set up a virtual machine")
    }
    assert person.send("DELETE", f"/documents/{first.document_id}").status_code == 204
    assert not find(read, "pelican")
    with Session(read) as db:  # The word index agrees with the table.
        db.execute(text("INSERT INTO chunk_search (chunk_search) VALUES ('integrity-check')"))


def test_files_read_by_an_older_version_are_indexed(read):
    with Session(read) as db:
        before = db.scalars(select(DocumentChunk.text).order_by(DocumentChunk.document_id)).all()
        db.execute(text("DELETE FROM document_chunks"))
        db.commit()
        assert db.scalar(select(DocumentPage.page).limit(1))
    assert not find(read, "bridge")
    search.index_older_files(read)
    with Session(read) as db:
        after = db.scalars(select(DocumentChunk.text).order_by(DocumentChunk.document_id)).all()
    assert before == after


def test_search_works_without_the_model(read, monkeypatch, tmp_path):
    import fastembed

    def blocked(*args, **options):
        raise OSError("[WinError 4551] An Application Control policy has blocked this file")

    monkeypatch.setattr(fastembed, "TextEmbedding", blocked)
    monkeypatch.setattr(meaning, "model", None)
    monkeypatch.setattr(meaning, "next_try", 0.0)
    assert not meaning.load(tmp_path)
    assert find(read, "strongest bridge held")[0].event == "Bridge Design Contest"
