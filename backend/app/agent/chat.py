"""model <-> tools, until the model answers. The model can search, and nothing else."""

from collections.abc import Callable, Iterator
from operator import add
from typing import Annotated, TypedDict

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
NOTHING_FOUND = "Haku ei löytänyt mitään."
NO_MORE_SEARCHES = "Hakuja ei voi tehdä enempää. Vastaa jo saatujen tietojen perusteella."
NO_QUERY = "Hakusana puuttuu."
REFUSED = "Tähän kysymykseen ei voitu vastata."


class State(TypedDict):
    messages: Annotated[list[dict], add]
    # Every search result sent to the model, in order: citations point here by position
    found: Annotated[list[dict], add]
    searches: int
    response: Message


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def build_chat_graph(chat, law_search, record: Callable[[str, dict], None]):
    def model(state: State):
        write = get_stream_writer()
        response, call = chat.reply(
            state["messages"],
            state["searches"] < MAX_SEARCHES,
            lambda text: write(("text", {"text": text})),
        )
        record_call(record, None, "chat", call)
        # The content goes back exactly as it came, thinking blocks included
        turn = {"role": "assistant", "content": response.content}
        return {"response": response, "messages": [turn]}

    def search(inputs: dict) -> tuple[list[dict], list[dict]]:
        """Returns what to show the model and the chunks among it."""
        query = inputs.get("query")
        if not isinstance(query, str) or not query.strip():
            return [text_block(NO_QUERY)], []
        section = section_name(inputs.get("section"))
        chunks, failed = law_search.search(query, section)
        ids = [chunk["id"] for chunk in chunks]
        record("search", {"query": query, "section": section, "chunkIds": ids, "failed": failed})
        if not chunks:
            return [text_block(NOTHING_FOUND)], []
        return [search_result(chunk) for chunk in chunks], chunks

    def tools(state: State):
        get_stream_writer()(("search", {}))
        searches, results, found = state["searches"], [], []
        for block in state["response"].content:
            if block.type != "tool_use":
                continue
            content, chunks = [text_block(NO_MORE_SEARCHES)], []
            if searches < MAX_SEARCHES:
                searches += 1
                content, chunks = search(block.input)
            found += chunks
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
        message = {"role": "user", "content": results}
        return {"messages": [message], "found": found, "searches": searches}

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
    chat, law_search, record, context: str, question: str
) -> Iterator[tuple[str, dict | Answer]]:
    """Yields each "text" as it is written, a "search" that voids the text before it, and last
    the whole "answer", which replaces the text."""
    message = {"role": "user", "content": [text_block(context), text_block(question)]}
    state = {"messages": [message], "found": [], "searches": 0}
    graph = build_chat_graph(chat, law_search, record)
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
