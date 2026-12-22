"""Makes the sample circulars, profiles, attendance sheets and reports."""

import io
import random
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache
from textwrap import wrap
from xml.sax.saxutils import escape

import docx
import openpyxl
import pptx
from openpyxl.styles import Font
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.seed.events import EVENTS, SampleEvent
from app.seed.files import FILES, SampleFiles, Speaker

COLLEGE = "KIOT"
NAMES = """
Aarthi Bharath Chitra Dinesh Eswari Farhan Gokul Harini Irfan Janani Kishore Lavanya Manoj
Nivetha Pranav Ramya Santhosh Tamil Varun Yamini
"""
INITIALS = ["A", "B", "D", "G", "K", "M", "N", "P", "R", "S", "T", "V"]


@dataclass(frozen=True)
class SampleDocument:
    type: str
    name: str
    content: bytes


Lines = list[str]  # The first line is the heading. An empty line starts a new paragraph.


@lru_cache
def sample_documents(title: str) -> list[SampleDocument]:
    """Made once in each run, because drawing the scans takes a moment."""
    event = next(e for e in EVENTS if e.title == title)
    files = FILES.get(title)
    if files is None:
        return []
    short = title.replace(" ", "-")
    wanted = ["circular"]
    if files.participants:
        wanted += ["profile"] if files.speakers else []
        wanted += ["attendance", "report"]
    texts = {
        "circular": lambda: circular(event, files),
        "profile": lambda: profile(files.speakers),
        "report": lambda: report(event, files),
    }
    made = []
    for kind in wanted:
        if kind in files.missing:
            continue
        name = f"{short}-{kind}"
        if kind == "attendance":
            rows = attendance(event, files.participants)
            if kind in files.scanned:
                made.append(SampleDocument(kind, f"{name}.pdf", scan(sheet_lines(event, rows))))
            else:
                made.append(SampleDocument(kind, f"{name}.xlsx", excel(event, rows)))
        elif kind in files.scanned:
            made.append(scanned(kind, name, texts[kind]()))
        elif kind == "report":
            made.append(SampleDocument(kind, f"{name}.docx", word(texts[kind]())))
        else:
            made.append(SampleDocument(kind, f"{name}.pdf", pdf(texts[kind]())))
    if title == "Smart Campus Hackathon":
        made.append(SampleDocument("other", f"{short}-opening-slides.pptx", slides(event, files)))
    return made


# The words


def dates(event: SampleEvent) -> str:
    first = event.start_date
    last = first + timedelta(days=event.days - 1)
    if first == last:
        return f"{first.day} {first:%B %Y}"
    return f"{first.day} {first:%B %Y} to {last.day} {last:%B %Y}"


def circular(event: SampleEvent, files: SampleFiles) -> Lines:
    issued = event.start_date - timedelta(days=12)
    in_charge = event.team.split(",")[0]
    lines = [
        f"{COLLEGE} circular",
        f"Date: {issued.day} {issued:%B %Y}",
        "",
        f"Subject: {event.title}",
        "",
        f"The {event.departments} department will hold {event.title} on {dates(event)}"
        f" at {event.venue}. The aim is {files.purpose}.",
    ]
    if event.clubs:
        lines += ["", f"It is organised together with {event.clubs}."]
    if files.speakers:
        names = " and ".join(f"{s.name}, {s.organisation}" for s in files.speakers)
        lines += ["", f"Resource person: {names}."]
    lines += [
        "",
        "Students who wish to take part should give their names to their class adviser"
        " at least three days before the event. Please bring your college identity card.",
        "",
        f"For questions, contact {in_charge}, who is in charge of the event.",
    ]
    return lines


def profile(speakers: list[Speaker]) -> Lines:
    lines = ["Resource person profile"]
    for speaker in speakers:
        lines += [
            "",
            f"Name: {speaker.name}",
            f"Designation: {speaker.designation}",
            f"Organisation: {speaker.organisation}",
            "",
            speaker.about,
        ]
    return lines


def report(event: SampleEvent, files: SampleFiles) -> Lines:
    lines = [
        f"Report on {event.title}",
        f"Date: {dates(event)}",
        f"Venue: {event.venue}",
        f"Number of participants: {files.participants}",
        "",
        f"The event was held {files.purpose}.",
        "",
        files.held,
    ]
    if files.speakers:
        names = " and ".join(f"{s.name} of {s.organisation}" for s in files.speakers)
        lines += ["", f"The sessions were led by {names}."]
    lines += ["", f"Feedback: {files.feedback}"]
    return lines


