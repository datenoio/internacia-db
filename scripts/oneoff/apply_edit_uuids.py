#!/usr/bin/env python3
"""One-off: write ``edit_uuid`` to the trade agreements registry (OpenSpec ``add-edit-catalogue-links``).

Sources, in order:

1. ``docs/history/edit-match-2026-11-23.csv``, the EDIT walk of 2026-11-23: every ``high``
   and ``medium`` row, the 25 ``added`` rows (records the walk created) and the 10 ``low``
   rows, each checked by hand on 2026-11-28 (``REVIEWED``): the only record of the pair, with
   the same entry into force where EDIT gives one, so EDIT's date of signature is a typing slip;
2. ``DEFERRED``: the four records that the walk left to the CIS/EAEU and AfCFTA walks, both
   merged since. They get the uuid and, as the other matched records did, a ``treaty_text``
   link to the EDIT document page (EDIT has the text of all four);
3. the ``treaty_text`` links to an EDIT document that later walks (U.S. TIFAs, UAE CEPAs,
   Taiwan, Singapore) added to records the 2026-11-23 match did not know: the uuid is the last
   part of the URL.

One uuid may sit on several records (a treaty of a former federation recorded once per
successor state, or a plurilateral treaty recorded per bilateral pair); the validator warns
when such records have different dates of signature.
The script stops if a record would get two uuids or a link disagrees with the CSV. It changes
no status, date, party or verification level. ``edit_uuid`` goes after the record's other
single-line catalogue ids (``desta_id`` included), keeping the file's layout.

Usage: python scripts/oneoff/apply_edit_uuids.py [--write]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_desta_ids import insert_after_catalogue_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "docs/history/edit-match-2026-11-23.csv"
RECORDS = ROOT / "data/trade_agreements"
_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
EDIT_PAGE = "https://edit.wti.org/document/show/{}"
EDIT_LINK = re.compile(r"edit\.wti\.org/document/show/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")

# Low-confidence rows ("parties, only record of the pair, date differs by a typing slip"), by uuid.
REVIEWED = {
    "8bdbbde3-": ("AESZ-BIT", "EDIT gives no dates; its title and the record's signature are 2025"),
    "d18876ca-": ("AEMA-BIT-1999", "same entry into force (2002-04-01); EDIT's 1993 signature contradicts its title (1999)"),
    "4656792e-": ("ALRO-BIT", "same entry into force (1995-09-02); signature year differs by one"),
    "4be7bbb1-": ("DKTZ-BIT", "same entry into force (2005-10-21); EDIT's 1996 signature contradicts its title (1999)"),
    "071b7561-": ("KRNG-BIT", "same entry into force (1999-02-01); signature year differs by one"),
    "22be72d5-": ("GEMD-BIT", "same entry into force (1999-02-25); signature year differs by one"),
    "2e975742-": ("DOTW-BIT", "same entry into force (2001-11-27); signature year differs by one"),
    "0d7a8f0a-": ("ATYE-BIT", "same entry into force (2004-07-01); signature date differs"),
    "fc87e0fd-": ("IRKW-BIT", "same entry into force (2011-03-14); signature year differs by one"),
    "af519af9-": ("AOGW-BIT", "EDIT's 2017 signature contradicts its title (2007); no entry into force"),
}
# Records the walk left for the CIS/EAEU and AfCFTA walks: record -> EDIT document uuid.
DEFERRED = {
    "AfCFTA": "6ca248c8-02be-4f07-9409-bbed64c1ba3b",  # the 2018 Agreement, not the 2023 Protocol on Investment
    "CISFTASERVICES": "71b83283-db70-4889-bf63-10613d5eee4e",
    "EAEU": "b733d847-dc58-442a-afee-d73c0f1c472d",
    "EAEUVN": "2f0ac0e9-fa1d-4867-bcf0-eb826bc6cdc9",
}
LINK_ANCHORS = ("\ndescription:", "\nnotes:", "\nverification:")


def edit_links(record: dict) -> set[str]:
    return {m.group(1) for link in record.get("links") or [] if (m := EDIT_LINK.search(str(link.get("url", ""))))}


def add_link(text: str, uuid: str) -> str:
    """Append an EDIT ``treaty_text`` link after the record's catalogue ids and ``wikidata_id``."""
    item = f"- url: {EDIT_PAGE.format(uuid)}\n  type: treaty_text\n"
    if re.search(r"(?m)^links:", text):
        raise ValueError("record already has links; add the EDIT link by hand")
    match = re.search(r"(?m)^(wikidata_id|edit_uuid):.*\n", text)
    if match:
        return text[: match.end()] + "links:\n" + item + text[match.end():]
    for anchor in LINK_ANCHORS:
        if anchor in text:
            return text.replace(anchor, f"\nlinks:\n{item.rstrip()}{anchor}", 1)
    raise ValueError("no place for links")


