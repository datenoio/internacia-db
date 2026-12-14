## 0. Approval gate

- [x] 0.1 Obtain maintainer approval for `tighten-alias-acronym-import` (proposal and implementation are in one pull request for review; the rule counts only after approval; approved on 2026-12-14)

## 1. Enrichment

- [x] 1.1 Skip an alias under a language when the item's non-deprecated short names give the value only under other languages (primary subtags compared; no effect when a short name is in `mul`, `und`, `zxx` or `mis`)
- [x] 1.2 Read `zh` acronym aliases from the `zh-hans` and `zh-cn` lists only, never from the `zh` list
- [x] 1.3 Reject values that mix Chinese, Japanese or Korean characters with Latin capital letters in `is_acronym`

## 2. Tests and docs

- [x] 2.1 Unit tests in `tests/test_enrich_intblocks.py` with fixture entities and no network calls
- [x] 2.2 Update the intblock acronyms section of `docs/enrichment.md`; add a changelog fragment
- [x] 2.3 Run `python scripts/validate_intblocks.py --fail-on-warning`, `pytest tests/` and `ruff check`

## 3. Archive order

- [ ] 3.1 Archive after `add-acronym-form-advisory`, `normalize-intblock-chinese-names` and `add-p1813-acronym-enrichment`
