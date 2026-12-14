### Added

- Membership history across re-admissions (OpenSpec `add-membership-history`). An include may
  list `prior_periods`, the membership periods before its latest one (`joined`, `left`,
  `note`); the include's own `joined`, `left` and `status` stay the latest period.
- `membership_prior_periods` table (Parquet, DuckDB, `membership_prior_periods.csv.zst`): one
  row per earlier period, with `period` (1 for the earliest) and the partial-date bounds.
- `membership_history` view: one row per membership period, the `membership_periods` columns
  plus `period` and `is_latest`. Prior periods are `former_member` rows ending at `left`.
- Validator rule `PRIOR_PERIOD_ORDER` (error): prior periods need `left`, must be oldest first
  without overlaps, and must end before the include's `joined`, which is then required.

### Changed

- `memberships_as_of` reads `membership_history`, so a date inside an earlier period returns
  that period and a date inside the gap returns nothing. Two columns follow
  `as_of_certainty`: `period` and `is_latest`. For edges without prior periods the rows are
  unchanged. On an attached database, query `membership_history` instead of
  `membership_periods`.
