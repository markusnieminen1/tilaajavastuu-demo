# frontend

A minimal TypeScript and React UI for the demo. The landing page sends the files to the [backend](../backend/README.md), and the check view follows the run as it progresses. See the [frontend plan](PLAN.md) for the landing page and design rules, and the [root README](../README.md) for the project overview.

## What it does

- Uploads a subcontractor's documents: PDF only, at most 10 files of 5 MB each.
- Shows each requirement as failed, missing, unclear or passed, with the section of the law it is based on.
- Lists the rejected files with their reason and the values read from the others.
- States clearly that the demo is not for real company or personal data.

## Boundaries

- The UI only checks whether the law applies to the contract, and the [backend](../backend/README.md) repeats that check. All document checks happen in the backend, which also validates every upload again. The UI shows the statuses and the verdict it receives and computes none itself.
- There is no admin view for the law and guidance. A script loads them.

## Running

From `frontend/`:

```bash
npm install
npm run dev      # development server, /api is proxied to http://127.0.0.1:8000
npm test         # Vitest
npm run lint     # oxlint
npm run build    # type check and production build
```

A check needs the backend running.

## Structure

```text
src/
├── landing/     # Contract type, limit checkbox and file upload
├── check/       # Backend client, progress, requirements, rejected files and extracted values
└── lib/         # Applicability rule
```

Built with Vite, React, TypeScript and Mantine.

## Not there yet

- The agent's explanation and the draft request