def attendance(event: SampleEvent, count: int) -> list[list]:
    pick = random.Random(event.title)
    codes = [code.strip() for code in event.departments.split(",")]
    rows = []
    for number in range(1, count + 1):
        name = f"{pick.choice(NAMES.split())} {pick.choice(INITIALS)}"
        rows.append([number, name, pick.choice(codes), pick.choice(["II", "III", "IV"])])
    return rows


def sheet_lines(event: SampleEvent, rows: list[list]) -> Lines:
    shown = [f"{number}. {name}, {code}, year {year}" for number, name, code, year in rows[:24]]
    total = f"Total number of participants: {len(rows)}"
    lines = ["Attendance", event.title, f"Date: {dates(event)}", total, "", "First page of names:"]
    for line in shown:
        lines += ["", line]
    return lines


# The formats


def pdf(lines: Lines) -> bytes:
    output = io.BytesIO()
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    body.fontSize, body.leading = 12, 18
    page = SimpleDocTemplate(output, pagesize=A4, title=lines[0], invariant=1)
    parts = [Paragraph(escape(lines[0]), styles["Title"])]
    for line in lines[1:]:
        parts.append(Paragraph(escape(line), body) if line else Spacer(1, 6))
    page.build(parts)
    return output.getvalue()


def word(lines: Lines) -> bytes:
    file = docx.Document()
    file.add_heading(lines[0], 1)
    for line in lines[1:]:
        if line:
            file.add_paragraph(line)
    return saved(file)


def excel(event: SampleEvent, rows: list[list]) -> bytes:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Attendance"
    sheet.append([event.title])
    sheet.append(["No.", "Name", "Department", "Year"])
    for row in rows:
        sheet.append(row)
    for cell in [*sheet[1], *sheet[2]]:
        cell.font = Font(bold=True)
    sheet.column_dimensions["B"].width = 24
    sheet.column_dimensions["C"].width = 14
    return saved(book)


def slides(event: SampleEvent, files: SampleFiles) -> bytes:
    show = pptx.Presentation()
    first = show.slides.add_slide(show.slide_layouts[0])
    first.shapes.title.text = event.title
    first.placeholders[1].text = dates(event)
    second = show.slides.add_slide(show.slide_layouts[1])
    second.shapes.title.text = "How it works"
    second.placeholders[1].text = (
        "Form a team of up to five\nChoose a problem on the campus\n"
        "Build for 24 hours\nShow it to the judges in four minutes"
    )
    return saved(show)


def saved(file) -> bytes:
    output = io.BytesIO()
    file.save(output)
    return output.getvalue()


# Scans


def scanned(kind: str, name: str, lines: Lines) -> SampleDocument:
    """A clean PNG, a tilted JPG or a scanned PDF, so each way of adding a scan is covered."""
    match name:
        case "Cloud-Careers-Talk-profile":
            return SampleDocument(kind, f"{name}.png", scan(lines, "PNG"))
        case "Solar-Power-Design-Seminar-circular":
            return SampleDocument(kind, f"{name}.jpg", scan(lines, "JPEG", turn=90))
        case "Robotics-Hands-on-Workshop-report":  # Too blurred to read well
            return SampleDocument(kind, f"{name}.jpg", scan(lines, "JPEG", blur=3.3))
    return SampleDocument(kind, f"{name}.pdf", scan(lines, tilt=0.6))


def scan(
    lines: Lines, form: str = "PDF", tilt: float = 0, turn: int = 0, blur: float = 0.6
) -> bytes:
    """Draws the words as a grey picture of an A4 page at 200 dots per inch."""
    width, height, margin = 1654, 2339, 170
    page = Image.new("L", (width, height), 244)
    draw = ImageDraw.Draw(page)
    title, body = ImageFont.load_default(46), ImageFont.load_default(31)
    draw.text((margin, 150), lines[0], fill=40, font=title)
    top = 250
    for line in lines[1:]:
        for part in wrap(line, 78) or [""]:
            draw.text((margin, top), part, fill=45, font=body)
            top += 46 if part else 24
    page = page.rotate(tilt, fillcolor=244, resample=Image.Resampling.BICUBIC)
    page = page.filter(ImageFilter.GaussianBlur(blur))
    speckle = random.Random(lines[0])
    for _ in range(900):
        spot = speckle.randrange(width), speckle.randrange(height)
        page.putpixel(spot, speckle.randrange(120, 220))
    output = io.BytesIO()
    page.rotate(turn, expand=True).save(output, form, resolution=200, quality=82)
    return output.getvalue()