def plan(records: dict[str, dict]) -> tuple[dict[str, str], dict[str, str]]:
    """``{record id: uuid}`` and ``{record id: how}``."""
    assignments: dict[str, str] = {}
    how: dict[str, str] = {}

    def assign(rid: str, uuid: str, source: str) -> None:
        if rid not in records:
            sys.exit(f"EDIT {uuid}: record {rid} does not exist ({source})")
        if assignments.get(rid, uuid) != uuid:
            sys.exit(f"{rid} gets EDIT {assignments[rid]} and {uuid}")
        linked = edit_links(records[rid])
        if linked and uuid not in linked:
            sys.exit(f"{rid} links EDIT {sorted(linked)}, not {uuid} ({source})")
        assignments[rid] = uuid
        how.setdefault(rid, source)

    with CSV.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    reviewed = dict(REVIEWED)
    for row in rows:
        uuid, rid = row["edit_uuid"], row["record_id"]
        if row["confidence"] in ("high", "medium") and rid:
            if rid in DEFERRED:
                continue
            assign(rid, uuid, f"match CSV ({row['confidence']})")
        elif row["group"] == "added" and rid:
            assign(rid, uuid, "match CSV (added by the walk)")
        elif row["confidence"] == "low":
            key = uuid[:9]
            if key not in reviewed or reviewed[key][0] != rid:
                sys.exit(f"low row {uuid} ({rid}) is not in REVIEWED")
            reviewed.pop(key)
            assign(rid, uuid, "reviewed by hand")
    if reviewed:
        sys.exit(f"REVIEWED rows not in the CSV: {sorted(reviewed)}")
    for rid, uuid in DEFERRED.items():
        assign(rid, uuid, "deferred to the CIS/EAEU and AfCFTA walks")
    for rid, record in sorted(records.items()):
        if rid in assignments:
            continue
        linked = edit_links(record)
        if len(linked) > 1:
            sys.exit(f"{rid} links several EDIT documents: {sorted(linked)}")
        if linked:
            assign(rid, linked.pop(), "treaty_text link of a later walk")
    return assignments, how


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write edit_uuid to data/trade_agreements/")
    args = parser.parse_args()
    records = {}
    for path in RECORDS.glob("*.yaml"):
        record = yaml.load(path.read_text(encoding="utf-8"), Loader=_LOADER)
        records[str(record["id"])] = record
    assignments, how = plan(records)
    changed = 0
    for rid, uuid in sorted(assignments.items()):
        path = RECORDS / f"{rid}.yaml"
        text = path.read_text(encoding="utf-8")
        if records[rid].get("edit_uuid") not in (None, uuid):
            sys.exit(f"{rid} already has edit_uuid {records[rid]['edit_uuid']}, not {uuid}")
        new = insert_after_catalogue_ids(text, "edit_uuid", uuid)
        if rid in DEFERRED and uuid not in edit_links(records[rid]):
            new = add_link(new, uuid)
        if new != text:
            changed += 1
            if args.write:
                path.write_text(new, encoding="utf-8")
    counts: dict[str, int] = {}
    for source in how.values():
        counts[source] = counts.get(source, 0) + 1
    shared = len(assignments) - len(set(assignments.values()))
    print(f"{len(assignments)} records get edit_uuid ({', '.join(f'{v} {k}' for k, v in sorted(counts.items()))}); "
          f"{len(set(assignments.values()))} distinct uuids ({shared} records share one); "
          f"{changed} files {'written' if args.write else 'to write'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
