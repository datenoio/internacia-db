## ADDED Requirements

### Requirement: Prior membership periods

An include MAY carry `prior_periods`, an ordered list of the membership periods before its latest one. Each entry SHALL have `left` and MAY have `joined` and `note`. The include's own `joined`, `left` and `status` SHALL describe the latest period. Prior-period dates SHALL follow the shared partial-date grammar and be checked by `PARTIAL_DATE_FORMAT`. The validator SHALL report `PRIOR_PERIOD_ORDER` as an error, classified IMPORTANT in the quality report, when an include with `prior_periods` has no `joined`; when an entry has no `left`; when an entry's `joined_earliest` is after its `left_latest`; when an entry's `left_earliest` is after the next entry's `joined_latest` (its `left_latest` when it has no `joined`); or when the last entry's `left_earliest` is after the include's `joined_latest`. Partial dates whose ranges only touch or overlap within their precision SHALL pass. A source that shows a country leaving and later rejoining SHALL be recorded with `prior_periods`, not with a second include entry.

#### Scenario: Valid history

- **WHEN** an include has `joined: '1980-02-18'` and `prior_periods` with `{joined: '1934', left: '1977-11-06'}`
- **THEN** validation reports no `PRIOR_PERIOD_ORDER` issue

#### Scenario: Prior period without an end

- **WHEN** a prior period has `joined: '1919'` and no `left`
- **THEN** validation reports `PRIOR_PERIOD_ORDER` for that include

#### Scenario: Prior period after the latest start

- **WHEN** an include has `joined: '1989-10-01'` and its last prior period has `left: '1990'`
- **THEN** validation reports `PRIOR_PERIOD_ORDER`

#### Scenario: Prior periods out of order

- **WHEN** the first prior period ends `1985` and the second starts `1980`
- **THEN** validation reports `PRIOR_PERIOD_ORDER`

#### Scenario: Coarse dates that touch

- **WHEN** a prior period ends `1972` and the include has `joined: '1972-05'`
- **THEN** validation reports no `PRIOR_PERIOD_ORDER` issue

#### Scenario: History without a latest start

- **WHEN** an include has `prior_periods` and no `joined`
- **THEN** validation reports `PRIOR_PERIOD_ORDER`

#### Scenario: Second include entry rejected

- **WHEN** a contributor records a re-admission as a second include entry for the same country
- **THEN** validation reports `DUPLICATE_INCLUDE_ENTRY`, and the contributor guide points to `prior_periods`
