from __future__ import annotations

import hashlib
from importlib import resources
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from typer.main import get_command

from agentic_project_kit.workspace import LEGACY_DEFAULTS, load_workspace

JSON_PATH = Path(LEGACY_DEFAULTS.reference_root) / "agentic-kit-commands.json"
MD_PATH = Path(LEGACY_DEFAULTS.reference_root) / "AGENTIC_KIT_COMMANDS.md"
PACKAGE_REFERENCE_PACKAGE = "agentic_project_kit.reference"
PACKAGE_JSON_RESOURCE = "agentic-kit-commands.json"
PACKAGE_JSON_PATH = Path("src/agentic_project_kit/reference") / PACKAGE_JSON_RESOURCE
SAFETY_VALUES = {"READ_ONLY", "BOUNDED", "DESTRUCTIVE"}
SURFACE_VALUES = {"orchestrator", "diagnostic", "primitive"}
REMOTE_EFFECT_VALUES = {"none", "network_read", "fetch", "push", "pull_request", "merge", "release_publish", "delete_remote", "workflow_rerun"}

RAW_REPLACEMENTS: dict[str, tuple[str, ...]] = {
    "agentic-kit transfer push-current": ("git push",),
    "agentic-kit transfer commit": ("git commit",),
    "agentic-kit transfer branch-create": ("git switch -c", "git checkout -b"),
    "agentic-kit transfer pr-create-complete": ("gh pr create",),
    "agentic-kit transfer pr-merge-safe": ("gh pr merge",),
    "agentic-kit transfer pr-closeout-complete": (
        "closeout merged pr",
        "close out merged pr",
        "complete pr closeout",
        "finish pr closeout",
        "handoff after merge",
        "post merge handoff",
        "post-merge handoff",
    ),
    "agentic-kit transfer delete-merged-work-branch": ("git push --delete", "git branch -D"),
    "agentic-kit release ready": ("git tag", "gh release create"),
    "agentic-kit release run": ("release lifecycle", "publish release", "package index publish"),
    "agentic-kit release abandon": ("abandon release run", "delete release branch"),
    "agentic-kit work finish": (
        "close completed slice",
        "closeout completed slice",
        "create pr and merge",
        "create pull request and merge",
        "finish slice",
        "finish slice create pull request merge and post-merge handoff",
        "finish work",
        "publish slice",
    ),
}

LIFECYCLE_RANKS: dict[str, int] = {
    "agentic-kit init": 0,
    "agentic-kit workspace adopt": 10,
    "agentic-kit workspace init": 20,
    "agentic-kit workspace dpa-intake": 21,
    "agentic-kit workspace upgrade": 25,
    "agentic-kit work start": 30,
    "agentic-kit work recover": 35,
    "agentic-kit work rescue": 36,
    "agentic-kit workflow go": 40,
    "agentic-kit transfer remote-work-start": 45,
    "agentic-kit transfer remote-next": 46,
    "agentic-kit work finish": 50,
    "agentic-kit transfer pr-create-complete": 55,
    "agentic-kit transfer pr-complete": 56,
    "agentic-kit transfer pr-closeout-complete": 57,
    "agentic-kit transfer post-merge-settle": 60,
    "agentic-kit transfer post-merge-complete": 61,
    "agentic-kit transfer chat-switch-complete": 62,
    "agentic-kit transfer admin-refresh-pr": 63,
    "agentic-kit release ready": 70,
    "agentic-kit release prepare": 71,
    "agentic-kit release run": 71,
    "agentic-kit release abandon": 71,
    "agentic-kit release-prep": 72,
    "agentic-kit release-publish": 73,
    "agentic-kit post-release-doi-closeout": 74,
    "agentic-kit docs lifecycle sweep": 80,
    "agentic-kit dpa final-closeout-check": 90,
    "agentic-kit workspace remove": 95,
    "agentic-kit artifact-gc": 100,
    "agentic-kit github-create": 110,
}

EXTRA_TASK_TAGS: dict[str, tuple[str, ...]] = {
    "agentic-kit transfer pr-closeout-complete": (
        "closeout",
        "handoff-after-merge",
        "post-merge-handoff",
        "pr-closeout",
    ),
    "agentic-kit work finish": (
        "closeout",
        "finish",
        "slice-closeout",
        "slice-finish",
        "work-finish",
    ),
}


