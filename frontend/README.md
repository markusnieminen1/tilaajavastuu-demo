# frontend

A minimal TypeScript and React UI for the demo. The landing page sends the files to the [backend](../backend/README.md), and the check view follows the run as it progresses. See the [frontend plan](PLAN.md) for the landing page and design rules, and the [root README](../README.md) for the project overview.

## What it does

- Uploads a subcontractor's documents: PDF only, at most 4 files of 5 MB each.
- Shows each requirement as failed, not checked, unclear or passed, with the section of the law it is based on and every check behind it.
- Shows why files were refused, and keeps the chosen files so the bad ones can be replaced.
- Lists the rejected files with their reason and the values read from the others.
- Answers questions about a finished result, its documents and the law, with numbered sources.
- States clearly that the demo is not for real company or personal data.

## Boundaries

- The documents are assumed to be for a contract the law covers. All checks happen in the [backend](../backend/README.md), which also validates every upload again. The UI shows the statuses and the verdict it receives and computes none itself.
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

The `Dockerfile` builds the UI and serves it with nginx, which passes `/api` on to the backend (`nginx.conf`). The site is locked with the password in `SITE_PASSWORD` (`password.sh`).

## Structure

```text
src/
├── landing/     # File upload
├── chat/        # Questions about a finished result
└── check/       # Backend client, progress, requirements, rejected files and extracted values
```

Built with Vite, React, TypeScript and Mantine.

## Not there yet

- The agent's explanation and the draft request
