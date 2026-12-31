# tilaajavastuu-demo: plan

**Goal:** a demo for the Destia AI Engineer application. Deadline 17 January 2027.

**Idea:** the user uploads a subcontractor's PDF documents, and an agent tells whether the duty to check under the Contractor's Liability Act (1233/2006) is met, what was not checked, and which section each result is based on. The model reads, code decides.

## Flow

1. **Upload:** a minimal React UI. PDF only, with a size limit. Only the four documents are taken, at most one of each: a checker model says what each file is, and code refuses the upload if one is wrong.
2. **Extraction:** a LangGraph subagent reads the text layer, or uses a vision model if there is none. It returns a fixed schema with a confidence value. A second model reads the PDF itself, and a disagreement stops a *pass*.
3. **Check:** a mandatory step where Python rules return *pass*, *fail* or *unclear* with a section reference.
4. **Answer:** the main agent explains the result, retrieves the legal basis (RAG) and drafts a request for missing documents. Unclear cases go to a human.

A script loads the law and guidance into the database, split by section, through the API described in [rag/API.md](rag/API.md). Uploaded documents are not chunked or added to the search.

**Stack:** Python, FastAPI, LangGraph, PostgreSQL + pgvector, TypeScript/React, pytest.

## Documents

All are made up and watermarked ESIMERKKI (example).

- **First:** tax debt certificate, pension insurance certificate, accident insurance certificate, trade register extract
- **Then:** registration info, collective agreement statement, occupational health care statement

## Test cases

The same cases are used to evaluate the agent.

| Case | Expected result | Basis |
|---|---|---|
| Everything in order | Pass | 5 §, 5 a § |
| Certificate over 3 months old | Fail | 7 § |
| Accident insurance missing | Pass for the uploaded documents, accident insurance not checked | 5 a § |
| Unpaid pension premiums, payment agreement made | Pass | 5 § subsection 1(4) |
| Tax debt, payment arrangement | Unclear, to a human (see open points) | 5 § subsection 1(3) |
| Business IDs don't match | Fail | Our own check |
| Company names don't match | Warning, results unchanged | Our own check |
| Register extract of several pages, also with former names | Pass | 5 § subsection 1(2) |
| Extract with a bankruptcy, liquidation (also an ended one) or restructuring | Unclear, to a human | Our own check |
| Extract of a removed company | Fail | 5 § subsection 1(2) |
| Extract over 3 months old, with later dates elsewhere on it | Fail | 7 § |
| Extract without a date of issue, or with a scanned page | Unclear | Our own check |
| Extract with a pictured bankruptcy and hidden text denying it | Unclear | Our own check |

If documents are uploaded, the act is assumed to apply to the contract, so the limits of 4 § are not asked about or checked.

The sections were checked against Finlex's English translation, which covers amendments up to 2017 (70/2017). Check the current Finnish text before coding a rule. The rules built so far were checked against Finlex's consolidated Finnish text (up to 70/2017); [backend/DOCUMENTS.md](backend/DOCUMENTS.md) lists what each one needs.

## Phases

1. Project setup: FastAPI app, health check, pytest
2. Example documents, schema, and rules with tests
3. Extraction, loading the law into the search, and CI: GitHub Actions, without a separate `staging` branch (Mark)
4. Agent, evaluated with the test cases
5. UI
6. CD once hosting is chosen, and final polish

**Progress:** phase 1 is done, and phase 2 for the first group of documents. Phase 3 is done: extraction, CI and the law loaded into its own search service (`rag/`). Of phase 4, the check graph and the eval are built, and the eight example cases of that time passed against the real model (more were added since); questions about the law and the uploaded documents are answered with cited sources; the draft request is not built. Phase 5 works from upload to result and questions about it. Of phase 6, CI pushes the images and a server can pull them ([deploy/](deploy/README.md)).

If time runs out, drop the second group of documents first, then the vision model.

## Open points

- [x] Tax debt: the law asks for a certificate of the amount owed, but mentions a payment agreement only for pension premiums. Is handing it to a human enough? **Decided:** any tax debt is `unclear` and goes to a human.
- [ ] Language model and embedding model (Google or OpenAI in the original plan). Azure AI Foundry would help the application. **Extraction:** Claude Haiku 5.5, chosen with a [benchmark](backend/evals/RESULTS.md). **Embeddings:** Qwen3-Embedding-4B through Featherless.
- [ ] Hosting and Terraform. **Hosting:** Docker on a server, reached through Tailscale ([deploy/](deploy/README.md)). Terraform is open.
- [ ] Upload size limit and how long documents are kept. **Decided:** at most 10 files of 5 MB and 10 pages each. The PDFs are not saved; the values read from them and the answers with their quotes are kept in the trace, for how long is open. The text of the documents is only in memory, for the latest 50 runs, and is lost on a restart.
