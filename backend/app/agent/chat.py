"""model <-> tools, until the model answers.

The model can search the law and read the documents of the run, and nothing else.
"""

from collections import Counter
from collections.abc import Callable, Iterator
from operator import add
from typing import Annotated, TypedDict
from unicodedata import normalize

from anthropic.types import Message
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

from app.agent.citations import build_answer
from app.agent.graph import record_call
from app.documents.schemas import Answer, AnswerPart
from app.law_search import section_name
from app.llm.chat import search_result
from app.llm.claude import ModelDidNotAnswer

MAX_SEARCHES = 3
MAX_READS = 4
MAX_CALLS = {"search_law": MAX_SEARCHES, "read_document": MAX_READS}
NOTHING_FOUND = "Haku ei löytänyt mitään."
NO_MORE_SEARCHES = "Hakuja ei voi tehdä enempää. Vastaa jo saatujen tietojen perusteella."
NO_MORE_READS = "Asiakirjoja ei voi lukea enempää. Vastaa jo saatujen tietojen perusteella."
NO_MORE_CALLS = {"search_law": NO_MORE_SEARCHES, "read_document": NO_MORE_READS}
NO_QUERY = "Hakusana puuttuu."
NO_SUCH_FILE = "Tässä tarkistuksessa ei ole tämän nimistä tiedostoa."
TEXT_GONE = "Asiakirjojen teksti ei ole enää saatavilla. Asiakirjat on ladattava uudelleen."
NO_TEXT = "Sivulta {} ei saatu luettua tekstiä, joten sen sisältöä ei tiedetä."
REFUSED = "Tähän kysymykseen ei voitu vastata."


class State(TypedDict):
    messages: Annotated[list[dict], add]
    # Every search result and page sent to the model, in order: citations point here by position
    found: Annotated[list[dict], add]
    calls: Counter
    response: Message


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def page_chunk(file: str, number: int, text: str) -> dict:
    """A page in the shape of a law chunk, so that it is cited the same way."""
    content = text or NO_TEXT.format(number)
    return {
        "id": f"{file}#{number}",
        "content": content,
        # Each line on its own, so that a quote is not the whole page
        "blocks": [line for line in content.splitlines(keepends=True) if line.strip()],
        "metadata": {"source": file, "section": f"sivu {number}"},
    }


def find_pages(documents: dict[str, list[str]], name) -> tuple[str, list[str]] | None:
    """macOS may write ä as two characters in a file name, and the model as one."""
    wanted = normalize("NFC", str(name))
    return next((d for d in documents.items() if normalize("NFC", d[0]) == wanted), None)


def build_chat_graph(chat, law_search, documents, record: Callable[[str, dict], None]):
    def model(state: State):
        write = get_stream_writer()
        response, call = chat.reply(
            state["messages"],
            # Refused calls count too, so a model that repeats them still ends in an answer
            state["calls"].total() < sum(MAX_CALLS.values()),
            lambda text: write(("text", {"text": text})),
        )
        record_call(record, None, "chat", call)
        # The content goes back exactly as it came, thinking blocks included
        turn = {"role": "assistant", "content": response.content}
        return {"response": response, "messages": [turn]}

    def search(inputs: dict) -> list[dict] | str:
        query = inputs.get("query")
        if not isinstance(query, str) or not query.strip():
            return NO_QUERY
        section = section_name(inputs.get("section"))
        chunks, failed = law_search.search(query, section)
        ids = [chunk["id"] for chunk in chunks]
        record("search", {"query": query, "section": section, "chunkIds": ids, "failed": failed})
        return chunks or NOTHING_FOUND

    def read(inputs: dict) -> list[dict] | str:
        if documents is None:
            return TEXT_GONE
        found = find_pages(documents, inputs.get("file"))
        if not found:
            return NO_SUCH_FILE
        file, texts = found
        pages = list(enumerate(texts, start=1))
        record("document", {"file": file, "pages": [number for number, text in pages if text]})
        return [page_chunk(file, number, text) for number, text in pages]

    run_tool = {"search_law": search, "read_document": read}

    def tools(state: State):
        get_stream_writer()(("search", {}))
        calls, results, found = state["calls"].copy(), [], []
        for block in state["response"].content:
            if block.type != "tool_use":
                continue
            calls[block.name] += 1
            allowed = calls[block.name] <= MAX_CALLS[block.name]
            # The chunks, or a sentence that says why there are none
            outcome = run_tool[block.name](block.input) if allowed else NO_MORE_CALLS[block.name]
            if isinstance(outcome, str):
                content = [text_block(outcome)]
            else:
                content = [search_result(chunk) for chunk in outcome]
                found += outcome
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
        message = {"role": "user", "content": results}
        return {"messages": [message], "found": found, "calls": calls}

    def next_step(state: State):
        return "tools" if state["response"].stop_reason == "tool_use" else END

    graph = StateGraph(State)
    graph.add_node("model", model)
    graph.add_node("tools", tools)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", next_step, ["tools", END])
    graph.add_edge("tools", "model")
    return graph.compile()


def stream_answer(
    chat,
    law_search,
    documents: dict[str, list[str]] | None,
    record,
    context: str,
    question: str,
) -> Iterator[tuple[str, dict | Answer]]:
    """Yields each "text" as it is written, a "search" (either tool) that voids the text before
    it, and last the whole "answer", which replaces the text.

    documents has the page texts of each file, or is None when they are no longer in memory."""
    message = {"role": "user", "content": [text_block(context), text_block(question)]}
    state = {"messages": [message], "found": [], "calls": Counter()}
    graph = build_chat_graph(chat, law_search, documents, record)
    for mode, chunk in graph.stream(state, stream_mode=["custom", "values"]):
        if mode == "custom":
            yield chunk
        else:
            state = chunk
    yield "answer", whole_answer(question, state["response"], state["found"])


def whole_answer(question: str, response: Message, found: list[dict]) -> Answer:
    if response.stop_reason == "refusal":
        return Answer(question=question, parts=[AnswerPart(text=REFUSED, sources=[])], sources=[])
    # A cut-off answer may have lost the condition that changes its meaning
    if response.stop_reason != "end_turn":
        raise ModelDidNotAnswer(response.stop_reason)
    answer = build_answer(question, response.content, found)
    if not "".join(part.text for part in answer.parts).strip():
        raise ModelDidNotAnswer("no text")
    return answer
