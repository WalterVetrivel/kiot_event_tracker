import io
import os
import time
import zipfile
from pathlib import Path

import docx
import openpyxl
import pptx
import pytest
from PIL import Image
from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app import limits
from app.models import Document, Event, ResourcePerson
from app.seed.documents import pdf, scan
from app.services import files, reading
from app.services.cleanup import clean_up
from tests.helpers import ANITHA, CSE_HOD, DIVYA, KARTHIK, code


def saved(file) -> bytes:
    output = io.BytesIO()
    file.save(output)
    return output.getvalue()


def picture(form: str) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (40, 30), "white").save(output, form)
    return output.getvalue()


def package(**parts: str) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name.replace("__", "/"), content)
    return output.getvalue()


@pytest.fixture
def add_file(people, seeded: Engine):
    event = people(CSE_HOD).add("File test", days_from_now=-3)
    with seeded.begin() as connection:  # Leaves only this test's files to read.
        connection.execute(text("UPDATE documents SET index_status = 'ready'"))

    def add(
        name: str,
        content: bytes,
        type: str = "circular",
        user_id: int = CSE_HOD,
        **more,
    ):
        return people(user_id).http.post(
            f"/api/events/{event['id']}/documents",
            files={"file": (name, content)},
            data={"type": type, **more},
        )

    add.event_id = event["id"]
    return add


GOOD = {
    "a.pdf": lambda: pdf(["A circular"]),
    "a.JPG": lambda: picture("JPEG"),
    "a.jpeg": lambda: picture("JPEG"),
    "a.png": lambda: picture("PNG"),
    "a.docx": lambda: saved(docx.Document()),
    "a.xlsx": lambda: saved(openpyxl.Workbook()),
    "a.pptx": lambda: saved(pptx.Presentation()),
}


@pytest.mark.parametrize("name", GOOD)
def test_every_accepted_format(people, add_file, name: str) -> None:
    content = GOOD[name]()
    added = add_file(name, content)
    assert added.status_code == 202, added.text
    document = added.json()
    assert (document["name"], document["index_status"]) == (name, "queued")
    opened = people(ANITHA).get(f"/documents/{document['id']}/file")
    assert opened.content == content
    assert opened.headers["x-content-type-options"] == "nosniff"
    shown = opened.headers["content-disposition"].startswith("inline")
    assert shown == name.lower().endswith(("pdf", "jpg", "jpeg", "png"))


BAD = {
    "program.pdf": b"MZ\x90\x00" + b"\x00" * 200,
    "page.pdf": b"<html><script>alert(1)</script></html>",
    "picture.pdf": picture("PNG"),
    "no-ending": pdf(["A circular"]),
    "half.png": picture("PNG")[:60],
    "moving.gif": picture("GIF"),
    "plain.docx": package(**{"notes.txt": "hello"}),
    "macros.docx": package(
        **{
            "[Content_Types].xml": "<Types/>",
            "word__document.xml": "<w/>",
            "word__vbaProject.bin": "x",
        }
    ),
    "sheet.docx": saved(openpyxl.Workbook()),
    "broken.xlsx": b"PK\x03\x04" + b"\x00" * 50,
    "empty.pdf": b"",
}


@pytest.mark.parametrize("name", BAD)
def test_disguised_and_damaged_files_are_refused(add_file, people, name: str) -> None:
    refused = add_file(name, BAD[name])
    assert code(refused) == (415, "file_type")
    assert refused.json()["error"]["fields"]["file"]
    assert people(CSE_HOD).event(add_file.event_id)["documents"] == []


def test_office_files_that_unpack_too_far_are_refused(add_file, monkeypatch) -> None:
    monkeypatch.setattr(files, "MAX_UNPACKED_BYTES", 1000)
    assert code(add_file("a.docx", saved(docx.Document()))) == (415, "file_type")


def test_oversized_files_are_refused(add_file, seeded: Engine) -> None:
    limit = limits.MAX_FILE_BYTES
    start = pdf(["A circular"])
    largest = add_file("largest.pdf", start + b" " * (limit - len(start)))
    assert largest.status_code == 202
    # Just over the limit reaches the route. Far over is refused before it is stored.
    for size in (limit + 1, limit + 10 * 1024 * 1024):
        refused = add_file("large.pdf", start + b" " * (size - len(start)))
        assert code(refused) == (413, "file_too_large")


