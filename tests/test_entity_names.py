"""Tests for the ``entity_names`` derivation (openspec/changes/archive/2026-12-15-add-entity-names-table)."""

import pyarrow as pa
import pytest

from internacia_builder.entity_names import (
    ENTITY_KINDS,
    NAME_TYPES,
    PRIMARY_KEY,
    SOURCE_FIELDS,
    build_entity_name_rows,
    canonical_lang,
)
from internacia_builder.schemas import get_entity_names_schema

FRANCE = {
    "code": "FR",
    "iso3code": "FRA",
    "name": "France",
    "official_name": "French Republic",
    "other_names": [{"id": "es", "name": "Francia"}, {"id": "it", "name": "Francia"}, {"id": "fr", "name": "France"}],
    "common_names": ["French Republic"],
    "native_names": {"fr": {"official": "République française", "common": "France"}},
    "demonyms": {"female": "French", "male": "French"},
}
KOSOVO = {"code": "XK", "iso3code": "XKX", "name": "Kosovo", "official_name": "", "demonyms": None}
NATO = {
    "id": "NATO",
    "name": "North Atlantic Treaty Organization",
    "other_names": [{"id": "zh-hant", "name": "北大西洋公約組織"}],
    "acronyms": [{"lang": "de", "value": "NAVO"}, {"lang": "en", "value": "NATO"}],
    "includes": [{"id": "FR", "name": "Display label only", "type": "country"}],
}
UNASUR = {"id": "UNASUR", "name": "Union of South American Nations"}
CAFBANK = {"id": "CAFBANK", "name": "CAF – Development Bank of Latin America and the Caribbean"}
CAF = {"id": "CAF", "name": "Another organization"}
AGREEMENT = {
    "id": "AEC",
    "name": "Treaty Establishing the African Economic Community",
    "other_names": [{"lang": "fr", "name": "Communauté économique africaine"}],
    "acronyms": [{"lang": "en", "value": "AEC"}],
}
MOVED = {"id": "MOVEDTA", "name": "A moved agreement"}
INTBLOCK_ALIASES = [
    {"alias": "USAN", "target": "UNASUR", "reason": "merged", "target_dataset": "intblocks"},
    {"alias": "CAF", "target": "CAFBANK", "reason": "disambiguated", "target_dataset": "intblocks"},
    {"alias": "MOVEDTA", "target": "MOVEDTA", "reason": "moved", "target_dataset": "trade_agreements"},
    {"alias": "TELESUR", "target": None, "reason": "retired", "target_dataset": None},
]
COUNTRY_ALIASES = [
    {"alias": "KV", "target": "XK", "reason": "renamed"},
    {"alias": "KSV", "target": "XKX", "reason": "renamed"},
]


@pytest.fixture(scope="module")
def rows():
    return build_entity_name_rows(
        [FRANCE, KOSOVO],
        [NATO, UNASUR, CAFBANK, CAF],
        [AGREEMENT, MOVED],
        INTBLOCK_ALIASES,
        COUNTRY_ALIASES,
    )


def _has(rows, kind, entity_id, name, lang, name_type, source_field):
    return {
        "entity_kind": kind,
        "entity_id": entity_id,
        "name": name,
        "lang": lang,
        "name_type": name_type,
        "source_field": source_field,
    } in rows


def test_country_names(rows):
    assert _has(rows, "country", "FR", "France", "und", "primary", "name")
    assert _has(rows, "country", "FR", "French Republic", "und", "official", "official_name")
    assert _has(rows, "country", "FR", "French Republic", "und", "common", "common_names")
    assert _has(rows, "country", "FR", "République française", "fr", "native_official", "native_names.official")
    assert _has(rows, "country", "FR", "France", "fr", "native_common", "native_names.common")
    assert _has(rows, "country", "FR", "Francia", "es", "other", "other_names")
    assert _has(rows, "country", "FR", "Francia", "it", "other", "other_names")


def test_acronym_with_language(rows):
    assert _has(rows, "intblock", "NATO", "NAVO", "de", "acronym", "acronyms")


def test_trade_agreement_translation(rows):
    assert _has(rows, "trade_agreement", "AEC", "Communauté économique africaine", "fr", "other", "other_names")
    assert _has(rows, "trade_agreement", "AEC", "AEC", "en", "acronym", "acronyms")


def test_language_tag_case(rows):
    assert _has(rows, "intblock", "NATO", "北大西洋公約組織", "zh-Hant", "other", "other_names")


def test_equal_demonyms_give_one_row(rows):
    demonyms = [r for r in rows if r["entity_id"] == "FR" and r["name_type"] == "demonym"]
    assert demonyms == [
        {
            "entity_kind": "country",
            "entity_id": "FR",
            "name": "French",
            "lang": "und",
            "name_type": "demonym",
            "source_field": "demonyms",
        }
    ]


def test_blank_name_skipped(rows):
    assert not [r for r in rows if r["entity_id"] == "XK" and r["name_type"] in ("official", "demonym")]


def test_field_outside_source_list(rows):
    assert not [r for r in rows if r["name"] == "Display label only"]


def test_merged_intblock_id(rows):
    assert _has(rows, "intblock", "UNASUR", "USAN", "und", "former_id", "intblocks_aliases")


def test_alpha3_country_alias(rows):
    assert _has(rows, "country", "XK", "KSV", "und", "former_id", "countries_aliases")
    assert _has(rows, "country", "XK", "KV", "und", "former_id", "countries_aliases")


def test_disambiguated_moved_and_retired_ids_skipped(rows):
    former = {r["name"] for r in rows if r["name_type"] == "former_id"}
    assert former == {"USAN", "KV", "KSV"}


def test_primary_key_unique_and_sorted(rows):
    keys = [tuple(r[k] for k in PRIMARY_KEY) for r in rows]
    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))


def test_rows_fit_schema_and_enums(rows):
    table = pa.Table.from_pylist(rows, schema=get_entity_names_schema())
    assert table.num_rows == len(rows)
    assert {r["entity_kind"] for r in rows} <= set(ENTITY_KINDS)
    assert {r["name_type"] for r in rows} <= set(NAME_TYPES)
    assert {r["source_field"] for r in rows} <= set(SOURCE_FIELDS)


def test_native_names_as_map_pairs():
    country = dict(FRANCE, native_names=[("fr", {"official": "République française", "common": None})])
    rows = build_entity_name_rows([country], [], [], [], [])
    assert _has(rows, "country", "FR", "République française", "fr", "native_official", "native_names.official")
    assert not [r for r in rows if r["name_type"] == "native_common"]


@pytest.mark.parametrize(
    "code,expected",
    [
        (None, "und"),
        ("", "und"),
        ("  ", "und"),
        ("fr", "fr"),
        ("ZH-hant", "zh-Hant"),
        ("zh-cn", "zh-CN"),
        ("en-ca", "en-CA"),
        ("be-tarask", "be-tarask"),
        ("es-419", "es-419"),
        ("sr-latn-rs", "sr-Latn-RS"),
        ("en-x-ABCD", "en-x-abcd"),
    ],
)
def test_canonical_lang(code, expected):
    assert canonical_lang(code) == expected
