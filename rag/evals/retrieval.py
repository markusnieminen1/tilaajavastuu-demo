"""How well the running RAG service finds the right section: uv run python -m evals.retrieval"""

import os
import sys

import httpx2

from evals.questions import QUESTIONS
from loader import tilaajavastuu

LIMIT = 5
SEARCH_TYPES = ["semantic", "keyword"]


def first_rank(sections: list[str], expected: list[str]) -> int | None:
    """Position, from 1, of the first result from an expected section."""
    return next((rank for rank, section in enumerate(sections, 1) if section in expected), None)


def hit_rate(ranks: list[int | None], within: int) -> float:
    return sum(rank is not None and rank <= within for rank in ranks) / len(ranks)


def mean_reciprocal_rank(ranks: list[int | None]) -> float:
    return sum(1 / rank for rank in ranks if rank) / len(ranks)


def found_sections(client: httpx2.Client, search_type: str, question: str) -> list[str]:
    body = {"query": question, "limit": LIMIT, "filters": {"source": tilaajavastuu.SOURCE}}
    response = client.post(f"/api/v1/search/{search_type}", json=body)
    response.raise_for_status()
    return [result["metadata"]["section"] for result in response.json()["results"]]


def evaluate(client: httpx2.Client, search_type: str) -> list[int | None]:
    return [
        first_rank(found_sections(client, search_type, question), expected)
        for question, expected in QUESTIONS
    ]


def report(ranks_by_type: dict[str, list[int | None]]) -> str:
    out = [" ".join(f"{name:>8}" for name in ranks_by_type) + "  question"]
    for number, (question, _) in enumerate(QUESTIONS):
        row = " ".join(f"{ranks[number] or '-':>8}" for ranks in ranks_by_type.values())
        out.append(f"{row}  {question}")
    for name, ranks in ranks_by_type.items():
        out.append(
            f"\n{name}: hit@1 {hit_rate(ranks, 1):.2f}, hit@{LIMIT} {hit_rate(ranks, LIMIT):.2f},"
            f" MRR {mean_reciprocal_rank(ranks):.2f}"
        )
        out.extend(
            f"  missed: {question} (expected {', '.join(expected)})"
            for (question, expected), rank in zip(QUESTIONS, ranks)
            if rank is None
        )
    return "\n".join(out)


def main(transport=None) -> None:
    url = os.environ.get("RAG_URL") or "http://127.0.0.1:8001"
    try:
        with httpx2.Client(base_url=url, transport=transport, timeout=120) as client:
            ranks_by_type = {name: evaluate(client, name) for name in SEARCH_TYPES}
    except httpx2.HTTPStatusError as error:
        sys.exit(f"Evaluation failed: {error}\n{error.response.text}")
    except httpx2.HTTPError as error:
        sys.exit(f"Evaluation failed: {error.request.url}: {error!r}")
    print(report(ranks_by_type))


if __name__ == "__main__":
    main()
