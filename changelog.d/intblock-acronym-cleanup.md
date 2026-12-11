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

- Intblock `acronyms` hold abbreviations only, under the right language; 394 records changed:
  - 514 full names and nicknames moved to `other_names` in the same language, 106 of
    which were already there (NATO 北大西洋公约组织, `Warsaw Pact`, `Paris Club`,
    `Convention on Wetlands`, the Nordic Council names); 372 of them are Chinese or
    Japanese;
  - 95 record ids copied into `acronyms` (`REFUGEECONVENTION`, `UN1958AGREEMENT`)
    removed, with the `acronyms` provenance entry of records left without acronyms;
  - 115 aliases of Wikidata's "nonprofit organization" item (`NGO`, `NPO`, `OSBL`,
    `НКО`, 非營利機構) removed from `UNDP`, `UNFPA`, `UNRWA`, `UNWOMEN` and `WFP`;
  - 13 values naming another entity removed, such as IMF 全球經濟展望 (World Economic
    Outlook) and ENMOD 特定常规武器公约 (the CCW);
  - 48 foreign acronyms under the wrong language removed where the record keeps them
    under the right one (`IMF` `FMI` under `en`, `NATO` `OTAN` under `en` and `ru`);
  - 86 language tags corrected from the script or from Wikidata, such as NATO 나토
    (`ko`), IMF 아이엠에프 (`ko`), the SAARC forms in Indian scripts and the national
    OSCE, UN and IMF acronyms that were tagged `en` or `ru`.
