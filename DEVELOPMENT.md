# Development

How to run the parts outside Docker, the tests, CI and the folders. To run the whole app with Docker, see the [quick start](README.md#quick-start).

## Setup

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

## Tests

`uv run python -m pytest` in `backend/` and in `rag/`, and `npm test` in `frontend/`. They call no model and need no key. The database tests are skipped if PostgreSQL is down.

## CI

GitHub Actions runs `.github/workflows/tests.yml`:

| Event | Backend | Frontend |
|---|---|---|
| Pull request into `main` | tests | tests, lint, build |
| Push to `main` | tests, if `backend/` changed | tests, if `frontend/` changed; lint, build |
| Pull request into another branch | tests, if `backend/` changed | tests, if `frontend/` changed |

Pull requests into `main` and pushes to it also build the Docker images and check that the site is locked. `rag/` has its own job with a pgvector database, and runs by the same rules as the backend. A change under `.github/` runs all sides. After a push to `main` passes, the images of the changed parts are pushed to the registry, which needs the secrets `UPCLOUD_CONTAINER_REGISTRY_ADDRESS`, `UPCLOUD_CONTAINER_REGISTRY_USERNAME` and `UPCLOUD_CONTAINER_REGISTRY` (the password). The check to require on `main` is `main-gate`. The backend job has no PostgreSQL, so its database tests are skipped there.

## Structure

```text
.
├── .github/           # CI workflow and its scripts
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
├── DEVELOPMENT.md     # This file
└── PLAN.md            # Plan and open points
```

Added when first needed: `infra/` (Terraform).
