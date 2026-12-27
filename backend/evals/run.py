"""Runs the example PDFs through the real model: uv run python -m evals.run [case ...]

Costs money. Each different document is read once, however many cases hold it.
"""

import sys

import anthropic
from dotenv import load_dotenv

from app.agent.graph import build_graph
from app.config import ENV_FILE, anthropic_api_key
from app.documents.reading import read_text
from app.documents.schemas import RunResult, Upload
from app.llm.claude import ClaudeReader
from app.rules.check import check_uploads, get_verdict
from app.rules.common import MIN_CONFIDENCE
from app.rules.legitimacy import normalize
from examples.cases import CASES, CHECK_DATE
from examples.generate import OUTPUT_DIR


class CachingReader:
    def __init__(self, reader):
        self.reader = reader
        self.extractions, self.checks = {}, {}

    def extract(self, text):
        if text not in self.extractions:
            self.extractions[text] = self.reader.extract(text)
        return self.extractions[text]

    def classify(self, text):
        if text not in self.checks:
            self.checks[text] = self.reader.classify(text)
        return self.checks[text]

    def calls(self) -> list:
        return [call for _, call in [*self.extractions.values(), *self.checks.values()]]


def run_case(reader, case: str) -> RunResult:
    events = {}
    files = {u.file: (OUTPUT_DIR / case / u.file).read_bytes() for u in CASES[case]}
    graph = build_graph(reader, events.__setitem__)
    graph.invoke({"files": files, "check_date": CHECK_DATE})
    return RunResult.model_validate(events["finished"])


def result_mismatches(case: str, actual: RunResult) -> list[str]:
    """Against what the rules say about the data the PDFs were written from."""
    expected = check_uploads(CASES[case], CHECK_DATE)
    pairs = [("verdict", get_verdict(expected.requirements), actual.verdict)]
    pairs += [
        (e.name, e.status, a.status)
        for e, a in zip(expected.requirements, actual.requirements)
    ]
    pairs.append(
        (
            "rejected files",
            sorted(f.file for f in expected.rejected_files),
            sorted(f.file for f in actual.rejected_files),
        )
    )
    return [f"{name}: expected {e}, got {a}" for name, e, a in pairs if e != a]


def fields(upload: Upload) -> dict:
    read = {"type": upload.check.document_type, "issuer": upload.check.issuer}
    if upload.certificate:
        read |= dict(upload.certificate)
    return read


def is_same(expected, actual) -> bool:
    if isinstance(expected, str) and isinstance(actual, str):
        return normalize(expected) == normalize(actual)
    return expected == actual


def compare_fields(truth: Upload, read: Upload) -> list[tuple]:
    """(name, expected, actual, confidence) of every field the PDF was written from."""
    actual = fields(read)
    return [
        (name, expected.value, actual[name].value, actual[name].confidence)
        if name in actual
        else (name, expected.value, None, 0.0)
        for name, expected in fields(truth).items()
    ]


def confidence_report(compared: list[tuple]) -> str:
    right = [confidence for _, e, a, confidence in compared if is_same(e, a)]
    wrong = [confidence for _, e, a, confidence in compared if not is_same(e, a)]
    return (
        f"MIN_CONFIDENCE {MIN_CONFIDENCE}: {len(right)} right values, lowest confidence "
        f"{min(right, default=None)}; {len(wrong)} wrong, highest {max(wrong, default=None)}"
    )


def documents(cases: list[str]) -> dict[str, Upload]:
    """The true data of each different document, by its text."""
    return {
        read_text((OUTPUT_DIR / case / upload.file).read_bytes()): upload
        for case in cases
        for upload in CASES[case]
    }


def main(cases: list[str]) -> None:
    load_dotenv(ENV_FILE)
    reader = CachingReader(ClaudeReader(anthropic.Anthropic(api_key=anthropic_api_key())))
    compared, failed = [], 0
    for case in cases:
        result = run_case(reader, case)
        mismatches = result_mismatches(case, result)
        failed += bool(mismatches)
        print(f"{'FAIL' if mismatches else 'ok  '} {case}")
        for mismatch in mismatches:
            print(f"     {mismatch}")
    for text, truth in documents(cases).items():
        read = Upload(
            file=truth.file,
            check=reader.checks[text][0],
            certificate=reader.extractions[text][0].certificate,
        )
        rows = compare_fields(truth, read)
        compared += rows
        for name, expected, actual, confidence in rows:
            if not is_same(expected, actual) or confidence < MIN_CONFIDENCE:
                print(f"     {truth.file} {name}: {expected!r} read as {actual!r} ({confidence})")
    calls = reader.calls()
    print(confidence_report(compared))
    print(
        f"{len(calls)} calls, {sum(c.input_tokens for c in calls)} input and "
        f"{sum(c.output_tokens for c in calls)} output tokens"
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CASES))
