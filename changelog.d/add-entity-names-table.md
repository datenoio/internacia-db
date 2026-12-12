### Added

- `entity_names` table (`entity_names.parquet` and a table in `internacia.duckdb`): one row per
  name of every country, intblock and trade agreement, with `entity_kind`, `entity_id`, `name`,
  `lang`, `name_type` and `source_field`. It flattens `name`, `official_name`, `other_names`,
  `common_names`, `native_names`, `demonyms` and `acronyms`, and adds retired ids from the alias
  files as `former_id` rows (`renamed` and `merged` only), so entity linking needs one query.
  `lang` is the value's own language code in BCP 47 case, or `und` when the source has none.
  Listed in `contract.json` (open enums `entity_kind`, `name_type`, `source_field`) and
  `datapackage.json`; checked by `check_generated_artifacts.py`. Recipe: "Look up an entity by
  any name" in `docs/query-examples.md`.
