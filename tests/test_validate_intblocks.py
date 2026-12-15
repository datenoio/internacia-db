"""Unit tests for validate_intblocks checks."""

import json
import shutil

import pytest
import validate_intblocks as vi
import yaml

from internacia_builder import build as builder
from internacia_builder.partial_dates import derived_columns
from internacia_builder.paths import project_root
from internacia_builder.validate import completeness as vc
from internacia_builder.validate import cross_rules, intblock_rules, registry

ROOT = project_root()

# Fields declared in the JSON Schema but intentionally not exported to Arrow
# (source-only metadata not needed by columnar consumers).
SOURCE_ONLY_INTBLOCK_FIELDS = {
    "abbrRU",
    "listed",
    "translations",
    "founding_members",
    "notes",
    "suborganizations",
    "official_documents",
    "recognition_status",
    "social_media",
    "secretariat",
    "previous_names",
}


def _gate(tmp_path, records, aliases=None):
    """Errors and warnings of the intblock validator, the check the build runs first.

    ``records`` maps a path under data/intblocks/ to a record. The project around them has the
    real schemas, blocktypes and configuration, and no other intblocks.
    """
    for rel in ("data/schemas", "data/blocktypes", "data/watch"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    for rel, record in records.items():
        path = tmp_path / "data" / "intblocks" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(record, allow_unicode=True, sort_keys=False), encoding="utf-8")
    if aliases is not None:
        (tmp_path / "data" / "intblocks_aliases.yaml").write_text(yaml.safe_dump(aliases), encoding="utf-8")
    errors, warnings, _ = registry.validator_messages(registry.INTBLOCKS, registry.load_context(tmp_path))
    return errors, warnings


def test_intblock_filename_must_match_id(tmp_path):
    # Separate folders: on a case-insensitive file system UfM.yaml and UFM.yaml are one file.
    errors, _ = _gate(tmp_path, {"political/UfM.yaml": {"id": "UfM"}, "bank/UFM.yaml": {"id": "UfM"}})
    mismatched = [e for e in errors if "does not match id 'UfM'" in e]
    assert len(mismatched) == 1
    assert mismatched[0].startswith("data/intblocks/bank/UFM.yaml: ")


def test_directory_alignment_requires_dir_as_first_blocktype(tmp_path):
    errors, _ = _gate(tmp_path, {
        "space/OK.yaml": {"id": "OK", "blocktype": ["space", "agreement"]},
        "space/LATE.yaml": {"id": "LATE", "blocktype": ["agreement", "space"]},
        "space/BAD.yaml": {"id": "BAD", "blocktype": ["agreement"]},
    })
    assert any(e.startswith("data/intblocks/space/LATE.yaml: primary blocktype 'agreement'") for e in errors)
    assert any(e.startswith("data/intblocks/space/BAD.yaml: directory 'space' is not in") for e in errors)
    assert not any(e.startswith("data/intblocks/space/OK.yaml: primary blocktype") for e in errors)
    assert not any(e.startswith("data/intblocks/space/OK.yaml: directory") for e in errors)


def test_intblocks_schema_export_parity():
    """Every Arrow export field must be declared in the JSON Schema."""
    schema = json.loads((ROOT / "data" / "schemas" / "intblocks.schema.json").read_text(encoding="utf-8"))
    declared = set(schema["properties"])
    # Partial-date bounds columns are derived in the export, not authored in the source.
    export_fields = set(builder.get_intblocks_schema().names) - set(derived_columns("intblocks"))
    missing = export_fields - declared
    assert not missing, f"exported intblock fields not declared in JSON Schema: {sorted(missing)}"


def test_duplicate_ids_fail_the_gate(tmp_path):
    errors, _ = _gate(tmp_path, {
        "political/X.yaml": {"id": "X"},
        "bank/X.yaml": {"id": "X"},
        "political/Y.yaml": {"id": "Y"},
    })
    assert len([e for e in errors if e.startswith("duplicate id 'X'")]) == 1
    assert not any(e.startswith("duplicate id 'Y'") for e in errors)


def test_unknown_blocktype_fails_the_gate(tmp_path):
    errors, _ = _gate(tmp_path, {"bank/X.yaml": {"id": "X", "blocktype": ["bank", "nonsense"]}})
    assert "data/intblocks/bank/X.yaml: unknown blocktype 'nonsense'" in errors
    assert not any(e.endswith("unknown blocktype 'bank'") for e in errors)