@dataclass(frozen=True)
class CommandManifestFinding:
    severity: str
    code: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class CommandManifestAudit:
    root: str
    findings: tuple[CommandManifestFinding, ...]

    @property
    def blockers(self) -> tuple[CommandManifestFinding, ...]:
        return tuple(finding for finding in self.findings if finding.severity == "BLOCK")

    @property
    def ok(self) -> bool:
        return not self.blockers

    @property
    def status(self) -> str:
        return "PASS" if self.ok else "BLOCK"

    @property
    def returncode(self) -> int:
        return 0 if self.ok else 2

    def as_dict(self) -> dict[str, object]:
        return {
            "schema_version": 1,
            "kind": "command_manifest_audit",
            "root": self.root,
            "status": self.status,
            "finding_count": len(self.findings),
            "blocker_count": len(self.blockers),
            "findings": [finding.as_dict() for finding in self.findings],
        }


def manifest_sha(commands: list[dict[str, Any]], task_routes: dict | None = None) -> str:
    content = commands if task_routes is None else {"schema_version": 3, "commands": commands, "task_routes": task_routes}
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:12]


def manifest_identity(manifest: dict[str, Any]) -> str:
    """Schema 2 keeps its historical command hash; schema 3 binds both exports."""
    if manifest.get("schema_version") == 3:
        return manifest_sha(manifest.get("commands", []), manifest.get("task_routes", {}))
    return manifest_sha(manifest.get("commands", []))


def _jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return repr(value)


def _param_record(param: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "name": param.name,
        "param_type": param.__class__.__name__,
        "required": bool(getattr(param, "required", False)),
        "default": _jsonable(getattr(param, "default", None)),
        "metavar": getattr(param, "metavar", None),
    }
    if hasattr(param, "opts"):
        record["opts"] = list(getattr(param, "opts", []))
        record["secondary_opts"] = list(getattr(param, "secondary_opts", []))
        record["help"] = getattr(param, "help", None) or ""
        record["is_flag"] = bool(getattr(param, "is_flag", False))
        record["multiple"] = bool(getattr(param, "multiple", False))
    return record


def _record_for(path: list[str], command: Any) -> dict[str, Any]:
    group = "root" if len(path) == 1 else " ".join(path[:-1])
    qualified_name = "agentic-kit " + " ".join(path)
    params = [_param_record(param) for param in command.params]
    command_record: dict[str, Any] = {
        "group": group,
        "name": path[-1],
        "path": path,
        "qualified_name": qualified_name,
        "help": command.help or "",
        "params": params,
    }
    return _with_manifest_fields(command_record)


def _walk(path: list[str], command: Any) -> list[dict[str, Any]]:
    commands = getattr(command, "commands", None)
    if isinstance(commands, dict):
        records: list[dict[str, Any]] = []
        for name in sorted(commands):
            records.extend(_walk([*path, name], commands[name]))
        return records
    return [_record_for(path, command)]


def _leaf(command: dict[str, Any]) -> str:
    path = command.get("path")
    if isinstance(path, list) and path:
        return str(path[-1])
    return str(command.get("name") or command.get("qualified_name") or "").rsplit(" ", 1)[-1]


def _all_opts(command: dict[str, Any]) -> set[str]:
    opts: set[str] = set()
    for param in command.get("params") or []:
        if not isinstance(param, dict):
            continue
        opts.update(str(opt) for opt in param.get("opts") or [])
        opts.update(str(opt) for opt in param.get("secondary_opts") or [])
    return opts