def test_folders_in_a_name_are_dropped(add_file) -> None:
    added = add_file("..\\..\\Windows\\circular.pdf", pdf(["A circular"])).json()
    assert added["name"] == "circular.pdf"


def test_the_same_file_is_added_once(add_file) -> None:
    content = pdf(["A circular"])
    assert add_file("one.pdf", content).status_code == 202
    assert code(add_file("two.pdf", content, "report")) == (409, "duplicate_file")


def test_attendance_needs_a_count(add_file, people) -> None:
    content = saved(openpyxl.Workbook())
    refused = add_file("a.xlsx", content, "attendance")
    assert list(refused.json()["error"]["fields"]) == ["participant_count"]
    assert add_file("a.xlsx", content, "attendance", participant_count=-1).status_code == 422
    added = add_file("a.xlsx", content, "attendance", participant_count=42)
    assert added.json()["participant_count"] == 42


def test_an_event_shows_exactly_what_is_missing(add_file, people) -> None:
    hod = people(CSE_HOD)

    def states() -> dict:
        return hod.event(add_file.event_id)["files"]

    assert set(states().values()) == {"missing"}
    circular = add_file("a.pdf", pdf(["One"])).json()
    add_file("b.pdf", pdf(["Two"]), "report")
    assert states() == {
        "circular": "added",
        "profile": "missing",
        "attendance": "missing",
        "report": "added",
    }
    # Sports events need no resource person.
    event = hod.event(add_file.event_id)
    hod.send("PATCH", f"/events/{event['id']}", {"version": event["version"], "category_id": 10})
    assert states()["profile"] == "not_needed"

    assert hod.send("DELETE", f"/documents/{circular['id']}").status_code == 204
    assert states()["circular"] == "missing"


def test_an_event_that_has_started_needs_only_its_circular(people) -> None:
    files = people(CSE_HOD).add(days_from_now=0, days=2)["files"]
    assert files == {
        "circular": "missing",
        "profile": "not_due",
        "attendance": "not_due",
        "report": "not_due",
    }


def test_only_the_team_changes_files(add_file, people, seeded: Engine, tmp_path: Path) -> None:
    document = add_file("a.pdf", pdf(["A circular"])).json()
    path = f"/documents/{document['id']}"
    other = people(ANITHA)
    assert code(add_file("b.pdf", pdf(["B"]), user_id=ANITHA)) == (403, "not_allowed")
    assert code(other.send("DELETE", path)) == (403, "not_allowed")
    assert other.send("PATCH", f"{path}/text", {"page": 1, "text": "x"}).status_code == 403
    assert other.get(path).status_code == 200

    with Session(seeded) as session:
        stored = session.get(Document, document["id"]).stored_name
    assert (tmp_path / "data" / "files" / stored).is_file()
    people(CSE_HOD).send("DELETE", path)
    assert not (tmp_path / "data" / "files" / stored).exists()
    assert other.get(path).status_code == 404


def test_files_of_a_deleted_event_are_hidden(add_file, people) -> None:
    document = add_file("a.pdf", pdf(["A circular"])).json()
    people(CSE_HOD).send("DELETE", f"/events/{add_file.event_id}?version=1")
    for path in ("", "/file", "/text"):
        assert people(ANITHA).get(f"/documents/{document['id']}{path}").status_code == 404


# Reading text


def read_all(engine: Engine) -> None:
    while reading.read_next(engine):
        pass


def text_of(people, document_id: int) -> dict:
    return people(CSE_HOD).get(f"/documents/{document_id}/text").json()


