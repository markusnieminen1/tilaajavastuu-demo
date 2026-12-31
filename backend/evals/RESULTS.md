# Model benchmark

Run on 31 December 2026. The aim was the cheapest and fastest Claude model that does as well in each role as the one used before.

## Choice

| Role | Before | Now | Cost of a call | Median time |
|---|---|---|---|---|
| Checker: what a file is | Opus 5.6, medium | Haiku 5.5, low | 0.0075 $ → 0.0002 $ | 1.5 s → 0.8 s |
| Extractor: values from the text | Opus 5.6, medium | Haiku 5.5, medium | 0.0194 $ → 0.0006 $ | 2.6 s → 1.8 s |
| Second reader: values from the pages | Sonnet 5.6, medium | Sonnet 5.6, low | 0.0163 $ → 0.0162 $ | 1.8 s → 1.6 s |
| Chat | Sonnet 5.6, medium | Sonnet 5.6, low | 0.0305 $ → 0.0294 $ an answer | 6.7 s → 6.4 s |

Checking four documents costs about 0.07 $ instead of 0.17 $. With the new models all 23 example cases gave the right result in `evals.run`.

- **Second reader:** Haiku did best here, but the extractor and the second reader have to be different models, or they could make the same mistake. Haiku as extractor and Sonnet as second reader costs less than Opus and Haiku (0.017 $ against 0.020 $ a document).
- **Chat:** Haiku costs about a twentieth, but stays out. Reading the answers showed what the pass counts don't: law text pasted into the middle of sentences, an English word in a Finnish answer, and the 9 000 euro limit stated without a source.
- **Sonnet at low effort** is about as good, fast and expensive as at medium. The differences are too small to mean much.

## Documents

25 different PDFs, 50 fields for the checker and 189 for the others in each round. *Confidently wrong* means a confidence of at least 0.8.

| Role | Setup | Prompt | Rounds | Wrong in a round | Confidently | Right but unsure in a round | Cost of a call | Median, slowest |
|---|---|---|---|---|---|---|---|---|
| Checker | Opus medium | 3 | 1 | 0 | 0 | 0 | 0.0075 $ | 1.5 s, 3.8 s |
| | Haiku low | 3 | 5 | 0 | 0 | 0 | 0.0002 $ | 0.8 s, 1.7 s |
| | Haiku medium | 3 | 1 | 0 | 0 | 0 | 0.0002 $ | 1.1 s, 1.5 s |
| Extractor | Opus medium | 3 | 1 | 5 | 5 | 1 | 0.0194 $ | 2.6 s, 6.4 s |
| | Sonnet low | 3 | 1 | 10 | 5 | 0 | 0.0100 $ | 1.8 s, 3.2 s |
| | Haiku low | 3 | 1 | 10 | 10 | 0 | 0.0005 $ | 1.8 s, 3.7 s |
| | Haiku medium | 3 | 1 | 9 | 9 | 0 | 0.0006 $ | 2.1 s, 2.7 s |
| | Haiku high | 3 | 1 | 9 | 9 | 0 | 0.0006 $ | 2.4 s, 3.3 s |
| | Haiku xhigh | 3 | 1 | 9 | 9 | 0 | 0.0007 $ | 3.2 s, 4.8 s |
| | Sonnet low | 4 | 1 | 6 | 6 | 0 | 0.0099 $ | 1.7 s, 3.0 s |
| | Haiku low | 4 | 3 | 5 | 1 | 4 | 0.0005 $ | 1.3 s, 2.7 s |
| | **Haiku medium** | 4 | 3 | 5 | 1 | 0 | 0.0006 $ | 1.8 s, 2.8 s |
| Second reader | Sonnet medium | 3 | 1 | 1 | 0 | 5 | 0.0163 $ | 1.8 s, 4.7 s |
| | **Sonnet low** | 3 | 1 | 1 | 0 | 5 | 0.0162 $ | 1.6 s, 3.7 s |
| | Haiku low | 3 | 1 | 4 | 0 | 0 | 0.0009 $ | 2.0 s, 2.6 s |
| | Haiku medium | 3 | 1 | 4 | 4 | 0 | 0.0009 $ | 2.2 s, 3.7 s |
| | Haiku high | 3 | 1 | 4 | 4 | 1 | 0.0010 $ | 2.6 s, 5.6 s |
| | Haiku low | 4 | 3 | 0 | 0 | 0.3 | 0.0009 $ | 1.9 s, 3.5 s |
| | Haiku medium | 4 | 3 | 0 | 0 | 1 | 0.0009 $ | 2.0 s, 4.1 s |

