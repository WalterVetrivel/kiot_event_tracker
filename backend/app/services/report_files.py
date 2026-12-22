"""Saves a finished report as a Word or Excel file."""

import io
import re

import docx
import openpyxl
from docx.enum.section import WD_ORIENT
from docx.shared import Pt
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.dates import in_words
from app.services.reports import Result, Row, Source

WHY_NOT = {
    "no_profile": "No resource person profile",
    "not_confirmed": "Resource person details not confirmed",
    "no_files": "No files to read",
    "not_quoted": "The assistant found no exact words to support its answer",
    "ai_limit": "The assistant's limit was reached",
    "ai_failed": "The assistant could not check this one",
}
NOT_CHECKED = "Could not be checked"


def plain(words: str) -> str:
    """Leaves out control characters, which Word and Excel files cannot hold."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", " ", words)


def dates(row: Row) -> str:
    first, last = in_words(row.start_date), in_words(row.end_date)
    return first if first == last else f"{first} to {last}"


def source_in_words(source: Source | None) -> str:
    return f"{source.document}, page {source.page}" if source else ""


def table(result: Result) -> tuple[list[str], list[list[str]]]:
    """One line for each resource person, so names can be sorted and filtered."""
    has_quotes = any(row.source and row.source.quote for row in result.rows)
    has_people = any(row.people for row in result.rows)
    headings = ["Event", "Date", "Host department", "Departments"]
    if has_people:
        headings += ["Resource person", "Designation", "Organisation"]
    headings += ["Source"]
    if has_quotes:
        headings += ["Words in the file"]
    lines = []
    for row in result.rows:
        for person in row.people or [None]:
            line = [row.title, dates(row), row.department, ", ".join(row.departments)]
            source = row.source
            if has_people:
                line += (
                    [person.name, person.designation or "", person.organisation or ""]
                    if person
                    else ["", "", ""]
                )
                if person and person.source and not has_quotes:
                    source = person.source
            line.append(source_in_words(source))
            if has_quotes:
                line.append((row.source and row.source.quote) or "")
            lines.append(line)
    return headings, lines


def as_excel(question: str, conditions: list[str], made_on: str, result: Result) -> bytes:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Report"
    headings, lines = table(result)

    def add(target, values: list[str], bold: bool = False) -> None:
        number = target.max_row + 1 if target.max_row > 1 or target["A1"].value else 1
        for column, value in enumerate(values, start=1):
            cell = target.cell(number, column)
            cell.value = plain(value)
            # Text that starts with = would otherwise run as a formula.
            cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if bold:
                cell.font = Font(bold=True)

    add(sheet, headings, bold=True)
    for line in lines:
        add(sheet, line)
    style_table(sheet, headings, lines)

    if result.not_checked:
        other = book.create_sheet(NOT_CHECKED)
        names = ["Event", "Date", "Why"]
        rows = [
            [entry.title, in_words(entry.start_date), WHY_NOT[entry.reason]]
            for entry in result.not_checked
        ]
        add(other, names, bold=True)
        for line in rows:
            add(other, line)
        style_table(other, names, rows)

    about = book.create_sheet("About")
    for line in [["Question", question], *(["Condition", words] for words in conditions)]:
        add(about, line)
    add(about, ["Made on", made_on])
    add(about, ["Events found", str(len(result.rows))])
    about.column_dimensions["A"].width = 16
    about.column_dimensions["B"].width = 80
    return saved(book)


def style_table(sheet, headings: list[str], lines: list[list[str]]) -> None:
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headings))}{len(lines) + 1}"
    for column in range(1, len(headings) + 1):
        sheet.cell(1, column).fill = PatternFill("solid", fgColor="20409A")
        sheet.cell(1, column).font = Font(bold=True, color="FFFFFF")
        longest = max(len(line[column - 1]) for line in [headings, *lines])
        sheet.column_dimensions[get_column_letter(column)].width = min(max(longest + 2, 12), 48)


def as_word(question: str, conditions: list[str], made_on: str, result: Result) -> bytes:
    file = docx.Document()
    section = file.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    file.styles["Normal"].font.size = Pt(10)
    file.add_heading(plain(question), 1)
    for words in conditions:
        file.add_paragraph(plain(words), style="List Bullet")
    found = len(result.rows)
    file.add_paragraph(f"{found} {'event' if found == 1 else 'events'}. Made on {made_on}.")
    headings, lines = table(result)
    if lines:
        add_word_table(file, headings, lines)
    if result.not_checked:
        file.add_heading(NOT_CHECKED, 2)
        add_word_table(
            file,
            ["Event", "Date", "Why"],
            [
                [entry.title, in_words(entry.start_date), WHY_NOT[entry.reason]]
                for entry in result.not_checked
            ],
        )
    return saved(file)


def add_word_table(file, headings: list[str], lines: list[list[str]]) -> None:
    made = file.add_table(rows=1, cols=len(headings), style="Light Grid Accent 1")
    for cell, words in zip(made.rows[0].cells, headings, strict=True):
        cell.text = plain(words)
    for line in lines:
        for cell, words in zip(made.add_row().cells, line, strict=True):
            cell.text = plain(words)


def saved(file) -> bytes:
    output = io.BytesIO()
    file.save(output)
    return output.getvalue()
