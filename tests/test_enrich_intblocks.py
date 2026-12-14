"""Unit tests for enrich_intblocks pure logic (no network)."""

import email.message
import urllib.error
import urllib.parse

import enrich_intblocks as ei
import pytest
import yaml
from typer.testing import CliRunner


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


def short_name(language, text, rank="normal"):
    """A P1813 statement as wbgetentities returns it."""
    return {
        "mainsnak": {
            "snaktype": "value",
            "property": "P1813",
            "datavalue": {"value": {"text": text, "language": language}, "type": "monolingualtext"},
        },
        "type": "statement",
        "rank": rank,
    }


# Trimmed from the IMF item (Q7804, fetched 2026-12-14), plus statements the enricher must skip.
IMF_ENTITY = {
    "id": "Q7804",
    "aliases": {"en": [{"language": "en", "value": "IMF"}], "ru": [{"language": "ru", "value": "МВФ"}]},
    "claims": {
        "P1813": [
            short_name("en", "IMF"),
            short_name("fr", "FMI"),
            short_name("es", "FMI"),
            short_name("de", "IMA"),
            short_name("tt", "XVF"),
            short_name("uz-latn", "XVJ"),
            short_name("uz-cyrl", "ХВЖ"),
            short_name("sr-cyrl", "ММФ"),
            short_name("sr-latn", "MMF"),
            short_name("ru", "МВФ"),
            short_name("zh-hans", "基金组织"),
            short_name("zh-hant", "基金組織"),
            short_name("zh", "IMF基金"),
            short_name("mul", "IMF"),
            short_name("pl", "MFW"),
            short_name("en", "Fund"),  # a short name, not an acronym
            short_name("lv", "XYZ", rank="deprecated"),
            {"mainsnak": {"snaktype": "somevalue", "property": "P1813"}, "type": "statement", "rank": "normal"},
        ]
    },
}


@pytest.mark.parametrize(("code", "expected"), [
    ("tt", "tt"),
    ("en", "en"),
    ("sr-cyrl", "sr"),
    ("sr-latn", "sr"),
    ("sr-ec", "sr"),
    ("uz-latn", "uz"),
    ("crh-latn", "crh"),
    ("ja-kana", "ja"),
    ("en-gb", "en"),
    ("be-tarask", "be"),
    ("pt-BR", "pt"),
    ("zh-hans", "zh"),
    ("zh-cn", "zh"),
    ("zh", None),
    ("zh-hant", None),
    ("zh-tw", None),
    ("mul", None),
    ("und", None),
    ("zxx", None),
    ("", None),
])
def test_acronym_lang_maps_wikidata_codes(code, expected):
    assert ei.acronym_lang(code) == expected


def test_wikidata_short_names_skips_deprecated_unmapped_and_valueless_statements():
    pairs = ei.wikidata_short_names(IMF_ENTITY)
    assert ("tt", "XVF") in pairs
    assert ("sr", "ММФ") in pairs and ("sr", "MMF") in pairs
    assert ("zh", "基金组织") in pairs
    assert ("lv", "XYZ") not in pairs  # deprecated rank
    assert {lang for lang, _ in pairs}.isdisjoint({"mul", "zh-hant", "uz-latn"})
    assert all(value != "基金組織" and value != "IMF基金" for _, value in pairs)
    assert len(pairs) == 13


def test_enrich_acronyms_adds_short_names_under_their_language():
    record = {"acronyms": [{"lang": "en", "value": "IMF"}, {"lang": "fr", "value": "FMI"}]}
    assert ei.enrich_acronyms(record, IMF_ENTITY) is True
    pairs = [(a["lang"], a["value"]) for a in record["acronyms"]]
    assert len(pairs) == len(set(pairs))
    for pair in [("es", "FMI"), ("de", "IMA"), ("tt", "XVF"), ("uz", "XVJ"), ("uz", "ХВЖ"),
                 ("sr", "ММФ"), ("sr", "MMF"), ("ru", "МВФ"), ("pl", "MFW"), ("zh", "基金组织")]:
        assert pair in pairs
    assert pairs.count(("en", "IMF")) == 1  # alias, short name and the existing entry
    assert pairs.count(("fr", "FMI")) == 1
    assert ("en", "Fund") not in pairs  # not an acronym
    assert ("lv", "XYZ") not in pairs  # deprecated
    assert not any(value in {"基金組織", "IMF基金"} for _, value in pairs)
    assert not any(lang in {"mul", "uz-latn", "sr-cyrl", "zh-hans"} for lang, _ in pairs)
    assert any(p["field"] == "acronyms" and p["source"] == "Wikidata" for p in record["provenance"])


