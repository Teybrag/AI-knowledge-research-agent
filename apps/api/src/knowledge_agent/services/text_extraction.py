"""Text extraction for page-aware PDF and structure-aware DOCX ingestion."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import fitz
from docx import Document as WordDocument
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass(frozen=True)
class TextUnit:
    text: str
    page_number: int | None
    locator: str


def clean_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).replace("\u00ad", "")
    normalized = "".join(
        character for character in normalized if character in "\n\t" or ord(character) >= 32
    )
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r" *\n *", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def extract_pdf(path: Path) -> tuple[list[TextUnit], int]:
    units: list[TextUnit] = []
    with fitz.open(path) as document:
        page_count = document.page_count
        for index, page in enumerate(document):
            text = clean_text(page.get_text("text", sort=True))
            if text:
                units.append(
                    TextUnit(text=text, page_number=index + 1, locator=f"page:{index + 1}")
                )
    if not units:
        raise ValueError(
            "No selectable text was found. Scanned PDFs need OCR before they can be indexed."
        )
    return units, page_count


def _table_text(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = [clean_text(cell.text) for cell in row.cells]
        rows.append(" | ".join(cell for cell in cells if cell))
    return "\n".join(row for row in rows if row)


def extract_docx(path: Path) -> tuple[list[TextUnit], None]:
    document = WordDocument(path)
    units: list[TextUnit] = []
    paragraph_index = 0
    table_index = 0
    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            paragraph_index += 1
            text = clean_text(block.text)
            if text:
                style = block.style.name if block.style else ""
                prefix = f"{style}: " if style.startswith("Heading") else ""
                units.append(
                    TextUnit(
                        text=f"{prefix}{text}",
                        page_number=None,
                        locator=f"paragraph:{paragraph_index}",
                    )
                )
        elif isinstance(block, Table):
            table_index += 1
            text = clean_text(_table_text(block))
            if text:
                units.append(TextUnit(text=text, page_number=None, locator=f"table:{table_index}"))
    if not units:
        raise ValueError("The DOCX file contains no readable paragraphs or table text.")
    return units, None


def extract_document(path: Path, mime_type: str) -> tuple[list[TextUnit], int | None]:
    if mime_type == "application/pdf":
        return extract_pdf(path)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return extract_docx(path)
    raise ValueError("Only PDF and DOCX files are supported.")
