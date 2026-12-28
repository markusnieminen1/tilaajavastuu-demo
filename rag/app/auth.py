import secrets

from fastapi import Request

from app.config import api_token

# Only the service's own machine: a wider range would include the web server in front of it.
LOOPBACK = {"127.0.0.1", "::1"}
# A browser can't send a token when it opens a page. The web server asks for the site password.
DOCS = {"/docs", "/openapi.json"}


def is_allowed(request: Request) -> bool:
    path = request.scope["path"].removeprefix(request.scope.get("root_path", ""))
    if path in DOCS:
        return True
    if request.client and request.client.host in LOOPBACK:
        return True
    scheme, _, given = request.headers.get("authorization", "").partition(" ")
    token = api_token()
    if not token or scheme.lower() != "bearer":
        return False
    return secrets.compare_digest(given.encode(), token.encode())
