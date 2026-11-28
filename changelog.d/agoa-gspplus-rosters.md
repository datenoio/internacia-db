### Changed

- `AGOA` lists the 11 countries whose designation as a beneficiary sub-Saharan African country
  was terminated from 2015 to 2024 (Burkina Faso, Burundi, Cameroon, the Central African
  Republic, Ethiopia, Guinea, Mali, Niger, Seychelles, South Sudan and Uganda) as recipients with
  a `left` date, the date each termination took effect. Seven current recipients that were
  designated again (the Democratic Republic of the Congo, Gabon, The Gambia, Guinea-Bissau,
  Madagascar, Mauritania and Eswatini) get a `joined` date. All dates come from the presidential
  proclamations in the Federal Register, checked on 2026-11-28, and each entry's `note` names
  them. The trade agreements registry exports the 11 as `former_party` beneficiaries.
- `GSPPLUS` covers GSP+ under Regulation (EU) No 978/2012 since 1 January 2014. It lists the nine
  countries removed from its Annex III (Armenia, Costa Rica, Ecuador, El Salvador, Georgia,
  Guatemala, Panama, Paraguay and Peru) as recipients with a `left` date, and every recipient
  gets the date it entered Annex III. All dates come from the Commission delegated regulations
  on EUR-Lex. El Salvador, Guatemala and Panama held GSP+ from 28 February 2014 to 1 January 2016,
  which the WTO PTA Database does not show.
- `membership_count` may also count only the current entries of `includes`, those with no
  `left` date, so a preference scheme that lists former recipients keeps its count of current
  beneficiaries (`MEMBERSHIP_COUNT_MISMATCH`).
