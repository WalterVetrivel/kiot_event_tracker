"""Reads the text of event files, using OCR for scans and pictures."""

import os
import re
import shutil
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import docx
import openpyxl
import pptx
import pypdf
import pytesseract
from docx.table import Table
from PIL import Image, ImageOps
from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.assistant.reading import suggest_people
from app.config import get_settings
from app.models import Document, DocumentPage, ResourcePerson
from app.services import search
from app.services.files import files_folder

# Starting points, to be adjusted with the college's own scans.
MIN_LETTERS = 30
CLEAR_ENOUGH = 70

MAX_SIDE = 6000
SMALL_SIDE = 2200
A4_INCHES = 11.7  # The longer side of the page a scan most likely shows
SECONDS_PER_PAGE = 120
MAX_ROWS = 20_000

NO_TESSERACT = "Tesseract, which reads scans, was not found. Check TESSERACT_PATH in .env."
BLOCKED_TESSERACT = "Windows did not allow Tesseract, which reads scans, to run."


class CannotRead(Exception):
    """Says why, in words that can be shown to the person."""


@dataclass
class Page:
    number: int
    text: str
    source: str = "typed"
    confidence: float | None = None


def read_file(path: Path) -> Iterator[Page]:
    match path.suffix:
        case ".pdf":
            yield from read_pdf(path)
        case ".docx":
            yield read_word(path)
        case ".pptx":
            yield from read_slides(path)
        case ".xlsx":
            yield from read_workbook(path)
        case _:
            with Image.open(path) as image:
                yield read_picture(image, 1)


def read_pdf(path: Path) -> Iterator[Page]:
    with path.open("rb") as file:
        reader = pypdf.PdfReader(file)
        if reader.is_encrypted and not reader.decrypt(""):
            raise CannotRead("This PDF has a password. Save a copy without one and add that.")
        for number, page in enumerate(reader.pages, start=1):
            text = tidy(page.extract_text())
            if sum(letter.isalpha() for letter in text) >= MIN_LETTERS:
                yield Page(number, text)
            else:
                yield read_scanned_page(page, number, text)


def read_scanned_page(page: pypdf.PageObject, number: int, typed: str) -> Page:
    """Reads the pictures on a page that has little or no typed text.

    The pictures are taken out of the PDF instead of drawing the page, because Windows can
    block the libraries that draw PDFs.
    """
    try:
        pictures = [found.image for found in page.images]
    except Exception:  # Rare picture formats fail in many different ways.
        raise CannotRead(
            f"The picture on page {number} cannot be read. Add that page as a JPG or PNG."
        ) from None
    pictures = [picture for picture in pictures if picture]
    if len(pictures) > 1 and len({picture.width for picture in pictures}) == 1:
        pictures = [stack(pictures)]
    read = [
        read_picture(picture.rotate(-page.rotation, expand=True), number) for picture in pictures
    ]
    read = [part for part in read if part.text]
    if not read:
        # An empty page is marked for checking, because its words may be drawn as shapes.
        return Page(number, typed) if typed else Page(number, "", "ocr", 0.0)
    letters = sum(len(part.text) for part in read)
    confidence = sum(part.confidence * len(part.text) for part in read) / letters
    text = tidy("\n\n".join([typed, *(part.text for part in read)]))
    return Page(number, text, "ocr", round(confidence, 1))


def stack(strips: list[Image.Image]) -> Image.Image:
    """Joins a scan that the scanner saved as strips, from top to bottom."""
    whole = Image.new("L", (strips[0].width, sum(strip.height for strip in strips)), 255)
    top = 0
    for strip in strips:
        whole.paste(strip.convert("L"), (0, top))
        top += strip.height
    return whole