def infer_safety(command: dict[str, Any]) -> str:
    qualified = str(command.get("qualified_name") or "")
    group = str(command.get("group") or "")
    leaf = _leaf(command)

    exact_read_only_commands = {
        "agentic-kit executor plan",
        "agentic-kit onboarding measure",
        "agentic-kit handoff post-merge-refresh-status",
        "agentic-kit transfer post-merge-check",
        "agentic-kit workspace adopt",
        # Reads the installed Kit's catalog; everything it runs lives in a temporary directory.
        "agentic-kit greenfield retest",
    }
    if qualified in exact_read_only_commands:
        return "READ_ONLY"

    destructive_terms = (
        "release abandon",
        "delete",
        "merge",
        "publish",
        "release-publish",
        "branch-delete",
        "delete-merged-work-branch",
    )
    if any(term in qualified for term in destructive_terms):
        return "DESTRUCTIVE"

    read_only_leafs = {
        "check",
        "check-docs",
        "check-todo",
        "doctor",
        "status",
        "state",
        "list",
        "show",
        "report",
        "inspect",
        "head-sha",
        "lint",
        "repo-log",
        "repo-diff",
        "divergence-status",
        "require-fresh-llm-context",
        "verify-llm-context-refresh",
        "command-reference-check",
        "command-taxonomy-check",
        "standard-gates-audit-suite",
        "protected-diff-plan",
        "post-merge-check",
        "command-for",
        "refresher",
        "render-md",
        "session-start",
    }
    read_only_prefixes = (
        "agentic-kit audit-",
        "agentic-kit direction audit-",
        "agentic-kit docs lifecycle plan",
        "agentic-kit docs lifecycle triage",
        "agentic-kit docs removed-source-audit",
        "agentic-kit governance check",
        "agentic-kit actions list",
        "agentic-kit actions show",
        "agentic-kit cockpit status",
        "agentic-kit cockpit gatekeeper-status",
        "agentic-kit cockpit actions",
    )
    if leaf in read_only_leafs or qualified.startswith(read_only_prefixes):
        return "READ_ONLY"
    if leaf.startswith("audit-") or leaf.endswith("-audit") or leaf.startswith("validate"):
        return "READ_ONLY"
    if group in {"actions", "patterns"} and leaf in {"list", "show"}:
        return "READ_ONLY"

    return "BOUNDED"


def infer_surface(command: dict[str, Any]) -> str:
    qualified = str(command.get("qualified_name") or "")
    path = command.get("path")
    path_parts = [str(part) for part in path] if isinstance(path, list) else []
    group = str(command.get("group") or (path_parts[0] if path_parts else "root"))
    leaf = _leaf(command)

    orchestrator_commands = {
        "agentic-kit kit update",
        "agentic-kit kit return-revert",
        "agentic-kit kit return-install",
        "agentic-kit artifact-gc",
        "agentic-kit chat session-start",
        "agentic-kit docs lifecycle sweep",
        "agentic-kit dpa final-closeout-check",
        "agentic-kit github-create",
        "agentic-kit init",
        "agentic-kit post-release-doi-closeout",
        "agentic-kit release prepare",
        "agentic-kit release ready",
        "agentic-kit release run",
        "agentic-kit release abandon",
        "agentic-kit release-prep",
        "agentic-kit release-publish",
        "agentic-kit transfer admin-refresh-pr",
        "agentic-kit transfer chat-switch-complete",
        "agentic-kit transfer evidence-pr-complete",
        "agentic-kit transfer post-merge-complete",
        "agentic-kit transfer post-merge-settle",
        "agentic-kit transfer pr-closeout-complete",
        "agentic-kit transfer pr-complete",
        "agentic-kit transfer pr-create-complete",
        "agentic-kit transfer remote-next",
        "agentic-kit transfer remote-work-start",
        "agentic-kit transfer sync-main",
        "agentic-kit work finish",
        "agentic-kit work recover",
        "agentic-kit work rescue",
        "agentic-kit work start",
        "agentic-kit workflow go",
        "agentic-kit workspace adopt",
        "agentic-kit workspace dpa-intake",
        "agentic-kit workspace init",
        "agentic-kit workspace remove",
        "agentic-kit workspace upgrade",
    }
    if qualified in orchestrator_commands:
        return "orchestrator"

    primitive_exact = {
        "agentic-kit transfer publish-last-report",
    }
    diagnostic_leaf_terms = (
        "audit",
        "check",
        "status",
        "inspect",
        "list",
        "show",
        "validate",
        "readiness",
        "doctor",
        "render",
        "report",
        "summary",
        "diff",
        "plan",
        "diagnose",
        "classify",
    )
    diagnostic_exact = {
        "agentic-kit check",
        "agentic-kit check-docs",
        "agentic-kit check-todo",
        "agentic-kit ci status",
        "agentic-kit command-for",
    }
    if qualified in primitive_exact:
        return "primitive"
    if qualified in diagnostic_exact:
        return "diagnostic"
    if any(term in leaf for term in diagnostic_leaf_terms):
        return "diagnostic"
    if group == "dpa" and any(term in qualified for term in ("assessment", "closeout", "stage", "gate")):
        return "diagnostic"
    if infer_safety(command) == "READ_ONLY" and group not in {"workspace"}:
        return "diagnostic"
    return "primitive"


