# tilaajavastuu-rag

Ideana toteuttaa RAG REST-rajapinta tilaajavastuulain (1233/2006) ja siihen liittyvien ohjeistusten tiedonhakuun. 
Tämän projektin ulkopuolelle jää tekstin pilkkominen (chunking). 

## Toiminnallisuudet 
- tiedon lisääminen tietokantaan (valmiit tekstin osat, ei automaattista pilkkomista)
- semanttinen haku tietokannasta
- avainsanahaku tietokannasta 

## Suunniteltu stack 

- **Backend:** Python, FastAPI
- **Tietokanta:** PostgreSQL + `pgvector`
- **Embedding-malli:** Ulkoinen palveluntarjoaja (Google tai OpenAI)

---

### Projektin rakenne

```text
.
├── README.md
├── app
│   ├── __init__.py
│   ├── api
│   │   └── v1              # Handlerit
│   │       ├── chunks.py   
│   │       ├── health.py   
│   │       ├── router.py   
│   │       └── search.py 
│   ├── config.py           # Lataa .env muuttujat sekä muun mahdollisen logiikan
│   ├── database.py         # Tietokantayhteys
│   ├── main.py
│   ├── repository
│   │   └── chunk_repo.py   # Kyselyt tietokantaan
│   ├── schemas             # Pydantic mallit pyyntöihin
│   │   ├── chunks.py
│   │   ├── response.py
│   │   └── search.py
│   └── services
│       ├── chunks.py
│       ├── embeddings.py   # Integraatio kolmannen osapuolen rajapintaan
│       └── search.py
├── migrations              # Tietokannan versiot
├── pyproject.toml
└── tests
```



## Alustavat endpointit

### `POST /api/v1/chunks`
Lisää uusia tekstipaloja tietokantaan ja laskee niille embedding-vektorit.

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

**Esimerkkipyyntö:**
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
Hakee merkitykseltään lähimmät tekstipalat vektorihaulla (`pgvector`).

**Schema:**
```json
{
  "\$schema": "https://json-schema.org",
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

**Esimerkkipyyntö:**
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
Hakee tekstipaloja avainsanoilla hyödyntäen PostgreSQL:n suomenkielistä täystekstihakua (`tsvector`).

**Schema:**
```json
{
  "\$schema": "https://json-schema.org",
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

**Esimerkkipyyntö:**
```json
{
  "query": "laiminlyöntimaksu 9 §",
  "limit": 3,
  "filters": {}
}
```

---

### `GET /api/v1/health`
Tarkistaa API-palvelun ja tietokantayhteyden tilan. Ei vaadi pyyntörunkoa (request body).

**Esimerkkipyyntö:**
```http
GET /api/v1/health HTTP/1.1
```

---

### `DELETE /api/v1/chunks/{chunk_id}`
Poistaa yksittäisen tekstipalan tietokannasta sen tunnisteen perusteella.

**Polkuparametrit (Schema):**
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

**Esimerkkipyyntö:**
```http
DELETE /api/v1/chunks/550e8400-e29b-41d4-a716-446655440000 HTTP/1.1
```

---

### `DELETE /api/v1/chunks?source={source}`
Poistaa kaikki tiettyyn lähteeseen (`metadata.source`) kuuluvat tekstipalat.

**Kyselyparametrit (Schema):**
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

**Esimerkkipyyntö:**
```http
DELETE /api/v1/chunks?source=Tilaajavastuulaki%201233%2F2006 HTTP/1.1
```

