### Added

- `trade_agreements.desta_id`: the number of the agreement's base treaty in the DESTA (Design
  of Trade Agreements) list of treaties, the key of the DESTA files. Set on 709 records by
  `scripts/oneoff/apply_desta_ids.py` from the 2026-11-23 match (`high` and `medium` rows, 18
  of the 90 ambiguous rows after review on 2026-11-28) and from the `desta_id` provenance entries
  of the records the DESTA walk added, which the field replaces. The 1992 ASEAN FTA maps to
  `AFTA-CEPT` and ATIGA to `AFTA`. Accessions, withdrawals, protocols, consolidated versions and
  negotiations map to no record (OpenSpec change `add-desta-catalogue-links`).
- `trade_agreements.edit_uuid`: the uuid of the agreement's EDIT (Electronic Database of
  Investment Treaties) document. Set on 3,902 records by `scripts/oneoff/apply_edit_uuids.py`
  from the 2026-11-23 match (the 10 low-confidence rows checked by hand), the EDIT `treaty_text`
  links that later walks added, and `AfCFTA`, `CISFTASERVICES`, `EAEU` and `EAEUVN`, which also
  get their EDIT `treaty_text` link (OpenSpec change `add-edit-catalogue-links`). 48 records
  share 18 uuids, all with the same date of signature: the successor-state records of one
  treaty of Czechoslovakia, the USSR, Yugoslavia or Serbia and Montenegro, and the bilateral
  records of the Chile - Central America and Mexico - Northern Triangle FTAs.

### Changed

- The validator reports a `desta_id` set on two records as `DUPLICATE_IDENTIFIER`, and warns
  when one `edit_uuid` is on records with different dates of signature (`SHARED_EDIT_UUID`).
