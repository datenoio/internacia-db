### Added

- `joined` dates on 3,841 roster entries, read on 2026-12-10:
  - `UNGA` and `ICJ`: the Date of Admission on the UN Member States page (every Member is a
    member of the General Assembly and a party to the Statute of the Court);
  - `NPT`, `BWC` and `OUTERTREATY`: the earliest deposit of an instrument of ratification,
    accession or succession with any of the three depositary governments, from the UNODA
    Treaties Database (the DPRK keeps its `former_member` entry on `NPT`);
  - `WIPO`: the date the WIPO Convention entered into force for each Member (WIPO Lex);
  - `IMF`: the effective date of membership from the IMF's list of members' date of entry
    (for Poland and Indonesia, the date of readmission);
  - `ICAO`: the deposit of the instrument of ratification of, or notification of adherence to,
    the Chicago Convention, from ICAO's list of parties;
  - `OPCW`: the date the Chemical Weapons Convention entered into force for the state, from the
    OPCW Member State pages;
  - `ISA_SEABED` and `ITLOS`: the deposit dates for the Convention on the Law of the Sea from the
    UN Treaty Collection, the same as on `UNCLOS` (every State Party is a member of the Authority
    and bound by the Statute of the Tribunal);
  - `WHO`: the acceptance of the Constitution, or its definitive signature, from the UN Treaty
    Collection (the United States, Argentina and Yemen are held without a date);
  - `UNWTO`: the admission year from the UN Tourism Member States page;
  - `CITES`, `RAMSAR` and `CMS`: the deposit of the instrument; `PCA`: the earlier entry into
    force of the 1899 and 1907 Conventions; `UNESCO`, `WMO`, `IRENA`, `ITSO` and `IOM`: the entry
    into force for the state; all from the party tables of the Treaty Database of the
    Netherlands. A few members those tables lack or date from an earlier membership stay
    without a date.

  The reviewed values are in `data/schemas/includes_joined_depositaries.yaml` (written by
  `scripts/oneoff/apply_depositary_dates.py`).

- Roster entries from the Treaty Database of the Netherlands: Guinea-Bissau on `CITES`
  (accession 1990), Somalia on `PCA` (2026), Madagascar and the Syrian Arab Republic on `IRENA`
  (2026). Argentina's withdrawal from IRENA, in effect on 31 December 2026, is noted on its entry.

### Fixed

- `UN`: Thailand's admission date is 1946-12-15, the date of General Assembly resolution 101 (I)
  given on the UN Member States page and in the UN Library list, not 1946-12-16.
