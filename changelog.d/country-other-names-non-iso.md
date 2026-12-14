### Fixed

- `AN` (Netherlands Antilles), `JG` (Channel Islands), `XA` (Abkhazia), `XK` (Kosovo), `XN`
  (Artsakh), `XS` (South Ossetia) and `XT` (Transnistria) have `other_names` in the six UN
  official languages. Before, these records outside ISO 3166-1 had none, so
  `client.countries.normalize` could not find them by a name in Arabic, Chinese, French,
  Russian or Spanish. The names are Wikidata labels (`zh-hans` for Chinese). Where a label
  is formal and the English name is short, the alias in the same register is used instead
  (for example Russian `Косово`, not `Республика Косово`). They were checked on 2026-12-11
  against CLDR (`XK`), the World Bank (`JG`, `XK`), the UNBIS Thesaurus (`AN`) and the six
  language versions of UN documents A/RES/80/264 (`XA`, `XS`) and A/61/785 (`XT`). No UN
  source names `XN`. The provenance notes list the differences that remain. `tests/test_country_other_names.py`
  now covers every country record, not only ISO 3166-1 ones.
