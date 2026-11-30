from __future__ import annotations

from agentic_project_kit.evidence_commit_paths import foreign_staging_error
from agentic_project_kit.git_tag_sync import run_with_tag_sync

import json
import re
import shlex
import subprocess
import time
from dataclasses import dataclass, asdict
from pathlib import Path

import yaml

from agentic_project_kit.blocked_route import ROUTE_STATUSES, first_line, route_fields
from agentic_project_kit.chat_entrypoint_contract import ensure_command_reference_in_prompt
from agentic_project_kit.ci_readiness import TIMEOUT, WAITING
from agentic_project_kit.cli_executable import default_agentic_kit
from agentic_project_kit.dpa_current_handoff_lifecycle import (
    DEFAULT_READINESS_PATH,
    evaluate_current_handoff_lifecycle,
    render_current_handoff_lifecycle_result,
)
from agentic_project_kit.handoff_release_facts import sync_release_section
from agentic_project_kit.safe_push import SafePushResult
from agentic_project_kit.safe_push import safe_push
from agentic_project_kit.transfer_operation_monitor import MonitorDecision
from agentic_project_kit.transfer_operation_monitor import guard_branch
from agentic_project_kit.transfer_operation_monitor import guard_pr_create
from agentic_project_kit.transfer_operation_monitor import read_git_state
from agentic_project_kit.volatile_paths import RULE_ACK_DIRECTORY_PATH, is_rule_ack_path, normalize_status_path
from agentic_project_kit.workspace import KitConfig, Workspace, load_workspace
from agentic_project_kit.workspace_detection import is_external_manifest_workspace
from agentic_project_kit.external_projection_policy import uses_external_projection_v2
from agentic_project_kit.workspace_lock import acquire_workspace_lock, workspace_mutation_lock


@dataclass(frozen=True)
class RepoActionResult:
    action: str
    result_status: str
    returncode: int
    command: list[str]
    stdout: str
    stderr: str
    next_action: str
    # G3: the Kit command that resolves a BLOCKED/FAIL, and whether it may run again under the
    # consent already given (transient obstacles only; anything changing version, target commit
    # or paths asks again).
    next_command: str = ""
    next_command_autonomous: bool = False
    # G3 human marker: why a person has to act when no Kit command resolves the result.
    next_command_reason: str = ""

    def as_json_data(self) -> dict:
        data = asdict(self)
        if self.result_status in ROUTE_STATUSES:
            data.update(route_fields(
                self.next_command,
                autonomous=self.next_command_autonomous,
                reason=self.next_command_reason or self.next_action or first_line(self.stderr)
                or f"{self.action} ended {self.result_status} without an automatic Kit route.",
            ))
        return data


@dataclass(frozen=True)
class SuccessorPackageFreshnessCheck:
    findings: tuple[str, ...]
    notes: tuple[str, ...]
    ancestry_unknown: bool = False


@dataclass(frozen=True)
class PrMergeSafeContext:
    base_ref_name: str
    head_ref_name: str
    head_ref_oid: str
    state: str
    url: str


@dataclass(frozen=True)
class CommitState:
    full: str
    short: str
    subject: str


_LEGACY_WORKSPACE = Workspace(root=Path("."), config=KitConfig())


def _workspace_path_text(ws: Workspace, path: Path) -> str:
    try:
        return path.relative_to(ws.root).as_posix()
    except ValueError:
        return path.as_posix()


def _admin_refresh_paths(ws: Workspace) -> tuple[str, ...]:
    return (
        _workspace_path_text(ws, ws.dpa_current_handoff_acceptance_state_path()),
        _workspace_path_text(ws, ws.handoff_state_path()),
        _workspace_path_text(ws, ws.operational_handoff_state_path()),
        _workspace_path_text(ws, ws.status_path()),
        _workspace_path_text(ws, ws.handoff_file("CURRENT_HANDOFF.md")),
        _workspace_path_text(ws, ws.handoff_file("NEXT_CHAT_BOOTSTRAP.md")),
        _workspace_path_text(ws, ws.handoff_file("START_NEW_CHAT_PROMPT.md")),
        _workspace_path_text(ws, ws.package_file("execution_contract.json")),
        _workspace_path_text(ws, ws.package_file("source_manifest.json")),
        _workspace_path_text(ws, ws.package_file("successor_context.yaml")),
        _workspace_path_text(ws, ws.package_file("successor_prompt.md")),
        _workspace_path_text(ws, ws.package_file("validation_report.json")),
    )


def _successor_package_refresh_paths(ws: Workspace) -> tuple[str, ...]:
    return (
        *((".agentic/config.yaml", ".gitignore") if uses_external_projection_v2(ws.root) else ()),
        _workspace_path_text(ws, ws.handoff_file("NEXT_CHAT_BOOTSTRAP.md")),
        _workspace_path_text(ws, ws.handoff_file("START_NEW_CHAT_PROMPT.md")),
        _workspace_path_text(ws, ws.handoff_file("CLOSEOUT_BEFORE_CHAT_SWITCH_PROMPT.md")),
        _workspace_path_text(ws, ws.package_file("execution_contract.json")),
        _workspace_path_text(ws, ws.package_file("source_manifest.json")),
        _workspace_path_text(ws, ws.package_file("successor_context.yaml")),
        _workspace_path_text(ws, ws.package_file("successor_prompt.md")),
        _workspace_path_text(ws, ws.package_file("validation_report.json")),
    )


def _agentic_kit_command() -> str:
    return default_agentic_kit(Path("."))


def _safe_push_runner(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return _run(command, cwd=cwd)


def _safe_push_current_branch(
    *,
    branch: str,
    purpose: str,
    set_upstream: bool = True,
) -> SafePushResult:
    return safe_push(
        Path("."),
        target_branch=branch,
        purpose=purpose,
        set_upstream=set_upstream,
        run=_safe_push_runner,
    )



def _full_sha_guard(action: str, expected_head_sha: str) -> RepoActionResult | None:
    if len(expected_head_sha) != 40:
        completed = subprocess.CompletedProcess(
            [action, "--expected-head-sha"],
            2,
            "",
            "Expected full 40-character head SHA. Short SHAs are refused for guarded PR actions.\n",
        )
        return _result(action, [action, "--expected-head-sha"], completed, "Re-run with the full PR head SHA.")
    return None



def _resolve_pr_head_sha(pr_number: int, *, action: str) -> tuple[str, RepoActionResult | None]:
    command = ["gh", "pr", "view", str(pr_number), "--json", "headRefOid", "--jq", ".headRefOid"]
    completed = _run(command)
    if completed.returncode != 0:
        return "", _result(action, command, completed, "Inspect PR head SHA lookup failure before continuing.")

    head_sha = completed.stdout.strip()
    if len(head_sha) != 40:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Resolved PR head SHA is not a full 40-character SHA: {head_sha}\n",
        )
        return "", _result(action, command, bad, "Inspect PR head SHA lookup failure before continuing.")

    return head_sha, None


def _resolve_pr_merge_safe_context(
    pr_number: int,
    *,
    action: str,
) -> tuple[PrMergeSafeContext | None, RepoActionResult | None]:
    command = [
        "gh",
        "pr",
        "view",
        str(pr_number),
        "--json",
        "baseRefName,headRefName,headRefOid,state,url",
    ]
    completed = _run(command)
    if completed.returncode != 0:
        return None, _result(action, command, completed, "Inspect PR refs lookup failure before continuing.")

    try:
        data = json.loads(completed.stdout or "{}")
    except json.JSONDecodeError as exc:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Could not parse PR refs lookup JSON: {exc}\n",
        )
        return None, _result(action, command, bad, "Inspect PR refs lookup output before continuing.")

    if not isinstance(data, dict):
        bad = subprocess.CompletedProcess(command, 2, completed.stdout, "PR refs lookup did not return an object.\n")
        return None, _result(action, command, bad, "Inspect PR refs lookup output before continuing.")

    context = PrMergeSafeContext(
        base_ref_name=str(data.get("baseRefName") or ""),
        head_ref_name=str(data.get("headRefName") or ""),
        head_ref_oid=str(data.get("headRefOid") or ""),
        state=str(data.get("state") or ""),
        url=str(data.get("url") or ""),
    )
    if len(context.head_ref_oid) != 40:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Resolved PR head SHA is not a full 40-character SHA: {context.head_ref_oid}\n",
        )
        return None, _result(action, command, bad, "Inspect PR refs lookup failure before continuing.")
    return context, None


def _pr_state_lookup(pr_number: int, *, action: str) -> tuple[dict, RepoActionResult | None]:
    command = ["gh", "pr", "view", str(pr_number), "--json", "number,state,mergedAt,mergeCommit,headRefOid,url,title"]
    completed = _run(command)
    if completed.returncode != 0:
        return {}, _result(action, command, completed, "STATE=BLOCKED; NEXT=diagnose_pr_state_lookup")
    try:
        data = json.loads(completed.stdout or "{}")
    except json.JSONDecodeError as exc:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Could not parse PR state lookup JSON: {exc}\n",
        )
        return {}, _result(action, command, bad, "STATE=BLOCKED; NEXT=diagnose_pr_state_lookup")
    if not isinstance(data, dict):
        bad = subprocess.CompletedProcess(command, 2, completed.stdout, "PR state lookup did not return an object.\n")
        return {}, _result(action, command, bad, "STATE=BLOCKED; NEXT=diagnose_pr_state_lookup")
    return data, None


def _already_merged_pr_result(pr_number: int, *, action: str, command: list[str]) -> RepoActionResult | None:
    data, failure = _pr_state_lookup(pr_number, action=action)
    if failure is not None:
        return None
    if data.get("mergedAt") or str(data.get("state") or "").upper() == "MERGED":
        out = (
            "IDEMPOTENT_PR_RECOVERY\n"
            f"STATE=ALREADY_MERGED\n"
            f"PR={pr_number}\n"
            f"URL={data.get('url', '')}\n"
            f"MERGED_AT={data.get('mergedAt', '')}\n"
            "RESULT=PASS\n"
        )
        completed = subprocess.CompletedProcess(command, 0, out, "")
        return _result(action, command, completed, "STATE=ALREADY_MERGED; NEXT=run_post_merge_check_or_handoff_refresh")
    return None


def _existing_admin_refresh_pr(refresh_branch: str, *, action: str = "admin-refresh-pr") -> RepoActionResult | None:
    command = [
        "gh",
        "pr",
        "list",
        "--head",
        refresh_branch,
        "--state",
        "open",
        "--json",
        "number,url,headRefName,headRefOid,state,title",
    ]
    completed = _run(command)
    if completed.returncode != 0:
        return _result(action, command, completed, "Inspect existing admin refresh PR lookup failure.")

    try:
        prs = json.loads(completed.stdout or "[]")
    except json.JSONDecodeError as exc:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Could not parse existing admin refresh PR lookup JSON: {exc}\n",
        )
        return _result(action, command, bad, "Inspect existing admin refresh PR lookup output.")

    if not isinstance(prs, list):
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            "Existing admin refresh PR lookup did not return a JSON list.\n",
        )
        return _result(action, command, bad, "Inspect existing admin refresh PR lookup output.")

    if len(prs) > 1:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Multiple open admin refresh PRs found for branch {refresh_branch}.\n",
        )
        return _result(action, command, bad, "Resolve duplicate admin refresh PRs before continuing.")

    if not prs:
        return None

    pr = prs[0]
    number = pr.get("number", "")
    url = pr.get("url", "")
    head_ref_oid = pr.get("headRefOid", "")
    out = (
        "ADMIN_REFRESH_EXISTING_BRANCH_RECOVERY\n"
        f"refresh_branch={refresh_branch}\n"
        f"existing_pr={number}\n"
        f"head_ref_oid={head_ref_oid}\n"
        f"url={url}\n"
        "result=PASS\n"
    )
    ok = subprocess.CompletedProcess(command, 0, out, "")
    return _result(action, command, ok, "Run transfer pr-status on the existing admin refresh PR.")


