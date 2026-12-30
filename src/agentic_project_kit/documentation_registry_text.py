"""Text edits of a documentation registry that keep its formatting and comments."""
from __future__ import annotations

import re

import yaml

_EMPTY_LIST = re.compile(r"documents:\s*\[\s*\]\s*(#.*)?")
_BLOCK_LIST = re.compile(r"documents:\s*(#.*)?")


def append_documentation_registry_entry_text(
    registry_text: str,
    *,
    path: str,
    document_class: str,
    owner: str,
    extra: dict[str, str] | None = None,
) -> str:
    """Append one document entry without reserializing the full YAML registry.

    The entry goes to the end of the top-level documents list, before any following
    section. An empty flow list, as written by workspace init, becomes a block list.
    """
    lines = registry_text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("documents:")), None)
    if start is None:
        raise ValueError("documentation registry is missing a top-level documents list")
    if _EMPTY_LIST.fullmatch(lines[start]):
        lines[start] = re.sub(r"\s*\[\s*\]", "", lines[start], count=1)
    elif not _BLOCK_LIST.fullmatch(lines[start]):
        raise ValueError("documentation registry documents must be a block list")

    item_indent: str | None = None
    insert_at = start + 1
    for index in range(start + 1, len(lines)):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith((" ", "- ")) and line != "-":
            break
        if item_indent is None and line.lstrip().startswith("-"):
            item_indent = line[: len(line) - len(line.lstrip())]
        insert_at = index + 1

    entry = yaml.safe_dump(
        {
            "path": path,
            "class": document_class,
            "owner": owner,
            **(extra or {}),
        },
        sort_keys=False,
        allow_unicode=True,
    ).splitlines()
    indent = item_indent or ""
    lines[insert_at:insert_at] = [f"{indent}- {entry[0]}", *(f"{indent}  {line}" for line in entry[1:])]
    return "\n".join(lines) + "\n"
