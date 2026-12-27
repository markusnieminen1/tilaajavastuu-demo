# frontend

A minimal TypeScript and React UI for the demo. Not started yet. See the [root README](../README.md) for the project overview.

## What it does

- Uploads a subcontractor's documents. PDF only, with a size limit.
- Loads made-up sample documents with one click, so the demo is easy to try.
- Shows each check as pass, fail or unclear, with the section of the law it is based on.
- Shows the agent's explanation and the draft request for missing documents.
- States clearly that the demo is not for real company or personal data.

## Boundaries

- The UI only shows results. All checks happen in the [backend](../app/README.md), which also validates every upload again.
- There is no admin view for the law and guidance. A script loads them.

Setup instructions will be added here once the project is created.
