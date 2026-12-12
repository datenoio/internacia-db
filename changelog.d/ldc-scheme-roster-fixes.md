### Fixed

- Roster errors in LDC-only preference schemes in `data/trade_agreements/` that are not about
  UN LDC graduates, corrected from each grantor's own legal acts, checked on 2026-12-11. Each
  change is cited in a party `note` and in `provenance`:
  - `IN-DFTP`: Angola, Djibouti, Kiribati, Mauritania, Nepal, Solomon Islands, South Sudan and
    Tuvalu are removed, because no notification ever inserted them in the Schedule to
    Notification No. 96/2008-Customs. Each remaining beneficiary's `in_force` is now the date
    of the notification that inserted it, from 2008-08-13 (Cambodia, Tanzania) to 2023-12-29
    (DR Congo), instead of 2008-08-13 for all.
  - `CH-GSP-LDC`: Côte d'Ivoire leaves on 2026-04-01, when the debt-relief column of Annex 1
    to the Ordinance on tariff preferences was abolished (AS 2025 93 and 251).
  - `NO-GSP-ZERO`: Kenya and Tajikistan leave on 2023-01-01, when they moved to the
    lower-middle-income list (FOR-2022-12-19-2288).
  - `KR-LDC`: Nigeria is removed. Korea's annexes for 2009 to 2014 list Niger, not Nigeria, so
    Niger is a beneficiary from 2000-01-01 without a gap.
  - `EAEU-GSP-LDC`: Syria is added from 2020-03-11 (EEC Council Decision No. 122 of 2019).
  - `TR-GSP-LDC`: beneficiary dates now come from Türkiye's own GSP lists (the annual annexes
    to the Import Regime Decision from 2009 to 2026 and the decisions of 2017, 2018 and 2019
    that replaced them during the year). The open roster equals list C (least developed
    countries) on every list date checked, except Myanmar in 2009-2013, when a footnote
    suspended its concessions. Mongolia is added from 2019-05-10, with an earlier
    stint from 2018-08-10 to 2019-01-01. Cambodia, Kiribati, Comoros and Timor-Leste have no
    gap or late start; the PTA Database versions omitted them. Myanmar and South Sudan start on
    2014-01-01 (was 2018-06-29). Cabo Verde left on 2013-01-01 and Maldives on 2014-01-01 (both
    were 2018-06-29), Samoa on 2019-01-01 (was 2019-09-16) and Vanuatu on 2025-01-01 (was
    2026-01-01).
  - `KG-LDC`: `ended` is 2015-08-12, when Law No. 173 of 2014 repealed the Law on the Customs
    Tariff No. 81 of 2006 (was 2016-10-10). `in_force` is 2006-04-22, when Law No. 81 entered
    into force (was 2006-03-29, the date it was adopted).
