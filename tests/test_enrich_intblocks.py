"""Unit tests for enrich_intblocks pure logic (no network)."""

import enrich_intblocks as ei
import pytest


def test_normalize_strips_punctuation_and_diacritics():
    assert ei.normalize("  Côte d'Ivoire!! ") == "cote d ivoire"
    assert ei.normalize("African Union") == "african union"


def test_is_acronym():
    assert ei.is_acronym("NATO")
    assert ei.is_acronym("EU")
    assert not ei.is_acronym("Union")
    assert not ei.is_acronym("E")  # too short
    assert not ei.is_acronym("North Atlantic")  # has space
    assert ei.is_acronym("北约")
    assert ei.is_acronym("ناتو")
    assert not ei.is_acronym("北大西洋公约组织")  # caseless and long: a name
    assert not ei.is_acronym("حلف الناتو")


def test_is_templated():
    assert ei.is_templated("International entity focused on economic cooperation.")
    assert ei.is_templated("an international organization for trade")
    assert not ei.is_templated("Specialized agency of the African Union.")
    assert not ei.is_templated("")


def test_clean_description_capitalizes_and_punctuates():
    assert ei.clean_description("supranational union in Africa") == "Supranational union in Africa."
    assert ei.clean_description("Already done.") == "Already done."


def test_record_qid_from_links():
    record = {"links": [{"url": "https://www.wikidata.org/wiki/Q7159", "type": "wikidata"}]}
    assert ei.record_qid_from_links(record) == "Q7159"
    assert ei.record_qid_from_links({"links": []}) is None


def test_enrich_other_names_adds_missing_and_preserves_existing():
    record = {"other_names": [{"id": "en", "name": "African Union"}]}
    entity = {"labels": {"en": {"value": "African Union"}, "fr": {"value": "Union africaine"}}}
    changed = ei.enrich_other_names(record, entity)
    assert changed is True
    names = {n["id"]: n["name"] for n in record["other_names"]}
    assert names["en"] == "African Union"  # preserved
    assert names["fr"] == "Union africaine"  # added
    assert any(p["field"] == "other_names" for p in record["provenance"])


def test_enrich_other_names_noop_when_present():
    record = {"other_names": [{"id": "en", "name": "X"}, {"id": "fr", "name": "Y"}]}
    entity = {"labels": {"en": {"value": "X"}, "fr": {"value": "Y"}}}
    assert ei.enrich_other_names(record, entity) is False


def test_enrich_other_names_zh_takes_simplified_label_not_mixed_zh_label():
    record = {"other_names": [{"id": "en", "name": "Latin American Integration Association"}]}
    entity = {
        "labels": {
            "zh": {"value": "拉丁美洲一體化協會"},
            "zh-cn": {"value": "拉美一体化协会"},
            "zh-hans": {"value": "拉丁美洲一体化协会"},
        }
    }
    assert ei.enrich_other_names(record, entity) is True
    assert [n for n in record["other_names"] if n["id"].startswith("zh")] == [
        {"id": "zh", "name": "拉丁美洲一体化协会"}
    ]


def test_enrich_other_names_zh_falls_back_to_zh_cn_label():
    record = {}
    entity = {"labels": {"zh": {"value": "日內瓦道路交通公約"}, "zh-cn": {"value": "日内瓦道路交通公约"}}}
    assert ei.enrich_other_names(record, entity) is True
    assert record["other_names"] == [{"id": "zh", "name": "日内瓦道路交通公约"}]


def test_enrich_other_names_skips_zh_without_simplified_label():
    record = {}
    entity = {"labels": {"zh": {"value": "靈貓六國"}}}
    assert ei.enrich_other_names(record, entity) is False
    assert "other_names" not in record


def test_enrichment_fetches_simplified_chinese_labels():
    assert {"zh-hans", "zh-cn"} <= set(ei.FETCH_LANGS)
    assert not any(lang.startswith("zh-") for lang in ei.UN_LANGS)


