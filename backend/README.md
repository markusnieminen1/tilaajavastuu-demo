# backend

The backend: a FastAPI service with the LangGraph agent, the check rules and the RAG search. See the [root README](../README.md) for the project overview.

## Status

- **Built:** the app and `GET /api/v1/health`, the document schemas, the check rules, the example documents and the trace tables.
- **Stubs:** the RAG routes answer `501 Not Implemented`. `database.py`, `rag/` and `llm/` are still empty.
- **Not built:** upload, PDF reading, the agent and saving traces.

The RAG API below describes the intended design.

## Running

From `backend/`:

```bash
docker compose up -d --wait        # PostgreSQL 17 on 127.0.0.1:5432
uv run alembic upgrade head        # create the tables
uv run python -m app.main          # http://127.0.0.1:8000, reloads on changes
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
uv run python -m examples.generate # write the example PDFs to examples/pdf/
```

Run Python as a module (`-m`) so that `app` is found. `DATABASE_URL` overrides the local database, see `.example.env`.

## Structure

```text
app/
├── main.py          # FastAPI app
├── config.py        # Loads settings from .env
├── database.py      # Database connection
├── api/             # Route handlers
├── documents/       # Schemas for extracted data (PDF reading comes later)
├── rules/           # Legitimacy, requirement rules, verdict and applicability
├── rag/             # Storing and searching the law and guidance
│   ├── chunk_repo.py
│   ├── chunks.py
│   ├── search.py
│   └── schemas/     # Pydantic models for requests and responses
└── llm/             # The only place that calls model APIs
    └── embeddings.py
```

Added when first needed:

- `agent/`: the LangGraph graph, its nodes and the extraction and checker subagents

Next to `app/`:

```text
examples/         # Made-up uploads (cases.py) and the PDF generator
migrations/       # Alembic: runs and trace_events
tests/            # pytest
docker-compose.yml
```

More: [backend plan](PLAN.md) and [what each verdict needs](DOCUMENTS.md).

## Module boundaries

- `rules/` imports only the schemas in `documents/`, so it can be tested without a database, network or API keys.
- Only `llm/` calls model providers.
- `api/` handles HTTP and leaves the work to the other modules.

## RAG API

Stores and searches the Contractor's Liability Act (1233/2006) and related guidance. The API takes ready-made chunks. A separate script will split the sources by section.

### `POST /api/v1/chunks`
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

### `POST /api/v1/search/semantic`
Finds the chunks closest in meaning with vector search (`pgvector`). The local database image does not include `pgvector` yet: switch to `pgvector/pgvector:pg17` when building this.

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

### `POST /api/v1/search/keyword`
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

### `GET /api/v1/health`
Checks the API and the database connection. No request body. For now it only reports that the API is up.

**Example request:**
```http
GET /api/v1/health HTTP/1.1
```

---

### `DELETE /api/v1/chunks/{chunk_id}`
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

### `DELETE /api/v1/chunks?source={source}`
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
