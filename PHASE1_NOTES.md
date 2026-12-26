# Autonomous Coding Agent

An AI-powered software engineering assistant that analyzes repositories, answers questions about codebases, and (in later phases) plans and executes coding tasks through a team of coordinated LangGraph agents.

> **Status: Phases 1 to 3 of an incremental build.** This phase delivers a real, fully working backend core: FastAPI + PostgreSQL + JWT auth + one complete LangGraph agent (the **Repository Analyzer**), wired end-to-end and covered by tests. Phase 2 adds a second agent, the **Codebase Indexer**, with FAISS-backed code search. Phase 3 adds the assistant agents. Later phases will add the React frontend, Celery workers, and Kubernetes deployment — see [Roadmap](#roadmap).

## What actually works right now

- **Auth**: register, login, JWT access + refresh tokens, `/me`, role field on users.
- **Repositories API**: create a repository record from any git URL, list (paginated, scoped to owner), get detail, list analysis jobs.
- **Repository Analyzer agent** (real LangGraph graph, 5 nodes):
  1. `clone_repository` — clones the target repo with GitPython (shallow clone, resolves the actual default branch instead of assuming `main`)
  2. `detect_languages` — walks the tree, maps extensions to languages, computes file/line counts and percentages
  3. `build_dependency_graph` — parses Python imports via the `ast` module (no code execution) and JS/TS imports via regex, tags each as internal vs external, detects known frameworks (FastAPI, Django, React, LangChain, etc.)
  4. `summarize_architecture` — produces a human-readable overview; uses GPT-4.1 if `OPENAI_API_KEY` is set, otherwise falls back to a deterministic heuristic summary so the pipeline works with zero external dependencies
  5. `cleanup_clone` — removes the working directory
- **Codebase Indexer agent** (LangGraph): clone, chunk (Tree-sitter for Python/JS/TS, line windows for other languages), embed, store in FAISS, clean up.
- **Assistant** (LangGraph): a router sends each request to the Q&A, Planner, Coding, PR Reviewer, Test Generator or Documentation agent, using code search for context and recent messages as memory.
- **Code search**: returns the matching chunks with file path, line range, symbol and score.
- **Persistence**: SQLAlchemy async models (`User`, `Repository`, `AnalysisJob`), a hand-verified Alembic migration, Repository pattern data access layer, service layer separating business logic from HTTP concerns.
- **Tests**: 63 tests covering the assistant, chunking, indexing, search, security utilities, auth endpoints, individual agent nodes (against a real local git repo fixture, not mocks), the full compiled graph, and the full HTTP stack including a live clone-and-analyze run against a real GitHub repository.

Everything above has been actually executed in this environment — not just written: the test suite passes, migrations were run against a real SQLite database, and the live server was smoke-tested against `octocat/Hello-World` on GitHub.

## Project structure

```
backend/
  app/
    agents/
      state.py                    # Shared TypedDict state for LangGraph
      repo_analyzer/
        nodes.py                  # The 5 node implementations
        graph.py                  # StateGraph wiring
    api/
      deps.py                     # DI: DB session, current user, repositories
      router.py                   # Aggregates all routers under /api
      routes/
        auth.py
        repositories.py
    core/
      config.py                   # Pydantic-settings, env-driven
      security.py                 # bcrypt hashing + JWT
      logging.py
    db/
      session.py                  # Async engine/session factory
    models/                       # SQLAlchemy ORM models
    repositories/                 # Repository pattern (data access)
    schemas/                      # Pydantic request/response DTOs
    services/                     # Business logic (AuthService, AnalysisService)
    main.py                       # App factory
  alembic/                        # Migrations (hand-verified against sqlite)
  tests/                          # 63 tests, see below
  Dockerfile
  requirements.txt
docker-compose.yml                # backend + Postgres
.gitignore
```

## Running it locally (no Docker)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Uncomment the sqlite DATABASE_URL line in .env for the quickest local start,
# or point it at a running Postgres instance.

python -m alembic upgrade head
uvicorn app.main:app --reload
```

Then visit `http://localhost:8000/docs` for interactive Swagger docs, or:

```bash
curl -X POST localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"a-strong-password"}'
```

## Running it with Docker Compose

```bash
docker compose up --build
```

This starts Postgres and the backend together; the backend container runs Alembic migrations automatically on startup before serving traffic.

## Running the tests

```bash
cd backend
pip install -r requirements.txt
SECRET_KEY=test-secret DATABASE_URL=sqlite+aiosqlite:///:memory: python -m pytest -v
```

All 63 tests run against isolated in-memory SQLite databases (one per test) and real local git repositories created on the fly — no mocking of GitPython or the LangGraph nodes.

## API overview

| Endpoint | Description |
|---|---|
| `POST /api/auth/register` | Create an account |
| `POST /api/auth/login` | Get access + refresh tokens |
| `POST /api/auth/refresh` | Rotate tokens |
| `GET /api/auth/me` | Current user |
| `POST /api/repositories` | Register a repository by git URL |
| `GET /api/repositories` | List your repositories (paginated) |
| `GET /api/repositories/{id}` | Repository detail + architecture summary |
| `POST /api/repositories/{id}/analyze` | Run the Repository Analyzer agent |
| `GET /api/repositories/{id}/jobs` | Analysis job history |
| `POST /api/repositories/{id}/index` | Build or rebuild the search index |
| `GET /api/repositories/{id}/index` | Index status |
| `POST /api/repositories/{id}/search` | Search code: `{"query": "...", "top_k": 5}` |

## Code search

With `OPENAI_API_KEY` set, chunks are embedded with `EMBEDDING_MODEL` (default `text-embedding-3-small`), which gives semantic search. Indexing then sends repository code to OpenAI.

Without a key, a local hashing embedder is used. It matches shared words and identifier parts only, not meaning. After adding or removing a key, index each repository again.

Symlinks, lockfiles and files over `MAX_INDEX_FILE_KB` are not indexed. Run `python -m alembic upgrade head` after updating to add the new columns.

## Assistant

Needs `OPENAI_API_KEY` and an indexed repository. Run `python -m alembic upgrade head` after updating.

| Endpoint | Description |
|---|---|
| `POST /api/repositories/{id}/chat` | `{"message": "...", "task": null, "diff": null}` |
| `GET /api/repositories/{id}/chat` | Conversation history |
| `DELETE /api/repositories/{id}/chat` | Clear the memory |

`task` is one of `ask`, `plan`, `code`, `review`, `test`, `docs`; leave it out to let the router choose. A review needs `diff`. Agents only return text: nothing is executed or written to the repository. Code excerpts, your messages and diffs are sent to OpenAI.

## Design notes

- **Analysis runs inline (synchronously in the request) in this phase.** The response shapes (`AnalysisJobResponse` with `status: queued|running|completed|failed`) are already designed for async dispatch — a future phase moves this onto a Celery worker without changing the API contract.
- **Static analysis only, by design.** Dependency detection uses Python's `ast` module and regex for JS/TS — nothing in the analyzer executes cloned code, which matters since users can point it at arbitrary repositories.
- **LLM summarization is optional.** Without `OPENAI_API_KEY` the pipeline still produces a complete, accurate summary from the computed statistics — useful for CI, for users trying it out before adding a key, and for keeping the test suite free of external API dependencies.

## Roadmap

This repository will grow in phases rather than all at once — each phase ships fully working, tested code before the next begins:

- [x] **Phase 1**: Backend core, auth, Repository Analyzer agent (this phase)
- [x] **Phase 2**: RAG pipeline — Tree-sitter chunking, embeddings, FAISS indexing, semantic search (Codebase Indexer agent)
- [x] **Phase 3**: Remaining LangGraph agents — Planner, Coding, PR Reviewer, Test Generator, Documentation, Memory — wired into one graph with routing
- [ ] **Phase 4**: React frontend (dashboard, chat, repository explorer, architecture viewer)
- [ ] **Phase 5**: Celery + Redis for background job processing; move analysis off the request path
- [ ] **Phase 6**: Kubernetes manifests, GitHub Actions CI/CD, production hardening
