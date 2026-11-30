### Added

- `validate_countries.py` and `validate_intblocks.py` fail on a mapping key that a YAML source
  file repeats, at any depth, in countries, intblocks and trade agreements
  (`DUPLICATE_YAML_KEY`, CRITICAL in `analyze-quality`). YAML keeps only the last value, so the
  first was lost without an error. A `git merge` can produce such a file without a conflict
  marker, for example when two branches each add a `links:` block. The new
  `internacia_builder.yaml_io.load_with_duplicate_keys` loads like `safe_load` and also returns
  the repeated keys with their line numbers.
