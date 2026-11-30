"""Load YAML with libyaml's C parser when PyYAML was built with it.

``yaml.safe_load`` always uses the pure-Python parser, which is about eight times slower: on the
1,600 source records it cost a build ~30% of its time. ``CSafeLoader`` resolves the same safe
tags into the same Python objects, so the build's output is byte-for-byte the same.

Only loading goes through libyaml. Keep dumping on PyYAML's Python emitter: libyaml escapes
characters outside the Basic Multilingual Plane, so ``flag_emoji: 🇦🇩`` would be written as
``"\\U0001F1E6\\U0001F1E9"`` and the ``*.yaml.zst`` exports would change.

``ruff`` bans ``yaml.safe_load`` (``TID251`` in ``pyproject.toml``); use :func:`safe_load`.

PyYAML accepts a mapping that repeats a key and keeps only the last value. A ``git merge`` can
produce such a file without a conflict (two branches each add a top-level ``links:`` block), and
one side's data then disappears without an error. :func:`load_with_duplicate_keys` loads like
:func:`safe_load` and also reports every repeated key; the validators use it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import IO, Any

import yaml

SafeLoader: type[yaml.SafeLoader] = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def safe_load(stream: str | bytes | IO[str] | IO[bytes]) -> Any:
    """Parse one YAML document like ``yaml.safe_load``, through libyaml when available."""
    return yaml.load(stream, Loader=SafeLoader)  # noqa: S506  (a safe loader)


@dataclass(frozen=True)
class DuplicateKey:
    """A mapping key that appears twice: ``line`` repeats the key first seen at ``first_line`` (1-based)."""

    key: str
    line: int
    first_line: int


class _DuplicateKeyLoader(SafeLoader):  # type: ignore[misc, valid-type]
    """The safe loader, recording repeated scalar keys of every mapping it builds."""

    def __init__(self, stream: str | bytes | IO[str] | IO[bytes]) -> None:
        super().__init__(stream)
        self.duplicate_keys: list[DuplicateKey] = []

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: dict[tuple[str, str], int] = {}
        for key_node, _ in node.value:
            if not isinstance(key_node, yaml.ScalarNode):
                continue
            key = (key_node.tag, key_node.value)
            line = key_node.start_mark.line + 1
            if key in seen:
                self.duplicate_keys.append(DuplicateKey(key_node.value, line, seen[key]))
            else:
                seen[key] = line
        return super().construct_mapping(node, deep=deep)


def load_with_duplicate_keys(stream: str | bytes | IO[str] | IO[bytes]) -> tuple[Any, list[DuplicateKey]]:
    """Parse one YAML document like :func:`safe_load`; also return the keys a mapping repeats."""
    loader = _DuplicateKeyLoader(stream)
    try:
        return loader.get_single_data(), loader.duplicate_keys
    finally:
        loader.dispose()
