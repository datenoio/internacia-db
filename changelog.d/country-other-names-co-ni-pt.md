### Fixed

- `CO` (Colombia), `NI` (Nicaragua) and `PT` (Portugal) have `other_names` in the six UN
  official languages, like every other ISO 3166-1 country. Before, they had none, so
  `client.countries.normalize` could not find them by an Arabic, Chinese, French, Russian or
  Spanish name. The names are the Wikidata labels (`zh-hans` for Chinese), checked against the
  UN M49 names on 2026-12-11. The December 2025 import read the labels through `wikidata_id`,
  which these three records did not have yet. `tests/test_country_other_names.py` now fails when
  an ISO 3166-1 country lacks a name in any of the six languages.
