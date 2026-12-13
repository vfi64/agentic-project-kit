from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from agentic_project_kit.transfer_pr_branch_state import detect_branch_no_content_diff


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=True)


@pytest.mark.parametrize("case,expected_rc,expected_ok", [
    ("same", 0, True), ("different", 1, True), ("invalid", 128, False),
])
def test_real_git_diff_exit_is_interpreted_by_its_contract(
    tmp_path: Path, case: str, expected_rc: int, expected_ok: bool,
) -> None:
    _git(tmp_path, "init", "--initial-branch=main")
    _git(tmp_path, "config", "user.name", "Fixture")
    _git(tmp_path, "config", "user.email", "fixture@example.invalid")
    (tmp_path / "file.txt").write_text("base\n")
    _git(tmp_path, "add", "file.txt")
    _git(tmp_path, "commit", "-m", "base")
    _git(tmp_path, "switch", "-c", "feature")
    if case == "different":
        (tmp_path / "file.txt").write_text("changed\n")
        _git(tmp_path, "commit", "-am", "change")

    def run(argv: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
        if argv[0] == "gh":
            return subprocess.CompletedProcess(argv, 0, "[]", "")
        return subprocess.run(argv, cwd=cwd, text=True, capture_output=True, check=False)

    result = detect_branch_no_content_diff(
        tmp_path, base="main", head="missing" if case == "invalid" else "feature", run=run,
    )
    diff = next(step for step in result.steps if step["name"] == "git-diff-base-head")
    assert diff["returncode"] == expected_rc
    assert diff["ok"] is expected_ok
    assert result.no_content_diff is (case == "same")
    assert result.blockers == (("git_diff_failed",) if case == "invalid" else ())
    # A failed base-ref probe must retain its normal failure semantics.
    missing_origin = next(step for step in result.steps if step["name"] == "resolve-base-ref:origin/main")
    assert missing_origin["ok"] is False
