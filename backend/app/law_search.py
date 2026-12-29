"""Searches the law through the RAG service, by meaning and by words."""

import logging
import re

import httpx

# Semantic search finds the right section far more often, so keyword hits only add to its results
LIMITS = {"semantic": 5, "keyword": 8}
MAX_CHUNKS = 8
# Set by code, never by the model. The names are those of the loaders in rag/loader/
ALLOWED_SOURCES = ["Tilaajavastuulaki 1233/2006"]
# The longest query the service takes
MAX_QUERY = 1000


class SearchUnavailable(Exception):
    pass


def section_name(text: str | int | None) -> str | None:
    """"5a", "§ 5 a" and "5 a §:n" all mean the section the chunks call "5 a §"."""
    found = re.search(r"(\d+)\s*([a-z](?![a-zåäö]))?", str(text or "").lower())
    if not found:
        return None
    return " ".join(part for part in (*found.groups(), "§") if part)


def merge(rankings: list[list[dict]]) -> list[dict]:
    """The chunks of the first ranking come first; a later one only adds new ones."""
    unique = {}
    for ranking in rankings:
        for chunk in ranking:
            unique.setdefault(chunk["id"], chunk)
    return list(unique.values())[:MAX_CHUNKS]


class LawSearch:
    def __init__(self, client: httpx.Client):
        self.client = client

    def search(self, query: str, section: str | None = None) -> tuple[list[dict], list[str]]:
        """Returns the chunks and the searches that failed. One that works is enough."""
        filters = {"source": ALLOWED_SOURCES}
        if section:
            filters["section"] = section
        body = {"query": query[:MAX_QUERY], "filters": filters}
        rankings, failed = [], []
        for kind, limit in LIMITS.items():
            try:
                rankings.append(self._ask(kind, body | {"limit": limit}))
            except (httpx.HTTPError, ValueError, KeyError) as error:
                logging.getLogger("uvicorn.error").warning("%s search failed: %s", kind, error)
                failed.append(kind)
        if not rankings:
            raise SearchUnavailable
        return merge(rankings), failed

    def _ask(self, kind: str, body: dict) -> list[dict]:
        response = self.client.post(f"/api/v1/search/{kind}", json=body)
        response.raise_for_status()
        return response.json()["results"]
