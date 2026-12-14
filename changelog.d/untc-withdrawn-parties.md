### Fixed

- Thirteen treaty parties that the UN Treaty Collection status pages show as withdrawn were still
  recorded as `member` or were missing. They are now `former_member` with `left` set to the date
  the withdrawal or denunciation took effect, a note with the notification and effect dates, and
  provenance to the UNTC end notes, checked on 2026-12-14:
  - `VCDROP`/US (notified 12 October 2018) and `VCCROP`/US (notified 7 March 2005). Neither
    protocol has a withdrawal clause and the depositary gives no date of effect, so `left` is the
    date of receipt. `VCCROP`/US `joined` is corrected from the 1963 signature to the 1969
    ratification.
  - `ICCPROP1`: BY (effective 2023-02-08) and JM (effective 1998-01-23, three months after the
    1997 notice under article 12(1)).
  - `STATELESS1954`/MG (1966-04-02), `TOURING`/SG (2001-02-03), `LUSAKA`/UG (2021-09-10) and
    `AARHUS`/BY (2022-10-24).
  - `FOODASSIST`/PS: the withdrawal took effect at the end of 2018, so `left` is 2019-01-01.
  - `NATIONALITYMARRIED`: GB (1982-12-24), NL (1993-01-16) and LU (2008-07-12).
  - `KYOTOPROTOCOL`/CA: added as `former_member`, ratified 2002-12-17, withdrawal effective
    2012-12-15.
- `membership_count` now gives the current number of country parties for `VCDROP`, `TOURING`,
  `FOODASSIST`, `NATIONALITYMARRIED`, `LUSAKA` and `AARHUS`, matching the UNTC party counts.
