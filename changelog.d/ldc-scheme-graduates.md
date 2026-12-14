### Changed

- LDC-only preference schemes in `data/trade_agreements/` now date the end of LDC treatment for
  countries that left the UN least developed countries category, from each grantor's own legal
  acts, checked on 2026-12-11. New or corrected `left` dates, each cited in a party `note` and in
  `provenance`:
  - `CA-GSP-LDCT`: Cabo Verde, Samoa, Vanuatu and Tuvalu 2025-01-01 (SOR/2023-208).
  - `CH-GSP-LDC`: Equatorial Guinea, Samoa and Vanuatu 2026-04-01 (AS 2025 93 and 251).
  - `CL-LDC`: Samoa 2017-06-29 (was 2020-10-06), Equatorial Guinea and Vanuatu 2024-04-23.
  - `EAEU-GSP-LDC`: Equatorial Guinea and Vanuatu 2021-10-12, Bhutan and Sao Tome and Principe
    2026-05-14 (EEC Council decisions 17/2021 and 24/2025).
  - `EU-GSP-EBA`: Samoa 2019-01-01, Equatorial Guinea 2021-01-01, Vanuatu 2025-01-01, and Cabo
    Verde 2012-01-01 (was 2014-01-01).
  - `IN-DFTP`: Maldives and Samoa 2016-05-19 (was 2017-06-22). Bhutan, Equatorial Guinea, Sao
    Tome and Principe and Vanuatu are removed: Notification No. 96/2008-Customs never listed them.
  - `IS-GSP`: Vanuatu, Bhutan, Sao Tome and Principe and Lao PDR at their UN graduation dates,
    because Act No. 76/2018 ties Iceland's scheme to the UN list. Senegal, South Sudan and
    Timor-Leste are added, and the Republic of the Congo is corrected to DR Congo.
  - `KR-LDC`: Cabo Verde 2009-01-01 (was 2012-01-01), Equatorial Guinea 2019-07-01 (was
    2020-07-08) and Vanuatu 2020-12-05.
  - `ME-LDC`: Maldives and Samoa 2017-02-14 (was 2017-02-06), Equatorial Guinea and Vanuatu
    2024-01-01, Bhutan 2025-01-01, Sao Tome and Principe 2026-01-01.
  - `NO-GSP-ZERO`: Equatorial Guinea and Vanuatu 2025-10-01, and Samoa 2019-01-01 (was
    2022-02-15). Wrong `left` dates are removed for Sao Tome and Principe and Angola, which are
    still in the LDC list.
  - `NZ-GSP-LDC`: Cabo Verde, Equatorial Guinea, Maldives, Samoa and Vanuatu 2023-10-01 (SL
    2023/140), and South Sudan is added (also to `NZ-GSP`).
  - `RU-GSP-2010-LDC`: Maldives and Samoa 2015-07-16, and South Sudan is added (also to
    `RU-GSP-2010`).
  - `TR-GSP-LDC`: Vanuatu no later than 2026-01-01.
  - `TW-LDC`: Samoa 2014-07-25, Equatorial Guinea 2017-07-28 (was 2019-01-01), Vanuatu
    2020-12-04, Bhutan 2023-12-13 and Sao Tome and Principe 2024-12-13. A wrong `left` date is
    removed for South Sudan, which has been listed since 2014-07-25.
- Graduates whose LDC treatment continues get a party `note` that says so, with the transition
  end where the grantor's act states one. This covers `AU-GSP-LDC`, `CN-LDC`, `KG-LDC`,
  `TJ-LDC`, `US-GSP-LDC`, and the open graduates of the schemes listed above. Wrong `left`
  dates are also removed for Lao PDR and Tuvalu in `CH-GSP-LDC`, which have been listed in
  every version since 2007, and South Sudan is added there from 2026-04-01.
