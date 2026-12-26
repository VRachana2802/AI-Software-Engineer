<div align="center">

```
   █████╗ ██╗    ███████╗ ██████╗ ███████╗████████╗██╗    ██╗ █████╗ ██████╗ ███████╗
  ██╔══██╗██║    ██╔════╝██╔═══██╗██╔════╝╚══██╔══╝██║    ██║██╔══██╗██╔══██╗██╔════╝
  ███████║██║    ███████╗██║   ██║█████╗     ██║   ██║ █╗ ██║███████║██████╔╝█████╗
  ██╔══██║██║    ╚════██║██║   ██║██╔══╝     ██║   ██║███╗██║██╔══██║██╔══██╗██╔══╝
  ██║  ██║██║    ███████║╚██████╔╝██║        ██║   ╚███╔███╔╝██║  ██║██║  ██║███████╗
  ╚═╝  ╚═╝╚═╝    ╚══════╝ ╚═════╝ ╚═╝        ╚═╝    ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝

               🤖  E N G I N E E R   —   A U T O N O M O U S   C O D I N G   A G E N T
```

### 🚀 An autonomous, multi-agent AI system designed to understand, build, review, and evolve software — end to end.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Planned-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![GPT--4](https://img.shields.io/badge/GPT--4-Powered-412991?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C?style=for-the-badge)](https://www.langchain.com/langgraph)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](#-license)

**Status:** 🚧 *Actively under development — not production-ready yet. Contributions welcome!*

