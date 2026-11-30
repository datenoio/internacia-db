"""Rules on the YAML source files themselves, before any record is interpreted."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from internacia_builder.yaml_io import DuplicateKey

Issue = dict[str, Any]


def check_duplicate_keys(duplicates: list[tuple[str, DuplicateKey]]) -> list[Issue]:
    """A mapping key repeated in one file: YAML keeps only the last value, so the first is lost.

    A ``git merge`` can produce this without a conflict, when two branches each add the same
    top-level block (``links:``) in different places of a record.
    """
    return [
        {
            "issue_type": "DUPLICATE_YAML_KEY",
            "file_path": path,
            "record_id": Path(path).stem,
            "field": dup.key,
            "current_value": f"lines {dup.first_line} and {dup.line}",
            "suggested_action": (
                f"key '{dup.key}' appears at lines {dup.first_line} and {dup.line}; YAML keeps only the "
                "last value, so merge the two into one"
            ),
        }
        for path, dup in duplicates
    ]
