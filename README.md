# AI Knowledge & Research Agent

**A private, source-grounded workspace for researching across PDFs and Word documents.**

The agent is designed to ingest a document library, retrieve evidence for a question, and return a structured answer with citations to the original document, page, and passage. It should say when the library does not contain enough evidence.

**Maintainer:** [Teybrag (Teybrag_Kay)](https://github.com/Teybrag)

## Project status

The architecture and delivery plan are prepared for review. Implementation starts after the architecture is approved, so the first repository commit contains project documentation rather than unfinished application code.

## Architecture at a glance

```mermaid
flowchart LR
    U[Researcher] --> W[Next.js web app]
    W -->|JWT-authenticated API| A[FastAPI]
    A --> AUTH[Supabase Auth]
    A --> DB[(Postgres + pgvector)]
    A --> FS[Private document storage]
    A --> Q[(Durable ingestion jobs)]
    Q --> WK[Ingestion worker]
    WK --> FS
    WK --> EX[PDF / DOCX extraction]
    EX --> CH[Page-aware chunking]
    CH --> EMB[Local embedding model]
    EMB --> DB
    A --> RET[Hybrid retrieval + evidence checks]
    DB --> RET
    RET --> LLM[Local Ollama model]
    LLM --> A
    A -->|Answer + verified source references| W
```

See [the full architecture](docs/architecture.md) for the component choices, workflow, data model, security boundaries, free-tier plan, and planned repository layout. See the [delivery roadmap](docs/roadmap.md) for implementation phases and completion criteria.

## Planned capabilities

- Private PDF and DOCX libraries with asynchronous, retryable ingestion.
- Semantic and hybrid search over page-aware document chunks.
- Answers, summaries, comparisons, and research reports grounded in retrieved evidence.
- Citations that map back to the source document, page, and passage.
- Conversation history scoped to the user's workspace and selected library.
- A benchmark set for retrieval quality, answer faithfulness, and citation coverage.

These are project goals, not implemented features yet.

## Cost approach

Local development and model inference are planned to run without paid APIs. A free-tier hosted demo is possible, with provider quotas, cold starts, and storage limits. The design keeps private document content on the local model path by default; any hosted model provider must be an explicit choice. See the [free-tier and privacy notes](docs/architecture.md#free-tier-and-privacy-plan).

## Planned developer setup

The exact commands will be added in the setup phase after the architecture review. The intended toolchain is Python, Node.js, Git, Docker for local services, and Ollama for local model inference. No API key is required for the local-first path.

## License

License selection is deferred until the owner chooses how the project should be reused.

