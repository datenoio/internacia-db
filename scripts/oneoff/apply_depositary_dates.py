#!/usr/bin/env python3
"""One-off: membership start dates from depositary and organization rosters.

Walk of 2026-12-10, second and third batches of docs/data-quality-roadmap.md stage 1 (the first
batch is ``apply_untc_status_dates.py``). Saved sources, kept outside the repository (untrusted
data: run this script with ``python -I``):

- ``un.html``: https://www.un.org/en/about-us/member-states (plain curl), "Date of Admission"
  of each Member State. Used for ``UNGA`` (Charter Art. 9: the General Assembly consists of all
  Members) and ``ICJ`` (Charter Art. 93(1): all Members are ipso facto parties to the Statute).
- ``unoda_<id>.json``: the UNODA Treaties Database GraphQL API
  (https://gql-api-dataportal.unoda.org, query ``treaty_(input: {id})`` with ``actions_``), for
  the treaties with three depositary governments: ``NPT`` (7), ``BWC`` (5), ``OUTERTREATY`` (11).
  The date is the earliest deposit of an instrument of ratification, accession or succession
  with any depositary. UNODA codes the United States, the United Kingdom, Iran, Tanzania and
  Micronesia as ``XX``; their alpha-3 ``country_id`` is used instead.
- ``wipo.html``: WIPO Lex contracting parties of the WIPO Convention
  (https://www.wipo.int/wipolex/en/treaties/ShowResults?search_what=C&treaty_id=1, plain curl).
  The date is the "In Force" column, when the state became a Member of WIPO.
- ``imf_rows.json``: the rows of the IMF's "List of Members' Date of Entry"
  (https://www.imf.org/external/np/sec/memdir/memdate.htm), read in a browser because curl gets
  HTTP 403; rows in parentheses (former memberships) are left out. The date is the effective
  date of membership; for Poland and Indonesia, which withdrew and were readmitted, the date of
  readmission.
- ``icao_chicago.txt``: text of ICAO's list of parties to the Chicago Convention
  (https://www.icao.int/sites/default/files/secretariat/legal/CurrentListofParties/Chicago_EN.pdf;
  curl gets HTTP 403, the PDF was fetched with WebFetch and its text extracted with macOS
  PDFKit). The date is the deposit of the instrument of ratification or notification of
  adherence with the depositary, the United States.
- ``opcw/<slug>.html``: the OPCW member state pages linked from
  https://www.opcw.org/about-us/member-states (plain curl, one page per state). The date is the
  "Entry into Force" of the Chemical Weapons Convention for the state, when it became a State
  Party and so a member of the Organisation (Convention Art. VIII(2)).
- ``ISA_SEABED`` and ``ITLOS`` take the ``UNCLOS`` dates of the reviewed manifest
  ``data/schemas/includes_joined_untc.yaml`` (UN Treaty Collection, XXI-6): every State Party is
  a member of the Authority (Convention Art. 156(2)) and bound by the Statute of the Tribunal
  (Annex VI). The Authority's own member list gives a different date for Cambodia, Kyrgyzstan
  and Rwanda (for Rwanda, the date of signature); the depositary's dates are kept.

Without ``--write`` nothing is changed and the comparison is printed. With ``--write`` the
script writes ``data/schemas/includes_joined_depositaries.yaml``, the reviewed manifest that
``scripts/backfill_includes_joined.py --manifest`` applies.

Usage: python -I scripts/oneoff/apply_depositary_dates.py SOURCES_DIR [--write]
"""

import html
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RETRIEVED = "2026-12-10"
MANIFEST = ROOT / "data" / "schemas" / "includes_joined_depositaries.yaml"

UN_URL = "https://www.un.org/en/about-us/member-states"
UNODA_URL = "https://treaties.unoda.org/t/{short}"
WIPO_URL = "https://www.wipo.int/wipolex/en/treaties/ShowResults?search_what=C&treaty_id=1"
IMF_URL = "https://www.imf.org/external/np/sec/memdir/memdate.htm"
ICAO_URL = "https://www.icao.int/sites/default/files/secretariat/legal/CurrentListofParties/Chicago_EN.pdf"
OPCW_URL = "https://www.opcw.org/about-us/member-states"
UNCLOS_URL = "https://treaties.un.org/Pages/ViewDetailsIII.aspx?src=TREATY&mtdsg_no=XXI-6&chapter=21&clang=_en"
UNTC_MANIFEST = ROOT / "data" / "schemas" / "includes_joined_untc.yaml"