def test_office_and_pdf_text(add_file, people, seeded: Engine) -> None:
    word = docx.Document()
    word.add_paragraph("Before the table")
    table = word.add_table(1, 2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Venue", "Seminar Hall"
    word.add_paragraph("After the table")

    book = openpyxl.Workbook()
    book.active.append(["Attendance of the day"])
    book.active.append(["Name", "Year"])
    book.active.append(["Aarthi", 3])

    show = pptx.Presentation()
    for title in ("First slide", "Second slide"):
        show.slides.add_slide(show.slide_layouts[0]).shapes.title.text = title

    ids = [
        add_file("a.docx", saved(word)).json()["id"],
        add_file("a.xlsx", saved(book)).json()["id"],
        add_file("a.pptx", saved(show)).json()["id"],
        add_file("a.pdf", pdf(["A circular", "All students are welcome to join us."])).json()["id"],
    ]
    read_all(seeded)
    pages = [text_of(people, i)["pages"] for i in ids]
    assert pages[0][0]["text"] == "Before the table\nVenue, Seminar Hall\nAfter the table"
    assert pages[1][0]["text"].endswith("Name, Year\nName: Aarthi, Year: 3")
    assert [(p["page"], p["text"]) for p in pages[2]] == [(1, "First slide"), (2, "Second slide")]
    assert "All students are welcome" in pages[3][0]["text"]
    assert {p["source"] for file in pages for p in file} == {"typed"}


def test_the_six_sample_scans(people, seeded: Engine) -> None:
    """Five can be found by their words. The blurred one is marked, so someone checks it."""
    expected = {
        "Solar-Power-Design-Seminar-circular.jpg": "Solar Power Design Seminar",
        "Python-for-Data-Analysis-report.pdf": "Number of participants: 58",
        "Cloud-Careers-Talk-profile.png": "Organisation: Example Cloud Ltd",
        "Technical-Symposium-2026-attendance.pdf": "Total number of participants: 412",
        "Visit-to-Mettur-Thermal-Power-Station-circular.pdf": "11 October 2026",
    }
    read_all(seeded)
    with Session(seeded) as session:
        scans = {
            d.original_name: d
            for d in session.scalars(select(Document))
            if any(p.source == "ocr" for p in d.pages)
        }
        assert set(scans) == {*expected, "Robotics-Hands-on-Workshop-report.jpg"}
        for name, words in expected.items():
            assert scans[name].index_status == "ready", name
            assert words in scans[name].pages[0].text
        assert scans["Robotics-Hands-on-Workshop-report.jpg"].index_status == "check_text"
        others = {d.index_status for d in session.scalars(select(Document))}
        assert others == {"ready", "check_text"}


def test_scans_inside_a_pdf(add_file, people, seeded: Engine) -> None:
    """Scanners can save a page as strips, or on its side. Few typed words may be beside it."""
    from pypdf import PdfReader, PdfWriter
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas

    words = "The students built robots and tested them on a long track."
    whole = Image.open(io.BytesIO(scan(["Report on a workshop", *[words] * 6], "PNG")))
    half = whole.height // 2
    strips = [
        whole.crop((0, 0, whole.width, half)),
        whole.crop((0, half, whole.width, whole.height)),
    ]
    file = io.BytesIO()
    canvas = Canvas(file, pagesize=(595, 842))
    canvas.drawString(20, 825, "Page 1 of 3")
    for i, strip in enumerate(strips):
        canvas.drawImage(ImageReader(strip), 0, 400 * (1 - i), 595, 400)
    canvas.showPage()
    canvas.drawImage(ImageReader(whole.rotate(90, expand=True)), 0, 0, 595, 842)
    canvas.showPage()
    canvas.showPage()
    canvas.save()
    writer = PdfWriter(clone_from=PdfReader(file))
    writer.pages[1].rotate(90)
    done = io.BytesIO()
    writer.write(done)

    document = add_file("a.pdf", done.getvalue(), "report").json()
    read_all(seeded)
    first, second, empty = text_of(people, document["id"])["pages"]
    assert first["text"].startswith("Page 1 of 3")
    assert first["text"].count("tested them on a long track") == 6
    assert second["text"].startswith("Report on a workshop")
    assert empty["text"] == "" and empty["unclear"] is True


def test_windows_can_block_tesseract(add_file, people, seeded: Engine, monkeypatch) -> None:
    def blocked(*args, **kwargs):
        raise OSError(22, "An Application Control policy has blocked this file")

    monkeypatch.setattr(reading.pytesseract, "image_to_osd", blocked)
    scanned = add_file("scan.png", scan(["A notice"], "PNG")).json()["id"]
    read_all(seeded)
    document = people(CSE_HOD).get(f"/documents/{scanned}").json()
    assert document["index_status"] == "failed"
    assert "Windows did not allow Tesseract" in document["index_error"]


def test_correcting_unclear_text(people, add_file, seeded: Engine) -> None:
    blurred = "The students built robots, tested them on a track and asked for a second workshop."
    page = scan(["Report on a workshop", *[blurred] * 8], blur=3.6)
    document = add_file("a.pdf", page, "report").json()
    path = f"/documents/{document['id']}/text"
    hod = people(CSE_HOD)
    assert code(hod.send("PATCH", path, {"page": 1, "text": "x"})) == (409, "wrong_state")
    read_all(seeded)
    before = text_of(people, document["id"])
    assert before["document"]["index_status"] == "check_text"
    assert before["pages"][0]["unclear"] is True and before["can_correct"] is True

    fixed = hod.send("PATCH", path, {"page": 1, "text": "The students built robots."}).json()
    assert (fixed["source"], fixed["unclear"]) == ("corrected", False)
    after = text_of(people, document["id"])
    assert after["document"]["index_status"] == "ready"
    assert after["pages"][0]["text"] == "The students built robots."
    assert hod.send("PATCH", path, {"page": 9, "text": "x"}).status_code == 404
    assert people(ANITHA).get(path).json()["can_correct"] is False


def test_files_that_cannot_be_read_say_why(add_file, people, seeded: Engine, monkeypatch) -> None:
    import pypdf

    writer = pypdf.PdfWriter(clone_from=io.BytesIO(pdf(["A circular"])))
    writer.encrypt("secret", algorithm="RC4-128")
    locked = io.BytesIO()
    writer.write(locked)
    password = add_file("locked.pdf", locked.getvalue()).json()["id"]
    damaged = add_file("damaged.pdf", b"%PDF-1.7\nnothing else").json()["id"]
    scanned = add_file("scan.png", scan(["A notice"], "PNG")).json()["id"]

    monkeypatch.setattr(reading, "tesseract_found", lambda: False)
    monkeypatch.setattr(
        reading,
        "set_tesseract_path",
        lambda: setattr(reading.pytesseract.pytesseract, "tesseract_cmd", "no-such-program"),
    )
    read_all(seeded)

    def problem(document_id: int) -> str:
        document = people(CSE_HOD).get(f"/documents/{document_id}").json()
        assert document["index_status"] == "failed"
        return document["index_error"]

    assert "password" in problem(password)
    assert "damaged" in problem(damaged)
    assert "Tesseract" in problem(scanned)

    # Installing Tesseract and starting again reads the scans, but not the other two.
    monkeypatch.undo()
    reading.requeue_unfinished(seeded)
    read_all(seeded)
    assert text_of(people, scanned)["pages"][0]["text"].startswith("A notice")
    assert "password" in problem(password)


def test_a_file_that_was_being_read_is_read_again(add_file, people, seeded: Engine) -> None:
    document = add_file("a.pdf", pdf(["A circular for all students of the college"])).json()
    with seeded.begin() as connection:
        connection.execute(
            text("UPDATE documents SET index_status = 'reading' WHERE id = :id"), document
        )
    reading.requeue_unfinished(seeded)
    read_all(seeded)
    assert text_of(people, document["id"])["document"]["index_status"] == "ready"


# Clean-up


def test_the_daily_clean_up(add_file, people, seeded: Engine, tmp_path: Path) -> None:
    document = add_file("a.pdf", pdf(["A circular"])).json()
    folder = tmp_path / "data" / "files"
    with Session(seeded) as session:
        stored = folder / session.get(Document, document["id"]).stored_name
    people(CSE_HOD).send("DELETE", f"/events/{add_file.event_id}?version=1")
    new = folder / "being-uploaded.pdf"
    new.write_bytes(b"x")
    two_days_ago = time.time() - 2 * 24 * 60 * 60
    os.utime(stored, (two_days_ago, two_days_ago))

    clean_up(seeded)
    assert stored.exists(), "The event can still be restored"

    with seeded.begin() as connection:
        connection.execute(
            text("UPDATE events SET deleted_at = '2026-01-01T00:00:00Z' WHERE title = 'File test'")
        )
        connection.execute(text("UPDATE sessions SET expires_at = '2026-01-01T00:00:00Z'"))
    kept = len(list(folder.iterdir()))
    clean_up(seeded)
    assert not stored.exists() and new.exists()
    assert len(list(folder.iterdir())) == kept - 1
    with Session(seeded) as session:
        assert session.scalar(select(Event).where(Event.title == "File test")) is None
        assert session.scalar(text("SELECT count(*) FROM sessions")) == 0


# Resource persons


def test_confirming_resource_persons(people, add_file, seeded: Engine) -> None:
    hod, path = people(CSE_HOD), f"/events/{add_file.event_id}/resource-persons"
    profile = add_file("p.pdf", pdf(["Profile"]), "profile").json()["id"]
    speakers = [
        {"name": "Asha Menon", "organisation": " ", "type": "industry", "document_id": profile},
        {"name": "Dr. Leela", "designation": "Professor", "type": "academic"},
    ]
    saved_list = hod.send("PUT", path, {"people": speakers}).json()
    assert [(p["name"], p["type"], p["confirmed"]) for p in saved_list] == [
        ("Asha Menon", "industry", True),
        ("Dr. Leela", "academic", True),
    ]
    details = hod.event(add_file.event_id)
    assert details["resource_persons"] == saved_list
    assert details["activity"][0]["action"] == "resource_persons_confirmed"

    # The person stays when the file they came from is removed.
    hod.send("DELETE", f"/documents/{profile}")
    assert hod.event(add_file.event_id)["resource_persons"][0]["document_id"] is None

    wrong = [{"name": "Someone", "type": "robot"}]
    assert hod.send("PUT", path, {"people": wrong}).status_code == 422
    elsewhere = [{"name": "Someone", "type": "other", "document_id": 1}]
    assert hod.send("PUT", path, {"people": elsewhere}).status_code == 422
    refused = people(KARTHIK).send("PUT", path, {"people": []})
    assert code(refused) == (403, "not_allowed")
    assert hod.send("PUT", path, {"people": []}).json() == []


def test_confirming_a_suggestion(people, seeded: Engine) -> None:
    """One sample event has details that nobody has confirmed yet."""
    with Session(seeded) as session:
        waiting = session.scalars(
            select(ResourcePerson).where(ResourcePerson.confirmed_by.is_(None))
        ).one()
        event_id, name = waiting.event_id, waiting.name
    details = people(DIVYA).event(event_id)
    assert details["title"] == "Lean Manufacturing Guest Lecture"
    assert details["resource_persons"][0]["confirmed"] is False
    in_charge = people(details["team"]["in_charge"]["id"])
    body = {
        "people": [
            {key: value for key, value in p.items() if key not in ("id", "confirmed")}
            for p in details["resource_persons"]
        ]
    }
    confirmed = in_charge.send("PUT", f"/events/{event_id}/resource-persons", body).json()
    assert confirmed[0]["name"] == name and confirmed[0]["confirmed"] is True


def test_speakers_can_be_listed_by_type(seeded: Engine) -> None:
    query = text(
        "SELECT e.title FROM resource_persons p JOIN events e ON e.id = p.event_id"
        " WHERE p.type = 'industry' AND p.confirmed_by IS NOT NULL"
        " AND e.start_date BETWEEN '2026-01-01' AND '2026-06-30' GROUP BY e.id ORDER BY e.id"
    )
    with seeded.connect() as connection:
        assert list(connection.scalars(query)) == ["Cloud Careers Talk", "Cloud Skills Workshop"]


def test_the_worker_reads_new_files_while_the_app_runs(add_file, people) -> None:
    http = people(CSE_HOD).http
    with http:  # Starts and stops the app around this block.
        document = add_file("a.pdf", pdf(["A circular for all students of the college"])).json()
        for _ in range(100):
            if http.get(f"/api/documents/{document['id']}").json()["index_status"] == "ready":
                return
            time.sleep(0.1)
    pytest.fail("The file was not read")
