#!/usr/bin/env python3
"""One-off: accession dates and roster corrections from UN Treaty Collection status tables.

Walk of 2026-12-10 and 2026-12-11 (docs/data-quality-roadmap.md, stage 1): the status page of
each treaty in BATCH was saved from ``https://treaties.un.org/Pages/ViewDetails.aspx?src=TREATY
&mtdsg_no=<no>&chapter=<n>&clang=_en`` as ``PAGES_DIR/<no>.html`` (plain curl;
``ViewDetailsIII.aspx`` for XXI-6). The pages are untrusted data: keep them outside the repository and run this script
with ``python -I``.

The participant table gives each party's signature date and the date its instrument of
ratification, acceptance, approval, accession, formal confirmation or succession was deposited.
A date in square brackets marks a party that has since withdrawn. The fifth batch of the walk
added TPNW and five commodity agreements (chapter XIX); under four of them (PROVISIONAL) a
party may apply the agreement before it ratifies, and the date is the earlier of the two. The
seventh and ninth batches added the Agreements establishing four development banks, the South
Centre, the AIBD and the International Vaccine Institute. The
script:

1. compares the parties with the record's ``includes`` and stops unless the difference is the
   reviewed one in ADD, FORMER, REMOVE, IGNORE and HOLD below;
2. applies those roster corrections to the YAML files, skipping the ones already made, and
   updates ``membership_count`` to the number of current entries; a ``joined`` that gives only
   the year of the table's date is replaced with the full date;
3. writes ``data/schemas/includes_joined_untc.yaml``, the reviewed manifest that
   ``scripts/backfill_includes_joined.py --manifest`` applies (it adds ``joined``, the
   provenance entry and ``last_verified``).

Without ``--write`` nothing is changed and the plan is printed.

Usage: python -I scripts/oneoff/apply_untc_status_dates.py PAGES_DIR [--write]
"""

import html
import re
import sys
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RETRIEVED = "2026-12-10"
MANIFEST = ROOT / "data" / "schemas" / "includes_joined_untc.yaml"
GRID = "ctl00_ctl00_ContentPlaceHolder1_ContentPlaceHolderInnerPage_tblgrid"

# intblock id: (MTDSG number, chapter, what the date is)
BATCH = {
    "VIENNACONVENTION": ("XXVII-2", 27, "the Convention"),
    "MONTREALPROTOCOL": ("XXVII-2-a", 27, "the Protocol"),
    "BASEL": ("XXVII-3", 27, "the Convention"),
    "UNFCCC": ("XXVII-7", 27, "the Convention"),
    "KYOTOPROTOCOL": ("XXVII-7-a", 27, "the Protocol"),
    "PARISAGREEMENT": ("XXVII-7-d", 27, "the Agreement"),
    "CBD": ("XXVII-8", 27, "the Convention"),
    "CARTAGENAPROTOCOL": ("XXVII-8-a", 27, "the Protocol"),
    "NAGOYAPROTOCOL": ("XXVII-8-b", 27, "the Protocol"),
    "UNCCD": ("XXVII-10", 27, "the Convention"),
    "PIC": ("XXVII-14", 27, "the Convention"),
    "POPS": ("XXVII-15", 27, "the Convention"),
    "UNCLOS": ("XXI-6", 21, "the Convention"),
    "CWC": ("XXVI-3", 26, "the Convention"),
    "APMINEBANCONVENTION": ("XXVI-5", 26, "the Convention"),
    "ATT": ("XXVI-8", 26, "the Treaty"),
    "CCM": ("XXVI-6", 26, "the Convention"),
    "BBNJ": ("XXI-10", 21, "the Agreement"),
    "REGISTRATIONCONVENTION": ("XXIV-1", 24, "the Convention"),
    "IFAD": ("X-8", 10, "the Agreement establishing IFAD"),
    "IMO": ("XII-1", 12, "the Convention on the International Maritime Organization"),
    # Fifth batch.
    "TPNW": ("XXVI-9", 26, "the Treaty"),
    "COMMONFUND": ("XIX-21", 19, "the Agreement Establishing the Common Fund for Commodities"),
    "ITTO": ("XIX-46", 19, "the International Tropical Timber Agreement, 2006"),
    "OIS": ("XIX-37", 19, "the International Sugar Agreement, 1992"),
    "IGC": ("XIX-41-a", 19, "the Grains Trade Convention, 1995"),
    "IOOC": ("XIX-49", 19, "the International Agreement on Olive Oil and Table Olives, 2015"),
    # Seventh batch (read on 2026-12-11). The African Development Bank has two tables: the
    # regional members ratified the Khartoum Agreement (X-2), the non-regional members the
    # Agreement as amended in 1979 (X-2-b), whose table lists the regional members' participation
    # of 7 May 1982 in its first column only.
    "AFDB": (("X-2", "X-2-b"), 10, "the Agreement establishing the African Development Bank (the Agreement as amended, for the non-regional members)"),
    "ADB": ("X-4", 10, "the Agreement establishing the Asian Development Bank"),
    "CDB": ("X-6", 10, "the Agreement establishing the Caribbean Development Bank"),
    "SOUTHCENTRE": ("X-14", 10, "the Agreement to establish the South Centre"),
    "AIBD": ("XXV-3", 25, "the Agreement establishing the Asia-Pacific Institute for Broadcasting Development"),
    # Ninth batch (read on 2026-12-11).
    "IVI": ("IX-3", 9, "the Agreement on the establishment of the International Vaccine Institute"),
}
SEVENTH = {"AFDB", "ADB", "CDB", "SOUTHCENTRE", "AIBD", "IVI"}
RETRIEVED_SEVENTH = "2026-12-11"

