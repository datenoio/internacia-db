"""Every country record has a common name in each UN official language.

``other_names`` holds one entry per UN official language, in the order ``ar``, ``zh``, ``en``,
``fr``, ``ru``, ``es``. ``client.countries.normalize`` in the internacia SDK and the fuzzy SQL in
the docs match names against these entries. The December 2025 import took them from Wikidata
labels through ``wikidata_id``, so it skipped CO, NI and PT, which had no ``wikidata_id`` yet.
It skipped AN (obsolete), JG (grouping) and KV (now XK) for the same reason. XA, XN, XS and
XT came in June 2026 without names. All of them got names on 2026-12-11, so the rule covers
every record, whatever its ``code_status``.
"""

import duckdb
import pytest

from internacia_builder.paths import datasets_dir, project_root
from internacia_builder.yaml_io import safe_load

COUNTRIES_DIR = project_root() / "data" / "countries"
DUCKDB_PATH = datasets_dir() / "internacia.duckdb"
UN_LANGUAGES = ["ar", "zh", "en", "fr", "ru", "es"]
RESTORED_NAMES = {
    "哥伦比亚": "CO",
    "Колумбия": "CO",
    "نيكاراغوا": "NI",
    "Никарагуа": "NI",
    "Colombie": "CO",
    "البرتغال": "PT",
    "Португалия": "PT",
    "Antillas Neerlandesas": "AN",
    "海峡群岛": "JG",
    "Abjasia": "XA",
    "Косово": "XK",
    "Республика Арцах": "XN",
    "Ossétie du Sud": "XS",
    "Приднестровье": "XT",
}


def _country_records() -> list[dict]:
    return [safe_load(path.read_text(encoding="utf-8")) or {} for path in sorted(COUNTRIES_DIR.glob("*.yaml"))]


def test_countries_have_un_language_names():
    records = _country_records()
    assert records
    wrong = {}
    for record in records:
        names = record.get("other_names") or []
        ids = [n.get("id") for n in names if isinstance(n, dict)]
        blank = [n.get("id") for n in names if isinstance(n, dict) and not str(n.get("name") or "").strip()]
        if ids != UN_LANGUAGES or blank:
            wrong[record.get("code")] = {"ids": ids, "blank": blank}
    assert not wrong, f"other_names must list {UN_LANGUAGES} in order, each with a name: {wrong}"


@pytest.mark.skipif(not DUCKDB_PATH.is_file(), reason="internacia.duckdb not built")
@pytest.mark.parametrize(("query", "code"), sorted(RESTORED_NAMES.items()))
def test_restored_names_match_built_countries(query, code):
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        rows = con.execute(
            "SELECT DISTINCT c.code FROM countries c, UNNEST(c.other_names) AS t(o) WHERE o.name = ? ORDER BY 1",
            [query],
        ).fetchall()
    assert [r[0] for r in rows] == [code]
