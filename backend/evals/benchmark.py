"""Compares models in one role: uv run python -m evals.benchmark --role chat --setups haiku-5-5:low

Costs money. The documents are the example PDFs, and the questions are those of evals.chat.
"""

import argparse
import json
import sys
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path
from statistics import median
from threading import Lock

import anthropic
from pydantic import BaseModel

from app.agent.chat import stream_answer
from app.agent.chat_context import context_text
from app.agent.results import build_result
from app.agent.usage import add_up
from app.api.dependencies import get_law_search
from app.config import anthropic_api_key, load_env
from app.documents.reading import page_texts, read_text
from app.documents.schemas import Answer, Extraction, ModelCall, Upload
from app.law_search import SearchUnavailable
from app.llm.chat import ClaudeChat
from app.llm.claude import ClaudeReader, ClaudeVerifier, ModelDidNotAnswer
from app.llm.pricing import PRICES
from app.llm.setups import Setup
from app.rules.second_reading import is_same
from evals.chat import (
    EXAMPLE_PDFS,
    QUESTIONS,
    Question,
    document_chunks,
    dollars,
    failures,
    law_chunks,
    print_answer,
)
from evals.run import compare_fields, documents as documents_of, is_unsure
from examples.cases import CASES, CHECK_DATE

ROLES = ("checker", "extractor", "verifier", "chat")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
CHECKER_FIELDS = {"type", "issuer"}
CHAT_CASE = EXAMPLE_PDFS.name
WORKERS = 4
RETRY_WAITS = (5, 20, 60)
# Asking again does not help: a bad request, key, permission or model name
HOPELESS = {400, 401, 403, 404}

ANSWERED = "answered"
# The model was asked and gave no usable answer
FAILED = "failed"
# The API or the law search failed, which says nothing about the model
UNAVAILABLE = "unavailable"
NOT_RUN = "not run"

RIGHT = "right"
# Right, but the confidence is too low for the rules to use the value
UNSURE = "unsure"
WRONG = "wrong"
CONFIDENTLY_WRONG = "confidently wrong"


@dataclass
class Row:
    """One document read, or one question answered."""

    role: str
    setup: Setup
    repeat: int
    name: str
    case: str
    status: str
    error: str | None = None
    seconds: float | None = None
    first_text_seconds: float | None = None
    calls: list[ModelCall] = field(default_factory=list)
    # (name, expected, read, confidence)
    fields: list[tuple] = field(default_factory=list)
    answer: dict | None = None
    failures: list[str] = field(default_factory=list)


class Budget:
    def __init__(self, limit: float):
        self.limit = limit
        self.spent: float | None = 0.0
        self.lock = Lock()

    def pay(self, cost: float | None) -> None:
        with self.lock:
            # One unknown price makes the sum unknown, never smaller
            self.spent = None if None in (self.spent, cost) else self.spent + cost

    def is_left(self) -> bool:
        with self.lock:
            return self.spent is not None and self.spent < self.limit


Pay = Callable[[ModelCall], None]
Ask = Callable[[Pay], dict]


def attempt(ask: Ask, budget: Budget) -> dict:
    calls = []

    def pay(call: ModelCall) -> None:
        calls.append(call)
        budget.pay(call.cost_usd)

    start = time.perf_counter()
    try:
        found = {"status": ANSWERED} | ask(pay)
    except ModelDidNotAnswer as error:
        if error.call:
            pay(error.call)
        found = {"status": FAILED, "error": str(error)}
    return found | {"calls": calls, "seconds": time.perf_counter() - start}


def can_retry(error: Exception) -> bool:
    is_api_error = isinstance(error, anthropic.APIError)
    return is_api_error and getattr(error, "status_code", None) not in HOPELESS


def measure(ask: Ask, budget: Budget) -> dict:
    """Retries here and not in the SDK, so that only the try that worked is timed."""
    for wait in (*RETRY_WAITS, None):
        if not budget.is_left():
            return {"status": NOT_RUN}
        try:
            return attempt(ask, budget)
        except (anthropic.APIError, SearchUnavailable) as error:
            if wait is None or not can_retry(error):
                return {"status": UNAVAILABLE, "error": repr(error)}
        time.sleep(wait)


def different_documents() -> dict[bytes, tuple[str, Upload]]:
    """The first case and the true data of each different PDF, by its content."""
    found = {}
    for case in CASES:
        for content, truth in documents_of([case]).items():
            found.setdefault(content, (case, truth))
    return found


def read_as(client, role: str, setup: Setup, truth: Upload, content) -> tuple[Upload, ModelCall]:
    """The true upload, with what the role reads replaced by what the model read."""
    if role == "checker":
        check, call = ClaudeReader(client, checker=setup).classify(content)
        return truth.model_copy(update={"check": check}), call
    if role == "extractor":
        extraction, call = ClaudeReader(client, extractor=setup).extract(content)
    else:
        extraction, call = ClaudeVerifier(client, setup).extract(content)
    return truth.model_copy(update={"certificate": extraction.certificate}), call


