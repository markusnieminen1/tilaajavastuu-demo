# Run from the repo

Builds the images from the source and runs the whole app with [Docker](https://www.docker.com/). All commands run from the repo root.

## Setup

1. Create the settings file and fill it in:

   ```bash
   cp .example.env .env
   ```

   `ANTHROPIC_API_KEY` reads documents and answers questions, `FEATHERLESS_API_KEY` is for the law search ([Featherless](https://featherless.ai/) embeddings) and `SITE_PASSWORD` locks the site. `RAG_API_TOKEN` lets the backend search the law: any long random value, such as from `openssl rand -hex 32`. The first two cost money when used.

2. Build and start:

   ```bash
   CODE_VERSION=$(git rev-parse --short HEAD) docker compose -f local/docker-compose.yml --env-file .env up -d --build --wait
   ```

3. Load the law, the first time only:

   ```bash
   docker compose -f local/docker-compose.yml exec rag python -m loader
   ```

The site is at http://127.0.0.1:8080, user name `demo` and your password. Without a password the frontend does not start. The ports are open to this machine only.

Stop with `docker compose -f local/docker-compose.yml down`. The database is kept.

To run the parts outside Docker while developing, see [Development](../README.md#development).
