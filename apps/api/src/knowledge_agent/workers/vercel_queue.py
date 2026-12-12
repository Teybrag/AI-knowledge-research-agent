"""Vercel Queue subscriber for durable document ingestion."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from vercel.queue import RetryAfter, subscribe


@subscribe(topic="document-ingestion", retry_after=30, max_concurrency=3)
async def ingest_document(message: dict[str, str]) -> None:
    try:
        job_id = UUID(message["job_id"])
    except (KeyError, ValueError) as exc:
        raise ValueError("Queue message has no valid job_id.") from exc

    from knowledge_agent.db.models import IngestionJob
    from knowledge_agent.db.session import get_session_factory
    from knowledge_agent.workers.ingestion import process_one

    with get_session_factory()() as session:
        process_one(session, job_id=job_id)
        job = session.get(IngestionJob, job_id)
        if job is None or job.status in {"succeeded", "failed"}:
            return
        if job.status == "processing":
            raise RetryAfter(60)
        delay = max(1, int((job.available_at - datetime.now(UTC)).total_seconds()))
        raise RetryAfter(min(delay, 900))
