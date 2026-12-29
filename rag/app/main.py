import logging
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer

from app.api.v1.router import router
from app.auth import is_allowed
from app.config import env_file
from app.services.embeddings import EmbeddingError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # At server start, so that importing the app in tests reads no .env.
    if path := env_file():
        load_dotenv(path)
    yield


def answer_embedding_error(request: Request, error: EmbeddingError) -> JSONResponse:
    logger.error("Embedding failed: %s", error)
    return JSONResponse({"detail": "Embeddings are not available"}, status_code=503)


def printable(part) -> str | int:
    return part.encode(errors="replace").decode() if isinstance(part, str) else part


# FastAPI's own answer repeats the input, which fails for NaN and lone surrogates.
def answer_invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    detail = [
        {"loc": [printable(part) for part in item["loc"]], "msg": printable(item["msg"])}
        for item in error.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422)


DESCRIPTION = """
Searches the Finnish Contractor's Liability Act (1233/2006), split into chunks by subsection.

1. Press **Authorize** and paste the `RAG_API_TOKEN`, without the word Bearer.
2. `GET /api/v1/chunks/sources` and `GET /api/v1/chunks/citations` show what can be searched.
3. `POST /api/v1/search/semantic` or `/keyword` searches. The examples there show the filters.

Without the right token the answer is `401`.
"""

# Only gives the docs their Authorize button, the middleware below does the checking.
bearer = Depends(HTTPBearer(auto_error=False))
app = FastAPI(
    title="tilaajavastuu-rag",
    description=DESCRIPTION,
    lifespan=lifespan,
    dependencies=[bearer],
)
app.include_router(router)
app.add_exception_handler(RequestValidationError, answer_invalid_request)
app.add_exception_handler(EmbeddingError, answer_embedding_error)


# Middleware and not a route dependency, so that the API docs are covered too.
@app.middleware("http")
async def require_token(request: Request, call_next):
    if is_allowed(request):
        return await call_next(request)
    return JSONResponse({"detail": "Not authenticated"}, 401, {"WWW-Authenticate": "Bearer"})


if __name__ == "__main__":
    uvicorn.run("app.main:app", port=8001, reload=True)
