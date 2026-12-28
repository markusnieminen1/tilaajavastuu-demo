# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki, 1233/2006).

Before signing a contract, a contractor has to collect certain documents from its subcontractor, such as a tax debt certificate and proof of pension insurance. The user uploads these as PDFs, and the demo tells what is in order, what is not or is out of date, and which section of the law each result is based on.

> **Status:** early development.
>
> - **Built:** uploading PDFs, reading them with Claude, checking them with plain rules, and showing the result in the UI as the check runs, with a saved trace.
> - **Not built yet:** the law search, the explanation and draft request, scanned PDFs and human decisions.

## How it works

1. On upload, a checker agent says what each PDF is. A wrong or second document of a kind refuses the whole upload.
2. An extraction agent reads each PDF and returns structured data.
3. Plain Python rules check the data and return *pass*, *fail* or *unclear*.
4. The main agent explains the result, cites the law and drafts a request for missing documents.
5. Unclear cases go to a human.

The model reads, code decides: a language model never makes the legal check itself.

All companies and documents are made up. The demo is not legal advice.

## Quickstart

```bash
git clone https://github.com/markusnieminen1/tilaajavastuu-demo.git
cd tilaajavastuu-demo
```

With [Docker](https://www.docker.com/) alone, from the repo root:

```bash
cp backend/.example.env backend/.env    # first time only, then add your Anthropic API key
cp .example.env .env                    # first time only, then choose a password for the site
CODE_VERSION=$(git rev-parse --short HEAD) docker compose up -d --build --wait
```

The site is at http://127.0.0.1:8080. nginx is in front of everything: it asks for the user name `demo` and the password, serves the UI and passes `/api` on to the backend. Without a password it does not start. `CODE_VERSION` is saved with each run. The ports are open to this machine only. Don't open them before there is HTTPS: without it the password travels unencrypted.

`SITE_PASSWORD` and `ANTHROPIC_API_KEY` can also be set in the shell, which overrides the files. A deployment will pass them from GitHub Secrets; it is not built, because the host is not chosen.

### Development

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python version, [Docker](https://www.docker.com/) for the database and [Node.js](https://nodejs.org/) for the UI.

Backend, at http://127.0.0.1:8000 (API docs at `/docs`):

```bash
docker compose up -d --wait db # PostgreSQL
cd backend
cp .example.env .env           # first time only, then add your Anthropic API key
uv run alembic upgrade head    # create the tables
uv run python -m app.main
```

Frontend, in another terminal. Vite prints the address:

```bash
cd frontend
npm install
npm run dev
```

Try it with the made-up documents in `backend/examples/pdf/`, one folder per case. Each file read costs API usage. The documents are dated 1 December 2026, so from 2 March 2027 they are too old to pass.

Tests: `uv run python -m pytest` in `backend/` and `npm test` in `frontend/`.

## CI

GitHub Actions runs `.github/workflows/tests.yml`:

| Event | Backend | Frontend |
|---|---|---|
| Pull request into `main` | tests | tests, lint, build |
| Push to `main` | tests | tests, lint, build |
| Pull request into another branch | tests, if `backend/` changed | tests, if `frontend/` changed |

Pull requests into `main` and pushes to it also build the Docker images and check that the site is locked. A change under `.github/` runs both sides. The check to require on `main` is `main-gate`. CI has no PostgreSQL, so the database tests are skipped there.

## Structure

```text
.
├── backend/
│   ├── app/          # API, document schemas, rules, agent and RAG
│   ├── evals/        # Model quality with the example documents
│   ├── examples/     # Made-up documents and the test cases
│   ├── migrations/   # Database versions
│   └── tests/        # Backend tests
├── frontend/          # React UI
├── CLAUDE.md          # Instructions for Claude Code
├── docker-compose.yml # Database, backend and UI
└── PLAN.md            # Plan and open points
```

Added when first needed: `data/` (law sources) and `infra/` (Terraform).

More detail:

- [Plan](PLAN.md)
- [Backend](backend/README.md), [backend plan](backend/PLAN.md) and [what each verdict needs](backend/DOCUMENTS.md)
- [Frontend](frontend/README.md) and [frontend plan](frontend/PLAN.md)

## Tech

Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript and React. Extraction uses Claude. pgvector is not added yet.
