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


def test_index_selection_from_symlinked_root(tmp_path):
    root = tmp_path / "real"
    root.mkdir()
    alias = tmp_path / "linked"
    alias.symlink_to(root, target_is_directory=True)
    git(root, "init", "-q")
    write(root, "selected.txt", "selected\n")
    write(root, "foreign.txt", "foreign\n")
    git(root, "add", "--", "selected.txt", "foreign.txt")
    before = (root / ".git/index").read_bytes()

    assert foreign_staged_paths(alias, ["selected.txt"]) == ("foreign.txt",)
    assert (root / ".git/index").read_bytes() == before


@pytest.mark.parametrize("site", ["terminal", "remote-report", "remote-projection", "next-turn"])
@pytest.mark.parametrize("case", ["selected", "foreign", "directory", "rename"])
def test_publication_commit_selection(repo, site, case, monkeypatch, capsys):
    from agentic_project_kit import next_turn_evidence, terminal_logging, transfer_remote_next

    selected = "docs/reports/terminal/selected.log"
    foreign = "docs/reports/terminal/earlier.log"
    write(repo, foreign, "baseline\n")
    git(repo, "add", "--", foreign)
    git(repo, "commit", "-qm", "baseline log")
    if case == "rename":
        git(repo, "mv", "--", foreign, selected)
    else:
        write(repo, selected, "candidate\n")
    if case == "foreign":
        write(repo, foreign, "unrelated change\n")
        git(repo, "add", "--", foreign)
    if case == "directory" or site == "next-turn":
        git(repo, "add", "--", selected)

    plan = next_turn_evidence.build_evidence_publish_plan(
        run_id="selected", local_terminal_log="unused.log", work_result="PASS", root=repo,
    )
    extras = []
    if site == "terminal":
        terminal_logging.write_latest_pointer(Path(selected))
        extras.append((repo / terminal_logging._latest_pointer()).relative_to(repo).as_posix())
    elif site == "remote-report":
        extras = ["owned.log", "target.txt"]
        for path in extras:
            write(repo, path, "order output\n")
        # The initial report commit explicitly includes these, even if staged already.
        git(repo, "add", "--", *extras)
    before = index_snapshot(repo)

    def push(*args, **kwargs):
        return SimpleNamespace(ok=True, pushed=True, returncode=0, as_json_data=lambda: {})

    if site == "terminal":
        monkeypatch.setattr(terminal_logging, "safe_push", push)
        success = terminal_logging.upload_terminal_output() == 0
        diagnostic = capsys.readouterr().out
    elif site == "next-turn":
        try:
            success = next_turn_evidence.commit_and_push_evidence(plan=plan, root=repo, push=False).committed
            diagnostic = ""
        except RuntimeError as error:
            success, diagnostic = False, str(error)
    else:
        monkeypatch.setattr(transfer_remote_next, "_safe_push", push)
        monkeypatch.setattr(
            transfer_remote_next, "_refresh_rule_ack",
            lambda root: transfer_remote_next._command(["git", "rev-parse", "HEAD"], root),
        )
        # Only the Remote-Next helpers accept a directory in lieu of a file selection.
        path = "docs/reports/terminal" if case == "directory" else selected
        if site == "remote-report":
            actions = transfer_remote_next._attempt_report_commit_ack_push(
                repo, branch="feature/test", paths=(path,), products={"owned": (extras[0],), "targets": (extras[1],)},
            )
        else:
            actions = transfer_remote_next._attempt_final_report_projection_commit_push(
                repo, branch="feature/test", paths=(path,),
            )
        success = actions["committed"]
        diagnostic = str(actions)

    if case in {"foreign", "rename"}:
        assert not success
        assert index_snapshot(repo) == before
        assert foreign in diagnostic
        assert "unstage them or include them in the selection" in diagnostic
    else:
        assert success, diagnostic
        actual = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").decode().splitlines()
        assert actual == sorted([selected, *extras])


def test_next_turn_checks_before_staging_or_writing_evidence(repo):
    from agentic_project_kit import next_turn_evidence

    write(repo, "source.log", "evidence\n")
    write(repo, "foreign source.txt", "unrelated change\n")
    git(repo, "add", "--", "foreign source.txt")
    before = index_snapshot(repo)

    with pytest.raises(RuntimeError, match="unstage them or include them in the selection"):
        next_turn_evidence.publish_and_stage_evidence(
            run_id="run", local_terminal_log=str(repo / "source.log"), work_result="PASS", root=repo,
        )

    assert index_snapshot(repo) == before
    assert not (repo / "docs/reports/terminal/run.log").exists()


@pytest.mark.parametrize("stage", ["report", "final-projection"])
def test_remote_next_reports_staging_refusal_as_a_block(repo, stage, monkeypatch):
    from agentic_project_kit import transfer_remote_next as remote

    snapshot = remote._git_snapshot(repo)
    outcome = remote.TransferRemoteNextRun(
        branch="feature/test",
        local_run=remote._blocked_local_run("fixture", (), snapshot),
        head=snapshot.head,
        result_status="PASS",
        returncode=0,
        next_action="done",
        report_path="",
        published_report_path="",
    )
    stored = []

    def record_report(root, data):
        stored.append(data.copy())

    def stage_foreign():
        write(repo, "foreign source.txt", "foreign\n")
        git(repo, "add", "--", "foreign source.txt")
        return index_snapshot(repo)

    if stage == "report":
        before = stage_foreign()
    else:
        before = None

        def stage_between_commits(*args, **kwargs):
            nonlocal before
            before = stage_foreign()
            return {"committed": True, "pushed": True}

        monkeypatch.setattr(remote, "_attempt_report_commit_ack_push", stage_between_commits)

    def unexpected_push(*args, **kwargs):
        pytest.fail("foreign staging must stop before push preflight")

    monkeypatch.setattr(remote, "_write_report_payloads", record_report)
    monkeypatch.setattr(remote, "_safe_push", unexpected_push)
    result = remote._write_remote_next_report(repo, outcome)

    assert result.result_status == "BLOCKED"
    assert result.returncode == 2
    assert result.reasons == ("foreign_staged_paths",)
    assert "foreign source.txt" in result.blocked_message
    assert stored[-1]["result_status"] == "BLOCKED"
    assert index_snapshot(repo) == before
