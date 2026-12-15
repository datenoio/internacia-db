## Context

Dates are authored at the precision the source gives (`Honest enrichment dates`): a bare year
is never padded to `-01-01`. That is right for the source, but it leaves consumers to parse
three string shapes and decide what `1995` means against `1995-06-01`. The memberships table
has one row per `(intblock_id, country_code)` with a `joined` and a `left` string, and the
only temporal view, `current_memberships`, answers "now" only.

Constraints:

- `contract.json` declares `min_duckdb` 1.5.4 and `duckdb_storage_compatibility_version`
  `v1.0.0`. `scripts/check_min_duckdb.py` reads every table and view with the oldest DuckDB.
- Versioning policy: adding columns, views or tables is MINOR; changing a column type is MAJOR.
- `memberships` primary key is `(intblock_id, country_code)`, and `DUPLICATE_INCLUDE_ENTRY`
  forbids a second `includes` entry for the same country. A membership has one spell.

All numbers below were measured on a 5.3.0 build (DuckDB 2.0.0 builder pin, read back with
DuckDB 1.5.4).

## Goals / Non-Goals

- Goals: answer "who was a member of X on D" with one call and no casts; say how sure each
  answer is; give Parquet-only consumers the same bounds; make every source date parse with
  one grammar.
- Non-Goals: status history (a country that was an observer before it became a member is
  reported with its current status for every date); several spells per edge (re-admissions);
  a point-in-time view of trade agreement parties (the bounds columns make it a short query,
  see Open Questions); retyping the VARCHAR columns (that would be MAJOR).

## Decisions

### Bounds columns, not a companion table

Each covered date gets `<field>_earliest`, `<field>_latest` and `<field>_precision`, appended
after the existing columns of its table.

| Value | `_earliest` | `_latest` | `_precision` |
|-------|-------------|-----------|--------------|
| `1995-06-01` | 1995-06-01 | 1995-06-01 | `day` |
| `1995-06` | 1995-06-01 | 1995-06-30 | `month` |
| `1995` | 1995-01-01 | 1995-12-31 | `year` |
| `1990/1999` (`founded` only) | 1990-01-01 | 1999-12-31 | `range` |
| NULL | NULL | NULL | NULL |

`_precision` is an open enum in `contract.json`. Bounds are inclusive: the event happened on a
day between `_earliest` and `_latest`.

Covered columns: `memberships.joined`, `memberships.left`, `intblocks.founded`,
`intblocks.dissolved`, `trade_agreements.signed`, `trade_agreements.in_force`,
`trade_agreements.provisional_application`, `trade_agreements.ended`,
`trade_agreement_parties.joined`, `trade_agreement_parties.left`. These are the dates that
start or end a membership, a block or an agreement. Thirty columns in all.

Not covered by columns, and bounded with the scalar macros instead:
`trade_agreement_parties.signed`, `in_force` and `provisional_application` (their effect is
already folded into `joined`), `trade_agreement_instruments.*`, `border_status.since` and
`until`, `intblocks.active_period`, and nested `intblocks.includes[]`. `last_verified` and
`retrieved_at` are full dates by JSON Schema pattern, so `CAST(last_verified AS DATE)` always
succeeds; the docs say so.

Names: `_earliest`/`_latest` rather than `_from`/`_to`. `joined_to` reads like the end of the
membership, which is `left`. `_min`/`_max` was the other candidate; `_earliest` reads better
in prose.

Alternatives considered:

- *Companion long table* (`partial_dates(value, earliest, latest, precision)` keyed by the
  string). Small and generic, but every query joins it once per date column, which is the
  friction this change removes.
- *STRUCT column per date* (`joined_bounds.earliest`). One column per date, but CSV and pandas
  consumers flatten it anyway.
- *Columns on every date in every table.* 54 columns, most of them never queried. The scalar
  macros cover the rest.

