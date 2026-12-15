"""last_verified KPI and the rule for new or changed records."""
import subprocess
from datetime import date

import pytest

from internacia_builder.freshness import (
    changed_base_records,
    check_changed_records,
    kpi_markdown,
    last_verified_kpi,
    load_tier1,
)

TODAY = date(2026, 10, 22)


def test_kpi_counts_missing_and_overdue():
    records = [
        {"id": "A", "last_verified": "2026-10-01"},
        {"id": "B", "last_verified": "2026-01-01"},
        {"id": "C"},
        {"id": "D", "last_verified": "not-a-date"},
        {"id": "E", "last_verified": "2025-01-01"},
    ]
    kpi = last_verified_kpi(records, ["A", "B", "C"], max_age_months=12, tier1_max_age_months=6, today=TODAY)
    assert (kpi["all"]["total"], kpi["all"]["missing"], kpi["all"]["stale"]) == (5, 1, 2)
    assert kpi["all"]["missing_share"] == 0.2
    assert kpi["tier1"]["stale_ids"] == ["B"] and kpi["tier1"]["missing_ids"] == ["C"]
    assert "| Tier 1 | 3 | 1 (33.3%) | 1 (33.3%, >6 months) |" in kpi_markdown(kpi)


def test_new_and_changed_records_need_last_verified():
    before = {"id": "X", "name": "Old", "includes": [{"id": "FR"}]}
    records = [
        ("data/intblocks/a/NEW.yaml", {"id": "NEW"}),
        ("data/intblocks/a/X.yaml", {**before, "name": "New"}),
        ("data/intblocks/a/SAME.yaml", {"id": "SAME"}),
    ]
    changed = {"data/intblocks/a/NEW.yaml": None, "data/intblocks/a/X.yaml": before}
    errors = check_changed_records(records, changed, "origin/main")
    assert len(errors) == 2
    assert errors[0].startswith("data/intblocks/a/NEW.yaml: new since origin/main")
    assert errors[1].startswith("data/intblocks/a/X.yaml: changed since origin/main")


def test_roster_change_must_refresh_last_verified():
    before = {"id": "X", "last_verified": "2026-01-01", "includes": [{"id": "FR"}]}
    after_same_date = {**before, "includes": [{"id": "FR"}, {"id": "DE"}]}
    errors = check_changed_records([("x.yaml", after_same_date)], {"x.yaml": before}, "origin/main")
    assert errors and "includes changed" in errors[0]
    refreshed = {**after_same_date, "last_verified": "2026-10-22"}
    assert check_changed_records([("x.yaml", refreshed)], {"x.yaml": before}, "origin/main") == []
    description_only = {**before, "description": "edited"}
    assert check_changed_records([("x.yaml", description_only)], {"x.yaml": before}, "origin/main") == []


def test_roster_change_may_keep_a_base_date_of_today():
    before = {"id": "X", "last_verified": "2026-11-21", "includes": [{"id": "FR"}]}
    after = {**before, "includes": [{"id": "FR"}, {"id": "DE"}]}
    checked = [("x.yaml", after)]
    assert check_changed_records(checked, {"x.yaml": before}, "origin/main", today=date(2026, 11, 21)) == []
    errors = check_changed_records(checked, {"x.yaml": before}, "origin/main", today=date(2026, 11, 22))
    assert errors and "includes changed" in errors[0]
    as_date = {**after, "last_verified": date(2026, 11, 21)}
    before_as_date = {**before, "last_verified": date(2026, 11, 21)}
    assert check_changed_records([("x.yaml", as_date)], {"x.yaml": before_as_date}, "origin/main",
                                 today=date(2026, 11, 21)) == []


