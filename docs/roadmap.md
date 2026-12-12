# Delivery Roadmap

This project is built in reviewable phases. Each phase ends with a working result and evidence that its acceptance criteria are met before the next phase begins.

## Phase 0 — Architecture review

**Status:** Complete; the owner approved the architecture on December 12, 2026.

- Review the system diagram, technology choices, data model, privacy boundaries, free-tier plan, and proposed repository layout in [architecture.md](architecture.md).
- Confirm or revise the architecture before implementation starts.
- Confirm the license before publishing reusable source code beyond the documentation foundation.

**Exit criteria:** Architecture approved. License choice remains open and will be recorded before the project invites external reuse.

## Phase 1 — Development foundation

**Status:** Complete on December 12, 2026.

- Add monorepo structure, backend/frontend package configuration, lint/type checks, and environment templates.
- Add health/readiness endpoints and an initial responsive application shell.
- Add GitHub Actions checks with no secrets in the repository.

**Verified:** Four API tests pass; Ruff and Next.js lint pass; the optimized Next.js build succeeds; the dashboard and API return HTTP 200; GitHub Actions passes on the public repository.

**Exit criteria:** The API and web app start locally from documented commands; health checks pass; CI validates the current application foundation.

## Phase 2 — Database, identity, and workspace boundary

- Create SQLAlchemy models and Alembic migrations for workspaces, membership, libraries, documents, jobs, sessions, messages, chunks, and citations.
- Add a local Postgres/pgvector service configuration and verify migrations against PostgreSQL.
- Enable pgvector and full-text search support.
- Add Supabase JWT verification, authorization dependencies, workspace scoping, and row-level security policies where data is exposed through Supabase APIs.

**Exit criteria:** Migrations can be applied and rolled back locally; access checks keep one workspace from reading another; API docs describe the initial contracts.

## Phase 3 — Secure upload and asynchronous ingestion

- Implement PDF/DOCX upload validation, private storage, idempotency, document status, and retryable background jobs.
- Extract page-aware text, normalize it, and create chunks with traceable source metadata.
- Generate local embeddings and write vectors, lexical indexes, and job state.

**Exit criteria:** A small test corpus can be uploaded and processed end to end; invalid, empty, duplicate, and failed files produce clear states without leaked content.

## Phase 4 — Retrieval and source verification

- Implement vector search, Postgres full-text search, workspace filters, and reciprocal-rank fusion.
- Return stable evidence IDs, document labels, pages, and passages.
- Add abstention thresholds and server-side validation of model citations.

**Exit criteria:** A curated retrieval set measures recall@k/MRR; citations resolve to the right stored version/page; unrelated questions do not produce fabricated references.

## Phase 5 — Research workflows

- Add streaming Q&A, session-scoped follow-ups, summaries, multi-document comparison, contradiction candidates, and report export.
- Keep generation behind a provider interface; local Ollama remains the default.
- Add explicit prompt and model metadata to each answer for reproducibility.

**Exit criteria:** Each workflow returns evidence-linked outputs and handles insufficient evidence clearly; conversation context cannot cross workspace/session boundaries.

## Phase 6 — Product interface

- Build dashboard, library, drag/drop upload, processing states, research workspace, history, source preview, and settings.
- Support keyboard access, responsive layouts, loading/error/empty states, and clear privacy/status text.

**Exit criteria:** A user can complete the upload-to-cited-answer journey without API tooling; key layouts work on desktop and mobile widths.

## Phase 7 — Evaluation, hardening, and observability

- Maintain a versioned evaluation corpus with expected evidence and answer criteria.
- Report retrieval quality, answer relevance, faithfulness, citation coverage, abstention behavior, latency, and token/model metadata.
- Add unit/integration coverage, structured logs, rate limits, upload limits, dependency checks, and migration/deletion lifecycle checks.

**Exit criteria:** Benchmark results are reproducible; failures are observable without logging document content or secrets; security review items are resolved or documented.

## Phase 8 — Free-tier portfolio demo

- Deploy a personal frontend to Vercel Hobby, persistent demo database/files to Supabase Free, and optionally the API to Render Free.
- Keep all document files in private storage. Do not rely on Render's ephemeral filesystem or expiring free database.
- Use local Ollama for private data. If a hosted free-tier model is chosen for public sample documents, disclose its provider/data terms and never route private documents to it.
- Add architecture diagrams, endpoint docs, a short screen recording or screenshots, deployment notes, and limitations.

**Exit criteria:** The public demo works within plan limits, critical flows are documented, no secrets or personal documents are in the repository, and the README accurately distinguishes implemented features from roadmap items.
