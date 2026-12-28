import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "deploy" / "update.sh"


@pytest.fixture
def run_update(tmp_path):
    """Runs the script with a docker that only records its calls and can fail one of them."""
    calls = tmp_path / "calls"
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/sh\necho "$*" >> "$CALLS"\ncase "$*" in "$FAIL"*) exit 1 ;; esac\n')
    docker.chmod(0o755)

    def run(fail="nothing"):
        path = f"{tmp_path}{os.pathsep}{os.environ['PATH']}"
        env = {**os.environ, "PATH": path, "CALLS": str(calls), "FAIL": fail}
        code = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True).returncode
        return code, calls.read_text().splitlines()

    return run


def test_pulls_and_then_restarts_without_building(run_update):
    code, calls = run_update()

    assert code == 0
    assert calls == [
        "compose pull --quiet backend rag frontend",
        "compose up -d --no-build --wait",
        "image prune --force",
    ]


def test_failed_pull_leaves_the_running_containers_alone(run_update):
    code, calls = run_update(fail="compose pull")

    assert code != 0
    assert calls == ["compose pull --quiet backend rag frontend"]