def _task_tags(command: dict[str, Any]) -> list[str]:
    tags = []
    group = str(command.get("group") or "")
    qualified_name = str(command.get("qualified_name") or "")
    if group and group != "root":
        tags.append(group.replace(" ", "-"))
    safety = str(command.get("safety") or infer_safety(command)).lower()
    tags.append(safety.replace("_", "-"))
    tags.extend(EXTRA_TASK_TAGS.get(qualified_name, ()))
    return sorted(dict.fromkeys(tags))


def _when_to_use(command: dict[str, Any]) -> str:
    help_text = str(command.get("help") or "").strip()
    if help_text:
        return help_text.splitlines()[0].strip()
    return f"Run {command.get('qualified_name')}."


def _dry_run_available(command: dict[str, Any]) -> bool:
    opts = _all_opts(command)
    return "--dry-run" in opts or "--execute" in opts


def infer_remote_effects(command: dict[str, Any]) -> list[str]:
    qualified = str(command.get("qualified_name") or "")
    implementation_effects = {
        "agentic-kit command-for": ["network_read"],  # explicit --observe-pr only; local modes do not access the network
        "agentic-kit ci runtime-plan": ["none"],
        "agentic-kit greenfield status": ["none"],
        "agentic-kit greenfield export": ["none"],
        # Runs machine retests in a temporary directory; its git pushes reach only a local bare origin there.
        "agentic-kit greenfield retest": ["none"],
        # KIT-GF-077: both publish to the transfer or work branch with a push.
        "agentic-kit transfer remote-next": ["fetch", "push"],
        "agentic-kit transfer remote-work-start": ["fetch", "push"],
        "agentic-kit rule-registry bootstrap": ["none"],
        "agentic-kit kit status": ["network_read"],
        "agentic-kit kit update": ["network_read"],
        "agentic-kit kit return-revert": ["network_read"],
        "agentic-kit kit return-install": ["network_read"],
        "agentic-kit pr merge-if-green": ["delete_remote", "merge", "network_read"],
        "agentic-kit remote-branch-hygiene-apply": ["delete_remote", "network_read", "push"],
        "agentic-kit transfer pull-current": ["fetch"],
        # These two routes only evaluate JSON or write local evidence files.
        "agentic-kit pr-closeout": ["none"],
        "agentic-kit transfer publish-last-report": ["none"],
        "agentic-kit post-release-doi-closeout": ["network_read"],
        "agentic-kit audit-status-current-state": ["network_read"],
        "agentic-kit pr-hygiene": ["network_read"],
        "agentic-kit release-plan": ["network_read"],
        "agentic-kit release-preflight": ["network_read"],
        "agentic-kit release-status": ["network_read"],
        "agentic-kit release-notes-generate": ["network_read"],
        "agentic-kit release-check": ["network_read"],
        "agentic-kit post-release-check": ["network_read"],
        "agentic-kit rn": ["fetch"],
        "agentic-kit rnc": ["push"],
        "agentic-kit remote-branch-hygiene": ["network_read"],
        "agentic-kit remote-branch-hygiene-report": ["network_read"],
        "agentic-kit work start": ["fetch"],
        # KIT-GF-117: gh repo create --source --push creates the repository and pushes the first commit;
        # init does so with --github only (release_effects narrows init without it to none).
        "agentic-kit github-create": ["push", "release_publish"],
        "agentic-kit init": ["push", "release_publish"],
        "agentic-kit dpa wrt-ch001-evidence": ["network_read"],
        "agentic-kit evidence finalize-log": ["push"],
        "agentic-kit evidence commit-paths": ["push"],
        "agentic-kit work-order upload": ["push"],
        "agentic-kit pr status": ["network_read"],
        "agentic-kit pr wait-ci": ["network_read"],
        "agentic-kit pr rerun-checks": ["network_read", "workflow_rerun"],
        "agentic-kit state freshness-check": ["network_read"],
        "agentic-kit transfer continue": ["fetch", "push"],
        "agentic-kit transfer patch-cycle-status": ["network_read"],
        "agentic-kit transfer rebase-on-upstream": ["fetch"],
        "agentic-kit transfer merge-upstream": ["none"],  # Local Git merge only; no GitHub merge, fetch or push.
        "agentic-kit transfer branch-delete": ["delete_remote", "push"],
        # KIT-GF-081: deletes the release branch through transfer branch-delete, reads tags, releases and PRs.
        "agentic-kit release abandon": ["delete_remote", "network_read", "push"],
        "agentic-kit transfer branch-create": ["push"],
        "agentic-kit transfer branch-switch": ["fetch"],
        "agentic-kit transfer pr-status": ["network_read"],
        "agentic-kit transfer post-merge-settle": ["fetch", "merge", "network_read", "pull_request", "push"],
        # tools/next-step.py publishes and removes temporary workflow evidence branches
        # through transfer_repo_actions; the subprocess hides this from the static scan.
        "agentic-kit workflow go": ["fetch", "network_read", "push"],
        "agentic-kit workflow run": ["fetch", "network_read", "push"],
        "agentic-kit workflow upload": ["network_read", "push"],
        "agentic-kit workflow upload-output": ["network_read", "push"],
        "agentic-kit workflow fail-report": ["network_read", "push"],
        "agentic-kit workflow cleanup": ["delete_remote", "fetch", "network_read", "push"],
    }
    if qualified in implementation_effects:
        return implementation_effects[qualified]
    if qualified == "agentic-kit transfer pr-close-superseded":
        return ["network_read", "pull_request"]
    if qualified == "agentic-kit release run":
        return ["merge", "pull_request", "push", "release_publish"]
    effects: set[str] = set()

    if any(term in qualified for term in ("fetch", "sync-main", "remote-work-start", "remote-next")):
        effects.add("fetch")
    if any(term in qualified for term in ("ci status", "pr-wait-ci", "pr-existing", "post-merge-check", "ls-remote")):
        effects.add("network_read")
    if any(term in qualified for term in ("push-current", "pr-create", "pr-complete", "work finish")):
        effects.add("push")
    if any(term in qualified for term in ("pr-create", "admin-refresh-pr", "evidence-pr-complete", "work finish")):
        effects.add("pull_request")
    if any(term in qualified for term in ("pr-merge", "pr-complete", "pr-closeout-complete", "post-merge-complete", "work finish")):
        effects.add("merge")
    if any(term in qualified for term in ("release-publish", "post-release-doi-closeout", "github-create")):
        effects.add("release_publish")
    if "delete-merged-work-branch" in qualified or "remote-branch-cleanup" in qualified:
        effects.add("delete_remote")
    if not effects:
        effects.add("none")
    return sorted(effects)


