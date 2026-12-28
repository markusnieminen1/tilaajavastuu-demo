# backend

The backend: a FastAPI service with the LangGraph agent, the check rules and the RAG search. See the [root README](../README.md) for the project overview.

## Status

- **Built:** upload, PDF text reading, extraction and checking with Claude, the check rules, saved runs with progress events and a trace, the example documents and the eval script.
- **Stubs:** the RAG routes answer `501 Not Implemented`, and `rag/` and `llm/embeddings.py` are empty.
- **Not built:** law search, follow-up questions, scanned PDFs and human decisions.

The RAG API below describes the intended design.

## Running

From `backend/`:

```bash
cp .example.env .env               # then add your Anthropic API key
docker compose up -d --wait db     # PostgreSQL 17 on 127.0.0.1:5432
uv run alembic upgrade head        # create the tables
uv run python -m app.main          # http://127.0.0.1:8000, reloads on changes
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
uv run python -m examples.generate # write the example PDFs to examples/pdf/
uv run python -m evals.run         # example PDFs through the real model, costs money
```

The compose file is in the repo root and also starts the whole app, see the [root README](../README.md). Run Python as a module (`-m`) so that `app` is found. The server reads `.env` when it starts: `ANTHROPIC_API_KEY`, and `DATABASE_URL` to override the local database. Don't copy over an `.env` that already holds your key.

The tests call no model and need no key. The eval takes case names (`uv run python -m evals.run vaara_antaja`); without them it runs all of them. A second model (Claude Sonnet 5.6) also reads each PDF itself, without seeing the first answers, and the eval lists where the two disagree. Only the comparison with the true data decides the exit code.

## Structure

```text
app/
├── main.py          # FastAPI app
├── config.py        # Settings from the environment
├── database.py      # Saved runs and their trace events
├── api/             # Route handlers and upload checks
├── agent/           # LangGraph graph: read, extract, check
├── documents/       # PDF reading, schemas and display values
├── rules/           # Legitimacy, requirement rules and verdict
├── rag/             # Storing and searching the law and guidance (not built)
└── llm/             # The only place that calls model APIs
```

Next to `app/`:

```text
evals/            # Model quality with the example PDFs
examples/         # Made-up uploads (cases.py) and the PDF generator
migrations/       # Alembic: runs and trace_events
tests/            # pytest
Dockerfile        # Creates the tables, then starts the server
```

More: [backend plan](PLAN.md) and [what each verdict needs](DOCUMENTS.md).

## Check API

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/runs` | Form field `files` (PDFs). Classifies each file, then returns the run id |
| `GET /api/v1/runs/{id}/events` | Server-sent events `step`, `requirement`, `finished` and `failed`, replayed from the start |
| `GET /api/v1/runs/{id}` | Status and result. Each requirement lists its `checks` with an explanation, and `usage` sums the model calls, tokens and estimated cost |
| `GET /api/v1/runs/{id}/trace` | Every saved event of the run |

Every upload is assumed to be for a contract the law covers, so the 4 § limits are not asked about.

An upload takes at most 10 files of 5 MB and 10 pages each, with different names. Only the tax, pension, accident insurance and trade register documents are taken, at most one of each. A wrong, unreadable or second document refuses the whole upload (`422`, one line per file), so the request takes as long as the checker's answers. A refusal that concerns particular files (also `413` and `415`) lists them in `files: [{file, reason}]` next to `detail`. A doubtful reading is let through and ends up `unclear`. If the files cannot be classified, the answer is `503`. A run that is cut off by a server restart stays `running`.

`usage` has the calls, input and output tokens and `costUsd` of each model, and their total. The cost is an estimate from the list prices in `llm/pricing.py`, and `null` for a model without one. Each `model_call` in the trace has its own cost and cache tokens. Calls that gave no usable answer are billed by Anthropic but not saved, and neither are the checker's calls for a refused upload.

## Module boundaries

- `rules/` imports only the schemas in `documents/`, so it can be tested without a database, network or API keys.
- Only `llm/` calls model providers.
- `api/` handles HTTP and leaves the work to the other modules.
- `agent/` fixes the order of the steps, so a model cannot skip the check.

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
