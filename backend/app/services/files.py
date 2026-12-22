"""Checks, stores and removes the files that belong to events."""

import hashlib
import re
import secrets
import warnings
import zipfile
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import BinaryIO

from PIL import Image
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.limits import MAX_FILE_BYTES, too_large
from app.models import Document, Event, StagedFile, User, utc_now, utc_text
from app.services import events as rules

MAX_UNPACKED_BYTES = 200 * 1024 * 1024
MAX_PIXELS = 100_000_000
STAGED_FOR = timedelta(days=2)  # Longer than a proposal that uses the file can wait


@dataclass(frozen=True)
class Kind:
    ending: str
    mime_type: str
    label: str
    other_endings: tuple[str, ...] = ()


OFFICE = "application/vnd.openxmlformats-officedocument"
PDF = Kind("pdf", "application/pdf", "PDF")
JPG = Kind("jpg", "image/jpeg", "JPG", ("jpeg",))
PNG = Kind("png", "image/png", "PNG")
DOCX = Kind("docx", f"{OFFICE}.wordprocessingml.document", "Word")
XLSX = Kind("xlsx", f"{OFFICE}.spreadsheetml.sheet", "Excel")
PPTX = Kind("pptx", f"{OFFICE}.presentationml.presentation", "PowerPoint")
OFFICE_PARTS = {
    "word/document.xml": DOCX,
    "xl/workbook.xml": XLSX,
    "ppt/presentation.xml": PPTX,
}


def files_folder(db: Session) -> Path:
    """The files folder is always beside the database they belong to."""
    return Path(db.get_bind().engine.url.database).parent / "files"


ACCEPTED = "Choose a PDF, Word, Excel, PowerPoint, JPG or PNG file."


def wrong_type(message: str = ACCEPTED) -> ApiError:
    return ApiError(415, "file_type", message, {"file": message})


def recognise(file: BinaryIO) -> Kind:
    """Goes by what is inside the file. Its name can say anything."""
    file.seek(0)
    start = file.read(8)
    file.seek(0)
    if start.startswith(b"%PDF-"):
        return PDF
    if start.startswith(b"\xff\xd8\xff") or start == b"\x89PNG\r\n\x1a\n":
        return check_image(file)
    if start.startswith(b"PK\x03\x04"):
        return check_office_file(file)
    raise wrong_type()


def check_image(file: BinaryIO) -> Kind:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(file, formats=["JPEG", "PNG"]) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise wrong_type("This picture is too large. Save it at a smaller size.")
                kind = JPG if image.format == "JPEG" else PNG
                image.load()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise wrong_type("This picture is damaged and cannot be opened.") from None
    return kind


def check_office_file(file: BinaryIO) -> Kind:
    try:
        with zipfile.ZipFile(file) as package:
            parts = package.infolist()
            if sum(part.file_size for part in parts) > MAX_UNPACKED_BYTES:
                raise wrong_type("This file unpacks to more than 200 MB.")
            names = {part.filename for part in parts}
            if "[Content_Types].xml" not in names or any(part.flag_bits & 1 for part in parts):
                raise wrong_type()
            if any(name.lower().endswith("vbaproject.bin") for name in names):
                raise wrong_type("Files with macros are not accepted.")
            kind = next((kind for part, kind in OFFICE_PARTS.items() if part in names), None)
    except (zipfile.BadZipFile, NotImplementedError, OSError):
        raise wrong_type("This file is damaged and cannot be opened.") from None
    if kind is None:
        raise wrong_type()
    return kind


def tidy_name(name: str, kind: Kind) -> str:
    """Keeps the person's own name for the file, without folders or odd characters."""
    name = re.split(r"[\\/]", name)[-1]
    name = "".join(c for c in name if c.isprintable()).strip() or f"file.{kind.ending}"
    stem, dot, ending = name.rpartition(".")
    if not dot or ending.lower() not in (kind.ending, *kind.other_endings):
        raise wrong_type(f"The file is named “{name[:80]}”, but its content is {kind.label}.")
    return f"{stem[:180]}.{ending}"


@dataclass(frozen=True)
class Upload:
    """A file whose content has been checked."""

    content: bytes
    name: str
    kind: Kind
    sha256: str


