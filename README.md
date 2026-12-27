# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki, 1233/2006).

Before signing a contract, a contractor has to collect certain documents from its subcontractor, such as a tax debt certificate and proof of pension insurance. The user uploads these as PDFs, and the demo tells what is in order, what is missing or out of date, and which section of the law each result is based on.

> **Status:** early development. The structure and plan are in place, but the features are not built yet.

## How it works

1. An extraction agent reads each PDF and returns structured data.
2. Plain Python rules check the data and return *pass*, *fail* or *unclear*.
3. The main agent explains the result, cites the law and drafts a request for missing documents.
4. Unclear cases go to a human.

The model reads, code decides: a language model never makes the legal check itself.

All companies and documents are made up. The demo is not legal advice.

## Quickstart

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python version.

```bash
git clone https://github.com/markusnieminen1/tilaajavastuu-demo.git
cd tilaajavastuu-demo
uv run python -m app.main
```

For now this only prints a greeting. Steps for the API, database and frontend will be added as they are built.

## Structure

```text
.
├── app/          # Backend: API, agent, rules and RAG
├── frontend/     # React UI
├── migrations/   # Database versions
├── tests/        # Mirrors app/
├── CLAUDE.md     # Instructions for Claude Code
└── PLAN.md       # Plan and open points
```

Added when first needed: `data/` (law sources and sample PDFs), `evals/` (test cases and scoring) and `infra/` (Terraform).

More detail: [backend](app/README.md), [frontend](frontend/README.md), [plan](PLAN.md).

## Tech

Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript and React.
