# Model benchmark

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
