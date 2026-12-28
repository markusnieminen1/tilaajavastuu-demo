"""A Claude and a RAG service that answer what a test tells them to."""

import json

import httpx
from anthropic.types import Message

from app.law_search import LawSearch

ACT = "Tilaajavastuulaki 1233/2006"
ACT_URL = "https://www.finlex.fi/fi/lainsaadanto/2006/1233"


def chunk(number: int, section="5 §", subsection="1 mom.", content=None, **metadata) -> dict:
    return {
        "id": f"00000000-0000-0000-0000-{number:012}",
        "content": content or f"{section} Selvitykset\nLainkohta {number}.",
        "metadata": {
            "source": ACT,
            "section": section,
            "subsection": subsection,
            "title": "Tilaajan selvitysvelvollisuus",
            "source_url": ACT_URL,
        }
        | metadata,
        "score": 0.5,
    }


class Turns(list):
    """A different answer for each search."""

    def __init__(self, *answers):
        super().__init__(answers)


class FakeRag:
    """A list of chunks answers a search, a number is the HTTP status, an error is raised."""

    def __init__(self):
        self.semantic = [chunk(1)]
        self.keyword = [chunk(1), chunk(2, content="7 § Selvitysten ikä\nKolme kuukautta.")]
        self.requests = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        kind = request.url.path.removeprefix("/api/v1/search/")
        self.requests.append((kind, json.loads(request.content)))
        answer = getattr(self, kind)
        if isinstance(answer, Turns):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            return httpx.Response(answer, json={"detail": "down"})
        return httpx.Response(200, json={"results": answer})

    def law_search(self) -> LawSearch:
        transport = httpx.MockTransport(self.handle)
        return LawSearch(httpx.Client(transport=transport, base_url="http://rag"))


def citation(index: int, quote: str) -> dict:
    return {
        "type": "search_result_location",
        "search_result_index": index,
        "cited_text": quote,
        "source": "text the answer must not use",
        "title": "text the answer must not use",
        "start_block_index": 0,
        "end_block_index": 1,
    }


def text(content: str, *citations: dict) -> dict:
    return {"type": "text", "text": content} | ({"citations": list(citations)} if citations else {})


def thinking(signature="signed") -> dict:
    return {"type": "thinking", "thinking": "", "signature": signature}


def search_call(number: int = 1, **inputs) -> dict:
    inputs = inputs or {"query": "selvitysvelvollisuus"}
    return {"type": "tool_use", "id": f"toolu_{number}", "name": "search_law", "input": inputs}


def message(*blocks: dict, stop_reason=None) -> dict:
    calls_tool = any(block["type"] == "tool_use" for block in blocks)
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-6",
        "content": list(blocks),
        "stop_reason": stop_reason or ("tool_use" if calls_tool else "end_turn"),
        "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }


class FakeClaude:
    """Stands in for anthropic.Anthropic. Answers are given in order, the last one for good."""

    def __init__(self):
        self.answers = [message(text("Vastaus."))]
        self.requests = []
        self.messages = self

    def create(self, **request) -> Message:
        self.requests.append(request | {"messages": list(request["messages"])})
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return Message.model_validate(answer)
