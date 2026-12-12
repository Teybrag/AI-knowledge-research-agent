# AI Knowledge & Research Agent

A private workspace for organizing PDF and Word documents, searching their contents, and asking questions with inline citations to the exact source passages.

**Maintainer:** [Teybrag_Kay](https://github.com/Teybrag)

## What works

- Private libraries and user-scoped API access. Local development uses a fixed local identity; optional Supabase Auth verifies signed access tokens.
- PDF and DOCX upload with size/type checks, duplicate detection, and a private local or Supabase Storage adapter.
- A PostgreSQL job queue with a retrying background worker, PDF page-aware extraction, DOCX paragraph/table extraction, and overlapping source chunks.
- Local Ollama embeddings and answer generation. Retrieval combines pgvector cosine search with PostgreSQL full-text search, then fuses the rankings.
- Answers are assembled from claims whose source IDs were checked against retrieved chunks. Unsupported claims are dropped; cited excerpts come from stored document text.
- A responsive Next.js dashboard, library upload/status screens, and a multi-library research desk.
- Alembic schema migration and GitHub Actions checks that run against PostgreSQL with pgvector.

Scanned PDF OCR, source preview/download, saved conversation history UI, multi-step follow-ups, summary/compare/report flows, and the retrieval evaluation benchmark remain future work. This repository does not claim those features are complete.

## Free development stack

The complete local workflow uses open-source software and needs no paid AI API: [GitHub](https://github.com/Teybrag/AI-knowledge-research-agent) stores the project and runs CI for this public repository; [Docker Compose](https://docs.docker.com/compose/) runs PostgreSQL with pgvector; [Ollama](https://ollama.com/download) runs embeddings and the language model on your own computer. The pgvector database and uploaded files stay local by default.

Optional hosted components are wired for a personal portfolio setup: Supabase can provide PostgreSQL, Auth, and a private Storage bucket; the Next.js app can be imported into Vercel Hobby. Supabase currently lists a free plan with limits, and Vercel describes Hobby as for personal, non-commercial use. Check their current [Supabase pricing](https://supabase.com/pricing) and [Vercel Hobby terms](https://vercel.com/docs/plans/hobby) before deploying. GitHub says standard GitHub-hosted Actions runners are free for public repositories ([billing details](https://docs.github.com/en/billing/concepts/product-billing/github-actions)).

No hosted demo has been deployed yet. A complete hosted instance also needs a reachable API and continuously running worker/model service; Vercel only hosts the web app. Keep private documents on local inference unless you have deliberately configured and reviewed the hosting and data path.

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

## Optional Supabase Auth, database, and storage

Use this when you want cloud persistence instead of the local Docker database and disk:

1. Create a Supabase project and enable the `vector` extension. Apply the Alembic migration to its PostgreSQL database.
2. Create a **private** Storage bucket named `documents`.
3. Set the API environment values `DATABASE_URL`, `AUTH_MODE=supabase`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `STORAGE_BACKEND=supabase`, and `SUPABASE_STORAGE_BUCKET=documents`. Keep the service-role key only on the API/worker server; never put it in the web app or repository.
4. Set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` in the web app. The sign-in and account-creation screen uses Supabase Auth and sends the user's access token to the API.
5. In Vercel, import this GitHub repository and set the project root to `apps/web`. Add `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, and `NEXT_PUBLIC_SUPABASE_ANON_KEY` as web environment variables. Set API/worker values `APP_ENV=production`, `FRONTEND_ORIGIN` to the exact Vercel origin, and `OLLAMA_BASE_URL` to a model service reachable by the API/worker.

The database migration creates the relational schema and vector/full-text indexes. Private bucket creation and provider credentials are intentionally not automated from source code.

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
