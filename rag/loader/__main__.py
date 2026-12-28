"""Puts every source's chunks into the running RAG service: uv run python -m loader [--fetch]"""

import os
import sys

import httpx2

from loader import tilaajavastuu

SOURCES = [tilaajavastuu]
# Posting embeds every chunk, which takes a while.
TIMEOUT = 600


def fetch(source, transport=None) -> None:
    with httpx2.Client(transport=transport, timeout=TIMEOUT) as client:
        # Finlex refuses requests without a User-Agent.
        response = client.get(source.XML_URL, headers={"User-Agent": "statute-loader/1.0"})
        response.raise_for_status()
    source.XML_PATH.write_bytes(response.content)


def load(client: httpx2.Client, source) -> int:
    # Read before deleting, so a broken file leaves the old chunks in place.
    chunks = source.chunks()
    # A search embeds its query, so this fails while the old chunks are still there.
    probe = {"query": source.SOURCE, "limit": 1}
    client.post("/api/v1/search/semantic", json=probe).raise_for_status()
    client.delete("/api/v1/chunks", params={"source": source.SOURCE}).raise_for_status()
    client.post("/api/v1/chunks", json=chunks).raise_for_status()
    return len(chunks)


def main(arguments: list[str], transport=None) -> None:
    url = os.environ.get("RAG_URL") or "http://127.0.0.1:8001"
    try:
        with httpx2.Client(base_url=url, transport=transport, timeout=TIMEOUT) as client:
            for source in SOURCES:
                if "--fetch" in arguments:
                    fetch(source, transport)
                print(f"{source.SOURCE}: {load(client, source)} chunks loaded")
    except httpx2.HTTPStatusError as error:
        sys.exit(f"Loading failed: {error}\n{error.response.text}")
    except httpx2.HTTPError as error:
        sys.exit(f"Loading failed: {error.request.url}: {error!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