def test_country_include_labels_are_not_roster_changes():
    before = {"id": "X", "last_verified": "2026-01-01", "includes": [
        {"id": "TR", "name": "Turkey", "type": "country", "status": "member"},
        {"id": "EU", "name": "EU", "type": "organization", "status": "member"},
    ]}
    relabelled = {**before, "includes": [{**before["includes"][0], "name": "Türkiye"}, before["includes"][1]]}
    assert check_changed_records([("x.yaml", relabelled)], {"x.yaml": before}, "origin/main") == []
    unverified = {k: v for k, v in relabelled.items() if k != "last_verified"}
    old = {k: v for k, v in before.items() if k != "last_verified"}
    assert check_changed_records([("x.yaml", unverified)], {"x.yaml": old}, "origin/main") == []
    org_renamed = {**before, "includes": [before["includes"][0], {**before["includes"][1], "name": "European Union"}]}
    assert check_changed_records([("x.yaml", org_renamed)], {"x.yaml": before}, "origin/main")
    recoded = {**before, "includes": [{**before["includes"][0], "status": "observer"}, before["includes"][1]]}
    assert check_changed_records([("x.yaml", recoded)], {"x.yaml": before}, "origin/main")


def test_recoding_a_deprecated_status_to_its_replacement_is_not_a_roster_change():
    entry = {"id": "FO", "name": "Faroe Islands", "type": "country", "status": "associate"}
    before = {"id": "IMO", "last_verified": "2026-01-01", "includes": [entry]}
    migrated = {**before, "includes": [{**entry, "status": "associate_member"}]}
    assert check_changed_records([("i.yaml", migrated)], {"i.yaml": before}, "origin/main") == []
    unrelated = {**before, "includes": [{**entry, "status": "member"}]}
    assert check_changed_records([("i.yaml", unrelated)], {"i.yaml": before}, "origin/main")
    judged = {"id": "FAO", "last_verified": "2026-01-01", "includes": [{**entry, "status": "associated"}]}
    recoded = {**judged, "includes": [{**entry, "status": "associate_member"}]}
    assert check_changed_records([("f.yaml", recoded)], {"f.yaml": judged}, "origin/main")


def test_reclassifying_a_record_does_not_need_last_verified():
    before = {"id": "QSD", "status": "informal", "scope_category": "igo", "includes": [{"id": "IN"}]}
    reclassified = {**before, "scope_category": "policy_forum", "provenance": [{"field": "scope_category"}]}
    assert check_changed_records([("q.yaml", reclassified)], {"q.yaml": before}, "origin/main") == []
    renamed = {**reclassified, "name": "Quad"}
    assert check_changed_records([("q.yaml", renamed)], {"q.yaml": before}, "origin/main")


def test_moving_and_reordering_blocktypes_does_not_need_last_verified():
    before = {"id": "NAFO", "blocktype": ["intorg", "fisheries"], "includes": [{"id": "CA"}]}
    moved = {**before, "blocktype": ["fisheries", "intorg"]}
    assert check_changed_records([("n.yaml", moved)], {"n.yaml": before}, "origin/main") == []


def test_a_moved_file_is_compared_with_its_old_path(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    old = tmp_path / "data/intblocks/intorg/NAFO.yaml"
    old.parent.mkdir(parents=True)
    old.write_text("id: NAFO\nblocktype:\n- intorg\n- fisheries\nincludes:\n- id: CA\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    git("branch", "base")
    (tmp_path / "data/intblocks/fisheries").mkdir()
    git("mv", "data/intblocks/intorg/NAFO.yaml", "data/intblocks/fisheries/NAFO.yaml")

    changed = changed_base_records(tmp_path, "base")
    assert changed == {
        "data/intblocks/fisheries/NAFO.yaml": {
            "id": "NAFO", "blocktype": ["intorg", "fisheries"], "includes": [{"id": "CA"}],
        },
    }


def test_a_failed_diff_is_an_error_not_an_empty_change_list(tmp_path):
    """Outside a git checkout the diff fails; that must not pass the gate as "no changes"."""
    with pytest.raises(RuntimeError, match="git diff"):
        changed_base_records(tmp_path, "origin/main")


def test_tier1_list_is_loaded():
    tier1 = load_tier1()
    assert {"UN", "EU", "NATO", "AFUNION", "G-20"} <= set(tier1)
    assert len(tier1) == len(set(tier1))
