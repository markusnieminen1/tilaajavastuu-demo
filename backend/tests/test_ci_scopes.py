import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".github" / "scripts" / "scopes.sh"


def git(repo, *args):
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    command = ["git", "-C", str(repo), *identity, *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, path):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(path)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", path)


def scopes(repo, event, base_branch, base_commit):
    output = subprocess.run(
        ["bash", str(SCRIPT), event, base_branch, base_commit],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    values = dict(line.split("=") for line in output.split())
    return tuple(values[name] == "true" for name in ("full", "backend", "frontend"))


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    commit(tmp_path, "README.md")
    return tmp_path


@pytest.mark.parametrize(
    ("path", "backend", "frontend"),
    [
        ("backend/app.py", True, False),
        ("frontend/app.ts", False, True),
        (".github/workflows/tests.yml", True, True),
        ("docs/backend/notes.md", False, False),
    ],
)
def test_pull_request_to_a_branch_runs_the_changed_side(repo, path, backend, frontend):
    base = git(repo, "rev-parse", "HEAD")
    commit(repo, path)

    assert scopes(repo, "pull_request", "dev", base) == (False, backend, frontend)


def test_file_moved_out_of_a_folder_counts_as_a_change_there(repo):
    commit(repo, "backend/app.py")
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "mv", "backend/app.py", "app.py")
    git(repo, "commit", "-q", "-m", "move")

    assert scopes(repo, "pull_request", "dev", base) == (False, True, False)


@pytest.mark.parametrize(("event", "base_branch"), [("pull_request", "main"), ("push", "")])
def test_main_runs_everything(repo, event, base_branch):
    assert scopes(repo, event, base_branch, "") == (True, True, True)
