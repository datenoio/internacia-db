#!/usr/bin/env python3
"""One-off: write ``desta_id`` to the trade agreements registry (OpenSpec ``add-desta-catalogue-links``).

Sources, in order:

1. ``docs/history/desta-match-2026-11-23.csv``, the DESTA v2.3 walk of 2026-11-23: every
   ``high`` and ``medium`` row, with ``RENAMED`` for the two records merged or renamed since
   the walk and ``CORRECTED`` for the one whose record was split since;
2. ``REVIEWED``: the ``low`` (ambiguous) rows checked by hand on 2026-11-28 against the
   records on ``main``. A row maps only when one record is the same instrument (same parties,
   signed in DESTA's year) and no other DESTA number claims it; the other 72 map to no record
   (a revision, protocol or second text of a record that keeps the closer number, or an
   agreement the registry lacks);
3. the ``desta_id`` provenance entries of the records that the walk added (``import_desta.py``):
   the number moves into the field and the entry is removed, since catalogue ids carry no
   provenance.

The script stops if a number lands on two records or a record gets two numbers. It changes no
status, date, party or verification level. ``desta_id`` goes after the record's other
single-line catalogue ids, keeping the file's layout.

Usage: python scripts/oneoff/apply_desta_ids.py [--write]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "docs/history/desta-match-2026-11-23.csv"
RECORDS = ROOT / "data/trade_agreements"
_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

# Records of the 2026-11-23 match that were merged or renamed since.
RENAMED = {
    "BRGY": "BRGYKN",  # AAP.A25TM 38 (Brazil, Guyana, Saint Kitts and Nevis): the ALADI import kept the SICE id
    "COMX": "G-3",  # the duplicate WTO record of the Group of Three FTA, merged into G-3
}
# DESTA number -> (record, reason): matched rows whose record was split since the walk.
CORRECTED = {
    "64": ("AFTA-CEPT", "the 1992 CEPT agreement (WTO RTA 126) is now its own record; AFTA is ATIGA (2009)"),
}

# DESTA number -> (record, reason): ambiguous rows that one record matches, checked by hand.
REVIEWED = {
    "17": ("EUDZ", "the 2002 Euro-Mediterranean Association Agreement; DESTA 16 is the 1976 Cooperation Agreement"),
    "69": ("AFTA", "the ASEAN Trade in Goods Agreement (ATIGA) of 2009, in force 2010; not AIFTA"),
    "47": ("ARUY-AUTO","ACE 57 of 2003, the only Argentina-Uruguay agreement signed that year"),
    "81": ("AUPG-1976", "the 1976 Agreement on Trade and Commercial Relations (PATCRA); DESTA 80 is the 1991 FTA"),
    "492": ("INNP-2009", "the revised Treaty of Trade of 2009; DESTA 491 is the 1991 treaty"),
    "605": ("MERCOSURMX-AUTO", "ACE 55, the MERCOSUR-Mexico automotive agreement of 2002"),
    "613": ("MXPA-A25TM14", "AAP.A25TM 14 of 1985, in force 1986"),
    "683": ("TNTR", "the FTA signed on 2004-11-25; TNTR-CEPA is an ARIC entry for a proposal"),
    "767": ("MXPE-ACE8", "ACE 8 of 1987"),
    "771": ("PETH", "the only Peru-Thailand agreement: DESTA dates it by the 2005 framework agreement"),
    "810": ("EUANDEAN", "the EU trade agreement with Colombia and Peru (2012), Ecuador acceding"),
    "871": ("EUMERCOSUR", "the only EU-MERCOSUR agreement record"),
    "944": ("GCCNZ", "the only GCC-New Zealand agreement record"),
    "948": ("GCCPK", "the GCC-Pakistan FTA concluded in 2023, not the 2004 framework agreement GCCPK-FA"),
    "979": ("EUPACIFICEPA", "the interim EPA with Fiji and Papua New Guinea (2009)"),
    "1062": ("EUESAEPA", "the interim EPA with the Eastern and Southern Africa States (2009)"),
    "1081": ("AUGB-TRA", "the United Kingdom-Australia Trade Agreement of 1957"),
    "1095": ("JPUS", "the U.S.-Japan Trade Agreement of 2019, not the digital or framework agreement"),
}

# Single-line catalogue ids, in record order; desta_id goes after the last one present.
CATALOGUE_KEYS = ("wto_rta_id", "aric_id", "unctad_iia_id", "unts_registration", "gptad_id", "dta_id")
FALLBACK_ANCHORS = ("\nwikidata_id:", "\nlinks:", "\ndescription:", "\nnotes:", "\nverification:")
PROVENANCE_ENTRY = re.compile(r"(?m)^- field: desta_id\n(?:  .*\n)*")
PROVENANCE_NUMBER = re.compile(r"list of treaties, number (\d+)")


def insert_after_catalogue_ids(text: str, key: str, value: object) -> str:
    """Add ``key: value`` after the record's single-line catalogue ids, keeping its layout."""
    if re.search(rf"(?m)^{key}:", text):
        return text
    lines = text.splitlines(keepends=True)
    keys = CATALOGUE_KEYS + (("desta_id",) if key != "desta_id" else ())
    last = max((i for i, line in enumerate(lines) if line.split(":", 1)[0] in keys), default=None)
    if last is not None:
        return "".join(lines[: last + 1] + [f"{key}: {value}\n"] + lines[last + 1:])
    for anchor in FALLBACK_ANCHORS:
        if anchor in text:
            return text.replace(anchor, f"\n{key}: {value}{anchor}", 1)
    raise ValueError(f"no place for {key}")


