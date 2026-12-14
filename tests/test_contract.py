"""Consumer contract, canonical schema_hash, and bundle checksums."""
import hashlib
import json

import pyarrow as pa
import pytest

from internacia_builder.contract import (
    MACROS,
    build_contract,
    contract_version,
    verify_checksums,
    write_checksums,
)
from internacia_builder.manifest import dataset_files
from internacia_builder.schemas import TYPE_GRAMMAR, get_countries_schema, logical_type, schema_columns, schema_hash


@pytest.mark.parametrize(
    ("data_type", "expected"),
    [
        (pa.string(), "string"),
        (pa.int32(), "int32"),
        (pa.list_(pa.struct([("id", pa.string()), ("primary", pa.bool_())])), "list<struct<id:string,primary:boolean>>"),
        (pa.map_(pa.string(), pa.struct([("official", pa.string())])), "map<string,struct<official:string>>"),
    ],
)
def test_logical_type_grammar(data_type, expected):
    assert logical_type(data_type) == expected


def test_logical_type_rejects_unmapped_types():
    with pytest.raises(ValueError):
        logical_type(pa.timestamp("s"))


def test_date_logical_type_in_grammar_2():
    assert logical_type(pa.date32()) == "date"
    assert TYPE_GRAMMAR == "internacia-logical-types/2"


def test_contract_lists_macros_with_definitions():
    contract = build_contract("5.4.0")
    macros = {m["name"]: m for m in contract["macros"]}
    as_of = macros["memberships_as_of"]
    assert as_of["kind"] == "table"
    assert as_of["parameters"] == [{"name": "d"}, {"name": "include_uncertain", "default": False}]
    assert as_of["definition"] == next(m["sql"] for m in MACROS if m["name"] == "memberships_as_of")
    assert as_of["columns"][-3:] == [
        {"name": "as_of_certainty", "type": "string", "nullable": True},
        {"name": "period", "type": "int64", "nullable": False},
        {"name": "is_latest", "type": "boolean", "nullable": False},
    ]
    assert "FROM membership_history" in as_of["definition"]
    for name in ("partial_date_earliest", "partial_date_latest"):
        assert macros[name]["kind"] == "scalar" and macros[name]["returns"] == "date"
    assert macros["partial_date_precision"]["returns"] == "string"


def test_bounds_columns_are_dates_with_open_precision_enum():
    contract = build_contract("5.4.0")
    memberships = next(t for t in contract["tables"] if t["name"] == "memberships")
    columns = {c["name"]: c for c in memberships["columns"]}
    assert columns["joined_earliest"] == {"name": "joined_earliest", "type": "date", "nullable": True}
    enums = {(e["table"], e["column"]): e for e in contract["enums"]}
    assert enums[("memberships", "joined_precision")]["values"] == ["day", "month", "year", "range"]
    assert enums[("memberships_as_of", "as_of_certainty")]["open"] is True


def test_grammar_change_keeps_hashes_of_tables_without_dates():
    countries = get_countries_schema()
    assert all(type_ != "date" for _, type_, _ in schema_columns(countries))
    canonical = json.dumps(schema_columns(countries), separators=(",", ":"), ensure_ascii=False)
    assert schema_hash(countries) == hashlib.sha256(canonical.encode()).hexdigest()


def test_schema_hash_is_sha256_of_canonical_columns():
    schema = get_countries_schema()
    canonical = json.dumps(schema_columns(schema), separators=(",", ":"), ensure_ascii=False)
    assert schema_hash(schema) == hashlib.sha256(canonical.encode()).hexdigest()
    assert schema_columns(schema)[0] == ["code", "string", False]


def test_schema_hash_ignores_arrow_metadata_and_tracks_columns():
    schema = pa.schema([pa.field("id", pa.string(), nullable=False), ("n", pa.int64())])
    assert schema_hash(schema.with_metadata({"writer": "any pyarrow"})) == schema_hash(schema)
    assert schema_hash(schema.append(pa.field("extra", pa.string()))) != schema_hash(schema)
    assert schema_hash(pa.schema([("id", pa.string()), ("n", pa.int64())])) != schema_hash(schema)


