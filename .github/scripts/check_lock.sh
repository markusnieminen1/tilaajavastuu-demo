#!/usr/bin/env bash
# Usage: check_lock.sh <url> <password>
set -euo pipefail

url=$1 password=$2

expect() {
  local expected=$1 path=$2 status
  shift 2
  status=$(curl -s -m 10 -o /dev/null -w '%{http_code}' "$@" "$url$path")
  echo "$path: $status, expected $expected"
  [[ $status == "$expected" ]]
}

for path in / /favicon.svg /api/v1/health; do
  expect 401 "$path"
  expect 401 "$path" -u "demo:wrong"
  expect 200 "$path" -u "demo:$password"
done
