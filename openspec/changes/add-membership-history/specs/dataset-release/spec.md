## ADDED Requirements

### Requirement: Membership prior periods table

The Parquet, DuckDB and CSV exports SHALL include a table `membership_prior_periods` with one row per entry of an include's `prior_periods`. Its columns SHALL be `intblock_id`, `country_code`, `period` (integer, 1 for the earliest prior period, in source order), `joined`, `left`, `note`, and the bounds columns `joined_earliest`, `joined_latest`, `joined_precision`, `left_earliest`, `left_latest` and `left_precision`, derived by the shared partial-date parser. Its primary key SHALL be `(intblock_id, country_code, period)`, and `(intblock_id, country_code)` SHALL be a foreign key to `memberships`. An edge without prior periods SHALL have no rows. JSONL, YAML and JSON exports SHALL keep `prior_periods` nested in the include. The table SHALL be listed in `contract.json` with its keys and `schema_hash`.

#### Scenario: Edge with a prior period

- **WHEN** an `ILO` include for `VN` has `joined: '1992-05-20'` and `prior_periods` with one entry `{joined: '1980', left: '1985'}`
- **THEN** `membership_prior_periods` has one row for (`ILO`, `VN`) with `period` 1, `joined` `'1980'`, `left_earliest` 1985-01-01 and `left_precision` `year`

#### Scenario: Edge without prior periods

- **WHEN** an include has no `prior_periods`
- **THEN** `membership_prior_periods` has no row for that edge, and its `memberships` row is unchanged

#### Scenario: Nested in JSONL

- **WHEN** a consumer reads `intblocks.jsonl`
- **THEN** the include carries `prior_periods` as written in the source YAML

### Requirement: Membership history view

`internacia.duckdb` SHALL contain a view `membership_history` with one row per membership period: for each `memberships` row, one row per prior period, then one row for the latest period. Its columns SHALL be the `membership_periods` columns followed by `period` (integer) and `is_latest` (boolean). A prior-period row SHALL take `joined`, `left` and their bounds columns from the prior period, have `status` `former_member`, `start_basis` `joined` when the period has `joined` and `unknown` otherwise, `end_basis` `left`, its `period` number and `is_latest` false; its other columns SHALL come from the edge. The latest-period row SHALL equal the edge's `membership_periods` row, with `period` equal to the number of prior periods plus one and `is_latest` true. Its primary key SHALL be `(intblock_id, country_code, period)`. `membership_periods` and `current_memberships` SHALL be unchanged.

#### Scenario: Re-admitted member

- **WHEN** a `COMMONWEALTH` include for `ZA` has `joined: '1994-06-01'` and `prior_periods` with `{joined: '1931', left: '1961-05-31'}`
- **THEN** `membership_history` has two rows for the edge: `period` 1 with `status` `former_member`, `end_basis` `left` and `is_latest` false, and `period` 2 with `start_earliest` 1994-06-01 and `is_latest` true

#### Scenario: Same as membership periods without history

- **WHEN** the test suite compares `membership_history` rows with `is_latest` true to `membership_periods`
- **THEN** every column of `membership_periods` matches and the row counts are equal

#### Scenario: Attached database

- **WHEN** a consumer runs `ATTACH 'internacia.duckdb' AS i` and `SELECT count(*) FROM i.membership_history`
- **THEN** the query returns the `memberships` row count plus the `membership_prior_periods` row count

### Requirement: Point-in-time membership across re-admissions

`memberships_as_of(d, include_uncertain := false)` SHALL select from `membership_history` instead of `membership_periods`, with the same parameters, exclusion rules and `as_of_certainty` values, and SHALL append `period` and `is_latest` to its output columns. For a build in which no include has `prior_periods`, it SHALL return the same rows as when it read `membership_periods`. With `include_uncertain := false` it SHALL return at most one row per `(intblock_id, country_code)` for any date. With `include_uncertain := true` it MAY return two adjacent periods of one edge when their coarse dates leave the change date uncertain, and at least one of the two SHALL be `partial`. The documented query over `membership_periods` for databases attached under another name SHALL be replaced by the same query over `membership_history`.

#### Scenario: Date inside an earlier period

- **WHEN** an `ILO` include for `ES` has `joined: '1956-05-28'` and `prior_periods` with `{joined: '1919', left: '1941'}`, and a consumer calls `memberships_as_of('1930-01-01')`
- **THEN** the result has a row for (`ILO`, `ES`) with `period` 1, `is_latest` false and `as_of_certainty` `stated`

#### Scenario: Date inside the gap

- **WHEN** the same edge is queried with `memberships_as_of('1950-01-01', include_uncertain := true)`
- **THEN** the result has no row for (`ILO`, `ES`)

#### Scenario: Coarse change date

- **WHEN** an edge's prior period ends `1972`, the include has `joined: '1972-05'`, and a consumer calls `memberships_as_of('1972-06-01')`
- **THEN** the default call returns only the latest period, as `stated`, and `include_uncertain := true` also returns the prior period as `partial`

#### Scenario: Unchanged rows for data without history

- **WHEN** the test suite runs `memberships_as_of` on several dates for edges without prior periods
- **THEN** the rows equal the earlier output except for the two appended columns

#### Scenario: Macro listed with its new columns

- **WHEN** `scripts/builder.py build` completes
- **THEN** the `contract.json` entry for `memberships_as_of` lists `period` and `is_latest` as its last columns and its `definition` selects from `membership_history`