The builder derives the values with the same parser the validators use, so a value that passes
validation always has bounds, and the builder fails on a value it cannot bound.

### `membership_periods` view

One row per `memberships` row: every `memberships` column, then:

| Column | Rule |
|--------|------|
| `start_basis` | `joined` when `joined` is set; `founding` when `joined` is NULL, `status = 'founding_member'` and the block has `founded`; else `unknown` |
| `start_earliest` | `joined_earliest`; for `founding` and `unknown`, the block's `founded_earliest` (may be NULL) |
| `start_latest` | `joined_latest`; for `founding`, the block's `founded_latest`; for `unknown`, NULL |
| `end_basis` | `left` when `left` is set; `dissolved` when the block has `dissolved`; `unknown` when `status = 'former_member'` or the block is `historical` without a date; else `open` |
| `end_earliest`, `end_latest` | the bounds of `left`, else of the block's `dissolved`; NULL for `open` and `unknown` |

A membership is a half-open interval: the country is a member on its start date and not on its
end date (on the day of `left` it has left).

The start is not clipped to `founded` when `joined` is set. 424 dated edges have a `joined`
year earlier than their block's `founded` year: ratification before entry into force, or
membership counted from a predecessor (`AFUNION` from the OAU, 51 edges; `EU` from the EEC,
11; `SADC` from the SADCC, 10; `COMESA` from the PTA, 15). Clipping would make `AFUNION`
empty before 2002, which contradicts what the roster states. The docs show how to clip with
`founded_earliest`. An `unknown` start is bounded by `founded_earliest`, because nothing
places it earlier.

The `founding` inference covers 213 edges.

### `memberships_as_of(d, include_uncertain := false)`

```sql
CREATE MACRO memberships_as_of(d, include_uncertain := false) AS TABLE
SELECT * FROM (
  SELECT p.*, CASE
      WHEN p.start_basis = 'unknown' OR p.end_basis = 'unknown' THEN 'unknown'
      WHEN p.start_latest > CAST(d AS DATE)
        OR (p.end_basis IN ('left', 'dissolved') AND p.end_earliest <= CAST(d AS DATE)) THEN 'partial'
      WHEN p.start_basis = 'founding' THEN 'inferred'
      ELSE 'stated' END AS as_of_certainty
  FROM membership_periods p
  WHERE (p.start_earliest IS NULL OR p.start_earliest <= CAST(d AS DATE))
    AND (p.end_latest IS NULL OR p.end_latest > CAST(d AS DATE))) x
WHERE include_uncertain OR as_of_certainty IN ('stated', 'inferred')
```

| `as_of_certainty` | Meaning | Default |
|-------------------|---------|---------|
| `stated` | the stated `joined`, and `left` or `dissolved` if any, put `d` inside the membership | returned |
| `inferred` | as `stated`, but the start is the block's `founded` for a founding member with no `joined` | returned |
| `partial` | the dates are too coarse to decide: `joined: 1995` and `d` = 1995-06-01 | with `include_uncertain` |
| `unknown` | no start date (undated edge) or no end date (former member without `left`), and nothing rules `d` out | with `include_uncertain` |

Rows that the dates rule out (`d` before the earliest start, or on or after the latest end)
are never returned. Every status is kept, as in `current_memberships`; filter `status` for
full members.

Behaviour when `joined` is unknown: the edge is `unknown`, not a member, unless it is a
founding member of a dated block. The default answer is a lower bound that is never wrong
about the dates it uses. `include_uncertain := true` gives the upper bound. Consumers see both
and the gap between them, rather than a count that silently includes 38,775 undated edges.

Why untyped `d`: with storage version `v1.0.0`, `CREATE MACRO m(d DATE)` fails with
"Typed macro parameters are only supported for storage versions v1.4.0 and higher". The body
casts once, so `memberships_as_of('2000-01-01')`, `memberships_as_of(DATE '2000-01-01')` and a
TIMESTAMP all work. Raising the storage version only for typed parameters is not worth
dropping DuckDB readers older than 1.4.

