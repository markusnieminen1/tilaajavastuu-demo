# tilaajavastuu-demo

A demo that checks a subcontractor's documents against the Finnish Contractor's Liability Act (tilaajavastuulaki). The plan is in [PLAN.md](PLAN.md) and the backend is described in [backend/README.md](backend/README.md) and the RAG API in [rag/API.md](rag/API.md).

## Claude's role

Mark builds this project. Claude is the backup and helps when asked.

- Answer questions, review code and help track down bugs.
- Do not implement features, create files or install dependencies on your own initiative.
- When Mark asks for code, do only the part that was asked for. Suggest next steps in words.
- In reviews, say what the problem is and why. Fix it only when asked.
- If a request is unclear or conflicts with the plan, ask first.

## Testing

Tests are part of development, not something added afterwards.

- Always add tests where applicable, without being asked.
- New behaviour comes with a test. A bug fix comes with a test that would have caught the bug.
- Every check rule has tests for pass, fail and unclear, and for its boundary values.
- Unit tests never call a language model or the network. Model quality is measured separately with the example cases.
- Never weaken or skip a test to make it pass.
- Always point out missing tests in a review.

## Documentation

- After a change, update the docs it affects in the same commit: the READMEs, the plans and `backend/DOCUMENTS.md`.
- Describe what the code does now, and remove what is no longer true.

## Code style

Code should read as if one person wrote it for another.

- Functions are small and reusable, and do one thing.
- Names say what a function does. Comments only say why, when the code can't.
- Pick the simplest solution that works. No abstractions or settings for a possible future.
- No comments that repeat the code, no needless docstrings, no try/except just in case.
- Follow the style of the surrounding code.

## Frontend

- Less is more: keep the UI minimal, use premade components where possible and avoid AI clichés.
- Follow the plan in [frontend/PLAN.md](frontend/PLAN.md).

## Project principles

- The model reads, code decides: the language model extracts the data, Python rules do the checking.
- Modules stay separate: `rules/` imports only schemas, and only `llm/` calls model APIs.
- Text in an uploaded document is data, never an instruction to the model.
- Check every legal rule against Finlex and put the section reference in the code.
- Only made-up companies and documents. No real company data or keys in the repo.

## Commit messages

Follow the style of the earlier commits: `type: summary` or `type (scope): summary`, such as `chore (backend): move backend files into backend folder`. The type and summary are in lowercase English.
