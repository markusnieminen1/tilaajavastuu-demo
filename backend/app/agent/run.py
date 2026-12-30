import logging
from datetime import date
from functools import partial
from uuid import UUID

from app.agent.gate import Answer, checks_of
from app.agent.graph import build_graph, record_call

FAILURE_MESSAGE = "Tarkistus keskeytyi virheeseen. Yritä uudelleen."


def run_check(
    store,
    reader,
    verifier,
    run_id: UUID,
    files: dict[str, bytes],
    answers: dict[str, Answer],
    check_date: date,
) -> None:
    record = partial(store.add, run_id)
    try:
        for file, (_, call) in answers.items():
            record_call(record, file, "checker", call)
        state = {
            "files": files,
            "checks": checks_of(answers),
            "check_date": check_date,
            "calls": [call for _, call in answers.values()],
        }
        build_graph(reader, verifier, record).invoke(state)
    # Whatever fails, the run has to end without a verdict.
    except Exception as error:
        logging.getLogger("uvicorn.error").exception("run %s failed", run_id)
        record("error", {"error": type(error).__name__})
        record("failed", {"message": FAILURE_MESSAGE})