# Commodity agreements that a party may apply provisionally before it ratifies: the party is a
# member from the earlier of its notification of provisional application and its definitive
# instrument, so the date is the earlier of the two.
PROVISIONAL = {"ITTO", "OIS", "IGC", "IOOC"}

# IGNORE: parties in the status table that stay out of the record. HOLD: members of the record
# with no date in the status table, kept without one.
IGNORE = {
    # The Common Fund's own list of Member States (common-fund.org/about-us/member-states,
    # 2026-12-10) has neither France nor Switzerland, although the table shows no withdrawal.
    "COMMONFUND": ["CH", "FR"],
    # Croatia, Hungary, Latvia and Romania acceded before joining the European Union, which is the
    # member for them in the International Sugar Organization's list.
    "OIS": ["HR", "HU", "LV", "RO"],
    # Hungary and Malta are represented by the European Union; Mauritius is not on the
    # International Grains Council's list of members (igc.int/public-site/aboutus.aspx).
    "IGC": ["HU", "MT", "MU"],
    # The Syrian Arab Republic deposited a ratification of the Khartoum Agreement in 1964 but is not
    # a member of the African Development Bank.
    "AFDB": ["SY"],
    # France acceded in 1984 but is not on the Bank's lists of borrowing and non-borrowing members
    # (caribank.org/countries-and-members, 2026-12-11), although the table shows no withdrawal.
    # Serbia's row is the Federal Republic of Yugoslavia's ratification of 1996; the South Centre's
    # list of Member Countries (southcentre.int/member-countries, 2026-12-11) does not include it.
    "SOUTHCENTRE": ["RS"],
    # China deposited its accession on 3 October 1997; the record keeps 1998, the year the Bank
    # gives for its membership.
    "CDB": ["CN", "FR"],
}
HOLD = {
    # Senegal is on the Council's list of members but has no row in the status table.
    "IGC": ["SN"],
    # Eritrea and the United Arab Emirates have no row in either table.
    "AFDB": ["AE", "ER"],
    # Members admitted from 1991 on, Taipei,China (whose 1966 ratification as the Republic of China
    # is in end note 2 only), Ireland, Luxembourg, Portugal and Türkiye have no row in the table.
    "ADB": [
        "AM", "AZ", "BN", "FM", "GE", "IE", "KG", "KZ", "LU", "MH",
        "MN", "NR", "PT", "PW", "TJ", "TL", "TM", "TR", "TV", "TW",
    ],
    # Anguilla is a borrowing member of the Bank with no row in the table; China keeps its year.
    "CDB": ["AI", "CN"],
    # The South Centre lists as Members the states that signed the Agreement but have not ratified
    # it; they have no date of deposit.
    "SOUTHCENTRE": ["AO", "BI", "BO", "CI", "CV", "FM", "GH", "HN", "KH", "MZ", "NA", "SD", "SL", "SR"],
    # The record lists the signatories of the Agreement as well as its parties; the signatories
    # have no date of deposit, nor has the World Health Organization.
    "IVI": ["WHO", "BT", "EG", "ID", "IL", "JM", "KG", "KZ", "LB", "MM", "MT", "NP", "PG", "RO", "SN", "TJ", "TR"],
}
# Participants with no country code: the Eurasian Economic Community was dissolved in 2015, and the
# World Health Organization is a member of the International Vaccine Institute listed as an
# organization.
NO_RECORD = {"eurasian economic community", "world health organization"}

