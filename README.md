# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki, 1233/2006).

<img width="1920" height="1080" alt="Screen Recording of the project use" src="https://github.com/user-attachments/assets/6830ec0b-84bc-4400-8f39-542f4f72b8ea" />


## The problem

In Finland, a company that uses leased workers or a subcontractor must check the other company first (2 § and 5 §). Before the contract, it has to get documents that show, among other things, that the other company:

- is in the trade register (5 §)
- has no tax debt, or how much it has (5 §)
- has pension insurance for its workers, and has paid for it or agreed on a payment plan (5 §)
- in construction, also has accident insurance (5 a §)

The documents may be at most three months old (7 §). Short leased work and small subcontracts are outside the law (4 §). A company that neglects the check can be ordered to pay a negligence fee (9 §).

Someone usually reads these documents by hand, and the same work is repeated for every new contract.

## What the demo does

You upload the documents as PDFs. The demo tells what is in order, what is not, what a person must check, and which section of the law each result is based on.

1. A model says what each PDF is. A wrong or second document of a kind refuses the whole upload.
2. A model reads the values from the text. A second model reads the PDF pages separately. If the two differ, the result cannot be *pass*.
3. Plain Python rules return *pass*, *fail* or *unclear*, and code writes the explanations.
4. You can ask questions about the result, the documents and the law, such as who may represent the company. The answers cite the law and the pages of the documents.

Each check is saved with a trace of its steps and model calls. The PDFs are not saved. Their text is kept in memory for the questions and is lost on a restart, but an answer is saved with the passages it quotes.

**The model reads, code decides:** a language model never makes the legal check itself.

## Quick start
### Architecture 

<img width="2980" height="1400" alt="image" src="https://github.com/user-attachments/assets/73328f97-dab2-4ffd-9626-a78e9a35ddf3" />

### Running the project
You need [Docker](https://www.docker.com/) and two API keys, which cost money when used: [Anthropic](https://platform.claude.com/) reads the documents and answers questions, [Featherless](https://featherless.ai/) is for the law search.

```bash
git clone https://github.com/markusnieminen1/tilaajavastuu-demo.git
cd tilaajavastuu-demo
cp .example.env .env
```

Fill in `.env`: `ANTHROPIC_API_KEY`, `FEATHERLESS_API_KEY`, a `SITE_PASSWORD` of your choice, and `RAG_API_TOKEN`, any long random value, such as from `openssl rand -hex 32`. Then start the app and load the law, which is needed only once:

```bash
docker compose -f local/docker-compose.yml --env-file .env up -d --build --wait
docker compose -f local/docker-compose.yml exec rag python -m loader
```

Open http://127.0.0.1:8080. The user name is `demo` and the password is your `SITE_PASSWORD`.

Try the made-up documents in `backend/examples/pdf/`, one folder per case. Start with `kaikki_kunnossa` (everything in order) and `vanhentunut_todistus` (one is too old). They are dated 1 December 2026, so from 2 March 2027 they are all too old to pass.

More: [run from the repo](local/README.md), [run on a server](deploy/README.md), [develop](DEVELOPMENT.md).

## Not perfect

This was a fast project, so it is not perfect. The main gaps:

- It checks four documents. The law also asks for tax registrations, the collective agreement or main terms of work, and occupational health care (5 §), so a *pass* does not mean the whole duty is met.
- It does not check that a document is genuine.
- Three of the four documents have been tested only with made-up files, so real ones may be read wrong.
- Scanned PDFs are refused.
- Unclear cases are left to a person, but the decision can't be saved in the app.
- It does not draft a request for missing documents.

All companies and documents are made up. Do not upload real ones. The demo is not legal advice.

## Parts

- [Backend](backend/README.md): API, rules and agents, and [what each verdict needs](backend/DOCUMENTS.md)
- [Frontend](frontend/README.md): the UI
- [Law search](rag/README.md): stores and searches the Act
- Plans: [project](PLAN.md), [backend](backend/PLAN.md) and [frontend](frontend/PLAN.md)

**Tech:** Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript and React. Claude reads and answers, search embeddings come from Featherless.
