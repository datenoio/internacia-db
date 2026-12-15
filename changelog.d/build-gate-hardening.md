### Changed

- The build writes into a fresh `.staging-*` folder inside the output directory and moves
  the files into place only when it succeeds. `SHA256SUMS` and the manifests now list only
  the files of that build, not files left from an earlier build, other formats or the
  operating system (`.DS_Store`). A failed build leaves the previous output in place.
- The build loads `data/countries/` with the validator's pattern (`*.yaml`, not recursive),
  so it cannot export a country file the validator never checked.
- Archived nine completed OpenSpec changes: `add-desta-catalogue-links`,
  `add-dta-catalogue-links`, `add-edit-catalogue-links`, `add-gptad-catalogue-links`,
  `add-investment-and-trade-relations-types`, `add-suspended-trade-agreement-status`,
  `add-trade-agreement-provisional-application`, `add-trade-relations-walk` and
  `add-unctad-bit-walk`.

### Removed

- Unused intblock validator helpers (`validate_schema`, `check_duplicate_ids`,
  `validate_blocktypes`, `validate_filename_ids`, `validate_directory_alignment`,
  `validate_partof_refs`, `validate_lifecycle`, `validate_scope_category`,
  `validate_scope_category_semantics`, `validate_aliases`, `load_json`, `load_yaml`) from
  `internacia_builder.validate.intblocks`. The build never called them, and they had
  drifted from the rules it runs. Their tests now go through the registry rules the
  validator runs.

### Fixed

- A `data/blocktypes/blocktypes.yaml` that is empty or not a list stops validation and the
  build. Before, the build wrote empty blocktype exports and the unknown-blocktype check
  was switched off.
- The `last_verified` gate reports an error when `git` cannot list the records changed
  since the comparison base, instead of treating the failure as "no changes". When there
  is no comparison base, the validator says on stderr that it skipped the gate.
- A `SOURCE_DATE_EPOCH` that is set but is not a whole number of seconds stops the build.
  Before, the build used the current time and was silently not reproducible.
