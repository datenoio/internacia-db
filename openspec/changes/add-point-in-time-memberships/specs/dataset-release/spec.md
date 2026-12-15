## ADDED Requirements

### Requirement: Partial date bounds columns

The Parquet and DuckDB exports SHALL carry, for each of `memberships.joined`, `memberships.left`, `intblocks.founded`, `intblocks.dissolved`, `trade_agreements.signed`, `trade_agreements.in_force`, `trade_agreements.provisional_application`, `trade_agreements.ended`, `trade_agreement_parties.joined` and `trade_agreement_parties.left`, three derived columns appended after the table's existing columns: `<field>_earliest` (logical type `date`), `<field>_latest` (`date`) and `<field>_precision` (string, an open enum of `day`, `month`, `year`, `range`). `_earliest` and `_latest` SHALL be the first and last calendar day the source value allows, inclusive. All three SHALL be NULL when the source value is NULL. `memberships.csv` SHALL carry the same columns. JSONL, YAML and JSON exports SHALL keep the source record shape. The existing VARCHAR columns SHALL be kept unchanged.

#### Scenario: Year precision

- **WHEN** an include has `joined: '1995'`
- **THEN** its `memberships` row has `joined_earliest` 1995-01-01, `joined_latest` 1995-12-31 and `joined_precision` `year`, and `joined` is still `'1995'`

#### Scenario: Month precision

- **WHEN** an include has `left: '2024-02'`
- **THEN** its `memberships` row has `left_earliest` 2024-02-01, `left_latest` 2024-02-29 and `left_precision` `month`

#### Scenario: Interval founding date

- **WHEN** an intblock has `founded: '1990/1999'`
- **THEN** its `intblocks` row has `founded_earliest` 1990-01-01, `founded_latest` 1999-12-31 and `founded_precision` `range`

#### Scenario: Query without casts

- **WHEN** a Parquet consumer filters `memberships.parquet` on `joined_latest <= DATE '2000-01-01'`
- **THEN** the filter runs on the DATE column with no string parsing

#### Scenario: Unparseable value fails the build

- **WHEN** a covered field holds a value the shared partial-date parser rejects
- **THEN** the build fails and names the record and field

### Requirement: Partial date macros

`internacia.duckdb` SHALL contain the scalar macros `partial_date_earliest(s)`, `partial_date_latest(s)` and `partial_date_precision(s)`. For any value the partial-date grammar accepts, including the interval form, they SHALL return the same values as the bounds columns; for NULL or any other string they SHALL return NULL. They SHALL be callable with a qualified name on an attached database.

#### Scenario: Macros agree with the columns

- **WHEN** the test suite applies the macros to every distinct value of the covered fields in the build
- **THEN** every result equals the corresponding `_earliest`, `_latest` and `_precision` column

#### Scenario: Uncovered field bounded

- **WHEN** a consumer runs `SELECT partial_date_latest(since) FROM border_status`
- **THEN** a year-precision `since` of `'2014'` returns 2014-12-31

#### Scenario: Qualified call on an attached database

- **WHEN** a consumer runs `ATTACH 'internacia.duckdb' AS i` and `SELECT i.partial_date_earliest('1990')`
- **THEN** the result is 1990-01-01

### Requirement: Membership periods view

`internacia.duckdb` SHALL contain a view `membership_periods` with one row per `memberships` row: every `memberships` column, then `start_basis`, `start_earliest`, `start_latest`, `end_basis`, `end_earliest`, `end_latest`. `start_basis` SHALL be `joined` when `joined` is set, `founding` when `joined` is NULL, `status` is `founding_member` and the intblock has `founded`, and `unknown` otherwise. The start bounds SHALL be the `joined` bounds for `joined`, the intblock's `founded` bounds for `founding`, and for `unknown` an earliest bound equal to the intblock's `founded_earliest` (possibly NULL) and a NULL latest bound. `end_basis` SHALL be `left` when `left` is set, `dissolved` when the intblock has `dissolved`, `unknown` when `status` is `former_member` or the intblock is `historical` with no `dissolved` date, and `open` otherwise; the end bounds SHALL be those of `left`, else of `dissolved`, else NULL. A membership SHALL be read as a half-open interval: the country is a member on its start date and not on its end date. When `joined` is set, the start SHALL NOT be clipped to the intblock's `founded`.

#### Scenario: Founding member without a joined date

- **WHEN** an include has `status: founding_member`, no `joined`, and its intblock has `founded: '1949-08-24'`
- **THEN** its `membership_periods` row has `start_basis` `founding` and `start_earliest` and `start_latest` 1949-08-24

