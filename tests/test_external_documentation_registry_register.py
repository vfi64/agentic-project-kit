"""`doc-registry register` in adopting workspaces: the scaffolded registry must be usable."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from agentic_project_kit.cli import app
from agentic_project_kit.documentation_registry_text import append_documentation_registry_entry_text

REGISTRY = ".agentic/registries/documentation.yaml"
SCAFFOLD = "schema_version: 1\ndocuments: []\n"


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    for path, text in {
        ".agentic/config.yaml": "kit_schema_version: 2\nprofile: generic\npublication: none\n"
                                "hygiene:\n  doc_lifecycle: warn\nmodules:\n  transfer: false\n",
        REGISTRY: SCAFFOLD,
        "README.md": "# Product\n",
        "docs/GUIDE.md": "# Guide\n",
    }.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    return tmp_path


def register(root: Path, path: str, document_class: str = "user-facing description") -> dict:
    result = CliRunner().invoke(app, ["doc-registry", "register", "--root", str(root), "--path", path,
                                      "--class", document_class, "--json"])
    payload = json.loads(result.stdout)
    assert result.exit_code == (0 if payload["result_status"] == "PASS" else 1), result.output
    return payload


def stored(root: Path) -> dict:
    return yaml.safe_load((root / REGISTRY).read_text(encoding="utf-8"))


def assert_audit_passes(root: Path) -> None:
    result = CliRunner().invoke(app, ["docs-audit", "--root", str(root), "--json"])
    assert result.exit_code == 0, result.output


def test_register_accepts_the_registry_written_by_workspace_init(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("# Product\n", encoding="utf-8")
    init = CliRunner().invoke(app, ["workspace", "init", "--root", str(tmp_path), "--execute", "--json"])
    assert init.exit_code == 0, init.output
    assert stored(tmp_path) == {"schema_version": 1, "documents": []}

    assert register(tmp_path, "README.md")["written"] is True
    assert stored(tmp_path) == {"schema_version": 1, "documents": [
        {"path": "README.md", "class": "user-facing description", "owner": "maintainers"}]}


def test_register_adds_several_documents_and_keeps_the_audit_green(workspace: Path) -> None:
    assert register(workspace, "README.md")["result_status"] == "PASS"
    assert register(workspace, "docs/GUIDE.md", "planning")["result_status"] == "PASS"
    assert [d["path"] for d in stored(workspace)["documents"]] == ["README.md", "docs/GUIDE.md"]
    assert register(workspace, "README.md")["code"] == "FAIL_DUPLICATE_PATH"
    assert_audit_passes(workspace)


def test_register_inserts_before_following_sections(workspace: Path) -> None:
    facts = ("canonical_facts:\n- id: product.name\n  value: Product\n  managed_paths: [README.md]\n"
             "  projection: '# {value}'\n")
    (workspace / REGISTRY).write_text(SCAFFOLD + "\n# Facts follow.\n" + facts, encoding="utf-8")
    before = stored(workspace)["canonical_facts"]

    for path in ("README.md", "docs/GUIDE.md"):
        assert register(workspace, path)["result_status"] == "PASS"

    after = stored(workspace)
    assert after["canonical_facts"] == before
    assert [d["path"] for d in after["documents"]] == ["README.md", "docs/GUIDE.md"]
    assert (workspace / REGISTRY).read_text(encoding="utf-8").endswith("\n# Facts follow.\n" + facts)


def test_register_accepts_only_standard_and_declared_classes(workspace: Path) -> None:
    assert register(workspace, "README.md", "handbook")["code"] == "FAIL_UNKNOWN_CLASS"
    (workspace / REGISTRY).write_text(SCAFFOLD + "class_rules:\n  handbook: {}\n", encoding="utf-8")
    assert register(workspace, "README.md", "handbook")["result_status"] == "PASS"
    assert_audit_passes(workspace)


@pytest.mark.parametrize("text", [
    "schema_version: 2\ndocuments: []\n",
    "schema_version: 1\ndocuments: wrong\n",
    "schema_version: 1\ndocuments: []\nclass_rules: wrong\n",
    "schema_version: 1\ndocuments:\n- path: docs/missing.md\n  class: planning\n  owner: me\n",
])
def test_register_still_rejects_invalid_external_registries(workspace: Path, text: str) -> None:
    (workspace / REGISTRY).write_text(text, encoding="utf-8")
    result = register(workspace, "README.md")
    assert result["code"] == "FAIL_INVALID_REGISTRY" and result["findings"]
    assert (workspace / REGISTRY).read_text(encoding="utf-8") == text


def test_register_leaves_unsupported_layout_untouched(workspace: Path) -> None:
    text = "schema_version: 1\ndocuments: [{path: docs/GUIDE.md, class: planning, owner: me}]\n"
    (workspace / REGISTRY).write_text(text, encoding="utf-8")
    result = register(workspace, "README.md")
    assert result["code"] == "FAIL_REGISTRY_LAYOUT" and result["written"] is False
    assert (workspace / REGISTRY).read_text(encoding="utf-8") == text


@pytest.mark.parametrize("registry", [
    "version: 1\ndocuments: []  # none yet\nfacts: {a: 1}\n",
    "version: 1\ndocuments:\n- path: a.md\n  class: planning\n  owner: me\n\n# next\nfacts: {a: 1}\n",
    "version: 1\ndocuments:\n  - path: a.md\n    class: planning\n    owner: me\n    tags:\n      - x\nfacts: {a: 1}\n",
    "nested:\n  documents:\n  - x\ndocuments:\n- path: a.md\n  class: planning\n  owner: me\n",
])
def test_append_changes_only_the_documents_list(registry: str) -> None:
    before = yaml.safe_load(registry)
    after = yaml.safe_load(append_documentation_registry_entry_text(
        registry, path="b.md", document_class="planning", owner="me"))
    entry = {"path": "b.md", "class": "planning", "owner": "me"}
    assert after == {**before, "documents": [*before["documents"], entry]}