def read_picture(image: Image.Image, number: int) -> Page:
    """Turns the picture upright, cleans it, and reads it with Tesseract."""
    set_tesseract_path()
    image = ImageOps.exif_transpose(image).convert("L")
    longest = max(image.size)
    if longest < SMALL_SIDE:  # Small letters are read better when enlarged.
        image = ImageOps.scale(image, min(3, SMALL_SIDE / longest), Image.Resampling.LANCZOS)
    elif longest > MAX_SIDE:
        image = ImageOps.contain(image, (MAX_SIDE, MAX_SIDE))
    image = ImageOps.autocontrast(image)
    dpi = f"--dpi {round(max(image.size) / A4_INCHES)}"

    try:
        # Pages with very little text have no clear direction, and are read as they are.
        with suppress(pytesseract.TesseractError):
            turn = pytesseract.image_to_osd(
                image, config=dpi, output_type=pytesseract.Output.DICT, timeout=SECONDS_PER_PAGE
            )
            if turn["rotate"] and turn["orientation_conf"] >= 2:
                image = image.rotate(-turn["rotate"], expand=True, fillcolor=255)
        words = pytesseract.image_to_data(
            image,
            lang="eng",
            config=dpi,
            output_type=pytesseract.Output.DICT,
            timeout=SECONDS_PER_PAGE,
        )
    except pytesseract.TesseractNotFoundError:
        raise CannotRead(NO_TESSERACT) from None
    except OSError:
        raise CannotRead(BLOCKED_TESSERACT) from None
    except pytesseract.TesseractError as error:
        raise CannotRead(f"Tesseract could not read page {number}: {error.message}") from None
    except RuntimeError:  # How pytesseract reports that the time ran out.
        raise CannotRead(f"Page {number} took too long to read.") from None

    lines: dict[tuple[int, int, int], list[str]] = {}
    scores: list[float] = []
    for i, word in enumerate(words["text"]):
        if word.strip():
            line = words["block_num"][i], words["par_num"][i], words["line_num"][i]
            lines.setdefault(line, []).append(word)
            scores.append(float(words["conf"][i]))
    text = ""
    previous = None
    for line, found in lines.items():
        if previous:
            text += "\n" if line[:2] == previous[:2] else "\n\n"
        text += " ".join(found)
        previous = line
    confidence = round(sum(scores) / len(scores), 1) if scores else 0.0
    return Page(number, tidy(text), "ocr", confidence)


def set_tesseract_path() -> None:
    """Uses the path in the settings, or a Tesseract that the system can find by itself."""
    path = get_settings().tesseract_path
    found = path if Path(path).is_file() else shutil.which("tesseract")
    pytesseract.pytesseract.tesseract_cmd = found or path
    # One thread is as fast for a single page, and leaves the laptop free for other work.
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")


def tesseract_found() -> bool:
    return Path(get_settings().tesseract_path).is_file() or bool(shutil.which("tesseract"))


def read_word(path: Path) -> Page:
    """Word files have no fixed pages, so the whole file counts as one."""
    parts = []
    for block in docx.Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            parts += [row_text([cell.text for cell in row.cells]) for row in block.rows]
        else:
            parts.append(block.text)
    return Page(1, tidy("\n".join(parts)))


def read_slides(path: Path) -> Iterator[Page]:
    for number, slide in enumerate(pptx.Presentation(str(path)).slides, start=1):
        yield Page(number, tidy("\n".join(shape_text(slide.shapes))))


def shape_text(shapes) -> Iterator[str]:
    for shape in shapes:
        if shape.shape_type == 6:  # A group of shapes
            yield from shape_text(shape.shapes)
        elif shape.has_text_frame:
            yield shape.text_frame.text
        elif shape.has_table:
            for row in shape.table.rows:
                yield row_text([cell.text for cell in row.cells])


def read_workbook(path: Path) -> Iterator[Page]:
    """Each sheet is a page, and each row repeats its headings so it makes sense alone."""
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for number, sheet in enumerate(book.worksheets, start=1):
            headings: list[str] = []
            rows = []
            for row in sheet.iter_rows(values_only=True, max_row=MAX_ROWS):
                cells = ["" if cell is None else str(cell).strip() for cell in row]
                if not any(cells):
                    continue
                if not headings and sum(map(bool, cells)) > 1:
                    headings = cells
                    rows.append(row_text(cells))
                    continue
                names = headings + [""] * (len(cells) - len(headings))
                rows.append(
                    row_text(
                        [
                            f"{name}: {cell}" if name else cell
                            for name, cell in zip(names, cells, strict=False)
                            if cell
                        ]
                    )
                )
            yield Page(number, tidy("\n".join([sheet.title, *rows])))
    finally:
        book.close()


