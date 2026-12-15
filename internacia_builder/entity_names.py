"""The ``entity_names`` table: every name variant of every entity, one row per name.

Countries, intblocks and trade agreements keep their names in several nested shapes
(``other_names`` as ``{id, name}`` or ``{lang, name}``, ``acronyms`` as ``{lang, value}``,
``native_names`` as a map, ``common_names`` as a list). This module flattens them, plus the
retired ids of the alias files, into one long table for entity linking.
See ``openspec/changes/archive/2026-12-15-add-entity-names-table``.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

ENTITY_KINDS = ["country", "intblock", "trade_agreement"]
NAME_TYPES = [
    "primary",
    "official",
    "other",
    "common",
    "acronym",
    "native_official",
    "native_common",
    "demonym",
    "former_id",
]
SOURCE_FIELDS = [
    "name",
    "official_name",
    "other_names",
    "common_names",
    "native_names.official",
    "native_names.common",
    "demonyms",
    "acronyms",
    "countries_aliases",
    "intblocks_aliases",
]
# BCP 47 tag for an undetermined language: the source value has no language code.
UNDETERMINED = "und"
# Alias reasons whose old id now means the target. ``disambiguated`` ids can be live ids of
# other entities, ``moved`` ids are unchanged, and ``retired`` ids have no target.
FORMER_ID_REASONS = ("renamed", "merged")

PRIMARY_KEY = ("entity_kind", "entity_id", "source_field", "lang", "name")


def canonical_lang(code: Any) -> str:
    """Return ``code`` in BCP 47 canonical case, or ``und`` when it is missing or blank.

    The language subtag is lower case, a 4-letter script subtag title case, a 2-letter region
    subtag upper case, and every other subtag lower case. Subtags after a singleton
    (``x-...``) are lower case. Nothing else about the code changes.
    """
    if code is None:
        return UNDETERMINED
    text = str(code).strip()
    if not text:
        return UNDETERMINED
    parts = text.split("-")
    out = [parts[0].lower()]
    extension = False
    for part in parts[1:]:
        if len(part) == 1:
            extension = True
        if extension:
            out.append(part.lower())
        elif len(part) == 4 and part.isalpha():
            out.append(part.title())
        elif len(part) == 2 and part.isalpha():
            out.append(part.upper())
        else:
            out.append(part.lower())
    return "-".join(out)


def _text(value: Any) -> str | None:
    """The name as stored, or None for a missing or blank value."""
    if value is None or isinstance(value, bool):
        return None
    text = value if isinstance(value, str) else str(value)
    return text if text.strip() else None


def _map_items(value: Any) -> Iterable[tuple[Any, Any]]:
    """Items of a ``native_names`` map given as a dict, ``(key, value)`` pairs or ``{key, value}`` dicts."""
    if isinstance(value, dict):
        return value.items()
    items = []
    for item in value or []:
        if isinstance(item, dict) and "key" in item:
            items.append((item.get("key"), item.get("value")))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            items.append((item[0], item[1]))
    return items


class _Collector:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, ...], dict[str, str]] = {}

    def add(self, kind: str, entity_id: Any, name: Any, lang: Any, name_type: str, source_field: str) -> None:
        text = _text(name)
        eid = _text(entity_id)
        if text is None or eid is None:
            return
        row = {
            "entity_kind": kind,
            "entity_id": eid,
            "name": text,
            "lang": canonical_lang(lang),
            "name_type": name_type,
            "source_field": source_field,
        }
        self.rows.setdefault(tuple(row[k] for k in PRIMARY_KEY), row)

    def add_list(
        self, kind: str, entity_id: Any, items: Any, value_key: str, lang_key: str, name_type: str, source_field: str
    ) -> None:
        for item in items or []:
            if isinstance(item, dict):
                self.add(kind, entity_id, item.get(value_key), item.get(lang_key), name_type, source_field)

    def sorted_rows(self) -> list[dict[str, str]]:
        return [self.rows[key] for key in sorted(self.rows)]


def build_entity_name_rows(
    countries: list[dict[str, Any]],
    intblocks: list[dict[str, Any]],
    trade_agreements: list[dict[str, Any]],
    intblock_aliases: list[dict[str, Any]],
    country_aliases: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Derive ``entity_names`` rows, sorted by the primary key, from the export rows."""
    out = _Collector()

    for c in countries:
        code = c.get("code")
        out.add("country", code, c.get("name"), None, "primary", "name")
        out.add("country", code, c.get("official_name"), None, "official", "official_name")
        out.add_list("country", code, c.get("other_names"), "name", "id", "other", "other_names")
        for name in c.get("common_names") or []:
            out.add("country", code, name, None, "common", "common_names")
        for lang, names in _map_items(c.get("native_names")):
            if isinstance(names, dict):
                out.add("country", code, names.get("official"), lang, "native_official", "native_names.official")
                out.add("country", code, names.get("common"), lang, "native_common", "native_names.common")
        demonyms = c.get("demonyms")
        if isinstance(demonyms, dict):
            for form in ("female", "male"):
                out.add("country", code, demonyms.get(form), None, "demonym", "demonyms")

    for i in intblocks:
        iid = i.get("id")
        out.add("intblock", iid, i.get("name"), None, "primary", "name")
        out.add_list("intblock", iid, i.get("other_names"), "name", "id", "other", "other_names")
        out.add_list("intblock", iid, i.get("acronyms"), "value", "lang", "acronym", "acronyms")

    for a in trade_agreements:
        aid = a.get("id")
        out.add("trade_agreement", aid, a.get("name"), None, "primary", "name")
        out.add_list("trade_agreement", aid, a.get("other_names"), "name", "lang", "other", "other_names")
        out.add_list("trade_agreement", aid, a.get("acronyms"), "value", "lang", "acronym", "acronyms")

    known = {
        "intblock": {str(i.get("id")) for i in intblocks},
        "trade_agreement": {str(a.get("id")) for a in trade_agreements},
    }
    for alias in intblock_aliases:
        target = alias.get("target")
        if alias.get("reason") not in FORMER_ID_REASONS or not target or alias.get("alias") == target:
            continue
        kind = "trade_agreement" if alias.get("target_dataset") == "trade_agreements" else "intblock"
        if str(target) in known[kind]:
            out.add(kind, target, alias.get("alias"), None, "former_id", "intblocks_aliases")

    codes = {str(c.get("code")) for c in countries}
    by_iso3 = {str(c["iso3code"]): str(c.get("code")) for c in countries if c.get("iso3code")}
    for alias in country_aliases:
        target = str(alias.get("target") or "")
        if alias.get("reason") not in FORMER_ID_REASONS or not target:
            continue
        code = target if target in codes else by_iso3.get(target)
        if code and alias.get("alias") != code:
            out.add("country", code, alias.get("alias"), None, "former_id", "countries_aliases")

    return out.sorted_rows()
