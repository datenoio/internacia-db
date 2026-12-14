### Added

- `joined` dates on 3,562 roster entries of 21 treaties deposited with the UN Secretary-General,
  read on 2026-12-10 from the participant tables of the UN Treaty Collection status pages:
  `VIENNACONVENTION`, `MONTREALPROTOCOL`, `BASEL`, `UNFCCC`, `KYOTOPROTOCOL`, `PARISAGREEMENT`,
  `CBD`, `CARTAGENAPROTOCOL`, `NAGOYAPROTOCOL`, `UNCCD`, `PIC`, `POPS`, `UNCLOS`, `CWC`,
  `APMINEBANCONVENTION`, `ATT`, `CCM`, `BBNJ`, `REGISTRATIONCONVENTION`, `IFAD` and `IMO`. The
  date is the deposit of the instrument of ratification, acceptance, approval, accession, formal
  confirmation or succession. The reviewed values are in `data/schemas/includes_joined_untc.yaml`
  (written by `scripts/oneoff/apply_untc_status_dates.py`).
- `joined` dates on 372 more entries from the same source: `TPNW`, `COMMONFUND` (including its eight
  regional organization members), `ITTO`, `OIS`, `IGC` and `IOOC`. For the commodity agreements that
  can be applied provisionally (`ITTO`, `OIS`, `IGC`, `IOOC`), the date is the earlier of the
  notification of provisional application and the definitive instrument. Senegal on `IGC` has no
  row in the table and stays without a date.
- `joined` dates on 222 more entries, read on 2026-12-11 from the same source: `AFDB` (the Khartoum
  Agreement for the regional members, the Agreement as amended for the non-regional members),
  `ADB`, `CDB`, `SOUTHCENTRE` and `AIBD`. Members with no row in the tables stay without a date:
  Eritrea and the United Arab Emirates on `AFDB`, the 20 members of `ADB` admitted from 1991 on
  and Taipei,China, Anguilla on `CDB`, and the 14 states that the South Centre lists as Members
  although they only signed its Agreement. On `ADB`, the recorded years of Israel and Niue became
  full dates.
- `joined` dates on the 28 parties to the Agreement on the establishment of the International
  Vaccine Institute (`IVI`, IX-3), read on 2026-12-11. The 16 states that only signed it, and the
  World Health Organization, stay without a date.
- Parties that the status tables list and the records lacked: 22 on `BBNJ` (new ratifications in
  2026), 7 on `CBD`, 5 on `PARISAGREEMENT`, 4 on `KYOTOPROTOCOL`, 2 on `NAGOYAPROTOCOL`, and 1 each
  on `MONTREALPROTOCOL`, `CARTAGENAPROTOCOL` and `PIC`. They include the Cook Islands, Niue,
  Guinea-Bissau, the State of Palestine and the Holy See, and the European Union on
  `KYOTOPROTOCOL` and `CBD`.
- Former parties with `joined` and `left`: Canada on `KYOTOPROTOCOL` (withdrawal in effect on
  2012-12-15) and Australia on `IFAD` (2007-07-31).

### Changed

- `ITTO`: the United States is a `former_member` (`joined` 2007-04-27, `left` 2026-10-21, the day its
  withdrawal took effect); `membership_count` 75.
- `PARISAGREEMENT`: the United States is a `former_member` (`joined` 2021-01-20, `left`
  2026-01-27, the day its withdrawal took effect).
- `SOUTHCENTRE`: Ecuador is a `former_member` (`joined` 2011-09-15, `left` 2026-07-27, the day its
  withdrawal took effect); `membership_count` 54, as on the South Centre's list of Member Countries.
- `membership_count` of the records with roster corrections follows the current parties:
  `BBNJ` 125, `PARISAGREEMENT` 194, `CBD` 196, `KYOTOPROTOCOL` 192, `MONTREALPROTOCOL` 198,
  `CARTAGENAPROTOCOL` 174, `NAGOYAPROTOCOL` 144, `PIC` 169.

### Fixed

- `BBNJ` listed the Democratic Republic of the Congo (`CD`) as a party. The party is the Congo
  (`CG`, ratification of 2025-08-05).
- `ITTO` listed the European Union under `EUU`, the id of the World Bank's EU aggregate, instead of
  `EU`.
