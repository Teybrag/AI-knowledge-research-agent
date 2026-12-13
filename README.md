# AI Knowledge & Research Agent

A private workspace for organizing PDF and Word documents, searching their contents, and asking questions with inline citations to the exact source passages.

**Maintainer:** [Teybrag_Kay](https://github.com/Teybrag)

## What works

- Private libraries and user-scoped API access. Local development uses a fixed local identity; optional Supabase Auth verifies signed access tokens.
- PDF and DOCX upload with size/type checks, duplicate detection, and a private local or Supabase Storage adapter.
- A PostgreSQL job queue with retrying ingestion. The hosted app triggers jobs through Vercel Queues; local development uses the polling worker.
- Local Ollama embeddings and answer generation. Hosted research defaults to source-only answers; an explicit per-answer opt-in enables Vercel AI Gateway generation while keeping the stable lexical feature vectors used by hosted retrieval.
- Retrieval combines vector and PostgreSQL full-text rankings. Every answer cites passages stored from the source document.
- Answers are assembled from claims whose source IDs were checked against retrieved chunks. Unsupported claims are dropped; cited excerpts come from stored document text.
- A responsive Next.js dashboard, library upload/status screens, and a multi-library research desk.
- Alembic schema migration and GitHub Actions checks that run against PostgreSQL with pgvector.

Scanned PDF OCR, source preview/download, saved conversation history UI, multi-step follow-ups, summary/compare/report flows, and the retrieval evaluation benchmark remain future work. This repository does not claim those features are complete.

## Free plans

The public source repository and CI are on [GitHub](https://github.com/Teybrag/AI-knowledge-research-agent). The local development workflow uses [Docker Compose](https://docs.docker.com/compose/) for PostgreSQL with pgvector and [Ollama](https://ollama.com/download) for local embeddings and language generation. Local data stays on your computer by default.

The hosted app is live at [ai-knowledge-research-agent.vercel.app](https://ai-knowledge-research-agent.vercel.app), backed by the [FastAPI service](https://ai-knowledge-research-agent-api.vercel.app) and its [API reference](https://ai-knowledge-research-agent-api.vercel.app/docs). [Supabase](https://supabase.com/docs/guides/integrations/vercel-marketplace) is connected through Vercel's Marketplace for PostgreSQL, Auth, and private file storage. [Vercel Queues](https://vercel.com/docs/queues) handles hosted document processing.

Hosted research defaults to source-only answers. Checking “Use hosted AI for this answer” sends the question and retrieved passages, with internal source IDs, to Vercel AI Gateway and Meta; document names and page labels stay in this app. The request asks Gateway to route only to a provider that disallows prompt training; it can fail if no eligible provider is available. This does not request zero data retention, and there is no paid-model fallback. Meta Muse Ember 1.1 is currently listed with free token pricing, but model availability, terms, and pricing can change. Vercel deployments use the function's OIDC token, so a separate model API key is not required. See [the current model listing](https://vercel.com/ai-gateway/models/meta/muse-ember-1.1), [Gateway prompt-training controls](https://vercel.com/docs/ai-gateway/security-and-compliance/disallow-prompt-training), and [Gateway authentication](https://vercel.com/docs/ai-gateway/authentication-and-byok).

The other services use GitHub's public-repository offering, Vercel Hobby, and Supabase Free; each has usage limits, and Vercel Hobby is for personal, non-commercial use. See [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [Vercel Hobby terms](https://vercel.com/docs/plans/hobby), and [Supabase pricing](https://supabase.com/pricing) for current limits.

## Run locally on Windows PowerShell

Prerequisites: Python 3.12, Node.js, npm, Docker Desktop, and Ollama.

From the repository root:

```powershell
docker compose -f infra/compose.yaml up -d db
Copy-Item apps/api/.env.example apps/api/.env
$env:SQLALCHEMY_CEXTENSION = "0"
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python.exe -m pip install -e "apps/api[dev]"
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
```

Apply the database migration and start the API. Keep this terminal open:

```powershell
Set-Location apps/api
.venv\Scripts\alembic.exe -c alembic.ini upgrade head
.venv\Scripts\python.exe -m uvicorn knowledge_agent.main:app --app-dir src --reload
```

In a second terminal, start the document worker:

```powershell
Set-Location apps/api
$env:SQLALCHEMY_CEXTENSION = "0"
.venv\Scripts\python.exe -m knowledge_agent.workers.run
```

In a third terminal, start the web app:

```powershell
Set-Location apps/web
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open `http://localhost:3000`. API documentation is at `http://localhost:8000/docs`. Local authentication is intended only for development. Uploaded files are kept under `data/local/` and are excluded from Git.

On managed Windows systems where application-control blocks SQLAlchemy's optional compiled extension, `SQLALCHEMY_CEXTENSION=0` selects its Python implementation. Other environments can omit that variable.

## Hosted services

The hosted web app uses Supabase Auth. Create an account from the sign-in screen to use private libraries. Uploaded PDF and DOCX files are stored in a private Supabase bucket, indexed asynchronously, and kept separate by account. The API and queue consumer run on Vercel; the database and files use the Supabase resource connected through Vercel.

The deployed service defaults to source-only retrieval. The research desk shows an explicit hosted-AI checkbox when the API is configured for Gateway; using it sends the question and retrieved passages, with internal source IDs, to the external Gateway/model provider. Document names and page labels stay in the app. The API requests a no-prompt-training provider and does not use a paid fallback, but it does not request zero data retention. The API health check is at `/api/v1/health`, database readiness is at `/api/v1/ready`, and OpenAPI is at `/openapi.json`.

## Checks

From the repository root after installing the API dependencies and web packages:

```powershell
apps/api/.venv/Scripts/python.exe -m pytest apps/api/tests
apps/api/.venv/Scripts/ruff.exe check apps/api/src apps/api/tests
Set-Location apps/web
npm run lint
npm run build
```

The GitHub Actions workflow additionally applies the migration to a fresh pgvector PostgreSQL service before running API checks.

## Architecture and delivery plan

- [System architecture and security boundaries](docs/architecture.md)
- [Delivery roadmap and current status](docs/roadmap.md)

The API publishes an OpenAPI schema at `/openapi.json`. License selection is still open; no license is claimed in this repository.
