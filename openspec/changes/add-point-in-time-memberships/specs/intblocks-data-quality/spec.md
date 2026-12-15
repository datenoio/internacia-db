## ADDED Requirements

### Requirement: Partial date grammar

Every partial-date source field SHALL be `YYYY`, `YYYY-MM` or `YYYY-MM-DD` and SHALL name a real calendar date. This covers intblock `founded`, `dissolved`, `active_period.start`, `active_period.end`, `includes[].joined` and `includes[].left`; trade agreement `signed`, `in_force`, `provisional_application` and `ended`, party `signed`, `in_force`, `provisional_application` and `left`, and instrument `signed`, `in_force` and `ended`; and `border_status` `since` and `until`. Intblock `founded` MAY also be an ISO 8601 interval `<partial>/<partial>` whose start is not after its end; it is the only way to record a founding known only to a span such as a decade. The decade form `YYYYs` SHALL be rejected. An intblock whose `founded` is an interval SHALL NOT be the `intblock` of a trade agreement record. One parser SHALL implement the grammar for the validators, the quality analyzer and the builder. Violations SHALL be reported as `PARTIAL_DATE_FORMAT` and SHALL fail validation. A value that fails the grammar SHALL be reported under this code only; the ordering and future-date rules skip it.

#### Scenario: Decade string rejected

- **WHEN** an intblock has `founded: '1990s'`
- **THEN** validation reports `PARTIAL_DATE_FORMAT` and suggests `1990/1999`

#### Scenario: Interval founding date accepted

- **WHEN** an intblock has `founded: '1950/1959'`
- **THEN** no `PARTIAL_DATE_FORMAT` issue is reported

#### Scenario: Interval outside founded rejected

- **WHEN** an include has `joined: '1990/1995'`
- **THEN** validation reports `PARTIAL_DATE_FORMAT`

#### Scenario: Reversed interval rejected

- **WHEN** an intblock has `founded: '1999/1990'`
- **THEN** validation reports `PARTIAL_DATE_FORMAT`

#### Scenario: Impossible calendar date rejected

- **WHEN** a trade agreement has `signed: '2023-02-30'`
- **THEN** validation reports `PARTIAL_DATE_FORMAT`

#### Scenario: Interval on a linked intblock rejected

- **WHEN** a trade agreement has `intblock: PIGS` and `PIGS` has `founded: '1990/1999'`
- **THEN** validation reports `PARTIAL_DATE_FORMAT` on the trade agreement's `intblock` field, naming the interval `founded`

## MODIFIED Requirements

### Requirement: Include date consistency

For each `includes[]` entry, `joined` and `left` dates SHALL parse under the partial-date grammar (`YYYY`, `YYYY-MM`, or `YYYY-MM-DD`; a value that does not is reported as `PARTIAL_DATE_FORMAT` and skipped here), SHALL NOT lie in the future, `left` SHALL NOT precede `joined`, and neither SHALL postdate the block's `dissolved` date. Comparisons SHALL be precision-aware (a bare year is not "before" a specific date in the same year). `joined` earlier than `founded` SHALL NOT be flagged, because signature and ratification dates commonly precede entry into force. Violations SHALL be reported as `INCLUDE_DATE_INCONSISTENCY`.

#### Scenario: Left before joined reported

- **WHEN** an include has `joined: 1995` and `left: 1990`
- **THEN** validation reports an `INCLUDE_DATE_INCONSISTENCY` issue

#### Scenario: Join after dissolution reported

- **WHEN** a block has `dissolved: 1991` and an include has `joined: 1994`
- **THEN** validation reports an `INCLUDE_DATE_INCONSISTENCY` issue

#### Scenario: Ratification before entry into force passes

- **WHEN** a block has `founded: 2008-07-03` and an include has `joined: 2008-05-09`
- **THEN** no `INCLUDE_DATE_INCONSISTENCY` issue is reported

#### Scenario: Decade join date reported

- **WHEN** an include has `joined: 1960s`
- **THEN** validation reports `PARTIAL_DATE_FORMAT` and no `INCLUDE_DATE_INCONSISTENCY` issue

### Requirement: Lifecycle chronology validation

Intblock lifecycle fields SHALL be chronologically coherent: `founded` and `dissolved` SHALL parse under the partial-date grammar (`founded` may be an interval; a value that does not is reported as `PARTIAL_DATE_FORMAT` and skipped here), `dissolved` SHALL NOT precede `founded`, neither SHALL be in the future, and a record with `status: historical` SHALL declare a `dissolved` date. Ordering SHALL be checked on the bounds of each value: `dissolved` precedes `founded` only when the latest day `dissolved` allows is before the earliest day `founded` allows. Violations SHALL be reported as `CHRONOLOGY_ERROR` (dates) or `LIFECYCLE_INCONSISTENCY` (status) at MEDIUM priority.

#### Scenario: Dissolved before founded reported

- **WHEN** an intblock has `founded: '1990'` and `dissolved: '1985'`
- **THEN** validation reports a `CHRONOLOGY_ERROR` issue

#### Scenario: Same-year dates at different precision pass

- **WHEN** an intblock has `founded: '1990-05'` and `dissolved: '1990'`
- **THEN** no `CHRONOLOGY_ERROR` issue is reported

#### Scenario: Dissolution inside a founding interval passes

- **WHEN** an intblock has `founded: '1990/1999'` and `dissolved: '1995'`
- **THEN** no `CHRONOLOGY_ERROR` issue is reported

#### Scenario: Future founding date reported

- **WHEN** an intblock has a `founded` value later than the current date
- **THEN** validation reports a `CHRONOLOGY_ERROR` issue

#### Scenario: Historical status without dissolved date reported

- **WHEN** an intblock has `status: historical` and no `dissolved` value
- **THEN** validation reports a `LIFECYCLE_INCONSISTENCY` issue

#### Scenario: Dissolved record without historical status reported

- **WHEN** an intblock has a `dissolved` value and `status: formal`
- **THEN** validation reports a `LIFECYCLE_INCONSISTENCY` issue
