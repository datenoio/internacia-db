"""Intblock ``other_names`` in Chinese are Simplified (openspec: normalize-intblock-chinese-names).

``zh`` entries come from the Wikidata ``zh-hans`` label (or ``zh-cn``), never the mixed-script ``zh``
label, so a Simplified query such as 拉丁美洲一体化协会 finds the record. OpenCC is a dev-only
dependency (``requirements-dev.txt``): it decides which characters are Traditional, instead of a
hand-picked character list.
"""

import duckdb
import pytest

from internacia_builder.paths import datasets_dir, project_root
from internacia_builder.yaml_io import safe_load

INTBLOCKS_DIR = project_root() / "data" / "intblocks"
DUCKDB_PATH = datasets_dir() / "internacia.duckdb"
SIMPLIFIED_QUERIES = {
    "拉丁美洲一体化协会": "ALADI",
    "灵猫六国": "CIVETS",
    "G33联盟": "G33",
    "上海合作组织": "SCO",
    "七国集团": "G7",
    "联合国开发计划署": "UNDP",
    "联合国环境署": "UNEP",
    "魏玛三角": "WIEMARTRIANGLE",
}


def _chinese_names() -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = {}
    for path in sorted(INTBLOCKS_DIR.rglob("*.yaml")):
        record = safe_load(path.read_text(encoding="utf-8")) or {}
        names = [
            (str(n.get("id")), str(n.get("name")))
            for n in record.get("other_names") or []
            if isinstance(n, dict) and str(n.get("id") or "").lower().startswith(("zh", "zho", "cmn"))
        ]
        if names:
            out[str(record.get("id"))] = names
    return out


def test_intblock_chinese_names_contain_no_traditional_characters():
    opencc = pytest.importorskip("opencc")
    t2s = opencc.OpenCC("t2s")
    traditional = {
        f"{record}: {name}": "".join(c for c in name if t2s.convert(c) != c)
        for record, names in _chinese_names().items()
        for _, name in names
        if t2s.convert(name) != name
    }
    assert not traditional, f"intblock zh other_names with Traditional characters (name: characters): {traditional}"


def test_zh_is_the_only_chinese_id():
    others = {record: names for record, names in _chinese_names().items() if any(lang != "zh" for lang, _ in names)}
    assert not others, f"use id 'zh' (Simplified) only in intblock other_names: {others}"


def test_no_repeated_zh_name_in_a_record():
    repeated = {record: names for record, names in _chinese_names().items() if len(set(names)) < len(names)}
    assert not repeated, repeated


@pytest.mark.parametrize(("query", "record"), sorted(SIMPLIFIED_QUERIES.items()))
def test_simplified_query_matches_source_record(query, record):
    matches = sorted(r for r, names in _chinese_names().items() if any(name == query for _, name in names))
    assert matches == [record]


@pytest.mark.skipif(not DUCKDB_PATH.is_file(), reason="internacia.duckdb not built")
@pytest.mark.parametrize(("query", "record"), sorted(SIMPLIFIED_QUERIES.items()))
def test_simplified_query_matches_built_intblocks(query, record):
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        rows = con.execute(
            "SELECT DISTINCT i.id FROM intblocks i, UNNEST(i.other_names) AS t(o) WHERE o.name = ? ORDER BY 1",
            [query],
        ).fetchall()
    assert [r[0] for r in rows] == [record]
