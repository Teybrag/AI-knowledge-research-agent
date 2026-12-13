# Delivery Roadmap

## Phase 0 — Architecture

**Status: Complete.** The owner approved the architecture on December 12, 2026. See [architecture.md](architecture.md).

## Phase 1 — Development foundation

**Status: Complete.** Monorepo, FastAPI health endpoint, Next.js workspace, environment templates, and public-repository CI are in place.

## Phase 2 — Database, identity, and access boundaries

**Status: Deployed.** SQLAlchemy models cover users/workspaces, libraries, documents, chunks, jobs, research sessions, messages, and citations. Alembic installs the schema on the connected Supabase PostgreSQL database with pgvector. API endpoints scope reads and writes to the authenticated user's personal workspace. Hosted requests validate Supabase JWTs; local identity is limited to `APP_ENV=local`.

## Phase 3 — Upload and asynchronous ingestion

**Status: Deployed.** PDF and DOCX uploads are size/type/signature checked and content-deduplicated. Original files go to private local storage by default or the hosted private Supabase Storage bucket. The hosted API sends durable jobs to Vercel Queues; local development uses the PostgreSQL polling worker. Both paths extract selectable PDF text and DOCX paragraphs/tables and preserve page/location metadata. Local Ollama creates model embeddings; the hosted service creates deterministic lexical feature vectors without an external embedding model.

Scanned PDF OCR is not included yet.

## Phase 4 — Hybrid retrieval and citations

**Status: Implemented; quality benchmark pending.** The API filters by selected workspace libraries, searches pgvector and PostgreSQL full text, and fuses rankings. Local development asks Ollama for claims with evidence IDs. Hosted research defaults to source-only sentences; an explicit per-answer opt-in sends the question and retrieved passages, with internal source IDs, to Vercel AI Gateway for Meta Muse Ember 1.1 generation. Document names and page labels remain in the app. Requests ask Gateway to use a provider that disallows prompt training, do not request zero data retention, and have no paid-model fallback. Both paths validate evidence IDs and return stored source excerpts with citations. An evaluation set and measured abstention threshold are still needed.

## Phase 5 — Advanced research workflows

**Status: Planned.** Add session-scoped follow-ups, conversation memory, summaries, multi-document comparison, contradiction candidates, and exportable reports.

## Phase 6 — Product interface

**Status: Core path implemented.** Responsive overview, authenticated library management, PDF/DOCX upload and processing states, multi-library research form, and source citations are present. Add document preview/download, saved history, profile/settings, and drag-and-drop polish.

## Phase 7 — Evaluation and hardening

**Status: Started.** Unit tests cover extraction, chunk metadata, ranking fusion, and API health. CI starts PostgreSQL with pgvector and applies the migration. Add end-to-end upload/research integration tests, retrieval/faithfulness metrics, structured operational logging, rate limits, and deletion lifecycle coverage.

## Phase 8 — Free-tier portfolio deployment

**Status: Deployed; hosted generation opt-in pending rollout.** The public web app and FastAPI API run on Vercel. Supabase Free provides Auth, PostgreSQL/pgvector, and private file storage; Vercel Queues triggers hosted ingestion. API health and database readiness checks pass. Hosted research defaults to source-only answers; a consent checkbox enables Gateway generation. Complete account-based upload-to-citation smoke checks and review current plan quotas before treating this personal demo as a production service.
