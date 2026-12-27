"""Runs the example PDFs through the real model: uv run python -m evals.run [case ...]

Costs money. Each different document is read once, however many cases hold it. A second model
then reads the PDF itself, and the two readings are compared.
"""

import sys
from types import SimpleNamespace

import anthropic
from dotenv import load_dotenv

from app.agent.gate import checks_of, classify_files
from app.agent.graph import build_graph
from app.config import ENV_FILE, anthropic_api_key
from app.documents.reading import read_text
from app.documents.schemas import RejectedFile, RunResult, Upload
from app.llm.claude import ClaudeReader, ClaudeVerifier
from app.rules.check import check_uploads, get_verdict
from app.rules.common import MIN_CONFIDENCE
from app.rules.gate import refused_files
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


def run_case(reader, case: str) -> RunResult | list[RejectedFile]:
    """The result of the run, or the files the upload is refused for."""
    files = {u.file: (OUTPUT_DIR / case / u.file).read_bytes() for u in CASES[case]}
    checks = checks_of(classify_files(reader, files))
    if refused := refused_files(checks):
        return refused
    events = {}
    graph = build_graph(reader, events.__setitem__)
    graph.invoke({"files": files, "checks": checks, "check_date": CHECK_DATE})
    return RunResult.model_validate(events["finished"])


def names(files: list[RejectedFile]) -> list[str]:
    return sorted(file.file for file in files)


def result_mismatches(case: str, actual: RunResult | list[RejectedFile]) -> list[str]:
    """Against what the rules say about the data the PDFs were written from."""
    refused = refused_files({upload.file: upload.check for upload in CASES[case]})
    actual_refused = actual if isinstance(actual, list) else []
    if refused or actual_refused:
        pairs = [("refused files", names(refused), names(actual_refused))]
    else:
        expected = check_uploads(CASES[case], CHECK_DATE)
        pairs = [("verdict", get_verdict(expected.requirements), actual.verdict)]
        pairs += [
            (e.name, e.status, a.status)
            for e, a in zip(expected.requirements, actual.requirements)
        ]
        pairs.append(
            ("rejected files", names(expected.rejected_files), names(actual.rejected_files))
        )
    return [f"{name}: expected {e}, got {a}" for name, e, a in pairs if e != a]


def fields(upload: Upload) -> dict:
    certificate_type = upload.certificate.document_type if upload.certificate else None
    read = {
        "type": upload.check.document_type,
        "issuer": upload.check.issuer,
        # No model states a confidence for this one.
        "certificate": SimpleNamespace(value=certificate_type, confidence=None),
    }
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
        else (name, expected.value, None, None)
        for name, expected in fields(truth).items()
    ]


def is_unsure(confidence: float | None) -> bool:
    return confidence is not None and confidence < MIN_CONFIDENCE


def confidence_report(compared: list[tuple]) -> str:
    stated = [row for row in compared if row[3] is not None]
    right = [confidence for _, e, a, confidence in stated if is_same(e, a)]
    wrong = [confidence for _, e, a, confidence in stated if not is_same(e, a)]
    return (
        f"MIN_CONFIDENCE {MIN_CONFIDENCE}: {len(right)} right values, lowest confidence "
        f"{min(right, default=None)}; {len(wrong)} wrong, highest {max(wrong, default=None)}"
    )


def disagreements(extracted: list[tuple], verified: list[tuple]) -> list[str]:
    """Where the two readings of one document differ, and which of them is wrong."""
    lines = []
    for (name, truth, first, _), (_, _, second, _) in zip(extracted, verified):
        if is_same(first, second):
            continue
        readings = {"extractor": first, "verifier": second}
        wrong = [who for who, value in readings.items() if not is_same(truth, value)]
        lines.append(
            f"{name}: extractor {first!r}, verifier {second!r}, truth {truth!r}"
            f" (differs from truth: {' and '.join(wrong)})"
        )
    return lines


def reading(reader: CachingReader, content, file: str) -> Upload:
    return Upload(
        file=file,
        check=reader.classify(content)[0],
        certificate=reader.extract(content)[0].certificate,
    )


def usage(who: str, calls: list) -> str:
    return (
        f"{who}: {len(calls)} calls, {sum(c.input_tokens for c in calls)} input and "
        f"{sum(c.output_tokens for c in calls)} output tokens"
    )


def documents(cases: list[str]) -> dict[bytes, Upload]:
    """The true data of each different document, by its content."""
    return {
        (OUTPUT_DIR / case / upload.file).read_bytes(): upload
        for case in cases
        for upload in CASES[case]
    }


def main(cases: list[str]) -> None:
    load_dotenv(ENV_FILE)
    client = anthropic.Anthropic(api_key=anthropic_api_key())
    reader = CachingReader(ClaudeReader(client))
    verifier = CachingReader(ClaudeVerifier(client))
    compared, failed = [], 0
    for case in cases:
        result = run_case(reader, case)
        mismatches = result_mismatches(case, result)
        failed += bool(mismatches)
        print(f"{'FAIL' if mismatches else 'ok  '} {case}")
        for mismatch in mismatches:
            print(f"     {mismatch}")
    for content, truth in documents(cases).items():
        rows = compare_fields(truth, reading(reader, read_text(content), truth.file))
        compared += rows
        for name, expected, actual, confidence in rows:
            if not is_same(expected, actual) or is_unsure(confidence):
                print(f"     {truth.file} {name}: {expected!r} read as {actual!r} ({confidence})")
        verified = compare_fields(truth, reading(verifier, content, truth.file))
        for line in disagreements(rows, verified):
            print(f"     DISAGREE {truth.file} {line}")
    print(confidence_report(compared))
    print(usage("extractor and checker", reader.calls()))
    print(usage("verifier", verifier.calls()))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CASES))