def role_fields(role: str, truth: Upload, read: Upload) -> list[tuple]:
    rows = compare_fields(truth, read)
    return [row for row in rows if (row[0] in CHECKER_FIELDS) == (role == "checker")]


def read_document(client, role: str, setup: Setup, truth: Upload, content, pay: Pay) -> dict:
    read, call = read_as(client, role, setup, truth, content)
    pay(call)
    return {"fields": role_fields(role, truth, read)}


def benchmark_documents(
    client, role: str, setup: Setup, repeats: int, budget: Budget
) -> list[Row]:
    def run(task: tuple) -> Row:
        repeat, content, (case, truth) = task
        material = content if role == "verifier" else read_text(content)
        ask = partial(read_document, client, role, setup, truth, material)
        return Row(role, setup, repeat, truth.file, case, **measure(ask, budget))

    tasks = [
        (repeat, content, found)
        for repeat in range(1, repeats + 1)
        for content, found in different_documents().items()
    ]
    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(run, tasks))


def true_result(case: str) -> dict:
    """What the app would save if both readers read every document right."""
    uploads = [
        upload.model_copy(
            update={"second_reading": Extraction(certificate=upload.certificate)}
        )
        for upload in CASES[case]
    ]
    return build_result(uploads, CHECK_DATE).model_dump(mode="json", by_alias=True)


def timed_answer(
    chat, law_search, documents: dict[str, list[str]], context: str, question: str, pay: Pay
) -> tuple[Answer, float | None]:
    """The answer, and the seconds to the first text that is part of it."""

    def record(kind: str, payload: dict) -> None:
        if kind == "model_call":
            pay(ModelCall.model_validate(payload))
        # Half of the search is missing, which would count against the model
        elif kind == "search" and payload["failed"]:
            raise SearchUnavailable

    start, first_text = time.perf_counter(), None
    for kind, data in stream_answer(chat, law_search, documents, record, context, question):
        if kind == "search":
            first_text = None
        elif kind == "text" and first_text is None:
            first_text = time.perf_counter() - start
    return data, first_text


def answer_question(
    chat,
    law_search,
    documents: dict[str, list[str]],
    chunks: list[dict],
    context: str,
    question: Question,
    pay: Pay,
) -> dict:
    answer, first_text = timed_answer(
        chat, law_search, documents, context, question.text, pay
    )
    data = answer.model_dump(mode="json", by_alias=True)
    return {
        "answer": data,
        "first_text_seconds": first_text,
        "failures": failures(question, data, chunks),
    }


def benchmark_chat(client, law_search, setup: Setup, repeats: int, budget: Budget) -> list[Row]:
    chat, result = ClaudeChat(client, setup), true_result(CHAT_CASE)
    chunks = law_chunks() + document_chunks()
    documents = {pdf.name: page_texts(pdf.read_bytes()) for pdf in EXAMPLE_PDFS.glob("*.pdf")}
    rows = []
    for repeat in range(1, repeats + 1):
        earlier = []
        for question in QUESTIONS:
            context = context_text(result, list(documents), earlier)
            ask = partial(
                answer_question, chat, law_search, documents, chunks, context, question
            )
            row = Row("chat", setup, repeat, question.name, CHAT_CASE, **measure(ask, budget))
            if row.answer:
                earlier.append(row.answer)
            rows.append(row)
    return rows


def setup_name(setup: Setup) -> str:
    return f"{setup.model.removeprefix('claude-')}:{setup.effort}"


def is_measured(row: Row) -> bool:
    return row.status in (ANSWERED, FAILED)


def row_cost(row: Row) -> float | None:
    return add_up(row.calls).cost_usd


def judge_field(read: tuple) -> str:
    _, expected, actual, confidence = read
    if is_same(expected, actual):
        return UNSURE if is_unsure(confidence) else RIGHT
    # A field that is missing altogether has no confidence
    return WRONG if confidence is None or is_unsure(confidence) else CONFIDENTLY_WRONG


def document_scores(rows: list[Row]) -> str:
    found = Counter(judge_field(read) for row in rows for read in row.fields)
    return (
        f"{found[RIGHT] + found[UNSURE]} fields right ({found[UNSURE]} of them unsure), "
        f"{found[WRONG] + found[CONFIDENTLY_WRONG]} wrong "
        f"({found[CONFIDENTLY_WRONG]} of them confidently)"
    )


def chat_scores(rows: list[Row]) -> str:
    answered = [row for row in rows if row.status == ANSWERED]
    passed = sum(not row.failures for row in answered)
    return f"{passed} answers passed, {len(answered) - passed} did not"


