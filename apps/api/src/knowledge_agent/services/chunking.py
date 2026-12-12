"""Sentence-aware, page-preserving text chunking."""

from __future__ import annotations

import re
from dataclasses import dataclass

from knowledge_agent.services.text_extraction import TextUnit


@dataclass(frozen=True)
class ChunkDraft:
    ordinal: int
    text: str
    page_number: int | None
    locator: str
    word_count: int


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def chunk_units(
    units: list[TextUnit], *, target_words: int = 350, overlap_words: int = 60
) -> list[ChunkDraft]:
    if target_words < 50 or overlap_words < 0 or overlap_words >= target_words:
        raise ValueError(
            "Chunk sizes must be sensible and overlap must be smaller than chunk size."
        )

    chunks: list[ChunkDraft] = []
    for unit in units:
        sentences = _sentences(unit.text)
        current: list[str] = []
        current_words = 0

        def flush(
            page_number: int | None = unit.page_number,
            locator: str = unit.locator,
        ) -> None:
            nonlocal current, current_words
            if not current:
                return
            content = " ".join(current).strip()
            chunks.append(
                ChunkDraft(
                    ordinal=len(chunks),
                    text=content,
                    page_number=page_number,
                    locator=locator,
                    word_count=len(content.split()),
                )
            )
            tail: list[str] = []
            tail_words = 0
            for sentence in reversed(current):
                sentence_words = len(sentence.split())
                if tail_words + sentence_words > overlap_words:
                    break
                tail.insert(0, sentence)
                tail_words += sentence_words
            current = tail
            current_words = tail_words

        for sentence in sentences:
            words = sentence.split()
            if len(words) > target_words:
                if current:
                    flush()
                for start in range(0, len(words), target_words - overlap_words):
                    piece = " ".join(words[start : start + target_words])
                    if piece:
                        chunks.append(
                            ChunkDraft(
                                ordinal=len(chunks),
                                text=piece,
                                page_number=unit.page_number,
                                locator=unit.locator,
                                word_count=len(piece.split()),
                            )
                        )
                current = []
                current_words = 0
                continue

            if current and current_words + len(words) > target_words:
                flush()
            current.append(sentence)
            current_words += len(words)
        flush()

    return chunks
