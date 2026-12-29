# rag

Stores the Contractor's Liability Act (1233/2006) in chunks and searches it, by meaning (pgvector) and by words (PostgreSQL full-text search). The backend asks it when a user asks about the law.

## Running

The service needs the PostgreSQL of `local/docker-compose.yml` (image `pgvector/pgvector:pg17`) and, for adding chunks and for semantic search, a Featherless key: `FEATHERLESS_API_KEY` in the root `.env`, see [.example.env](../.example.env).

The whole app, from the repo root:

```bash
docker compose -f local/docker-compose.yml --env-file .env up -d --build --wait
docker compose -f local/docker-compose.yml exec rag python -m loader    # loads the law, once
```

Only the service, from `rag/`:

```bash
docker compose -f ../local/docker-compose.yml up -d --wait db
uv run alembic upgrade head        # creates the schema rag
uv run python -m app.main          # http://127.0.0.1:8001, reloads on changes
uv run python -m loader            # loads the law into the running service
uv run python -m evals.retrieval   # how often the right section is found, costs money
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
```

The tests call no model and need no key. They create and drop their own databases.

| Setting | Meaning | Default |
|---|---|---|
| `RAG_DATABASE_URL`, `DATABASE_URL` | Database, the first one set wins | the local one of `local/docker-compose.yml` |
| `FEATHERLESS_API_KEY` | Key of the embedding provider | none |
| `RAG_API_TOKEN` | Bearer token of the API, see [API](#api) | none: only the same machine gets in |
| `EMBEDDING_MODEL` | Embedding model | `Qwen/Qwen3-Embedding-4B` |
| `RAG_URL` | Where the loader and the eval reach the service | `http://127.0.0.1:8001` |

The server reads the `.env` of the repo root when it starts. `alembic` does not, so give it a database URL in the environment if yours is not the default.

## API

Under `/api/v1`. The request schemas are [below](#request-schemas).

| Endpoint | Answer |
|---|---|
| `POST /chunks` | `201 {"ids": [...]}`, in the order of the request |
| `POST /search/semantic`, `POST /search/keyword` | `{"results": [{id, content, metadata, score}]}`, best first |
| `GET /chunks/sources` | `{"sources": [...]}`, each once, at most 1000 |
| `GET /chunks/citations?source=` | `{"citations": [{source, section, subsection, title, source_url, content}]}`, with the text of the chunk, each once, at most 1000. Without a source, of all sources |
| `DELETE /chunks/{id}` | `{"deleted": 1}`, `404` for an unknown id |
| `DELETE /chunks?source=` | `{"deleted": n}` |
| `GET /health` | `{"status": "ok"}`, `503` if the database or its tables are missing |

- A search takes `query`, `limit` (1–20, default 5) and `filters`.
- `filters` limits a search by metadata, see [Filters](#filters).
- If the embedding provider fails, the answer is `503` and nothing of the request is saved.
- The score is the cosine similarity in semantic search and PostgreSQL's `ts_rank` in keyword search, so the two can't be compared.
- A keyword search matches chunks with any of the words. PostgreSQL's Finnish stemmer misses some inflected forms (`selvitys` does not find `selvitykset`), which semantic search does not.
- Semantic search only sees chunks embedded with the current `EMBEDDING_MODEL`. After changing it, load the sources again.
- The search is exact, without a vector index: there are a few hundred chunks at most, and without an index the model can have any number of dimensions.

Every route except the Swagger docs (`/docs`, `/openapi.json`) needs `Authorization: Bearer <RAG_API_TOKEN>`, and answers `401` without it. Requests from the service's own machine need none: the loader and the health check run inside its container. A request from outside the container is not from the same machine, even on the same server. The backend sends the token from the same `.env`. Without a token set, only the same machine gets in.

The web server of [deploy/](../deploy/README.md) forwards `/rag/` here and asks for the site password on the docs. The local one does not forward: the docs are at http://127.0.0.1:8001/docs. To call a route from them, paste the token into **Authorize**.

### Filters

`filters` limits either search to chunks whose metadata matches. Without it everything is searched.

| Filter | Finds |
|---|---|
| `{"source": "Tilaajavastuulaki 1233/2006"}` | Chunks of the Act |
| `{"section": ["5 §", "5 a §"]}` | Chunks of either section |
| `{"section": "9 §", "subsection": "2 mom."}` | One subsection: every key must match |

- A value must be exactly the same, spaces and `§` included. The type counts too: `2006` is not `"2006"`.
- An unknown key or value is no error, it finds nothing. So does an empty list.
- At most 20 keys.
- The Act has the keys `source`, `section`, `subsection` (only in sections with several), `title`, `source_url`, `type`, `language` and `version`. Any other key given when adding a chunk works too.
- `GET /chunks/sources` and `GET /chunks/citations` list the values in use.

On the server, with the token:

```bash
curl -s https://<server>/rag/api/v1/search/keyword \
  -H "Authorization: Bearer $RAG_API_TOKEN" -H "Content-Type: application/json" \
  -d '{"query": "laiminlyöntimaksu", "limit": 3, "filters": {"section": "9 §"}}'
```

The Swagger docs have the same examples ready to run.

### Request schemas

#### `POST /api/v1/chunks`
Adds new chunks to the database and computes their embeddings.

**Schema:**
```json
{
  "$schema": "https://json-schema.org",
  "title": "ChunkCreateRequest",
  "type": "array",
  "minItems": 1,
  "items": {
    "type": "object",
    "required": ["content", "metadata"],
    "additionalProperties": false,
    "properties": {
      "content": {
        "type": "string",
        "minLength": 1
      },
      "metadata": {
        "type": "object",
        "required": ["source"],
        "additionalProperties": true,
        "properties": {
          "source": { "type": "string", "minLength": 1 },
          "section": { "type": "string" },
          "title": { "type": "string" },
          "source_url": { "type": "string" }
        }
      }
    }
  }
}
```

**Example request:**
```json
[
  {
    "content": "Tilaajan on pyydettävä sopimuspuolelta selvitys siitä, onko yritys merkitty ennakkoperintärekisteriin ja työnantajarekisteriin sekä arvonlisäverovelvollisten rekisteriin.",
    "metadata": {
      "source": "Tilaajavastuulaki 1233/2006",
      "section": "5 §",
      "title": "Tilaajan selvitysvelvollisuus",
      "source_url": "https://finlex.fi"
    }
  }
]
```

---

#### `POST /api/v1/search/semantic`
Finds the chunks closest in meaning with vector search (`pgvector`).

**Schema:**
```json
{
  "$schema": "https://json-schema.org",
  "title": "SemanticSearchRequest",
  "type": "object",
  "required": ["query"],
  "additionalProperties": false,
  "properties": {
    "query": {
      "type": "string",
      "minLength": 1
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 20,
      "default": 5
    },
    "filters": {
      "type": "object",
      "additionalProperties": true,
      "default": {}
    }
  }
}
```

**Example request:**
```json
{
  "query": "Milloin tilaajan ei tarvitse pyytää selvityksiä?",
  "limit": 3,
  "filters": {
    "source": "Tilaajavastuulaki 1233/2006"
  }
}
```

---

#### `POST /api/v1/search/keyword`
Finds chunks by keyword with PostgreSQL's Finnish full-text search (`tsvector`).

**Schema:**
```json
{
  "$schema": "https://json-schema.org",
  "title": "KeywordSearchRequest",
  "type": "object",
  "required": ["query"],
  "additionalProperties": false,
  "properties": {
    "query": {
      "type": "string",
      "minLength": 1
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 20,
      "default": 5
    },
    "filters": {
      "type": "object",
      "additionalProperties": true,
      "default": {}
    }
  }
}
```

**Example request:**
```json
{
  "query": "laiminlyöntimaksu 9 §",
  "limit": 3,
  "filters": {}
}
```

---

#### `GET /api/v1/health`
Checks the API and the database connection. No request body.

**Example request:**
```http
GET /api/v1/health HTTP/1.1
```

---

#### `DELETE /api/v1/chunks/{chunk_id}`
Deletes one chunk by its id.

**Path parameters (schema):**
```json
{
  "type": "object",
  "required": ["chunk_id"],
  "properties": {
    "chunk_id": {
      "type": "string",
      "format": "uuid"
    }
  }
}
```

**Example request:**
```http
DELETE /api/v1/chunks/550e8400-e29b-41d4-a716-446655440000 HTTP/1.1
```

---

#### `DELETE /api/v1/chunks?source={source}`
Deletes every chunk from one source (`metadata.source`).

**Query parameters (schema):**
```json
{
  "type": "object",
  "required": ["source"],
  "properties": {
    "source": {
      "type": "string",
      "minLength": 1
    }
  }
}
```

**Example request:**
```http
DELETE /api/v1/chunks?source=Tilaajavastuulaki%201233%2F2006 HTTP/1.1
```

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
