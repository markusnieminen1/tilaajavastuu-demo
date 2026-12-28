#!/usr/bin/env bash
# Run by cron on the server. Needs .env in this folder and a `docker login` to the registry.
set -euo pipefail

cd "$(dirname "$0")"
docker compose pull --quiet backend rag frontend
# Recreates only the containers whose image changed
docker compose up -d --wait
# Every update leaves the replaced image behind, which would fill the disk
docker image prune --force