# Reviewed roster corrections. ADD: parties in the status table that the record lacked.
ADD = {
    "MONTREALPROTOCOL": ["GW"],
    "KYOTOPROTOCOL": ["CK", "EU", "GW", "NU"],
    "PARISAGREEMENT": ["CK", "GW", "NU", "PS", "VA"],
    "CBD": ["AD", "CK", "EU", "GW", "NU", "PS", "SS"],
    "CARTAGENAPROTOCOL": ["SS"],
    "NAGOYAPROTOCOL": ["AM", "SS"],
    "PIC": ["AO"],
    "BBNJ": [
        "BJ", "CF", "CG", "CK", "EE", "GE", "GY", "IN", "LS", "NG", "NL",
        "NP", "NR", "NU", "OM", "SE", "SN", "TD", "TH", "TJ", "UG", "UZ",
    ],
}
# FORMER: withdrawn parties (bracketed dates) as former_member with the date the withdrawal
# took effect, from the page's end notes and withdrawal table.
FORMER = {
    "KYOTOPROTOCOL": {"CA": "2012-12-15"},  # notification of 15 Dec 2011
    "PARISAGREEMENT": {"US": "2026-01-27"},  # notification of 27 Jan 2025; acceptance of 20 Jan 2021
    "IFAD": {"AU": "2007-07-31"},  # denunciation of 1 Sep 2004
    "ITTO": {"US": "2026-10-21"},  # notification of 23 Jul 2026 (end note 7)
    "SOUTHCENTRE": {"EC": "2026-07-27"},  # notification of 28 May 2026 (end note 3)
}
# REMOVE: entries the status table does not support. BBNJ listed the Democratic Republic of
# the Congo; the party is the Congo (ratification of 5 Aug 2025).
REMOVE = {"BBNJ": ["CD"]}

ALIASES = {
    "bolivia plurinational state of": "BO",
    "congo": "CG",
    "cote d ivoire": "CI",
    "democratic people s republic of korea": "KP",
    "democratic republic of the congo": "CD",
    "european union": "EU",
    "holy see": "VA",
    "iran islamic republic of": "IR",
    "lao people s democratic republic": "LA",
    "micronesia federated states of": "FM",
    "naoero": "NR",
    "netherlands kingdom of the": "NL",
    "republic of korea": "KR",
    "republic of moldova": "MD",
    "state of palestine": "PS",
    "united kingdom of great britain and northern ireland": "GB",
    "united republic of tanzania": "TZ",
    "united states of america": "US",
    "venezuela bolivarian republic of": "VE",
    "viet nam": "VN",
    # Institutional members of the Common Fund for Commodities.
    "andean community": "ANDEAN",
    "caribbean community": "CARICOM",
    "common market for eastern and southern africa": "COMESA",
    "east african community": "EAC",
    "economic community of west african states": "ECOWAS",
    "organization of african unity": "AFUNION",
    "southern african development community": "SADC",
    "west african economic and monetary union": "UEMOA",
}
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
TOP_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*:")


