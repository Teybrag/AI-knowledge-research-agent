"""Tenant-filtered hybrid retrieval and evidence-validated answers."""

from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from knowledge_agent.core.config import get_settings
from knowledge_agent.db.models import (
    Document,
    DocumentChunk,
    DocumentVersion,
    Library,
    Message,
    MessageCitation,
    ResearchSession,
    SessionLibrary,
)
from knowledge_agent.services.ai import ResearchAIClient


def reciprocal_rank_fusion(*ranked_lists: list[DocumentChunk], limit: int) -> list[DocumentChunk]:
    scores: dict[UUID, float] = {}
    chunks: dict[UUID, DocumentChunk] = {}
    for ranked in ranked_lists:
        for rank, chunk in enumerate(ranked, start=1):
            chunks[chunk.id] = chunk
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1 / (60 + rank)
    return sorted(chunks.values(), key=lambda chunk: scores[chunk.id], reverse=True)[:limit]


def build_cited_answer(claims: list[dict], allowed_ids: set[str]) -> tuple[str, list[str]]:
    """Keep only claims tied to retrieved chunks and add stable inline markers."""
    citation_ids: list[str] = []
    rendered: list[str] = []
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        text = claim.get("text")
        requested = claim.get("source_ids")
        if not isinstance(text, str) or not text.strip() or not isinstance(requested, list):
            continue
        sources = list(
            dict.fromkeys(
                source for source in requested if isinstance(source, str) and source in allowed_ids
            )
        )
        if not sources:
            continue
        markers = []
        for source in sources:
            if source not in citation_ids:
                citation_ids.append(source)
            markers.append(f"[{citation_ids.index(source) + 1}]")
        rendered.append(f"{text.strip()} {' '.join(markers)}")
    return "\n\n".join(rendered), citation_ids


def answer_question(
    session: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    library_ids: list[UUID],
    question: str,
    client: ResearchAIClient | None = None,
    use_hosted_ai: bool = False,
    gateway_token: str | None = None,
) -> dict:
    libraries = list(
        session.scalars(
            select(Library).where(
                Library.workspace_id == workspace_id, Library.id.in_(set(library_ids))
            )
        )
    )
    if len(libraries) != len(set(library_ids)):
        raise HTTPException(status_code=404, detail="One or more libraries were not found.")

    settings = get_settings()
    has_ready_document = session.scalar(
        select(Document.id)
        .where(Document.library_id.in_(set(library_ids)), Document.status == "ready")
        .limit(1)
    )
    if has_ready_document is None:
        return {
            "answer": "I couldn't find evidence for this question in the selected documents.",
            "citations": [],
            "insufficient_evidence": True,
            "model": "source-only evidence search",
        }
    provider = client or ResearchAIClient(settings)
    query_vector = provider.embed([question])[0]
    base = (
        select(DocumentChunk)
        .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(Document.library_id.in_(set(library_ids)), Document.status == "ready")
    )
    vector_rows = list(
        session.scalars(
            base.order_by(DocumentChunk.embedding.cosine_distance(query_vector)).limit(
                settings.retrieval_top_k * 3
            )
        )
    )
    terms = func.plainto_tsquery("english", question)
    text_rows = list(
        session.scalars(
            base.where(DocumentChunk.search_vector.op("@@")(terms))
            .order_by(func.ts_rank_cd(DocumentChunk.search_vector, terms).desc())
            .limit(settings.retrieval_top_k * 3)
        )
    )
    selected = reciprocal_rank_fusion(vector_rows, text_rows, limit=settings.retrieval_top_k)
    if not selected:
        return {
            "answer": "I couldn't find evidence for this question in the selected documents.",
            "citations": [],
            "insufficient_evidence": True,
            "model": "source-only evidence search",
        }

    source_rows = session.execute(
        select(DocumentChunk, Document, Library)
        .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .join(Library, Document.library_id == Library.id)
        .where(DocumentChunk.id.in_([chunk.id for chunk in selected]))
    ).all()
    by_chunk = {chunk.id: (chunk, document, library) for chunk, document, library in source_rows}
    evidence: list[dict[str, str]] = []
    for chunk in selected:
        source = by_chunk[chunk.id]
        evidence.append(
            {
                "source_id": str(chunk.id),
                "document": source[1].original_filename,
                "location": f"page {chunk.page_number}" if chunk.page_number else chunk.locator,
                "text": chunk.content[:5000],
            }
        )
    generated = provider.answer(
        question,
        evidence,
        use_hosted_ai=use_hosted_ai,
        gateway_token=gateway_token,
    )
    known = {str(chunk.id) for chunk in selected}
    claims = generated.get("claims", [])
    if not isinstance(claims, list):
        claims = []
    answer, source_ids = build_cited_answer(claims, known)
    insufficient = bool(generated.get("insufficient_evidence", False)) or not source_ids
    if insufficient and not answer:
        answer = "The selected documents do not provide enough evidence to answer."

    citations = []
    for source_id in source_ids:
        chunk, document, _library = by_chunk[UUID(source_id)]
        citations.append(
            {
                "source_id": chunk.id,
                "document_id": document.id,
                "document_name": document.original_filename,
                "page_number": chunk.page_number,
                "locator": chunk.locator,
                "excerpt": chunk.content,
            }
        )

    research_session = ResearchSession(
        workspace_id=workspace_id, owner_user_id=owner_user_id, title=question[:180]
    )
    session.add(research_session)
    session.flush()
    session.add_all(
        [
            SessionLibrary(session_id=research_session.id, library_id=item)
            for item in set(library_ids)
        ]
    )
    message = Message(
        session_id=research_session.id,
        role="assistant",
        content=answer,
        model_name=provider.model_name(use_hosted_ai),
        retrieval_metadata={
            "question": question,
            "source_ids": source_ids,
            "hosted_ai_used": settings.ai_backend == "vercel_gateway" and use_hosted_ai,
        },
    )
    session.add(message)
    session.flush()
    session.add_all(
        [
            MessageCitation(
                message_id=message.id,
                chunk_id=citation["source_id"],
                rank=rank,
                quote=citation["excerpt"],
            )
            for rank, citation in enumerate(citations, start=1)
        ]
    )
    session.commit()
    return {
        "answer": answer,
        "citations": citations,
        "insufficient_evidence": insufficient,
        "model": provider.model_name(use_hosted_ai),
    }
