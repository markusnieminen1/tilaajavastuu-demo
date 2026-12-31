# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki, 1233/2006).

Before signing a contract, a contractor has to collect certain documents from its subcontractor, such as a tax debt certificate and proof of pension insurance. The user uploads these as PDFs, and the demo tells what is in order, what is not or is out of date, and which section of the law each result is based on.

> **Status:** early development.
>
> - **Built:** uploading PDFs, reading them with Claude, checking them with plain rules, showing the result in the UI as the check runs with a saved trace, and questions about the law and the documents with cited sources.
> - **Not built yet:** the draft request for missing documents, scanned PDFs and human decisions.

## How it works

1. On upload, a checker agent says what each PDF is. A wrong or second document of a kind refuses the whole upload.
2. An extraction agent reads the text of each PDF and returns structured data. A second model reads the PDF pages separately, and if the two differ, the result cannot be *pass*.
3. Plain Python rules check the data and return *pass*, *fail* or *unclear*.
4. Code explains every check with the values it used and the section of the law.
5. Under the result the user can ask about the law and the documents. A second agent searches the Act, reads the documents and answers, and the API attaches the quoted passages.
6. Unclear cases go to a human.

The model reads, code decides: a language model never makes the legal check itself.

All companies and documents are made up. The demo is not legal advice.

## Quickstart

```bash
git clone https://github.com/markusnieminen1/tilaajavastuu-demo.git
cd tilaajavastuu-demo
```

There are two ways to run the whole app with Docker, each with its own instructions:

- [local/](local/README.md): build and run from this repo
- [deploy/](deploy/README.md): run the images from the container registry on a server

### Development

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python version, [Docker](https://www.docker.com/) for the database and [Node.js](https://nodejs.org/) for the UI.

Backend, at http://127.0.0.1:8000 (API docs at `/docs`):

```bash
cp .example.env .env           # first time only: add the API keys
docker compose -f local/docker-compose.yml up -d --wait db # PostgreSQL
cd backend
uv run alembic upgrade head    # create the tables
uv run python -m app.main
```

The law search, in another terminal, see [rag/README.md](rag/README.md):

```bash
cd rag
uv run alembic upgrade head
uv run python -m app.main      # http://127.0.0.1:8001
uv run python -m loader        # once, in another terminal
```

Frontend, in another terminal. Vite prints the address:

```bash
cd frontend
npm install
npm run dev
```

Try it with the made-up documents in `backend/examples/pdf/`, one folder per case. Each file read costs API usage. The documents are dated 1 December 2026, so from 2 March 2027 they are too old to pass.

Tests: `uv run python -m pytest` in `backend/` and in `rag/`, and `npm test` in `frontend/`.

## CI

GitHub Actions runs `.github/workflows/tests.yml`:

| Event | Backend | Frontend |
|---|---|---|
| Pull request into `main` | tests | tests, lint, build |
| Push to `main` | tests, if `backend/` changed | tests, if `frontend/` changed; lint, build |
| Pull request into another branch | tests, if `backend/` changed | tests, if `frontend/` changed |

Pull requests into `main` and pushes to it also build the Docker images and check that the site is locked. `rag/` has its own job with a pgvector database. A change under `.github/` runs all sides. After a push to `main` passes, the images of the changed parts are pushed to the registry, which needs the secrets `UPCLOUD_CONTAINER_REGISTRY_ADDRESS`, `UPCLOUD_CONTAINER_REGISTRY_USERNAME` and `UPCLOUD_CONTAINER_REGISTRY` (the password). The check to require on `main` is `main-gate`. The backend job has no PostgreSQL, so its database tests are skipped there.

## Structure

```text
.
├── backend/
│   ├── app/          # API, document schemas, rules and agents
│   ├── evals/        # Model quality with the example documents
│   ├── examples/     # Made-up documents and the test cases
│   ├── migrations/   # Database versions
│   └── tests/        # Backend tests
├── deploy/            # What the server runs: compose file and update script
├── frontend/          # React UI
├── local/             # Compose file that builds from the repo
├── rag/               # Law search: its own API, loader and evaluation
├── CLAUDE.md          # Instructions for Claude Code
└── PLAN.md            # Plan and open points
```

Added when first needed: `infra/` (Terraform).

More detail:

- [Plan](PLAN.md)
- [Backend](backend/README.md), [backend plan](backend/PLAN.md) and [what each verdict needs](backend/DOCUMENTS.md)
- [Frontend](frontend/README.md) and [frontend plan](frontend/PLAN.md)
- [Law search](rag/README.md)

## Tech

Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript and React. Extraction and answers use Claude, search embeddings come from Featherless.