def _with_manifest_fields(command: dict[str, Any]) -> dict[str, Any]:
    enriched = dict(command)
    qualified_name = str(enriched.get("qualified_name") or "")
    enriched["safety"] = str(enriched.get("safety") or infer_safety(enriched))
    enriched["surface"] = str(enriched.get("surface") or infer_surface(enriched))
    enriched["task_tags"] = list(enriched.get("task_tags") or _task_tags(enriched))
    enriched["when_to_use"] = str(enriched.get("when_to_use") or _when_to_use(enriched))
    if qualified_name in LIFECYCLE_RANKS:
        enriched["lifecycle_rank"] = LIFECYCLE_RANKS[qualified_name]
    enriched["replaces_raw"] = list(
        enriched.get("replaces_raw") or RAW_REPLACEMENTS.get(qualified_name, ())
    )
    enriched["dry_run_available"] = bool(
        enriched.get("dry_run_available")
        if "dry_run_available" in enriched
        else _dry_run_available(enriched)
    )
    enriched["remote_effects"] = list(enriched.get("remote_effects") or infer_remote_effects(enriched))
    return enriched


def build_reference_from_app(app: Any) -> dict[str, Any]:
    root = get_command(app)
    commands: list[dict[str, Any]] = []
    if not hasattr(root, "commands"):
        command_name = str(getattr(root, "name", None) or "root")
        commands.append(_record_for([command_name], root))
        sha = manifest_sha(commands)
        return {
            "schema_version": 2,
            "kind": "agentic_kit_command_reference",
            "source": "generated_from_typer_click_registry",
            "generated_by": "scripts/generate_agentic_kit_command_reference.py",
            "successor_execution_contract": "docs/reports/handoff-packages/latest/execution_contract.json",
            "meta": {
                "schema_version": 1,
                "manifest_sha": sha,
                "generated_md": MD_PATH.as_posix(),
            },
            "commands": commands,
        }
    for name, command in sorted(root.commands.items()):
        nested = getattr(command, "commands", None)
        if isinstance(nested, dict):
            commands.extend(_walk([name], command))
        else:
            commands.append(_record_for([name], command))

    commands = sorted(commands, key=lambda item: item["qualified_name"])
    sha = manifest_sha(commands)
    return {
        "schema_version": 2,
        "kind": "agentic_kit_command_reference",
        "source": "generated_from_typer_click_registry",
        "generated_by": "scripts/generate_agentic_kit_command_reference.py",
        "successor_execution_contract": "docs/reports/handoff-packages/latest/execution_contract.json",
        "meta": {
            "schema_version": 1,
            "manifest_sha": sha,
            "generated_md": MD_PATH.as_posix(),
        },
        "commands": commands,
    }