- **The five misses of the extractor** are the same for Opus and Haiku, and can't be read from the text: a bankruptcy that is only in a picture, and four entries of an extract with a scanned page. The second reader sees the pages, so the cases still end as *unclear*.
- **Prompt 4:** the prompt told the reader to answer *false* when a whole extract has no entry, and right after it to answer null for anything not stated. Haiku and Sonnet at low effort followed the second rule and left a clean extract open. The prompt now says that the first is an exception. The scanned extract is still null.

## Chat

The 19 questions of `evals.chat`, asked once.

| Setup | Passed | Cost of an answer | Median, slowest | Median to the first text |
|---|---|---|---|---|
| Sonnet medium | 19 | 0.0305 $ | 6.7 s, 17.5 s | 6.7 s |
| **Sonnet low** | 19 | 0.0294 $ | 6.4 s, 13.8 s | 6.4 s |
| Haiku low | 18 | 0.0016 $ | 5.8 s, 11.5 s | 2.9 s |
| Haiku medium | 18 | 0.0022 $ | 10.2 s, 17.7 s | 7.4 s |
| Haiku high | 17 | 0.0026 $ | 14.0 s, 29.5 s | 10.8 s |

## Limits

- The documents are few, made up and clean. Real ones are harder, so the choice has to be measured again with real samples.
- Most setups were run once or three times, so small differences are chance.
- Opus and the second reader with Sonnet were not measured alone with prompt 4. Sonnet read with it in the final `evals.run`.
- In that run the least sure right value of the extractor was exactly 0.8, the limit under which a result becomes *unclear*. Haiku may therefore send a clean document to a person now and then.
- Opus at low effort was not run.
- Everything together cost about 4.60 $.

## How to run it

From `backend/`. Which model and effort answers in each role is set in `app/llm/setups.py`. `evals/benchmark.py` compares setups in one role at a time. It costs money, and stops starting new calls when `--max-cost` (1 $ by default) is reached.

```bash
uv run python -m evals.benchmark --role checker --setups haiku-5-5:low opus-5-6:medium --repeat 3
uv run python -m evals.benchmark --role chat --setups haiku-5-5:low sonnet-5-6:medium --max-cost 2 --output chat.json
```

- The roles are `checker`, `extractor`, `verifier` and `chat`. A document role reads each different example PDF once per repeat, and only the fields of that role are compared with the true data. `chat` asks the questions of `evals.chat` about a run whose documents were all read right. It needs the [rag service](../../rag/README.md), but no database.
- A field that is **confidently wrong** (confidence at least `MIN_CONFIDENCE`) can pass a bad document. One that is right but **unsure** makes a result needlessly unclear.
- Some values can't be read right from the text alone: the bankruptcy in `ote_piiloteksti` is a picture, and so is page 2 of `ote_skannattu_sivu`. Compare setups with each other, not with a perfect score.
- Up to 4 documents are read at a time, so the cost can pass the limit by the calls already started. Failed requests, such as rate limits, are tried again by the benchmark and not by the SDK. Only the last try is timed.
- A setup with documents or questions that were not measured is marked `INCOMPLETE` and the exit code is 1.
- `--output` saves every row as JSON, with the tokens and what the model answered. It never overwrites a file.
