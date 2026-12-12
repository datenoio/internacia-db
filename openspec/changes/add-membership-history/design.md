## Context

`memberships` has one row per `(intblock_id, country_code)`, and `DUPLICATE_INCLUDE_ENTRY`
forbids a second `includes` entry for the same country. `add-point-in-time-memberships` adds
`membership_periods` (one row per edge, with start and end bounds and their basis) and
`memberships_as_of(d, include_uncertain := false)`, which filters that view. A membership is a
half-open interval: a member on its start date, not on its end date.

Re-admissions exist in at least 43 edges: 37 with a note that says so (latest period stored)
and six well-known cases with no note (first period stored, gap hidden). The depositary walks
keep finding more: UN Treaty Collection status tables mark a withdrawn party with a bracketed
date and give re-accessions in footnotes.

## Goals / Non-Goals

- Goals: record every membership period of an edge; make `memberships_as_of` right on both sides
  of a gap; keep every existing table, view and join key as it is.
- Non-Goals:
  - Status history (observer, then member). Every period of an edge reports one status: prior
    periods are `former_member`, the latest has the include's `status`.
  - Suspensions. A suspended member is still a member, so a suspension is not a gap. Fiji's
    Commonwealth suspensions and Eritrea's self-suspension from `IGAD` (2007–2023) stay in notes.
  - Periods on `trade_agreement_parties`. Parties read from an intblock's `includes` keep the
    top-level dates; agreements rarely re-admit a party.
  - Changing `membership_periods`. It keeps one row per edge and its primary key.

## Decisions

### Earlier periods only, beside the latest one

`prior_periods` holds the periods before the latest one; the include's own `joined`, `left`
and `status` stay the latest period. Every existing consumer of `includes`, `memberships` and
`current_memberships` sees the same values. The 37 noted edges already store the latest period,
so they only gain a list. The six first-period edges change their `joined` to the rejoin date,
which is a PATCH roster correction.

Alternatives considered:

- A list of all periods (`periods`), with top-level `joined`/`left` derived from the last one.
  It removes the duplication, but every reader of `joined` would need a rule for which period it
  means, and the source would have two places for the same date during migration.
- A second include entry per period. It breaks the `memberships` primary key and
  `DUPLICATE_INCLUDE_ENTRY`, which is MAJOR.

### A new table and a new view

`membership_prior_periods` is flat, so Parquet and CSV users get the history without nested
types. It is keyed `(intblock_id, country_code, period)` with a foreign key to `memberships`.

`membership_history` combines it with `membership_periods`:

| Row | `status` | `joined`, `left` and bounds | `start_basis` | `end_basis` | `period` | `is_latest` |
|-----|----------|-----------------------------|---------------|-------------|----------|-------------|
| prior period k | `former_member` | from the period | `joined`, or `unknown` without `joined` | `left` | k | false |
| latest period | include's | include's | as in `membership_periods` | as in `membership_periods` | count of prior periods + 1 | true |

The other columns (`include_type`, `role`) come from the edge. A view is used, not new rows in
`membership_periods`, because adding `period` to that view's primary key would change a join key.

### The macro follows the view

`memberships_as_of` keeps its parameters and certainty rules and reads `membership_history`
instead of `membership_periods`. For an edge without prior periods, `membership_history` has
one row equal to the `membership_periods` row plus `period` 1 and `is_latest` true, so the macro
returns the same rows for today's data. Its output gains two columns. Under the versioning
policy, adding columns is MINOR, and a change in rows that comes from new data is not "the same
data". The attached-database recipe in the docs switches to `membership_history`.

Validation requires a prior period to end no later than the next one starts, compared on the bounds. Two periods can then both be `stated` on a date only if the next start's latest bound is before the earlier end's earliest bound, which the rule forbids. So the default call returns at most one row per edge. With `include_uncertain := true`, coarse dates can put two adjacent periods on the same date (a period ending `1972` and one starting `1972-05`, queried on 1972-06-01). At least one of the two is `partial`, which tells the caller the change date is uncertain.

### Validation

`PRIOR_PERIOD_ORDER` (error, IMPORTANT in the quality report) checks, using the bounds of each
partial date:

1. Every prior period has `left`.
2. Within a period, `joined_earliest` is on or before `left_latest`.
3. Period k+1 does not start before period k ends: `left_earliest(k)` is on or before
   `joined_latest(k+1)` (`left_latest(k+1)` when period k+1 has no `joined`), and the last prior
   period ends on or before the include's `joined`.
4. An include with prior periods has `joined`.

Coarse dates that only overlap within their precision pass. For example, a period that ends
`1972` followed by one that starts `1972-05` is accepted.

## Risks / Trade-offs

- A first-period edge with no note cannot be found automatically. The backfill starts from the
  six known cases and from depositary tables. → Mitigation: the contributor guide asks for
  `prior_periods` whenever a source shows a withdrawal and a return.
- Two macro columns more. → Mitigation: appended at the end; documented in the changelog.
- The proposal depends on an unmerged change. → Mitigation: implementation starts after PR 289
  is merged; the delta is rebased onto its archived spec then.

## Migration Plan

1. Implement after `add-point-in-time-memberships` is merged.
2. Schema, validator, exports, view, macro and docs in one pull request (MINOR).
3. Data in separate pull requests: the 37 noted edges, then the six first-period edges, then
   walk findings.

## Open Questions

- Should a prior period also be allowed to carry a `status`, so that an observer period before
  membership can be recorded later without a new change? Proposed: no, until status history is
  in scope.
- Should `current_memberships` expose `prior_period_count`? Proposed: no; join
  `membership_prior_periods` when needed.
