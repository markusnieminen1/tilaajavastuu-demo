import logging
from collections.abc import Iterable
from threading import Lock
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

from app.agent.chat import stream_answer
from app.agent.chat_context import context_text
from app.agent.usage import summarize_usage
from app.api.dependencies import get_chat, get_document_texts, get_law_search, get_store
from app.api.runs import saved_events
from app.documents.schemas import Answer, ModelCall
from app.law_search import SearchUnavailable

router = APIRouter(prefix="/runs/{run_id}/questions")

MAX_LENGTH = 500
MAX_QUESTIONS = 20
NOT_FINISHED = "Tarkistus ei ole valmistunut, joten siitä ei voi vielä kysyä."
BAD_QUESTION = f"Kirjoita kysymys, jossa on enintään {MAX_LENGTH} merkkiä."
TOO_MANY = f"Tarkistuksesta voi kysyä enintään {MAX_QUESTIONS} kysymystä."
NO_SEARCH = "Lakihaku ei ole juuri nyt käytettävissä. Yritä uudelleen."
NO_ANSWER = "Vastausta ei saatu. Yritä uudelleen."

limit_lock = Lock()


class QuestionRequest(BaseModel):
    # Checked by hand, so that the refusal is a sentence for the user
    question: Any = None


def valid_question(question: Any) -> str:
    text = question.strip() if isinstance(question, str) else ""
    # PostgreSQL saves neither a NUL nor half of a surrogate pair
    unsavable = any(char == "\0" or "\ud800" <= char <= "\udfff" for char in text)
    if not 1 <= len(text) <= MAX_LENGTH or unsavable:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, BAD_QUESTION)
    return text


def payloads(events: list[dict], kind: str) -> list[dict]:
    return [event["payload"] for event in events if event["kind"] == kind]


def count_question(store, run_id: UUID, question: str) -> None:
    """Counted before the model is asked, so that failures and parallel requests count too."""
    with limit_lock:
        if len(payloads(store.events(run_id), "question")) >= MAX_QUESTIONS:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY)
        store.add(run_id, "question", {"question": question})


def accepted_question(
    run_id: UUID,
    request: QuestionRequest,
    events=Depends(saved_events),
    store=Depends(get_store),
) -> str:
    """A dependency, because a refusal can't have its own status once the stream has started."""
    if not payloads(events, "finished"):
        raise HTTPException(status.HTTP_409_CONFLICT, NOT_FINISHED)
    question = valid_question(request.question)
    count_question(store, run_id, question)
    return question


@router.post("", response_class=EventSourceResponse)
def ask(
    run_id: UUID,
    question: str = Depends(accepted_question),
    events=Depends(saved_events),
    store=Depends(get_store),
    chat=Depends(get_chat),
    law_search=Depends(get_law_search),
    texts=Depends(get_document_texts),
) -> Iterable[ServerSentEvent]:
    calls = []

    def record(kind: str, payload: dict) -> None:
        store.add(run_id, kind, payload)
        if kind == "model_call":
            calls.append(ModelCall.model_validate(payload))

    files = [payload["file"] for payload in payloads(events, "file")]
    context = context_text(payloads(events, "finished")[-1], files, payloads(events, "answer"))
    documents = texts.get(run_id)
    try:
        answering = stream_answer(chat, law_search, documents, record, context, question)
        for kind, data in answering:
            if kind == "answer":
                data.usage = summarize_usage(calls)
                data = data.model_dump(mode="json", by_alias=True)
                record("answer", data)
            yield ServerSentEvent(event=kind, data=data)
    # Whatever fails, the user is told to drop the half answer.
    except Exception as error:
        logging.getLogger("uvicorn.error").exception("question about run %s failed", run_id)
        record("error", {"error": type(error).__name__})
        message = NO_SEARCH if isinstance(error, SearchUnavailable) else NO_ANSWER
        yield ServerSentEvent(event="failed", data={"message": message})


@router.get("")
def list_answers(events=Depends(saved_events)) -> list[Answer]:
    return payloads(events, "answer")
