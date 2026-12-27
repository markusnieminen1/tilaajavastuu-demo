# app

The backend: a FastAPI service with the LangGraph agent, the check rules and the RAG search. See the [root README](../README.md) for the project overview.

The files are still empty apart from `main.py`, so everything below describes the intended design.

## Structure

```text
app/
├── main.py          # FastAPI app
├── config.py        # Loads settings from .env
├── database.py      # Database connection
├── api/             # Route handlers
├── rag/             # Storing and searching the law and guidance
│   ├── chunk_repo.py
│   ├── chunks.py
│   ├── search.py
│   └── schemas/     # Pydantic models for requests and responses
└── llm/             # The only place that calls model APIs
    └── embeddings.py
```

Added when first needed:

- `documents/`: PDF reading and the schemas for extracted data
- `rules/`: one pure function per legal requirement
- `agent/`: the LangGraph graph, its nodes and the extraction subagent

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
Checks the API and the database connection. No request body.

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
