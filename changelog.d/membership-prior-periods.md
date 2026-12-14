### Added

- `prior_periods` for 33 re-admitted members whose notes described a re-admission, checked on
  2026-12-14: `ILO` (20 states), `IAEA` (`HN`, `KH`, `NI`), `OPEC` (`EC`, `GA`), `UNASUR`
  (`AR`, `BR`, `CO`), `CSTO`/`UZ`, `EITI`/`SB`, `NASCO`/`IS`, `SPRFMO`/`BZ` and `UNIDO`/`GB`.
  `memberships_as_of` now returns these states for dates inside their first period and
  nothing for the gap.

### Changed

- `OPEC`/`ID` follows the latest-period rule: `joined` is now `2016-01` (reactivation), with
  1962 to January 2009 as a prior period.
- Six edges that kept the first membership period now follow the latest-period rule, with the
  first period under `prior_periods`: `COMMONWEALTH`/`ZA` (1931 to 1961, back on 1994-06-01),
  `PK` (1947 to January 1972, back on 1989-10-01), `GM` (1965 to 2013, back on 2018-02-08)
  and `MV` (1982 to 2016, back on 2020-02-01), `COE`/`GR` (1949 to 1970-12-31, back on
  1974-11-28) and `PIF`/`KI` (1977 to 2022-07-09, back in February 2023).

### Fixed

- `NASCO`/`IS` `joined` is `2024-01-23`, the date Iceland re-acceded to the Convention, not
  `2023-03`.
