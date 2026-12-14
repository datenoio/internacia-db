## 1. Preconditions

- [ ] 1.1 Wait for `add-point-in-time-memberships` to merge; if it is archived first, rewrite the `memberships_as_of` delta in `specs/dataset-release/spec.md` as a MODIFIED copy of the archived requirement
- [ ] 1.2 Re-measure the re-admission counts on the then-current build and update `proposal.md`

## 2. Schema and validation

- [ ] 2.1 Add `prior_periods` (array of `{joined, left, note}`, `left` required) to the include items in `data/schemas/intblocks.schema.json`
- [ ] 2.2 Implement `PRIOR_PERIOD_ORDER` in `internacia_builder/validate/intblock_rules.py`, register it, and classify it IMPORTANT in `quality_report.py`
- [ ] 2.3 Run `PARTIAL_DATE_FORMAT` on prior-period dates
- [ ] 2.4 Unit tests: valid list, missing `left`, overlap, out of order, last period after `joined`, prior periods without `joined`, coarse dates that touch

## 3. Build and exports

- [ ] 3.1 Add the `membership_prior_periods` schema (with bounds columns) to `internacia_builder/schemas.py`, and its primary and foreign keys
- [ ] 3.2 Derive its rows in `internacia_builder/export.py`; write Parquet, DuckDB and CSV
- [ ] 3.3 Add the `membership_history` view to `contract.py` `VIEWS`
- [ ] 3.4 Point `memberships_as_of` at `membership_history`; append `period` and `is_latest` to its columns
- [ ] 3.5 Update `scripts/check_generated_artifacts.py`, `scripts/check_min_duckdb.py` and the data dictionary generator for the new table and view

## 4. Tests

- [ ] 4.1 Fixture edge with two prior periods: `membership_history` rows, `period` order, `is_latest`, basis values
- [ ] 4.2 `memberships_as_of` returns the right period on dates in each period and nothing inside the gaps
- [ ] 4.3 On the real build, `memberships_as_of` rows for edges without prior periods equal the PR 289 output (same rows, two extra columns)
- [ ] 4.4 The default `memberships_as_of` call returns at most one row per edge on sampled dates; with `include_uncertain := true`, any second row is an adjacent period and one of the two is `partial`

## 5. Documentation

- [ ] 5.1 `docs/data-contract.md`: table, view, macro columns
- [ ] 5.2 `docs/query-examples.md`: replace the re-admission limit in "Members on a past date"; add a recipe "Members who left and came back"
- [ ] 5.3 `docs/agents/contribute.md` (and `zh`): when and how to write `prior_periods`; the latest-period convention
- [ ] 5.4 `docs/agents/query.md` (and `zh`), `docs/ai-consumers.md`, `llms.txt`, `docs/data-dictionary.md`
- [ ] 5.5 Changelog fragment

## 6. Backfill (separate data pull requests)

- [ ] 6.1 Prior periods for the edges whose notes describe a re-admission (`ILO`, `IAEA`, `AFUNION`, `OPEC`, `SPRFMO`, `NASCO`, `UNIDO`, `EITI`, `EROPA`, `UNASUR`, `CSTO`, `IFC`, `EMERG`); leave `IGAD`/`ER` (a self-suspension) and `IDA`/`PL` (no IDA withdrawal found) as notes
- [ ] 6.2 Move `COMMONWEALTH`/`ZA`, `PK`, `GM`, `MV`, `COE`/`GR` and `PIF`/`KI` to the latest-period convention with a prior period
- [ ] 6.3 Add prior periods found by depositary walks (UN Treaty Collection withdrawals and re-accessions)
