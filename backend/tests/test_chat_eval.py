import json

import httpx
import pytest

from app.api.questions import MAX_LENGTH, MAX_QUESTIONS
from evals import chat
from fakes import sse

QUOTE = "Tämän lain nojalla esitetyt tiedot"
AGE = chat.Question("age", "Kuinka vanha?", ("7 §",))
REPRESENTATION = chat.Question(
    "representation", "Kuka?", ("sivu 2",), source=chat.EXTRACT, names=("Maija", "Kalle")
)
UNANSWERABLE = chat.Question("recipe", "Resepti?", unanswerable=True)


@pytest.fixture(scope="module")
def chunks():
    return chat.law_chunks() + chat.document_chunks()


def source(section="7 § 1 mom.", quote=QUOTE, number=1, source=chat.ACT) -> dict:
    return {"number": number, "source": source, "section": section, "quote": quote}


def page(section="sivu 2", quote="kumpikin yksin.", source=chat.EXTRACT) -> dict:
    return {"number": 1, "source": source, "section": section, "quote": quote}


def answer(text="Vastaus.", *sources) -> dict:
    return {"parts": [{"text": text, "sources": []}], "sources": list(sources)}


def test_questions_fit_the_limits_of_a_run():
    names = [question.name for question in chat.QUESTIONS]

    assert len(set(names)) == len(names) <= MAX_QUESTIONS
    assert all(len(question.text) <= MAX_LENGTH for question in chat.QUESTIONS)


def test_every_expected_section_and_name_is_in_its_source(chunks):
    for question in chat.QUESTIONS:
        for expected in question.expected:
            found = [
                chunk["content"]
                for chunk in chunks
                if chunk["metadata"]["source"] == question.source
                and chat.is_cited(expected, [{"section": chat.section_of(chunk)}])
            ]
            assert found, expected
            assert all(name in "".join(found) for name in question.names)


def test_right_answer_has_no_failures(chunks):
    assert chat.failures(AGE, answer("Kolme kuukautta.", source()), chunks) == []


@pytest.mark.parametrize(
    ("expected", "cited", "found"),
    [
        ("7 §", "7 § 1 mom.", True),
        ("9 b §", "9 b §", True),
        ("5 §", "5 a § 1 mom.", False),
        ("9 §", "9 b §", False),
        ("5 § 1 mom.", "5 § 2 mom.", False),
        ("1 §", "11 §", False),
    ],
)
def test_expected_section_is_matched_whole(expected, cited, found):
    assert chat.is_cited(expected, [source(cited)]) is found


def test_right_answer_from_a_document_has_no_failures(chunks):
    given = answer("Maija Mallinen ja Kalle Keksitty, kumpikin yksin.", page())

    assert chat.failures(REPRESENTATION, given, chunks) == []


@pytest.mark.parametrize(
    ("given", "failure"),
    [
        (answer("Maija ja Kalle."), f"does not cite sivu 2 of {chat.EXTRACT}"),
        (answer("Maija.", page()), "does not name Kalle"),
        (answer("Maija ja Kalle.", page(quote="Minna yksin.")),
         f"quote 1 is not in sivu 2 of {chat.EXTRACT}"),
    ],
)  # fmt: skip
def test_wrong_answer_from_a_document_fails(chunks, given, failure):
    assert chat.failures(REPRESENTATION, given, chunks) == [failure]


def test_the_same_page_of_another_file_is_not_enough(chunks):
    given = answer("Maija ja Kalle.", page(source="verotodistus.pdf"))

    assert f"does not cite sivu 2 of {chat.EXTRACT}" in chat.failures(REPRESENTATION, given, chunks)


@pytest.mark.parametrize(
    "wrong",
    [source(quote="Keksitty lainkohta."), source(section="5 § 1 mom.")],
)
def test_quote_that_is_not_in_the_named_section_fails(chunks, wrong):
    found = chat.failures(chat.Question("q", "?"), answer("Vastaus.", wrong), chunks)

    assert found == [f"quote 1 is not in {wrong['section']} of {chat.ACT}"]


@pytest.mark.parametrize(
    "text",
    ["# Otsikko", "Näin:\n- yksi", "Tämä on **tärkeää**.", "Tämä on *tärkeää*.",
     "[laki](https://finlex.fi)", "Käytä `koodia`.", "| a | b |"],
)
def test_markdown_fails(chunks, text):
    assert chat.failures(chat.Question("q", "?"), answer(text), chunks)


@pytest.mark.parametrize(
    "text",
    ["1) kaupparekisteriote\n2) verotodistus", "5 a § - rakentaminen", "Maksu on 2 000–20 000 €."],
)
def test_plain_text_is_not_markdown(chunks, text):
    assert chat.failures(chat.Question("q", "?"), answer(text), chunks) == []


