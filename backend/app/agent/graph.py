"""read -> extract and classify each file -> check.

The edges are fixed, so a model can neither skip the check nor change it.
"""

from collections.abc import Callable
from datetime import date
from hashlib import sha256
from operator import or_
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agent.results import build_result
from app.documents.reading import read_text
from app.documents.schemas import ModelCall, RejectedFile, Upload

NO_TEXT = "Tiedostossa ei ole luettavaa tekstiä, esimerkiksi skannattu kuva."


class State(TypedDict):
    files: dict[str, bytes]
    check_date: date
    texts: dict[str, str]
    certificates: Annotated[dict, or_]
    checks: Annotated[dict, or_]


def build_graph(reader, record: Callable[[str, dict], None]):
    def read(state: State):
        texts = {}
        for name, content in state["files"].items():
            text = read_text(content)
            if text:
                texts[name] = text
            payload = {"file": name, "sha256": sha256(content).hexdigest(), "hasText": bool(text)}
            record("file", payload)
        record("step", {"completedSteps": 1})
        return {"texts": texts}

    def record_call(file: str, role: str, call: ModelCall):
        record("model_call", {"file": file, "role": role} | call.model_dump())

    def extract(task: dict):
        extraction, call = reader.extract(task["text"])
        record_call(task["file"], "extractor", call)
        return {"certificates": {task["file"]: extraction.certificate}}

    def classify(task: dict):
        check, call = reader.classify(task["text"])
        record_call(task["file"], "checker", call)
        return {"checks": {task["file"]: check}}

    def fan_out(state: State):
        tasks = [{"file": name, "text": text} for name, text in state["texts"].items()]
        sends = [Send(node, task) for task in tasks for node in ("extract", "classify")]
        return sends or "check"

    def check(state: State):
        record("step", {"completedSteps": 2})
        uploads = [
            Upload(file=name, check=state["checks"][name], certificate=state["certificates"][name])
            for name in state["texts"]
        ]
        unread = [
            RejectedFile(file=name, reason=NO_TEXT)
            for name in state["files"]
            if name not in state["texts"]
        ]
        result = build_result(uploads, unread, state["check_date"])
        for requirement in result.requirements:
            record("requirement", requirement.model_dump(mode="json", by_alias=True))
        record("finished", result.model_dump(mode="json", by_alias=True))

    graph = StateGraph(State)
    graph.add_node("read", read)
    graph.add_node("extract", extract)
    graph.add_node("classify", classify)
    graph.add_node("check", check)
    graph.add_edge(START, "read")
    graph.add_conditional_edges("read", fan_out, ["extract", "classify", "check"])
    graph.add_edge("extract", "check")
    graph.add_edge("classify", "check")
    graph.add_edge("check", END)
    return graph.compile()