def plan() -> tuple[dict[str, int], dict[str, str]]:
    """``{record id: DESTA number}`` and ``{record id: how}``."""
    assignments: dict[str, int] = {}
    how: dict[str, str] = {}
    owner: dict[int, str] = {}

    def assign(rid: str, number: int, source: str) -> None:
        if not (RECORDS / f"{rid}.yaml").exists():
            sys.exit(f"DESTA {number}: record {rid} does not exist ({source})")
        if owner.get(number, rid) != rid:
            sys.exit(f"DESTA {number} maps to {owner[number]} and {rid}")
        if assignments.get(rid, number) != number:
            sys.exit(f"{rid} gets DESTA {assignments[rid]} and {number}")
        owner[number] = rid
        assignments[rid] = number
        how.setdefault(rid, source)

    with CSV.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        if row["desta_number"] in CORRECTED:
            assign(CORRECTED[row["desta_number"]][0], int(row["desta_number"]), "corrected by hand")
        elif row["confidence"] in ("high", "medium"):
            rid = RENAMED.get(row["record_id"], row["record_id"])
            assign(rid, int(row["desta_number"]), f"match CSV ({row['confidence']})")
    numbers = {row["desta_number"]: row for row in rows}
    for number, (rid, _reason) in REVIEWED.items():
        if numbers[number]["group"] != "ambiguous":
            sys.exit(f"DESTA {number} is not an ambiguous row")
        assign(rid, int(number), "reviewed by hand")
    for path in sorted(RECORDS.glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        entry = PROVENANCE_ENTRY.search(text)
        if entry:
            found = PROVENANCE_NUMBER.search(entry.group(0))
            if not found:
                sys.exit(f"{path.name}: desta_id provenance without a number")
            assign(path.stem, int(found.group(1)), "provenance entry")
    return assignments, how


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write desta_id to data/trade_agreements/")
    args = parser.parse_args()
    assignments, how = plan()
    changed = 0
    for rid, number in sorted(assignments.items()):
        path = RECORDS / f"{rid}.yaml"
        text = path.read_text(encoding="utf-8")
        record = yaml.load(text, Loader=_LOADER)
        if record.get("desta_id") not in (None, number):
            sys.exit(f"{rid} already has desta_id {record['desta_id']}, not {number}")
        new = insert_after_catalogue_ids(PROVENANCE_ENTRY.sub("", text, count=1), "desta_id", number)
        if new != text:
            changed += 1
            if args.write:
                path.write_text(new, encoding="utf-8")
    counts: dict[str, int] = {}
    for source in how.values():
        counts[source] = counts.get(source, 0) + 1
    print(f"{len(assignments)} records get desta_id ({', '.join(f'{v} {k}' for k, v in sorted(counts.items()))}); "
          f"{changed} files {'written' if args.write else 'to write'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
