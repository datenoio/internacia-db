### Added

- `EU`: the United Kingdom as a `former_member`, from `1973-01-01` (the 1972 accession treaty
  entered into force) to `2020-02-01` (the Withdrawal Agreement entered into force; the UK was
  a member until 31 January 2020). Dates are from EUR-Lex.
- `COMMONWEALTH`: Zimbabwe as a `former_member`, from `1980-04-18` to `2003-12-07`, when it
  withdrew with immediate effect after the Abuja CHOGM.

### Fixed

- The EU recipes in the SQL, Polars, R and Observable query examples now exclude
  `former_member` rows, so they keep returning the 27 current members.
