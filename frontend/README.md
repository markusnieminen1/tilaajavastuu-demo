# frontend

A minimal TypeScript and React UI for the demo. The landing page and a check view are built. The check view shows example data: the files are not read and the backend is not called. See the [frontend plan](PLAN.md) for the landing page and design rules, and the [root README](../README.md) for the project overview.

## What it does

- Uploads a subcontractor's documents. PDF only, with a size limit.
- Shows each check as pass, fail or unclear, with the section of the law it is based on.
- Shows the agent's explanation and the draft request for missing documents.
- States clearly that the demo is not for real company or personal data.

## Boundaries

- The UI only checks whether the law applies to the contract, and the [backend](../backend/README.md) repeats that check. All document checks happen in the backend, which also validates every upload again.
- There is no admin view for the law and guidance. A script loads them.

## Running

From `frontend/`:

```bash
npm install
npm run dev      # development server
npm test         # Vitest
npm run lint     # oxlint
npm run build    # type check and production build
```

## Structure

```text
src/
├── landing/     # Contract type, limit checkbox and file upload
├── check/       # Progress, requirements, extracted values and the mock check
└── lib/         # Applicability rule
```

Built with Vite, React, TypeScript and Mantine.

## Not there yet

- Calls to the backend
- The list of rejected files
- The agent's explanation and the draft request
