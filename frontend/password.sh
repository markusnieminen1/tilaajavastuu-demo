#!/bin/sh
# Runs before nginx starts, so the site never opens without a password.
set -eu
: "${SITE_PASSWORD:?is not set}"
hash=$(printf '%s' "$SITE_PASSWORD" | mkpasswd -m sha512 -P 0)
printf 'demo:%s\n' "$hash" > /tmp/htpasswd
