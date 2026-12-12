"""Vercel Queue subscriber entry point."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from knowledge_agent.workers.vercel_queue import ingest_document  # noqa: E402

__all__ = ["ingest_document"]
