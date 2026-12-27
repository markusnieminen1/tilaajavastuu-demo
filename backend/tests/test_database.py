from app.config import database_url
from app.database import PostgresRunStore


def test_saved_events_come_back_in_order(engine):
    store = PostgresRunStore(database_url())
    run_id = store.create("subcontract", "abc")

    store.add(run_id, "step", {"completedSteps": 1})
    store.add(run_id, "failed", {"message": "Virhe"})

    events = store.events(run_id)
    assert [(e["kind"], e["payload"]) for e in events] == [
        ("step", {"completedSteps": 1}),
        ("failed", {"message": "Virhe"}),
    ]
    assert events[0]["created_at"]
    store.engine.dispose()