def build_current_reference() -> dict[str, Any]:
    from agentic_project_kit.cli import app

    from .task_routes import task_routes_export
    data = build_reference_from_app(app)
    data["schema_version"] = 3
    data["task_routes"] = task_routes_export()
    data["meta"]["schema_version"] = 2
    data["meta"]["manifest_sha"] = manifest_identity(data)
    return data


def render_markdown(data: dict[str, Any]) -> str:
    commands = data.get("commands") or []
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    sha = str(meta.get("manifest_sha") or manifest_sha(commands))
    lines = [
        "# Agentic-kit command reference",
        "",
        f"GENERATED FROM agentic-kit-commands.json — do not edit; manifest_sha: {sha}",
        "",
        "> Successor handoff contract note: the machine-readable successor execution contract is written to `docs/reports/handoff-packages/latest/execution_contract.json`. This generated command reference points to the contract instead of duplicating local-command rules.",
        "",
        f"- Schema version: `{data['schema_version']}`",
        f"- Source: `{data['source']}`",
        f"- Command count: `{len(commands)}`",
        "",
        "## Commands",
        "",
    ]
    for command in commands:
        lines.append(f"### `{command['qualified_name']}`")
        lines.append("")
        lines.append(f"- Safety: `{command.get('safety', '')}`")
        lines.append(f"- Surface: `{command.get('surface', '')}`")
        lines.append(f"- When to use: {command.get('when_to_use', '')}")
        lines.append(f"- Dry-run available: `{bool(command.get('dry_run_available'))}`")
        remote_effects = command.get("remote_effects") or []
        lines.append("- Remote effects: " + ", ".join(f"`{item}`" for item in remote_effects))
        replaces = command.get("replaces_raw") or []
        if replaces:
            lines.append("- Replaces raw: " + ", ".join(f"`{item}`" for item in replaces))
        lines.append("")
        if command.get("help"):
            lines.append(str(command["help"]).strip())
            lines.append("")
        if command.get("params"):
            lines.append("| Parameter | Type | Options | Required | Default | Help |")
            lines.append("|---|---:|---|---:|---|---|")
            for param in command["params"]:
                opts = ", ".join(param.get("opts", []) + param.get("secondary_opts", []))
                default = "" if param.get("default") is None else f"`{param.get('default')}`"
                help_text = (param.get("help") or "").replace("\n", " ")
                lines.append(
                    f"| `{param.get('name')}` | `{param.get('param_type')}` | "
                    f"{opts} | `{param.get('required')}` | {default} | {help_text} |"
                )
            lines.append("")
        else:
            lines.append("_No parameters._")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def package_manifest_source_path(root: Path) -> Path:
    return root / PACKAGE_JSON_PATH


