# Change: Membership history across re-admissions

## Why

An include has one `joined` and one `left`, so a country that left an organization and came
back has one membership period. The point-in-time change (`add-point-in-time-memberships`,
PR 289) lists this as a known limit: `memberships_as_of` cannot be right on both sides of the
gap. The data works around it in two incompatible ways:

- **Latest period kept.** At least 37 edges in 13 blocks say in a note that the country was
  readmitted. They store only the latest start, so the earlier membership disappears.
  Examples: `AFUNION`/`MA` starts 2017-01-31 (first admitted in 1963), 20 `ILO` members
  readmitted after a withdrawal (Spain 1941–1956, the United States 1977–1980), `IAEA`/`HN`,
  `KH`, `NI`, `OPEC`/`GA` and `EC`, `SPRFMO`/`BZ`, `NASCO`/`IS`, `UNIDO`/`GB`, `EITI`/`SB`.
  `memberships_as_of('1930-01-01')` misses Spain in `ILO`.
- **First period kept.** `COMMONWEALTH`/`ZA` (out 1961–1994), `PK` (1972–1989), `GM`
  (2013–2018) and `MV` (2016–2020), `COE`/`GR` (1969–1974) and `PIF`/`KI` (2022–2023) store the
  first `joined` and no gap, and none of them has a note. `memberships_as_of('1980-01-01')`
  returns South Africa as a Commonwealth member.

Neither form lets a consumer tell the two cases apart.

## What Changes

- **Source.** An include may carry `prior_periods`, an ordered list of earlier membership
  periods, each with `joined` (optional), `left` (required) and `note` (optional). The include's
  own `joined`, `left` and `status` keep describing the latest period, which is the convention
  most re-admitted edges already follow. One include per country stays the rule
  (`DUPLICATE_INCLUDE_ENTRY` is unchanged).
- **Validation.** A new error rule, `PRIOR_PERIOD_ORDER`, requires every prior period to end
  before the next one starts, the last one to end on or before the include's `joined`, and the
  include to have a `joined` when it has prior periods. Prior-period dates use the shared
  partial-date grammar (`PARTIAL_DATE_FORMAT`).
- **Exports.** A new table, `membership_prior_periods` (Parquet, DuckDB, CSV), has one row per
  prior period: `intblock_id`, `country_code`, `period` (1 for the earliest), `joined`, `left`,
  `note`, and the bounds columns of `joined` and `left`. An edge without prior periods has no
  rows. JSONL, YAML and JSON keep the source shape, so `prior_periods` appears nested in the
  include.
- **View `membership_history`.** One row per membership period: the prior periods of each edge
  as `former_member` rows, then the edge's `membership_periods` row. It has the
  `membership_periods` columns plus `period` and `is_latest`. Its primary key is
  `(intblock_id, country_code, period)`. `membership_periods` and `current_memberships` are
  unchanged.
- **`memberships_as_of` reads `membership_history`.** For data without prior periods it returns
  the same rows as before. Two columns are appended to its output, `period` and `is_latest`.
  Validation keeps periods in order, so the default call still returns at most one row per edge for a date. With `include_uncertain := true`, two adjacent periods can both appear when coarse dates leave the change date uncertain, and at least one of them is `partial`.
- **Contract.** `contract.json` lists the new table and view. The `memberships_as_of` entry gets
  its new definition, columns and `schema_hash`.
- **Backfill plan** (separate data pull requests): give prior periods to the edges whose notes
  describe a re-admission; move the first-period edges (`COMMONWEALTH`, `COE`, `PIF` above) to
  the latest-period convention with a prior period; then go through other re-admissions found by
  depositary walks.

No column is removed, renamed or retyped, and no existing table or view changes its rows. The
release is **MINOR**.

## Impact

- Depends on `add-point-in-time-memberships` (PR 289): `membership_periods`, the bounds columns,
  the partial-date parser and `memberships_as_of` come from it. If it is archived before this
  change is implemented, the `memberships_as_of` delta becomes a MODIFIED requirement (see
  tasks 1.1).
- Affected specs: `dataset-release` (new table, new view, macro source), `intblocks-data-quality`
  (prior-period validation).
- Affected code: `data/schemas/intblocks.schema.json` (`prior_periods` items),
  `internacia_builder/schemas.py`, `internacia_builder/export.py` (new table rows),
  `internacia_builder/contract.py` (`VIEWS`, `MACROS`, table list),
  `internacia_builder/validate/intblock_rules.py` and `registry.py`,
  `internacia_builder/quality_report.py`, `scripts/check_generated_artifacts.py`,
  `scripts/check_min_duckdb.py`, `scripts/generate_data_dictionary.py`.
- Affected docs: `docs/data-contract.md`, `docs/query-examples.md` (the "Limits" paragraph of
  "Members on a past date" and a new recipe), `docs/agents/query.md`, `docs/agents/contribute.md`
  (and `zh`), `docs/ai-consumers.md`, `docs/data-dictionary.md`, `llms.txt`.
- Consumers: queries on `memberships`, `membership_periods` and `current_memberships` are
  unaffected. `memberships_as_of` callers get two more columns, and rows for earlier periods
  once the backfill lands. `SELECT *` over the macro sees the new columns.
