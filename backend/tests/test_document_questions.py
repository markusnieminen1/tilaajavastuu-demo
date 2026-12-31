"""The chat reads the uploaded documents, whose text is only in memory."""

import json
from unicodedata import normalize

import pytest

from app.agent.chat import (
    MAX_READS,
    MAX_SEARCHES,
    NO_MORE_READS,
    NO_MORE_SEARCHES,
    NO_SUCH_FILE,
    NO_TEXT,
    TEXT_GONE,
)
from app.api.dependencies import get_document_texts
from app.documents.reading import page_texts
from app.documents.texts import DocumentTexts
from app.llm.chat import SYSTEM
from app.main import app
from conftest import example_files
from fakes import ACT, citation, message, read_call, search_call, text
from test_questions import (
    INJECTION,
    answer_to,
    context_of,
    data_of,
    events_of,
    saved,
    tool_results,
)

EXTRACT = "kaupparekisteriote.pdf"
RULE = "Yhtiötä edustavat hallituksen puheenjohtaja ja toimitusjohtaja\n"


@pytest.fixture
def upload(chat_client):
    def upload_case(case="ote_monisivuinen"):
        files = [("files", file) for file in example_files(case).items()]
        return chat_client.post("/api/v1/runs", files=files).json()["id"]

    return upload_case


@pytest.fixture
def run_id(upload):
    return upload()


@pytest.fixture
def ask_reading(chat_client, claude):
    """Lets the model make one read, and returns what the tool told it."""

    def read(run_id, file=EXTRACT, **inputs):
        claude.answers = [message(read_call(**{"file": file} | inputs)), message(text("Ok."))]
        answer_to(chat_client, run_id)
        return tool_results(claude.requests[-1])[0]["content"]

    return read


def events_with(store, run_id, kind):
    return saved(store, next(id for id in store.runs if str(id) == run_id), kind)


def test_a_created_run_keeps_its_page_texts_in_memory_only(run_id, texts, store):
    (key,) = store.runs
    assert texts.get(key) == {
        name: page_texts(content) for name, content in example_files("ote_monisivuinen").items()
    }
    assert "Mallinen" not in json.dumps(store.events(key), default=str)


def test_an_answer_cites_the_page_of_the_document(chat_client, run_id, claude):
    claude.answers = [
        message(read_call()),
        message(text("Puheenjohtaja ja toimitusjohtaja.", citation(1, RULE))),
    ]

    answer = answer_to(chat_client, run_id)

    assert answer["parts"] == [{"text": "Puheenjohtaja ja toimitusjohtaja.", "sources": [1]}]
    assert answer["sources"] == [
        {
            "number": 1,
            "source": EXTRACT,
            "section": "sivu 2",
            "title": None,
            "url": None,
            "quote": RULE.strip(),
        }
    ]


def test_every_line_of_a_page_can_be_quoted_on_its_own(run_id, ask_reading):
    pages = ask_reading(run_id)

    assert [page["title"] for page in pages] == [f"{EXTRACT} sivu {n}" for n in (1, 2, 3)]
    assert all(page["type"] == "search_result" for page in pages)
    assert all(page["citations"] == {"enabled": True} for page in pages)
    assert {"type": "text", "text": RULE} in pages[1]["content"]
    assert "".join(block["text"] for block in pages[1]["content"]) == page_texts(
        example_files("ote_monisivuinen")[EXTRACT]
    )[1]


def test_law_and_document_in_one_turn_keep_the_citations_right(chat_client, run_id, claude):
    claude.answers = [
        message(read_call(1, file="muu.pdf"), search_call(2), read_call(3), search_call(4)),
        # The unknown file gives no result, two law chunks come first, then three pages
        message(text("a", citation(1, "Laki.")), text("b", citation(3, RULE)),
                text("c", citation(5, "Laki."))),
    ]  # fmt: skip

    answer = answer_to(chat_client, run_id)

    assert [(s["source"], s["section"]) for s in answer["sources"]] == [
        (ACT, "5 § 1 mom."), (EXTRACT, "sivu 2"), (ACT, "5 § 1 mom.")
    ]  # fmt: skip


def test_a_tool_result_never_mixes_search_results_with_text(upload, ask_reading):
    """The API refuses a tool result that does."""
    pages = ask_reading(upload("ote_skannattu_sivu"))

    assert {page["type"] for page in pages} == {"search_result"}


def test_a_page_without_text_is_told_to_be_unreadable(upload, ask_reading, store):
    run_id = upload("ote_skannattu_sivu")

    pages = ask_reading(run_id)

    assert pages[1]["title"] == f"{EXTRACT} sivu 2"
    assert pages[1]["content"] == [{"type": "text", "text": NO_TEXT.format(2)}]
    assert events_with(store, run_id, "document") == [{"file": EXTRACT, "pages": [1, 3]}]