def test_enrich_acronyms_keeps_existing_value_under_another_language():
    record = {"acronyms": [{"lang": "en", "value": "XVF"}]}
    entity = {"claims": {"P1813": [short_name("tt", "XVF")]}}
    assert ei.enrich_acronyms(record, entity) is True
    assert record["acronyms"] == [{"lang": "en", "value": "XVF"}, {"lang": "tt", "value": "XVF"}]


def test_enrich_acronyms_noop_when_short_names_already_present():
    record = {"acronyms": [{"lang": "tt", "value": "XVF"}, {"lang": "sr", "value": "ММФ"}]}
    entity = {"claims": {"P1813": [short_name("tt", "XVF"), short_name("sr-cyrl", "ММФ")]}}
    assert ei.enrich_acronyms(record, entity) is False
    assert "provenance" not in record


def aliases(lang, *values):
    return [{"language": lang, "value": value} for value in values]


# Trimmed from the NATO item (Q7184, fetched 2026-12-14).
NATO_ENTITY = {
    "id": "Q7184",
    "aliases": {
        "en": aliases("en", "NATO Alliance", "North Atlantic Alliance"),
        "fr": aliases("fr", "OTAN", "NATO", "O.T.A.N."),
        "de": aliases("de", "Atlantisches Bündnis", "NAVO"),
        "ru": aliases("ru", "НАТО", "NATO", "Североатлантический альянс", "OTAN", "ОТАН"),
        "zh": aliases("zh", "北大西洋公约组织", "北约", "北約", "NATO", "北約組織"),
        "zh-hans": aliases("zh-hans", "北约"),
        "zh-cn": aliases("zh-cn", "北约"),
    },
    "claims": {
        "P1813": [
            short_name("en", "NATO"),
            short_name("fr", "OTAN"),
            short_name("nl", "NAVO"),
            short_name("ru", "НАТО"),
            short_name("es", "OTAN"),
            short_name("ca", "OTAN"),
            short_name("pt", "OTAN"),
            short_name("zh-hans", "北约"),
            short_name("zh-hant", "北約"),
            short_name("nb", "NATO"),
            short_name("nn", "NATO"),
            short_name("it", "NATO"),
            short_name("de", "NAVO"),
            short_name("ja-kana", "ナトー"),
        ]
    },
}


def test_short_name_languages_groups_primary_subtags():
    langs = ei.short_name_languages(NATO_ENTITY)
    assert langs["OTAN"] == {"fr", "es", "ca", "pt"}
    assert langs["NATO"] == {"en", "nb", "nn", "it"}
    assert langs["北約"] == {"zh"}  # zh-hant: evidence by primary subtag, though never imported
    assert langs["ナトー"] == {"ja"}


def test_enrich_acronyms_skips_aliases_that_short_names_give_only_under_other_languages():
    record = {"acronyms": [{"lang": "en", "value": "NATO"}]}
    assert ei.enrich_acronyms(record, NATO_ENTITY) is True
    pairs = [(a["lang"], a["value"]) for a in record["acronyms"]]
    assert ("ru", "НАТО") in pairs  # alias and short name agree
    assert ("ru", "OTAN") not in pairs and ("ru", "NATO") not in pairs  # foreign acronyms under ru
    assert ("fr", "NATO") not in pairs  # NATO is a short name in en, nb, nn and it only
    assert ("fr", "OTAN") in pairs and ("es", "OTAN") in pairs  # from the alias and the short names
    assert ("de", "NAVO") in pairs and ("nl", "NAVO") in pairs
    assert ("fr", "O.T.A.N.") in pairs  # no short name with that value: no evidence either way
    assert ("ru", "ОТАН") in pairs
    assert ("en", "NATO") in pairs and ("nb", "NATO") in pairs


def test_enrich_acronyms_zh_reads_simplified_alias_lists_only():
    record = {}
    assert ei.enrich_acronyms(record, NATO_ENTITY) is True
    zh = [a["value"] for a in record["acronyms"] if a["lang"] == "zh"]
    assert zh == ["北约"]  # not 北約, 北約組織 or NATO from the mixed zh list


