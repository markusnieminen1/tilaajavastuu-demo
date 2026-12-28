#!/usr/bin/env bash
# Usage: scopes.sh <event> <base branch> <base commit>
# On a push the base commit is the one the branch pointed to before.
set -euo pipefail

event=$1 base_branch=$2 base_commit=$3
full=false backend=false frontend=false rag=false

if [[ $event == push || $base_branch == main ]]; then full=true; fi

# A push may have no earlier commit to compare with, as after a force push.
if [[ $base_branch == main ]] || ! git rev-parse -q --verify "$base_commit^{commit}" >/dev/null; then
  backend=true frontend=true rag=true
else
  # Without --no-renames a file moved out of a folder would not count as a change there.
  changed=$(git diff --no-renames --name-only "$base_commit...HEAD")
  if grep -qE '^(backend|\.github)/' <<<"$changed"; then backend=true; fi
  if grep -qE '^(frontend|\.github)/' <<<"$changed"; then frontend=true; fi
  if grep -qE '^(rag|\.github)/' <<<"$changed"; then rag=true; fi
fi

printf 'full=%s\nbackend=%s\nfrontend=%s\nrag=%s\n' "$full" "$backend" "$frontend" "$rag"
