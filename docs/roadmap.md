# Delivery Roadmap

## Phase 0 — Architecture

**Status: Complete.** The owner approved the architecture on December 12, 2026. See [architecture.md](architecture.md).

## Phase 1 — Development foundation

**Status: Complete.** Monorepo, FastAPI health endpoint, Next.js workspace, environment templates, and public-repository CI are in place.

## Phase 2 — Database, identity, and access boundaries

**Status: Implemented; remote PostgreSQL migration check pending CI.** SQLAlchemy models cover users/workspaces, libraries, documents, chunks, jobs, research sessions, messages, and citations. Alembic enables pgvector and installs the schema. API endpoints scope reads and writes to the authenticated user's personal workspace. Supabase JWT validation is optional; local identity is limited to `APP_ENV=local`.

## Phase 3 — Upload and asynchronous ingestion

**Status: Implemented.** PDF and DOCX uploads are size/type/signature checked and content-deduplicated. Original files go to private local storage by default, with an optional private Supabase Storage adapter. A PostgreSQL-backed worker extracts selectable PDF text and DOCX paragraphs/tables, preserves page/location metadata, chunks the text, creates local Ollama embeddings, and retries failures.

Scanned PDF OCR is not included yet.

## Phase 4 — Hybrid retrieval and citations

**Status: Implemented; quality benchmark pending.** The API filters by selected workspace libraries, searches pgvector and PostgreSQL full text, fuses rankings, asks Ollama for claims with evidence IDs, drops claims whose IDs are not in the retrieved set, and returns stored source excerpts with inline reference markers. An evaluation set and measured abstention threshold are still needed.

## Phase 5 — Advanced research workflows

**Status: Planned.** Add session-scoped follow-ups, conversation memory, summaries, multi-document comparison, contradiction candidates, and exportable reports.

## Phase 6 — Product interface

**Status: Core path implemented.** Responsive overview, authenticated library management, PDF/DOCX upload and processing states, multi-library research form, and source citations are present. Add document preview/download, saved history, profile/settings, and drag-and-drop polish.

## Phase 7 — Evaluation and hardening

**Status: Started.** Unit tests cover extraction, chunk metadata, ranking fusion, and API health. CI starts PostgreSQL with pgvector and applies the migration. Add end-to-end upload/research integration tests, retrieval/faithfulness metrics, structured operational logging, rate limits, and deletion lifecycle coverage.

## Phase 8 — Free-tier portfolio deployment

**Status: Not deployed.** The project uses GitHub Actions for public-repository CI and can be configured for a personal Vercel frontend with Supabase Auth/Postgres/private Storage. A complete hosted instance still needs a reachable API, worker, and model service; do not route private documents to a public model endpoint.

Deployment is complete only after the live upload-to-cited-answer flow works, quotas and privacy settings have been reviewed, and the public README describes actual availability.
