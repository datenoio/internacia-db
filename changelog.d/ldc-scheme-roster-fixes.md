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
  - `TR-GSP-LDC`: Mongolia is added from 2018-08-10, when Presidential Decision No. 20 of 2018
    moved it to the list of least developed countries; the 2026 list C still has it. Cambodia,
    Kiribati and Comoros have no gap: the lists of 2017-09-16 (Decision No. 2017/10725),
    2018-01-01 (Decision No. 2017/11168) and 2018-08-10 all have them, which the PTA Database
    version as of 2018-06-29 omits. Samoa left on 2019-05-10, when Presidential Decision
    No. 1049 of 2019 moved it to the list of developing countries (was 2019-09-16). Cabo Verde
    and Maldives left no later than 2017-09-16 (was 2018-06-29), and Myanmar, South Sudan and
    Timor-Leste are beneficiaries no later than 2017-09-16 (was 2018-06-29).
  - `KG-LDC`: `ended` is 2015-08-12, when Law No. 173 of 2014 repealed the Law on the Customs
    Tariff No. 81 of 2006 (was 2016-10-10). `in_force` is 2006-04-22, when Law No. 81 entered
    into force (was 2006-03-29, the date it was adopted).
