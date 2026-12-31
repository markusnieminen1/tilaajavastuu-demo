# frontend

A minimal TypeScript and React UI, built with Vite and Mantine. The landing page sends the files to the [backend](../backend/README.md), and the check view follows the run as it progresses.

## What it does

- Uploads a subcontractor's documents: PDF only, at most 4 files of 5 MB each.
- Shows why files were refused, and keeps the chosen files so the bad ones can be replaced.
- Shows each requirement as failed, not checked, unclear or passed, with the section of the law it is based on and every check behind it.
- Lists the rejected files with their reason and the values read from the others.
- Answers questions about a finished result, its documents and the law, with numbered sources.
- Shows the calls, tokens and estimated cost of each model.
- States clearly that the demo is not for real company or personal data.

Not there yet: the draft request for missing documents, and approving or rejecting an unclear result.

## Running

From `frontend/`:

```bash
npm install
npm run dev      # development server, /api is proxied to http://127.0.0.1:8000
npm test         # Vitest
npm run lint     # oxlint
npm run build    # type check and production build
```

A check needs the backend running. The tests don't.

The `Dockerfile` builds the UI and serves it with nginx, which passes `/api` on to the backend (`nginx.conf`). The site is locked with the password in `SITE_PASSWORD` (`password.sh`), the only setting. The user name is `demo`.

## Design rules

- The UI shows the statuses and the verdict it receives and computes none itself. All checks happen in the backend, which also validates every upload again.
- The documents are assumed to be for a contract the law covers.
- Less is more: premade components where possible, and no element the page works without.
- There is no admin view for the law. A script loads it.

## Structure

```text
src/
├── landing/     # File upload
├── chat/        # Questions about a finished result
└── check/       # Backend client, progress, requirements, rejected files, extracted values and model usage
```

More: [frontend plan](PLAN.md) with the look and the behaviour of each view, and the [root README](../README.md).
