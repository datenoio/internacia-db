### Added

- `prior_periods` for 33 re-admitted members whose notes described a re-admission, checked on
  2026-12-14: `ILO` (20 states), `IAEA` (`HN`, `KH`, `NI`), `OPEC` (`EC`, `GA`), `UNASUR`
  (`AR`, `BR`, `CO`), `CSTO`/`UZ`, `EITI`/`SB`, `NASCO`/`IS`, `SPRFMO`/`BZ` and `UNIDO`/`GB`.
  `memberships_as_of` now returns these states for dates inside their first period and
  nothing for the gap.

### Changed

- `OPEC`/`ID` follows the latest-period rule: `joined` is now `2016-01` (reactivation), with
  1962 to January 2009 as a prior period.

### Fixed

- `NASCO`/`IS` `joined` is `2024-01-23`, the date Iceland re-acceded to the Convention, not
  `2023-03`.
