import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "scopes.sh"


def environment():
    """Without GIT_DIR and the like, which would point every command at another repository."""
    return {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}


def git(repo, *args):
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    command = ["git", "-C", str(repo), *identity, *args]
    result = subprocess.run(command, env=environment(), check=True, capture_output=True, text=True)
    return result.stdout.strip()


def commit(repo, path):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(path)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", path)


def scopes(repo, event, base_branch, base_commit):
    output = subprocess.run(
        ["bash", str(SCRIPT), event, base_branch, base_commit],
        cwd=repo,
        env=environment(),
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    values = dict(line.split("=") for line in output.split())
    return tuple(values[name] == "true" for name in ("full", "backend", "frontend", "rag"))


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    commit(tmp_path, "README.md")
    return tmp_path


@pytest.mark.parametrize(
    ("path", "backend", "frontend", "rag"),
    [
        ("backend/app.py", True, False, False),
        ("frontend/app.ts", False, True, False),
        ("rag/app.py", False, False, True),
        (".github/workflows/tests.yml", True, True, True),
        ("docs/backend/notes.md", False, False, False),
    ],
)
def test_pull_request_to_a_branch_runs_the_changed_side(repo, path, backend, frontend, rag):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, path)

    assert scopes(repo, "pull_request", "dev", base) == (False, backend, frontend, rag)


def test_file_moved_out_of_a_folder_counts_as_a_change_there(repo):
    commit(repo, "backend/app.py")
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "mv", "backend/app.py", "app.py")
    git(repo, "commit", "-q", "-m", "move")

    assert scopes(repo, "pull_request", "dev", base) == (False, True, False, False)


@pytest.mark.parametrize(("event", "base_branch"), [("pull_request", "main"), ("push", "")])
def test_main_runs_everything(repo, event, base_branch):
    assert scopes(repo, event, base_branch, "") == (True, True, True, True)


def test_push_to_main_publishes_only_the_changed_sides(repo):
    before = git(repo, "rev-parse", "HEAD")
    commit(repo, "backend/app.py")
    commit(repo, "rag/app.py")

    assert scopes(repo, "push", "", before) == (True, True, False, True)


@pytest.mark.parametrize("before", ["0" * 40, "1" * 40])
def test_push_without_a_known_earlier_commit_runs_everything(repo, before):
    assert scopes(repo, "push", "", before) == (True, True, True, True)


def test_commits_stay_in_the_temporary_repository(repo, tmp_path_factory, monkeypatch):
    other = tmp_path_factory.mktemp("other")
    git(other, "init", "-q")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))

    commit(repo, "backend/app.py")

    assert git(repo, "log", "-1", "--format=%s") == "backend/app.py"
    assert git(other, "rev-list", "--all") == ""
