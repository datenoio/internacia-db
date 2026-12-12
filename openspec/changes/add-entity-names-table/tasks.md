## 0. Approval gate

- [ ] 0.1 Obtain maintainer approval for `add-entity-names-table`
- [ ] 0.2 Resolve the open questions in `design.md` (codes as names; CSV, JSONL and Hugging Face copies)

## 1. Derivation and schema

- [ ] 1.1 Add `get_entity_names_schema()` to `internacia_builder/schemas.py`: six non-null string columns in the order of the spec
- [ ] 1.2 Add `internacia_builder/entity_names.py` with `build_entity_name_rows(countries, intblocks, trade_agreements, intblock_aliases, country_aliases)`: the source mapping, BCP 47 case canonicalization of `lang`, `und` for a missing code, blank names skipped, alias rules (`renamed` and `merged` only, `target_dataset`, alpha-3 targets through `iso3code`), duplicates dropped, rows sorted by the primary key
- [ ] 1.3 Unit tests in `tests/test_entity_names.py` for every scenario of "Entity name sources" and "Former identifiers in entity names", on small in-memory fixtures

## 2. Export and contract

- [ ] 2.1 Call the derivation in `internacia_builder/build.py`; write `entity_names.parquet` when Parquet is requested and pass the rows to `create_duckdb_database` as an `entity_names` table
- [ ] 2.2 Add the `entity_names` resource to `write_datapackage` in `internacia_builder/export.py`
- [ ] 2.3 Add the table to `contract.TABLES` (primary key, foreign key from `entity_id` with a note per `entity_kind`) and the open enums `entity_kind`, `name_type` and `source_field` to `_enums`; regenerate the committed `data/datasets/contract.json`
- [ ] 2.4 Extend `tests/test_contract.py` for the table entry and its enums
- [ ] 2.5 Cover both formats in `scripts/check_generated_artifacts.py`: Parquet and DuckDB rows each equal a fresh derivation from the sources
- [ ] 2.6 Bump the contract to 5.4 (MINOR) through the release train (at release time)

## 3. Documentation

- [ ] 3.1 Add an `entity_names` row to the canonical views and reference tables of `docs/data-contract.md`, with the meaning of `und` and of each `name_type`
- [ ] 3.2 Add the recipe "Look up an entity by any name" to `docs/query-examples.md`, with the `Mercosul`, `Côte d'Ivoire` and `Congo` lookups and a note on ambiguous names; assert the id sets in `tests/test_documented_queries.py`
- [ ] 3.3 Replace the "search across `name`, `common_names`, …" advice in `docs/ai-consumers.md` and the matching advice in `docs/agents/query.md` with a pointer to `entity_names`
- [ ] 3.4 List `entity_names.parquet` in `docs/release-distribution.md`
- [ ] 3.5 Regenerate the agent shims (`scripts/generate_agent_shims.py`) and add `changelog.d/add-entity-names-table.md` (`### Added`)

## 4. Verification

- [ ] 4.1 Rebuild with a venv installed from `requirements-dev.txt`; run `scripts/check_generated_artifacts.py`, `scripts/check_reproducible_build.py`, `scripts/check_doc_counts.py` and `scripts/check_markdown_links.py`
- [ ] 4.2 Run both validators, `ruff check` and `pytest tests/`
- [ ] 4.3 Confirm that the schema hashes of all existing tables are unchanged in `contract.json`
