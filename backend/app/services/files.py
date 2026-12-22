"""Checks, stores and removes the files that belong to events."""

import hashlib
import re
import secrets
import warnings
import zipfile
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PIL import Image
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.limits import MAX_FILE_BYTES, too_large
from app.models import Document, Event, User
from app.services import events as rules

MAX_UNPACKED_BYTES = 200 * 1024 * 1024
MAX_PIXELS = 100_000_000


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
    if file_type == "attendance" and participant_count is None:
        message = "Enter how many people attended."
        raise ApiError(422, "validation_failed", message, {"participant_count": message})
    if file_type != "attendance":
        participant_count = None

    content = file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise too_large()
    if not content:
        raise wrong_type("This file is empty.")
    kind = recognise(file)
    name = tidy_name(name, kind)
    checksum = hashlib.sha256(content).hexdigest()
    duplicate = ApiError(409, "duplicate_file", "This file is already on the event.")
    if db.scalar(
        select(Document.id).where(Document.event_id == event.id, Document.sha256 == checksum)
    ):
        raise duplicate

    folder = files_folder(db)
    folder.mkdir(parents=True, exist_ok=True)
    stored = folder / f"{secrets.token_hex(16)}.{kind.ending}"
    stored.write_bytes(content)
    document = Document(
        event_id=event.id,
        type=file_type,
        original_name=name,
        stored_name=stored.name,
        mime_type=kind.mime_type,
        size_bytes=len(content),
        sha256=checksum,
        participant_count=participant_count,
        uploaded_by=person.id,
    )
    db.add(document)
    rules.log(
        db,
        event,
        person,
        "file_added",
        after={"type": file_type, "name": name},
        via_assistant=via_assistant,
    )
    try:
        db.commit()
    except IntegrityError:  # The same file arrived twice at once.
        db.rollback()
        stored.unlink(missing_ok=True)
        raise duplicate from None
    except BaseException:
        stored.unlink(missing_ok=True)
        raise
    return document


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