def test_acronym_alias_values():
    assert ei.acronym_alias_values(NATO_ENTITY["aliases"], "zh") == ["北约", "北约"]
    assert ei.acronym_alias_values(NATO_ENTITY["aliases"], "de") == ["Atlantisches Bündnis", "NAVO"]
    assert ei.acronym_alias_values({"zh": aliases("zh", "北约")}, "zh") == []


def test_enrich_acronyms_zh_falls_back_to_zh_cn_aliases():
    record = {}
    entity = {"aliases": {"zh": aliases("zh", "東協"), "zh-cn": aliases("zh-cn", "东盟")}}
    assert ei.enrich_acronyms(record, entity) is True
    assert record["acronyms"] == [{"lang": "zh", "value": "东盟"}]


@pytest.mark.parametrize(("value", "langs", "lang", "expected"), [
    ("OTAN", {"fr", "es"}, "ru", True),
    ("OTAN", {"fr", "es"}, "fr", False),
    ("NATO", {"en", "mul"}, "de", False),  # mul: valid in any language
    ("NATO", {"en", "und"}, "de", False),
    ("ECOWAS", {"en"}, "en", False),
    ("UNHCR", set(), "de", False),
])
def test_short_name_elsewhere(value, langs, lang, expected):
    short_name_langs = {value: langs} if langs else {}
    assert ei.short_name_elsewhere(value, lang, short_name_langs) is expected


def test_enrich_acronyms_short_name_in_mul_does_not_block_alias():
    record = {}
    entity = {
        "aliases": {"de": aliases("de", "IMF")},
        "claims": {"P1813": [short_name("en", "IMF"), short_name("mul", "IMF")]},
    }
    assert ei.enrich_acronyms(record, entity) is True
    assert {"lang": "de", "value": "IMF"} in record["acronyms"]


def test_enrich_acronyms_deprecated_short_name_is_no_evidence():
    record = {}
    entity = {
        "aliases": {"ru": aliases("ru", "МВФ")},
        "claims": {"P1813": [short_name("uk", "МВФ", rank="deprecated")]},
    }
    assert ei.enrich_acronyms(record, entity) is True
    assert record["acronyms"] == [{"lang": "ru", "value": "МВФ"}]


def test_enrich_acronyms_regional_subtag_counts_as_its_language():
    record = {}
    entity = {
        "aliases": {"en": aliases("en", "UKUSA")},
        "claims": {"P1813": [short_name("en-gb", "UKUSA")]},
    }
    assert ei.enrich_acronyms(record, entity) is True
    assert record["acronyms"] == [{"lang": "en", "value": "UKUSA"}]


@pytest.mark.parametrize("value", [
    "D-8经济合作组织",
    "D-8經濟合作組織",
    "G8工业国集团",
    "G7成员国峰会",
    "UKUSA協定",
    "BBNJ协定",
    "ＡＰＥＣ峰会",  # fullwidth Latin capitals
    "NATOナトー",
    "G20정상",
])
def test_cjk_text_with_latin_capitals_is_not_an_acronym(value):
    assert ei.mixes_cjk_and_latin_capitals(value)
    assert not ei.is_acronym(value)


@pytest.mark.parametrize("value", ["NATO", "北约", "ナトー", "나토", "D-8", "МВФ", "ناتو", "g8工业国集团"])
def test_mixes_cjk_and_latin_capitals_false_for_single_script_or_lowercase(value):
    assert not ei.mixes_cjk_and_latin_capitals(value)


def test_enrich_acronyms_rejects_cjk_with_latin_capitals_from_simplified_aliases_and_short_names():
    record = {}
    entity = {
        "aliases": {"zh-hans": aliases("zh-hans", "G8工业国集团")},
        "claims": {"P1813": [short_name("ja", "UKUSA協定"), short_name("zh-hans", "G8")]},
    }
    assert ei.enrich_acronyms(record, entity) is True
    assert record["acronyms"] == [{"lang": "zh", "value": "G8"}]


def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://www.wikidata.org/w/api.php", code, "error", headers, None)


def test_fetch_wikidata_json_backs_off_on_429(monkeypatch):
    responses = [http_error(429, retry_after="7"), http_error(429), {"entities": {}}]
    sleeps = []

    def fake_fetch(url):
        response = responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", sleeps.append)
    assert ei.fetch_wikidata_json("https://www.wikidata.org/w/api.php") == {"entities": {}}
    assert sleeps == [7.0, ei.BACKOFF_SECONDS * 2]  # Retry-After, then exponential backoff