ALIASES = {
    "afghanistan islamic rep of afghanistan": "AF",
    "bahamas the": "BS",
    "bolivia plurinational state of": "BO",
    "congo": "CG",
    "congo republic of": "CG",
    "congo democratic republic of the zaire": "CD",
    "cote d ivoire": "CI",
    "cote d ivoire ivory coast": "CI",
    "democratic people s republic of korea": "KP",
    "democratic republic of the congo": "CD",
    "gambia republic of the": "GM",
    "gambia the": "GM",
    "iran islamic republic of": "IR",
    "iran islamic republic of iran": "IR",
    "korea": "KR",
    "kyrgyz republic kyrgyzstan": "KG",
    "lao people s democratic republic": "LA",
    "macedonia former yugoslav republic of": "MK",
    "naoero": "NR",
    "micronesia federated states of": "FM",
    "netherlands kingdom of the": "NL",
    "republic of korea": "KR",
    "republic of moldova": "MD",
    "state of palestine": "PS",
    "swaziland": "SZ",
    "turkey": "TR",
    "united kingdom of great britain and northern ireland": "GB",
    "united republic of tanzania": "TZ",
    "united states of america": "US",
    "venezuela bolivarian republic of": "VE",
    "venezuela republica bolivariana de": "VE",
    "viet nam": "VN",
    "yemen republic of": "YE",
}

# OPCW page slugs drop "of", "the" and apostrophes.
OPCW_SLUGS = {
    "bolivia plurinational state": "BO",
    "cote divoire": "CI",
    "democratic republic congo": "CD",
    "iran islamic republic": "IR",
    "lao peoples democratic republic": "LA",
    "micronesia federated states": "FM",
    "republic korea": "KR",
    "republic moldova": "MD",
    "saint vincent and grenadines": "VC",
    "state palestine": "PS",
    "united kingdom great britain and northern ireland": "GB",
    "united republic tanzania": "TZ",
    "united states america": "US",
    "venezuela bolivarian republic": "VE",
}

# Reviewed differences between a source and a record's current roster. Each key is
# (intblock, country): the action taken.
REVIEWED = {
    # NPT: the DPRK announced its withdrawal on 10 January 2003; UNODA still lists it and notes
    # that "States parties ... continue to express divergent views". The record keeps it as a
    # former member (left 2003-04-10) and gets its accession date.
    ("NPT", "KP"): "date_former",
}


