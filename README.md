# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki, 1233/2006).

Before signing a contract, a contractor has to collect certain documents from its subcontractor, such as a tax debt certificate and proof of pension insurance. The user uploads these as PDFs, and the demo tells what is in order, what is missing or out of date, and which section of the law each result is based on.

> **Status:** early development.
>
> - **Built:** the landing page and a check view with example data, the document schemas and check rules, made-up example PDFs, and the trace database.
> - **Not built yet:** reading the PDFs, the agent, the law search and the connection between the UI and the backend.

## How it works

1. An extraction agent reads each PDF and returns structured data.
2. Plain Python rules check the data and return *pass*, *fail* or *unclear*.
3. The main agent explains the result, cites the law and drafts a request for missing documents.
4. Unclear cases go to a human.

The model reads, code decides: a language model never makes the legal check itself.

All companies and documents are made up. The demo is not legal advice.

## Quickstart

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python version, [Docker](https://www.docker.com/) for the database and [Node.js](https://nodejs.org/) for the UI.

```bash
git clone https://github.com/markusnieminen1/tilaajavastuu-demo.git
cd tilaajavastuu-demo
```

Backend, at http://127.0.0.1:8000 (API docs at `/docs`):

```bash
cd backend
docker compose up -d --wait    # PostgreSQL
uv run alembic upgrade head    # create the tables
uv run python -m app.main
```

Frontend, in another terminal. Vite prints the address:

```bash
cd frontend
npm install
npm run dev
```

The UI does not call the backend yet: it shows an example result.

Tests: `uv run python -m pytest` in `backend/` and `npm test` in `frontend/`.

## CI

GitHub Actions runs `.github/workflows/tests.yml`:

| Event | Backend | Frontend |
|---|---|---|
| Pull request into `main` | tests | tests, lint, build |
| Push to `main` | tests | tests, lint, build |
| Pull request into another branch | tests, if `backend/` changed | tests, if `frontend/` changed |

A change under `.github/` runs both sides. The check to require on `main` is `main-gate`. CI has no PostgreSQL, so the migration tests are skipped there.

## Structure

```text
.
├── backend/
│   ├── app/          # API, document schemas, rules, agent and RAG
│   ├── examples/     # Made-up documents and the test cases
│   ├── migrations/   # Database versions
│   └── tests/        # Backend tests
├── frontend/         # React UI
├── CLAUDE.md         # Instructions for Claude Code
└── PLAN.md           # Plan and open points
```

Added when first needed: `data/` (law sources), `evals/` (test cases and scoring) and `infra/` (Terraform).

More detail:

- [Plan](PLAN.md)
- [Backend](backend/README.md), [backend plan](backend/PLAN.md) and [what each verdict needs](backend/DOCUMENTS.md)
- [Frontend](frontend/README.md) and [frontend plan](frontend/PLAN.md)

## Tech

Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript and React. LangGraph and pgvector are not added yet.
