import secrets

from fastapi import Request

from app.config import api_token

# Only the service's own machine: a wider range would include the web server in front of it.
LOOPBACK = {"127.0.0.1", "::1"}


def is_allowed(request: Request) -> bool:
    if request.client and request.client.host in LOOPBACK:
        return True
    scheme, _, given = request.headers.get("authorization", "").partition(" ")
    token = api_token()
    if not token or scheme.lower() != "bearer":
        return False
    return secrets.compare_digest(given.encode(), token.encode())