def norm(text):
    text = unicodedata.normalize("NFKD", text.replace("\u2019", "'")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", text).strip()


def countries():
    """``{normalized name: alpha-2}`` and ``{alpha-3: alpha-2}`` from data/countries."""
    names, alpha3 = dict(ALIASES), {}
    for path in sorted((ROOT / "data" / "countries").glob("*.yaml")):
        record = yaml.safe_load(path.read_text(encoding="utf-8"))
        if record.get("code_status") not in ("official_iso3166_1", "user_assigned"):
            continue
        alpha3[str(record.get("iso3code"))] = record["code"]
        others = [o.get("name") for o in record.get("other_names") or [] if isinstance(o, dict)]
        for name in [record.get("name"), record.get("official_name"), *(record.get("common_names") or []), *others]:
            if name:
                names.setdefault(norm(name), record["code"])
    return names, alpha3


def lookup(names, raw):
    name = re.sub(r"[\d ,]+$", "", raw).strip()
    for candidate in (name, re.sub(r"\s*\([^)]*\)\s*$", "", name), re.sub(r"[,]?\s*Principality of$", "", name)):
        code = names.get(norm(candidate))
        if code:
            return code
    raise SystemExit(f"no country code for {raw!r}")


def text_of(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def us_date(text):
    return datetime.strptime(re.sub(r"\s+", " ", text.strip()), "%B %d, %Y").date().isoformat()


def un_admissions(path, names):
    page = path.read_text(encoding="utf-8", errors="replace")
    rows = re.findall(
        r'<h2[^>]*>((?:(?!</h2>).)*)</h2>\s*<div class="mb-1 text-muted">Date of Admission: (\d\d)-(\d\d)-(\d{4})', page, re.S
    )
    out = {}
    for name, day, month, year in rows:
        out[lookup(names, text_of(name).strip())] = f"{year}-{month}-{day}"
    return out


def unoda_parties(path, names, alpha3):
    data = json.loads(path.read_text(encoding="utf-8"))["data"]["treaty_"]["data"]
    out = {}
    for action in data["actions_"]:
        if action["type"] not in ("RAT", "ACC", "SUC"):
            continue
        state = action["state"]
        code = state["country_"]["country_country_name"]["countryname_country_code_2"]
        if code == "XX":
            code = alpha3.get(state["country_id"])
        if not code:
            code = lookup(names, state["name"])
        date = action["date"][:10]
        out[code] = min(out.get(code, date), date)
    return out


def wipo_members(path, names):
    page = path.read_text(encoding="utf-8", errors="replace")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [text_of(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) >= 4 and cells[3]:
            out[lookup(names, cells[0])] = us_date(cells[3])
    return out


def icao_parties(path, names):
    text = path.read_text(encoding="utf-8")
    body = text[text.find("adherence (A)") + len("adherence (A)"):]
    body = body[: body.find("\n(1)")]
    out = {}
    for line in body.splitlines():
        match = re.fullmatch(
            r"(.+?)\s*(?:\(\d+\))?\s+(\d{1,2} [A-Z][a-z]+ \d{4})\s*(?:\(A\))?\s*(?:\(\d+\))?", line.strip()
        )
        if match and not match.group(1).startswith(("- ", "State Date")) and not match.group(2).endswith("1944"):
            out[lookup(names, match.group(1))] = datetime.strptime(match.group(2), "%d %B %Y").date().isoformat()
    return out


def opcw_members(directory, names):
    out = {}
    for path in sorted(directory.glob("*.html")):
        text = text_of(path.read_text(encoding="utf-8", errors="replace"))
        match = re.search(
            r"Next Article .*? Entry into Force (\d{1,2} \w+ \d{4})",
            text,
        )
        if not match:
            raise SystemExit(f"no entry into force date in {path.name}")
        slug = path.stem.replace("-", " ")
        out[OPCW_SLUGS.get(slug) or lookup(names, slug)] = datetime.strptime(match.group(1), "%d %B %Y").date().isoformat()
    return out


def unclos_dates():
    manifest = yaml.safe_load(UNTC_MANIFEST.read_text(encoding="utf-8"))
    return {str(code): str(date) for code, date in manifest["records"]["UNCLOS"]["joined"].items()}


def imf_members(path, names):
    out = {}
    for name, date in json.loads(path.read_text(encoding="utf-8")):
        out[lookup(names, name)] = us_date(re.sub(r"(\d{4})\s+\d+$", r"\1", date))
    return out


SOURCES = {
    "UNGA": ("un", UN_URL, "United Nations - Member States (Date of Admission)",
             "Date the state was admitted to the United Nations, from the 'Date of Admission' on the UN Member States "
             "page; under Article 9 of the Charter every Member is a member of the General Assembly."),
    "ICJ": ("un", UN_URL, "United Nations - Member States (Date of Admission)",
            "Date the state was admitted to the United Nations, from the 'Date of Admission' on the UN Member States "
            "page; under Article 93(1) of the Charter every Member is ipso facto a party to the Statute of the Court."),
    "NPT": ("unoda:7", UNODA_URL.format(short="npt"), "UNODA Treaties Database - Treaty on the Non-Proliferation of Nuclear Weapons",
            "Earliest date the state deposited an instrument of ratification, accession or succession with any of the "
            "three depositary governments (Russian Federation, United Kingdom, United States), from the UNODA Treaties "
            "Database."),
    "BWC": ("unoda:5", UNODA_URL.format(short="bwc"), "UNODA Treaties Database - Biological Weapons Convention",
            "Earliest date the state deposited an instrument of ratification, accession or succession with any of the "
            "three depositary governments (Russian Federation, United Kingdom, United States), from the UNODA Treaties "
            "Database."),
    "OUTERTREATY": ("unoda:11", UNODA_URL.format(short="outer_space"), "UNODA Treaties Database - Outer Space Treaty",
                    "Earliest date the state deposited an instrument of ratification, accession or succession with any of "
                    "the three depositary governments (Russian Federation, United Kingdom, United States), from the UNODA "
                    "Treaties Database."),
    "WIPO": ("wipo", WIPO_URL, "WIPO Lex - Contracting Parties of the WIPO Convention",
             "Date the WIPO Convention entered into force for the state, when it became a Member of WIPO, from the 'In "
             "Force' column of the WIPO Lex contracting parties table."),
    "IMF": ("imf", IMF_URL, "International Monetary Fund - List of Members' Date of Entry",
            "Effective date of membership from the IMF's List of Members' Date of Entry; for a member that withdrew and "
            "was readmitted (Poland, Indonesia), the date of readmission."),
    "ICAO": ("icao", ICAO_URL, "ICAO - Convention on International Civil Aviation, list of parties",
             "Date the state deposited its instrument of ratification of, or notification of adherence to, the "
             "Convention on International Civil Aviation with the depositary (the United States), from ICAO's list of "
             "parties; a contracting State is a member of the Organization."),
    "OPCW": ("opcw", OPCW_URL, "OPCW - Member States (country pages)",
             "Date the Chemical Weapons Convention entered into force for the state, from its page in the OPCW list of "
             "Member States; under Article VIII(2) of the Convention every State Party is a member of the Organisation."),
    "ISA_SEABED": ("unclos", UNCLOS_URL, "United Nations Treaty Collection, status of the United Nations Convention on the Law of the Sea",
                   "Date the instrument of ratification, formal confirmation, accession or succession to the United "
                   "Nations Convention on the Law of the Sea was deposited with the Secretary-General (UN Treaty "
                   "Collection); under Article 156(2) of the Convention all States Parties are members of the Authority."),
    "ITLOS": ("unclos", UNCLOS_URL, "United Nations Treaty Collection, status of the United Nations Convention on the Law of the Sea",
              "Date the instrument of ratification, formal confirmation, accession or succession to the United Nations "
              "Convention on the Law of the Sea was deposited with the Secretary-General (UN Treaty Collection); the "
              "Statute of the Tribunal (Annex VI) binds every State Party."),
}


def load_source(kind, sources, names, alpha3):
    if kind == "un":
        return un_admissions(sources / "un.html", names)
    if kind.startswith("unoda:"):
        return unoda_parties(sources / f"unoda_{kind.split(':')[1]}.json", names, alpha3)
    if kind == "wipo":
        return wipo_members(sources / "wipo.html", names)
    if kind == "imf":
        return imf_members(sources / "imf_rows.json", names)
    if kind == "icao":
        return icao_parties(sources / "icao_chicago.txt", names)
    if kind == "opcw":
        return opcw_members(sources / "opcw", names)
    if kind == "unclos":
        return unclos_dates()
    raise ValueError(kind)


def main(argv):
    write = "--write" in argv
    sources = Path(next(arg for arg in argv[1:] if not arg.startswith("--")))
    names, alpha3 = countries()
    paths = {path.stem: path for path in (ROOT / "data" / "intblocks").rglob("*.yaml")}
    cache, records, problems = {}, {}, []
    for bloc, (kind, url, source, definition) in SOURCES.items():
        if kind not in cache:
            cache[kind] = load_source(kind, sources, names, alpha3)
        dates = cache[kind]
        record = yaml.safe_load(paths[bloc].read_text(encoding="utf-8"))
        includes = {str(inc["id"]): inc for inc in record["includes"] if isinstance(inc, dict)}
        current = {c for c, inc in includes.items() if inc.get("status") == "member" and not inc.get("left")}
        joined = {}
        for code in sorted(set(dates) | current):
            action = REVIEWED.get((bloc, code))
            if action == "skip":
                continue
            if code in current and code in dates:
                joined[code] = dates[code]
            elif action == "date_former" and code in includes:
                joined[code] = dates[code]
            elif code in current:
                problems.append(f"{bloc}: {code} is a current member but has no date in {kind}")
            else:
                problems.append(f"{bloc}: {code} ({dates[code]}) is in {kind} but not a current member")
        set_dates = {c: str(includes[c]["joined"]) for c in joined if includes[c].get("joined")}
        conflicts = {c: (v, joined[c]) for c, v in set_dates.items() if v != joined[c]}
        if conflicts:
            problems.append(f"{bloc}: recorded joined dates differ: {conflicts}")
        print(f"{bloc}: source {len(dates)}, current members {len(current)}, dates {len(joined)}")
        records[bloc] = {
            "definition": definition,
            "evidence": [{"source": source, "url": url, "retrieved_at": RETRIEVED}],
            "joined": joined,
        }
    for problem in problems:
        print("  ", problem)
    if problems:
        return 1
    if write:
        manifest = {
            "version": 1,
            "cohort_id": "depositary_joined",
            "expected_count": len(records),
            "verified_on": RETRIEVED,
            "description": (
                "Reviewed membership start dates (includes[].joined) read on "
                f"{RETRIEVED} from the UN Member States page, the UNODA Treaties Database, WIPO Lex, the IMF list of "
                "members, the ICAO list of parties, the OPCW Member State pages and the UN Treaty Collection by "
                "scripts/oneoff/apply_depositary_dates.py. Apply with scripts/backfill_includes_joined.py --manifest "
                "(dry run by default)."
            ),
            "records": records,
        }
        header = "# Generated from reviewed research; edit by hand only to correct a reviewed value.\n"
        MANIFEST.write_text(header + yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
        print(f"wrote {MANIFEST.relative_to(ROOT)}")
    print(f"{len(records)} records, {sum(len(r['joined']) for r in records.values())} dates")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
