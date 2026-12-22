from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints

from app.api.deps import Database, SignedIn
from app.api.shapes import (
    DocumentOut,
    FileType,
    PersonType,
    ResourcePersonOut,
    describe_document,
    describe_resource_person,
)
from app.errors import ApiError
from app.models import DocumentPage
from app.services import events as rules
from app.services import files, people, reading

router = APIRouter(tags=["files"])


class PageOut(BaseModel):
    page: int
    text: str
    source: Literal["typed", "ocr", "corrected"]
    ocr_confidence: float | None
    unclear: bool


class DocumentText(BaseModel):
    document: DocumentOut
    can_correct: bool
    pages: list[PageOut]


class Correction(BaseModel):
    page: int
    text: str = Field(max_length=200_000)


Words = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class ResourcePersonIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    designation: Words | None = None
    organisation: Words | None = None
    type: PersonType
    document_id: int | None = None


class ResourcePersons(BaseModel):
    people: list[ResourcePersonIn] = Field(max_length=50)


@router.post("/events/{event_id}/documents", status_code=202)
def add_document(
    db: Database,
    person: SignedIn,
    request: Request,
    event_id: int,
    file: Annotated[UploadFile, File()],
    type: Annotated[FileType, Form()],
    participant_count: Annotated[int | None, Form(ge=0, le=100_000)] = None,
) -> DocumentOut:
    document = files.add_document(
        db, person, event_id, file.file, file.filename or "", type, participant_count
    )
    request.app.state.worker.wake.set()
    return describe_document(document)


@router.get("/documents/{document_id}")
def read_document(db: Database, person: SignedIn, document_id: int) -> DocumentOut:
    return describe_document(files.get_document(db, person, document_id))


@router.get("/documents/{document_id}/file", response_class=FileResponse)
def open_file(db: Database, person: SignedIn, document_id: int) -> FileResponse:
    document = files.get_document(db, person, document_id)
    path = files.files_folder(db) / document.stored_name
    if not path.is_file():
        raise ApiError(404, "not_found", "This file is missing from the data folder.")
    shown = document.mime_type in ("application/pdf", "image/jpeg", "image/png")
    return FileResponse(
        path,
        media_type=document.mime_type,
        filename=document.original_name,
        content_disposition_type="inline" if shown else "attachment",
        headers={"Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"},
    )


@router.delete("/documents/{document_id}", status_code=204)
def remove_document(db: Database, person: SignedIn, document_id: int) -> None:
    files.remove_document(db, person, document_id)


def describe_page(page: DocumentPage) -> PageOut:
    return PageOut(
        page=page.page,
        text=page.text,
        source=page.source,
        ocr_confidence=page.ocr_confidence,
        unclear=reading.is_unclear(page.source, page.ocr_confidence),
    )


@router.get("/documents/{document_id}/text")
def read_text(db: Database, person: SignedIn, document_id: int) -> DocumentText:
    document = files.get_document(db, person, document_id)
    event = rules.get_event(db, person, document.event_id)
    return DocumentText(
        document=describe_document(document),
        can_correct="files" in rules.allowed_actions(person, event),
        pages=[describe_page(page) for page in document.pages],
    )


@router.patch("/documents/{document_id}/text")
def correct_text(
    db: Database, person: SignedIn, request: Request, document_id: int, body: Correction
) -> PageOut:
    document, event = files.change_document(db, person, document_id)
    if document.index_status in ("queued", "reading"):
        raise ApiError(409, "wrong_state", "This file is still being read. Try again shortly.")
    page = reading.correct_page(db, document, body.page, body.text)
    if page is None:
        raise ApiError(404, "not_found", "This file has no such page.")
    rules.log(
        db,
        event,
        person,
        "text_corrected",
        after={"name": document.original_name, "page": body.page},
    )
    db.commit()
    request.app.state.worker.wake.set()
    return describe_page(page)


@router.put("/events/{event_id}/resource-persons")
def save_resource_persons(
    db: Database, person: SignedIn, event_id: int, body: ResourcePersons
) -> list[ResourcePersonOut]:
    details = [p.model_dump() for p in body.people]
    event = people.save_resource_persons(db, person, event_id, details)
    return [describe_resource_person(p) for p in event.resource_persons]
