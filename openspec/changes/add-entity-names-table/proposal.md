# Change: Add an `entity_names` table with every name variant of every entity

## Why

Dateno uses Internacia DB for entity linking, so name recall matters most. Today the name variants of one entity are spread over 14 columns. Eight of them are nested, in six different shapes:

| Table | Column | Shape |
|-------|--------|-------|
| `countries`, `intblocks`, `trade_agreements` | `name` | `VARCHAR` |
| `countries` | `official_name` | `VARCHAR` |
| `countries`, `intblocks` | `other_names` | `STRUCT(id, name)[]` (`id` is a language code) |
| `trade_agreements` | `other_names` | `STRUCT(lang, name)[]` |
| `intblocks`, `trade_agreements` | `acronyms` | `STRUCT(lang, value)[]` |
| `countries` | `native_names` | `MAP(VARCHAR, STRUCT(official, common))` |
| `countries` | `common_names` | `VARCHAR[]` |
| `countries` | `demonyms` | `STRUCT(female, male)` |
| `intblocks_aliases`, `countries_aliases` | `alias` | one row per retired id |

A lookup of one string against all of them needs a `UNION ALL` of about 15 branches, each with its own `UNNEST`, map access or join. Every consumer writes it again, and the versions drift: `docs/ai-consumers.md` tells agents to search four of these columns, the cookbook shows one. The language code also differs in name (`id` or `lang` or a map key) and in case (`zh-Hant` and `zh-hant` both occur in `intblocks.other_names`).

A project review on 2026-12-10 proposed one flat names table as the top consumer-facing feature. A prototype over the 5.3.0 build gives about 25,000 rows. About 900 names belong to more than one entity, for example `Congo` (CD, CG) and `Mercosul` (the MERCOSUR intblock and the MERCOSUR trade agreement record). A consumer needs that to be visible in one query, too.

## What Changes

- **New derived table `entity_names`**, one row per distinct name value of an entity per source field:

  | Column | Type | Null | Meaning |
  |--------|------|------|---------|
  | `entity_kind` | string | no | `country`, `intblock` or `trade_agreement` (open enum) |
  | `entity_id` | string | no | `countries.code`, `intblocks.id` or `trade_agreements.id` |
  | `name` | string | no | The name as stored in the source, not case-folded or trimmed |
  | `lang` | string | no | BCP 47 tag from the source value's own language code, in canonical case; `und` when the source value has no language code |
  | `name_type` | string | no | `primary`, `official`, `other`, `common`, `acronym`, `native_official`, `native_common`, `demonym` or `former_id` (open enum) |
  | `source_field` | string | no | The column the value came from, for example `other_names` or `native_names.official` (open enum) |

  Primary key: `entity_kind`, `entity_id`, `source_field`, `lang`, `name`. Rows are sorted by the primary key. Blank and missing names produce no row.
- **Refinements to the column list in the request:**
  - `lang` is non-null and uses the BCP 47 tag `und` (undetermined) instead of NULL, so that it can be part of the primary key (the contract requires non-null key columns). See `design.md`.
  - `lang` is taken only from a per-value language code. Fields that have none (`name`, `official_name`, `common_names`, `demonyms`, aliases) get `und`, even where the JSON Schema says the field is English, because some primary names are not English (`ALBA`: "Alianza Bolivariana para los Pueblos de Nuestra América").
  - A `demonym` name type is added for `countries.demonyms`, so that consumers can drop demonyms with one filter.
  - No normalized match key. Consumers normalize both sides of a match with the same function (`lower(strip_accents(name))` in DuckDB). See `design.md`.
- **Former ids.** Aliases with `reason` `renamed` or `merged` become `former_id` rows of their target. A country alias whose target is an alpha-3 code (`KSV` → `XKX`) is resolved to the alpha-2 `code` through `iso3code`. Aliases with reason `disambiguated` (the old id may now name a different entity, as `CAF` and `ASF` do), `moved` (the id is unchanged) and `retired` (no target) produce no row.
- **Export.** `entity_names.parquet` and an `entity_names` table in `internacia.duckdb`, built from the same in-memory rows. Listed in `contract.json` (columns, primary key, foreign key with a note per `entity_kind`, open enums `entity_kind`, `name_type` and `source_field`) and in `datapackage.json`. `scripts/check_generated_artifacts.py` checks that both formats equal a fresh derivation from the sources.
- **Documentation.** A row in the canonical views and reference tables of `docs/data-contract.md`; a cookbook recipe "Look up an entity by any name" in `docs/query-examples.md`, asserted by `tests/test_documented_queries.py`; the entity linking advice in `docs/ai-consumers.md` and `docs/agents/query.md` points to the table; a changelog fragment.
- **Not in scope.**
  - Codes as names (`iso3code`, `ioc_code`, `fifa_code` and the intblock and agreement ids themselves). See the open questions in `design.md`.
  - Names of `blocktypes` and `trade_agreement_instruments`, which are not linkable entities, and `includes[].name`, which is a display label.
  - Changes to any source YAML, JSON Schema or existing export column. The five shapes stay as they are.
  - CSV, JSONL and Hugging Face mirror copies of the table. They can follow in a later MINOR release.

## Impact

- Affected specs: `dataset-release` (new export requirements) and `contributor-docs` (new recipe requirement). No existing requirement changes.
- Affected code:
  - new `internacia_builder/entity_names.py` (row derivation);
  - `internacia_builder/schemas.py` (`get_entity_names_schema`), `export.py` (DuckDB table, datapackage resource), `build.py`, `contract.py` (table entry and enums);
  - `scripts/check_generated_artifacts.py`;
  - tests: a new `tests/test_entity_names.py`, plus `tests/test_contract.py` and `tests/test_documented_queries.py`.
- Affected exports: one new table and one new Parquet file. Existing tables, columns and schema hashes are unchanged.
- Affected documentation: `docs/data-contract.md`, `docs/query-examples.md`, `docs/ai-consumers.md`, `docs/agents/query.md`, `docs/release-distribution.md`, the generated agent shims, and `changelog.d/add-entity-names-table.md`.
- Versioning: MINOR (additive: a new table). Ships in the next minor release (contract 5.4).