def _existing_successor_package_refresh_pr(refresh_branch: str) -> RepoActionResult | None:
    command = [
        "gh",
        "pr",
        "list",
        "--head",
        refresh_branch,
        "--state",
        "open",
        "--json",
        "number,url,headRefName,headRefOid,state,title",
    ]
    completed = _run(command)
    if completed.returncode != 0:
        return _result(
            "successor-package-refresh-pr",
            command,
            completed,
            "Inspect existing successor package refresh PR lookup failure.",
        )

    try:
        prs = json.loads(completed.stdout or "[]")
    except json.JSONDecodeError as exc:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Could not parse existing successor package refresh PR lookup JSON: {exc}\n",
        )
        return _result(
            "successor-package-refresh-pr",
            command,
            bad,
            "Inspect existing successor package refresh PR lookup output.",
        )

    if not isinstance(prs, list):
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            "Existing successor package refresh PR lookup did not return a JSON list.\n",
        )
        return _result(
            "successor-package-refresh-pr",
            command,
            bad,
            "Inspect existing successor package refresh PR lookup output.",
        )

    if len(prs) > 1:
        bad = subprocess.CompletedProcess(
            command,
            2,
            completed.stdout,
            f"Multiple open successor package refresh PRs found for branch {refresh_branch}.\n",
        )
        return _result(
            "successor-package-refresh-pr",
            command,
            bad,
            "Resolve duplicate successor package refresh PRs before continuing.",
        )

    if not prs:
        return None

    pr = prs[0]
    out = (
        "SUCCESSOR_PACKAGE_REFRESH_EXISTING_BRANCH_RECOVERY\n"
        f"refresh_branch={refresh_branch}\n"
        f"existing_pr={pr.get('number', '')}\n"
        f"head_ref_oid={pr.get('headRefOid', '')}\n"
        f"url={pr.get('url', '')}\n"
        "result=PASS\n"
    )
    ok = subprocess.CompletedProcess(command, 0, out, "")
    return _result(
        "successor-package-refresh-pr",
        command,
        ok,
        "Run transfer pr-status on the existing successor package refresh PR.",
    )


