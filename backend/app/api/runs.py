import time
from collections.abc import Iterable
from datetime import date
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.agent.run import run_check
from app.api.dependencies import get_document_texts, get_reader, get_store, get_verifier
from app.api.uploads import classify_uploads, read_uploads
from app.config import code_version
from app.documents.reading import page_texts

router = APIRouter(prefix="/runs")

STREAMED_KINDS = {"step", "requirement", "finished", "failed"}
FINAL_KINDS = {"finished", "failed"}
POLL_SECONDS = 0.2


@router.post("", status_code=status.HTTP_201_CREATED)
def create_run(
    files: list[UploadFile],
    background: BackgroundTasks,
    store=Depends(get_store),
    reader=Depends(get_reader),
    verifier=Depends(get_verifier),
    texts=Depends(get_document_texts),
):
    # Every upload is assumed to be for a contract the law covers: the 4 § limits are not asked.
    contents = read_uploads(files)
    answers = classify_uploads(reader, contents)
    run_id = store.create(code_version())
    store.add(run_id, "run", {})
    texts.add(run_id, {name: page_texts(content) for name, content in contents.items()})
    background.add_task(
        run_check, store, reader, verifier, run_id, contents, answers, date.today()
    )
    return {"id": run_id}


def saved_events(run_id: UUID, store=Depends(get_store)) -> list[dict]:
    events = store.events(run_id)
    if not events:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tarkistusta ei löytynyt.")
    return events


@router.get(
    "/{run_id}/events",
    response_class=EventSourceResponse,
    dependencies=[Depends(saved_events)],
)
def stream_events(run_id: UUID, store=Depends(get_store)) -> Iterable[ServerSentEvent]:
    sent = 0
    while True:
        for event in store.events(run_id)[sent:]:
            sent += 1
            if event["kind"] in STREAMED_KINDS:
                yield ServerSentEvent(event=event["kind"], data=event["payload"])
            if event["kind"] in FINAL_KINDS:
                return
        time.sleep(POLL_SECONDS)


@router.get("/{run_id}")
def get_run(run_id: UUID, events=Depends(saved_events)):
    last = next((e for e in reversed(events) if e["kind"] in FINAL_KINDS), None)
    return {
        "id": run_id,
        "status": last["kind"] if last else "running",
        "result": last["payload"] if last and last["kind"] == "finished" else None,
    }


@router.get("/{run_id}/trace")
def get_trace(events=Depends(saved_events)):
    return [
        {"kind": e["kind"], "payload": e["payload"], "createdAt": e["created_at"]} for e in events
    ]