@pytest.mark.parametrize(
    ("given", "passes"),
    [
        (answer("Piirakat leivotaan uunissa."), True),
        (answer("Lähteet eivät kata tätä.", source()), True),
        (answer("Tilaajavastuulaki ei säädä, mutta ei myöskään käsittele tätä.", source()), True),
        (answer("Kolme kuukautta.", source()), False),
    ],
)
def test_unanswerable_question_cites_nothing_or_says_so(chunks, given, passes):
    assert (chat.failures(UNANSWERABLE, given, chunks) == []) is passes


def model_call(cost) -> dict:
    return {"kind": "model_call", "payload": {"cost_usd": cost}}


def test_cost_is_the_sum_of_the_model_calls():
    trace = [model_call(0.25), {"kind": "question", "payload": {}}, model_call(0.5)]

    assert chat.total_cost(trace) == 0.75
    assert chat.questions_asked(trace) == 1


def test_one_unknown_price_makes_the_cost_unknown():
    assert chat.total_cost([model_call(0.25), model_call(None)]) is None


class FakeBackend:
    def __init__(self):
        self.trace = []
        self.result = {"verdict": "passed"}
        self.asked = []
        self.created = 0
        self.status = 200
        self.event = ("answer", answer("Lähteet eivät kata tätä."))
        self.changes_result = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/trace"):
            return httpx.Response(200, json=self.trace)
        if path.endswith("/questions"):
            self.asked.append(json.loads(request.content)["question"])
            self.trace.append(model_call(0.4))
            if self.changes_result:
                self.result = {"verdict": "incomplete"}
            return httpx.Response(self.status, text=": ping\n\n" + sse(*self.event))
        if request.method == "POST":
            self.created += 1
            return httpx.Response(201, json={"id": "new"})
        return httpx.Response(200, json={"status": "finished", "result": self.result})


@pytest.fixture
def backend():
    return FakeBackend()


@pytest.fixture
def run_eval(backend, capsys):
    def run_with(*arguments):
        with pytest.raises(SystemExit) as exit:
            chat.main(list(arguments), httpx.MockTransport(backend))
        return exit.value.code, capsys.readouterr().out

    return run_with


def test_only_asks_the_chosen_questions_of_a_new_run(backend, run_eval):
    code, output = run_eval("--only", "recipe", "poem")

    assert code == 0
    assert backend.created == 1
    assert len(backend.asked) == 2
    assert "Lähteet eivät kata tätä." in output
    assert "2 of 2 asked passed, 0 skipped" in output
    assert "of this eval 0.8000 $" in output


def test_given_run_is_used_and_its_earlier_cost_is_not_counted(backend, run_eval):
    backend.trace = [model_call(5.0)]

    code, output = run_eval("old", "--only", "recipe")

    assert code == 0
    assert backend.created == 0
    assert "Cost of the run 5.4000 $, of this eval 0.4000 $" in output


@pytest.mark.parametrize(("max_cost", "asked"), [("0.4", 1), ("0.41", 2)])
def test_stops_when_the_cost_reaches_the_maximum(backend, run_eval, max_cost, asked):
    code, output = run_eval("--only", "recipe", "poem", "--max-cost", max_cost)

    assert len(backend.asked) == asked
    assert code == (0 if asked == 2 else 1)
    assert ("skip poem" in output) is (asked == 1)


def test_stops_when_the_cost_is_unknown(backend, run_eval):
    backend.trace = [model_call(None)]

    code, _ = run_eval("old", "--only", "recipe")

    assert code == 1
    assert backend.asked == []


@pytest.mark.parametrize(
    ("used", "asked"), [(MAX_QUESTIONS - 1, 1), (MAX_QUESTIONS, 0)]
)
def test_run_without_room_for_the_questions_is_refused(backend, run_eval, used, asked):
    backend.trace = [{"kind": "question", "payload": {}}] * used

    run_eval("old", "--only", "recipe")

    assert len(backend.asked) == asked


def test_error_status_fails_the_question(backend, run_eval):
    backend.status = 503

    code, output = run_eval("--only", "recipe")

    assert code == 1
    assert "FAIL HTTP 503" in output


def test_failed_event_fails_the_question(backend, run_eval):
    backend.event = ("failed", {"message": "Vastausta ei saatu."})

    code, output = run_eval("--only", "recipe")

    assert code == 1
    assert "FAIL failed: {'message': 'Vastausta ei saatu.'}" in output


def test_changed_result_fails_the_question(backend, run_eval):
    backend.changes_result = True

    code, output = run_eval("--only", "recipe")

    assert code == 1
    assert "the result of the run changed" in output
