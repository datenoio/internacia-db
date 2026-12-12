"""Country ``other_names`` in Chinese are Simplified (openspec: normalize-country-chinese-names).

The ``zh`` entry is the Wikidata ``zh-hans`` label, so a Simplified query such as 德国 finds the
country. OpenCC is a dev-only dependency (``requirements-dev.txt``): it decides which characters
are Traditional, instead of a hand-picked character list.
"""

import duckdb
import pytest

from internacia_builder.paths import datasets_dir, project_root
from internacia_builder.yaml_io import safe_load

COUNTRIES_DIR = project_root() / "data" / "countries"
DUCKDB_PATH = datasets_dir() / "internacia.duckdb"
SIMPLIFIED_QUERIES = {
    "德国": "DE",
    "俄罗斯": "RU",
    "韩国": "KR",
    "朝鲜": "KP",
    "台湾": "TW",
    "贝宁": "BJ",
    "尼日利亚": "NG",
}


def _chinese_names() -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = {}
    for path in sorted(COUNTRIES_DIR.glob("*.yaml")):
        record = safe_load(path.read_text(encoding="utf-8")) or {}
        names = [
            (str(n.get("id")), str(n.get("name")))
            for n in record.get("other_names") or []
            if isinstance(n, dict) and str(n.get("id") or "").lower().startswith(("zh", "zho", "cmn"))
        ]
        if names:
            out[str(record.get("code"))] = names
    return out


def test_country_chinese_names_contain_no_traditional_characters():
    opencc = pytest.importorskip("opencc")
    t2s = opencc.OpenCC("t2s")
    traditional = {
        code: (name, "".join(c for c in name if t2s.convert(c) != c))
        for code, names in _chinese_names().items()
        for lang, name in names
        if lang == "zh" and t2s.convert(name) != name
    }
    assert not traditional, f"zh other_names with Traditional characters (record: (name, characters)): {traditional}"


def test_zh_is_the_only_chinese_id():
    others = {code: names for code, names in _chinese_names().items() if any(lang != "zh" for lang, _ in names)}
    assert not others, f"use id 'zh' (Simplified) only in country other_names: {others}"


def test_at_most_one_zh_name_per_country():
    repeated = {code: names for code, names in _chinese_names().items() if len(names) > 1}
    assert not repeated, repeated


@pytest.mark.parametrize(("query", "code"), sorted(SIMPLIFIED_QUERIES.items()))
def test_simplified_query_matches_source_record(query, code):
    matches = sorted(c for c, names in _chinese_names().items() if any(name == query for _, name in names))
    assert matches == [code]


@pytest.mark.skipif(not DUCKDB_PATH.is_file(), reason="internacia.duckdb not built")
@pytest.mark.parametrize(("query", "code"), sorted(SIMPLIFIED_QUERIES.items()))
def test_simplified_query_matches_built_countries(query, code):
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        rows = con.execute(
            "SELECT DISTINCT c.code FROM countries c, UNNEST(c.other_names) AS t(o) WHERE o.name = ? ORDER BY 1",
            [query],
        ).fetchall()
    assert [r[0] for r in rows] == [code]
