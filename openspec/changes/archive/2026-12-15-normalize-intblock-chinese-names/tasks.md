## 1. Detection

- [x] 1.1 List every intblock Chinese `other_names` entry that OpenCC `t2s` changes (282 of 870 on 2026-12-11)
- [x] 1.2 List entries with Chinese ids other than `zh` (11: `zh-hans` 5, `zh-hant` 4, `zh-Hant` 1, `zh-cn` 1)
- [x] 1.3 Compare each entry with the Wikidata `zh-hans` and `zh-cn` labels and aliases and the zh.wikipedia `zh-cn` title

## 2. Data

- [x] 2.1 Set 138 entries from Wikidata Simplified labels or aliases (one, `UNFPA`, from a Simplified `zh` label) and 58 from zh.wikipedia `zh-cn` titles
- [x] 2.2 Set 60 entries without either from the zh.wikipedia `zh-cn` conversion, after checking each for Taiwan vocabulary
- [x] 2.3 Set 15 names with Taiwan vocabulary from mainland or UN sources (PRC MFA, Xinhua, InforMEA and others)
- [x] 2.4 Rename `zh-hans`/`zh-cn` ids to `zh`; drop 14 converted entries that repeat a name and 2 Taiwan names without a Simplified source
- [x] 2.5 Correct the 非營利組織 (`UNDP`, `UNFPA`, `UNRWA`, `UNWOMEN`, `WFP`) and 赫雷罗人 (`UNEP`, `UNHABITAT`) names

## 3. Code, tests and docs

- [x] 3.1 `scripts/enrich_intblocks.py`: fill `zh` from the `zh-hans` label, else `zh-cn`, never the `zh` label
- [x] 3.2 Add `opencc-python-reimplemented` to `requirements-dev.txt`
- [x] 3.3 Add `tests/test_intblock_chinese_names.py` and enricher tests in `tests/test_enrich_intblocks.py`
- [x] 3.4 Document the rule in `docs/enrichment.md`; add a changelog fragment
- [x] 3.5 Run `python scripts/validate_intblocks.py --json`, build, and the test suite
