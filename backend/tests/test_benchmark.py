import json
from base64 import b64decode
from threading import Lock

import anthropic
import httpx2
import pytest
from anthropic.types import Message

from app.documents.reading import read_text
from app.documents.schemas import Extracted, ModelCall
from app.llm.claude import CHECK_PROMPT
from app.llm.setups import Setup
from app.rules.common import MIN_CONFIDENCE
from conftest import example_files
from evals import benchmark
from evals.benchmark import (
    ANSWERED,
    CONFIDENTLY_WRONG,
    FAILED,
    NOT_RUN,
    RIGHT,
    UNAVAILABLE,
    UNSURE,
    WRONG,
    Budget,
    Row,
)
from evals.chat import QUESTIONS
from examples.cases import CASES, tax
from fakes import FakeClaude, FakeRag, message, search_call, text

HAIKU_LOW = Setup("claude-haiku-5-5", "low")
SONNET = Setup("claude-sonnet-5-6", "medium")
DOCUMENTS = 25
# 1000 tokens in and 100 out
HAIKU_CALL, SONNET_CALL = 0.00015, 0.003
REQUEST = httpx2.Request("POST", "http://claude")


def api_error(kind, status):
    return kind("no", response=httpx2.Response(status, request=REQUEST), body=None)


RATE_LIMIT = api_error(anthropic.RateLimitError, 429)
NOT_FOUND = api_error(anthropic.NotFoundError, 404)


class FakeReaders:
    """Stands in for anthropic.Anthropic, and answers with the true data of each document."""

    def __init__(self):
        self.uploads = {
            read_text(content): truth
            for content, (_, truth) in benchmark.different_documents().items()
        }
        self.requests = []
        # Raised or answered before the true data, one for each call
        self.first = []
        self.model = None
        self.messages = self
        self.lock = Lock()

    def create(self, **request):
        self.requests.append(request)
        source = request["messages"][0]["content"][0]["source"]
        is_pdf = source["type"] == "base64"
        content = read_text(b64decode(source["data"])) if is_pdf else source["data"]
        with self.lock:
            answer = self.first.pop(0) if self.first else self.true_answer(request, content)
        if isinstance(answer, Exception):
            raise answer
        given = message(text(answer)) | {"model": self.model or request["model"]}
        return Message.model_validate(given)

    def true_answer(self, request, content):
        upload = self.uploads[content]
        if request["system"] == CHECK_PROMPT:
            return upload.check.model_dump_json()
        certificate = upload.certificate and upload.certificate.model_dump(mode="json")
        return json.dumps({"certificate": certificate})

    def setups(self):
        return {(r["model"], r["output_config"]["effort"]) for r in self.requests}


@pytest.fixture
def claude():
    return FakeReaders()


@pytest.fixture
def waits(monkeypatch):
    waited = []
    monkeypatch.setattr(benchmark.time, "sleep", waited.append)
    return waited


@pytest.fixture
def run_main(monkeypatch, capsys):
    """Runs the benchmark without a key, and returns its exit code and what it printed."""

    def run_with(client, *arguments, rag=None):
        monkeypatch.setattr(benchmark, "load_env", lambda: None)
        monkeypatch.setattr(benchmark.anthropic, "Anthropic", lambda **options: client)
        monkeypatch.setattr(benchmark, "get_law_search", (rag or FakeRag()).law_search)
        with pytest.raises(SystemExit) as exit:
            benchmark.main(list(arguments))
        return exit.value.code, capsys.readouterr().out

    return run_with


def model_call(cost=0.1) -> ModelCall:
    return ModelCall(
        output={}, model="m", prompt_version="1", input_tokens=1, output_tokens=1, cost_usd=cost
    )


def row(status=ANSWERED, role="extractor", **values) -> Row:
    return Row(role, HAIKU_LOW, 1, "a.pdf", "a_case", status, **values)


def test_each_different_document_is_found_once():
    found = benchmark.different_documents()

    everything = {content for case in CASES for content in example_files(case).values()}
    assert set(found) == everything
    assert len(found) == DOCUMENTS
    assert ("kaikki_kunnossa", tax()) in found.values()


@pytest.mark.parametrize(
    ("actual", "confidence", "judged"),
    [
        (1, MIN_CONFIDENCE, RIGHT),
        (1, None, RIGHT),
        (1, MIN_CONFIDENCE - 0.01, UNSURE),
        (2, MIN_CONFIDENCE, CONFIDENTLY_WRONG),
        (2, MIN_CONFIDENCE - 0.01, WRONG),
        (None, None, WRONG),
    ],
)
def test_a_field_is_judged_by_its_value_and_confidence(actual, confidence, judged):
    assert benchmark.judge_field(("field", 1, actual, confidence)) == judged


