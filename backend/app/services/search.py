"""Finds passages in event files, by their words and by their meaning."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import Engine, Float, Integer, Select, delete, exists, select, text, update
from sqlalchemy.orm import Session

from app.models import Document, DocumentChunk, DocumentPage, Event, User
from app.services import events as rules
from app.services.meaning import meaning

PASSAGE_WORDS = 300
OVERLAP_WORDS = 40
FROM_EACH_LIST = 20
BATCH = 16


@dataclass(frozen=True)
class Passage:
    document_id: int
    document: str
    type: str
    page: int
    text: str
    event_id: int
    event: str


# Making passages


def split_page(words: str) -> list[str]:
    """Cuts at spaces and keeps the line breaks, so a passage reads like the page."""
    found = list(re.finditer(r"\S+", words))
    if not found:
        return []
    passages = []
    step = PASSAGE_WORDS - OVERLAP_WORDS
    for first in range(0, max(len(found) - OVERLAP_WORDS, 1), step):
        last = min(first + PASSAGE_WORDS, len(found)) - 1
        passages.append(words[found[first].start() : found[last].end()])
    return passages


def replace_passages(db: Session, document_id: int, pages: Iterable[tuple[int, str]]) -> None:
    """Runs inside the caller's transaction, so a search never sees half a file."""
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    passages = [(number, part) for number, words in pages for part in split_page(words)]
    db.add_all(
        DocumentChunk(document_id=document_id, page=page, position=position, text=part)
        for position, (page, part) in enumerate(passages)
    )


def index_older_files(engine: Engine) -> None:
    """Makes passages for files whose text was read before the app could search it."""
    has_text = exists().where(DocumentPage.document_id == Document.id, DocumentPage.text != "")
    has_passages = exists().where(DocumentChunk.document_id == Document.id)
    with Session(engine) as db:
        waiting = db.scalars(select(Document).where(has_text, ~has_passages)).all()
        for document in waiting:
            replace_passages(db, document.id, [(p.page, p.text) for p in document.pages])
            db.commit()


def add_meanings(engine: Engine) -> bool:
    """Adds the numbers to a few passages that have none. Says whether there were any."""
    with Session(engine) as db:
        waiting = db.execute(
            select(DocumentChunk.id, DocumentChunk.text)
            .where(DocumentChunk.embedding == b"")
            .order_by(DocumentChunk.id)
            .limit(BATCH)
        ).all()
    if not waiting:
        return False
    # Nothing is locked while the model works. A passage replaced meanwhile is skipped,
    # because its text no longer matches.
    numbers = meaning.of_passages([words for _, words in waiting])
    with Session(engine) as db, db.begin():
        for (chunk_id, words), embedding in zip(waiting, numbers, strict=True):
            db.execute(
                update(DocumentChunk)
                .where(DocumentChunk.id == chunk_id, DocumentChunk.text == words)
                .values(embedding=embedding)
            )
    return True


# Searching


def search_documents(
    db: Session,
    person: User,
    question: str,
    *,
    attendance: bool,
    event_id: int | None = None,
    file_type: str | None = None,
    count: int = 5,
) -> list[Passage]:
    """The best passages this person may read.

    `attendance` must be False when the result goes to a model outside the laptop. Those
    passages are then left out by the database itself.
    """

    def allowed(query: Select) -> Select:
        query = query.join(Document, Document.id == DocumentChunk.document_id)
        query = query.join(Event, Event.id == Document.event_id).where(rules.visible_to(person))
        if not attendance:
            query = query.where(Document.type != "attendance")
        if event_id is not None:
            query = query.where(Document.event_id == event_id)
        if file_type is not None:
            query = query.where(Document.type == file_type)
        return query

    scores: dict[int, float] = {}
    for ranked in (by_words(db, question, allowed), by_meaning(db, question, allowed)):
        for position, chunk_id in enumerate(ranked, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + position)
    best = sorted(scores, key=lambda chunk_id: -scores[chunk_id])[:count]
    rows = db.execute(
        allowed(select(DocumentChunk, Document, Event.title)).where(DocumentChunk.id.in_(best))
    )
    passages = {
        chunk.id: Passage(
            document_id=document.id,
            document=document.original_name,
            type=document.type,
            page=chunk.page,
            text=chunk.text,
            event_id=document.event_id,
            event=title,
        )
        for chunk, document, title in rows
    }
    return [passages[chunk_id] for chunk_id in best]


def by_words(db: Session, question: str, allowed) -> list[int]:
    words = dict.fromkeys(re.findall(r"\w+", question.lower()))
    if not words:
        return []
    # Quoted, so that nothing in a question is taken as a search command.
    wanted = " OR ".join(f'"{word}"' for word in list(words)[:50])
    index = (
        text(
            "SELECT rowid AS id, bm25(chunk_search) AS score FROM chunk_search"
            " WHERE chunk_search MATCH :wanted"
        )
        .bindparams(wanted=wanted)
        .columns(id=Integer, score=Float)
        .subquery()
    )
    query = select(DocumentChunk.id).join(index, index.c.id == DocumentChunk.id)
    query = allowed(query).order_by(index.c.score, DocumentChunk.id).limit(FROM_EACH_LIST)
    return list(db.scalars(query))


def by_meaning(db: Session, question: str, allowed) -> list[int]:
    if not meaning.ready:
        return []
    query = select(DocumentChunk.id, DocumentChunk.embedding)
    rows = db.execute(allowed(query).where(DocumentChunk.embedding != b""))
    return meaning.closest(question, [(row.id, row.embedding) for row in rows], FROM_EACH_LIST)
