# System Architecture

**Status:** The local workflow and hosted personal demo are implemented. The hosted API uses Supabase Free services and Vercel Hobby compute; advanced research workflows and evaluation remain future work.

## 1. Product boundary

The first release is a single-user-to-small-workspace research product for private PDF and DOCX libraries. It demonstrates the full engineering path: secure upload, asynchronous document processing, retrieval, evidence-grounded generation, citations, evaluation, and a responsive research interface.

The first release is not intended to promise enterprise scale, guaranteed uptime, or autonomous web research. The system answers from documents the user has selected. External web search can be a later, separately cited source connector.

## 2. Recommended technology choices

| Area | Choice | Why it fits |
| --- | --- | --- |
| Web app | Next.js, React, TypeScript | A typed, component-based interface for the library, research workspace, source viewer, and account screens. |
| UI | Tailwind CSS and shadcn/ui | Fast, reusable styling primitives that can support a polished product interface without a paid component service. |
| API | Python, FastAPI, Pydantic | Typed request/response validation, asynchronous endpoints, and generated OpenAPI documentation. |
| Database access | SQLAlchemy 2 and Alembic | Explicit relational models, transaction boundaries, and reviewed schema migrations. |
| RAG framework | Direct SQLAlchemy/PostgreSQL implementation | The initial feature set is small enough to keep retrieval SQL, tenant filters, ranking, and citation checks explicit without a second orchestration dependency. |
| PDF / Word extraction | PyMuPDF and python-docx | Separate, established parsers for page-aware PDF extraction and DOCX paragraphs/tables. |
| Database | PostgreSQL with pgvector | One durable store for application records, vector embeddings, and PostgreSQL full-text search. |
| Authentication | Supabase Auth | Managed sign-in for the portfolio build; the API verifies access tokens and derives the actor from the token subject. |
| File storage | Private local directory in development; private Supabase Storage in the hosted app | The browser never receives the service-role key. |
| Ingestion queue | PostgreSQL `ingestion_jobs` table; Vercel Queues trigger for hosted jobs | The database records job state and retries; Vercel Queues delivers hosted work. Local development polls the database. |
| Embeddings | Ollama locally; deterministic 768-dimension lexical feature vectors when hosted | Hosted embedding and retrieval do not send document text to an embedding provider. Changing embedding strategy requires re-indexing. |
| Generation | Ollama `qwen2.5:3b` locally; source-only by default when hosted, with explicit opt-in to Vercel AI Gateway and Meta Muse Ember 1.1 | The hosted model receives the question and retrieved passage text with internal source IDs only after per-answer consent; document names and page labels remain in the app. Requests set `disallowPromptTraining`; zero data retention is not requested. |
| Evaluation | A versioned JSONL benchmark plus a small evaluation module; Ragas may be added after the baseline | Retrieval metrics can be computed deterministically; judge-based metrics can use the same local model and be reported separately. |
| Local environment | Docker Compose, Python virtual environment, Node.js LTS | Reproducible local Postgres/pgvector and app services without needing a cloud account to develop. |
| CI | GitHub Actions | Run formatting, type checks, and automated tests on pushes and pull requests within GitHub's free public-repository offering. |

Model identifiers and library versions will be pinned when implementation begins. Model swaps must not change the embedding dimension without an explicit database migration and re-index operation.

## 3. System diagram

```mermaid
flowchart TB
    subgraph Client[Browser]
        UI[Next.js + TypeScript\nDashboard / Library / Research]
        AUTHUI[Supabase Auth client]
        SRC[Source panel\nDocument · page · passage]
        UI --> AUTHUI
        UI --> SRC
    end

    subgraph App[Application services]
        API[FastAPI /api/v1]
        ID[JWT validation + workspace authorization]
        ING[Ingestion service]
        RET[Retrieval service\nvector + lexical ranking]
        RES[Research service\nanswer · summarize · compare]
        WORKER[Ingestion worker]
        QUEUE[Vercel Queues]
        API --> ID
        API --> ING
        API --> QUEUE
        QUEUE --> WORKER
        API --> RET
        API --> RES
        WORKER --> ING
    end

    subgraph Data[Supabase / PostgreSQL]
        PG[(Postgres + pgvector\nmetadata · chunks · vectors · sessions)]
        JOBS[(Durable ingestion jobs)]
        OBJECTS[Private object bucket]
        SA[Supabase Auth]
    end

    subgraph Models[Local model services]
        PARSE[PyMuPDF / python-docx]
        EMB[Ollama embeddings]
        OLLAMA[Ollama chat model]
    end

    UI -->|Bearer token| API
    AUTHUI --> SA
    ID -->|verify JWT| SA
    ING -->|document + status| PG
    ING -->|private object key| OBJECTS
    ING --> JOBS
    WORKER --> JOBS
    WORKER --> OBJECTS
    WORKER --> PARSE
    PARSE --> EMB
    EMB --> PG
    RET --> PG
    RES -. local generation .-> OLLAMA
    RES -->|answer with source IDs| API
```