def test_fetch_wikidata_json_gives_up_after_max_attempts(monkeypatch):
    calls = []

    def fake_fetch(url):
        calls.append(url)
        raise http_error(429, retry_after="Wed, 21 Oct 2026 07:28:00 GMT")

    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", lambda s: None)
    with pytest.raises(urllib.error.HTTPError):
        ei.fetch_wikidata_json("u")
    assert len(calls) == ei.MAX_ATTEMPTS


def test_fetch_wikidata_json_does_not_retry_other_errors(monkeypatch):
    calls = []

    def fake_fetch(url):
        calls.append(url)
        raise http_error(404)

    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", lambda s: pytest.fail("no backoff on 404"))
    assert ei.wikidata_entities(["Q1"], ["en"]) == {}
    assert len(calls) == 1


def test_retry_delay_is_capped():
    assert ei.retry_delay(http_error(429, retry_after="3600"), 0) == ei.MAX_BACKOFF_SECONDS
    assert ei.retry_delay(http_error(429), 10) == ei.MAX_BACKOFF_SECONDS


def test_fetch_entities_requests_claims_50_ids_at_a_time(monkeypatch):
    requests = []

    def fake_fetch(url):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        ids = params["ids"][0].split("|")
        requests.append((ids, params["props"][0]))
        return {"entities": {q: {"id": q} for q in ids}}

    sleeps = []
    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", sleeps.append)
    qids = [f"Q{i}" for i in range(1, 121)]
    entities = ei.fetch_entities(qids, ei.FETCH_LANGS, with_claims=True)
    assert len(entities) == 120
    assert [len(ids) for ids, _ in requests] == [50, 50, 20]
    assert all("claims" in props.split("|") for _, props in requests)
    assert sleeps == [ei.REQUEST_DELAY] * 3


def test_enrich_command_adds_short_names_from_fetched_claims(tmp_path, monkeypatch):
    blocks = tmp_path / "data" / "intblocks" / "unagency"
    blocks.mkdir(parents=True)
    path = blocks / "IMF.yaml"
    path.write_text(yaml.safe_dump({
        "id": "IMF",
        "name": "International Monetary Fund",
        "wikidata_id": "Q7804",
        "acronyms": [{"lang": "en", "value": "IMF"}],
    }), encoding="utf-8")
    requests = []

    def fake_fetch(url):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        requests.append(params)
        return {"entities": {"Q7804": IMF_ENTITY}}

    written = {}
    monkeypatch.setattr(ei, "ROOT", tmp_path)
    monkeypatch.setattr(ei, "INTBLOCKS_DIR", tmp_path / "data" / "intblocks")
    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", lambda s: None)
    monkeypatch.setattr(ei, "write_enriched_yaml", lambda p, data, dataset: written.update({p: data}))

    result = CliRunner().invoke(ei.app, ["enrich", "--ids", "IMF", "--skip-wikidata", "--skip-descriptions"])
    assert result.exit_code == 0, result.output
    assert len(requests) == 1 and "claims" in requests[0]["props"][0].split("|")
    acronyms = [(a["lang"], a["value"]) for a in written[path]["acronyms"]]
    assert ("tt", "XVF") in acronyms and ("sr", "ММФ") in acronyms
    assert acronyms.count(("en", "IMF")) == 1


def test_enrich_command_skip_names_fetches_no_claims(tmp_path, monkeypatch):
    blocks = tmp_path / "data" / "intblocks"
    blocks.mkdir(parents=True)
    (blocks / "IMF.yaml").write_text(yaml.safe_dump({"id": "IMF", "wikidata_id": "Q7804"}), encoding="utf-8")
    props = []

    def fake_fetch(url):
        props.append(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["props"][0])
        return {"entities": {}}

    monkeypatch.setattr(ei, "ROOT", tmp_path)
    monkeypatch.setattr(ei, "INTBLOCKS_DIR", blocks)
    monkeypatch.setattr(ei, "fetch_json", fake_fetch)
    monkeypatch.setattr(ei.time, "sleep", lambda s: None)
    result = CliRunner().invoke(ei.app, ["enrich", "--skip-wikidata", "--skip-names"])
    assert result.exit_code == 0, result.output
    assert props == ["labels|aliases|descriptions"]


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