[Overview](#-project-overview) • [Features](#-key-features) • [Architecture](#-planned-architecture-overview) • [Roadmap](#-future-roadmap) • [Contributing](#-contributing-guidelines)

</div>

---

## 📖 Project Overview

**AI Software Engineer** is an autonomous coding assistant that connects directly to GitHub repositories, builds a deep semantic understanding of a codebase, and helps developers across the **entire software development lifecycle** — from understanding a repo, to shipping a feature, to reviewing a pull request.

It combines **Large Language Models (GPT-4)**, **multi-agent orchestration (LangGraph)**, and **Retrieval-Augmented Generation (RAG)** to reason about real codebases instead of isolated code snippets.

> ⚠️ **Note:** This project is in active development. Core architecture, agent workflows, and interfaces described in this README represent the **intended design** of the system. Sections that are not yet implemented are explicitly marked 🚧 **Planned** or 🚧 **In Progress**.

The system is designed to:

- 🔍 Analyze GitHub repositories
- 🧠 Understand project architecture
- 📚 Explain codebases in plain language
- 💬 Answer questions about the repository
- ✨ Generate new features from natural language requirements
- 🔎 Review pull requests
- 🐛 Detect bugs and suggest fixes
- 🧪 Generate unit tests
- ♻️ Refactor code
- 📝 Generate technical documentation
- 🚀 Assist with deployments

---

## 🧩 Problem Statement

Modern software teams face a set of persistent, compounding challenges:

- **Onboarding friction** — new engineers spend weeks understanding large, unfamiliar codebases before they can contribute meaningfully.
- **Context-switching overhead** — developers constantly jump between code, docs, tickets, and PRs, losing focus and time.
- **Inconsistent code review** — human review quality varies with reviewer bandwidth, fatigue, and familiarity with the code.
- **Documentation debt** — technical documentation is chronically out of date or missing entirely.
- **Slow feature delivery** — translating a requirement into working, tested, reviewed code is still a largely manual, sequential process.
- **Fragmented tooling** — existing AI coding tools operate on single files or snippets, without real repository-level context.

There is no single, open, extensible system that reasons about a **whole repository** the way a senior engineer would — understanding architecture, conventions, history, and intent, not just syntax.

---

## 💡 Solution

**AI Software Engineer** aims to close this gap by acting as a **virtual senior engineer** embedded in your GitHub workflow.

Instead of a single chatbot answering isolated prompts, the system uses a **team of specialized AI agents** — each responsible for a distinct part of the engineering lifecycle — coordinated by an orchestrator built on **LangGraph**. These agents share a common understanding of the repository through a **RAG pipeline** that indexes code, documentation, commit history, and issue/PR context into a searchable knowledge base.

This allows the system to:

1. Build a persistent, queryable "mental model" of a repository.
2. Route tasks (explain, implement, review, test, refactor, document, deploy) to the right specialized agent.
3. Ground every response and code change in real, retrieved context — not hallucinated assumptions.
4. Operate autonomously on well-scoped tasks while keeping humans in the loop for critical decisions (merges, deployments, destructive changes).

---

## ⭐ Key Features

| Feature | Description | Status |
|---|---|---|
| 🔍 Repository Analysis | Clone & parse a GitHub repo to build a structural + semantic map | 🚧 In Progress |
| 🧠 Architecture Understanding | Detect modules, layers, entry points, and dependency graphs | 🚧 Planned |
| 💬 Codebase Q&A (RAG Chat) | Ask natural language questions about any part of the repo | 🚧 In Progress (backend done, no UI yet) |
| ✨ Feature Generation | Turn a requirement into a working code patch / PR | 🚧 Planned |
| 🔎 Automated PR Review | Line-level review comments, risk flags, style checks | 🚧 Planned |
| 🐛 Bug Detection & Fixes | Static + LLM-based bug detection with suggested patches | 🚧 Planned |
| 🧪 Unit Test Generation | Auto-generate test suites for new or existing code | 🚧 Planned |
| ♻️ Code Refactoring | Suggest and apply safe, incremental refactors | 🚧 Planned |
| 📝 Documentation Generation | Generate/update README, docstrings, API docs | 🚧 Planned |
| 🚀 Deployment Assistance | Guided or automated deployment via CI/CD pipelines | 🚧 Planned |
| 📊 Developer Dashboard | Visual UI for repo insights, agent activity, and history | 🚧 Planned |

---

## 🏗️ Planned Architecture Overview

> 🚧 The diagram below reflects the **target architecture**. Several components (marked in the legend) are still under active development.

```mermaid
flowchart TB
    subgraph Client["🖥️ Client Layer"]
        UI["React + TypeScript + Tailwind\nDashboard UI"]
    end

    subgraph API["⚙️ Backend Layer (FastAPI)"]
        GATEWAY["API Gateway"]
        AUTH["Auth Service"]
        ORCH["Agent Orchestrator (LangGraph)"]
    end

    subgraph Agents["🤖 Multi-Agent System"]
        A1["Repo Analyzer Agent"]
        A2["Q&A / Explainer Agent"]
        A3["Feature Builder Agent"]
        A4["PR Reviewer Agent"]
        A5["Bug Fixer Agent"]
        A6["Test Generator Agent"]
        A7["Refactor Agent"]
        A8["Docs Generator Agent"]
        A9["Deployment Agent"]
    end

    subgraph Knowledge["📚 Knowledge & Data Layer"]
        RAG["RAG Pipeline\n(OpenAI Embeddings)"]
        VDB["Vector Store"]
        PG["PostgreSQL\n(metadata, history)"]
        REDIS["Redis\n(cache, task queue)"]
    end

    subgraph External["🌐 External Integrations"]
        GH["GitHub API"]
        GHA["GitHub Actions"]
        LLM["GPT-4"]
    end

    UI --> GATEWAY
    GATEWAY --> AUTH
    GATEWAY --> ORCH
    ORCH --> Agents
    Agents --> RAG
    RAG --> VDB
    RAG --> LLM
    ORCH --> PG
    ORCH --> REDIS
    Agents --> GH
    A9 --> GHA
```

**Legend:** 🟢 Foundational scaffolding started · 🟡 Design finalized, implementation pending · 🔴 Conceptual / future work

---

## 🤝 Multi-Agent Workflow Explanation

AI Software Engineer is built around a **multi-agent architecture**, where a central **Orchestrator Agent** (powered by LangGraph) delegates work to specialized sub-agents. This mirrors how a real engineering team operates — each agent has a narrow responsibility, shared context, and clear handoff points.

<details>
<summary><strong>🔽 Click to expand: Agent Roles</strong></summary>

| Agent | Responsibility |
|---|---|
| 🧭 **Orchestrator Agent** | Interprets user intent, plans task sequence, routes to sub-agents, manages state via LangGraph |
| 🔍 **Repo Analyzer Agent** | Clones repo, builds AST/dependency maps, feeds RAG index |
| 💬 **Explainer / Q&A Agent** | Answers natural-language questions using retrieved context |
| ✨ **Feature Builder Agent** | Implements new features from requirements using ReAct-style reasoning |
| 🔎 **PR Reviewer Agent** | Reviews diffs, flags risks, suggests improvements |
| 🐛 **Bug Fixer Agent** | Detects defects and proposes patches |
| 🧪 **Test Generator Agent** | Writes unit/integration tests for target code |
| ♻️ **Refactor Agent** | Proposes structural improvements without changing behavior |
| 📝 **Docs Generator Agent** | Produces/updates documentation artifacts |
| 🚀 **Deployment Agent** | Prepares and triggers deployment workflows |

</details>

```mermaid
sequenceDiagram
    participant U as 👤 Developer
    participant O as 🧭 Orchestrator
    participant R as 🔍 Repo Analyzer
    participant K as 📚 RAG / Vector Store
    participant F as ✨ Feature Builder
    participant P as 🔎 PR Reviewer

    U->>O: "Add rate limiting to the API"
    O->>R: Ensure repo index is up to date
    R->>K: Retrieve relevant code + context
    K-->>O: Return grounded context
    O->>F: Delegate implementation task
    F->>K: Query patterns/conventions
    F-->>O: Return proposed code patch
    O->>P: Request self-review
    P-->>O: Review feedback
    O-->>U: Present PR draft + review summary
```

---

## 🔄 System Workflow (Step-by-Step)

1. **Connect** — User connects a GitHub repository via OAuth / GitHub App. *(🚧 Planned)*
2. **Ingest** — Repo Analyzer Agent clones the repo, parses file trees, ASTs, and metadata. *(🚧 In Progress)*
3. **Index** — Code, docs, and history are chunked and embedded into the RAG vector store. *(🚧 Planned)*
4. **Query / Task** — User asks a question or requests a task (explain, build, fix, test, review, document, deploy).
5. **Plan** — Orchestrator Agent (LangGraph) decomposes the request into an execution plan.
6. **Delegate** — Relevant specialized agent(s) execute their part of the plan, using ReAct-style reasoning with tool calls.
7. **Ground** — Every generated response/code change is grounded via RAG retrieval to reduce hallucination.
8. **Review** — Output is optionally self-reviewed by the PR Reviewer Agent before being surfaced.
9. **Deliver** — Result is returned as a chat response, code diff, generated PR, test suite, or documentation update.
10. **Act (optional)** — With user approval, the system can open a PR, comment on GitHub, or trigger a CI/CD pipeline.

---

## 📁 Folder Structure (Planned)

```
ai-software-engineer/
├── backend/
│   ├── app/
│   │   ├── api/               # FastAPI route modules
│   │   ├── agents/             # LangGraph agent definitions
│   │   │   ├── orchestrator.py
│   │   │   ├── repo_analyzer.py
│   │   │   ├── qa_agent.py
│   │   │   ├── feature_builder.py
│   │   │   ├── pr_reviewer.py
│   │   │   ├── bug_fixer.py
│   │   │   ├── test_generator.py
│   │   │   ├── refactor_agent.py
│   │   │   ├── docs_generator.py
│   │   │   └── deployment_agent.py
│   │   ├── rag/                 # Embedding + retrieval pipeline
│   │   ├── integrations/        # GitHub API, GitHub Actions clients
│   │   ├── models/              # Pydantic + ORM models
│   │   ├── db/                  # PostgreSQL + Redis config
│   │   ├── core/                # Config, security, logging
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/             # API clients
│   │   └── App.tsx
│   ├── public/
│   └── package.json
│
├── infra/
│   ├── docker/
│   ├── k8s/                       # Kubernetes manifests
│   └── github-actions/            # CI/CD workflows
│
├── docs/
│   ├── architecture.md
│   └── api-reference.md
│
├── .env.example
├── docker-compose.yml
└── README.md
```

> 🚧 Structure is subject to change as the architecture evolves.

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Backend** | Python | Core application language |
| | FastAPI | High-performance async API framework |
| **Frontend** | React | UI framework |
| | TypeScript | Type-safe frontend development |
| | Tailwind CSS | Utility-first styling |
| **AI / LLM** | GPT-4 | Core reasoning & generation model |
| | LangGraph | Multi-agent orchestration & state machines |
| | LangChain | LLM tooling, chains, integrations |
| | ReAct | Reasoning + acting agent pattern |
| | RAG | Retrieval-Augmented Generation |
| | OpenAI Embeddings | Vector representation of code/docs |
| **Database** | PostgreSQL | Structured metadata & relational data |
| | Redis | Caching, task queues, session state |
| **Version Control** | GitHub API | Repo access, PRs, issues |
| | GitHub Actions | CI/CD automation |
| **Deployment** | Docker | Containerization |
| | Kubernetes | Orchestration & scaling |

---

## 🖼️ Screenshots

> 🚧 UI is under active development. Screenshots below are placeholders and will be replaced with real captures as features ship.

<div align="center">

| Repository Chat | Feature Generation | PR Review |
|:---:|:---:|:---:|
| 🖼️ *[placeholder]* | 🖼️ *[placeholder]* | 🖼️ *[placeholder]* |
| `docs/screenshots/repo-chat.png` | `docs/screenshots/feature-gen.png` | `docs/screenshots/pr-review.png` |

</div>

---

## 📊 Future Dashboard Preview

> 🚧 **Planned** — The dashboard will provide a centralized view of repository health, agent activity, and task history.

Planned dashboard modules include:

- 📈 **Repository Insights** — architecture map, module dependency graph, code hotspots
- 🧵 **Agent Activity Feed** — live log of what each agent is doing and why
- ✅ **Task Queue** — pending, in-progress, and completed engineering tasks
- 🔍 **PR & Review History** — timeline of automated reviews and their outcomes
- 🧪 **Test Coverage Trends** — coverage over time per module
- 🚀 **Deployment Timeline** — history of deployments triggered via the agent

```mermaid
flowchart LR
    A["📊 Dashboard Home"] --> B["📈 Repo Insights"]
    A --> C["🧵 Agent Activity"]
    A --> D["✅ Task Queue"]
    A --> E["🔍 PR History"]
    A --> F["🧪 Test Coverage"]
    A --> G["🚀 Deployments"]
```

---

## 🔌 API Modules (Planned)

| Module | Endpoint Prefix | Purpose | Status |
|---|---|---|---|
| Auth | `/api/v1/auth` | GitHub OAuth, session/token management | 🚧 Planned |
| Repositories | `/api/v1/repos` | Connect, sync, and index repositories | 🚧 In Progress |
| Chat / Q&A | `/api/v1/chat` | Repository question-answering via RAG | 🚧 Planned |
| Features | `/api/v1/features` | Submit natural-language feature requests | 🚧 Planned |
| Pull Requests | `/api/v1/pulls` | Trigger and retrieve automated PR reviews | 🚧 Planned |
| Bugs | `/api/v1/bugs` | Bug detection and fix suggestions | 🚧 Planned |
| Tests | `/api/v1/tests` | Generate/manage unit test suites | 🚧 Planned |
| Refactor | `/api/v1/refactor` | Request refactoring suggestions | 🚧 Planned |
| Docs | `/api/v1/docs` | Generate/update documentation | 🚧 Planned |
| Deployments | `/api/v1/deploy` | Manage deployment pipelines | 🚧 Planned |

---

## 🗄️ Database Design (High-Level)

> 🚧 Schema is in early design; details will evolve as agents are implemented.

```mermaid
erDiagram
    USERS ||--o{ REPOSITORIES : owns
    REPOSITORIES ||--o{ TASKS : has
    REPOSITORIES ||--o{ EMBEDDINGS : indexed_into
    TASKS ||--o{ AGENT_RUNS : generates
    TASKS ||--o{ PULL_REQUESTS : produces

    USERS {
        uuid id
        string github_username
        string email
        timestamp created_at
    }
    REPOSITORIES {
        uuid id
        uuid user_id
        string repo_url
        string default_branch
        timestamp last_synced
    }
    TASKS {
        uuid id
        uuid repo_id
        string task_type
        string status
        jsonb metadata
    }
    AGENT_RUNS {
        uuid id
        uuid task_id
        string agent_name
        string status
        jsonb output
    }
    EMBEDDINGS {
        uuid id
        uuid repo_id
        string file_path
        vector embedding
    }
    PULL_REQUESTS {
        uuid id
        uuid task_id
        string pr_url
        string review_status
    }
```

**Redis** will be used for: task queues, agent-run caching, rate limiting, and ephemeral session state (not modeled as persistent tables above).

---

## ⚙️ Installation Instructions

> 🚧 **Placeholder — installation is not yet fully supported.** The steps below describe the intended setup flow once the backend and frontend reach a runnable state.

```bash
# 1. Clone the repository
git clone https://github.com/<your-org>/ai-software-engineer.git
cd ai-software-engineer

# 2. Backend setup (planned)
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Frontend setup (planned)
cd ../frontend
npm install

# 4. Environment variables
cp .env.example .env
# Fill in required keys (see below)

# 5. Run with Docker Compose (planned)
docker-compose up --build
```

> ℹ️ A fully automated setup script and one-command Docker deployment are on the roadmap.

---

## 🔐 Environment Variables

> 🚧 The list below reflects planned configuration. Names may change as implementation progresses.

| Variable | Description | Required |
|---|---|---|
| `OPENAI_API_KEY` | API key for GPT-4 and OpenAI Embeddings | ✅ |
| `GITHUB_APP_ID` | GitHub App ID for repo integration | ✅ |
| `GITHUB_APP_PRIVATE_KEY` | Private key for GitHub App auth | ✅ |
| `GITHUB_WEBHOOK_SECRET` | Secret for verifying GitHub webhooks | ✅ |
| `DATABASE_URL` | PostgreSQL connection string | ✅ |
| `REDIS_URL` | Redis connection string | ✅ |
| `VECTOR_DB_URL` | Vector store connection string | 🚧 Planned |
| `JWT_SECRET` | Secret for signing auth tokens | ✅ |
| `ENVIRONMENT` | `development` / `staging` / `production` | ✅ |
| `LOG_LEVEL` | Logging verbosity | ⬜ Optional |

An `.env.example` file will be provided and kept in sync with actual configuration once implementation stabilizes.

---

## 🗺️ Future Roadmap

> 🚧 Milestones are indicative and subject to change as the project evolves.

- [ ] **Milestone 1 — Foundations**
  - [ ] Repo cloning & parsing pipeline
  - [ ] Basic FastAPI backend scaffold
  - [ ] PostgreSQL + Redis integration
- [ ] **Milestone 2 — Knowledge Layer**
  - [ ] RAG pipeline with OpenAI Embeddings
  - [ ] Vector store integration
  - [ ] Repository Q&A agent (MVP)
- [ ] **Milestone 3 — Multi-Agent Core**
  - [ ] LangGraph orchestrator
  - [ ] Feature Builder Agent (MVP)
  - [ ] PR Reviewer Agent (MVP)
- [ ] **Milestone 4 — Developer Experience**
  - [ ] React + TypeScript dashboard (MVP)
  - [ ] GitHub App installation flow
  - [ ] Live agent activity feed
- [ ] **Milestone 5 — Autonomy & Automation**
  - [ ] Automated PR creation
  - [ ] CI/CD-triggered agent tasks
  - [ ] Deployment Agent (staging environments)
- [ ] **Milestone 6 — Production Hardening**
  - [ ] Kubernetes deployment manifests
  - [ ] Observability & monitoring
  - [ ] Security audit & rate limiting

---

## 🔒 Security Considerations

> 🚧 Security posture will mature alongside implementation. Planned measures include:

- 🔑 OAuth-based GitHub authentication (no stored raw credentials)
- 🔐 Encrypted storage of tokens and secrets
- 🧾 Scoped, minimal GitHub App permissions
- 🚫 Sandboxed code execution for any agent-run code
- 🛡️ Rate limiting and abuse detection on public API endpoints
- 📝 Full audit logging of agent actions (especially write/deploy actions)
- ✅ Human-in-the-loop approval required before merges or deployments
- 🔍 Dependency and container vulnerability scanning in CI

---

## ⚡ Performance Goals

| Metric | Target |
|---|---|
| Repository indexing (mid-size repo) | < 2 minutes |
| Q&A response latency | < 3 seconds (streamed) |
| Feature generation (small scope) | < 2 minutes end-to-end |
| PR review turnaround | < 1 minute per PR |
| System uptime (production target) | 99.9% |
| Horizontal scalability | Stateless API layer, horizontally scalable via Kubernetes |

> These are design targets, not benchmarked results. Formal performance testing will begin once core agents are functional.

---

## 🔮 Future Improvements

- 🌐 Multi-model support (Claude, Gemini, open-source LLMs)
- 🧩 Plugin system for custom agents
- 🗣️ Voice-based interaction with the assistant
- 🏢 Multi-repository, organization-wide knowledge graphs
- 🧑‍🤝‍🧑 Team collaboration features (shared agent sessions)
- 📱 Mobile companion app
- 🧠 Long-term memory across sessions per repository
- 🔁 Self-improving agents via feedback loops on accepted/rejected suggestions

---

## 🤝 Contributing Guidelines

Contributions are very welcome — this project is still early, which means there's a lot of room to shape its direction!

1. **Fork** the repository
2. **Create a branch**: `git checkout -b feature/your-feature-name`
3. **Commit your changes**: `git commit -m "feat: add your feature"`
4. **Push to your branch**: `git push origin feature/your-feature-name`
5. **Open a Pull Request** with a clear description of your changes

<details>
<summary><strong>🔽 Contribution guidelines</strong></summary>

- Follow existing code style and structure.
- Write clear, descriptive commit messages (Conventional Commits preferred).
- Add/update tests for any new functionality where applicable.
- Update documentation for any user-facing changes.
- Be respectful and constructive in code reviews and discussions.

</details>

Check the [Issues](../../issues) tab for `good first issue` and `help wanted` labels to get started.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgements

- [LangChain](https://www.langchain.com/) & [LangGraph](https://www.langchain.com/langgraph) for agent orchestration primitives
- [OpenAI](https://openai.com/) for GPT-4 and embedding models
- [FastAPI](https://fastapi.tiangolo.com/) for the backend framework
- [React](https://react.dev/) and [Tailwind CSS](https://tailwindcss.com/) for the frontend experience
- The broader open-source AI engineering community for inspiration and prior art

---

## 📬 Contact

For questions, ideas, or collaboration opportunities:

- 🐛 Open an [Issue](../../issues)
- 💬 Start a [Discussion](../../discussions)
- 📧 Reach out via the repository maintainer's GitHub profile

---

## ⭐ Show Your Support

If you find this project interesting or useful, please consider **starring the repository** ⭐ — it helps others discover the project and motivates continued development!

---

<div align="center">

### 🛠️ Built with ambition, curiosity, and a lot of ☕ by developers who believe AI should build *with* engineers, not just *for* them.

**AI Software Engineer** — *Understand. Build. Review. Ship.*

</div>