def check_upload(file: BinaryIO, name: str) -> Upload:
    content = file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise too_large()
    if not content:
        raise wrong_type("This file is empty.")
    kind = recognise(file)
    return Upload(content, tidy_name(name, kind), kind, hashlib.sha256(content).hexdigest())


def store(db: Session, upload: Upload) -> Path:
    folder = files_folder(db)
    folder.mkdir(parents=True, exist_ok=True)
    stored = folder / f"{secrets.token_hex(16)}.{upload.kind.ending}"
    stored.write_bytes(upload.content)
    return stored


def check_participants(file_type: str, participant_count: int | None) -> int | None:
    if file_type == "attendance" and participant_count is None:
        message = "Enter how many people attended."
        raise ApiError(422, "validation_failed", message, {"participant_count": message})
    return participant_count if file_type == "attendance" else None


def duplicate_file() -> ApiError:
    return ApiError(409, "duplicate_file", "This file is already on the event.")


def check_new(db: Session, event: Event, sha256: str) -> None:
    same = select(Document.id).where(Document.event_id == event.id, Document.sha256 == sha256)
    if db.scalar(same):
        raise duplicate_file()


def add_document(
    db: Session,
    person: User,
    event_id: int,
    file: BinaryIO,
    name: str,
    file_type: str,
    participant_count: int | None,
    via_assistant: bool = False,
) -> Document:
    event = rules.start_change(db, person, event_id, "files", None)
    participant_count = check_participants(file_type, participant_count)
    upload = check_upload(file, name)
    check_new(db, event, upload.sha256)

    stored = store(db, upload)
    document = Document(
        event_id=event.id,
        type=file_type,
        original_name=upload.name,
        stored_name=stored.name,
        mime_type=upload.kind.mime_type,
        size_bytes=len(upload.content),
        sha256=upload.sha256,
        participant_count=participant_count,
        uploaded_by=person.id,
    )
    db.add(document)
    rules.log(
        db,
        event,
        person,
        "file_added",
        after={"type": file_type, "name": upload.name},
        via_assistant=via_assistant,
    )
    try:
        db.commit()
    except IntegrityError:  # The same file arrived twice at once.
        db.rollback()
        stored.unlink(missing_ok=True)
        raise duplicate_file() from None
    except BaseException:
        stored.unlink(missing_ok=True)
        raise
    return document


# Files attached in the chat, which belong to no event until the person approves


def stage_file(db: Session, person: User, file: BinaryIO, name: str) -> StagedFile:
    upload = check_upload(file, name)
    stored = store(db, upload)
    staged = StagedFile(
        id=f"f_{secrets.token_hex(4)}",
        user_id=person.id,
        original_name=upload.name,
        stored_name=stored.name,
        mime_type=upload.kind.mime_type,
        size_bytes=len(upload.content),
        sha256=upload.sha256,
        expires_at=utc_text(datetime.now(UTC) + STAGED_FOR),
    )
    db.add(staged)
    try:
        db.commit()
    except BaseException:
        stored.unlink(missing_ok=True)
        raise
    return staged


def get_staged(db: Session, person: User, staged_id: str) -> StagedFile:
    staged = db.get(StagedFile, staged_id)
    if staged is None or staged.user_id != person.id or staged.expires_at <= utc_now():
        raise ApiError(404, "not_found", "This attached file is no longer here. Attach it again.")
    return staged


def get_document(db: Session, person: User, document_id: int) -> Document:
    """A file can be read by anyone who can see its event."""
    document = db.get(Document, document_id)
    visible = document and db.scalar(
        select(Event.id).where(Event.id == document.event_id, rules.visible_to(person))
    )
    if not visible:
        raise ApiError(404, "not_found", "This file does not exist, or you cannot see it.")
    return document


def change_document(db: Session, person: User, document_id: int) -> tuple[Document, Event]:
    document = get_document(db, person, document_id)
    return document, rules.start_change(db, person, document.event_id, "files", None)


def remove_document(db: Session, person: User, document_id: int) -> None:
    document, event = change_document(db, person, document_id)
    stored = files_folder(db) / document.stored_name
    rules.log(
        db,
        event,
        person,
        "file_removed",
        before={"type": document.type, "name": document.original_name},
    )
    db.delete(document)
    db.commit()
    remove_stored(stored)


def remove_stored(path: Path) -> None:
    # Windows keeps a file while it is being read. The daily clean-up removes it later.
    with suppress(PermissionError):
        path.unlink(missing_ok=True)