def _read_packaged_manifest_text() -> str:
    try:
        return (
            resources.files(PACKAGE_REFERENCE_PACKAGE)
            .joinpath(PACKAGE_JSON_RESOURCE)
            .read_text(encoding="utf-8")
        )
    except (FileNotFoundError, ModuleNotFoundError) as exc:
        raise FileNotFoundError(
            "Packaged agentic-kit command manifest is missing from the installed distribution; "
            "reinstall agentic-project-kit from a complete wheel or source checkout."
        ) from exc


def load_packaged_manifest() -> dict[str, Any]:
    return json.loads(_read_packaged_manifest_text())


def write_reference(root: Path) -> dict[str, Any]:
    data = build_current_reference()
    json_path = load_workspace(root).reference_file("agentic-kit-commands.json")
    md_path = load_workspace(root).reference_file("AGENTIC_KIT_COMMANDS.md")
    package_path = package_manifest_source_path(root)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    rendered_json = render_json(data)
    json_path.write_text(rendered_json, encoding="utf-8")
    md_path.write_text(render_markdown(data), encoding="utf-8")
    package_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.write_text(rendered_json, encoding="utf-8")
    return data


def load_manifest(
    root: Path,
    *,
    allow_package_fallback: bool = True,
    suppress_legacy_profile_warning: bool | None = None,
) -> dict[str, Any]:
    path = load_workspace(
        root,
        suppress_legacy_profile_warning=suppress_legacy_profile_warning,
    ).reference_file("agentic-kit-commands.json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if allow_package_fallback:
        return load_packaged_manifest()
    return json.loads(path.read_text(encoding="utf-8"))


class StaleCommandReferenceError(ValueError):
    """The reference is intact but differs from the active command registry."""


def load_current_manifest(root: Path) -> dict[str, Any]:
    """Resolve the authoritative reference and distinguish malformed data from drift."""
    data = load_manifest(root, allow_package_fallback=not _is_source_checkout(root))
    if not isinstance(data, dict):
        raise ValueError("The command reference must be an object.")
    commands = data.get("commands")
    if not isinstance(commands, list) or not commands or any(
        not isinstance(item, dict) or not isinstance(item.get("qualified_name"), str)
        or not item["qualified_name"].strip() for item in commands
    ):
        raise ValueError("The command reference has missing or invalid command records.")
    meta = data.get("meta")
    if not isinstance(meta, dict) or meta.get("manifest_sha") != manifest_identity(data):
        raise ValueError("The command reference identity does not match its content.")
    if data != build_current_reference():
        raise StaleCommandReferenceError("The command reference differs from the active Kit command registry.")
    return data


def _is_source_checkout(root: Path) -> bool:
    return (root / "src" / "agentic_project_kit").is_dir()


def evaluate_command_manifest(root: Path = Path(".")) -> CommandManifestAudit:
    root = root.resolve()
    findings: list[CommandManifestFinding] = []
    json_path = load_workspace(root).reference_file("agentic-kit-commands.json")
    md_path = load_workspace(root).reference_file("AGENTIC_KIT_COMMANDS.md")

    try:
        committed = load_manifest(root, allow_package_fallback=False)
    except Exception as exc:
        return CommandManifestAudit(
            root=root.as_posix(),
            findings=(CommandManifestFinding("BLOCK", "JSON_UNREADABLE", str(exc)),),
        )

    commands = committed.get("commands")
    if not isinstance(commands, list):
        findings.append(CommandManifestFinding("BLOCK", "COMMANDS_NOT_LIST", "commands is not a list"))
        commands = []

    current = build_current_reference()
    committed_names = {str(item.get("qualified_name")) for item in commands if isinstance(item, dict)}
    current_names = {
        str(item.get("qualified_name"))
        for item in current.get("commands", [])
        if isinstance(item, dict)
    }
    for name in sorted(current_names - committed_names):
        findings.append(CommandManifestFinding("BLOCK", "CLI_WITHOUT_JSON", name))
    for name in sorted(committed_names - current_names):
        findings.append(CommandManifestFinding("BLOCK", "JSON_WITHOUT_CLI", name))

    for command in commands:
        if not isinstance(command, dict):
            findings.append(CommandManifestFinding("BLOCK", "COMMAND_NOT_OBJECT", repr(command)))
            continue
        qualified = str(command.get("qualified_name") or "<unknown>")
        safety = command.get("safety")
        if safety not in SAFETY_VALUES:
            findings.append(
                CommandManifestFinding("BLOCK", "SAFETY_INVALID", f"{qualified}: {safety!r}")
            )
        surface = command.get("surface")
        if surface not in SURFACE_VALUES:
            findings.append(
                CommandManifestFinding("BLOCK", "SURFACE_INVALID", f"{qualified}: {surface!r}")
            )
        remote_effects = command.get("remote_effects")
        if (
            not isinstance(remote_effects, list)
            or not remote_effects
            or any(effect not in REMOTE_EFFECT_VALUES for effect in remote_effects)
            or ("none" in remote_effects and len(remote_effects) != 1)
        ):
            findings.append(
                CommandManifestFinding("BLOCK", "REMOTE_EFFECTS_INVALID", f"{qualified}: {remote_effects!r}")
            )
        replaces_raw = command.get("replaces_raw", [])
        if replaces_raw is None:
            replaces_raw = []
        if not isinstance(replaces_raw, list) or any(not str(item).strip() for item in replaces_raw):
            findings.append(
                CommandManifestFinding("BLOCK", "REPLACES_RAW_INVALID", f"{qualified}: {replaces_raw!r}")
            )

    meta = committed.get("meta") if isinstance(committed.get("meta"), dict) else {}
    expected_sha = manifest_identity(committed)
    if meta.get("manifest_sha") != expected_sha:
        findings.append(
            CommandManifestFinding(
                "BLOCK",
                "MANIFEST_SHA_MISMATCH",
                f"expected {expected_sha}, found {meta.get('manifest_sha')!r}",
            )
        )
    if meta.get("generated_md") != MD_PATH.as_posix():
        findings.append(
            CommandManifestFinding(
                "BLOCK",
                "GENERATED_MD_MISMATCH",
                f"expected {MD_PATH.as_posix()}, found {meta.get('generated_md')!r}",
            )
        )

    if committed.get("schema_version") == 3:
        from .task_selection import validate_routes
        for reason in validate_routes(committed.get("task_routes"), committed):
            findings.append(CommandManifestFinding("BLOCK", "TASK_ROUTES_INVALID", reason))
    if committed != current:
        findings.append(
            CommandManifestFinding("BLOCK", "JSON_DRIFT", f"{json_path.as_posix()} differs from CLI")
        )
    if _is_source_checkout(root):
        package_path = package_manifest_source_path(root)
        try:
            packaged = json.loads(package_path.read_text(encoding="utf-8"))
        except Exception as exc:
            findings.append(
                CommandManifestFinding(
                    "BLOCK",
                    "PACKAGE_JSON_UNREADABLE",
                    f"{package_path.as_posix()}: {exc}",
                )
            )
        else:
            if packaged != current:
                findings.append(
                    CommandManifestFinding(
                        "BLOCK",
                        "PACKAGE_JSON_DRIFT",
                        f"{package_path.as_posix()} differs from CLI",
                    )
                )
    expected_md = render_markdown(committed)
    actual_md = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
    if actual_md != expected_md:
        findings.append(
            CommandManifestFinding("BLOCK", "MD_DRIFT", f"{md_path.as_posix()} differs from generator")
        )
    from agentic_project_kit.chat_entrypoint_contract import audit_entrypoint_manifest_references

    for finding in audit_entrypoint_manifest_references(root, committed):
        findings.append(CommandManifestFinding("BLOCK", finding["code"], finding["message"]))

    return CommandManifestAudit(root=root.as_posix(), findings=tuple(findings))


def render_command_manifest_audit(audit: CommandManifestAudit) -> str:
    lines = [
        "COMMAND_MANIFEST_AUDIT",
        f"STATUS={audit.status}",
        f"FINDING_COUNT={len(audit.findings)}",
        f"BLOCKER_COUNT={len(audit.blockers)}",
    ]
    for finding in audit.findings:
        lines.append(f"FINDING={finding.severity}|{finding.code}|{finding.message}")
    return "\n".join(lines) + "\n"
