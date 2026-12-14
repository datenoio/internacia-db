# Change: Point-in-time membership queries

## Why

Every date in the exports is a VARCHAR of mixed precision (`YYYY`, `YYYY-MM`, `YYYY-MM-DD`, and
two decade strings in `intblocks.founded`), so a temporal query needs hand-written casts and
precision handling. The only temporal helper is `current_memberships`, so "who was a member of X
on date D" has no supported answer. The 2026-12-10 project review ranked point-in-time
membership as a top feature candidate.

Measured on the 5.3.0 build:

- `memberships.joined` is NULL on 38,775 of 74,297 edges (52%). 817 intblocks have no dated
  edge at all (34,480 edges, mostly sports federations, UN agencies and other universal
  rosters); 197 are partly dated (4,295 of 7,802 edges undated); 686 are fully dated.
- `intblocks.founded`: 998 full dates, 110 `YYYY-MM`, 551 `YYYY`, 114 NULL, and two decade
  strings (`PIGS` = `1990s`, `NINEEYES` = `1950s`). Trade agreement and party dates are mostly
  full dates, with a few `YYYY` and `YYYY-MM` values.
- Tier-1 rosters (`data/watch/rosters.yaml`, 29 organizations) are already 99% dated: 9 of
  1,148 edges have no `joined`. Their gap is history, not start dates: `EU` has no entry for
  `GB`, and a re-admission keeps only one spell (`AFUNION`/`MA` starts 2017-01-31; the
  Commonwealth's `GM` and `MV` show no gap).

## What Changes

- **Partial-date bounds.** Every lifecycle date in four tables gets three derived columns,
  appended after the existing columns: `<field>_earliest` (DATE), `<field>_latest` (DATE),
  `<field>_precision` (`day`, `month`, `year`, `range`). This covers `memberships.joined` and
  `left`, `intblocks.founded` and `dissolved`, `trade_agreements.signed`, `in_force`,
  `provisional_application` and `ended`, and `trade_agreement_parties.joined` and `left`. They
  are in Parquet, DuckDB and `memberships.csv`. JSONL, YAML and JSON stay in the shape of the
  source records. The VARCHAR columns are kept unchanged.
- **Scalar macros** `partial_date_earliest(s)`, `partial_date_latest(s)` and
  `partial_date_precision(s)` in `internacia.duckdb` bound any other partial date (instruments,
  `border_status`, nested `includes`, `active_period`) the same way.
- **`membership_periods` view.** One row per membership edge with its effective start and end
  bounds and the basis of each: `joined`, `founding` (a `founding_member` with no `joined`
  starts at `founded`) or `unknown` for the start; `left`, `dissolved`, `open` or `unknown` for
  the end. Views bind in their own catalog, so this works on an `ATTACH`ed database.
- **`memberships_as_of(d, include_uncertain := false)` table macro.** Returns the edges in
  effect on `d`, with `as_of_certainty` (`stated`, `inferred`, `partial`, `unknown`). By default
  it returns only `stated` and `inferred` rows; `include_uncertain := true` adds `partial` rows,
  whose date precision straddles `d`, and `unknown` rows, which have no start or end date. The
  parameter is untyped because the database is written with storage version `v1.0.0`, and
  DuckDB stores typed macro parameters only from `v1.4.0`. A macro binds its tables in the
  caller's catalog, so on an `ATTACH`ed database the documented recipe over `membership_periods`
  replaces it.
- **Contract.** `contract.json` gains a `macros[]` section, and the logical type grammar becomes
  `internacia-logical-types/2`, which adds `date`. Every `/1` type string stays valid, and the
  hashes of existing columns do not change.
- **One partial-date grammar.** Every source date is `YYYY`, `YYYY-MM` or `YYYY-MM-DD` and must
  be a real calendar date. One parser, shared by the validators and the builder, enforces it.
  The decade form `YYYYs` is rejected. Decade-only knowledge is written as an ISO 8601 interval
  (`1990/1999`), which only `intblocks.founded` accepts. `PIGS` and `NINEEYES` are migrated in
  the same pull request.
- **Backfill plan** (separate data pull requests, not part of the schema change): close the 9
  undated tier-1 edges, then add the missing former members and departure dates of tier-1
  rosters, then date the partly dated blocks.

No column is removed, renamed or retyped. The release is **MINOR**. The two `founded` values
change from `1990s` and `1950s` to `1990/1999` and `1950/1959`, which is a value change.

## Impact

- Affected specs: `dataset-release` (bounds columns, view, macros, contract), `intblocks-data-quality`
  (partial-date grammar; modifies "Include date consistency" and "Lifecycle chronology validation").
- Affected code: `internacia_builder/schemas.py` (new columns, `date` logical type, grammar
  version), a new shared parser module, `internacia_builder/export.py` (row derivation, view and
  macro creation), `internacia_builder/contract.py` (`VIEWS`, new `MACROS`, enums),
  `internacia_builder/trade_agreements.py`, `internacia_builder/validate/intblock_rules.py` and
  `trade_agreement_rules.py`, `scripts/check_min_duckdb.py`, `scripts/check_generated_artifacts.py`,
  `scripts/generate_schema_migration.py`, `scripts/generate_data_dictionary.py`, the Frictionless
  type mapping.
- Affected data: `data/schemas/intblocks.schema.json` (`founded` pattern), `PIGS.yaml`, `NINEEYES.yaml`.
- Affected docs: `docs/data-contract.md`, `docs/versioning-policy.md`, `docs/query-examples.md`,
  `docs/ai-consumers.md`, `docs/agents/query.md`, `docs/agents/contribute.md` (and `zh`),
  `docs/data-dictionary.md`, `README.md`, `AGENTS.md`, `llms.txt`.
- Consumers: Parquet users join on the new DATE columns without casts. DuckDB users call the
  macro, or query `membership_periods` when the database is attached under another name.
  The SDK must accept `internacia-logical-types/2` (see design, Open Questions).
