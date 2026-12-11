## ADDED Requirements

### Requirement: Entity names export

Each build SHALL emit a derived `entity_names` table with one row per distinct name value of a country, intblock or trade agreement per source field. The table SHALL have these columns, all non-null, in this order:

- `entity_kind`: `country`, `intblock` or `trade_agreement`;
- `entity_id`: the entity's `countries.code`, `intblocks.id` or `trade_agreements.id`;
- `name`: the name as stored in the source;
- `lang`: a BCP 47 language tag, or `und` when the source value has no language code;
- `name_type`: the kind of name (see "Entity name sources");
- `source_field`: the source column the name came from.

The primary key SHALL be `entity_kind`, `entity_id`, `source_field`, `lang`, `name`, and rows SHALL be sorted by it. A missing or blank source name SHALL produce no row.

The build SHALL write the table as `entity_names.parquet` and as an `entity_names` table in `internacia.duckdb`, both from one derivation. `contract.json` SHALL list the table with kind `table`, its columns, primary key, a foreign key from `entity_id` with a note naming the referenced table per `entity_kind`, and `entity_kind`, `name_type` and `source_field` as open enums. `datapackage.json` SHALL list the Parquet resource. Adding the table is a MINOR change.

#### Scenario: Look up an entity by any name

- **WHEN** a consumer runs `SELECT DISTINCT entity_kind, entity_id FROM entity_names WHERE lower(strip_accents(name)) = lower(strip_accents('Côte d''Ivoire'))` against `internacia.duckdb`
- **THEN** the result is one row: `country`, `CI`

#### Scenario: Name shared by two entities

- **WHEN** a consumer looks up the name `Congo`
- **THEN** the result has the rows `country` `CD` and `country` `CG`, and no other row

#### Scenario: Table listed in the contract

- **WHEN** `scripts/builder.py build` completes
- **THEN** `contract.json` lists `entity_names` with kind `table`, `in_duckdb` true, primary key `entity_kind`, `entity_id`, `source_field`, `lang`, `name`, and open enums for `entity_kind`, `name_type` and `source_field`

#### Scenario: Formats agree with the sources

- **WHEN** `scripts/check_generated_artifacts.py` runs after a build
- **THEN** the rows of `entity_names.parquet` and of the DuckDB `entity_names` table each equal the rows derived again from the source files, and the check fails and names the table otherwise

#### Scenario: Blank name skipped

- **WHEN** a country has no `official_name`
- **THEN** `entity_names` has no `official` row for that country

### Requirement: Entity name sources

`entity_names` SHALL take its rows from exactly these source fields, with these `name_type` and `source_field` values:

| Entity kind | Source | `name_type` | `source_field` | `lang` from |
|-------------|--------|-------------|----------------|-------------|
| country | `countries.name` | `primary` | `name` | `und` |
| country | `countries.official_name` | `official` | `official_name` | `und` |
| country | `countries.other_names[].name` | `other` | `other_names` | `other_names[].id` |
| country | `countries.common_names[]` | `common` | `common_names` | `und` |
| country | `countries.native_names[key].official` | `native_official` | `native_names.official` | map key |
| country | `countries.native_names[key].common` | `native_common` | `native_names.common` | map key |
| country | `countries.demonyms.female` and `.male` | `demonym` | `demonyms` | `und` |
| country | `countries_aliases.alias` | `former_id` | `countries_aliases` | `und` |
| intblock | `intblocks.name` | `primary` | `name` | `und` |
| intblock | `intblocks.other_names[].name` | `other` | `other_names` | `other_names[].id` |
| intblock | `intblocks.acronyms[].value` | `acronym` | `acronyms` | `acronyms[].lang` |
| intblock | `intblocks_aliases.alias` | `former_id` | `intblocks_aliases` | `und` |
| trade_agreement | `trade_agreements.name` | `primary` | `name` | `und` |
| trade_agreement | `trade_agreements.other_names[].name` | `other` | `other_names` | `other_names[].lang` |
| trade_agreement | `trade_agreements.acronyms[].value` | `acronym` | `acronyms` | `acronyms[].lang` |
| trade_agreement | `intblocks_aliases.alias` | `former_id` | `intblocks_aliases` | `und` |

`lang` SHALL be the source language code in BCP 47 canonical case: the language subtag in lower case, a 4-letter script subtag in title case, a 2-letter region subtag in upper case, and other subtags in lower case. The build SHALL NOT otherwise change the code. A missing or blank source code SHALL give `und`. `name` SHALL be emitted exactly as stored, without case folding, accent removal or trimming.

#### Scenario: Names of a country

- **WHEN** the build derives `entity_names` for France
- **THEN** it has the rows (`country`, `FR`, `France`, `und`, `primary`, `name`), (`country`, `FR`, `République française`, `fr`, `native_official`, `native_names.official`) and (`country`, `FR`, `Francia`, `es`, `other`, `other_names`)

#### Scenario: Acronym with a language

- **WHEN** an intblock acronym is stored as `{lang: de, value: NAVO}` on `NATO`
- **THEN** `entity_names` has the row (`intblock`, `NATO`, `NAVO`, `de`, `acronym`, `acronyms`)

#### Scenario: Trade agreement translation

- **WHEN** a trade agreement stores `other_names` as `{lang, name}` pairs
- **THEN** each pair gives one `other` row whose `lang` is the pair's `lang`

#### Scenario: Language tag case

- **WHEN** an intblock stores an `other_names` entry with `id: zh-hant`
- **THEN** its row has `lang` `zh-Hant`

#### Scenario: Equal demonyms

- **WHEN** a country has the same female and male demonym
- **THEN** `entity_names` has one `demonym` row for it

#### Scenario: Field outside the source list

- **WHEN** a name appears only in `intblocks.includes[].name`, `blocktypes` or `trade_agreement_instruments`
- **THEN** `entity_names` has no row for it

### Requirement: Former identifiers in entity names

An alias in `intblocks_aliases` or `countries_aliases` with `reason` `renamed` or `merged` SHALL give one `former_id` row whose `name` is the alias and whose `entity_id` is the target. The `entity_kind` of an intblock alias row SHALL follow `target_dataset`: `intblock` for `intblocks`, `trade_agreement` for `trade_agreements`. A country alias whose target is an alpha-3 code SHALL be resolved to the country `code` through `countries.iso3code`. Aliases with `reason` `disambiguated`, `moved` or `retired` SHALL give no row.

#### Scenario: Merged intblock id

- **WHEN** `intblocks_aliases` maps `USAN` to `UNASUR` with reason `merged`
- **THEN** `entity_names` has the row (`intblock`, `UNASUR`, `USAN`, `und`, `former_id`, `intblocks_aliases`)

#### Scenario: Alpha-3 country alias

- **WHEN** `countries_aliases` maps `KSV` to `XKX` with reason `renamed`
- **THEN** `entity_names` has a `former_id` row `KSV` for the country `XK`

#### Scenario: Disambiguated id skipped

- **WHEN** `intblocks_aliases` maps `CAF` to `CAFBANK` with reason `disambiguated`
- **THEN** `entity_names` has no `former_id` row named `CAF`

#### Scenario: Moved id skipped

- **WHEN** an alias has reason `moved` and the same id as its target in `trade_agreements`
- **THEN** `entity_names` has no `former_id` row for it
