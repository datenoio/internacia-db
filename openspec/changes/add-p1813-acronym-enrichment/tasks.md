## 0. Approval gate

- [ ] 0.1 Obtain maintainer approval for `add-p1813-acronym-enrichment` (proposal and implementation are in one pull request for review; the rule counts only after approval)

## 1. Enrichment

- [x] 1.1 `enrich` fetches entity claims with `wbgetentities`, 50 ids per request, with `REQUEST_DELAY` between requests
- [x] 1.2 Back off and retry on HTTP 429 and 503 (`Retry-After`, else exponential, capped at 120 s, five attempts)
- [x] 1.3 Add P1813 values that pass `is_acronym` under the mapped statement language; skip deprecated statements, Chinese other than `zh-hans`/`zh-cn`, and `mul`, `und`, `zxx`, `mis`; never repeat a (`lang`, `value`) pair

## 2. Tests and docs

- [x] 2.1 Unit tests in `tests/test_enrich_intblocks.py` with fixture entities and no network calls
- [x] 2.2 Document the source in `docs/enrichment.md`; add a changelog fragment
- [x] 2.3 Run `python scripts/validate_intblocks.py --fail-on-warning`, `pytest tests/` and `ruff check`

## 3. Data (after approval, not in this pull request)

- [ ] 3.1 Review the first enrichment pull request that adds short names (515 entries in 120 records measured on 2026-12-14)
