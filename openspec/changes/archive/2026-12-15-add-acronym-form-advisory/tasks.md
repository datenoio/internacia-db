## 0. Approval gate

- [x] 0.1 Obtain maintainer approval for `add-acronym-form-advisory` (requested as an optional part of the acronym cleanup task on 2026-12-11; implemented in the same pull request, in its own commit; approved on 2026-12-11)

## 1. Rule

- [x] 1.1 Add `check_intblock_acronyms` with `ACRONYM_SCRIPT_MISMATCH` and `ACRONYM_LOOKS_LIKE_NAME`
- [x] 1.2 Register it as the report-only rule `acronym form`; classify both issue types as LOW with descriptions
- [x] 1.3 Unit tests for both issue types and for short forms that must pass

## 2. Enrichment

- [x] 2.1 Accept caseless aliases as acronyms only up to four characters
- [x] 2.2 Extend `tests/test_enrich_intblocks.py`
