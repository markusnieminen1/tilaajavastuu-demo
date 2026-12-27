import logging
from datetime import date
from functools import partial
from uuid import UUID

from app.agent.graph import build_graph

FAILURE_MESSAGE = "Tarkistus keskeytyi virheeseen. Yritä uudelleen."


def run_check(store, reader, run_id: UUID, files: dict[str, bytes], check_date: date) -> None:
    record = partial(store.add, run_id)
    try:
        build_graph(reader, record).invoke({"files": files, "check_date": check_date})
    # Whatever fails, the run has to end without a verdict.
    except Exception as error:
        logging.getLogger("uvicorn.error").exception("run %s failed", run_id)
        record("error", {"error": type(error).__name__})
        record("failed", {"message": FAILURE_MESSAGE})
