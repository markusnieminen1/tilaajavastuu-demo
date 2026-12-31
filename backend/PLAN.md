# Backend plan

How a check runs, what it saves and the order it is built in. The [root plan](../PLAN.md) has the goal and test cases, the [README](README.md) has the module boundaries, [API.md](API.md) has the APIs, and [rag](../rag/README.md) has the law search. [DOCUMENTS.md](DOCUMENTS.md) lists what each verdict needs and is the more detailed source for the rules.

**The model reads, code decides.** A model extracts values and words answers. Python rules set every status and the verdict.

## Flow

```text
upload → classify → read → extract → check rules → save result → questions
         (model)            (model)   (code only)                 (model + RAG)
```

1. **Upload:** check the file type and size. A second subagent judges what each file is and who issued it, all files at once. Code refuses the whole upload for a wrong, textless or second document of a type. Only then is a run created.
2. **Read:** take the text layer of each PDF. A file without one is refused at upload until a vision model is built.
3. **Extract:** one LangGraph subagent, run once per file, returns the document type and its fields in a fixed Pydantic schema. Each field has a value and a confidence. At the same time a second model reads the PDF itself with the same schema, without seeing the first answers.
4. **Check:** a mandatory graph step runs every rule. The model can't skip it or change its result.
5. **Result:** the statuses, extracted values and legal basis of each requirement, and each check made with an explanation that code writes from the values.

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/runs` | PDFs in, run id out |
| `GET /api/v1/runs/{id}/events` | Progress as server-sent events |
| `GET /api/v1/runs/{id}` | Result |
| `GET /api/v1/runs/{id}/trace` | What happened in the run |
| `POST /api/v1/runs/{id}/questions` | Follow-up question |
| `POST /api/v1/runs/{id}/decisions` | A person's decision on an unclear requirement (not built) |

The result also lists rejected files. Its JSON is camelCase and matches `CheckResult` in the frontend's `checkResult.ts`. Events are `step`, `requirement`, `finished` and `failed`, sent when the work really happens. The steps are the three the UI already shows: read, extract, check.

## Rules

One pure function per requirement. It takes the extracted data and the check date, and returns its checks in order. The first check that does not pass gives the status and reason.

| Requirement | Passes when | Section |
|---|---|---|
| Tapaturmavakuutus | Insurance is valid | 5 a § subsection 1 |
| Verovelka | No tax debt. Any debt is `unclear` | 5 § subsection 1(3) |
| Eläkevakuutus | Insured, and premiums are paid or have a payment agreement | 5 § subsection 1(4) |
| Kaupparekisteriote | Company is in the trade register | 5 § subsection 1(2) |

- **Legitimacy:** a file of the wrong type or from the wrong issuer refuses the upload.
- **Also checked:** accident insurance must be valid on the check day. A trade register entry for bankruptcy, liquidation or restructuring is `unclear`, and removal is `failed`. Missing tax returns are `unclear`.
- **For every document:** not uploaded is `not_checked`, and over three months old is `failed` (7 §).
- **Our own checks:** low confidence or a missing value is `unclear`. A `passed` becomes `unclear` if the two models read any field differently. Business IDs that don't match are `failed`, and company names that don't match give a warning.
- **Verdict:** any `failed` gives `incomplete`, otherwise any `unclear` gives `unclear`, otherwise any `passed` gives `passed`, otherwise `not_checked`.
- **Applicability (4 §):** not checked. If documents are uploaded, the law is assumed to concern the contract, so its limits are not asked about.

The sections come from Finlex's English translation (up to 70/2017). According to Edilex's amendment list, later changes only touch 3, 10 and 12 §. Check the current Finnish text when coding each rule.

## Law and guidance

- A script in `rag/loader/` splits the law by section (§) and loads it through the RAG API. Only the Act is loaded so far; a new source is one new module.
- Each rule names its section, so the legal basis is looked up directly. Search is used for follow-up questions.
- Answers use only the saved run, the retrieved sections and the uploaded documents, and cite the sections and pages. If they don't cover the question, the answer says so. A question never changes the result.
- Uploaded certificates are never added to the search. The chat reads them one file at a time from memory.

## Uploads

- PDF only, checked from the content and not just the file name. At most 5 MB per file, as in the UI. File count and page count are limited too.
- Document text is untrusted. It goes to the model as data, the extraction subagent has no tools, and its output must fit the schema.
- The page texts of the latest 50 runs are kept in memory for the chat, never in the database. They are lost on a restart.
- Made-up companies and documents only.

## Trace

Each run saves enough to show why it ended in its verdict:

- **Run:** times, verdict, code version
- **Files:** name, hash, text layer or vision model
- **Steps:** name, times, status, error
- **Model calls:** model, prompt version, output, tokens, estimated cost
- **Results:** extracted fields with confidence, rule inputs and results, sources used
- **Afterwards:** questions and answers, and human decisions once they are built

**Stored as:** a `runs` table and a `trace_events` table with a JSON payload per event. The database rejects updates, so a run's finishing time and verdict are events too. Saved so far: the code version, each file's hash, the steps, each model call with its output and tokens, each result, and the type of an error.

Traces are only added to, never edited. They hold no hidden model reasoning, API keys or full PDF contents. An answer is saved with its quotes, so names quoted from a document are in the trace. A failed step is saved, and that run never gets a verdict.

## Build order

Each step is small, works on its own and comes with its tests.

1. FastAPI app, health check, pytest
2. Schemas, rules and verdict
3. Upload and its checks
4. Example PDFs, text layer extraction
5. LangGraph flow, events and saved runs. **Connect the frontend here: this is the first full demo.**
6. Law loading, search and citations
7. Follow-up questions
8. Vision model for scanned PDFs
9. Human decisions

**Progress:** steps 1 to 7 are done on the backend. Model quality is measured with `evals/`. CI (GitHub Actions) was planned for step 3 and is set up already.

If time runs out, drop from the end.

## Tests

- **Rules:** pass, fail, unclear and not checked for each, and the boundaries, such as exactly three months.
- **Flow:** every rule runs, events arrive in order, and a failed step gives no verdict. Model calls are replaced with fixed answers.
- **Uploads:** wrong type, too large, broken PDF, and a PDF that tries to instruct the model.
- **Model quality:** measured separately with the root plan's test cases.

## Open points

- [x] Storage for runs and traces. Suggestion: PostgreSQL, since the law search needs it anyway. **Done:** PostgreSQL.
- [ ] Model provider for extraction, vision and embeddings. **Extraction:** Claude Haiku 5.5, with Claude Sonnet 5.6 as the second reader. **Questions:** Claude Sonnet 5.6. Chosen with a [benchmark](evals/RESULTS.md). **Embeddings:** see [rag](../rag/README.md). Vision is open.
- [x] The three months need a date to count from, and the UI doesn't ask for one. Suggestion: use the day of the check. **Decided:** the day of the check.
- [x] The 4 § limits. **Decided:** not asked. Uploaded documents are assumed to concern a contract the law covers.
- [ ] Confidence limit for `unclear`. Choose it with the example PDFs. The code uses 0.8 as a placeholder. In the first eval all 73 values were right, the least sure at 0.93, so these clean examples cannot tell where the limit should be.
- [ ] How long runs are kept.
- [ ] Official names of the accepted insurers, and whether pension funds and foundations are added.
- [ ] A real sample of each document, to confirm field names and layouts.
