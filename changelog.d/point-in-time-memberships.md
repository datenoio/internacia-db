### Added

- Point-in-time membership queries (OpenSpec `add-point-in-time-memberships`). The
  `memberships_as_of(d, include_uncertain := false)` table macro returns the membership
  edges in effect on a date. Each row has `as_of_certainty`: `stated`, `inferred` (a
  founding member dated by the organization's `founded`), `partial` or `unknown`. By default
  only `stated` and `inferred` rows are returned; for example, it gives 16 NATO members on
  1990-01-01.
- `membership_periods` view: each membership edge with its effective start and end bounds and
  where they come from. Use it instead of the macro when `internacia.duckdb` is attached under
  another name.
- DATE bounds for partial dates: `<field>_earliest`, `<field>_latest` and `<field>_precision`
  (`day`, `month`, `year`, `range`) for `memberships.joined`/`left`,
  `intblocks.founded`/`dissolved`, `trade_agreements.signed`/`in_force`/
  `provisional_application`/`ended` and `trade_agreement_parties.joined`/`left`. They come
  after the existing columns, in Parquet, DuckDB and `memberships.csv`. The string columns
  are unchanged.
- Scalar macros `partial_date_earliest(s)`, `partial_date_latest(s)` and
  `partial_date_precision(s)` for any other date column.
- `contract.json` lists the macros under `macros[]`. The logical type grammar is now
  `internacia-logical-types/2`, which adds `date`; existing type strings and `schema_hash`
  values of tables without dates are unchanged.
- Validation rule `PARTIAL_DATE_FORMAT` (error): every source date must be a real calendar
  date written as `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, in intblocks, trade agreements and
  `border_status`.

### Changed

- The decade form of `founded` (`1990s`) is no longer accepted. A founding known only to a
  decade is written as an ISO 8601 interval, which only `founded` accepts: `PIGS` is now
  `1990/1999` and `NINEEYES` `1950/1959`.
- `founded` and `dissolved` ordering, and `includes[].joined`/`left` ordering, are checked
  on the bounds of each date: `founded: 1990-05` with `dissolved: 1990` no longer reports a
  `CHRONOLOGY_ERROR`.

### Fixed

- `ISESCO` `active_period.start` was `1979-05-00`, which is not a calendar date; it is now
  `1979-05`.