## 4. Request and processing workflow

### Document upload and indexing

1. The browser obtains a Supabase Auth access token and calls the FastAPI upload endpoint.
2. The API verifies the token, derives the user ID from its subject, checks workspace membership, validates extension, MIME type, file signature, and configured size limits.
3. The API writes the original to a private local directory or a private Supabase bucket under a server-generated path. It records a document row and an `queued` job; duplicate content in one library is rejected by SHA-256.
4. In the hosted app, Vercel Queues triggers the consumer. Local development uses a polling worker. The consumer claims a queued job, marks the document `processing`, and downloads the private object using server credentials.
5. The parser extracts text while preserving PDF page numbers and DOCX paragraph/table order. Empty or unreadable files fail with a clear status and reason. Image-only PDFs need OCR, which is not implemented yet.
6. A page/section-aware chunker creates overlapping chunks with document, page, section, and chunk-order metadata. Chunk size and overlap are configuration, not hidden constants.
7. Local Ollama or the hosted lexical feature encoder creates vectors. A transaction writes chunks and vectors and marks the document `ready`; failures are retried with bounded attempts and then marked `failed`.

### Research question

1. The API verifies identity and confirms every selected library belongs to the caller's personal workspace.
2. The retrieval service embeds the query, filters to the authorized workspace/library/document set, retrieves vector candidates and PostgreSQL full-text candidates, and fuses the rankings. Optional reranking is a later measured improvement.
3. The research service assembles a bounded evidence pack with stable source IDs and page metadata. Prior conversation is included only within the same authorized session and does not replace evidence retrieval.
4. Local development asks Ollama for separate claims with source IDs. Hosted research defaults to matching source sentences. Only an explicit per-answer opt-in sends the question and retrieved passage text with internal source IDs to Vercel AI Gateway; document names and page labels stay in the app. The request filters for a provider that disallows prompt training; if none qualifies, it fails without a paid fallback. The API validates citation IDs and adds inline markers.
5. The API stores a research session, answer, and citations, and returns the source text and an explicit insufficient-evidence result. A history/follow-up UI is not implemented yet.
6. The source panel opens the authorized document at the cited page/passage. A citation is never accepted merely because the model returned a plausible document name or page number.

### Summaries, comparison, and reports

These operations are planned extensions. They should use the same retrieval and citation pipeline and keep hosted document content within the configured data services.

## 5. Retrieval and evidence design

- Store each chunk's text, document version, workspace/library IDs, page number or paragraph locator, section heading, chunk order, token estimate, and embedding.
- Use a vector index for semantic similarity and a GIN-backed PostgreSQL full-text index for lexical matching. Merge the two result lists using reciprocal rank fusion; record retrieval settings for reproducibility.
- Apply workspace and selected-library filters in SQL before returning candidates. Never retrieve across tenants and filter afterward.
- Keep citations as references to immutable chunk/version IDs. A cited excerpt is rendered from stored source text, not reconstructed by the model.
- Validate that every answer citation points to an evidence-pack ID and that every evidence item belongs to the current authorized workspace.
- If the evidence pack is empty or below a measured relevance threshold, return “I could not find this in the selected documents” instead of asking the model to guess.

## 6. Data model (initial)

| Table | Purpose | Important fields / relationships |
| --- | --- | --- |
| `workspaces` | Tenant and user library boundary | `id`, `name`, `created_at` |
| `workspace_members` | User/workspace access | `workspace_id`, `auth_user_id`, `role` |
| `libraries` | Named collections within a workspace | `id`, `workspace_id`, `name` |
| `documents` | File metadata and processing state | `id`, `library_id`, `storage_key`, `sha256`, `mime_type`, `status`, `page_count`, timestamps |
| `document_versions` | Immutable source version for re-indexing | `id`, `document_id`, `version`, parser/model metadata |
| `document_chunks` | Source text and vectors | `id`, `document_version_id`, `ordinal`, `page_number`, `locator`, `content`, `embedding`, `search_vector` |
| `ingestion_jobs` | Durable asynchronous work and retry state | `id`, `document_version_id`, `status`, `attempts`, `available_at`, `locked_at`, `last_error` |
| `research_sessions` | A focused research conversation | `id`, `workspace_id`, `owner_user_id`, `title`, timestamps |
| `session_libraries` | Documents available to a session | `session_id`, `library_id` |
| `messages` | User prompts and assistant responses | `id`, `session_id`, `role`, `content`, `created_at`, model/retrieval metadata |
| `message_citations` | Verified citation mapping for an answer | `message_id`, `chunk_id`, `rank`, `quoted_text` |

Authentication identities remain in Supabase Auth; application tables refer to the Auth user ID and do not copy passwords or provider tokens. Cascading deletes and file cleanup need explicit lifecycle rules before implementation.

## 7. Security and reliability boundaries

