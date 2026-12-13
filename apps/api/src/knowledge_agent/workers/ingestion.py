"""Queue worker for parsing and embedding uploaded files."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from knowledge_agent.core.config import get_settings
from knowledge_agent.db.models import Document, DocumentChunk, DocumentVersion, IngestionJob
from knowledge_agent.db.session import get_session_factory
from knowledge_agent.services.ai import ResearchAIClient
from knowledge_agent.services.chunking import chunk_units
from knowledge_agent.services.local_storage import get_storage
from knowledge_agent.services.text_extraction import extract_document

logger = logging.getLogger(__name__)


def process_one(
    session: Session,
    client: ResearchAIClient | None = None,
    *,
    job_id: UUID | None = None,
) -> bool:
    now = datetime.now(UTC)
    abandoned_before = now - timedelta(minutes=10)
    statement = (
        select(IngestionJob)
        .options(
            joinedload(IngestionJob.document_version, innerjoin=True).joinedload(
                DocumentVersion.document, innerjoin=True
            )
        )
        .where(
            or_(
                IngestionJob.status.in_(["queued", "retry"]) & (IngestionJob.available_at <= now),
                (IngestionJob.status == "processing") & (IngestionJob.locked_at < abandoned_before),
            )
        )
    )
    if job_id is not None:
        statement = statement.where(IngestionJob.id == job_id)
    job = session.scalar(
        statement.order_by(IngestionJob.created_at)
        .with_for_update(skip_locked=True, of=IngestionJob)
        .limit(1)
    )
    if job is None:
        return False
    job.status = "processing"
    job.attempts += 1
    job.locked_at = now
    job.document_version.document.status = "processing"
    session.commit()

    version = job.document_version
    document = version.document
    try:
        content = get_storage().read(document.storage_key)
        with NamedTemporaryFile(
            suffix=Path(document.original_filename).suffix, delete=False
        ) as temp:
            temp.write(content)
            temp_path = Path(temp.name)
        try:
            units, page_count = extract_document(temp_path, document.mime_type)
        finally:
            temp_path.unlink(missing_ok=True)
        drafts = chunk_units(units)
        provider = client or ResearchAIClient()
        vectors: list[list[float]] = []
        for start in range(0, len(drafts), 32):
            vectors.extend(provider.embed([draft.text for draft in drafts[start : start + 32]]))
        session.query(DocumentChunk).filter_by(document_version_id=version.id).delete()
        session.add_all(
            [
                DocumentChunk(
                    document_version_id=version.id,
                    ordinal=draft.ordinal,
                    page_number=draft.page_number,
                    locator=draft.locator,
                    content=draft.text,
                    embedding=vector,
                    word_count=draft.word_count,
                )
                for draft, vector in zip(drafts, vectors, strict=True)
            ]
        )
        version.chunk_count = len(drafts)
        document.page_count = page_count
        document.status = "ready"
        document.status_message = None
        job.status = "succeeded"
        job.last_error = None
        job.locked_at = None
        session.commit()
    except Exception as exc:
        session.rollback()
        logger.exception("Document ingestion failed", extra={"job_id": str(job.id)})
        current = session.get(IngestionJob, job.id)
        current_document = session.get(Document, document.id)
        current.locked_at = None
        current.last_error = str(exc)[:1000]
        if current.attempts < current.max_attempts:
            current.status = "retry"
            current.available_at = datetime.now(UTC) + timedelta(
                seconds=30 * 2 ** (current.attempts - 1)
            )
            current_document.status = "queued"
            current_document.status_message = "Processing will retry automatically."
        else:
            current.status = "failed"
            current_document.status = "failed"
            current_document.status_message = str(exc)[:500]
        session.commit()
    return True


def run_worker() -> None:
    factory = get_session_factory()
    delay = get_settings().worker_poll_seconds
    while True:
        with factory() as session:
            worked = process_one(session)
        if not worked:
            time.sleep(delay)
