# rag

Stores the Contractor's Liability Act (1233/2006) in chunks and searches it, by meaning (pgvector) and by words (PostgreSQL full-text search). The backend asks it when a user asks about the law.

## Running

The service needs the PostgreSQL of the repo root (image `pgvector/pgvector:pg17`) and, for adding chunks and for semantic search, a Featherless key: `FEATHERLESS_API_KEY` in the root `.env`, see [.example.env](../.example.env).

The whole app, from the repo root:

```bash
docker compose up -d --build --wait
docker compose exec rag python -m loader    # loads the law, once
```

Only the service, from `rag/`:

```bash
docker compose up -d --wait db
uv run alembic upgrade head        # creates the schema rag
uv run python -m app.main          # http://127.0.0.1:8001, reloads on changes
uv run python -m loader            # loads the law into the running service
uv run python -m evals.retrieval   # how often the right section is found, costs money
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
```

The tests call no model and need no key. They create and drop their own databases.

| Setting | Meaning | Default |
|---|---|---|
| `RAG_DATABASE_URL`, `DATABASE_URL` | Database, the first one set wins | the local one of `docker compose` |
| `FEATHERLESS_API_KEY` | Key of the embedding provider | none |
| `EMBEDDING_MODEL` | Embedding model | `Qwen/Qwen3-Embedding-4B` |
| `RAG_URL` | Where the loader and the eval reach the service | `http://127.0.0.1:8001` |

The server reads the `.env` of the repo root when it starts. `alembic` does not, so give it a database URL in the environment if yours is not the default.

## API

Under `/api/v1`. The request schemas are in the [backend README](../backend/README.md#rag-api).

| Endpoint | Answer |
|---|---|
| `POST /chunks` | `201 {"ids": [...]}`, in the order of the request |
| `POST /search/semantic`, `POST /search/keyword` | `{"results": [{id, content, metadata, score}]}`, best first |
| `DELETE /chunks/{id}` | `{"deleted": 1}`, `404` for an unknown id |
| `DELETE /chunks?source=` | `{"deleted": n}` |
| `GET /health` | `{"status": "ok"}`, `503` if the database or its tables are missing |

- A search takes `query`, `limit` (1–20, default 5) and `filters`.
- `filters` is `{key: value}` or `{key: [values]}` on the metadata. Every key must match, and a list matches any of its values. The type counts: `2006` is not `"2006"`.
- If the embedding provider fails, the answer is `503` and nothing of the request is saved.
- The score is the cosine similarity in semantic search and PostgreSQL's `ts_rank` in keyword search, so the two can't be compared.
- A keyword search matches chunks with any of the words. PostgreSQL's Finnish stemmer misses some inflected forms (`selvitys` does not find `selvitykset`), which semantic search does not.
- Semantic search only sees chunks embedded with the current `EMBEDDING_MODEL`. After changing it, load the sources again.
- The search is exact, without a vector index: there are a few hundred chunks at most, and without an index the model can have any number of dimensions.

The API has no authentication. Compose publishes it on `127.0.0.1` only, and the web server does not forward to it.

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
