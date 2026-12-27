# frontend

A minimal TypeScript and React UI for the demo. Not started yet. See the [frontend plan](PLAN.md) for the landing page and design rules, and the [root README](../README.md) for the project overview.

## What it does

- Uploads a subcontractor's documents. PDF only, with a size limit.
- Shows each check as pass, fail or unclear, with the section of the law it is based on.
- Shows the agent's explanation and the draft request for missing documents.
- States clearly that the demo is not for real company or personal data.

## Boundaries

- The UI only checks whether the law applies to the contract, and the [backend](../app/README.md) repeats that check. All document checks happen in the backend, which also validates every upload again.
- There is no admin view for the law and guidance. A script loads them.

Setup instructions will be added here once the project is created.
