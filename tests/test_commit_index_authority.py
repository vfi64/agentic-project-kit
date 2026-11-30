"""Inventory source call sites that commit the index without a path selection."""

import ast
from collections import Counter
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "src" / "agentic_project_kit"
GUARDED = {
    ("agent_command_runner.py", "stage_commit_push"),
    ("evidence_commit_paths.py", "commit_paths"),
    ("evidence_finalize_log.py", "finalize_log"),
    ("transfer_repo_actions.py", "_commit_paths_unlocked"),
    ("terminal_logging.py", "upload_terminal_output"),
    ("next_turn_evidence.py", "commit_and_push_evidence"),
    ("transfer_remote_next.py", "_attempt_report_commit_ack_push"),
    ("transfer_remote_next.py", "_attempt_final_report_projection_commit_push"),
}
# One entry per command, including repeated commands in the same function.
# Fixtures create their own scratch histories; init creates a new project.
EXISTING = {
    "cli_commands/init.py": ("Initialize a freshly generated project.", 1),
    "dpa_fixture_evidence.py": ("Build synthetic DPA histories.", 2),
    "greenfield_projection_transition.py": ("Build projection transition fixtures.", 8),
    "greenfield_retest.py": ("Seed disposable Greenfield test workspaces.", 2),
    "greenfield_retest_release.py": ("Seed disposable release histories.", 3),
    "greenfield_retest_return.py": ("Seed disposable external-return histories.", 8),
    # Existing product paths with their own explicit index behavior.
    "work_order_uploader.py": ("Checks that the staged set is exactly the result log.", 1),
    "work_rescue.py": ("Intentionally saves all local changes on a rescue branch.", 1),
}
OPTIONS_WITH_VALUES = {"-m", "--message", "-F", "--file", "-C", "--reuse-message",
                       "-c", "--reedit-message", "-t", "--template", "--author",
                       "--date", "--fixup", "--squash", "--trailer", "--cleanup"}


def literal(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def call_name(call):
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return ""


def uses_whole_index(argv):
    skip_value = False
    for node in argv:
        if skip_value:
            skip_value = False
            continue
        token = literal(node)
        if token == "--":
            return node is argv[-1]
        if token is None or not token.startswith("-"):
            return False
        skip_value = token in OPTIONS_WITH_VALUES
    return True


def commit_sites(source):
    module = ast.parse(source)
    parents = {child: node for node in ast.walk(module) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(module):
        parent = parents.get(node)
        if isinstance(node, (ast.List, ast.Tuple)):
            argv = node.elts
            if argv and literal(argv[0]) == "git":
                argv = argv[1:]
                if isinstance(parent, ast.Call) and call_name(parent) == "CompletedProcess":
                    continue
            elif not isinstance(parent, ast.Call) or call_name(parent) not in {"git", "_run_git"}:
                continue
        elif isinstance(node, ast.Call) and call_name(node) in {"git", "_run_git"}:
            argv = node.args
            if argv and literal(argv[0]) != "commit":
                argv = argv[1:]
        else:
            continue
        if not argv or literal(argv[0]) != "commit" or not uses_whole_index(argv[1:]):
            continue
        function = parent
        while function is not None and not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = parents.get(function)
        yield node.lineno, function


def unguarded_commits(source):
    for line, function in commit_sites(source):
        if function is None or not any(
            isinstance(node, ast.Call) and call_name(node) == "foreign_staging_error" and node.lineno < line
            for node in ast.walk(function)
        ):
            yield line, function.name if function else "<module>"


def test_index_commits_have_a_preflight_or_a_reviewed_baseline_exception():
    legacy = Counter()
    unguarded = []
    guarded = set()
    for path in SOURCE.rglob("*.py"):
        relative = path.relative_to(SOURCE).as_posix()
        source = path.read_text(encoding="utf-8")
        failing = set(unguarded_commits(source))
        for line, function in commit_sites(source):
            name = function.name if function else "<module>"
            if (line, name) not in failing and (relative, name) in GUARDED:
                guarded.add((relative, name))
            elif relative in EXISTING and (relative, name) not in GUARDED:
                legacy[relative] += 1
            else:
                unguarded.append(f"{relative}:{line} ({name})")
    assert not unguarded, unguarded
    assert guarded == GUARDED
    assert legacy == Counter({path: count for path, (_, count) in EXISTING.items()})


def test_removing_each_preflight_exposes_its_commit():
    for relative, function in sorted(GUARDED):
        source = (SOURCE / relative).read_text(encoding="utf-8")
        without_preflight = source.replace("staging_error = foreign_staging_error(", "staging_error = removed_check(")
        assert any(name == function for _, name in unguarded_commits(without_preflight)), relative