def test_contract_tables_keys_and_open_enums():
    contract = build_contract("3.2.1")
    assert contract["contract_version"] == "3.2"
    assert contract["dataset_version"] == "3.2.1"
    tables = {t["name"]: t for t in contract["tables"]}
    assert all(t["in_duckdb"] for t in tables.values())
    assert {name for name, t in tables.items() if t["kind"] == "view"} == {
        "current_memberships", "membership_periods", "membership_history", "country_currencies", "country_languages",
        "country_timezones", "country_borders", "country_trade_agreements",
    }
    assert "FROM memberships" in tables["current_memberships"]["definition"]
    assert tables["memberships"]["primary_key"] == ["intblock_id", "country_code"]
    assert tables["membership_history"]["primary_key"] == ["intblock_id", "country_code", "period"]
    assert tables["membership_prior_periods"]["foreign_keys"][0]["references"] == {
        "table": "memberships", "columns": ["intblock_id", "country_code"]
    }
    assert tables["countries"]["schema_hash"] == schema_hash(get_countries_schema())
    for table in tables.values():
        columns = {c["name"]: c for c in table["columns"]}
        assert all(not columns[key]["nullable"] for key in table["primary_key"])
    enums = {(e["table"], e["column"]): e for e in contract["enums"]}
    assert all(e["open"] for e in enums.values())
    assert "igo" in enums[("intblocks", "scope_category")]["values"]
    assert enums[("memberships", "status")]["values"] == enums[("intblocks", "includes[].status")]["values"]


def test_contract_lists_entity_names():
    contract = build_contract("5.4.0")
    table = next(t for t in contract["tables"] if t["name"] == "entity_names")
    assert table["kind"] == "table"
    assert table["in_duckdb"] is True
    assert table["primary_key"] == ["entity_kind", "entity_id", "source_field", "lang", "name"]
    assert [c["name"] for c in table["columns"]] == [
        "entity_kind", "entity_id", "name", "lang", "name_type", "source_field",
    ]
    assert not any(c["nullable"] for c in table["columns"])
    enums = {e["column"]: e for e in contract["enums"] if e["table"] == "entity_names"}
    assert set(enums) == {"entity_kind", "name_type", "source_field"}
    assert all(e["open"] for e in enums.values())
    assert enums["entity_kind"]["values"] == ["country", "intblock", "trade_agreement"]
    assert "former_id" in enums["name_type"]["values"]


def test_contract_version_is_major_minor():
    assert contract_version("3.0.0") == "3.0"
    assert contract_version("unknown") == "unknown"


def test_checksums_detect_unlisted_missing_and_changed_files(tmp_path):
    (tmp_path / "a.parquet").write_bytes(b"a")
    (tmp_path / "b.json").write_text("{}")
    write_checksums(tmp_path)
    assert verify_checksums(tmp_path) == []
    assert (tmp_path / "SHA256SUMS").read_text().splitlines()[0].endswith("  a.parquet")
    (tmp_path / "a.parquet").write_bytes(b"changed")
    (tmp_path / "c.csv").write_text("x")
    (tmp_path / "b.json").unlink()
    problems = verify_checksums(tmp_path)
    assert any("a.parquet does not match" in p for p in problems)
    assert any("c.csv is not listed" in p for p in problems)
    assert any("b.json is listed but missing" in p for p in problems)


def test_dataset_files_excludes_manifest_and_other_datasets(tmp_path):
    for name in ("countries.parquet", "countries-lite.csv.zst", "countries.manifest.json", "countries_aliases.json"):
        (tmp_path / name).write_text("x")
    assert [p.name for p in dataset_files(tmp_path, "countries")] == ["countries-lite.csv.zst", "countries.parquet"]