def times(label: str, seconds: list[float]) -> str:
    if not seconds:
        return f"{label} unknown"
    return f"{label} median {median(seconds):.1f} s, slowest {max(seconds):.1f} s"


def summary(rows: list[Row]) -> list[str]:
    measured = [row for row in rows if is_measured(row)]
    total = add_up([call for row in measured for call in row.calls]).cost_usd
    each = total / len(measured) if measured and total is not None else None
    is_chat = rows[0].role == "chat"
    lines = [setup_name(rows[0].setup)]
    if len(measured) < len(rows):
        lines[0] += f"  INCOMPLETE, do not compare: {len(measured)} of {len(rows)} measured"
    lines += [
        f"  {chat_scores(rows) if is_chat else document_scores(rows)}, "
        f"{sum(row.status == FAILED for row in rows)} failed calls",
        f"  cost {dollars(total)}, each "
        + ("unknown" if each is None else f"{each:.6f} $"),
        f"  {times('time', [row.seconds for row in measured])}",
    ]
    if is_chat:
        first = [row.first_text_seconds for row in rows if row.first_text_seconds is not None]
        lines.append(f"  {times('first text', first)}")
    return lines


def print_fields(row: Row) -> None:
    for read in row.fields:
        name, expected, actual, confidence = read
        if (judged := judge_field(read)) != RIGHT:
            print(
                f"  {judged.upper()} {row.name} ({row.case}) {name}: "
                f"expected {expected}, read {actual}, confidence {confidence}"
            )


def print_row(row: Row) -> None:
    if row.role == "chat":
        first = "no" if row.first_text_seconds is None else f"{row.first_text_seconds:.1f} s to"
        timing = "" if row.seconds is None else f" ({row.seconds:.1f} s, {first} first text)"
        print(f"\n--- {row.name}, repeat {row.repeat}{timing}")
    if row.status != ANSWERED:
        reason = f": {row.error}" if row.error else ""
        print(f"  {row.status.upper()} {row.name} ({row.case}), repeat {row.repeat}{reason}")
    if row.answer:
        print_answer(row.answer)
    for failure in row.failures:
        print(f"  FAIL {failure}")
    print_fields(row)


def to_json(value):
    return value.model_dump(mode="json") if isinstance(value, BaseModel) else str(value)


def save(path: Path, rows: list[Row]) -> None:
    data = [asdict(row) | {"cost_usd": row_cost(row)} for row in rows]
    path.write_text(json.dumps(data, default=to_json, ensure_ascii=False, indent=1))


def parse_setup(text: str) -> Setup:
    name, _, effort = text.partition(":")
    model = f"claude-{name.removeprefix('claude-')}"
    if model not in PRICES:
        raise argparse.ArgumentTypeError(f"{model} has no price in app/llm/pricing.py")
    if effort not in EFFORTS:
        raise argparse.ArgumentTypeError(f"{text} needs an effort, such as {name}:low")
    return Setup(model, effort)


def positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("has to be at least 1")
    return number


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="evals.benchmark", description=__doc__)
    parser.add_argument("--role", required=True, choices=ROLES)
    parser.add_argument(
        "--setups", required=True, nargs="+", type=parse_setup, metavar="MODEL:EFFORT"
    )
    parser.add_argument("--repeat", type=positive, default=1, help="rounds for each setup")
    parser.add_argument(
        "--max-cost", type=float, default=1.0, help="start no new call at this many $"
    )
    parser.add_argument("--output", type=Path, help="a new JSON file for the raw rows")
    options = parser.parse_args(arguments)
    # Overwriting would lose rows that were paid for
    if options.output and options.output.exists():
        parser.error(f"{options.output} already exists")
    return options


def check_law_search() -> None:
    """Before anything is paid for."""
    try:
        _, failed = get_law_search().search("selvitykset")
    except SearchUnavailable:
        failed = ["law"]
    if failed:
        sys.exit(f"The {' and '.join(failed)} search does not work")


def main(arguments: list[str]) -> None:
    options = parse_arguments(arguments)
    load_env()
    client = anthropic.Anthropic(api_key=anthropic_api_key(), max_retries=0)
    if options.role == "chat":
        check_law_search()
        run = partial(benchmark_chat, client, get_law_search())
    else:
        run = partial(benchmark_documents, client, options.role)
    if options.output:
        save(options.output, [])

    budget, results = Budget(options.max_cost), []
    for setup in options.setups:
        print(f"\n=== {options.role} {setup_name(setup)}")
        results.append(run(setup, options.repeat, budget))
        if options.output:
            save(options.output, [row for rows in results for row in rows])
        for row in results[-1]:
            print_row(row)

    print(f"\n=== Summary: {options.role}")
    for rows in results:
        print("\n".join(summary(rows)))
    print(f"Spent {dollars(budget.spent)} of {options.max_cost} $")
    sys.exit(0 if all(is_measured(row) for rows in results for row in rows) else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