def row_text(cells: list[str]) -> str:
    return ", ".join(cell.strip() for cell in cells if cell.strip())


def tidy(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n\s*", "\n\n", text).strip()


# The queue


def requeue_unfinished(engine: Engine) -> None:
    """Picks up files that were being read when the app stopped, or that needed Tesseract."""
    again = Document.index_status == "reading"
    if tesseract_found():
        again |= Document.index_error.in_([NO_TESSERACT, BLOCKED_TESSERACT])
    with Session(engine) as db, db.begin():
        db.execute(update(Document).where(again).values(index_status="queued", index_error=None))


def read_next(engine: Engine) -> bool:
    """Reads the file that has waited longest. Says whether there was one."""
    with Session(engine) as db:
        document = db.scalar(
            select(Document).where(Document.index_status == "queued").order_by(Document.id).limit(1)
        )
        if document is None:
            return False
        document_id = document.id
        path = files_folder(db) / document.stored_name
        document.index_status = "reading"
        db.commit()

    pages: list[Page] = []
    problem = None
    try:
        for page in read_file(path):
            pages.append(page)
    except CannotRead as error:
        problem = str(error)
    except FileNotFoundError:
        problem = "The file is missing from the data folder."
    except Exception:  # Damaged files make the libraries fail in many different ways.
        problem = "This file is damaged and its text cannot be read."

    suggested = suggest_speakers(engine, document_id, pages)
    with Session(engine) as db, db.begin():
        # The file may have been removed while it was being read.
        if db.get(Document, document_id) is None:
            return True
        db.execute(delete(DocumentPage).where(DocumentPage.document_id == document_id))
        db.add_all(
            DocumentPage(
                document_id=document_id,
                page=page.number,
                text=page.text,
                source=page.source,
                ocr_confidence=page.confidence,
            )
            for page in pages
        )
        search.replace_passages(db, document_id, [(page.number, page.text) for page in pages])
        event_id = db.get(Document, document_id).event_id
        db.add_all(
            ResourcePerson(event_id=event_id, document_id=document_id, **details)
            for details in suggested
        )
        unclear = any(is_unclear(p.source, p.confidence) for p in pages)
        status = "failed" if problem else "check_text" if unclear else "ready"
        db.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(index_status=status, index_error=problem)
        )
    return True


def suggest_speakers(engine: Engine, document_id: int, pages: list[Page]) -> list[dict]:
    """Asks the assistant's model who a new profile is about. They count only once someone
    confirms them."""
    text = "\n\n".join(page.text for page in pages).strip()
    with Session(engine) as db:
        document = db.get(Document, document_id)
        if not text or document is None or document.type != "profile":
            return []
        known = db.scalars(
            select(ResourcePerson.name).where(ResourcePerson.event_id == document.event_id)
        ).all()
        already = {name.lower() for name in known}
        if any(name in text.lower() for name in already):
            return []
        found = suggest_people(db, document, text)
    return [person for person in found if person["name"].lower() not in already]


def is_unclear(source: str, confidence: float | None) -> bool:
    return source == "ocr" and (confidence or 0) < CLEAR_ENOUGH


def correct_page(db: Session, document: Document, number: int, text: str) -> DocumentPage | None:
    page = next((p for p in document.pages if p.page == number), None)
    if page is None:
        return None
    page.text = tidy(text)
    page.source = "corrected"
    if document.index_status == "check_text" and not any(
        is_unclear(p.source, p.ocr_confidence) for p in document.pages
    ):
        document.index_status = "ready"
    search.replace_passages(db, document.id, [(p.page, p.text) for p in document.pages])
    return page
