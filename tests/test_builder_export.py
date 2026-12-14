"""Integration tests for builder export paths using small fixture data."""

import json
from datetime import UTC, datetime

import pyarrow.parquet as pq
import pytest
import typer

from internacia_builder import build as builder
from internacia_builder import manifest

COUNTRY = {
    "code": "AA",
    "name": "Testland",
    "iso3code": "AAA",
    "numeric_code": "001",
    "entity_type": "sovereign_state",
    "code_status": "official_iso3166_1",
    "population": {"value": 100, "year": 2024, "source": "WB", "source_id": "S"},
    "borders": [],
}

INTBLOCK = {
    "id": "TESTORG",
    "name": "Test Organization",
    "blocktype": ["political"],
    "status": "formal",
    "includes": [{"id": "NO", "name": "Norway", "type": "country", "status": "member"}],
}

BLOCKTYPE = {"id": "political", "name": "Political"}


def test_save_parquet_round_trip(tmp_path):
    data = builder.clean_data([COUNTRY], "countries")
    out = tmp_path / "countries.parquet"
    builder.save_parquet(data, out, schema=builder.get_countries_schema())
    table = pq.read_table(out)
    assert table.num_rows == 1
    row = table.to_pylist()[0]
    assert row["code"] == "AA"
    assert row["population"]["value"] == 100
    assert row["population"]["year"] == 2024


def test_save_parquet_raises_on_schema_mismatch(tmp_path):
    import pyarrow as pa

    bad = [{"code": 123, "population": "not-a-struct"}]
    with pytest.raises((pa.ArrowInvalid, pa.ArrowTypeError)):
        builder.save_parquet(bad, tmp_path / "bad.parquet", schema=builder.get_countries_schema())


def test_duckdb_export_creates_queryable_tables(tmp_path):
    import duckdb

    out = tmp_path / "test.duckdb"
    builder.create_duckdb_database(
        builder.clean_data([COUNTRY], "countries"),
        builder.clean_data([INTBLOCK], "intblocks"),
        builder.clean_data([BLOCKTYPE], "blocktypes"),
        out,
        countries_schema=builder.get_countries_schema(),
        intblocks_schema=builder.get_intblocks_schema(),
        blocktypes_schema=builder.get_blocktypes_schema(),
    )
    con = duckdb.connect(str(out))
    try:
        assert con.execute("SELECT COUNT(*) FROM countries").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM intblocks").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM blocktypes").fetchone()[0] == 1
        member = con.execute("SELECT m.id FROM intblocks, UNNEST(includes) AS t(m) LIMIT 1").fetchone()[0]
        assert member == "NO"
    finally:
        con.close()


def test_load_yaml_files_raises_on_parse_error(tmp_path):
    (tmp_path / "good.yaml").write_text("id: GOOD\n", encoding="utf-8")
    (tmp_path / "bad.yaml").write_text("id: [unclosed\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Failed to load 1 YAML file"):
        builder.load_yaml_files(tmp_path, "test")


