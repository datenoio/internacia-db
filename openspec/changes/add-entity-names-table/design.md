## Context

`entity_names` is a derived export: it adds no source data. It flattens name variants that already exist in `countries`, `intblocks`, `trade_agreements` and the two alias tables. Its consumers are entity linkers and fuzzy search (Dateno first), which need one query from a string to candidate entities. The figures below come from a prototype query over the 5.3.0 build (256 countries, 1,775 intblocks, 5,309 trade agreements).

| Entity kind | Name type | Rows |
|-------------|-----------|------|
| country | primary, official, other, common | 256, 253, 1,476, 333 |
| country | native_official, native_common | 320, 385 |
| country | demonym, former_id | 248, 2 |
| intblock | primary, other, acronym, former_id | 1,775, 8,415, 4,395, 5 |
| trade_agreement | primary, other, acronym | 5,309, 1,425, 548 |
| **total** | | **25,145** |

## Goals / Non-Goals

- Goals:
  - One table, one query, every name of every linkable entity.
  - Keep provenance: a consumer can see which column a name came from and weigh it.
  - Stable, documented semantics in `contract.json`, the same in Parquet and DuckDB.
- Non-Goals:
  - Changing source fields or their shapes.
  - Ranking, scoring or deduplicating candidates across entities. The table shows ambiguity; it does not resolve it.
  - A search index (FTS, trigram). Consumers build one on top if they need it.

## Decisions

### 1. A materialized table, not a view

The rows are built once in Python, in `internacia_builder/entity_names.py`, from the same in-memory rows the build already holds. The builder writes them to `entity_names.parquet` and loads them as a table into `internacia.duckdb`, as it does for `memberships`.

- A DuckDB view would give Parquet-only consumers nothing, and the build can write Parquet without DuckDB (`--formats parquet`).
- One derivation feeds both formats, so `check_generated_artifacts.py` can compare each format with a fresh derivation, as it does for `memberships`.
- Alternative considered: a view in `contract.VIEWS` plus a `COPY` of the view to Parquet. Rejected: it couples the Parquet export to the DuckDB export and needs a second code path when DuckDB is not built.

### 2. Columns and primary key

The primary key is `entity_kind`, `entity_id`, `source_field`, `lang`, `name`. `name_type` is a function of `entity_kind` and `source_field` (see the mapping in the spec), so it is not in the key. In the prototype the key is unique over all 25,145 rows.

`source_field` is in the key rather than `name_type` because it is the finer of the two. If a later change maps a second source field to an existing `name_type`, the key stays valid.

`demonyms.female` and `demonyms.male` share the `source_field` `demonyms`. In 5.3.0 they are equal for every country, so each country gets one demonym row.

### 3. `lang` is non-null, with `und` for an unknown language

`tests/test_contract.py` requires every primary key column to be non-null, and the key needs the language: `Francia` is the Spanish and the Italian name of FR in different rows. `und` is the BCP 47 tag for an undetermined language, so the column stays one vocabulary with no sentinel of our own. A filter `lang = 'fr'` excludes `und` rows, as it would exclude NULL.

- Alternative considered: nullable `lang` and no primary key. Rejected: every other table in the contract has a key, and `datapackage.json` derives `primaryKey` from it.
- Alternative considered: `zxx` (no linguistic content) for `former_id` rows. Rejected as one more special value with little use.

### 4. `lang` comes only from a per-value language code

Sources with a code per value: `other_names[].id` (countries, intblocks), `other_names[].lang` (trade agreements), `acronyms[].lang`, and the `native_names` map key. Every other source gets `und`.

The JSON Schemas describe `intblocks.name` and `trade_agreements.name` as English, and `common_names` and `demonyms` as English. The data does not always follow: `ALBA` and `AAMAC` have Spanish and French primary names. A wrong language tag misleads a linker more than `und` does.

The tag is put into BCP 47 canonical case and not otherwise changed: language subtag lower case, a 4-letter script subtag in title case, a 2-letter region subtag in upper case, other subtags lower case. In 5.3.0 this maps `zh-hant` to `zh-Hant`, `zh-cn` to `zh-CN` and `en-ca` to `en-CA`, and leaves `be-tarask`. Codes are not mapped between ISO 639-1 and ISO 639-3. The sources already use the shortest code (`language_codes.yaml` `key`), so `fr` and `fra` do not both occur.

### 5. No normalized match key

A `name_key` column (case-folded, accents removed) looks convenient. It would make the normalization part of the contract. Python (`unicodedata` NFKD plus `casefold()`) and DuckDB (`lower(strip_accents())`) differ: Python folds `ß` to `ss`, final `ς` to `σ` and the ligature `ﬁ` to `fi`, and DuckDB keeps all three. A key built in Python would then not equal a query string normalized in DuckDB. The recipe instead normalizes both sides with the same DuckDB function:

```sql
SELECT DISTINCT entity_kind, entity_id
FROM entity_names
WHERE lower(strip_accents(name)) = lower(strip_accents('Mercosul'))
ORDER BY ALL;
```

### 6. Which aliases become `former_id` rows

| `reason` | Rows | Why |
|----------|------|-----|
| `renamed`, `merged` | yes, on the target | The old id now means the target |
| `disambiguated` | no | The old id can be the live id of another entity: `CAF` and `ASF` are both current intblock ids |
| `moved` | no | The id did not change; only the dataset did (`trade_agreements`) |
| `retired` | no | No target |

`entity_kind` of an intblock alias row follows `target_dataset` (`intblocks` gives `intblock`, `trade_agreements` gives `trade_agreement`). A country alias target that is an alpha-3 code is resolved through `countries.iso3code`, so `KSV` (target `XKX`) becomes a `former_id` of `XK`. In 5.3.0 this gives 7 rows: `USAN`, `SOUCAPIPE`, `COMMLEARN`, `ABCZNZ` and `USCR` for intblocks, and `KV` and `KSV` for XK.

### 7. Names of linked records are kept twice

A trade agreement record linked to an intblock has no `name` of its own in YAML. The build fills it from the intblock. Both entities then have the same `primary` name, and the same holds for many acronyms. About 700 names are shared between an intblock and a trade agreement record in this way. The rows stay: they are true names of both entities, and `trade_agreements.intblock_id` links the two.

## Risks / Trade-offs

- **Size.** About 25,000 short rows, well under 1 MB as zstd Parquet. No risk to bundle size.
- **Ambiguity becomes visible.** About 900 names belong to more than one entity (`Congo` is CD and CG, `CIS` is the intblocks CIS and ISC). This is the point, but a naive consumer that takes the first match will pick wrongly. The recipe and `docs/ai-consumers.md` say so.
- **`und` reads as a language code.** A consumer that groups by `lang` sees `und` as a group. The data contract row says what it means.
- **Doc count drift.** The recipe asserts sets of ids, not row counts, so data pull requests do not have to update it.

## Migration Plan

Additive. No existing table, column or schema hash changes. Rollback is to remove the table from the build and the contract in a later MINOR release, after a deprecation entry in `contract.json` as the versioning policy requires.

## Open Questions

- **Codes as names.** Should `iso3code`, `ioc_code`, `fifa_code`, `fips_code` and the intblock and agreement ids become rows with a `code` name type? Dataset titles often contain `FRA` or `NATO`. Default in this proposal: no. Codes are already columns, and short codes collide with words and with each other (`CAF`, `CIS`).
- **More formats.** CSV, JSONL and the Hugging Face mirror. Default: Parquet and DuckDB only, as the request asked.