Why a view as well: a table macro binds its table names in the caller's catalog. After
`ATTACH 'internacia.duckdb' AS i`, both `i.memberships_as_of(...)` and
`i.main.memberships_as_of(...)` fail with a catalog error ("Table with name ... does not
exist", naming the table in the macro body) on DuckDB 2.0.0 and 1.5.4, while
`i.current_memberships` works. The macro works when the file is
opened directly or after `USE i`. Scalar macros have no table references and work qualified
(`i.partial_date_earliest('1990')`). The documented recipe for attached databases, equivalent
to the default macro call:

```sql
SELECT * FROM i.membership_periods
WHERE start_basis <> 'unknown' AND end_basis <> 'unknown'
  AND start_latest <= DATE '2000-01-01'
  AND (end_earliest IS NULL OR end_earliest > DATE '2000-01-01');
```

### Prototype results (5.3.0 build, macro and view as above)

| Check | Result |
|-------|--------|
| `NATO` on 1990-01-01, 2000-01-01, 2020-01-01 | 16, 19, 29 (correct) |
| `EU` on 1995-06-01, 2019-12-31 | 14, 27 (true counts 15, 28: no `GB` entry) |
| `UN` `member`/`founding_member` on 1946-01-01 | 49 (51 founders; Czechoslovakia and Yugoslavia are not in the roster) |
| Default rows on 2026-12-01 | 35,137 (`stated` 34,947, `inferred` 190) |
| With `include_uncertain` on 2026-12-01 | 72,911 |
| `current_memberships` rows missing from `memberships_as_of(current_date, include_uncertain := true)` | 0 |
| Extra rows over `current_memberships` | 105, all former members with no `left` (`end_basis = 'unknown'`) |
| Default rows on 1990-01-01 | 11,541 (`unknown` 23,415, `partial` 31) |

The macro and view were created in a DuckDB 2.0.0 file with storage `v1.0.0` and called from
DuckDB 1.5.4, including the `include_uncertain := true` named parameter.

### Contract

- `contract.json` gains `macros[]`: `name`, `kind` (`table` or `scalar`), `parameters`
  (`name`, and `default` when there is one), `description`, `definition` (the SQL body). A
  table macro also has `columns` and `schema_hash`; a scalar macro has `returns`.
- `membership_periods` is a view in `tables[]`, like `current_memberships`.
- `type_grammar` becomes `internacia-logical-types/2`: `/1` plus the scalar `date` (Arrow
  `date32`, DuckDB `DATE`, Frictionless `date`). Every `/1` string is a `/2` string, and
  `schema_hash` of a table without DATE columns does not change.
- Versioning policy: adding a macro or a macro parameter with a default is MINOR. Removing or
  renaming a macro or parameter, or changing what a macro returns for the same data, is MAJOR.
  Adding a logical type to the grammar is MINOR and bumps the grammar version.

### Partial-date grammar and the decade strings

One parser (`internacia_builder/partial_dates.py`) accepts `YYYY`, `YYYY-MM` and `YYYY-MM-DD`
with a real calendar date, and for `intblocks.founded` also `<partial>/<partial>` with
start ≤ end. The validators, the quality analyzer and the builder all call it. Today the
intblock rules accept `YYYYs`, and `DATE_RE` also matches shapes such as `1990s-05`.

Decision: write decade-only knowledge as an ISO 8601-1 time interval of two reduced-precision
dates, `1990/1999`, and allow it only on `founded`. The interval reads as "founded at some
point in this span". Reasons:

- It is ISO 8601 and keeps the information. `founded_earliest`/`founded_latest` carry it
  exactly.
- `left(founded, 4)` still gives `1990`, so existing year-prefix parsing keeps working.
- Only `founded` needs it today. Membership dates come from rosters and treaty registers, which
  give at least a year.

Alternatives considered:

- *EDTF / ISO 8601-2 `199X`*: standard, but few parsers read it, and `left(founded, 4)` becomes
  `199X`.
- *Drop `founded` on the two records* and keep the decade in `notes`: simplest grammar, loses
  the bound. This is the fallback if the maintainer rejects `/` in `founded`.
- *`founded: '1990'` plus a source `founded_precision: decade`*: adds a source field for two
  records, and the VARCHAR would claim a year it does not know.

A linked trade agreement copies its intblock's `founded` into `signed`, so an intblock with an
interval `founded` cannot be the `intblock_id` of a trade agreement. None is today: `PIGS` is
an acronym grouping and `NINEEYES` an intelligence alliance.

Wikidata enrichment already drops inception values coarser than a year
(`scripts/enrich_intblocks.py`, precision < 9), so it never writes a decade.

## Backfill plan

Separate data pull requests, after this change ships:

1. **Tier-1 undated edges.** 9 of 1,148 edges: `PIF` 2, `CIS` 2, `AFUNION` 2, `OAS` 1,
   `SAARC` 1, `MERCOSUR` 1. Extend `data/schemas/includes_joined_tier1.yaml` (21 of 29 tier-1
   records reviewed on 2026-11-21) and apply with `scripts/backfill_includes_joined.py`.
2. **Tier-1 departures.** Add the former members that the tier-1 rosters omit (`EU`/`GB`,
   left 2020-01-31, is the clearest), with `status: former_member` and `left`. Fill `left`
   on the 147 `former_member` edges that have none, tier-1 first. Use a reviewed cohort file
   in the same format as `includes_joined_tier1.yaml`.
3. **Partly dated blocks.** 197 blocks with 4,295 undated edges. Their sources already give
   dates for some members.
4. **Undated universal rosters** (817 blocks, 34,480 edges) last, and only where an official
   accession list exists. Sports federations rarely publish one.

Each step moves rows from `unknown` to `stated`. The roster watch can report the share of
`stated` rows per tier-1 roster.

## Risks / Trade-offs

- Wider tables (30 columns) → appended at the end, so positional readers of existing columns
  are unaffected; lite exports are unchanged.
- The macro fails on attached databases → the error names the missing view; docs and the
  contract give the view recipe; the view is ATTACH-safe.
- Consumers read `stated` as "complete history" → docs state that re-admissions keep one spell
  and status history is not modelled, and name the known cases (`AFUNION`/`MA`,
  `COMMONWEALTH`/`GM` and `MV`).
- An SDK that pins `internacia-logical-types/1` refuses `/2` → coordinate the SDK release
  (Open Questions).
- Derived values drift from the macros → a test compares the scalar macros with the bounds
  columns for every distinct value in the build.

## Migration Plan

1. Land the parser, grammar rule and the two record migrations (`PIGS`, `NINEEYES`).
2. Add the bounds columns, view, macros and contract changes in one MINOR release, with a
   `changelog.d/` fragment under `### Added` and the `founded` value change under `### Changed`.
3. Rollback: the change is additive. Reverting drops the new columns, view and macros. Because
   the release was MINOR, a revert after release would be MAJOR, so leave the columns and fix
   forward.

## Open Questions

- Does `internacia-python` check `type_grammar`? If it does, it must accept `/2` before this
  ships. The other option is to keep `/1` and list `date` as an additive scalar.
- Should re-admissions become a `membership_spells` table (`intblock_id`, `country_code`,
  `spell`, `joined`, `left`), fed by a new source list on `includes[]`? An added table is
  MINOR; changing the `memberships` key is MAJOR. This needs its own proposal.
- Should `trade_agreement_parties_as_of(d)` follow in this change? The bounds columns make it
  a short query, but the effective party start is `coalesce(joined, agreement
  provisional_application, agreement in_force)`, and its rules deserve their own review.
- Should `memberships_as_of` count `partial` rows by default? This design says no: the default
  never relies on a guess.
