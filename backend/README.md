# backend

The backend: a FastAPI service with the check rules and two LangGraph agents, one that checks the documents and one that answers questions. The law search is its own service, [rag](../rag/README.md). See the [root README](../README.md) for the project overview.

## Status

- **Built:** upload, PDF text reading, extraction and checking with Claude, the check rules, saved runs with progress events and a trace, follow-up questions with cited sources, the example documents and the eval script.
- **Not built:** scanned PDFs and human decisions.

## Running

From `backend/`:

```bash
cp .example.env .env               # settings; the API keys go in the .env of the repo root
docker compose -f ../local/docker-compose.yml up -d --wait db     # PostgreSQL 17 on 127.0.0.1:5432
uv run alembic upgrade head        # create the tables
uv run python -m app.main          # http://127.0.0.1:8000, reloads on changes
uv run python -m pytest            # the database tests are skipped if PostgreSQL is down
uv run python -m examples.generate # write the example PDFs to examples/pdf/
uv run python -m evals.run         # example PDFs through the real model, costs money
```

The compose file is in `local/` and also starts the whole app, see the [root README](../README.md). Run Python as a module (`-m`) so that `app` is found. The server reads the `.env` of the repo root and then `backend/.env` when it starts. The environment wins over both, and the root file over the backend one. `ANTHROPIC_API_KEY` is needed, `DATABASE_URL` overrides the local database and `RAG_URL` the address of the law search (`http://127.0.0.1:8001`). Don't copy over an `.env` that already holds your key.

The tests call no model and need no key. The eval takes case names (`uv run python -m evals.run vaara_antaja`); without them it runs all of them. The second reader (Claude Sonnet 5.6) runs as in the app, and the eval also lists where the two readings disagree. Only the comparison with the true data decides the exit code, but a disagreement can change a result and so fail a case.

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
├── rules/           # Legitimacy, requirement rules and verdict
└── llm/             # The only place that calls model APIs
```

Next to `app/`:

```text
evals/            # Model quality with the example PDFs
examples/         # Made-up uploads (cases.py), the PDF generator and the long register extract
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
| `POST /api/v1/runs/{id}/questions` | A question about a finished run, answered as server-sent events with cited sources |
| `GET /api/v1/runs/{id}/questions` | The answers so far, oldest first |

Every upload is assumed to be for a contract the law covers, so the 4 § limits are not asked about.

An upload takes at most 10 files of 5 MB and 10 pages each, with different names. Only the tax, pension, accident insurance and trade register documents are taken, at most one of each. A wrong, unreadable or second document refuses the whole upload (`422`, one line per file), so the request takes as long as the checker's answers. A refusal that concerns particular files (also `413` and `415`) lists them in `files: [{file, reason}]` next to `detail`. A doubtful reading is let through and ends up `unclear`. If the files cannot be classified, the answer is `503`. A run that is cut off by a server restart stays `running`.

`usage` has the calls, input and output tokens and `costUsd` of each model, and their total. The cost is an estimate from the list prices in `llm/pricing.py`, and `null` for a model without one. Each `model_call` in the trace has its own cost and cache tokens. Calls that gave no usable answer are billed by Anthropic but not saved, and neither are the checker's calls for a refused upload.

## Module boundaries

- `rules/` imports only the schemas in `documents/`, so it can be tested without a database, network or API keys.
- Only `llm/` calls model providers.
- `api/` handles HTTP and leaves the work to the other modules.
- `agent/` fixes the order of the steps, so a model cannot skip the check.

## Questions

`POST` takes `{"question": "..."}`, 1 to 500 characters, and answers with server-sent events:

| Event | Data |
|---|---|
| `text` | `{"text": "..."}`, the next piece of the answer as the model writes it |
| `search` | `{}`, the model searches the law or reads a document: the text so far was not the answer |
| `answer` | The whole answer, which replaces the text. Always the last event of a successful question |
| `failed` | `{"message": "..."}`, the last event when the law search or the model fails. The text so far must be dropped |

The data of `answer`:

```json
{
  "question": "Kuinka vanha todistus saa olla?",
  "parts": [{ "text": "Enintään kolme kuukautta.", "sources": [1] }],
  "sources": [
    { "number": 1, "source": "Tilaajavastuulaki 1233/2006", "section": "7 §", "title": "...", "url": "https://...", "quote": "..." }
  ]
}
```

The joined `parts` are the answer in plain text. `sources` holds only what was cited and is empty when nothing was. Errors: `404` unknown run, `409` run not finished, `422` bad question, `429` after 20 questions about a run. These come before the stream starts, as normal JSON responses.

Claude Sonnet 5.6 has two tools. `search_law` asks the [rag service](../rag/README.md) both by meaning and by words, at most 3 times per question. All hits by meaning come first and hits by words only add to them, at most 8 chunks. Code limits every search to the sources in `ALLOWED_SOURCES` (`law_search.py`), now only the Act, and the model cannot change that. A new source has to be added there before answers can use it. The chunks go to the model as search results with citations on, so the sources and quotes come from the API's citations and never from the text the model wrote.

`read_document` gives the text of one file of the run, at most 4 times per question, for facts such as who may represent the company. Each page is a search result of its own, so a source from a document has the file name as `source`, `sivu 2` as `section`, and no title or url. A page is sent line by line, so a quote is the cited lines and not the whole page. A page without text is told to be unreadable. Calls over a limit are refused, and after 7 calls in all the tools are turned off.

The page texts are kept only in the memory of the server process, for the latest 50 runs (`documents/texts.py`). After a restart the text is gone, and the model says that the documents must be uploaded again. An answer and its quotes are saved in the trace, so names quoted from a document end up there.

The model is first told the statuses, check explanations, extracted values, file names and the last 3 questions as data. The text of a document comes only from `read_document`, also as data. A question cannot change the result. A refusal by the model is answered with a fixed sentence, and a cut-off answer ends in `failed`. In both cases text may already have been streamed, so only `answer` counts. Failed questions count towards the 20. The trace saves the question, searches, the file and page numbers of each document read, model calls with their cost, and the answer or the type of the error. The limit is held by a lock in one server process.