def _run(command: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


# K5 (V3, release 1.3.0 B4): a concurrent git process (IDE, sync client, a finished hook) can hold
# .git/index.lock for a moment; transfer commit then failed on the first try. Five attempts, 2 s
# apart; every retry is logged in stderr. A lock that stays is BLOCKED with the rerun command.
INDEX_LOCK_RETRY_DELAYS_SECONDS = (2.0, 2.0, 2.0, 2.0)


def _is_index_lock_failure(completed: subprocess.CompletedProcess[str]) -> bool:
    return completed.returncode != 0 and "index.lock" in (completed.stderr or "")


def _run_index_retry(command: list[str]) -> subprocess.CompletedProcess[str]:
    return _run_index_retry_with(command, time.sleep)


def _run_index_retry_with(command: list[str], sleep) -> subprocess.CompletedProcess[str]:
    """Run a git index command; retry a bounded number of times only on an index.lock failure."""
    completed = _run(command)
    notes: list[str] = []
    for attempt, delay in enumerate(INDEX_LOCK_RETRY_DELAYS_SECONDS, start=2):
        if not _is_index_lock_failure(completed):
            break
        notes.append(f"KIT_INDEX_LOCK_RETRY attempt={attempt} after={delay:g}s command={command[:2]}\n")
        sleep(delay)
        completed = _run(command)
    if notes:
        completed = subprocess.CompletedProcess(
            completed.args, completed.returncode, completed.stdout, "".join(notes) + (completed.stderr or "")
        )
    return completed


def _index_lock_blocked(action: str, command: list[str], completed: subprocess.CompletedProcess[str], rerun: str) -> RepoActionResult:
    """The lock outlasted the bounded retry; nothing was committed."""
    return RepoActionResult(
        action=action,
        result_status="BLOCKED",
        returncode=completed.returncode,
        command=command,
        stdout=completed.stdout,
        stderr=completed.stderr,
        next_action="Another git process still holds .git/index.lock; let it finish, then rerun the same command.",
        next_command=rerun,
        next_command_autonomous=True,
    )  # KIT-CHK-INDEX-LOCK


def _result(action: str, command: list[str], completed: subprocess.CompletedProcess[str], next_action: str) -> RepoActionResult:
    status = "PASS" if completed.returncode == 0 else ("BLOCKED" if "TAG_SYNC_BLOCKED" in (completed.stderr or "") else "FAIL")
    return RepoActionResult(
        action=action,
        result_status=status,
        returncode=completed.returncode,
        command=command,
        stdout=completed.stdout,
        stderr=completed.stderr,
        next_action=next_action,
    )



def _is_refresh_only_successor_package_head(generated_head: str, current_head: str, ws: Workspace) -> bool | None:
    """Return true when commits after generated_head only touch refresh artifacts.

    Successor package files are generated before they are committed. Therefore a
    package-refresh commit naturally has validation_report.generated_head set to
    the parent commit rather than to the package-refresh commit itself. Treat
    that state as fresh only when the range since generated_head contains
    generated refresh artifacts and no product/source/governance code changes.
    """

    if not generated_head or not current_head or generated_head == current_head:
        return generated_head == current_head

    root = ws.root
    merge_base = _run(["git", "merge-base", "--is-ancestor", generated_head, current_head], cwd=root)
    if merge_base.returncode == 1:
        return False
    if merge_base.returncode != 0:
        return None

    diff = _run(["git", "diff", "--name-only", f"{generated_head}..{current_head}"], cwd=root)
    if diff.returncode != 0:
        return None

    changed = {line.strip() for line in diff.stdout.splitlines() if line.strip()}
    if not changed:
        return True

    fixed_refresh_paths = set(_admin_refresh_paths(ws))
    fixed_refresh_paths.add(_workspace_path_text(ws, ws.handoff_file("CLOSEOUT_BEFORE_CHAT_SWITCH_PROMPT.md")))
    fixed_refresh_paths.add(_workspace_path_text(ws, ws.dpa_current_handoff_acceptance_state_path()))
    package_prefix = _workspace_path_text(ws, ws.handoff_packages_latest()) + "/"

    def allowed(path: str) -> bool:
        return (
            path in fixed_refresh_paths
            or path.startswith(package_prefix)
            or path.startswith(ws.post_pr_successor_chat_handoff_prefix())
        )

    return all(allowed(path) for path in changed)



def _successor_package_freshness_check(repo_root: Path | None = None) -> SuccessorPackageFreshnessCheck:
    """Return deterministic successor handoff package freshness state."""

    root = repo_root or Path.cwd()
    ws = load_workspace(root)
    if uses_external_projection_v2(root):
        from agentic_project_kit.external_handoff_projection import check_projection
        projection = check_projection(root)
        if projection["status"] == "PASS":
            return SuccessorPackageFreshnessCheck(findings=(), notes=(
                "successor_package_identity_model=content_projection_v2",
                f"successor_package_input_digest={projection['input_digest']}",
                "successor_package_freshness=PASS", "successor_package_integrity=PASS",
            ))
        return SuccessorPackageFreshnessCheck(findings=(
            f"{projection['code']}: {projection.get('message', '')}; "
            f"changed_inputs={projection.get('changed_inputs', [])}; "
            f"differing_paths={projection.get('differing_paths', [])}; "
            f"route={projection['migration_route']}",
        ), notes=())
    findings: list[str] = []
    notes: list[str] = []

    def read(path: Path) -> str:
        rel = _workspace_path_text(ws, path)
        if not path.exists():
            findings.append(f"missing {rel}")
            return ""
        return path.read_text(encoding="utf-8", errors="replace")

    package_root = ws.handoff_packages_latest()
    canonical_start_prompt = ws.handoff_file("START_NEW_CHAT_PROMPT.md")
    project_markers = [
        ws.agentic_root(),
        ws.source_root(),
        ws.pyproject_path(),
    ]
    if not package_root.exists() and not canonical_start_prompt.exists() and not all(marker.exists() for marker in project_markers):
        return SuccessorPackageFreshnessCheck(findings=(), notes=())

    head = _run(["git", "rev-parse", "HEAD"]).stdout.strip()

    validation_text = read(ws.package_file("validation_report.json"))
    execution_text = read(ws.package_file("execution_contract.json"))
    successor_prompt = read(ws.package_file("successor_prompt.md"))
    start_prompt = read(ws.handoff_file("START_NEW_CHAT_PROMPT.md"))

    try:
        validation = json.loads(validation_text) if validation_text else {}
    except json.JSONDecodeError as exc:
        findings.append(f"invalid validation_report.json: {exc}")
        validation = {}

    if validation.get("status") != "PASS":
        findings.append("validation_report.json status is not PASS")
    generated_head = str(validation.get("generated_head") or "")
    ancestry_unknown = False
    if head and generated_head:
        if generated_head == head:
            notes.extend(
                [
                    "successor_package_head_status=exact",
                    "successor_package_identity_model=exact",
                    f"successor_package_current_head={head}",
                ]
            )
        else:
            refresh_only = _is_refresh_only_successor_package_head(generated_head, head, ws)
            if refresh_only is True:
                notes.extend(
                    [
                        "successor_package_head_status=refresh_only_descendant",
                        "successor_package_identity_model=refresh_only_descendant",
                        "successor_package_final_head_authority=post_merge_freshness_evidence",
                        f"successor_package_generated_head={generated_head}",
                        f"successor_package_current_head={head}",
                    ]
                )
            elif refresh_only is None:
                ancestry_unknown = True
                notes.extend(
                    [
                        "successor_package_head_status=ancestry_unknown",
                        f"successor_package_generated_head={generated_head}",
                        f"successor_package_current_head={head}",
                        "successor_package_ancestry_hint=check_local_git_history_including_shallow_clone",
                    ]
                )
            else:
                findings.append("validation_report.json generated_head does not match HEAD or refresh-only ancestry")

    try:
        execution_contract = json.loads(execution_text) if execution_text else {}
    except json.JSONDecodeError as exc:
        findings.append(f"invalid execution_contract.json: {exc}")
        execution_contract = {}

    if execution_contract.get("kind") != "successor_execution_contract":
        findings.append("execution_contract.json kind is not successor_execution_contract")

    rules = execution_contract.get("rules", [])
    if not isinstance(rules, list):
        rules = []
    rule_ids = {rule.get("rule_id") for rule in rules if isinstance(rule, dict)}
    required = {
        "local-copy-paste-protocol",
        "strict-start-decision",
        "protected-file-preservation",
        "bootstrap_acceptance_gate",
    }
    missing = sorted(required - rule_ids)
    if missing:
        findings.append("execution_contract.json missing rule IDs: " + ", ".join(missing))

    combined = "\n".join([successor_prompt, start_prompt, execution_text])
    required_bootstrap_needles = [
        "Zusätzliche Startbremse nach dem Bootstrap",
        "Übergabe akzeptiert, keine Admin-Arbeit nötig",
    ]
    if is_external_manifest_workspace(root):
        required_bootstrap_needles.extend(
            [
                "validation_report.json PASS",
                "execution_contract.json",
            ]
        )
    else:
        required_bootstrap_needles.append("RESULT=NEW_CHAT_BOOTSTRAP_DONE")

    for needle in required_bootstrap_needles:
        if needle not in combined:
            findings.append(f"successor handoff package missing bootstrap acceptance marker: {needle}")

    if "\\n## Operational documentation refresh state" in combined or "\\n\\n## Operational documentation refresh state" in combined:
        findings.append("successor handoff package contains literal newline artifacts")

    return SuccessorPackageFreshnessCheck(
        findings=tuple(findings), notes=tuple(notes), ancestry_unknown=ancestry_unknown
    )


def _successor_package_freshness_findings(repo_root: Path | None = None) -> list[str]:
    """Return deterministic successor handoff package freshness findings."""

    return list(_successor_package_freshness_check(repo_root).findings)


def _successor_package_freshness_notes(repo_root: Path | None = None) -> list[str]:
    """Return machine-readable successor handoff package freshness evidence lines."""

    return list(_successor_package_freshness_check(repo_root).notes)


def _successor_package_freshness_summary() -> str:
    check = _successor_package_freshness_check()
    if check.ancestry_unknown:
        return "successor package ancestry unknown"
    if not check.findings:
        return "successor package fresh"
    return "successor package stale: " + "; ".join(check.findings)


def final_signal(result: RepoActionResult) -> str:
    return "d" if result.result_status == "PASS" and result.returncode == 0 else "f"


def _summary_rule(label: str, *, end: bool = False) -> str:
    side = " END SUMMARY " if end else f" {label} "
    width = 80
    remaining = max(width - len(side), 0)
    left = remaining // 2
    right = remaining - left
    return "*" * left + side + "*" * right


def _summary_line(label: str, value: object, *, indent: int = 0) -> str:
    prefix = " " * indent
    text = "" if value is None else str(value)
    return f"{prefix}{label}:".ljust(24) + text


def _compact_output_label(value: str, *, max_lines: int = 8) -> list[str]:
    lines = [line for line in value.rstrip().splitlines() if line.strip()]
    if not lines:
        return ["none"]
    if len(lines) <= max_lines:
        return lines
    return [*lines[:max_lines], f"... truncated {len(lines) - max_lines} more line(s); use --json for full output"]


def result_terminal(result: RepoActionResult) -> str:
    signal = final_signal(result)
    lines = [
        _summary_rule("START SUMMARY"),
        f"TRANSFER_{result.action.upper().replace('-', '_')}",
        "",
        _summary_line("STATE", result.result_status),
        _summary_line("RETURNCODE", result.returncode),
        "",
        "COMMAND",
        _summary_line("- ACTION", result.action),
        _summary_line("- ARGV", " ".join(result.command)),
        "",
    ]

    stdout_lines = _compact_output_label(result.stdout)
    stderr_lines = _compact_output_label(result.stderr)
    if stdout_lines != ["none"]:
        lines.append("STDOUT")
        lines.extend(_summary_line("- LINE", item) for item in stdout_lines)
        lines.append("")
    if stderr_lines != ["none"]:
        lines.append("STDERR")
        lines.extend(_summary_line("- LINE", item) for item in stderr_lines)
        lines.append("")

    route = result.as_json_data()
    if route.get("next_command_kind"):
        lines.append(_summary_line("NEXT_COMMAND_KIND", str(route["next_command_kind"])))
    if result.next_command:
        lines.append(_summary_line("NEXT_COMMAND", result.next_command))
        lines.append(_summary_line("NEXT_COMMAND_AUTONOMOUS", "yes" if result.next_command_autonomous else "no"))
    elif route.get("next_command_reason"):
        lines.append(_summary_line("NEXT_COMMAND_REASON", first_line(route["next_command_reason"])))
    lines.extend(
        [
            _summary_line("NEXT", result.next_action),
            _summary_line("CHAT_REPLY", f"{signal} | NEXT={result.next_action}"),
            _summary_rule("END SUMMARY", end=True),
        ]
    )
    return "\n".join(lines)


def _monitor_block_result(
    *,
    action: str,
    command_kind: str,
    required_branch: str,
    monitor,
    next_action: str,
) -> RepoActionResult:
    completed = subprocess.CompletedProcess(
        ["transfer-monitor", command_kind, "--branch", required_branch],
        2,
        "",
        (
            f"Transfer operation monitor blocked {command_kind}: "
            f"{monitor.reason}; actual_branch={monitor.actual_branch}; "
            f"required_branch={monitor.required_branch}\n"
        ),
    )
    return _result(action, list(completed.args), completed, next_action)



def _recover_known_volatile_branch_switch_block(
    *,
    command_kind: str,
    required_branch: str,
    monitor,
    allow_main_mutation: bool,
    auto_switch: bool = True,
):
    if monitor.reason != "dirty_worktree_blocks_branch_switch":
        return monitor

    repair_command = [
        _agentic_kit_command(),
        "transfer",
        "normalize-session",
        "--repair-known-volatile",
    ]
    repair = _run(repair_command)
    if repair.returncode != 0:
        return monitor

    return guard_branch(
        command_kind=command_kind,
        required_branch=required_branch,
        allow_main_mutation=allow_main_mutation,
        auto_switch=auto_switch,
    )


def _pr_merge_safe_block(
    *,
    reason: str,
    actual_branch: str,
    required_branch: str,
    details: str = "",
) -> RepoActionResult:
    message = (
        "Transfer operation monitor blocked pr-merge-safe: "
        f"{reason}; actual_branch={actual_branch}; required_branch={required_branch}"
    )
    if details:
        message = f"{message}; {details}"
    completed = subprocess.CompletedProcess(
        ["transfer-monitor", "pr-merge-safe", "--branch", required_branch],
        2,
        "",
        f"{message}\n",
    )
    return _result(
        "pr-merge-safe",
        list(completed.args),
        completed,
        "Inspect transfer operation monitor block before merging PR.",
    )


def _repair_known_volatile_before_pr_merge_safe() -> bool:
    repair_command = [
        _agentic_kit_command(),
        "transfer",
        "normalize-session",
        "--repair-known-volatile",
    ]
    repair = _run(repair_command)
    return repair.returncode == 0


def _guard_pr_merge_safe_execution_context(
    *,
    context: PrMergeSafeContext,
    expected_head_sha: str,
    main_branch: str,
) -> RepoActionResult | None:
    state = read_git_state(".")
    if state.dirty_status and _repair_known_volatile_before_pr_merge_safe():
        state = read_git_state(".")

    required_branch = f"{main_branch} or {context.head_ref_name or '<pr-head>'}"
    if state.dirty_status:
        return _pr_merge_safe_block(
            reason="dirty_worktree_blocks_pr_merge_safe",
            actual_branch=state.branch,
            required_branch=required_branch,
        )

    if state.branch == main_branch:
        return None

    if context.head_ref_name and state.branch == context.head_ref_name:
        if state.head != expected_head_sha:
            return _pr_merge_safe_block(
                reason="local_pr_branch_head_mismatch",
                actual_branch=state.branch,
                required_branch=context.head_ref_name,
                details=f"actual_head={state.head}; expected_head={expected_head_sha}",
            )
        return None

    monitor = guard_branch(
        command_kind="pr-merge-safe",
        required_branch=main_branch,
        allow_main_mutation=True,
        auto_switch=True,
    )
    if monitor.decision == MonitorDecision.BLOCK:
        monitor = _recover_known_volatile_branch_switch_block(
            command_kind="pr-merge-safe",
            required_branch=main_branch,
            monitor=monitor,
            allow_main_mutation=True,
            auto_switch=True,
        )
    if monitor.decision == MonitorDecision.BLOCK:
        return _monitor_block_result(
            action="pr-merge-safe",
            command_kind="pr-merge-safe",
            required_branch=main_branch,
            monitor=monitor,
            next_action="Inspect transfer operation monitor block before merging PR.",
        )
    return None


def _verify_current_branch(action: str, expected_branch: str, *, command: list[str]) -> RepoActionResult | None:
    branch_command = ["git", "branch", "--show-current"]
    branch_completed = _run(branch_command)
    if branch_completed.returncode != 0:
        return _result(action, branch_command, branch_completed, "Inspect repository branch state.")

    actual_branch = branch_completed.stdout.strip()
    if actual_branch != expected_branch:
        completed = subprocess.CompletedProcess(
            command,
            2,
            branch_completed.stdout,
            (
                f"Refusing to continue {action} because the current branch drifted: "
                f"expected {expected_branch}, got {actual_branch}\n"
            ),
        )
        return _result(action, command, completed, "Inspect branch drift before continuing.")
    return None


def _remote_mutation_preflight(
    *,
    action: str,
    mutation: str,
    required_branch: str = "",
) -> RepoActionResult | None:
    command = ["remote-preflight", mutation]
    if required_branch:
        branch_command = ["git", "branch", "--show-current"]
        branch_completed = _run(branch_command)
        if branch_completed.returncode != 0:
            return _result(action, branch_command, branch_completed, "STATE=BLOCKED; NEXT=diagnose_branch_state")

        actual_branch = branch_completed.stdout.strip()
        if actual_branch != required_branch:
            completed = subprocess.CompletedProcess(
                command,
                2,
                branch_completed.stdout,
                (
                    "Remote mutation preflight blocked mutation due to branch drift: "
                    f"mutation={mutation}; expected_branch={required_branch}; actual_branch={actual_branch}\n"
                ),
            )
            return _result(action, command, completed, "STATE=REMOTE_DRIFT; NEXT=sync_or_regenerate_command")

    remote_command = ["git", "ls-remote", "--exit-code", "origin", "HEAD"]
    remote_completed = _run(remote_command)
    if remote_completed.returncode != 0:
        completed = subprocess.CompletedProcess(
            command,
            2,
            remote_completed.stdout,
            (
                "Remote mutation preflight could not verify origin reachability: "
                f"mutation={mutation}\n"
                + remote_completed.stderr
            ),
        )
        return _result(action, command, completed, "STATE=REMOTE_UNREACHABLE; NEXT=retry_remote_check_later")
    return None


def _branch_create_preflight(branch: str, start_point: str, command: list[str]) -> RepoActionResult | None:
    state = read_git_state(Path("."))
    if state.dirty_status:
        completed = subprocess.CompletedProcess(
            command,
            2,
            "",
            (
                "Transfer operation monitor blocked branch-create because the worktree "
                "is dirty before branch creation.\n"
                f"{state.dirty_status}\n"
            ),
        )
        return _result("branch-create", command, completed, "Clean or preserve local changes before creating a branch.")

    if not start_point.strip():
        completed = subprocess.CompletedProcess(
            command,
            2,
            "",
            "Branch start point is empty.\n",
        )
        return _result("branch-create", command, completed, "Choose an explicit branch, tag, or commit start point.")

    resolve_command = ["git", "rev-parse", "--verify", f"{start_point}^{{commit}}"]
    resolved = _run(resolve_command)
    if resolved.returncode != 0:
        completed = subprocess.CompletedProcess(
            command,
            2,
            resolved.stdout,
            (
                f"Branch start point does not resolve to a commit: {start_point}\n"
                + resolved.stderr
            ),
        )
        return _result("branch-create", command, completed, "Fetch or choose a resolvable branch, tag, or commit start point.")

    return None


def branch_create(branch: str, *, start_point: str = "main", push: bool = False) -> RepoActionResult:
    with workspace_mutation_lock(Path("."), 'branch_create'):
        command = ["git", "switch", "-c", branch, start_point]
        preflight = _branch_create_preflight(branch, start_point, command)
        if preflight is not None:
            return preflight

        completed = _run(command)
        if completed.returncode != 0:
            return _result("branch-create", command, completed, "Inspect branch state before continuing.")

        drift = _verify_current_branch("branch-create", branch, command=command)
        if drift is not None:
            return drift

        if push:
            preflight = _remote_mutation_preflight(
                action="branch-create",
                mutation="push-new-branch",
            )
            if preflight is not None:
                return preflight
            pushed = _safe_push_current_branch(
                branch=branch,
                purpose="transfer branch-create publish new branch",
            )
            push_command = list(pushed.command)
            if not pushed.ok:
                return _result(
                    "branch-create",
                    push_command,
                    pushed.as_completed_process(),
                    "Inspect safe push block or branch push failure before continuing.",
                )
            drift = _verify_current_branch("branch-create", branch, command=push_command)
            if drift is not None:
                return drift
            remote_drift = _verify_remote_branch_matches_local(
                action="branch-create",
                branch=branch,
                command=push_command,
                next_action="Resolve remote branch mismatch before continuing with queued work.",
            )
            if remote_drift is not None:
                return remote_drift
            return _result("branch-create", push_command, pushed, "Run transfer state or continue with queued work.")

        return _result("branch-create", command, completed, "Run transfer state or continue with queued work.")


def branch_switch(branch: str, *, pull: bool = False) -> RepoActionResult:
    with workspace_mutation_lock(Path("."), "branch_switch"):
        monitor = guard_branch(
            command_kind="branch-switch",
            required_branch=branch,
            allow_main_mutation=True,
            auto_switch=True,
        )
        if monitor.decision == MonitorDecision.BLOCK:
            return _monitor_block_result(
                action="branch-switch",
                command_kind="branch-switch",
                required_branch=branch,
                monitor=monitor,
                next_action="Inspect transfer operation monitor block before switching branch.",
            )

        command = ["git", "switch", branch]
        completed = _run(command)
        if completed.returncode != 0:
            return _result("branch-switch", command, completed, "Inspect branch state before continuing.")

        drift = _verify_current_branch("branch-switch", branch, command=command)
        if drift is not None:
            return drift

        if pull:
            pull_command = ["git", "pull", "--ff-only", "origin", branch]
            pulled = run_with_tag_sync(pull_command, runner=_run)
            if pulled.returncode != 0:
                return _result("branch-switch", pull_command, pulled, "Inspect pull failure before continuing.")
            drift = _verify_current_branch("branch-switch", branch, command=pull_command)
            if drift is not None:
                return drift
            return _result("branch-switch", pull_command, pulled, "Run transfer state or continue with queued work.")

        return _result("branch-switch", command, completed, "Run transfer state or continue with queued work.")


def _current_branch_result(action: str = "commit") -> tuple[str, RepoActionResult | None]:
    branch_command = ["git", "branch", "--show-current"]
    branch_completed = _run(branch_command)
    if branch_completed.returncode != 0:
        return "", _result(
            action,
            branch_command,
            branch_completed,
            "Inspect repository branch state before committing.",
        )
    return branch_completed.stdout.strip(), None


def _main_commit_refusal(message: str) -> RepoActionResult:
    completed = subprocess.CompletedProcess(
        ["git", "commit", "-m", message],
        2,
        "",
        "Refusing to commit directly on main. Use a branch or pass --allow-main explicitly.\n",
    )
    return _result("commit", completed.args, completed, "Create a feature/admin branch before committing.")


def _rule_ack_commit_refusal(paths: list[str], blocked_paths: list[str]) -> RepoActionResult:
    completed = subprocess.CompletedProcess(
        ["git", "add", *paths],
        2,
        "",
        (
            "Refusing to commit volatile rule acknowledgement path(s): "
            + ", ".join(blocked_paths)
            + "\n"
        ),
    )
    return _result(
        "commit",
        list(completed.args),
        completed,
        "Remove rule acknowledgement paths from the commit selection; they are runtime state.",
    )


def _selection_may_include_rule_ack(path: str) -> bool:
    normalized = normalize_status_path(path)
    if normalized in {"", "."}:
        return True
    return (
        is_rule_ack_path(normalized)
        or normalized == ".agentic"
        or RULE_ACK_DIRECTORY_PATH.startswith(f"{normalized}/")
    )


def _selection_includes_dirty_rule_ack_state(paths: list[str]) -> bool:
    if not any(_selection_may_include_rule_ack(path) for path in paths):
        return False
    status = _run(["git", "status", "--short", "--untracked-files=all", "--", RULE_ACK_DIRECTORY_PATH])
    return bool(status.stdout.strip())


def commit_paths(message: str, paths: list[str], *, allow_main: bool = False, required_branch: str = "") -> RepoActionResult:
    with acquire_workspace_lock(Path("."), "commit_paths"):
        return _commit_paths_unlocked(
            message,
            paths,
            allow_main=allow_main,
            required_branch=required_branch,
        )


def _commit_paths_unlocked(
    message: str,
    paths: list[str],
    *,
    allow_main: bool = False,
    required_branch: str = "",
) -> RepoActionResult:
    if not paths:
        completed = subprocess.CompletedProcess(["git", "add"], 2, "", "No paths supplied.\n")
        return _result("commit", ["git", "add"], completed, "Provide explicit paths for commit.")
    rule_ack_paths = [path for path in paths if is_rule_ack_path(path)]
    if rule_ack_paths:
        return _rule_ack_commit_refusal(paths, rule_ack_paths)
    if _selection_includes_dirty_rule_ack_state(paths):
        return _rule_ack_commit_refusal(paths, [RULE_ACK_DIRECTORY_PATH])

    if required_branch:
        monitor = guard_branch(
            command_kind="commit",
            required_branch=required_branch,
            allow_main_mutation=allow_main,
            auto_switch=True,
        )
        if monitor.decision == MonitorDecision.BLOCK:
            return _monitor_block_result(
                action="commit",
                command_kind="commit",
                required_branch=required_branch,
                monitor=monitor,
                next_action="Inspect transfer operation monitor block before committing.",
            )

    branch_before_add, branch_error = _current_branch_result()
    if branch_error is not None:
        return branch_error

    if branch_before_add == "main" and not allow_main:
        return _main_commit_refusal(message)

    if required_branch and branch_before_add != required_branch:
        completed = subprocess.CompletedProcess(
            ["transfer-monitor", "commit", "--branch", required_branch],
            2,
            "",
            (
                "Transfer operation monitor branch mismatch before commit: "
                f"actual_branch={branch_before_add}; required_branch={required_branch}\n"
            ),
        )
        return _result(
            "commit",
            list(completed.args),
            completed,
            "Inspect transfer operation monitor branch mismatch before committing.",
        )

    staging_error = foreign_staging_error(Path("."), paths)
    if staging_error:
        command = ["git", "diff", "--cached", "--name-only", "--no-renames", "-z"]
        completed = subprocess.CompletedProcess(command, 2, "", staging_error + "\n")
        return _result("commit", command, completed, "Inspect staged paths before committing.")

    add_command = ["git", "add", *paths]
    rerun = shlex.join(["agentic-kit", "transfer", "commit", "--message", message,
                        *[arg for path in paths for arg in ("--path", path)],
                        *(["--branch", required_branch] if required_branch else [])])
    added = _run_index_retry(add_command)
    if _is_index_lock_failure(added):
        return _index_lock_blocked("commit", add_command, added, rerun)
    if added.returncode != 0:
        return _result("commit", add_command, added, "Inspect path list and worktree before continuing.")

    branch_before_commit, branch_error = _current_branch_result()
    if branch_error is not None:
        return branch_error

    if branch_before_commit != branch_before_add:
        completed = subprocess.CompletedProcess(
            ["git", "commit", "-m", message],
            2,
            "",
            (
                "Refusing to commit because the current branch changed during transfer commit: "
                f"{branch_before_add} -> {branch_before_commit}\n"
            ),
        )
        return _result(
            "commit",
            completed.args,
            completed,
            "Inspect branch drift before committing.",
        )

    if branch_before_commit == "main" and not allow_main:
        return _main_commit_refusal(message)

    commit_command = ["git", "commit", "-m", message]
    committed = _run_index_retry(commit_command)
    if _is_index_lock_failure(committed):
        return _index_lock_blocked("commit", commit_command, committed, rerun)
    return _result("commit", commit_command, committed, "Push current branch or inspect status.")


def push_current(*, required_branch: str = "") -> RepoActionResult:
    with acquire_workspace_lock(Path("."), "push_current"):
        return _push_current_unlocked(required_branch=required_branch)


def _push_current_unlocked(*, required_branch: str = "") -> RepoActionResult:
    if required_branch:
        monitor = guard_branch(
            command_kind="push-current",
            required_branch=required_branch,
            allow_main_mutation=False,
            auto_switch=True,
        )
        if monitor.decision == MonitorDecision.BLOCK:
            completed = subprocess.CompletedProcess(
                ["transfer-monitor", "push-current", "--branch", required_branch],
                2,
                "",
                (
                    "Transfer operation monitor blocked push-current: "
                    f"{monitor.reason}; actual_branch={monitor.actual_branch}; "
                    f"required_branch={monitor.required_branch}\n"
                ),
            )
            return _result(
                "push-current",
                list(completed.args),
                completed,
                "Inspect transfer operation monitor block before pushing.",
            )

    branch_completed = _run(["git", "branch", "--show-current"])
    if branch_completed.returncode != 0:
        return _result("push-current", ["git", "branch", "--show-current"], branch_completed, "Inspect repository state.")
    branch = branch_completed.stdout.strip()
    if not branch:
        command = ["safe-push", "push-current", "--branch", "UNKNOWN"]
        completed = subprocess.CompletedProcess(command, 2, "", "No current branch detected.\n")
        return _result("push-current", command, completed, "Switch to a named branch first.")

    if branch == "main":
        completed = subprocess.CompletedProcess(
            ["transfer-monitor", "push-current", "--branch", branch],
            2,
            "",
            (
                "Transfer operation monitor blocked push-current: "
                "main_mutation_not_allowed; actual_branch=main; required_branch=main\n"
            ),
        )
        return _result(
            "push-current",
            list(completed.args),
            completed,
            "Switch to a feature/admin branch before pushing.",
        )

    if required_branch and branch != required_branch:
        completed = subprocess.CompletedProcess(
            ["transfer-monitor", "push-current", "--branch", required_branch],
            2,
            "",
            (
                "Transfer operation monitor branch mismatch after guard: "
                f"actual_branch={branch}; required_branch={required_branch}\n"
            ),
        )
        return _result(
            "push-current",
            list(completed.args),
            completed,
            "Inspect transfer operation monitor branch mismatch before pushing.",
        )

    preflight = _remote_mutation_preflight(
        action="push-current",
        mutation="push-current",
    )
    if preflight is not None:
        return preflight

    pushed = _safe_push_current_branch(
        branch=branch,
        purpose="transfer push-current publish branch",
    )
    command = list(pushed.command)
    if not pushed.ok:
        return _result(
            "push-current",
            command,
            pushed.as_completed_process(),
            "Inspect safe push block or push failure before continuing.",
        )

    drift = _verify_current_branch("push-current", branch, command=command)
    if drift is not None:
        return drift

    remote_drift = _verify_remote_branch_matches_local(
        action="push-current",
        branch=branch,
        command=command,
        next_action="Resolve remote branch mismatch before creating or updating a PR.",
    )
    if remote_drift is not None:
        return remote_drift

    return _result("push-current", command, pushed.as_completed_process(), "Create or inspect pull request.")


def _remote_head_sha(head: str) -> tuple[str, subprocess.CompletedProcess[str]]:
    command = ["git", "ls-remote", "--exit-code", "--heads", "origin", head]
    completed = _run(command)
    if completed.returncode != 0:
        return "", completed
    for line in completed.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == f"refs/heads/{head}":
            return parts[0], completed
    return "", subprocess.CompletedProcess(command, 2, completed.stdout, f"Remote branch origin/{head} was not found.\n")


def _remote_branch_is_ancestor_of_local(remote_sha: str, local_head: str) -> tuple[bool, subprocess.CompletedProcess[str]]:
    command = ["git", "merge-base", "--is-ancestor", remote_sha, local_head]
    completed = _run(command)
    return completed.returncode == 0, completed


def _verify_remote_branch_matches_local(
    *,
    action: str,
    branch: str,
    command: list[str],
    next_action: str,
) -> RepoActionResult | None:
    local_command = ["git", "rev-parse", "HEAD"]
    local_completed = _run(local_command)
    if local_completed.returncode != 0:
        return _result(action, local_command, local_completed, "Inspect local HEAD before verifying remote branch.")
    local_head = local_completed.stdout.strip()
    remote_sha, remote_completed = _remote_head_sha(branch)
    if remote_completed.returncode != 0 or not remote_sha:
        completed = subprocess.CompletedProcess(
            remote_completed.args,
            2,
            remote_completed.stdout,
            (
                f"Remote branch origin/{branch} could not be verified after push.\n"
                f"{remote_completed.stderr}"
            ),
        )
        return _result(action, list(completed.args), completed, "Inspect remote branch verification before continuing.")
    if remote_sha != local_head:
        completed = subprocess.CompletedProcess(
            command,
            2,
            remote_completed.stdout,
            (
                f"Remote branch origin/{branch} does not match local HEAD after push. "
                f"remote={remote_sha}; local={local_head}.\n"
            ),
        )
        return _result(action, command, completed, next_action)
    return None


def ensure_remote_head(
    head: str,
    *,
    auto_push: bool = True,
    action: str = "ensure-remote-head",
) -> RepoActionResult:
    mutation_lock_contract = "workspace_mutation_lock"
    _ = mutation_lock_contract
    """Verify that the remote head branch exists and matches local HEAD.

    This is intentionally stricter than a successful `gh pr create`: PR creation
    must not rely on a stale or missing remote branch and must never silently
    force-push divergent remote state.
    """

    branch_command = ["git", "branch", "--show-current"]
    branch_completed = _run(branch_command)
    if branch_completed.returncode != 0:
        return _result(action, branch_command, branch_completed, "Inspect repository branch state.")
    branch = branch_completed.stdout.strip()
    if branch != head:
        completed = subprocess.CompletedProcess(
            branch_command,
            2,
            branch_completed.stdout,
            f"Current branch {branch!r} does not match PR head {head!r}.\n",
        )
        return _result(action, branch_command, completed, "Switch to the PR head branch before creating a PR.")

    local_command = ["git", "rev-parse", "HEAD"]
    local_completed = _run(local_command)
    if local_completed.returncode != 0:
        return _result(action, local_command, local_completed, "Inspect local HEAD before creating a PR.")
    local_head = local_completed.stdout.strip()

    remote_sha, remote_completed = _remote_head_sha(head)
    auto_pushed = False
    if not remote_sha:
        if not auto_push:
            completed = subprocess.CompletedProcess(
                remote_completed.args,
                2,
                remote_completed.stdout,
                f"Remote branch origin/{head} is missing and auto-push is disabled.\n{remote_completed.stderr}",
            )
            return _result(action, list(completed.args), completed, "Push the branch through transfer push-current before creating a PR.")

        push_result = push_current(required_branch=head)
        if push_result.returncode != 0:
            completed = subprocess.CompletedProcess(
                push_result.command,
                push_result.returncode,
                push_result.stdout,
                push_result.stderr,
            )
            return _result(action, push_result.command, completed, "Inspect push-current failure before creating a PR.")
        auto_pushed = True

        local_completed = _run(local_command)
        if local_completed.returncode != 0:
            return _result(action, local_command, local_completed, "Inspect local HEAD after branch push.")
        local_head = local_completed.stdout.strip()
        remote_sha, remote_completed = _remote_head_sha(head)

    if remote_completed.returncode not in {0, 2} and not remote_sha:
        return _result(action, list(remote_completed.args), remote_completed, "Inspect remote branch lookup before creating a PR.")

    if remote_sha != local_head:
        remote_is_ancestor, ancestor_completed = _remote_branch_is_ancestor_of_local(remote_sha, local_head)
        if remote_is_ancestor and auto_push:
            push_result = push_current(required_branch=head)
            if push_result.returncode != 0:
                completed = subprocess.CompletedProcess(
                    push_result.command,
                    push_result.returncode,
                    push_result.stdout,
                    push_result.stderr,
                )
                return _result(action, push_result.command, completed, "Inspect push-current failure before creating a PR.")
            auto_pushed = True
            local_completed = _run(local_command)
            if local_completed.returncode != 0:
                return _result(action, local_command, local_completed, "Inspect local HEAD after branch push.")
            local_head = local_completed.stdout.strip()
            remote_sha, remote_completed = _remote_head_sha(head)
            if remote_completed.returncode not in {0, 2} or not remote_sha:
                return _result(action, list(remote_completed.args), remote_completed, "Inspect remote branch lookup after branch push.")
        else:
            reason = (
                "remote branch is not an ancestor of local HEAD"
                if ancestor_completed.returncode == 1
                else "could not prove remote branch is an ancestor of local HEAD"
            )
            completed = subprocess.CompletedProcess(
                remote_completed.args,
                2,
                remote_completed.stdout,
                (
                    f"Remote branch origin/{head} does not match local HEAD. "
                    f"remote={remote_sha or '<missing>'}; local={local_head}. "
                    f"{reason}. Refusing PR create without force-push.\n"
                    f"{ancestor_completed.stderr}"
                ),
            )
            return _result(action, list(completed.args), completed, "Resolve remote branch divergence before creating a PR.")

    if remote_sha != local_head:
        completed = subprocess.CompletedProcess(
            remote_completed.args,
            2,
            remote_completed.stdout,
            (
                f"Remote branch origin/{head} does not match local HEAD after push. "
                f"remote={remote_sha or '<missing>'}; local={local_head}.\n"
            ),
        )
        return _result(action, list(completed.args), completed, "Resolve remote branch mismatch before creating a PR.")

    stdout = (
        "REMOTE_HEAD_VERIFIED\n"
        f"head={head}\n"
        f"local_head={local_head}\n"
        f"remote_head={remote_sha}\n"
        f"auto_pushed={str(auto_pushed).lower()}\n"
    )
    completed = subprocess.CompletedProcess(list(remote_completed.args), 0, stdout, "")
    return _result(action, list(completed.args), completed, "Create or inspect pull request.")


def pr_create(*, base: str, head: str, title: str, body: str) -> RepoActionResult:
    with workspace_mutation_lock(Path("."), "pr_create"):
        return _pr_create_unlocked(base=base, head=head, title=title, body=body)


def _record_kit_return_pr(branch: str, completed, *, number=None) -> RepoActionResult | None:
    from agentic_project_kit.kit_return import record_pr_evidence
    try:
        record_pr_evidence(Path.cwd(), branch=branch, output=completed.stdout, number=number,
                           run=lambda argv, **kwargs: _run(argv))
    except (OSError, ValueError, RuntimeError) as exc:
        return RepoActionResult("pr-create", "BLOCKED", 2, list(completed.args), completed.stdout,
                                str(exc), "PR exists; diagnose its Kit update/return evidence binding before continuing.")
    return None


def _pr_create_unlocked(*, base: str, head: str, title: str, body: str) -> RepoActionResult:
    if head == "current":
        branch_result = _run(["git", "branch", "--show-current"])
        resolved_head = branch_result.stdout.strip()
        if branch_result.returncode != 0 or not resolved_head:
            completed = subprocess.CompletedProcess(
                ["transfer-monitor", "pr-create", "--base", base, "--head", head],
                2,
                "",
                "Transfer operation monitor blocked pr-create: current_branch_missing; actual_branch=; required_branch=current\n",
            )
            return _result("pr-create", list(completed.args), completed, "Inspect current branch resolution before creating a PR.")
        head = resolved_head

    monitor = guard_pr_create(base_branch=base, head_branch=head)
    if monitor.decision == MonitorDecision.BLOCK:
        completed = subprocess.CompletedProcess(
            ["transfer-monitor", "pr-create", "--base", base, "--head", head],
            2,
            "",
            f"Transfer operation monitor blocked pr-create: {monitor.reason}; actual_branch={monitor.actual_branch}; required_branch={monitor.required_branch}\n",
        )
        return _result("pr-create", list(completed.args), completed, "Inspect transfer operation monitor block before creating a PR.")

    preflight = _remote_mutation_preflight(
        action="pr-create",
        mutation="pr-create",
        required_branch=head,
    )
    if preflight is not None:
        return preflight

    remote_head = ensure_remote_head(head, auto_push=True, action="pr-create")
    if remote_head.returncode != 0:
        return remote_head

    command = [
        "gh",
        "pr",
        "create",
        "--base",
        base,
        "--head",
        head,
        "--title",
        title,
        "--body",
        body,
    ]
    completed = _run(command)
    if completed.returncode == 0:
        evidence_failure = _record_kit_return_pr(head, completed)
        if evidence_failure is not None:
            return evidence_failure
        return _result("pr-create", command, completed, "Run agentic-kit transfer pr-status on the created PR.")

    combined = f"{completed.stdout}\n{completed.stderr}".lower()
    if "already exists" in combined or "pull request already exists" in combined:
        lookup_command = [
            "gh",
            "pr",
            "list",
            "--base",
            base,
            "--head",
            head,
            "--state",
            "all",
            "--limit",
            "5",
            "--json",
            "number,state,url,headRefName,baseRefName,title",
        ]
        lookup = _run(lookup_command)
        if lookup.returncode != 0:
            return _result("pr-create", lookup_command, lookup, "STATE=BLOCKED; NEXT=diagnose_existing_pr_lookup")
        try:
            prs = json.loads(lookup.stdout or "[]")
        except json.JSONDecodeError as exc:
            bad = subprocess.CompletedProcess(
                lookup_command,
                2,
                lookup.stdout,
                f"Could not parse existing PR lookup JSON: {exc}\n",
            )
            return _result("pr-create", lookup_command, bad, "STATE=BLOCKED; NEXT=diagnose_existing_pr_lookup")
        if isinstance(prs, list) and len(prs) == 1:
            pr = prs[0]
            out = (
                "IDEMPOTENT_PR_RECOVERY\n"
                "STATE=PR_EXISTS\n"
                f"PR={pr.get('number', '')}\n"
                f"URL={pr.get('url', '')}\n"
                f"BASE={base}\n"
                f"HEAD={head}\n"
                "RESULT=PASS\n"
            )
            recovered = subprocess.CompletedProcess(command, 0, out, "")
            evidence_failure = _record_kit_return_pr(head, recovered, number=pr.get("number"))
            if evidence_failure is not None:
                return evidence_failure
            return _result("pr-create", command, recovered, "STATE=PR_EXISTS; NEXT=run_pr_status_or_pr_complete")
        bad = subprocess.CompletedProcess(
            lookup_command,
            2,
            lookup.stdout,
            f"Expected exactly one existing PR for {head}->{base}; found {len(prs) if isinstance(prs, list) else 'non-list'}\n",
        )
        return _result("pr-create", lookup_command, bad, "STATE=BLOCKED; NEXT=diagnose_existing_pr_lookup")

    return _result("pr-create", command, completed, "Run agentic-kit transfer pr-status on the created PR.")



def repo_status(*, short: bool = True) -> RepoActionResult:
    command = ["git", "status", "--short"] if short else ["git", "status"]
    completed = _run(command)
    next_action = (
        "Worktree clean; continue with the next planned slice."
        if completed.returncode == 0 and not completed.stdout.strip()
        else "Inspect changes, commit explicit paths, or clean the worktree."
    )
    return _result("repo-status", command, completed, next_action)


def repo_log(limit: int = 5) -> RepoActionResult:
    command = ["git", "log", f"-{limit}", "--oneline"]
    completed = _run(command)
    return _result("repo-log", command, completed, "Use commit SHAs for guarded PR or merge work.")


def head_sha(*, full: bool = False) -> RepoActionResult:
    command = ["git", "rev-parse", "HEAD"] if full else ["git", "rev-parse", "--short", "HEAD"]
    completed = _run(command)
    return _result("head-sha", command, completed, "Use this SHA for guarded PR or merge work.")


def repo_diff(*, cached: bool = False, name_only: bool = False) -> RepoActionResult:
    command = ["git", "diff"]
    if cached:
        command.append("--cached")
    if name_only:
        command.append("--name-only")
    completed = _run(command)
    return _result("repo-diff", command, completed, "Review the actual diff before committing or protected planning.")


def fetch_origin(branch: str = "main") -> RepoActionResult:
    command = ["git", "fetch", "origin", branch]
    completed = run_with_tag_sync(command, runner=_run)
    return _result("fetch-origin", command, completed, "Fast-forward pull, switch branch, or inspect PR state.")


def pull_current() -> RepoActionResult:
    with workspace_mutation_lock(Path("."), "pull_current"):
        branch_completed = _run(["git", "branch", "--show-current"])
        if branch_completed.returncode != 0:
            return _result("pull-current", ["git", "branch", "--show-current"], branch_completed, "Inspect repository state.")
        branch = branch_completed.stdout.strip()
        if not branch:
            completed = subprocess.CompletedProcess(["git", "pull"], 2, "", "No current branch detected.\n")
            return _result("pull-current", ["git", "pull"], completed, "Switch to a named branch first.")
        command = ["git", "pull", "--ff-only", "origin", branch]
        completed = run_with_tag_sync(command, runner=_run)
        return _result("pull-current", command, completed, "Run transfer state or continue with queued work.")


def branch_delete(branch: str, *, remote: bool = False, force: bool = False) -> RepoActionResult:
    with workspace_mutation_lock(Path("."), "branch_delete"):
        if remote:
            preflight = _remote_mutation_preflight(
                action="branch-delete",
                mutation="delete-remote-branch",
            )
            if preflight is not None:
                return preflight
            command = ["git", "push", "origin", "--delete", branch]
            completed = _run(command)
            return _result("branch-delete", command, completed, "Inspect local and remote branch state.")
        command = ["git", "branch", "-D" if force else "-d", branch]
        completed = _run(command)
        return _result("branch-delete", command, completed, "Inspect local branch state.")


def pr_wait_ci(
    pr_number: int,
    *,
    expected_head_sha: str = "",
    timeout_seconds: int = 300,
    poll_seconds: int = 10,
) -> RepoActionResult:
    if expected_head_sha:
        guarded = _full_sha_guard("pr-wait-ci", expected_head_sha)
        if guarded is not None:
            return guarded
    else:
        expected_head_sha, failure = _resolve_pr_head_sha(pr_number, action="pr-wait-ci")
        if failure is not None:
            return failure

    command = [
        _agentic_kit_command(),
        "pr",
        "wait-ci",
        str(pr_number),
        "--timeout-seconds",
        str(timeout_seconds),
        "--interval-seconds",
        str(poll_seconds),
        "--expected-head-sha",
        expected_head_sha,
    ]
    completed = _run(command)
    result = _result(
        "pr-wait-ci",
        command,
        completed,
        "Run transfer pr-status or merge-if-green after CI is green.",
    )
    outcome = ""
    for line in completed.stdout.splitlines():
        if line.startswith("PR readiness outcome:"):
            outcome = line.partition(":")[2].strip()
            break
    if outcome in {TIMEOUT, WAITING}:
        return RepoActionResult(
            action=result.action,
            result_status="PENDING",
            returncode=result.returncode,
            command=result.command,
            stdout=result.stdout,
            stderr=result.stderr,
            next_action=result.next_action,
        )
    return result


def pr_merge_safe(
    pr_number: int,
    *,
    expected_head_sha: str = "",
    main_branch: str = "main",
    merge_method: str = "squash",
    no_verify_main: bool = False,
    merge_state_timeout_seconds: int = 60,
    merge_state_poll_seconds: int = 5,
) -> RepoActionResult:
    with workspace_mutation_lock(Path("."), "pr_merge_safe"):
        return _pr_merge_safe_unlocked(
            pr_number,
            expected_head_sha=expected_head_sha,
            main_branch=main_branch,
            merge_method=merge_method,
            no_verify_main=no_verify_main,
            merge_state_timeout_seconds=merge_state_timeout_seconds,
            merge_state_poll_seconds=merge_state_poll_seconds,
        )


def _pr_merge_safe_unlocked(
    pr_number: int,
    *,
    expected_head_sha: str = "",
    main_branch: str = "main",
    merge_method: str = "squash",
    no_verify_main: bool = False,
    merge_state_timeout_seconds: int = 60,
    merge_state_poll_seconds: int = 5,
) -> RepoActionResult:
    if expected_head_sha:
        guarded = _full_sha_guard("pr-merge-safe", expected_head_sha)
        if guarded is not None:
            return guarded

    context, failure = _resolve_pr_merge_safe_context(pr_number, action="pr-merge-safe")
    if failure is not None:
        return failure
    if context is None:
        completed = subprocess.CompletedProcess(
            ["pr-merge-safe", "--resolve-pr-context"],
            2,
            "",
            "PR refs lookup did not produce a merge-safe context.\n",
        )
        return _result("pr-merge-safe", list(completed.args), completed, "Inspect PR refs lookup failure before continuing.")

    if context.base_ref_name != main_branch:
        completed = subprocess.CompletedProcess(
            ["pr-merge-safe", "--main-branch", main_branch],
            2,
            "",
            (
                "Refusing to continue pr-merge-safe because the PR base branch is unexpected: "
                f"expected {main_branch}, got {context.base_ref_name or '<missing>'}\n"
            ),
        )
        return _result("pr-merge-safe", list(completed.args), completed, "Stop and inspect the PR base branch mismatch.")

    if expected_head_sha and context.head_ref_oid != expected_head_sha:
        completed = subprocess.CompletedProcess(
            ["pr-merge-safe", "--expected-head-sha"],
            2,
            "",
            (
                "Refusing to continue pr-merge-safe because the PR head changed: "
                f"expected {expected_head_sha}, got {context.head_ref_oid}\n"
            ),
        )
        return _result("pr-merge-safe", list(completed.args), completed, "Stop and inspect the PR head SHA mismatch.")

    expected_head_sha = expected_head_sha or context.head_ref_oid
    context_guard = _guard_pr_merge_safe_execution_context(
        context=context,
        expected_head_sha=expected_head_sha,
        main_branch=main_branch,
    )
    if context_guard is not None:
        return context_guard

    preflight = _remote_mutation_preflight(
        action="pr-merge-safe",
        mutation="pr-merge-safe",
    )
    if preflight is not None:
        return preflight

    command = [
        _agentic_kit_command(),
        "pr",
        "merge-if-green",
        str(pr_number),
        "--expected-head-sha",
        expected_head_sha,
        "--main-branch",
        main_branch,
        "--merge-method",
        merge_method,
        "--merge-state-timeout-seconds",
        str(merge_state_timeout_seconds),
        "--merge-state-poll-seconds",
        str(merge_state_poll_seconds),
    ]
    already_merged = _already_merged_pr_result(pr_number, action="pr-merge-safe", command=command)
    if already_merged is not None:
        return already_merged
    if no_verify_main:
        command.append("--no-verify-main")
    completed = _run(command)
    if completed.returncode != 0:
        already_merged = _already_merged_pr_result(pr_number, action="pr-merge-safe", command=command)
        if already_merged is not None:
            return already_merged
    return _result("pr-merge-safe", command, completed, "Sync main and run post-merge handoff refresh status.")


def _post_merge_state_lines(*, state: str, next_action: str) -> str:
    return f"STATE={state}\nNEXT={next_action}\n"


def post_merge_check(*, main_branch: str = "main") -> RepoActionResult:
    if uses_external_projection_v2(Path.cwd()):
        from agentic_project_kit.external_handoff_projection import external_post_merge_check
        return external_post_merge_check(Path.cwd(), main_branch=main_branch)
    from agentic_project_kit.kit_return import pending_install_return, verify_pending_return_location
    def local_run(argv, **kwargs):
        return _run(argv)

    try:
        pending = pending_install_return(Path.cwd(), run=local_run)
        if pending is not None:
            verify_pending_return_location(main_branch, run=local_run)
    except (OSError, ValueError, RuntimeError) as exc:
        return RepoActionResult(
            action="post-merge-check", result_status="BLOCKED", returncode=2,
            command=["agentic-kit", "transfer", "post-merge-check"], stdout="", stderr=str(exc),
            next_action="STATE=BLOCKED; NEXT=diagnose_return_evidence",
        )
    if pending is not None:
        return RepoActionResult(
            action="post-merge-check", result_status="PENDING", returncode=2,
            command=["agentic-kit", "transfer", "post-merge-check"],
            stdout=json.dumps(pending, sort_keys=True), stderr="",
            next_action=f"STATE={pending['lifecycle_state']}\nNEXT={pending['next_action']}\n",
        )
    branch_command = ["git", "branch", "--show-current"]
    branch_completed = _run(branch_command)
    if branch_completed.returncode != 0:
        return _result("post-merge-check", branch_command, branch_completed, "STATE=BLOCKED; NEXT=diagnose_branch_state")

    branch = branch_completed.stdout.strip()
    if branch != main_branch:
        completed = subprocess.CompletedProcess(
            branch_command,
            2,
            branch_completed.stdout,
            f"Expected branch {main_branch} before post-merge lifecycle check. Current branch: {branch}\n",
        )
        return _result(
            "post-merge-check",
            branch_command,
            completed,
            "STATE=BLOCKED; NEXT=switch_to_expected_branch_and_sync",
        )

    command = [_agentic_kit_command(), "handoff", "post-merge-refresh-status"]
    completed = _run(command)
    if completed.returncode != 0:
        return _result("post-merge-check", command, completed, "STATE=BLOCKED; NEXT=diagnose_handoff_refresh_status")

    if "result=NOOP" in completed.stdout:
        state = "READY"
        next_action = "none"
    elif "result=REFRESH_REQUIRED" in completed.stdout:
        state = "NEEDS_HANDOFF_REFRESH"
        next_action = "refresh_handoff_state"
    else:
        state = "BLOCKED"
        next_action = "diagnose_post_merge_refresh_status_output"

    package_notes = _successor_package_freshness_notes()
    if package_notes:
        completed = subprocess.CompletedProcess(
            completed.args,
            completed.returncode,
            completed.stdout + ("\n" if completed.stdout else "") + "\n".join(package_notes),
            completed.stderr,
        )

    if "successor_package_head_status=ancestry_unknown" in package_notes:
        return RepoActionResult(
            action="post-merge-check", result_status="BLOCKED", returncode=2,
            command=command, stdout=completed.stdout, stderr=completed.stderr,
            next_action=_post_merge_state_lines(
                state="BLOCKED", next_action="diagnose_successor_package_ancestry_unknown"
            ).strip(),
        )

    package_findings = _successor_package_freshness_findings()
    if package_findings:
        completed = subprocess.CompletedProcess(
            completed.args,
            1,
            completed.stdout + ("\n" if completed.stdout else "") + "\n".join(package_findings),
            completed.stderr,
        )
        state = "NEEDS_SUCCESSOR_PACKAGE_REFRESH"
        next_action = "refresh_successor_package"

    return _result(
        "post-merge-check",
        command,
        completed,
        _post_merge_state_lines(state=state, next_action=next_action).strip(),
    )


ADMIN_REFRESH_PATHS = _admin_refresh_paths(_LEGACY_WORKSPACE)


def _admin_refresh_successor_prompt_path(after_pr: int, *, ws: Workspace | None = None) -> str:
    workspace = ws or _LEGACY_WORKSPACE
    return _workspace_path_text(workspace, workspace.post_pr_successor_chat_handoff_path(after_pr))


_CURRENT_GOVERNED_SLICE_REFRESH_TEXT = (
    "Current governed slice: continue from fresh main with the next planned "
    "governed slice after post-merge handoff checks pass; do not repeat already "
    "verified release publication steps."
)

_NEXT_SAFE_STEP_REFRESH_TEXT = (
    "Next safe step: continue from fresh main with the next planned governed slice."
)


def _admin_refresh_descendant_refresh_text(after_pr: int) -> str:
    return (
        "Latest administrative refresh-only descendant: post-"
        f"PR{after_pr} refresh is represented by this source-tree update; final "
        "refresh PR/merge identifiers are validated by the post-merge handoff "
        "status gate, not precomputed in STATUS.md."
    )


def _is_refresh_only_commit_subject(subject: str) -> bool:
    normalized = subject.strip()
    return normalized.startswith(
        (
            "Refresh handoff state after PR",
            "Refresh successor handoff after PR",
            "Refresh successor package after PR",
        )
    )


def _pr_number_from_subject(subject: str) -> int | None:
    match = re.search(r"\(#(?P<number>[1-9][0-9]*)\)\s*$", subject.strip())
    if not match:
        return None
    return int(match.group("number"))


def _latest_non_refresh_commit_state(fallback: CommitState) -> CommitState:
    completed = _run(["git", "log", "--format=%H%x00%s"])
    if completed.returncode != 0:
        return fallback
    for line in completed.stdout.splitlines():
        parts = line.split("\x00", 1)
        if len(parts) != 2:
            continue
        full, subject = parts[0].strip(), parts[1].strip()
        if not re.fullmatch(r"[0-9a-f]{40}", full):
            continue
        if _is_refresh_only_commit_subject(subject):
            continue
        return CommitState(full=full, short=full[:8], subject=subject)
    return fallback


def _replace_yaml_mapping_section(text: str, section: str, replacements: dict[str, str]) -> str:
    pattern = re.compile(
        rf"(?ms)^(?P<header>{re.escape(section)}:\n)(?P<body>(?:^[ \t].*\n?)*)"
    )
    match = pattern.search(text)
    if not match:
        return text

    body = match.group("body")
    for key, value in replacements.items():
        body = re.sub(
            rf"^(\s*{re.escape(key)}:\s*).*$",
            lambda match: f"{match.group(1)}{value}",
            body,
            count=1,
            flags=re.MULTILINE,
        )
    return text[: match.start("body")] + body + text[match.end("body") :]


def _refresh_current_state_multiline_field(
    block: str,
    *,
    label: str,
    replacement: str,
    following_labels: tuple[str, ...] = (),
) -> str:
    label_pattern = re.escape(label)
    stop_labels = "|".join(re.escape(item) for item in following_labels)
    stop_pattern = r"\Z"
    if stop_labels:
        stop_pattern = rf"\n(?:{stop_labels}):|\Z"
    pattern = rf"(?ms)^{label_pattern}:.*?(?={stop_pattern})"
    match = re.search(pattern, block)
    if not match:
        return block
    suffix = ""
    if not following_labels:
        suffix_match = re.search(r"(\n*)\Z", match.group(0))
        suffix = suffix_match.group(1) if suffix_match else ""
    return block[: match.start()] + replacement + suffix + block[match.end() :]


def _refresh_status_current_state_block(
    text: str,
    *,
    after_pr: int,
    short: str,
    subject: str,
    latest_substantive_after_pr: int | None = None,
    latest_substantive_subject: str | None = None,
) -> str:
    match = re.search(r"(?ms)^## Current State\s*(.*?)(?=^## |\Z)", text)
    if not match:
        return text

    block = match.group(0)
    post_merge_status = f"Post-merge handoff status: PASS/NOOP after PR #{after_pr} administrative refresh."
    replacements = [
        (
            r"^Current verified main:.*$",
            f"Current verified main: `{short}` (`{subject}`).",
        ),
        (
            r"^Latest administrative refresh-only descendant:.*$",
            _admin_refresh_descendant_refresh_text(after_pr),
        ),
    ]
    if not _is_refresh_only_commit_subject(subject):
        replacements.insert(
            1,
            (
                r"^Latest substantive .*$",
                f"Latest substantive work: PR #{after_pr} (`{subject}`).",
            ),
        )
    elif latest_substantive_after_pr is not None and latest_substantive_subject:
        replacements.insert(
            1,
            (
                r"^Latest substantive .*$",
                f"Latest substantive work: PR #{latest_substantive_after_pr} "
                f"(`{latest_substantive_subject}`).",
            ),
        )
    for pattern, replacement in replacements:
        block = re.sub(pattern, replacement, block, count=1, flags=re.MULTILINE)
    block = _refresh_current_state_multiline_field(
        block,
        label="Current governed slice",
        replacement=_CURRENT_GOVERNED_SLICE_REFRESH_TEXT,
        following_labels=("Post-merge handoff status", "Next safe step"),
    )
    block = _refresh_current_state_multiline_field(
        block,
        label="Post-merge handoff status",
        replacement=post_merge_status,
        following_labels=("Next safe step",),
    )
    block = _refresh_current_state_multiline_field(
        block,
        label="Next safe step",
        replacement=_NEXT_SAFE_STEP_REFRESH_TEXT,
    )
    return text[: match.start()] + block + text[match.end() :]


def _yaml_inline_scalar(value: str) -> str:
    dumped = yaml.safe_dump(
        value,
        allow_unicode=True,
        default_flow_style=True,
        width=4096,
    ).strip()
    if dumped.endswith("\n..."):
        dumped = dumped.removesuffix("\n...").strip()
    return dumped


def _refresh_operational_handoff_docs(after_pr: int, *, ws: Workspace | None = None) -> subprocess.CompletedProcess[str]:
    command = ["admin-refresh-operational-handoff-docs", "--after-pr", str(after_pr)]
    workspace = ws or load_workspace(Path("."))
    try:
        full = _run(["git", "rev-parse", "HEAD"]).stdout.strip()
        short = _run(["git", "rev-parse", "--short=8", "HEAD"]).stdout.strip() or full[:8]
        subject = _run(["git", "log", "-1", "--format=%s"]).stdout.strip()
        current_state = CommitState(full=full, short=short, subject=subject)
        substantive_state = (
            _latest_non_refresh_commit_state(current_state)
            if _is_refresh_only_commit_subject(subject)
            else current_state
        )
        substantive_subject_yaml = _yaml_inline_scalar(substantive_state.subject)
        substantive_pr = _pr_number_from_subject(substantive_state.subject)
        subject_yaml = _yaml_inline_scalar(subject)
        refresh_only_subject = _is_refresh_only_commit_subject(subject)
        prompt_path = _admin_refresh_successor_prompt_path(after_pr, ws=workspace)
        prompt_path_yaml = _yaml_inline_scalar(prompt_path)

        touched: list[str] = []
        successor_prompt_pattern = re.compile(r"post-pr\d+-successor-chat-handoff\.md")
        successor_instruction_pattern = re.compile(
            r"Start the next chat from the fresh post-PR\d+ successor handoff"
        )
        verify_instruction_pattern = re.compile(
            r"confirm the post-PR\d+ operational handoff refresh"
        )

        for file_path in (workspace.handoff_state_path(), workspace.operational_handoff_state_path()):
            file_name = _workspace_path_text(workspace, file_path)
            if not file_path.exists():
                continue
            current = file_path.read_text(encoding="utf-8")
            updated = current
            if file_path == workspace.handoff_state_path():
                if not refresh_only_subject:
                    updated = _replace_yaml_mapping_section(
                        updated,
                        "safe_state",
                        {
                            "commit": short,
                            "commit_subject": subject_yaml,
                        },
                    )
                elif substantive_state != current_state:
                    updated = _replace_yaml_mapping_section(
                        updated,
                        "safe_state",
                        {
                            "commit": substantive_state.short,
                            "commit_subject": substantive_subject_yaml,
                        },
                    )
                updated = _replace_yaml_mapping_section(
                    updated,
                    "administrative_evidence_state",
                    {
                        "current_head": short,
                        "current_head_subject": subject_yaml,
                        "latest_successor_prompt": prompt_path_yaml,
                    },
                )
                updated = successor_prompt_pattern.sub(
                    f"post-pr{after_pr}-successor-chat-handoff.md",
                    updated,
                    count=4,
                )
                updated = successor_instruction_pattern.sub(
                    f"Start the next chat from the fresh post-PR{after_pr} successor handoff",
                    updated,
                )
                updated = verify_instruction_pattern.sub(
                    f"confirm the post-PR{after_pr} operational handoff refresh",
                    updated,
                )
                updated = re.sub(r"main at [0-9a-f]{7,40}", f"main at {short}", updated)
                updated = sync_release_section(updated, Path("."))
            if file_path == workspace.operational_handoff_state_path():
                updated = _replace_yaml_mapping_section(
                    updated,
                    "current_head",
                    {
                        "full": full,
                        "short": short,
                        "subject": subject_yaml,
                    },
                )
                if not refresh_only_subject:
                    updated = _replace_yaml_mapping_section(
                        updated,
                        "last_substantive_work_state",
                        {
                            "full": full,
                            "short": short,
                            "subject": subject_yaml,
                        },
                    )
                elif substantive_state != current_state:
                    updated = _replace_yaml_mapping_section(
                        updated,
                        "last_substantive_work_state",
                        {
                            "full": substantive_state.full,
                            "short": substantive_state.short,
                            "subject": substantive_subject_yaml,
                        },
                    )
            if updated != current:
                file_path.write_text(updated, encoding="utf-8")
                touched.append(file_name)

        marker = (
            f"\n## Operational documentation refresh state after PR #{after_pr}\n\n"
            f"Current administrative handoff refresh state is `{short}` (`{subject}`). "
            f"Continue next only after this post-PR{after_pr} refresh is committed and merged; "
            "the next substantive slice must be created from fresh main.\n"
        )
        operational_refresh_marker_pattern = re.compile(
            r"\n## Operational documentation refresh state after PR #\d+\n\n"
            r"Current administrative handoff refresh state is `[^`]+` \(`[^`]*`\)\. "
            r"Continue next only after this post-PR\d+ refresh is committed and merged; "
            r"the next substantive slice must be created from fresh main\.\n?",
            flags=re.MULTILINE,
        )
        for file_path in (
            workspace.status_path(),
            workspace.handoff_file("CURRENT_HANDOFF.md"),
            workspace.handoff_file("START_NEW_CHAT_PROMPT.md"),
        ):
            file_name = _workspace_path_text(workspace, file_path)
            if not file_path.exists():
                continue
            current = file_path.read_text(encoding="utf-8").replace("\\n", "\n")
            if file_path == workspace.status_path():
                current = _refresh_status_current_state_block(
                    current,
                    after_pr=after_pr,
                    short=short,
                    subject=subject,
                    latest_substantive_after_pr=substantive_pr,
                    latest_substantive_subject=substantive_state.subject,
                )
                refreshed = operational_refresh_marker_pattern.sub("", current).rstrip() + marker
            elif file_path == workspace.handoff_file("CURRENT_HANDOFF.md"):
                lifecycle = evaluate_current_handoff_lifecycle(
                    workspace.root,
                    target_path=file_path,
                    acceptance_state_path=workspace.dpa_current_handoff_acceptance_state_path(),
                    validation_ref=full,
                    execute=True,
                    initialize_acceptance=True,
                    require_dp2_authorized=(workspace.root / DEFAULT_READINESS_PATH).exists(),
                    allow_committed_target_drift=True,
                )
                if not lifecycle.ok:
                    return subprocess.CompletedProcess(
                        command,
                        2,
                        render_current_handoff_lifecycle_result(lifecycle),
                        "",
                    )
                refreshed = file_path.read_text(encoding="utf-8")
                current = refreshed
            else:
                refreshed = operational_refresh_marker_pattern.sub("", current).rstrip() + marker
                if file_path == workspace.handoff_file("START_NEW_CHAT_PROMPT.md"):
                    refreshed = ensure_command_reference_in_prompt(refreshed, workspace.root)
            if refreshed != current:
                file_path.write_text(refreshed, encoding="utf-8")
                touched.append(file_name)
            if file_path == workspace.handoff_file("CURRENT_HANDOFF.md") and file_name not in touched:
                touched.append(file_name)
            if file_path == workspace.handoff_file("CURRENT_HANDOFF.md"):
                acceptance_name = _workspace_path_text(workspace, workspace.dpa_current_handoff_acceptance_state_path())
                if acceptance_name not in touched:
                    touched.append(acceptance_name)

        package_refresh = _run([_agentic_kit_command(), "transfer", "prepare-successor-handoff", "--render-prompt"])
        if package_refresh.returncode != 0:
            return subprocess.CompletedProcess(
                command,
                package_refresh.returncode,
                package_refresh.stdout,
                package_refresh.stderr,
            )

        for package_path in (
            workspace.package_file("execution_contract.json"),
            workspace.package_file("source_manifest.json"),
            workspace.package_file("successor_context.yaml"),
            workspace.package_file("successor_prompt.md"),
            workspace.package_file("validation_report.json"),
        ):
            package_name = _workspace_path_text(workspace, package_path)
            if package_path.exists() and package_name not in touched:
                touched.append(package_name)

        boot = _run([_agentic_kit_command(), "boot", "write"])
        if boot.returncode != 0:
            return subprocess.CompletedProcess(command, boot.returncode, boot.stdout, boot.stderr)
        bootstrap_path = workspace.handoff_file("NEXT_CHAT_BOOTSTRAP.md")
        bootstrap_name = _workspace_path_text(workspace, bootstrap_path)
        if bootstrap_path.exists() and bootstrap_name not in touched:
            touched.append(bootstrap_name)

        prompt = _run(
            [
                _agentic_kit_command(),
                "handoff",
                "prompt",
                "--intended-output",
                prompt_path,
            ]
        )
        if prompt.returncode != 0:
            return subprocess.CompletedProcess(command, prompt.returncode, prompt.stdout, prompt.stderr)

        prompt_file = workspace.post_pr_successor_chat_handoff_path(after_pr)
        prompt_file.parent.mkdir(parents=True, exist_ok=True)
        prompt_file.write_text(prompt.stdout, encoding="utf-8")
        touched.append(prompt_path)

        freshness = _run([_agentic_kit_command(), "handoff", "post-merge-refresh-status"])
        if freshness.returncode != 0:
            return subprocess.CompletedProcess(
                command,
                freshness.returncode,
                "Updated operational handoff docs before freshness check:\\n"
                + "\\n".join(f"- {item}" for item in touched)
                + "\\n\\n"
                + freshness.stdout,
                freshness.stderr,
            )

        return subprocess.CompletedProcess(
            command,
            0,
            "Updated operational handoff docs:\\n" + "\\n".join(f"- {item}" for item in touched) + "\\n",
            "",
        )
    except Exception as exc:
        return subprocess.CompletedProcess(command, 2, "", f"{type(exc).__name__}: {exc}\\n")


def _is_refresh_only_pr(after_pr: int, *, ws: Workspace | None = None) -> bool:
    """Return true when the merged PR is itself an administrative handoff refresh.

    Refresh-only PRs are already the administrative follow-up for an earlier
    merge. Running another admin refresh after them creates an infinite
    post-pr<N>-handoff-refresh treadmill.
    """

    workspace = ws or load_workspace(Path("."))
    completed = _run(
        [
            "gh",
            "pr",
            "view",
            str(after_pr),
            "--json",
            "title,headRefName",
            "--jq",
            ".title + \"\\n\" + .headRefName",
        ]
    )
    if completed.returncode != 0:
        return False

    lines = completed.stdout.splitlines()
    title = lines[0].strip() if lines else ""
    head_ref = lines[1].strip() if len(lines) > 1 else ""

    return (
        (
            title.startswith("Refresh successor handoff after PR")
            or title.startswith("Refresh handoff state after PR")
        )
        and head_ref.startswith(workspace.admin_refresh_branch_prefix())
        and head_ref.endswith("-handoff-refresh")
    )


def _admin_refresh_failure(command, completed, next_action, *, main_branch: str, start_point: str) -> RepoActionResult:
    logs = []
    for step in (["git", "reset", "--hard", start_point], ["git", "clean", "-fd"], ["git", "switch", main_branch]):
        cleanup = _run(step)
        logs.append(f"$ {' '.join(step)}\n{cleanup.stdout}{cleanup.stderr}")
    status = _run(["git", "status", "--short"])
    branch = _run(["git", "branch", "--show-current"])
    clean = status.returncode == 0 and not status.stdout.strip() and branch.stdout.strip() == main_branch
    suffix = "" if clean else f" Cleanup incomplete; switch with agentic-kit transfer branch-switch {main_branch} and inspect generated changes."
    merged = subprocess.CompletedProcess(command, completed.returncode, completed.stdout + "\n" + "\n".join(logs), completed.stderr)
    return _result("admin-refresh-pr", command, merged, next_action + suffix)

def admin_refresh_pr(after_pr: int, *, main_branch: str = "main") -> RepoActionResult:
    ws = load_workspace(Path("."))
    state_path = ws.handoff_state_path()
    namespace_state = ws.config.handoff_state_file != KitConfig().handoff_state_file
    if namespace_state and not state_path.exists():
        expected = ws.path_text(state_path)
        completed = subprocess.CompletedProcess(
            ["admin-refresh-pr", "--after-pr", str(after_pr)],
            0,
            f"SKIP: handoff state file not found: {expected}\n",
            "",
        )
        return _result(
            "admin-refresh-pr",
            completed.args,
            completed,
            f"admin_refresh_skipped_missing_handoff_state:{expected}",
        )
    if _is_refresh_only_pr(after_pr, ws=ws):
        completed = subprocess.CompletedProcess(
            ["admin-refresh-pr", "--after-pr", str(after_pr)],
            0,
            f"NOOP: PR #{after_pr} is already a refresh-only handoff PR; skipping chained admin refresh.\\n",
            "",
        )
        return _result(
            "admin-refresh-pr",
            completed.args,
            completed,
            "admin_refresh_skipped_refresh_only_pr",
        )

    with workspace_mutation_lock(Path("."), "admin_refresh_pr"):
        return _admin_refresh_pr_unlocked(after_pr, main_branch=main_branch, ws=ws)


def _admin_refresh_pr_unlocked(
    after_pr: int,
    *,
    main_branch: str = "main",
    ws: Workspace,
) -> RepoActionResult:
    monitor = guard_branch(
        command_kind="admin-refresh-pr",
        required_branch=main_branch,
        allow_main_mutation=True,
        auto_switch=False,
    )
    if monitor.decision == MonitorDecision.BLOCK:
        return _monitor_block_result(
            action="admin-refresh-pr",
            command_kind="admin-refresh-pr",
            required_branch=main_branch,
            monitor=monitor,
            next_action="Inspect transfer operation monitor block before admin refresh.",
        )

    status_command = ["git", "status", "--short"]
    status_completed = _run(status_command)
    if status_completed.returncode != 0:
        return _result("admin-refresh-pr", status_command, status_completed, "Inspect worktree status.")
    if status_completed.stdout.strip():
        completed = subprocess.CompletedProcess(
            status_command,
            2,
            status_completed.stdout,
            "Refusing admin refresh with dirty worktree. Commit, clean, or inspect first.\n",
        )
        return _result("admin-refresh-pr", completed.args, completed, "Start admin refresh from a clean main worktree.")

    preflight = _remote_mutation_preflight(
        action="admin-refresh-pr",
        mutation="admin-refresh-pr",
    )
    if preflight is not None:
        return preflight

    refresh_branch = ws.admin_refresh_branch(after_pr)
    start_point = _admin_refresh_start_point(main_branch)
    transcript: list[str] = []

    branch_create_step = ["git", "switch", "-c", refresh_branch, start_point]
    completed = _run(branch_create_step)
    transcript.append(f"$ {' '.join(branch_create_step)}\n{completed.stdout}{completed.stderr}")
    if completed.returncode != 0:
        combined = f"{completed.stdout}{completed.stderr}"
        if "already exists" in combined:
            existing = _existing_admin_refresh_pr(refresh_branch)
            if existing is not None:
                return existing
            switch_step = ["git", "switch", refresh_branch]
            switched = _run(switch_step)
            transcript.append(f"$ {' '.join(switch_step)}\n{switched.stdout}{switched.stderr}")
            if switched.returncode != 0:
                return _result(
                    "admin-refresh-pr",
                    switch_step,
                    switched,
                    "Inspect existing admin refresh branch before continuing.",
                )
            reset_step = ["git", "reset", "--hard", start_point]
            reset = _run(reset_step)
            transcript.append(f"$ {' '.join(reset_step)}\n{reset.stdout}{reset.stderr}")
            if reset.returncode != 0:
                return _result(
                    "admin-refresh-pr",
                    reset_step,
                    reset,
                    "Inspect existing admin refresh branch reset before continuing.",
                )
        else:
            return _result(
                "admin-refresh-pr",
                branch_create_step,
                completed,
                "Inspect admin refresh branch state or existing PR before continuing.",
            )

    steps = [
        ["admin-refresh-operational-handoff-docs", "--after-pr", str(after_pr)],
        [_agentic_kit_command(), "handoff", "check"],
        [_agentic_kit_command(), "handoff", "post-merge-refresh-status"],
        [_agentic_kit_command(), "transfer", "protected-diff-plan", "--label", f"post-pr{after_pr}-handoff-refresh"],
        ["git", "status", "--short"],
    ]

    for step in steps:
        if step[0] == "admin-refresh-operational-handoff-docs":
            completed = _refresh_operational_handoff_docs(after_pr, ws=ws)
        else:
            completed = _run(step)
        transcript.append(f"$ {' '.join(step)}\n{completed.stdout}{completed.stderr}")
        if completed.returncode != 0:
            return _admin_refresh_failure(step, completed, "Inspect admin refresh step failure before continuing.", main_branch=main_branch, start_point=start_point)

    final_status = _run(["git", "status", "--short"])
    changed = tuple(line.strip() for line in final_status.stdout.splitlines() if line.strip())
    admin_refresh_paths = _admin_refresh_paths(ws)
    allowed = set(tuple(f"M {path}" for path in admin_refresh_paths) + (
        f"?? {_admin_refresh_successor_prompt_path(after_pr, ws=ws)}",
    ))
    changed_set = set(changed)
    unexpected = sorted(changed_set - allowed)
    if not changed_set or unexpected:
        completed = subprocess.CompletedProcess(
            ["git", "status", "--short"],
            2,
            final_status.stdout,
            "Admin refresh must change a non-empty subset of generated administrative handoff refresh paths "
            "and no unexpected paths.\n",
        )
        return _admin_refresh_failure(completed.args, completed, "Inspect unexpected admin refresh diff before committing.", main_branch=main_branch, start_point=start_point)

    commit_message = f"Refresh handoff state after PR{after_pr}"
    commit_result = commit_paths(
        commit_message,
        [*admin_refresh_paths, _admin_refresh_successor_prompt_path(after_pr, ws=ws)],
        required_branch=refresh_branch,
    )
    transcript.append(
        f"$ transfer commit --message {commit_message!r} --path <admin-refresh-paths>\n"
        f"{commit_result.stdout}{commit_result.stderr}"
    )
    if commit_result.returncode != 0:
        completed = subprocess.CompletedProcess(
            commit_result.command,
            commit_result.returncode,
            commit_result.stdout,
            commit_result.stderr,
        )
        return _admin_refresh_failure(commit_result.command, completed, "Inspect admin refresh commit failure before continuing.", main_branch=main_branch, start_point=start_point)

    push_result = push_current(required_branch=refresh_branch)
    transcript.append(
        f"$ transfer push-current --branch {refresh_branch}\n"
        f"{push_result.stdout}{push_result.stderr}"
    )
    if push_result.returncode != 0:
        completed = subprocess.CompletedProcess(
            push_result.command,
            push_result.returncode,
            push_result.stdout,
            push_result.stderr,
        )
        return _admin_refresh_failure(push_result.command, completed, "Inspect admin refresh push failure before continuing.", main_branch=main_branch, start_point=start_point)

    pr_body = f"Administrative operational handoff refresh after PR{after_pr}. No product-code changes."
    pr_result = pr_create(
        base=main_branch,
        head=refresh_branch,
        title=commit_message,
        body=pr_body,
    )
    transcript.append(
        f"$ transfer pr-create --base {main_branch} --head {refresh_branch}\n"
        f"{pr_result.stdout}{pr_result.stderr}"
    )
    if pr_result.returncode != 0:
        completed = subprocess.CompletedProcess(
            pr_result.command,
            pr_result.returncode,
            pr_result.stdout,
            pr_result.stderr,
        )
        return _admin_refresh_failure(pr_result.command, completed, "Inspect admin refresh PR creation failure.", main_branch=main_branch, start_point=start_point)

    completed = subprocess.CompletedProcess(
        ["agentic-kit", "transfer", "admin-refresh-pr", "--after-pr", str(after_pr)],
        0,
        "\n".join(transcript),
        "",
    )
    return _result("admin-refresh-pr", completed.args, completed, "Run transfer pr-status on the created admin refresh PR.")


def _admin_refresh_start_point(main_branch: str) -> str:
    remote_ref = f"origin/{main_branch}"
    remote = _run(["git", "rev-parse", "--verify", "--quiet", f"{remote_ref}^{{commit}}"])
    if remote.returncode == 0:
        return remote_ref
    return main_branch


def _successor_package_refresh_branch(after_pr: int, *, ws: Workspace) -> str:
    return f"{ws.admin_refresh_branch_prefix()}{after_pr}-successor-package-refresh"


def successor_package_refresh_pr(after_pr: int, *, main_branch: str = "main") -> RepoActionResult:
    """Create a generated successor-handoff-package refresh PR from clean main."""

    ws = load_workspace(Path("."))
    with workspace_mutation_lock(Path("."), "successor_package_refresh_pr"):
        monitor = guard_branch(
            command_kind="successor-package-refresh-pr",
            required_branch=main_branch,
            allow_main_mutation=True,
            auto_switch=True,
        )
        if monitor.decision == MonitorDecision.BLOCK:
            return _monitor_block_result(
                action="successor-package-refresh-pr",
                command_kind="successor-package-refresh-pr",
                required_branch=main_branch,
                monitor=monitor,
                next_action="Inspect transfer operation monitor block before successor package refresh.",
            )

        status_command = ["git", "status", "--short"]
        status_completed = _run(status_command)
        if status_completed.returncode != 0:
            return _result(
                "successor-package-refresh-pr",
                status_command,
                status_completed,
                "Inspect worktree status.",
            )
        if status_completed.stdout.strip():
            completed = subprocess.CompletedProcess(
                status_command,
                2,
                status_completed.stdout,
                "Refusing successor package refresh with dirty worktree. Commit, clean, or inspect first.\n",
            )
            return _result(
                "successor-package-refresh-pr",
                completed.args,
                completed,
                "Start successor package refresh from a clean main worktree.",
            )

        preflight = _remote_mutation_preflight(
            action="successor-package-refresh-pr",
            mutation="successor-package-refresh-pr",
        )
        if preflight is not None:
            return preflight

        refresh_branch = _successor_package_refresh_branch(after_pr, ws=ws)
        transcript: list[str] = []

        branch_create_step = ["git", "switch", "-c", refresh_branch, main_branch]
        completed = _run(branch_create_step)
        transcript.append(f"$ {' '.join(branch_create_step)}\n{completed.stdout}{completed.stderr}")
        if completed.returncode != 0:
            combined = f"{completed.stdout}{completed.stderr}"
            if "already exists" in combined:
                existing = _existing_successor_package_refresh_pr(refresh_branch)
                if existing is not None:
                    return existing
                return _result(
                    "successor-package-refresh-pr",
                    branch_create_step,
                    completed,
                    "Resolve existing successor package refresh branch before continuing.",
                )
            return _result(
                "successor-package-refresh-pr",
                branch_create_step,
                completed,
                "Inspect successor package refresh branch state before continuing.",
            )

        refresh_command = [
            _agentic_kit_command(),
            "transfer",
            "chat-switch-complete",
            "--render-prompt",
            "--json",
        ]
        refreshed = _run(refresh_command)
        transcript.append(f"$ {' '.join(refresh_command)}\n{refreshed.stdout}{refreshed.stderr}")
        if refreshed.returncode != 0:
            return _result(
                "successor-package-refresh-pr",
                refresh_command,
                refreshed,
                "Inspect successor package generation failure before continuing.",
            )

        final_status = _run(["git", "status", "--short"])
        changed = tuple(line.strip() for line in final_status.stdout.splitlines() if line.strip())
        allowed_paths = _successor_package_refresh_paths(ws)
        allowed = {f"M {path}" for path in allowed_paths} | {f"?? {path}" for path in allowed_paths}
        changed_set = set(changed)
        unexpected = sorted(changed_set - allowed)
        if not changed_set or unexpected:
            completed = subprocess.CompletedProcess(
                ["git", "status", "--short"],
                2,
                final_status.stdout,
                "Successor package refresh must change a non-empty subset of generated successor package paths "
                "and no unexpected paths.\n",
            )
            return _result(
                "successor-package-refresh-pr",
                completed.args,
                completed,
                "Inspect unexpected successor package refresh diff before committing.",
            )

        commit_message = f"Refresh successor package after PR{after_pr}"
        commit_result = commit_paths(
            commit_message,
            list(allowed_paths),
            required_branch=refresh_branch,
        )
        transcript.append(
            f"$ transfer commit --message {commit_message!r} --path <successor-package-refresh-paths>\n"
            f"{commit_result.stdout}{commit_result.stderr}"
        )
        if commit_result.returncode != 0:
            completed = subprocess.CompletedProcess(
                commit_result.command,
                commit_result.returncode,
                commit_result.stdout,
                commit_result.stderr,
            )
            return _result(
                "successor-package-refresh-pr",
                commit_result.command,
                completed,
                "Inspect successor package refresh commit failure before continuing.",
            )

        push_result = push_current(required_branch=refresh_branch)
        transcript.append(
            f"$ transfer push-current --branch {refresh_branch}\n"
            f"{push_result.stdout}{push_result.stderr}"
        )
        if push_result.returncode != 0:
            completed = subprocess.CompletedProcess(
                push_result.command,
                push_result.returncode,
                push_result.stdout,
                push_result.stderr,
            )
            return _result(
                "successor-package-refresh-pr",
                push_result.command,
                completed,
                "Inspect successor package refresh push failure before continuing.",
            )

        pr_body = f"Generated successor handoff package refresh after PR{after_pr}. No product-code changes."
        pr_result = pr_create(
            base=main_branch,
            head=refresh_branch,
            title=commit_message,
            body=pr_body,
        )
        transcript.append(
            f"$ transfer pr-create --base {main_branch} --head {refresh_branch}\n"
            f"{pr_result.stdout}{pr_result.stderr}"
        )
        if pr_result.returncode != 0:
            completed = subprocess.CompletedProcess(
                pr_result.command,
                pr_result.returncode,
                pr_result.stdout,
                pr_result.stderr,
            )
            return _result(
                "successor-package-refresh-pr",
                pr_result.command,
                completed,
                "Inspect successor package refresh PR creation failure.",
            )

        completed = subprocess.CompletedProcess(
            ["agentic-kit", "transfer", "successor-package-refresh-pr", "--after-pr", str(after_pr)],
            0,
            "\n".join(transcript),
            "",
        )
        return _result(
            "successor-package-refresh-pr",
            completed.args,
            completed,
            "Run transfer pr-status on the created successor package refresh PR.",
        )


def result_json(result: RepoActionResult) -> str:
    return json.dumps(result.as_json_data(), indent=2, sort_keys=True)