def norm(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", text).strip()


def country_names():
    """``{normalized name: alpha-2}`` and ``{alpha-2: label}`` from data/countries."""
    names, labels = dict(ALIASES), {"EU": "European Union"}
    for path in sorted((ROOT / "data" / "countries").glob("*.yaml")):
        record = yaml.safe_load(path.read_text(encoding="utf-8"))
        if record.get("code_status") != "official_iso3166_1":
            continue
        labels[record["code"]] = record["name"]
        others = [other.get("name") for other in record.get("other_names") or [] if isinstance(other, dict)]
        for name in [record.get("name"), record.get("official_name"), *(record.get("common_names") or []), *others]:
            if name:
                names.setdefault(norm(name), record["code"])
    return names, labels


def clean(cell):
    cell = re.sub(r"<sup>.*?</sup>", "", cell, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", cell))).strip()


def participants(page):
    """Rows of the participant table: (name, the other cells)."""
    start = page.find(f'id="{GRID}"')
    if start < 0:
        raise SystemExit("participant table not found")
    begin = page.find(">", start) + 1
    depth, end = 1, len(page)
    for match in re.finditer(r"<(/?)table\b", page[begin:], re.I):
        depth += -1 if match.group(1) else 1
        if depth == 0:
            end = begin + match.start()
            break
    rows = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page[begin:end], re.S | re.I):
        cells = [clean(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
        if len(cells) >= 3:
            rows.append((cells[0], cells[1:]))
    return rows


def parse_date(cell):
    match = re.search(r"(\d{1,2})\s+([A-Z][a-z]{2})\s+(\d{4})", cell)
    return f"{match.group(3)}-{MONTHS[match.group(2)]:02d}-{int(match.group(1)):02d}" if match else None


def status_table(path, names, provisional=False):
    """``{id: (date, withdrawn)}`` for every participant with a deposit date.

    The date is the last cell (the definitive instrument), or with ``provisional`` the earliest
    date after the signature column (provisional application or definitive instrument).
    """
    parties = {}
    for name, cells in participants(path.read_text(encoding="utf-8", errors="replace")):
        dates = [parse_date(cell) for cell in (cells[1:] if provisional else cells[-1:])]
        dates = [date for date in dates if date]
        if not dates:
            continue
        name = re.sub(r"[\d ,]+$", "", name)
        if norm(name) in NO_RECORD:
            continue
        code = names.get(norm(name))
        if not code:
            raise SystemExit(f"{path.name}: participant {name!r} has a date but no country code")
        parties[code] = (min(dates), "[" in cells[-1])
    return parties


def include_blocks(lines):
    """(start, end) of the includes section and the (start, end, id) of each entry."""
    start = next(i for i, line in enumerate(lines) if line.startswith("includes:"))
    end = next((i for i in range(start + 1, len(lines)) if TOP_KEY.match(lines[i])), len(lines))
    starts = [i for i in range(start + 1, end) if lines[i].startswith("- ")]
    entries = []
    for pos, first in enumerate(starts):
        last = starts[pos + 1] if pos + 1 < len(starts) else end
        ident = re.match(r"- id: ['\"]?([^'\"\n]+)", lines[first])
        entries.append((first, last, ident.group(1).strip() if ident else ""))
    return start, end, entries


def entry_lines(code, label, left=None, joined=None):
    kind = "organization" if code == "EU" else "country"
    out = [f"- id: {code}\n", f"  name: {label}\n", f"  type: {kind}\n"]
    out.append(f"  status: {'former_member' if left else 'member'}\n")
    if joined:
        out.append(f"  joined: '{joined}'\n")
    if left:
        out.append(f"  left: '{left}'\n")
    return out


def current_entries(lines):
    _, _, entries = include_blocks(lines)
    return sum(1 for first, last, _ in entries if not any(line.startswith("  left:") for line in lines[first:last]))


def edit_roster(text, bloc, labels, table):
    """Apply ADD, FORMER and REMOVE; move ``membership_count`` by the change in current entries.

    Corrections already in the file are skipped, so the script can be run again.
    """
    lines = text.splitlines(keepends=True)
    for code in REMOVE.get(bloc, []):
        _, _, entries = include_blocks(lines)
        found = next((e for e in entries if e[2] == code), None)
        if found:
            del lines[found[0]:found[1]]
    present = {e[2] for e in include_blocks(lines)[2]}
    additions = [(code, None) for code in ADD.get(bloc, []) if code not in present]
    for code, left in FORMER.get(bloc, {}).items():
        _, _, entries = include_blocks(lines)
        existing = next((e for e in entries if e[2] == code), None)
        if existing and any(line.startswith("  left:") for line in lines[existing[0]:existing[1]]):
            continue
        if existing:  # a current member that has withdrawn
            lines[existing[0]:existing[1]] = entry_lines(code, labels[code], left=left, joined=table[code][0])
        else:
            additions.append((code, left))
    for code, left in sorted(additions):
        _, end, entries = include_blocks(lines)
        new = entry_lines(code, labels[code], left=left, joined=table[code][0] if left else None)
        if code == "EU":
            at = end
        else:
            later = [e[0] for e in entries if e[2] > code and len(e[2]) == 2 and e[2] != "EU"]
            at = later[0] if later else end
        lines[at:at] = new
    delta = current_entries(lines) - current_entries(text.splitlines(keepends=True))
    return "".join(
        re.sub(r"^membership_count: (\d+)", lambda m: f"membership_count: {int(m.group(1)) + delta}", line)
        for line in lines
    )


def refine_years(text, table):
    """Replace a recorded ``joined`` year with the table's full date of the same year."""
    lines = text.splitlines(keepends=True)
    for first, last, code in include_blocks(lines)[2]:
        if code not in table:
            continue
        for i in range(first, last):
            match = re.fullmatch(r"  joined: '(\d{4})'\n", lines[i])
            if match and table[code][0].startswith(match.group(1) + "-"):
                lines[i] = f"  joined: '{table[code][0]}'\n"
    return "".join(lines)


def main(argv):
    write = "--write" in argv
    pages = Path(next(arg for arg in argv[1:] if not arg.startswith("--")))
    names, labels = country_names()
    paths = {path.stem: path for path in (ROOT / "data" / "intblocks").rglob("*.yaml")}
    records = {}
    for bloc, (numbers, chapter, instrument) in BATCH.items():
        numbers = numbers if isinstance(numbers, tuple) else (numbers,)
        table = {}
        for number in numbers:
            for code, (date, withdrawn) in status_table(pages / f"{number}.html", names, provisional=bloc in PROVISIONAL).items():
                earlier = table.get(code)
                table[code] = (min(date, earlier[0]) if earlier else date, withdrawn or bool(earlier and earlier[1]))
        for code in IGNORE.get(bloc, []):
            del table[code]
        text = paths[bloc].read_text(encoding="utf-8")
        record = yaml.safe_load(text)
        present = {str(inc["id"]): inc for inc in record["includes"]}
        current = {code for code, inc in present.items() if not inc.get("left") and inc.get("status") in ("member", "founding_member")}
        parties = {code for code, (_, withdrawn) in table.items() if not withdrawn}
        expected_current = (current | set(ADD.get(bloc, []))) - set(REMOVE.get(bloc, [])) - set(FORMER.get(bloc, {}))
        if parties - expected_current != {c for c in parties if c in present and present[c].get("left")}:
            raise SystemExit(f"{bloc}: parties not in the reviewed roster: {sorted(parties - expected_current)}")
        if expected_current - parties - set(HOLD.get(bloc, [])):
            raise SystemExit(f"{bloc}: members without a deposit date: {sorted(expected_current - parties)}")
        new_text = refine_years(edit_roster(text, bloc, labels, table), table)
        after = {str(inc["id"]): inc for inc in yaml.safe_load(new_text)["includes"]}
        joined = {code: table[code][0] for code in sorted(after) if code in table}
        conflicts = {c: (after[c]["joined"], d) for c, d in joined.items() if after[c].get("joined") and str(after[c]["joined"]) != d}
        if conflicts:
            raise SystemExit(f"{bloc}: recorded joined dates differ from the status table: {conflicts}")
        retrieved = RETRIEVED_SEVENTH if bloc in SEVENTH else RETRIEVED
        if bloc in PROVISIONAL:
            definition = (
                f"Date of the party's first instrument under {instrument} deposited with the Secretary-General: "
                "its notification of provisional application, or its instrument of ratification, acceptance, "
                "approval or accession or its definitive signature if earlier, from the participant table of the "
                "United Nations Treaty Collection status page."
            )
        else:
            definition = (
                "Date the instrument of ratification, acceptance, approval, accession, formal confirmation or "
                f"succession to {instrument} was deposited with the Secretary-General, from the participant table "
                "of the United Nations Treaty Collection status page (for a party that withdrew and came back, "
                "the latest instrument)."
            )
        records[bloc] = {
            "definition": definition,
            "evidence": [
                {
                    "source": "United Nations Treaty Collection, status of treaties deposited with the Secretary-General",
                    "url": (
                        f"https://treaties.un.org/Pages/{'ViewDetailsIII' if number == 'XXI-6' else 'ViewDetails'}.aspx"
                        f"?src=TREATY&mtdsg_no={number}&chapter={chapter}&clang=_en"
                    ),
                    "retrieved_at": retrieved,
                }
                for number in numbers
            ],
            "joined": joined,
        }
        changed = "roster edited" if new_text != text else "roster unchanged"
        print(f"{bloc}: {len(joined)} dates, {changed}")
        if write and new_text != text:
            paths[bloc].write_text(new_text, encoding="utf-8")
    manifest = {
        "version": 1,
        "cohort_id": "untc_joined",
        "expected_count": len(records),
        "verified_on": RETRIEVED_SEVENTH,
        "description": (
            "Reviewed deposit dates (includes[].joined) for treaties deposited with the UN Secretary-General, read on "
            f"{RETRIEVED} and {RETRIEVED_SEVENTH} from the participant tables of the United Nations Treaty Collection status pages by "
            "scripts/oneoff/apply_untc_status_dates.py. Apply with scripts/backfill_includes_joined.py --manifest "
            "(dry run by default)."
        ),
        "records": records,
    }
    if write:
        header = "# Generated from reviewed research; edit by hand only to correct a reviewed value.\n"
        MANIFEST.write_text(header + yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
        print(f"wrote {MANIFEST.relative_to(ROOT)}")
    print(f"{len(records)} records, {sum(len(r['joined']) for r in records.values())} dates")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
