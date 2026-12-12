from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import fitz
from docx import Document as WordDocument

from knowledge_agent.services.chunking import chunk_units
from knowledge_agent.services.research import build_cited_answer, reciprocal_rank_fusion
from knowledge_agent.services.text_extraction import TextUnit, extract_document


def test_chunking_keeps_source_location_and_overlap() -> None:
    sentences = [f"Sentence {index} carries several useful source words." for index in range(30)]
    chunks = chunk_units(
        [TextUnit(" ".join(sentences), 4, "page:4")], target_words=55, overlap_words=12
    )

    assert len(chunks) > 1
    assert all(chunk.page_number == 4 and chunk.locator == "page:4" for chunk in chunks)
    assert all(chunk.word_count == len(chunk.text.split()) for chunk in chunks)
    assert sentences[6] in chunks[0].text
    assert sentences[6] in chunks[1].text


def test_pdf_extraction_preserves_page_number(tmp_path: Path) -> None:
    path = tmp_path / "source.pdf"
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "Evidence on the first page.")
    pdf.new_page().insert_text((72, 72), "Evidence on the second page.")
    pdf.save(path)
    pdf.close()

    units, page_count = extract_document(path, "application/pdf")

    assert page_count == 2
    assert [unit.page_number for unit in units] == [1, 2]


def test_docx_extraction_keeps_paragraphs_and_table(tmp_path: Path) -> None:
    path = tmp_path / "source.docx"
    document = WordDocument()
    document.add_heading("Findings", level=1)
    document.add_paragraph("The analysis covers three groups.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Group"
    table.cell(0, 1).text = "Result"
    document.save(path)

    units, page_count = extract_document(
        path, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    assert page_count is None
    assert units[0].text == "Heading 1: Findings"
    assert units[-1].locator == "table:1"
    assert "Group | Result" in units[-1].text


def test_rank_fusion_combines_vector_and_text_results() -> None:
    shared = SimpleNamespace(id=uuid4(), name="shared")
    vector_only = SimpleNamespace(id=uuid4(), name="vector")
    text_only = SimpleNamespace(id=uuid4(), name="text")

    ranked = reciprocal_rank_fusion([shared, vector_only], [shared, text_only], limit=3)

    assert ranked == [shared, vector_only, text_only]


def test_cited_answer_drops_claims_with_unretrieved_sources() -> None:
    answer, citations = build_cited_answer(
        [
            {"text": "Supported finding", "source_ids": ["allowed", "invented"]},
            {"text": "Unsupported claim", "source_ids": ["invented"]},
        ],
        {"allowed"},
    )

    assert answer == "Supported finding [1]"
    assert citations == ["allowed"]
