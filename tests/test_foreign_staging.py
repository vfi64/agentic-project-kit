from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from agentic_project_kit import agent_command_runner, transfer_repo_actions
from agentic_project_kit.evidence_commit_paths import commit_paths, foreign_staged_paths
from agentic_project_kit.evidence_finalize_log import finalize_log


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args])


def write(repo: Path, name: str, content: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    path = tmp_path.resolve()
    git(path, "init", "-q", "-b", "feature/test")
    git(path, "config", "user.name", "Fixture")
    git(path, "config", "user.email", "fixture@example.invalid")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "config", "core.hooksPath", "/dev/null")
    write(path, "foreign source.txt", "base\n")
    git(path, "add", "--", "foreign source.txt")
    git(path, "commit", "-qm", "baseline")
    monkeypatch.chdir(path)
    monkeypatch.setattr(agent_command_runner, "safe_push", lambda *a, **kw: SimpleNamespace(ok=True, returncode=0))
    return path


def run_commit(site, repo, selection, log_path):
    if site == "transfer":
        result = transfer_repo_actions.commit_paths("fixture", selection)
        return result.returncode == 0, result.stderr
    if site == "evidence":
        result = commit_paths(root=repo, paths=tuple(selection), message="fixture")
    elif site == "finalize":
        write(repo, "run.log", "fixture\n\n### RESULT: PASS ###\n")
        result = finalize_log(
            root=repo, run_log="run.log", remote_log=log_path, slice_name="fixture",
            scope="test index", mode_check="fixture", work="PASS", evidence="PASS",
            overall="PASS", remote_evidence="NOT_REQUIRED", pr="NONE", ci="not-required",
            merge="not-required", command_report="fixture", interpretation="fixture",
            safe_step="inspect result",
        )
    else:
        return agent_command_runner.stage_commit_push(list(map(Path, selection)), "fixture") == 0, ""
    return result.success, "\n".join(result.findings)


def index_snapshot(repo):
    return (
        (repo / ".git/index").read_bytes(),
        git(repo, "ls-files", "-s"),
        git(repo, "diff", "--cached"),
        git(repo, "rev-parse", "refs/heads/feature/test"),
    )


@pytest.mark.parametrize("site", ["transfer", "evidence", "finalize", "agent"])
@pytest.mark.parametrize("case", ["selected", "foreign", "directory", "rename"])
def test_commit_selection(repo, site, case, capsys):
    selected = "docs/reports/terminal/result.log"
    # Finalize only accepts a single log filename.
    selection = ["docs/reports/terminal"] if case == "directory" and site != "finalize" else [selected]
    if case == "rename":
        (repo / selected).parent.mkdir(parents=True)
        git(repo, "mv", "--", "foreign source.txt", selected)
    else:
        write(repo, selected, "selected\n")
    if case == "directory":
        git(repo, "add", "--", selected)
    if case == "foreign":
        write(repo, "foreign source.txt", "unrelated change\n")
        git(repo, "add", "--", "foreign source.txt")
    before = index_snapshot(repo)
    success, diagnostic = run_commit(site, repo, selection, selected)
    if case in {"foreign", "rename"}:
        assert not success
        assert before == index_snapshot(repo)
        diagnostic += capsys.readouterr().out
        assert "foreign source.txt" in diagnostic
        assert "unstage them or include them in the selection" in diagnostic
    else:
        assert success, diagnostic
        assert git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD") == f"{selected}\n".encode()


def test_agent_commit_with_no_selected_paths_refuses_every_staged_entry(repo, capsys):
    write(repo, "foreign source.txt", "unrelated change\n")
    git(repo, "add", "--", "foreign source.txt")
    before = index_snapshot(repo)

    assert agent_command_runner.stage_commit_push([], "fixture") == 1
    assert index_snapshot(repo) == before
    assert "foreign source.txt" in capsys.readouterr().out


def test_index_preflight_supports_unborn_branches_and_nul_delimited_paths(tmp_path):
    git(tmp_path, "init", "-q", "-b", "feature/test")
    write(tmp_path, "selected/item", "selected")
    write(tmp_path, "selected-other/line\nbreak", "foreign")
    git(tmp_path, "add", "--", ".")
    before = (tmp_path / ".git/index").read_bytes()

    assert foreign_staged_paths(tmp_path, ["selected/"]) == ("selected-other/line\nbreak",)
    assert foreign_staged_paths(tmp_path / "selected", ["."]) == ("selected-other/line\nbreak",)
    assert (tmp_path / ".git/index").read_bytes() == before