def test_load_yaml_files_reads_subdirectories(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.yaml").write_text("id: A\n", encoding="utf-8")
    (tmp_path / "b.yaml").write_text("id: B\n", encoding="utf-8")
    data = builder.load_yaml_files(tmp_path, "test")
    assert sorted(d["id"] for d in data) == ["A", "B"]


def test_load_yaml_files_pattern_matches_the_validator(tmp_path):
    """Countries are flat: the build must not load a nested file the validator never saw."""
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.yaml").write_text("code: A\n", encoding="utf-8")
    (tmp_path / "B.yaml").write_text("code: B\n", encoding="utf-8")
    data = builder.load_yaml_files(tmp_path, "test", builder.COUNTRY_FILES)
    assert [d["code"] for d in data] == ["B"]


def test_build_publishes_only_its_own_files(tmp_path, monkeypatch):
    (tmp_path / "stale.jsonl").write_text("old", encoding="utf-8")
    (tmp_path / "countries.parquet").write_text("old", encoding="utf-8")

    def fake_build(project_root, output_dir, formats):
        assert output_dir.parent == tmp_path and output_dir.name.startswith(".staging-")
        (output_dir / "countries.parquet").write_text("new", encoding="utf-8")
        builder.write_checksums(output_dir)

    monkeypatch.setattr(builder, "_build_datasets", fake_build)
    builder.build(output_dir=tmp_path, formats="parquet")
    assert (tmp_path / "countries.parquet").read_text(encoding="utf-8") == "new"
    assert (tmp_path / "stale.jsonl").read_text(encoding="utf-8") == "old"
    assert [line.split()[1] for line in (tmp_path / "SHA256SUMS").read_text().splitlines()] == ["countries.parquet"]
    assert not list(tmp_path.glob(".staging-*"))


def test_failed_build_keeps_the_previous_output(tmp_path, monkeypatch):
    (tmp_path / "countries.parquet").write_text("old", encoding="utf-8")

    def failing_build(project_root, output_dir, formats):
        (output_dir / "countries.parquet").write_text("partial", encoding="utf-8")
        raise typer.Exit(1)

    monkeypatch.setattr(builder, "_build_datasets", failing_build)
    with pytest.raises(typer.Exit):
        builder.build(output_dir=tmp_path, formats="parquet")
    assert (tmp_path / "countries.parquet").read_text(encoding="utf-8") == "old"
    assert not list(tmp_path.glob(".staging-*"))


def test_source_date_epoch_sets_the_build_time(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    assert manifest.get_build_timestamp() == datetime.fromtimestamp(1700000000, UTC)


@pytest.mark.parametrize("value", ["1.7e9", "yesterday", "-5"])
def test_invalid_source_date_epoch_is_an_error(monkeypatch, value):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", value)
    with pytest.raises(ValueError, match="SOURCE_DATE_EPOCH"):
        manifest.get_build_timestamp()


def test_manifest_fields_and_schema_hash_stability(tmp_path):
    schema = builder.get_countries_schema()
    builder.write_manifest(tmp_path, "countries", schema, 252)
    manifest = json.loads((tmp_path / "countries.manifest.json").read_text(encoding="utf-8"))
    assert manifest["dataset"] == "countries"
    assert manifest["row_count"] == 252
    assert set(manifest) == {
        "dataset",
        "version",
        "build_date",
        "git_commit",
        "row_count",
        "schema_hash",
        "data_license",
        "contract_version",
        "files",
    }
    assert manifest["data_license"] == "CC-BY-4.0"
    # schema_hash must be deterministic for an unchanged schema
    assert manifest["schema_hash"] == builder.schema_hash(builder.get_countries_schema())
    assert len(manifest["schema_hash"]) == 64
    assert manifest["contract_version"] == builder.get_dataset_version().rsplit(".", 1)[0]


def test_intblocks_manifest(tmp_path):
    schema = builder.get_intblocks_schema()
    builder.write_manifest(tmp_path, "intblocks", schema, 1071)
    manifest = json.loads((tmp_path / "intblocks.manifest.json").read_text(encoding="utf-8"))
    assert manifest["dataset"] == "intblocks"
    assert manifest["row_count"] == 1071


def test_duckdb_meta_table_is_queryable(tmp_path):
    import duckdb

    out = tmp_path / "test.duckdb"
    builder.create_duckdb_database(
        builder.clean_data([COUNTRY], "countries"),
        builder.clean_data([INTBLOCK], "intblocks"),
        builder.clean_data([BLOCKTYPE], "blocktypes"),
        out,
        countries_schema=builder.get_countries_schema(),
        intblocks_schema=builder.get_intblocks_schema(),
        blocktypes_schema=builder.get_blocktypes_schema(),
    )
    con = duckdb.connect(str(out))
    try:
        datasets = {row[0] for row in con.execute("SELECT dataset FROM _meta").fetchall()}
        assert datasets == {"countries", "intblocks", "blocktypes"}
        version, schema_hash, data_license = con.execute(
            "SELECT version, schema_hash, data_license FROM _meta WHERE dataset = 'countries'"
        ).fetchone()
        assert version == builder.get_dataset_version()
        assert schema_hash == builder.schema_hash(builder.get_countries_schema())
        assert data_license == "CC-BY-4.0"
    finally:
        con.close()


def test_meta_sidecar_matches_manifest(tmp_path):
    schema = builder.get_countries_schema()
    builder.write_manifest(tmp_path, "countries", schema, 252)
    builder.write_meta_sidecar(tmp_path, "countries", schema, 252)
    manifest = json.loads((tmp_path / "countries.manifest.json").read_text(encoding="utf-8"))
    sidecar = json.loads((tmp_path / "countries.meta.json").read_text(encoding="utf-8"))
    assert sidecar["version"] == manifest["version"]
    assert sidecar["schema_hash"] == manifest["schema_hash"]
    assert sidecar["row_count"] == manifest["row_count"] == 252
    assert sidecar["data_license"] == "CC-BY-4.0"


def test_save_aliases_writes_json_and_parquet(tmp_path):
    aliases = [
        {"alias": "ASF", "target": "FSA", "reason": "disambiguated", "since": "1.3.0", "note": ""},
    ]
    builder.save_aliases(aliases, tmp_path, write_parquet=True)
    data = json.loads((tmp_path / "intblocks_aliases.json").read_text(encoding="utf-8"))
    assert data[0]["alias"] == "ASF"
    assert data[0]["target"] == "FSA"
    table = pq.read_table(tmp_path / "intblocks_aliases.parquet")
    assert table.num_rows == 1
    assert table.to_pylist()[0]["reason"] == "disambiguated"


def test_load_intblock_aliases_reads_source(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "intblocks_aliases.yaml").write_text(
        "- alias: OLD\n  target: NEW\n  reason: renamed\n  since: '1.4.0'\n",
        encoding="utf-8",
    )
    aliases = builder.load_intblock_aliases(tmp_path)
    assert aliases == [
        {"alias": "OLD", "target": "NEW", "reason": "renamed", "since": "1.4.0", "note": "", "target_dataset": "intblocks"}
    ]


def test_zstd_level_defaults_to_the_release_level_and_reads_the_override(monkeypatch):
    from internacia_builder import export

    monkeypatch.delenv(export.ZSTD_LEVEL_ENV, raising=False)
    assert export.zstd_level() == export.RELEASE_ZSTD_LEVEL == 22
    monkeypatch.setenv(export.ZSTD_LEVEL_ENV, " 3 ")
    assert export.zstd_level() == 3
    for bad in ("0", "23", "fast"):
        monkeypatch.setenv(export.ZSTD_LEVEL_ENV, bad)
        with pytest.raises(ValueError, match=export.ZSTD_LEVEL_ENV):
            export.zstd_level()


def test_yaml_loader_uses_libyaml_and_matches_the_python_parser():
    import yaml

    from internacia_builder.yaml_io import SafeLoader, safe_load

    assert SafeLoader is getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    text = "a: 2026-11-21\nb: [1, 2.5, null, yes]\nflag: 🇦🇩\n"
    assert safe_load(text) == yaml.load(text, Loader=yaml.SafeLoader)  # noqa: S506
