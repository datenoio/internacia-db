### Added

- Report-only quality rule `acronym form` in `analyze-quality`: `ACRONYM_SCRIPT_MISMATCH`
  flags an intblock acronym written in a script its `lang` does not use, and
  `ACRONYM_LOOKS_LIKE_NAME` flags one shaped like a full name. It does not run in the
  validators (OpenSpec change `add-acronym-form-advisory`).

### Changed

- Wikidata enrichment (`scripts/enrich_intblocks.py`) takes an alias written without
  letter case (Chinese, Arabic) as an acronym only up to four characters; longer ones
  are names.

### Fixed

- Intblock `acronyms` hold abbreviations only, under the right language; 401 records changed:
  - 517 full names and nicknames moved to `other_names` in the same language, 108 of
    which were already there (NATO 北大西洋公约组织, `Warsaw Pact`, `Paris Club`,
    `Convention on Wetlands`, RAMSAR `Ramsar`, QSD `Quad`, the Nordic Council names); 372 of them are Chinese or
    Japanese. Chinese ones follow the Simplified rule (`normalize-intblock-chinese-names`):
    18 Traditional names take a Simplified form found in Wikidata (`zh-hans`, `zh-cn`) or
    as a zh.wikipedia title, and 111 with no Simplified source are dropped;
  - 95 record ids copied into `acronyms` (`REFUGEECONVENTION`, `UN1958AGREEMENT`)
    removed, with the `acronyms` provenance entry of records left without acronyms;
  - 115 aliases of Wikidata's "nonprofit organization" item (`NGO`, `NPO`, `OSBL`,
    `НКО`, 非營利機構) removed from `UNDP`, `UNFPA`, `UNRWA`, `UNWOMEN` and `WFP`;
  - 14 values naming another entity removed, such as IMF 全球經濟展望 (World Economic
    Outlook), ENMOD 特定常规武器公约 (the CCW) and NDB `БРИКС`;
  - 48 foreign acronyms under the wrong language removed where the record keeps them
    under the right one (`IMF` `FMI` under `en`, `NATO` `OTAN` under `en` and `ru`);
  - 172 language tags corrected from the script or from Wikidata labels, aliases and
    short names (P1813), such as NATO 나토 (`ko`), the SAARC forms in Indian scripts
    and the national acronyms tagged `en` or `ru` on `IMF` (`XVF` to `tt`, `ММФ` to
    `sr`), `PACE`, `OSCE`, `IBRD`, `AFUNION` and `NAM`.
