import runpy

import uvicorn

import app.main


def test_running_main_starts_uvicorn(monkeypatch):
    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: calls.append((args, kwargs)))

    runpy.run_path(app.main.__file__, run_name="__main__")

    assert calls == [(("app.main:app",), {"reload": True})]
