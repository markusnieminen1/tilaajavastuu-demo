import time
from collections.abc import Iterable
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, UploadFile, status
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.agent.run import run_check
from app.api.dependencies import get_reader, get_store
from app.api.uploads import ContractType, read_uploads, refuse_if_not_covered
from app.config import code_version

router = APIRouter(prefix="/runs")

STREAMED_KINDS = {"step", "requirement", "finished", "failed"}
FINAL_KINDS = {"finished", "failed"}
POLL_SECONDS = 0.2


@router.post("", status_code=status.HTTP_201_CREATED)
def create_run(
    contract_type: Annotated[ContractType, Form()],
    below_limit: Annotated[bool, Form()],
    files: list[UploadFile],
    background: BackgroundTasks,
    store=Depends(get_store),
    reader=Depends(get_reader),
):
    refuse_if_not_covered(contract_type, below_limit)
    contents = read_uploads(files)
    run_id = store.create(contract_type, code_version())
    store.add(run_id, "run", {"contractType": contract_type})
    background.add_task(run_check, store, reader, run_id, contents, date.today())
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