def test_malformed_blocktypes_file_stops_validation(tmp_path):
    """A non-list taxonomy would disable the blocktype rule, so it must not load."""
    _gate(tmp_path, {})
    (tmp_path / "data" / "blocktypes" / "blocktypes.yaml").write_text("bank: {}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="non-empty list of blocktypes"):
        registry.load_context(tmp_path)


def test_partof_references_warn_when_unresolved(tmp_path):
    _, warnings = _gate(tmp_path, {
        "political/CHILD.yaml": {"id": "CHILD", "partof": "PARENT"},
        "political/DICT.yaml": {"id": "DICT", "partof": [{"id": "PARENT", "name": "Parent Org"}]},
        "political/ORPHAN.yaml": {"id": "ORPHAN", "partof": ["MISSING"]},
        "political/PARENT.yaml": {"id": "PARENT"},
    })
    unresolved = [w for w in warnings if "does not match any intblock id" in w]
    assert unresolved == ["data/intblocks/political/ORPHAN.yaml: partof 'MISSING' does not match any intblock id"]


def test_lifecycle_warnings(tmp_path):
    _, warnings = _gate(tmp_path, {
        "political/ENDED.yaml": {"id": "ENDED", "ended": "1995", "status": "historical"},
        "political/OPEN.yaml": {"id": "OPEN", "dissolved": "2009", "status": "formal"},
        "political/DONE.yaml": {"id": "DONE", "dissolved": "2009", "status": "historical"},
    })
    assert any(w.startswith("data/intblocks/political/ENDED.yaml: ") and "'ended'" in w for w in warnings)
    assert any(w.startswith("data/intblocks/political/OPEN.yaml: ") and "expected 'historical'" in w
               for w in warnings)
    assert not any(w.startswith("data/intblocks/political/DONE.yaml: ") and ("dissolved" in w or "'ended'" in w)
                   for w in warnings)


def test_schema_validation_against_repo_schema(tmp_path):
    schema = json.loads((ROOT / "data" / "schemas" / "intblocks.schema.json").read_text(encoding="utf-8"))
    good = {
        "id": "TESTORG",
        "name": "Test Organization",
        "blocktype": ["political"],
        "status": "formal",
        "includes": [{"id": "NO", "name": "Norway", "type": "country", "status": "member"}],
    }
    assert intblock_rules.check_intblock_schema(good, schema) == []

    errors, _ = _gate(tmp_path, {"political/BAD.yaml": {"id": "BAD", "name": "Test", "blocktype": [], "status": "bogus"}})
    assert any(e.startswith("data/intblocks/political/BAD.yaml: status:") for e in errors)
    assert any(e.startswith("data/intblocks/political/BAD.yaml: blocktype:") for e in errors)


def test_schema_accepts_expanded_scope_categories_and_rejects_unknown():
    schema = json.loads((ROOT / "data" / "schemas" / "intblocks.schema.json").read_text(encoding="utf-8"))
    base = {
        "id": "TESTORG",
        "name": "Test Organization",
        "blocktype": ["political"],
        "status": "formal",
    }
    for category in ("intergovernmental_body", "non_state_organization"):
        assert intblock_rules.check_intblock_schema({**base, "scope_category": category}, schema) == []

    issues = intblock_rules.check_intblock_schema({**base, "scope_category": "other"}, schema)
    assert any(issue["field"] == "scope_category" for issue in issues)


def test_missing_formal_scope_category_is_blocking_cli_error(tmp_path):
    errors, _ = _gate(tmp_path, {
        "political/FORMAL.yaml": {"id": "FORMAL", "status": "formal", "blocktype": ["political"]},
        "political/HIST.yaml": {"id": "HIST", "status": "historical", "blocktype": ["political"]},
    })
    assert any(e.startswith("data/intblocks/political/FORMAL.yaml: ") and "missing scope_category" in e
               for e in errors)
    assert not any("HIST.yaml" in e and "scope_category" in e for e in errors)


def _alias_actions(aliases, known_ids):
    return [issue["suggested_action"] for issue in cross_rules.validate_aliases(aliases, known_ids)]


def test_alias_errors_fail_the_gate(tmp_path):
    aliases = [{"alias": "OLD", "target": "MISSING", "reason": "renamed", "since": "1.4.0"}]
    errors, _ = _gate(tmp_path, {"political/NEW.yaml": {"id": "NEW"}}, aliases=aliases)
    assert any("MISSING" in e for e in errors)


def test_validate_aliases_accepts_valid_rename():
    aliases = [{"alias": "OLD", "target": "NEW", "reason": "renamed", "since": "1.4.0"}]
    assert _alias_actions(aliases, {"NEW"}) == []


def test_validate_aliases_rejects_dangling_target():
    aliases = [{"alias": "OLD", "target": "MISSING", "reason": "renamed", "since": "1.4.0"}]
    assert any("MISSING" in e for e in _alias_actions(aliases, {"NEW"}))


def test_validate_aliases_rejects_unmarked_collision():
    aliases = [{"alias": "ASF", "target": "FSA", "reason": "renamed", "since": "1.3.0"}]
    assert any("collides" in e for e in _alias_actions(aliases, {"ASF", "FSA"}))


def test_validate_aliases_allows_disambiguated_collision():
    aliases = [{"alias": "ASF", "target": "FSA", "reason": "disambiguated", "since": "1.3.0"}]
    assert _alias_actions(aliases, {"ASF", "FSA"}) == []


def test_validate_aliases_rejects_bad_reason():
    aliases = [{"alias": "OLD", "target": "NEW", "reason": "typo", "since": "1.4.0"}]
    assert any("invalid reason" in e for e in _alias_actions(aliases, {"NEW"}))


def test_validate_aliases_allows_retired_without_target():
    aliases = [{"alias": "GONE", "reason": "retired", "since": "3.1.0"}]
    assert _alias_actions(aliases, {"NEW"}) == []


def test_validate_aliases_rejects_retired_with_target_or_live_id():
    with_target = [{"alias": "GONE", "target": "NEW", "reason": "retired", "since": "3.1.0"}]
    assert any("must not have a target" in e for e in _alias_actions(with_target, {"NEW"}))
    still_live = [{"alias": "GONE", "reason": "retired", "since": "3.1.0"}]
    assert any("still a current" in e for e in _alias_actions(still_live, {"GONE"}))


def test_validate_aliases_rejects_missing_target_for_merge():
    aliases = [{"alias": "OLD", "reason": "merged", "since": "3.1.0"}]
    assert any("non-empty alias and target" in e for e in _alias_actions(aliases, {"NEW"}))


def test_description_quality_warns_over_threshold():
    records = [
        {"id": "A", "description": "International entity focused on trade."},
        {"id": "B", "description": "A real, specific description."},
    ]
    config = {"quality": {"templated_description": {"max": 0.25, "mode": "warn"}}}
    errors, warnings, report = vi.validate_description_quality(records, config)
    assert errors == []
    assert len(warnings) == 1
    assert report["templated_count"] == 1
    assert report["templated_rate"] == 0.5


def test_description_quality_no_config_reports_only():
    records = [{"id": "A", "description": "International entity focused on trade."}]
    errors, warnings, report = vi.validate_description_quality(records, {})
    assert errors == [] and warnings == []
    assert report["templated_count"] == 1


def test_completeness_thresholds():
    records = [{"id": "A", "wikidata_id": "Q1"}, {"id": "B"}]
    config = {"fields": {"wikidata_id": {"max_null_rate": 0.25, "mode": "warn"}}}
    errors, warnings, report = vi.validate_completeness(records, config)
    assert errors == []
    assert len(warnings) == 1
    assert report["fields"]["wikidata_id"]["null_count"] == 1


def test_includes_not_null_when_membership_not_applicable():
    record = {"id": "X", "membership_applicability": "not_applicable"}
    assert vc.is_null_intblock_field(record, "includes") is False


def test_membership_applicability_warns_when_includes_missing():
    records = [("a.yaml", {"id": "X"})]
    config = {"includes": {"membership_applicability": {"require_marker_when_empty": True, "mode": "warn"}}}
    errors, warnings = vc.validate_membership_applicability(records, config)
    assert errors == []
    assert len(warnings) == 1
    assert "membership_applicability" in warnings[0]


def test_includes_status_rejects_unknown_status():
    catalog = vc.load_includes_status_catalog(project_root() / "data" / "schemas")
    records = [("a.yaml", {"id": "X", "includes": [{"id": "US", "name": "United States", "type": "country", "status": "bogus"}]})]
    config = {"includes": {"status": {"mode": "error"}}}
    errors, warnings = vc.validate_includes_status(records, catalog, config)
    assert len(errors) == 1
    assert "bogus" in errors[0]


def test_includes_status_accepts_catalog_status():
    catalog = vc.load_includes_status_catalog(project_root() / "data" / "schemas")
    records = [("a.yaml", {"id": "X", "includes": [{"id": "US", "name": "United States", "type": "country", "status": "member"}]})]
    config = {"includes": {"status": {"mode": "error"}}}
    errors, warnings = vc.validate_includes_status(records, catalog, config)
    assert errors == []
    assert warnings == []
