# rag

Stores the Contractor's Liability Act (1233/2006) in chunks and searches it, by meaning (pgvector) and by words (PostgreSQL full-text search). The backend asks it when a user asks about the law.

## Running

To run it with the whole app, see [local/](../local/README.md). Only the service, from `rag/`:

```bash
docker compose -f ../local/docker-compose.yml up -d --wait db
uv run alembic upgrade head        # creates the schema rag
uv run python -m app.main          # http://127.0.0.1:8001, reloads on changes
uv run python -m loader            # loads the law into the running service, once
uv run python -m evals.retrieval   # how often the right section is found, costs money
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
```

The database is PostgreSQL with pgvector (image `pgvector/pgvector:pg17`). Adding chunks and semantic search need a Featherless key in the root `.env`, see [.example.env](../.example.env). The tests call no model and need no key. They create and drop their own databases.

## Settings

| Setting | Meaning | Default |
|---|---|---|
| `RAG_DATABASE_URL`, `DATABASE_URL` | Database, the first one set wins | the local one of `local/docker-compose.yml` |
| `FEATHERLESS_API_KEY` | Key of the embedding provider | none |
| `RAG_API_TOKEN` | Bearer token of the API, see [Access](API.md#access) | none: only the same machine gets in |
| `EMBEDDING_MODEL` | Embedding model | `Qwen/Qwen3-Embedding-4B` |
| `RAG_URL` | Where the loader and the eval reach the service | `http://127.0.0.1:8001` |

The server reads the `.env` of the repo root when it starts. `alembic` does not, so give it a database URL in the environment if yours is not the default.

## Design rules

- Loading is kept out of the service: the loader splits a source and posts it through the API like any other client.
- All SQL is in `repository/`, and values are always bound parameters.
- After changing `EMBEDDING_MODEL`, load the sources again. Semantic search only sees chunks embedded with the current model.

## Sources

`loader/` is outside the API. It splits a source into chunks, one per subsection, deletes the source in the service and posts it again. A new source is one new module that returns chunks. Before deleting, it makes one search, so that nothing is deleted while the embedding provider is down. If posting still fails, the source is missing until the loader is run again. `--fetch` downloads the source again into `loader/data/` first; run it from the repo, not in the container.

The law is loaded from a copy of Finlex's open data in `loader/data/`, so loading needs no connection to Finlex. Laws are free of copyright (9 § Copyright Act).

## Structure

```text
app/
├── api/v1/       # Routes
├── schemas/      # Requests and responses
├── services/     # Adding, searching and the embeddings
└── repository/   # The SQL
migrations/       # Alembic, with its own version table in the schema rag
loader/           # Sources split into chunks and posted to the API
evals/            # Finnish questions with the section that answers them
tests/
```

More: [API, filters and request schemas](API.md) and the [root README](../README.md).