def test_enrich_acronyms_only_adds_acronym_like_aliases():
    record = {}
    entity = {"aliases": {"en": [{"value": "AU"}, {"value": "the African Union"}]}}
    changed = ei.enrich_acronyms(record, entity)
    assert changed is True
    values = {a["value"] for a in record["acronyms"]}
    assert "AU" in values
    assert "the African Union" not in values


def test_enrich_descriptions_replaces_templated_only():
    record = {"description": "International entity focused on economic cooperation."}
    entity = {"descriptions": {"en": {"value": "regional economic community in West Africa"}}}
    assert ei.enrich_descriptions(record, entity, force=False) is True
    assert record["description"] == "Regional economic community in West Africa."
    assert any(p["field"] == "description" for p in record["provenance"])


def test_enrich_descriptions_keeps_real_description():
    record = {"description": "A detailed, human-written description of the body."}
    entity = {"descriptions": {"en": {"value": "short wd desc"}}}
    assert ei.enrich_descriptions(record, entity, force=False) is False


def test_upsert_provenance_replaces_same_field():
    record = {"provenance": [{"field": "wikidata_id", "source": "old"}]}
    ei.upsert_provenance(record, "wikidata_id", "Wikidata", url="u", license="CC0")
    entries = [p for p in record["provenance"] if p["field"] == "wikidata_id"]
    assert len(entries) == 1
    assert entries[0]["source"] == "Wikidata"


def test_enrich_headquarters_fills_city_and_coordinates():
    record = {"wikidata_id": "Q1"}
    entity = {"claims": {"P159": [{"mainsnak": {"datavalue": {"value": {"id": "Q90"}}}}]}}
    cities = {
        "Q90": {
            "labels": {"en": {"value": "Paris"}},
            "claims": {"P625": [{"mainsnak": {"datavalue": {"value": {"latitude": 48.8566, "longitude": 2.3522}}}}]},
        }
    }
    assert ei.enrich_headquarters(record, entity, cities) is True
    assert record["headquarters"]["city"] == "Paris"
    assert record["headquarters"]["coordinates"]["lat"] == 48.8566
    assert any(p["field"] == "headquarters" for p in record["provenance"])


def test_enrich_headquarters_preserves_existing():
    record = {"headquarters": {"city": "Geneva"}}
    entity = {"claims": {"P159": [{"mainsnak": {"datavalue": {"value": {"id": "Q90"}}}}]}}
    assert ei.enrich_headquarters(record, entity, {}) is False


def test_enrich_founded_preserves_existing():
    record = {"founded": "1949"}
    entity = {"claims": {"P571": [{"mainsnak": {"datavalue": {"value": {"time": "+1950-01-01T00:00:00Z"}}}}]}}
    assert ei.enrich_founded(record, entity) is False


def test_stamp_last_verified_sets_iso_date():
    record = {}
    ei.stamp_last_verified(record)
    assert len(record["last_verified"]) == 10 and record["last_verified"][4] == "-"


@pytest.mark.parametrize(("timestamp", "precision", "expected"), [
    ("+1950-00-00T00:00:00Z", 9, "1950"),
    ("+1950-01-01T00:00:00Z", 9, "1950"),
    ("+1950-02-00T00:00:00Z", 10, "1950-02"),
    ("+1950-02-28T00:00:00Z", 11, "1950-02-28"),
    ("+1950-02-30T00:00:00Z", 11, None),
    ("-0458-00-00T00:00:00Z", 9, None),
])
def test_inception_preserves_precision_and_rejects_invalid_calendar_dates(timestamp, precision, expected):
    entity = {"claims": {"P571": [{"mainsnak": {"datavalue": {"value": {
        "time": timestamp, "precision": precision,
    }}}}]}}
    assert ei.wikidata_inception_date(entity) == expected


def test_metadata_enrichment_does_not_claim_roster_verification():
    record = {"last_verified": "2020-01-01"}
    entity = {"claims": {"P571": [{"mainsnak": {"datavalue": {"value": {
        "time": "+1950-00-00T00:00:00Z", "precision": 9,
    }}}}]}}
    assert ei.enrich_founded(record, entity)
    assert record["last_verified"] == "2020-01-01"