- The browser never receives a service-role key, database password, model secret, or unrestricted storage credential.
- The API validates Supabase JWTs using the provider's public signing keys, then derives user and workspace identity from trusted token claims and database membership.
- Enable row-level security for tables exposed through Supabase APIs. The FastAPI data layer also scopes every query by authorized workspace. Never accept `owner_user_id` or `workspace_id` from an untrusted client as proof of access.
- The document bucket is private. Use narrowly scoped storage policies and short-lived signed URLs only when a preview needs them.
- Set upload limits, validate file signatures, normalize paths, and return safe error messages. Do not log raw document text, credentials, or full prompts by default.
- Use parameterized SQL, HTTPS, restrictive CORS, per-user request limits, and secret values from environment variables.
- Persist job attempts and terminal failure states. Make indexing idempotent so a worker restart cannot silently duplicate a document's chunks.
- Add structured logs with request/job IDs, health checks, and database/worker status before deployment.

## 8. Free-tier and privacy plan

The local workflow uses free/open-source software and no paid model API: GitHub for source control and public-repository CI, Docker Compose with the pgvector PostgreSQL image, and Ollama for local embedding and generation. The hosted personal demo uses Vercel and Supabase free offerings, which have limits and do not provide production guarantees.

| Service | Planned use | Current free-plan reality |
| --- | --- | --- |
| GitHub | Public source repository and CI | Public project ownership and workflow history under the owner's account. |
| GitHub public repository | Source, issue tracking, CI | Standard GitHub-hosted Actions runners are free for public repositories, per the official billing documentation. |
| Supabase Free | Postgres/pgvector, Auth, private file storage | Connected through Vercel Marketplace. The free tier has quotas and may pause inactive projects. Keep backups of anything important. |
| Vercel Hobby | Personal portfolio frontend and FastAPI API | Vercel describes Hobby as for personal, non-commercial use. Vercel Queues are in Beta and available on all plans; usage limits apply. |
| Ollama + local model | Embeddings and generation | No per-request provider charge; inference uses the developer's computer. Model speed depends on available memory/CPU/GPU. |
| pgvector PostgreSQL Docker image | Local vector database | Runs locally without a hosted database account; the developer supplies disk and compute. |
| Vercel AI Gateway + Meta Muse Ember 1.1 | Optional hosted answer generation | The model listing currently reports free token pricing; price and availability can change. Requests ask for a provider that disallows prompt training but do not request zero data retention. No paid-model fallback is configured. |

**Current path:** local development uses Postgres/pgvector, Ollama, and private local storage. The hosted demo uses the Vercel web/API projects, Vercel Queues, and Supabase Auth/Postgres/private Storage. Hosted research is source-only by default; an explicit opt-in calls Vercel AI Gateway with retrieved passages. Free plans have limits and do not guarantee uptime, backups, privacy, or capacity.

Official plan and security references (checked December 2026):

- [Supabase pricing](https://supabase.com/pricing) · [pgvector and vector columns](https://supabase.com/docs/guides/ai/vector-columns) · [private Storage access control](https://supabase.com/docs/guides/storage/security/access-control)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby)
- [Render free service limits](https://render.com/docs/free)
- [Ollama local model setup](https://ollama.com/download)
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## 9. Planned repository layout

```text
knowledge-research-agent/
├── apps/
│   ├── api/
│   │   ├── src/knowledge_agent/
│   │   │   ├── api/v1/                 # Routes and dependencies
│   │   │   ├── core/                   # Settings, auth, logging, errors
│   │   │   ├── db/                     # SQLAlchemy models, session, migrations
│   │   │   ├── schemas/                # Pydantic request/response types
│   │   │   ├── repositories/           # Scoped persistence queries
│   │   │   ├── services/
│   │   │   │   ├── ingestion/          # Validate, parse, clean, chunk, embed
│   │   │   │   ├── retrieval/          # Hybrid candidate search and ranking
│   │   │   │   └── research/           # Answers, compare, summary, citations
│   │   │   └── workers/                # Durable ingestion job consumer
│   │   └── tests/{unit,integration}/
│   └── web/
│       ├── app/                        # Dashboard, library, research, settings
│       ├── components/                 # Layout, upload, chat, citations, viewer
│       ├── features/                   # Feature-scoped UI and API hooks
│       └── tests/
├── docs/
│   ├── architecture.md
│   ├── roadmap.md
│   └── api/                            # OpenAPI export and endpoint guide
├── evaluation/
│   ├── datasets/                       # Public or synthetic benchmark examples
│   └── reports/                        # Versioned evaluation summaries
├── infra/
│   ├── compose.yaml                    # Local Postgres/pgvector and services
│   └── migrations/                    # Database migrations
├── .env.example                        # Names only; never real secrets
├── .github/workflows/                  # CI and deployment workflows
└── README.md
```

## 10. Decisions deferred until implementation

- Exact supported file-size/page limits and chunk token size.
- Supabase Auth sign-in method and workspace invitation flow.
- The Ollama generation model after checking local hardware and quality on an evaluation set.
- Whether a reranker improves measured retrieval enough to justify its latency and model footprint.
- License and screenshot policy.
- Public demo model provider, if any, and its disclosure/consent language.