def test_only_the_fields_of_the_role_are_scored():
    names = {
        role: [read[0] for read in benchmark.role_fields(role, tax(), tax())]
        for role in ("checker", "extractor", "verifier")
    }

    assert names["checker"] == ["type", "issuer"]
    assert names["extractor"] == names["verifier"] == ["certificate", *dict(tax().certificate)]


@pytest.mark.parametrize("role", ["checker", "extractor", "verifier"])
def test_every_role_reads_each_document_once_with_its_own_setup(claude, run_main, role):
    code, output = run_main(claude, "--role", role, "--setups", "haiku-5-5:low")

    assert code == 0
    assert len(claude.requests) == DOCUMENTS
    assert claude.setups() == {("claude-haiku-5-5", "low")}
    assert {r["system"] == CHECK_PROMPT for r in claude.requests} == {role == "checker"}
    sources = {r["messages"][0]["content"][0]["source"]["type"] for r in claude.requests}
    assert sources == {"base64" if role == "verifier" else "text"}
    assert "0 wrong (0 of them confidently), 0 failed calls" in output
    assert "INCOMPLETE" not in output


def test_setups_are_reported_apart_and_repeats_together(claude, run_main):
    _, output = run_main(
        claude,
        *("--role", "checker", "--setups", "haiku-5-5:low", "sonnet-5-6:medium", "--repeat", "2"),
    )

    assert len(claude.requests) == 4 * DOCUMENTS
    assert output.count("100 fields right") == 2
    assert f"cost {50 * HAIKU_CALL:.4f} $, each {HAIKU_CALL:.6f} $" in output
    assert f"cost {50 * SONNET_CALL:.4f} $, each {SONNET_CALL:.6f} $" in output


def test_wrong_and_unsure_fields_are_printed(claude, run_main):
    document = read_text(example_files("kaikki_kunnossa")["verotodistus.pdf"])
    unsure = Extracted(value=False, confidence=0.5)
    claude.uploads[document] = tax(tax_debt=500, returns_missing=unsure)

    code, output = run_main(claude, "--role", "extractor", "--setups", "haiku-5-5:low")

    where = "verotodistus.pdf (kaikki_kunnossa)"
    assert code == 0
    assert (
        f"CONFIDENTLY WRONG {where} tax_debt: expected 0, read 500, confidence 1.0" in output
    )
    assert (
        f"UNSURE {where} returns_missing: expected False, read False, confidence 0.5" in output
    )
    assert "(1 of them unsure), 1 wrong (1 of them confidently)" in output


def test_a_call_without_a_usable_answer_is_counted_and_paid_for(claude, run_main):
    claude.first = ["{}"]

    code, output = run_main(claude, "--role", "checker", "--setups", "haiku-5-5:low")

    assert code == 0
    assert "FAILED" in output and "the answer does not fit the schema" in output
    assert "48 fields right" in output and "1 failed calls" in output
    assert f"Spent {DOCUMENTS * HAIKU_CALL:.4f} $" in output


@pytest.mark.parametrize("error", [RATE_LIMIT, anthropic.APIConnectionError(request=REQUEST)])
def test_a_passing_api_error_is_tried_again_and_not_held_against_the_model(
    claude, run_main, waits, error
):
    claude.first = [error]

    code, output = run_main(claude, "--role", "checker", "--setups", "haiku-5-5:low")

    assert code == 0
    assert waits == [benchmark.RETRY_WAITS[0]]
    assert "50 fields right" in output and "0 failed calls" in output


def test_an_api_that_stays_down_makes_the_setup_incomplete(claude, run_main, waits):
    claude.first = [NOT_FOUND] * DOCUMENTS

    code, output = run_main(claude, "--role", "checker", "--setups", "haiku-5-5:low")

    assert code == 1
    assert waits == []
    assert output.count("  UNAVAILABLE ") == DOCUMENTS
    assert f"INCOMPLETE, do not compare: 0 of {DOCUMENTS} measured" in output


def test_retries_end(waits):
    def ask(pay):
        raise RATE_LIMIT

    assert benchmark.measure(ask, Budget(1))["status"] == UNAVAILABLE
    assert waits == list(benchmark.RETRY_WAITS)


