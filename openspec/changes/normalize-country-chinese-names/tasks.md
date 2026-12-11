## 1. Detection

- [x] 1.1 List every country `zh` name that OpenCC `t2s` changes (105 of 246 on 2026-12-11)
- [x] 1.2 Compare every `zh` name with the Wikidata `zh-hans` and `zh-cn` labels and the UN M49 Chinese name (114 differ from the Wikidata label)
- [x] 1.3 List `zh` names that are formal while the `en` entry is short (`KR`, `KP`, `TW`)
- [x] 1.4 Check how `native_names.zh` (entity script) and intblocks `other_names` (Wikidata `zh` label, mixed script) handle Chinese

## 2. Data

- [x] 2.1 Set the `zh` entry of the 114 records to the Wikidata `zh-hans` label (or `zh-cn` without one)
- [x] 2.2 Set `KR`, `KP` and `TW` to the Wikidata short name (P1813) in Simplified characters
- [x] 2.3 Confirm each vocabulary change against the UN M49 Chinese name

## 3. Tests and docs

- [x] 3.1 Add `opencc-python-reimplemented` to `requirements-dev.txt`
- [x] 3.2 Add `tests/test_country_chinese_names.py`: no Traditional characters, no other Chinese id, and `德国`, `俄罗斯`, `韩国`, `朝鲜` and `台湾` match `DE`, `RU`, `KR`, `KP` and `TW`
- [x] 3.3 Document the rule in `docs/data-dictionary.md` and `docs/enrichment.md`
- [x] 3.4 Add a changelog fragment
- [x] 3.5 Run `python scripts/validate_countries.py --json`, build, and the test suite
