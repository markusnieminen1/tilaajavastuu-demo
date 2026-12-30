"""read -> extract and verify each file -> check. The checker has already answered at upload.

The edges are fixed, so a model can neither skip the check nor change it.
"""

from collections.abc import Callable
from datetime import date
from hashlib import sha256
from operator import add, or_
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agent.results import build_result
from app.agent.usage import summarize_usage
from app.documents.reading import pages_without_text, read_text
from app.documents.schemas import ModelCall, Upload


class State(TypedDict):
    files: dict[str, bytes]
    check_date: date
    texts: dict[str, str]
    unread_pages: dict[str, list[int]]
    certificates: Annotated[dict, or_]
    second_readings: Annotated[dict, or_]
    calls: Annotated[list[ModelCall], add]
    checks: dict


def record_call(record: Callable[[str, dict], None], file: str, role: str, call: ModelCall):
    record("model_call", {"file": file, "role": role} | call.model_dump())


def build_graph(reader, verifier, record: Callable[[str, dict], None]):
    def read(state: State):
        texts, unread_pages = {}, {}
        for name, content in state["files"].items():
            texts[name] = read_text(content)
            unread_pages[name] = pages_without_text(content)
            payload = {"file": name, "sha256": sha256(content).hexdigest()}
            record("file", payload)
        record("step", {"completedSteps": 1})
        return {"texts": texts, "unread_pages": unread_pages}

    def extract(task: dict):
        extraction, call = reader.extract(task["text"])
        record_call(record, task["file"], "extractor", call)
        return {"certificates": {task["file"]: extraction.certificate}, "calls": [call]}

    def verify(task: dict):
        extraction, call = verifier.extract(task["content"])
        record_call(record, task["file"], "verifier", call)
        return {"second_readings": {task["file"]: extraction}, "calls": [call]}

    def fan_out(state: State):
        texts, files = state["texts"].items(), state["files"].items()
        return [
            *(Send("extract", {"file": name, "text": text}) for name, text in texts),
            *(Send("verify", {"file": name, "content": content}) for name, content in files),
        ]

    def check(state: State):
        record("step", {"completedSteps": 2})
        uploads = [
            Upload(
                file=name,
                check=state["checks"][name],
                certificate=state["certificates"][name],
                pages_without_text=state["unread_pages"][name],
                second_reading=state["second_readings"][name],
            )
            for name in state["files"]
        ]
        result = build_result(uploads, state["check_date"])
        result.usage = summarize_usage(state["calls"])
        for requirement in result.requirements:
            record("requirement", requirement.model_dump(mode="json", by_alias=True))
        record("finished", result.model_dump(mode="json", by_alias=True))

    graph = StateGraph(State)
    graph.add_node("read", read)
    graph.add_node("extract", extract)
    graph.add_node("verify", verify)
    graph.add_node("check", check)
    graph.add_edge(START, "read")
    graph.add_conditional_edges("read", fan_out, ["extract", "verify"])
    graph.add_edge(["extract", "verify"], "check")
    graph.add_edge("check", END)
    return graph.compile()
