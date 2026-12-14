## 0. Approval

- [x] 0.1 Maintainer approves this proposal, including the decade encoding (`1990/1999` on `founded`) and the `type_grammar` bump

## 1. Partial-date grammar

- [x] 1.1 Add `internacia_builder/partial_dates.py`: parse `YYYY`, `YYYY-MM`, `YYYY-MM-DD` (real calendar dates) and, where allowed, `<partial>/<partial>`; return earliest, latest, precision
- [x] 1.2 Use it in `intblock_rules.py` (`check_intblock_chronology`, `check_intblock_include_dates`; remove `DATE_RE` and the `YYYYs` branch) and in `trade_agreement_rules.py`
- [x] 1.3 Add the `PARTIAL_DATE_FORMAT` rule to the shared rule registry for every partial-date field of intblocks, trade agreements and `border_status`, so the validators and the quality analyzer both run it
- [x] 1.4 Reject an interval `founded` on an intblock that a trade agreement links through its `intblock` field
- [x] 1.5 Change the `founded` pattern in `data/schemas/intblocks.schema.json` to `^\d{4}(-\d{2}(-\d{2})?)?(/\d{4}(-\d{2}(-\d{2})?)?)?$` and update its description
- [x] 1.6 Migrate `PIGS` (`1990s` → `1990/1999`) and `NINEEYES` (`1950s` → `1950/1959`), keeping their provenance entries
- [x] 1.7 Replace `test_decade_founded_accepted` with tests for the rejected decade, the accepted interval, an interval with start after end, `2023-02-30`, and precision-aware ordering against an interval

## 2. Bounds columns

- [x] 2.1 Add `date` (Arrow `date32`) to the logical type grammar and set `TYPE_GRAMMAR = "internacia-logical-types/2"`
- [x] 2.2 Append `_earliest`, `_latest`, `_precision` columns to `get_memberships_schema`, `get_intblocks_schema`, `get_trade_agreements_schema`, `get_trade_agreement_parties_schema` for the ten covered fields
- [x] 2.3 Derive the values in the export path for Parquet, DuckDB and `memberships.csv`; keep JSONL, YAML and JSON source-shaped; fail the build on a value the parser rejects
- [x] 2.4 Add the new intblock columns to the schema-parity allowlist as derived export fields
- [x] 2.5 Declare each `_precision` column as an open enum (`day`, `month`, `year`, `range`) in `contract.json`
- [x] 2.6 Map `date` in `scripts/generate_schema_migration.py`, the Frictionless descriptor and `scripts/generate_data_dictionary.py`

## 3. View and macros

- [x] 3.1 Add the `membership_periods` view to `VIEWS` in `internacia_builder/contract.py`
- [x] 3.2 Add a `MACROS` registry with `partial_date_earliest`, `partial_date_latest`, `partial_date_precision` and `memberships_as_of`; create them in `create_duckdb_database` after the views
- [x] 3.3 Write `macros[]` into `contract.json` (name, kind, parameters, description, definition; columns and `schema_hash` for table macros; `returns` for scalar macros)
- [x] 3.4 Extend `scripts/check_min_duckdb.py` to call every macro, and `scripts/check_generated_artifacts.py` to check the view and macros exist
- [x] 3.5 Tests: NATO counts 16/19/29 on 1990-01-01/2000-01-01/2020-01-01; `current_memberships` ⊆ `memberships_as_of(current_date, include_uncertain := true)`; default rows are only `stated` and `inferred`; a `founding_member` with no `joined` is `inferred`; a `former_member` with no `left` is `unknown`; a member on its `left` date is excluded; the view recipe returns the same rows as the default macro; the scalar macros match the bounds columns for every distinct value in the build; the macro fails on an attached database and the view works

## 4. Documentation

- [x] 4.1 `docs/data-contract.md`: bounds columns, `membership_periods`, `macros[]`, grammar `/2`, `date` type
- [x] 4.2 `docs/versioning-policy.md`: macro and grammar rules
- [x] 4.3 `docs/query-examples.md`, `docs/ai-consumers.md`, `docs/agents/query.md`: as-of recipes (direct, attached, Parquet-only, clipping to `founded_earliest`), the limits (one spell per edge, current status only, known re-admissions)
- [x] 4.4 `docs/agents/contribute.md` and `docs/agents/zh/contribute.md`: the date grammar without `YYYYs`, with the `founded` interval
- [x] 4.5 `README.md`, `AGENTS.md`, `AGENTS.zh.md`, `llms.txt`: list the new view and macro
- [x] 4.6 `changelog.d/add-point-in-time-memberships.md`: `### Added` (columns, view, macros, grammar) and `### Changed` (`PIGS`, `NINEEYES` `founded` values; decade form rejected)

## 5. Verification

- [x] 5.1 `python scripts/validate_intblocks.py --json` and `python scripts/validate_countries.py --json` pass
- [x] 5.2 `python scripts/builder.py build` with the `requirements-dev.txt` venv; `pytest`; `scripts/check_min_duckdb.py` with DuckDB `min_duckdb`
- [x] 5.3 `openspec validate add-point-in-time-memberships --strict`

## 6. Backfill (separate data pull requests, optional)

- [ ] 6.1 Date the 9 undated tier-1 edges (`PIF`, `CIS`, `AFUNION`, `OAS`, `SAARC`, `MERCOSUR`) in `data/schemas/includes_joined_tier1.yaml` (PR 294: 7 of 9 dated; SAARC/MU and MERCOSUR/CL have no source)
- [ ] 6.2 Add omitted tier-1 former members with `left` (starting with `EU`/`GB`) and fill `left` on `former_member` edges without one, tier-1 first (PR 295: `EU`/`GB`, `COMMONWEALTH`/`ZW`; every tier-1 `former_member` already has `left`; PR 304: `left` for 14 former members of `G5SAHEL`, `WARSAWPACT`, `MNNA`, `IBEC`, `ISTC`, `G-77`, `JINR` and `STCU`)
- [ ] 6.3 Date the 4,295 undated edges of the 197 partly dated blocks where sources allow