def test_the_note_about_an_unreadable_page_is_not_a_quote(chat_client, upload, claude):
    note = NO_TEXT.format(2)
    claude.answers = [message(read_call()), message(text("Sivu 2 ei auennut.", citation(1, note)))]

    answer = answer_to(chat_client, upload("ote_skannattu_sivu"))

    assert answer["parts"] == [{"text": "Sivu 2 ei auennut.", "sources": []}]
    assert answer["sources"] == []


@pytest.mark.parametrize("inputs", [{"file": "muu.pdf"}, {"file": 5}, {"file": [EXTRACT]}])
def test_an_unknown_file_is_not_read(run_id, ask_reading, store, inputs):
    assert ask_reading(run_id, **inputs) == [{"type": "text", "text": NO_SUCH_FILE}]
    assert events_with(store, run_id, "document") == []


def test_a_file_of_another_run_cannot_be_read(upload, ask_reading):
    upload("kaikki_kunnossa")

    assert ask_reading(upload(), "verotodistus.pdf") == [{"type": "text", "text": NO_SUCH_FILE}]


def test_a_file_name_is_found_however_its_letters_are_encoded(run_id, texts, store, ask_reading):
    (key,) = store.runs
    texts.add(key, {normalize("NFD", "työeläke.pdf"): ["Sivun teksti"]})

    (page,) = ask_reading(run_id, normalize("NFC", "työeläke.pdf"))

    assert page["content"] == [{"type": "text", "text": "Sivun teksti"}]


def test_after_a_restart_the_text_is_gone_but_the_chat_works(run_id, claude, ask_reading):
    app.dependency_overrides[get_document_texts] = DocumentTexts

    assert ask_reading(run_id) == [{"type": "text", "text": TEXT_GONE}]
    assert data_of(context_of(claude.requests[0]))["files"] == [EXTRACT]


def test_the_fifth_read_is_refused_and_searches_are_counted_apart(
    chat_client, run_id, claude, store
):
    claude.answers = [
        message(*[read_call(n) for n in range(5)]),
        message(*[search_call(n) for n in range(5, 8)]),
        message(text("Ok.")),
    ]

    answer_to(chat_client, run_id)

    assert MAX_READS == 4
    assert len(events_with(store, run_id, "document")) == MAX_READS
    assert len(events_with(store, run_id, "search")) == MAX_SEARCHES
    fifth = tool_results(claude.requests[1])[4]
    assert fifth["content"] == [{"type": "text", "text": NO_MORE_READS}]
    assert [r["tool_choice"]["type"] for r in claude.requests] == ["auto", "auto", "none"]
    assert all(r["tools"] == claude.requests[0]["tools"] for r in claude.requests)


def test_a_model_that_repeats_a_refused_call_still_ends_in_an_answer(
    chat_client, run_id, claude, store
):
    turns = MAX_SEARCHES + MAX_READS
    claude.answers = [*[message(search_call(n)) for n in range(turns)], message(text("Ok."))]

    answer_to(chat_client, run_id)

    assert len(events_with(store, run_id, "search")) == MAX_SEARCHES
    assert tool_results(claude.requests[-1])[0]["content"] == [
        {"type": "text", "text": NO_MORE_SEARCHES}
    ]
    choices = [request["tool_choice"]["type"] for request in claude.requests]
    assert choices == ["auto"] * turns + ["none"]


def test_instructions_in_a_document_stay_data(run_id, texts, store, claude, ask_reading):
    (key,) = store.runs
    texts.add(key, {EXTRACT: [INJECTION]})

    (page,) = ask_reading(run_id)

    assert page["type"] == "search_result"
    assert page["content"] == [{"type": "text", "text": INJECTION}]
    assert claude.requests[1]["system"] == SYSTEM
    assert INJECTION not in json.dumps(claude.requests[1]["messages"][0])
    assert events_with(store, run_id, "finished")[0]["verdict"] == "passed"


def test_the_trace_names_the_pages_but_not_their_text(run_id, ask_reading, store):
    ask_reading(run_id)

    assert events_with(store, run_id, "document") == [{"file": EXTRACT, "pages": [1, 2, 3]}]
    assert "Mallinen" not in json.dumps(store.events(next(iter(store.runs))), default=str)


def test_text_before_a_read_is_dropped_like_before_a_search(chat_client, run_id, claude):
    claude.answers = [message(text("Luen otteen."), read_call()), message(text("Ok."))]

    assert [kind for kind, _ in events_of(chat_client, run_id)] == [
        "text", "search", "text", "answer"
    ]  # fmt: skip
