# Data contract

Every build writes `contract.json` next to the other artifacts, and every GitHub Release
attaches it. It is the machine-readable statement of what a release contains and which
changes the [versioning policy](versioning-policy.md) treats as breaking. The SDK and the
API check it; other consumers (DuckDB, R, Polars) can read it directly.

`contract.json` is generated from `internacia_builder/schemas.py` (columns and types) and
`data/schemas/*.schema.json` (enum values). CI fails if the committed file differs from the
generated one.

## Fields

| Field | Meaning |
|-------|---------|
| `contract_version` | `MAJOR.MINOR` of the dataset version. PATCH releases never change the contract. Pin the MAJOR; treat a newer MINOR as compatible. |
| `dataset_version` | The dataset version the file was built for (equals the release tag). |
| `min_duckdb` | Oldest DuckDB version the release is tested with. |
| `duckdb_storage_compatibility_version` | DuckDB storage format used for `internacia.duckdb` (set explicitly by the builder). |
| `enum_policy` | Always `open`: see [Open enums](#open-enums). |
| `type_grammar` | Version of the logical type grammar below. |
| `tables[]` | One entry per table: `name`, `in_duckdb`, `primary_key`, `foreign_keys`, `schema_hash`, `columns[]` (`name`, `type`, `nullable`). |
| `macros[]` | One entry per macro in `internacia.duckdb`: `name`, `kind` (`table` or `scalar`), `parameters` (`name`, and `default` when there is one), `description`, `definition` (the SQL body). A table macro also lists `columns` and `schema_hash`; a scalar macro lists `returns`. See [Macros](#macros). |
| `enums[]` | Enum-like columns: `table`, `column` (nested paths use `field[].sub`), `values`, `open`. |
| `deprecated[]` | Columns, resources or enum values scheduled for removal in the next MAJOR release. An enum value entry is `{kind: "enum_value", table, column, value, replacements, removal}`, with an optional `note`. Today: `associate` and `associated_observer` on `memberships.status` and `intblocks.includes[].status`, from the `deprecated` markers in `data/schemas/includes_status.yaml`; and blocktypes `intorg`, `eccurr` and `cuscurr` on `intblocks.blocktype`, from the `deprecated` markers in `data/blocktypes/blocktypes.yaml` (use `scope_category = 'igo'` for entity form; `[economic, currency]` for `eccurr`; `[customs, currency]` for `cuscurr`). |

Every entry in `tables[]` is present in `internacia.duckdb`; `kind` is `table` or `view`.
The alias and migration tables are also published as JSON and Parquet files. The `*-lite`
projections and CSV files are derived convenience exports and are not part of the contract.

Foreign keys with known exceptions carry a `note`: `memberships.country_code` can reference
historical codes such as `SU` that are not in `countries`.

```sql
-- Read the contract from DuckDB without Python
SELECT t.name, t.schema_hash
FROM read_json('contract.json') AS c, UNNEST(c.tables) AS u(t);
```

## Canonical views and reference tables

| Name | Kind | Contents |
|------|------|----------|
| `countries`, `intblocks`, `blocktypes`, `memberships` | table | The datasets |
| `membership_prior_periods` | table | One row per earlier membership period of an edge (`includes[].prior_periods`): `intblock_id`, `country_code`, `period` (1 for the earliest), `joined`, `left`, `note`. A country that left and rejoined keeps one `memberships` row for its latest period; its earlier periods are here. No rows for an edge means no earlier period is recorded. Also `membership_prior_periods.parquet` and `.csv.zst` |
| `_meta` | table | One row per dataset: version, build identity, `schema_hash`, `contract_version` |
| `intblocks_aliases`, `countries_aliases` | table | Retired or renamed IDs (`alias` → `target`, `reason`, `since`). `intblocks_aliases.target_dataset` is `trade_agreements` for `reason = moved`: the id left intblocks for the trade agreements registry, with the same id |
| `attribute_intblock_migrations` | table | Retired attribute intblocks → country fields |
| `border_status` | table | Closed or restricted land borders: sorted `iso3code` pair (`country_a`, `country_b`), `status`, `since`, `until`, `note`, `last_verified`, `provenance`. Source: `data/borders/border_status.yaml`. Absence of a row means no closure is recorded, not that the border is verified open. |
| `trade_agreements` | table | One row per trade or investment agreement (FTA, customs union, PTA, preference scheme, services, investment, digital, framework, `other`), and per trade relations agreement (`trade_relations`): `agreement_type`, `status` (`proposed`, `negotiating`, `suspended` (negotiations on hold, not formally ended), `signed`, `in_force`, `terminated`, `abandoned`, `superseded`), `signed`, `in_force` (definitive entry into force), `ended`, `provisional_application` (date provisional application began; `in_force` is empty while an agreement is only applied provisionally), `intblock_id` (the intblock that holds the roster of an agreement with three or more parties), `party_count`, `parent` (the preference scheme a sub-scheme belongs to: `EU-GSP` for `EU-GSP-EBA`), `wto_rta_id`, `aric_id`, `unctad_iia_id`, `unts_registration` (UN Treaty Series registration number), `wto_pta_ids` (WTO Preferential Trade Arrangements Database ids, a list), `gptad_id` (World Bank GPTAD agreement id), `dta_id` (World Bank Deep Trade Agreements `WB ID`, the key of the DTA content files), `desta_id` (DESTA list of treaties `number` of the base treaty), `edit_uuid` (EDIT investment treaty document uuid; shared only by records with the same date of signature, such as the successor-state or bilateral records of one treaty), `links` (`website`, `wikipedia`, `wikidata`, `treaty_text`: a URL of the full text), `verification` (`official` or `catalogue`), `provenance`. Source: `data/trade_agreements/*.yaml`. No trade values, tariff lines or depth scores |
| `trade_agreement_parties` | table | One row per agreement and party: `party_type` (`country`, `territory`, `historical-country`, `intblock`), `role` (`grantor` or `beneficiary` on a non-reciprocal preference scheme, `party` on every other agreement), `status` (`party`, `former_party`), `signed`, `in_force`, `joined` (the earlier of provisional application and entry into force for the party, else signature), `left`, `source` (`record`, or `intblock` when read from the linked intblock's `includes`), `provisional_application` |
| `trade_agreement_instruments` | table | One row per agreement and instrument that amends or adds to it (upgrade and amending protocols, CEPA Supplements, supplementary agreements, early harvest arrangements, Joint Committee decisions): `agreement_id`, `instrument_id` (stable within the agreement), `kind` (`amending_protocol`, `supplementary_agreement`, `early_harvest`, `joint_committee_decision`, `exchange_of_letters`, `other`), `name`, `status` (`negotiating`, `signed`, `in_force`, `terminated`, `abandoned`), `signed`, `in_force`, `ended`, `coverage` (`goods`, `services`, `investment`), `other_names`, `notes`, `provenance`. Source: the `instruments` list of `data/trade_agreements/*.yaml`. An instrument never changes the agreement's own `status` or dates. No rows for an agreement means none recorded, not none exist |
| `entity_names` | table | One row per name of a country, intblock or trade agreement and source field, for entity linking: `entity_kind` (`country`, `intblock`, `trade_agreement`), `entity_id` (`countries.code`, `intblocks.id` or `trade_agreements.id`), `name` (as stored, not case-folded), `lang`, `name_type`, `source_field`. `name_type` is `primary` (`name`), `official` (`official_name`), `other` (`other_names`), `common` (`common_names`), `acronym` (`acronyms`), `native_official` and `native_common` (`native_names`), `demonym` (`demonyms`) or `former_id` (an alias with `reason` `renamed` or `merged`, on its target; an alpha-3 country alias is resolved through `iso3code`). `lang` is the value's own language code in BCP 47 case (`zh-Hant`), or `und` (undetermined) when the source field carries none. One name can belong to several entities. Derived from the tables above; codes are not names here |
| `current_memberships` | view | Membership edges that are current: not `former_member`, no `left` date, and the intblock is neither `historical` nor dissolved. All participation statuses are kept; filter `status` for full members. |
| `membership_periods` | view | One row per `memberships` row, plus its effective start and end: `start_basis` (`joined`; `founding` for a `founding_member` with no `joined`, dated by the intblock's `founded`; `unknown`), `start_earliest`, `start_latest`, `end_basis` (`left`; `dissolved`, the intblock's date; `open`; `unknown` for a `former_member` with no `left`), `end_earliest`, `end_latest`. A membership counts from its start up to, not including, its end. The start is not clipped to `founded`. One row per edge, for its latest period |
| `membership_history` | view | One row per membership period: an edge's `membership_prior_periods` rows as `former_member` rows (`start_basis` `joined`, or `unknown` with no `joined`; `end_basis` `left`), then its `membership_periods` row. The `membership_periods` columns plus `period` (1 for the earliest) and `is_latest`. Primary key (`intblock_id`, `country_code`, `period`). Works on an attached database, unlike `memberships_as_of` |
| `country_currencies` | view | `country_code`, `currency_code`, `currency_name`, `currency_symbol` |
| `country_languages` | view | `country_code`, `language_code`, `language_name`, `official` |
| `country_timezones` | view | `country_code`, `timezone` |
| `country_borders` | view | `country_code`, `iso3code`, `neighbor_iso3`, `current_status`: one row per entry of `countries.borders`, with the pair's current `border_status` (`closed`, `restricted`) or NULL |
| `country_trade_agreements` | view | `country_code`, `agreement_id`, `via`, `role`, `agreement_type`, `agreement_status`, `in_force`, `provisional_application`: one row per country and agreement it is a current party to. A bloc party (the EU) expands to its **current** members from `current_memberships`, with `via` set to the bloc id, so coverage is current, not historical |

## Partial dates

Source dates keep the precision of their source: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, always a
real calendar date. `intblocks.founded` may also be an ISO 8601 interval such as `1990/1999`,
for a founding known only to a decade. The string columns are unchanged. These dates also
have three derived columns, after the table's other columns, in Parquet, DuckDB and
`memberships.csv` (not in JSONL, YAML or JSON):

| Table | Dates |
|-------|-------|
| `memberships` (and `current_memberships`, `membership_periods`, `membership_history`) | `joined`, `left` |
| `membership_prior_periods` | `joined`, `left` |
| `intblocks` | `founded`, `dissolved` |
| `trade_agreements` | `signed`, `in_force`, `provisional_application`, `ended` |
| `trade_agreement_parties` | `joined`, `left` |

`<field>_earliest` and `<field>_latest` (`date`) are the first and last day the value allows,
inclusive; `<field>_precision` is `day`, `month`, `year` or `range` (an open enum). All three
are NULL when the date is NULL. `1995-06` gives 1995-06-01, 1995-06-30, `month`.

## Macros

| Macro | Kind | Returns |
|-------|------|---------|
| `memberships_as_of(d, include_uncertain := false)` | table | The `membership_history` rows in effect on `d` (cast to DATE), plus `as_of_certainty`: `stated` (the dates put `d` inside the membership), `inferred` (a founding member dated by `founded`), `partial` (a date's precision straddles `d`), `unknown` (no start or no end date, and nothing rules `d` out). By default only `stated` and `inferred` rows; `include_uncertain := true` adds the others. Rows the dates rule out are never returned. Every status is kept. The last columns, `period` and `is_latest`, say which period of the edge matched; the default call returns at most one row per edge, and `include_uncertain := true` may return two adjacent periods when coarse dates leave the change date uncertain (one of them `partial`) |
| `partial_date_earliest(s)`, `partial_date_latest(s)` | scalar | First or last day of a partial date string (including the interval form); NULL for NULL or any other string |
| `partial_date_precision(s)` | scalar | `day`, `month`, `year` or `range`; NULL for NULL or any other string |

Macro parameters are untyped: DuckDB stores typed macro parameters only from storage
version `v1.4.0`, and `internacia.duckdb` is written for `v1.0.0`. A table macro looks up
its tables in the calling database, so after `ATTACH 'internacia.duckdb' AS i`,
`i.memberships_as_of(...)` fails with a catalog error; query `i.membership_history` instead
([recipe](query-examples.md#members-on-a-past-date-database-attached-under-another-name)).
Scalar macros work qualified: `i.partial_date_earliest('1990')`. The SQL of every macro is
in `contract.json` (`definition`).

`memberships` and `current_memberships` carry `role`, the country's function on an
infrastructure route (`origin`, `transit`, `destination` on pipelines; `terminal`, `transit` on
corridors), defined in `data/schemas/include_roles.yaml`; it is NULL on every other record.

Views carry their SQL in `contract.json` (`definition`), so consumers without DuckDB can
reproduce them. Countries with NULL `currencies`, `languages` or `timezones` have no rows in
the corresponding view. `reason = disambiguated` aliases must not be followed blindly: the
old ID now names a different entity.

## Identifier stability

Validation compares the record IDs with the latest release tag: an intblock ID or country
code that existed in that release must still exist or have an entry in
`data/intblocks_aliases.yaml` / `data/countries_aliases.yaml`.

## Logical types

`internacia-logical-types/2`:

| Type | Meaning |
|------|---------|
| `string`, `boolean`, `int32`, `int64`, `float64` | Scalars |
| `date` | Calendar date (Arrow `date32`, DuckDB `DATE`, Frictionless `date`); added in `/2` |
| `list<T>` | List of `T` |
| `struct<a:T,b:U>` | Struct; fields in declared order |
| `map<K,V>` | Map from `K` to `V` |

Example: `countries.native_names` is `map<string,struct<official:string,common:string>>`.

`/2` is `/1` plus `date`. Every `/1` type string is a valid `/2` string, so the
`schema_hash` of a table without a `date` column did not change.

## `schema_hash`

`schema_hash` is the SHA-256 hex digest of the table's columns as a canonical JSON array of
`[name, logical_type, nullable]` in column order, serialized without spaces:

```python
import hashlib, json

columns = [[c["name"], c["type"], c["nullable"]] for c in table["columns"]]
schema_hash = hashlib.sha256(
    json.dumps(columns, separators=(",", ":"), ensure_ascii=False).encode()
).hexdigest()
```

It appears in `contract.json`, every `*.manifest.json` and `*.meta.json`, and DuckDB `_meta`.
It does not depend on the pyarrow or DuckDB version, so it only changes when a column is
added, removed, renamed, retyped, or changes nullability.

## Open enums

Every column listed in `enums[]` is open. Consumers must accept values they do not know
(map them to "other", pass them through, or ignore them), because adding a value is a MINOR
change. Removing or renaming a value is a MAJOR change. Each release's `contract.json` lists
the values that release uses.

## Checksums

- `SHA256SUMS` (`sha256sum` format) covers every other file in the bundle, including
  `migration.vX.Y.Z.json`. Verify a download with `sha256sum -c SHA256SUMS`.
- Each `*.manifest.json` lists `files[]` with `path`, `sha256` and `bytes` for its dataset's
  files, plus `contract_version`.
- `datapackage.json` resources carry `bytes`, `hash` (`sha256:<hex>`) and, for Parquet
  resources, a Frictionless Table Schema.
- DuckDB `_meta` carries `contract_version`. A file cannot contain its own checksum, so the
  checksum of `internacia.duckdb` is in `SHA256SUMS` and `datapackage.json`.

## Checking compatibility

1. Read `contract_version`; refuse a different MAJOR than the one you support.
2. Compare each table's `schema_hash` with the one you tested against. A different hash with
   the same MAJOR means additive changes: read `migration.vX.Y.Z.json` and the CHANGELOG.
3. Verify downloads with `SHA256SUMS`.
4. Remap stored IDs through the alias files before joining.