def test_waiting_is_not_part_of_the_time(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(benchmark.time, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(
        benchmark.time, "sleep", lambda wait: clock.__setitem__(0, clock[0] + wait)
    )
    errors = [RATE_LIMIT]

    def ask(pay):
        clock[0] += 2
        if errors:
            raise errors.pop()
        return {}

    assert benchmark.measure(ask, Budget(1))["seconds"] == 2


def test_no_call_starts_once_the_limit_is_reached():
    budget, asked = Budget(0.2), []

    def ask(pay):
        asked.append(1)
        pay(model_call(0.1))
        return {}

    statuses = [benchmark.measure(ask, budget)["status"] for _ in range(4)]

    assert statuses == [ANSWERED, ANSWERED, NOT_RUN, NOT_RUN]
    assert len(asked) == 2


def test_an_unknown_price_stops_too():
    budget = Budget(1)

    budget.pay(None)
    budget.pay(0.1)

    assert budget.spent is None
    assert not budget.is_left()


def test_setups_that_were_not_finished_are_marked_and_listed(claude, run_main, monkeypatch):
    monkeypatch.setattr(benchmark, "WORKERS", 1)

    code, output = run_main(
        claude,
        *("--role", "checker", "--setups", "haiku-5-5:low", "sonnet-5-6:medium"),
        *("--max-cost", str(DOCUMENTS * HAIKU_CALL + 1.5 * SONNET_CALL)),
    )

    assert code == 1
    assert len(claude.requests) == DOCUMENTS + 2
    assert output.count("  NOT RUN ") == DOCUMENTS - 2
    assert output.count("INCOMPLETE") == 1
    assert f"sonnet-5-6:medium  INCOMPLETE, do not compare: 2 of {DOCUMENTS} measured" in output


def test_a_model_with_an_unknown_price_stops_the_run(claude, run_main, monkeypatch):
    monkeypatch.setattr(benchmark, "WORKERS", 1)
    claude.model = "claude-next"

    code, output = run_main(claude, "--role", "checker", "--setups", "haiku-5-5:low")

    assert code == 1
    assert len(claude.requests) == 1
    assert "Spent unknown" in output


def test_times_are_the_median_and_the_slowest():
    rows = [row(seconds=seconds, calls=[model_call()]) for seconds in (1, 9, 2)]

    assert "  time median 2.0 s, slowest 9.0 s" in benchmark.summary(rows)


def test_raw_rows_are_saved(claude, run_main, tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "WORKERS", 1)
    output = tmp_path / "rows.json"
    claude.first = ["{}"]

    run_main(
        claude, "--role", "extractor", "--setups", "haiku-5-5:low", "--output", str(output)
    )

    rows = json.loads(output.read_text())
    assert len(rows) == DOCUMENTS
    failed = rows[0]
    assert [r["status"] for r in rows] == [FAILED] + [ANSWERED] * (DOCUMENTS - 1)
    assert failed["cost_usd"] == pytest.approx(HAIKU_CALL)
    [saved] = [r for r in rows if (r["name"], r["case"]) == ("lasku.pdf", "vaara_tiedosto")]
    assert saved["setup"] == {"model": "claude-haiku-5-5", "effort": "low"}
    assert saved["fields"] == [["certificate", None, None, None]]
    assert all(r["calls"][0]["input_tokens"] == 1000 for r in rows)


def test_a_file_of_paid_rows_is_not_overwritten(tmp_path, capsys):
    output = tmp_path / "rows.json"
    output.write_text("[]")

    with pytest.raises(SystemExit):
        benchmark.parse_arguments(
            ["--role", "chat", "--setups", "haiku-5-5:low", "--output", str(output)]
        )
    assert "already exists" in capsys.readouterr().err


def test_arguments():
    options = benchmark.parse_arguments(
        ["--role", "chat", "--setups", "haiku-5-5:low", "claude-sonnet-5-6:medium"]
    )

    assert options.setups == [HAIKU_LOW, SONNET]
    assert (options.role, options.repeat, options.max_cost) == ("chat", 1, 1.0)


@pytest.mark.parametrize(
    "wrong",
    [
        ["--role", "judge", "--setups", "haiku-5-5:low"],
        ["--role", "chat"],
        ["--role", "chat", "--setups", "haiku-5-5"],
        ["--role", "chat", "--setups", "haiku-5-5:huge"],
        ["--role", "chat", "--setups", "haiku-9:low"],
        ["--role", "chat", "--setups", "haiku-5-5:low", "--repeat", "0"],
    ],
)
def test_wrong_arguments_are_refused(wrong):
    with pytest.raises(SystemExit):
        benchmark.parse_arguments(wrong)


@pytest.fixture
def chat_claude():
    return FakeClaude()


CHAT = ("--role", "chat", "--setups", "sonnet-5-6:medium")


def test_chat_asks_every_question_and_judges_the_answers(chat_claude, run_main):
    code, output = run_main(chat_claude, *CHAT)

    needs_source = sum(bool(question.expected) for question in QUESTIONS)
    passed = len(QUESTIONS) - needs_source
    assert code == 0
    assert len(chat_claude.requests) == len(QUESTIONS)
    assert f"{passed} answers passed, {needs_source} did not, 0 failed calls" in output
    assert "FAIL does not cite 7 §" in output
    assert output.count("\nVastaus.\n") == len(QUESTIONS)
    assert f"cost {len(QUESTIONS) * SONNET_CALL:.4f} $" in output
    assert "first text median" in output


def test_chat_uses_its_setup_and_gives_the_earlier_answers(chat_claude, run_main):
    run_main(chat_claude, "--role", "chat", "--setups", "haiku-5-5:low", "--repeat", "2")

    assert {r["model"] for r in chat_claude.requests} == {"claude-haiku-5-5"}
    assert {r["output_config"]["effort"] for r in chat_claude.requests} == {"low"}
    contexts = [r["messages"][0]["content"][0]["text"] for r in chat_claude.requests]
    has_earlier = [QUESTIONS[0].text in context for context in contexts[: len(QUESTIONS)]]
    assert has_earlier == [False, True, True, True] + [False] * (len(QUESTIONS) - 4)
    # A repeat starts again without answers
    assert contexts[len(QUESTIONS)] == contexts[0]


def test_chat_is_asked_about_a_run_that_was_read_right():
    result = benchmark.true_result("kaikki_kunnossa")

    assert result["verdict"] == "passed"
    labels = [check["label"] for check in result["requirements"][0]["checks"]]
    assert "Kaksi mallia luki samat tiedot" in labels


def test_first_text_is_the_first_of_the_answer_and_not_of_a_search(monkeypatch):
    clock = [0]
    monkeypatch.setattr(benchmark.time, "perf_counter", lambda: clock[0])

    def stream(*_):
        for event in ("text", "search", "text", "text", "answer"):
            clock[0] += 1
            yield event, {}

    monkeypatch.setattr(benchmark, "stream_answer", stream)

    _, first_text = benchmark.timed_answer(None, None, {}, "", "?", lambda call: None)

    assert first_text == 3


def test_a_cut_off_chat_answer_is_a_failed_call_that_costs(chat_claude, run_main):
    chat_claude.answers = [message(text("Puoli"), stop_reason="max_tokens"), *chat_claude.answers]

    code, output = run_main(chat_claude, *CHAT)

    assert code == 0
    assert "FAILED age" in output and "1 failed calls" in output
    assert f"Spent {len(QUESTIONS) * SONNET_CALL:.4f} $" in output


def test_chat_stops_at_the_limit(chat_claude, run_main):
    code, output = run_main(chat_claude, *CHAT, "--max-cost", str(1.5 * SONNET_CALL))

    assert code == 1
    assert len(chat_claude.requests) == 2
    assert output.count("  NOT RUN ") == len(QUESTIONS) - 2
    assert f"INCOMPLETE, do not compare: 2 of {len(QUESTIONS)} measured" in output


@pytest.mark.parametrize("semantic", [503, []])
def test_chat_asks_nothing_when_half_of_the_search_is_down(chat_claude, run_main, semantic):
    rag = FakeRag()
    rag.semantic, rag.keyword = semantic, 503

    code, _ = run_main(chat_claude, *CHAT, rag=rag)

    assert "search does not work" in code
    assert chat_claude.requests == []


def test_a_search_that_fails_is_not_held_against_the_model(chat_claude):
    chat_claude.answers = [message(search_call())]
    rag, budget = FakeRag(), Budget(1)
    rag.semantic = 503
    chat = benchmark.ClaudeChat(chat_claude)

    found = benchmark.measure(
        lambda pay: benchmark.timed_answer(chat, rag.law_search(), {}, "", "?", pay), budget
    )

    assert found["status"] == UNAVAILABLE
    assert budget.spent == pytest.approx(SONNET_CALL)