#### Scenario: Former member without a departure date

- **WHEN** an include has `status: former_member` and no `left`, and its intblock is not dissolved
- **THEN** its row has `end_basis` `unknown` and NULL end bounds

#### Scenario: Membership dated before the organization

- **WHEN** an `AFUNION` include has `joined: '1963-05-25'` and the intblock has `founded: '1999'`
- **THEN** its row has `start_earliest` 1963-05-25

#### Scenario: Attached database

- **WHEN** a consumer runs `ATTACH 'internacia.duckdb' AS i` and `SELECT count(*) FROM i.membership_periods`
- **THEN** the query returns the `memberships` row count

### Requirement: Point-in-time membership macro

`internacia.duckdb` SHALL contain a table macro `memberships_as_of(d, include_uncertain := false)` that casts `d` to DATE and returns the `membership_periods` rows in effect on `d`, plus a column `as_of_certainty`. A row SHALL be excluded when its `start_earliest` is after `d` or its `end_latest` is on or before `d`. Otherwise `as_of_certainty` SHALL be `unknown` when `start_basis` or `end_basis` is `unknown`; else `partial` when `start_latest` is after `d` or the end is `left` or `dissolved` with `end_earliest` on or before `d`; else `inferred` when `start_basis` is `founding`; else `stated`. By default the macro SHALL return only `stated` and `inferred` rows; with `include_uncertain := true` it SHALL also return `partial` and `unknown` rows. It SHALL keep every participation status. The macro parameters SHALL be untyped so the database keeps the storage compatibility version declared in `contract.json`. Consumer documentation SHALL give an equivalent query over `membership_periods` for databases attached under another name, where the macro cannot bind its view.

#### Scenario: Historical roster

- **WHEN** a consumer runs `SELECT count(*) FROM memberships_as_of('1990-01-01') WHERE intblock_id = 'NATO'`
- **THEN** the result is 16

#### Scenario: Departure date excluded

- **WHEN** an include has `joined: '1973-01-01'` and `left: '2020-01-31'`
- **THEN** `memberships_as_of('2020-01-31')` does not return it and `memberships_as_of('2020-01-30')` returns it as `stated`

#### Scenario: Coarse date straddles the query date

- **WHEN** an include has `joined: '1995'` and the query date is 1995-06-01
- **THEN** the default call does not return it and `include_uncertain := true` returns it as `partial`

#### Scenario: Unknown join date

- **WHEN** an include has no `joined`, `status: member`, and its intblock has no `dissolved`
- **THEN** the default call does not return it for any date, and `include_uncertain := true` returns it as `unknown` for every date on or after the intblock's `founded_earliest`

#### Scenario: Consistent with current memberships

- **WHEN** the test suite compares `current_memberships` with `memberships_as_of(current_date, include_uncertain := true)`
- **THEN** every `current_memberships` row is returned

#### Scenario: Oldest supported DuckDB

- **WHEN** `scripts/check_min_duckdb.py` runs with DuckDB `min_duckdb`
- **THEN** it calls every macro in `contract.json` and each call succeeds

### Requirement: Contract macros and date logical type

`contract.json` SHALL list every macro in `internacia.duckdb` under `macros[]` with `name`, `kind` (`table` or `scalar`), `parameters` (each with `name`, and `default` when it has one), `description` and `definition` (the SQL body). A table macro SHALL also list `columns` and `schema_hash`; a scalar macro SHALL list `returns`. The logical type grammar SHALL be `internacia-logical-types/2`, which adds the scalar `date` to `internacia-logical-types/1` and leaves every other type string unchanged. Adding a macro or a defaulted macro parameter SHALL be a MINOR change; removing or renaming a macro or parameter, or changing the rows or values a macro returns for the same data, SHALL be a MAJOR change.

#### Scenario: Macro listed with its definition

- **WHEN** `scripts/builder.py build` completes
- **THEN** `contract.json` has a `macros[]` entry `memberships_as_of` of kind `table` with parameters `d` and `include_uncertain` (default `false`), and its `definition` is the SQL the builder ran

#### Scenario: Existing hashes unchanged by the grammar

- **WHEN** the grammar changes from `/1` to `/2`
- **THEN** the `schema_hash` of every table without a `date` column is unchanged

#### Scenario: Date column type

- **WHEN** `contract.json` lists `memberships.joined_earliest`
- **THEN** its type is `date` and it is nullable
