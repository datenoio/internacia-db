### Added

- `joined` dates on 1,999 roster entries, read on 2026-12-10:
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
    and bound by the Statute of the Tribunal).

  The reviewed values are in `data/schemas/includes_joined_depositaries.yaml` (written by
  `scripts/oneoff/apply_depositary_dates.py`).

### Fixed

- `UN`: Thailand's admission date is 1946-12-15, the date of General Assembly resolution 101 (I)
  given on the UN Member States page and in the UN Library list, not 1946-12-16.
