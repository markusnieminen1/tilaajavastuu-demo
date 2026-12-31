# backend

A FastAPI service with the check rules and two LangGraph agents: one checks the documents and one answers questions. The law search is its own service, [rag](../rag/README.md).

Not built: scanned PDFs, human decisions and the draft request for missing documents.

## Running

From `backend/`, with the API keys in the `.env` of the repo root:

```bash
docker compose -f ../local/docker-compose.yml up -d --wait db     # PostgreSQL 17 on 127.0.0.1:5432
uv run alembic upgrade head        # create the tables
uv run python -m app.main          # http://127.0.0.1:8000, reloads on changes
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
uv run python -m examples.generate # write the example PDFs to examples/pdf/
uv run python -m evals.run         # example PDFs through the real model, costs money
uv run python -m evals.chat        # questions to the running backend, costs money
```

Run Python as a module (`-m`) so that `app` is found. The tests call no model and need no key.

`evals.run` takes case names (`uv run python -m evals.run vaara_antaja`); without them it runs all of them. The second reader (Claude Sonnet 5.6) runs as in the app, and the eval also lists where the two readings disagree. Only the comparison with the true data decides the exit code, but a disagreement can change a result and so fail a case. `evals.chat` also needs the law search, and stops asking at 1 dollar unless `--max-cost` says otherwise.

## Settings

| Setting | Meaning | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Key for Claude, needed | none |
| `DATABASE_URL` | Database | the local one of `local/docker-compose.yml` |
| `RAG_URL` | Address of the law search | `http://127.0.0.1:8001` |
| `RAG_API_TOKEN` | Token of the law search, needed if it runs in a container or on another machine | none |

The server reads the `.env` of the repo root and then `backend/.env` ([example](.example.env)) when it starts. The environment wins over both, and the root file over the backend one. `alembic` reads neither, so give it a `DATABASE_URL` in the environment if yours is not the default. Don't copy over an `.env` that already holds your key.

## Module boundaries

- `rules/` imports only the schemas in `documents/`, so it can be tested without a database, network or API keys.
- Only `llm/` calls model providers.
- `api/` handles HTTP and leaves the work to the other modules.
- `agent/` fixes the order of the steps, so a model cannot skip the check.

## Structure

```text
app/
├── main.py          # FastAPI app
├── config.py        # Settings from the environment
├── database.py      # Saved runs and their trace events
├── law_search.py    # Asks the rag service for sections of the law
├── api/             # Route handlers and upload checks
├── agent/           # LangGraph graphs: the check, and the questions about it
├── documents/       # PDF reading, page texts in memory and schemas
├── rules/           # Legitimacy, requirement rules, verdict and display texts
└── llm/             # The only place that calls model APIs
evals/               # Model quality with the example PDFs, and a benchmark of models
examples/            # Made-up uploads (cases.py), the PDF generator and the long register extract
migrations/          # Alembic: runs and trace_events
tests/               # pytest
Dockerfile           # Creates the tables, then starts the server
```

More: [API](API.md), [model benchmark](evals/RESULTS.md), [what each verdict needs](DOCUMENTS.md), [backend plan](PLAN.md) and the [root README](../README.md).
