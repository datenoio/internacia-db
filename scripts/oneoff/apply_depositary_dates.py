#!/usr/bin/env python3
"""One-off: membership start dates from depositary and organization rosters.

Walk of 2026-12-10 to 2026-12-14, second to twentieth batches of docs/data-quality-roadmap.md
stage 1 (the first batch, and the UN-deposited treaties of the fifth and seventh, are
``apply_untc_status_dates.py``). Saved sources, kept outside the repository (untrusted data: run
this script with ``python -I``):

- ``un.html``: https://www.un.org/en/about-us/member-states (plain curl), "Date of Admission"
  of each Member State. Used for ``UNGA`` (Charter Art. 9: the General Assembly consists of all
  Members) and ``ICJ`` (Charter Art. 93(1): all Members are ipso facto parties to the Statute).
- ``unoda_<id>.json``: the UNODA Treaties Database GraphQL API
  (https://gql-api-dataportal.unoda.org, query ``treaty_(input: {id})`` with ``actions_``), for
  the treaties with three depositary governments, ``NPT`` (7), ``BWC`` (5), ``OUTERTREATY`` (11)
  and ``SEABEDTREATY`` (15), and for ``ATS`` (Antarctic Treaty, 3), ``PELINDABA`` (13),
  ``OPANAL`` (Treaty of Tlatelolco, 65) and ``NWFZ`` (the five zone treaties: Pelindaba 13,
  Bangkok 35, Central Asia 39, Rarotonga 53, Tlatelolco 65). The date is the earliest deposit of an instrument of
  ratification, accession or succession with any depositary. The GraphQL union needs inline
  fragments: ``treaty_(input: {id}) { ... on ReadResponse { data { ... on Treaty_ { ... } } } }``.
  UNODA codes the United States, the United Kingdom, Iran, Tanzania and Micronesia as ``XX``;
  their alpha-3 ``country_id`` is used instead.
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
- ``nl/p_<id>.html``: party tables of the Treaty Database of the Netherlands
  (https://treatydatabase.overheid.nl/en/Treaty/Details/<id>_p.html?expand-table=partijtabel,
  plain curl), with columns Signature, Provisional application, Ratification (with its type),
  Entry into force, Renunciation and Termination. A party whose termination took effect on or
  before the walk is left out; rows with no ratification date are signatories only. The
  depositaries of these treaties are other governments (Switzerland, UNESCO, Germany, the United
  Kingdom, the United States), except for the 1899 and 1907 Hague Conventions, which the
  Netherlands keeps. The table does not show every return after a withdrawal: for UNESCO it
  gives the United States' 2003 return, not its 2023 one, so that date is held. A party for
  which the treaty is not yet in force is left out of the entry-into-force tables. Several tables
  lag well behind the organizations' own lists of members (IHO, OIV, EPPO, EBRD, IDEA, IDLO,
  IIR): the members with no row are listed in NL_GAPS and stay without a date.
- ``who_untc.html``: the UN Treaty Collection status of the Constitution of the World Health
  Organization (IX-1, plain curl). The date is the acceptance or the definitive signature.
- ``unwto.html``: https://www.unwto.org/member-states (plain curl), the "Admission" year of each
  full Member of UN Tourism.
- ``wco.txt``: text of the WCO's "List of Members with membership date" (PDF of 16 October
  2025, plain curl; text extracted with macOS PDFKit, pages separated by ``=====``). On one page
  the names come out on one line and the dates in a column after it; they are paired in order.
- ``hcch.html``: the HCCH status table of the Statute (https://www.hcch.net/en/instruments/
  conventions/status-table/?cid=29, plain curl). The "EIF" column, with Roman month numerals,
  is the date the membership took effect.
- ``au_<n>.txt``: text of an African Union status list (``https://au.int/sites/default/files/
  treaties/<n>-sl-<title>.pdf``, plain curl; text extracted with macOS PDFKit): No, country,
  signature, ratification and deposit. On one page of the AFREC list the rows come out with
  their signature only and the other two dates as pairs after them; on the second page of the
  Pan-African Parliament list the names come out on one line and the deposit dates one per line
  (checked against the rendered page). Both are paired in order. The date is the deposit, or
  the treaty's entry into force for a state that deposited earlier.
- ``copuos.html``: UNOOSA's "Committee on the Peaceful Uses of Outer Space: Membership
  Evolution" (https://www.unoosa.org/oosa/en/ourwork/copuos/members/evolution.html, plain
  curl). Each row lists the members after an enlargement by a General Assembly resolution or
  decision; the date is the year of the first row that lists the state. The seats of the USSR
  and the United Arab Republic are counted for the Russian Federation and Egypt; the Czech
  Republic, which took Czechoslovakia's seat in 1993, is held without a year.
- ``pfp.html``: NATO's page on the Partnership for Peace Framework Document
  (https://www.nato.int/cps/en/natohq/topics_82584.htm, plain curl), signatory and date of
  signature of each state. Malta, which suspended its participation from 1996 to 2008, is held.
- ``aiib_voting_power.js``: the data of AIIB's "Members and Prospective Members of the Bank"
  page (https://www.aiib.org/en/about-aiib/governance/members-of-bank/.content/voting-power.js,
  plain curl): regional and non-regional members with their date of membership, and the
  prospective members without one. The record's earlier dates for 34 members are replaced
  (JOINED_FIXES).
- ``isdb/<slug>.html``: the IsDB page of each member country (https://www.isdb.org/<slug>, plain
  curl), with ``isdb/index.html``, the Member Countries page that links them
  (https://www.isdb.org/isdb-member-countries). About half give the date or year of joining.
- ``nsg.html``: the NSG's Participants page
  (https://www.nuclearsuppliersgroup.org/index.php/en/about/participants, plain curl), year of
  adherence of each Participating Government.
- ``sela.html``: SELA's Member States page (https://sela.org/en/member-states/, plain curl),
  "SELA Membership date" in English or Spanish.
- ``scar.html``: SCAR's Members page (https://scar.org/about-us/members, plain curl), the table of
  associate and full membership dates and ranges.
- ``fedlex/<name>.html``: the newest French HTML of a consolidated text in the Swiss Classified
  Compilation, found through the Fedlex SPARQL endpoint (https://fedlex.data.admin.ch/sparqlendpoint,
  JOLux ``isMemberOf`` / ``dateApplicability`` / ``isExemplifiedBy``) and downloaded from the
  Fedlex filestore (plain curl): its scope of application (champ d'application) lists each party
  with the date of its instrument and of entry into force (``oie``, ``iccrom``, ``fao``, ``ect``;
  ``ect2006`` is the Energy Charter Treaty version of 21 January 2010, whose table of 18 September
  2006 still lists the parties that later withdrew).
- ``iaca/BGBLA_<year>_III_<n>.html``: the Austrian Federal Law Gazette (RIS,
  https://www.ris.bka.gv.at/Dokumente/BgblAuth/BGBLA_<year>_III_<n>/BGBLA_<year>_III_<n>.html, plain
  curl): BGBl. III Nr. 22/2011 and the notices on the scope of the IACA Agreement listed in the
  consolidated text (https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40180422/NOR40180422.html).
- ``artemis/signatories.txt``: text of NASA's "List of the Signatories by Date" of the Artemis
  Accords (https://www.nasa.gov/wp-content/uploads/2024/10/signatories-02.pdf, linked from
  https://www.nasa.gov/artemis-accords/, plain curl; text extracted with pypdf).
- ``eiti/<slug>.html``: the EITI page of each implementing country linked from
  https://eiti.org/countries, and of Burkina Faso, which withdrew (plain curl). The date is
  "Joined".
- ``bipm/m_<code>.html`` and ``bipm/a_<code>.html``: the BIPM page of each Member State and
  Associate (https://www.bipm.org/web/guest/countries/<code>, linked from
  https://www.bipm.org/en/member-states and https://www.bipm.org/en/associates, plain curl).
- ``ehea/<slug>.html``: the EHEA page of each member (https://ehea.info/member/<slug>/, the slugs
  from the WordPress API https://ehea.info/wp-json/wp/v2/member, plain curl). The year is "Date of
  entry".
- ``cost/<slug>.html``: the COST page of each member country (https://www.cost.eu/about/members/<slug>/,
  linked from the members page, plain curl). The year is "Member since".
- ``aalco/listmemberstates.html``: https://www.aalco.int/listmemberstates (plain curl), the
  AALCO's members with their year of joining.
- ``oecd/oecd_0449.json`` and ``oecd/lists.json``: the OECD Legal Instruments API behind
  https://legalinstruments.oecd.org (``/api/instruments/OECD-LEGAL-0449?lang=en`` and
  ``/api/lists?lang=en``, plain curl): the adherence items of the Recommendation on Artificial
  Intelligence and the list of countries, with the OECD Members' accession dates.
- ``iora/member-states.html``: https://www.iora.int/en/about/member-states (plain curl), each
  Member State with its year of membership.
- ``iucn/state/<slug>.html``: the page of each IUCN State Member, linked from the Members Directory
  filtered on the State category (https://iucn.org/our-union/members/iucn-members?mbr_cgry=1562&page=<n>,
  pages 0 to 8, plain curl). The year is "Member since".
- ``osce/<slug>.html``: the OSCE's page of each participating State
  (https://www.osce.org/country/<slug>, plain curl, linked from
  https://www.osce.org/participating-states), "Participating since" year.
- The rosters of ``RESCUEAGREEMENT`` and ``LIABILITYCONVENTION`` were reviewed against UNOOSA's
  "Status of International Agreements relating to activities in outer space as at 1 January
  2026" (A/AC.105/C.2/2026/CRP.9/Rev.1, plain curl). Its table is rotated and its text loses
  the columns, so each cell was read by position with macOS PDFKit and checked against the
  rendered page and the table's totals (100 R in both columns). The corrections are ROSTER_ADD
  and ROSTER_REMOVE; the dates come from the Netherlands tables.
- ``record:<ID>`` sources read no file: they take the ``joined`` dates of another record whose
  membership defines this one's. ``PACE`` takes those of ``COE`` (every member of the Council of
  Europe is represented in the Assembly), ``EIB`` and ``CJEU`` those of ``EU``.

Without ``--write`` nothing is changed and the comparison is printed. With ``--write`` the
script applies the roster corrections and writes ``data/schemas/includes_joined_depositaries.yaml``, the reviewed manifest that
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
# Records of the seventh to nineteenth batches, read a day later.
SEVENTH = {
    "ACTHPR", "AFREC", "RESCUEAGREEMENT", "LIABILITYCONVENTION",
    "ESM", "ACS", "CEB", "CIEC", "IALA", "IHO", "OIV", "EPPO", "EBRD", "IDEA", "IDLO", "IIR", "ICSG",
    "PAP", "COPUOS", "PFP", "AIIB", "OSCE", "IPPC", "OIML", "EULACFOUNDATION", "AFDF", "ACWL", "RECAAP", "NWFZ", "ISBD", "NSG", "SELA", "SKAO", "SCAR",
    "WOAH", "ICCROM", "FAO", "ECT", "IACA", "ARTEMISACCORDS", "EITI", "BIPM", "EHEA", "COST", "AALCO",
    "OECDAIPRINCIPLES", "IOR-ARC",
}
RETRIEVED_SEVENTH = "2026-12-11"
# Thirteenth to nineteenth batches, read a day later.
THIRTEENTH = {
    "NWFZ", "ISBD", "NSG", "SELA", "SKAO", "SCAR", "WOAH", "ICCROM", "FAO", "ECT", "IACA", "ARTEMISACCORDS", "EITI", "BIPM",
    "EHEA", "COST", "AALCO", "OECDAIPRINCIPLES", "IOR-ARC",
}
RETRIEVED_THIRTEENTH = "2026-12-12"
# Twentieth batch, read on 2026-12-14.
TWENTIETH = {"IUCN"}
RETRIEVED_TWENTIETH = "2026-12-14"
MANIFEST = ROOT / "data" / "schemas" / "includes_joined_depositaries.yaml"

UN_URL = "https://www.un.org/en/about-us/member-states"
UNODA_URL = "https://treaties.unoda.org/t/{short}"
WIPO_URL = "https://www.wipo.int/wipolex/en/treaties/ShowResults?search_what=C&treaty_id=1"
IMF_URL = "https://www.imf.org/external/np/sec/memdir/memdate.htm"
ICAO_URL = "https://www.icao.int/sites/default/files/secretariat/legal/CurrentListofParties/Chicago_EN.pdf"
OPCW_URL = "https://www.opcw.org/about-us/member-states"
UNCLOS_URL = "https://treaties.un.org/Pages/ViewDetailsIII.aspx?src=TREATY&mtdsg_no=XXI-6&chapter=21&clang=_en"
UNTC_MANIFEST = ROOT / "data" / "schemas" / "includes_joined_untc.yaml"
NL_URL = "https://treatydatabase.overheid.nl/en/Treaty/Details/{id}_p.html"
NL_SOURCE = "Treaty Database of the Netherlands - {title}, parties"
FEDLEX_URL = "https://www.fedlex.admin.ch/eli/cc/{eli}/fr"
FEDLEX_SOURCE = "Fedlex, Classified Compilation of Swiss federal law - SR {sr}, {title}, scope of application as at {date}"
WHO_URL = "https://treaties.un.org/Pages/ViewDetails.aspx?src=TREATY&mtdsg_no=IX-1&chapter=9&clang=_en"
UNWTO_URL = "https://www.unwto.org/member-states"
IOM_URL = "https://www.iom.int/member-states"
WCO_URL = "https://www.wcoomd.org/-/media/wco/public/global/pdf/about-us/wco-members/list-of-members-with-membership-date.pdf"
HCCH_URL = "https://www.hcch.net/en/instruments/conventions/status-table/?cid=29"
IOPC_URL = "https://iopcfunds.org/about-us/membership/a-z-listing/"
COE_URL = "https://www.coe.int/en/web/conventions/full-list?module=signatures-by-treaty&treatynum=001"
EU_URL = "https://european-union.europa.eu/principles-countries-history/eu-countries_en"
AU_URL = "https://au.int/sites/default/files/treaties/{file}"
UNOOSA_URL = (
    "https://www.unoosa.org/res/oosadoc/data/documents/2026/aac_105c_22026crp/aac_105c_22026crp_9rev_1_0_html/"
    "AC105_C2_2026_CRP09Rev01E.pdf"
)
UNTC_GRID = "ctl00_ctl00_ContentPlaceHolder1_ContentPlaceHolderInnerPage_tblgrid"
# Rows of states that no longer exist in the Netherlands party tables.
NL_HISTORICAL = ("Austria/Hungary", "Kingdom of Sweden and Norway")
# Intergovernmental organizations in the Netherlands tables of the space treaties: they declared
# acceptance of the rights and obligations and are not listed in the records.
NL_ORGANIZATIONS = ("ESA (", "EUMETSAT (", "EUTELSAT IGO (", "EIB (", "AfDB (")

ALIASES = {
    "afghanistan islamic rep of afghanistan": "AF",
    "bahamas the": "BS",
    "bolivia plurinational state of": "BO",
    "congo": "CG",
    "congo republic of": "CG",
    "congo democratic republic of the zaire": "CD",
    "dpr of korea": "KP",
    "cote d ivoire": "CI",
    "cote d ivoire ivory coast": "CI",
    "democratic people s republic of korea": "KP",
    "democratic republic of the congo": "CD",
    "eu european union": "EU",
    "european union": "EU",
    "central african rep": "CF",
    "democratic rep of congo": "CD",
    "sao tome principe": "ST",
    "sahrawi arab democratic republic": "EH",
    "cape verde": "CV",
    "gambia republic of the": "GM",
    "gambia the": "GM",
    "iran islamic republic of": "IR",
    "iran islamic republic of iran": "IR",
    "korea": "KR",
    "kyrgyz republic kyrgyzstan": "KG",
    "kyrghyz republic": "KG",
    "hong kong special administrative region": "HK",
    "lao people s democratic republic": "LA",
    "macedonia former yugoslav republic of": "MK",
    "naoero": "NR",
    "micronesia federated states of": "FM",
    "netherlands kingdom of the": "NL",
    "netherlands the kingdom of the": "NL",
    "republic of korea": "KR",
    "republic of korea the": "KR",
    "republic of moldova": "MD",
    "sao tome e principe": "ST",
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
    # WHO: the United States and Argentina announced their withdrawal in 2025 and are still
    # members in the record; the UNTC table shows no withdrawal, so their dates wait for a
    # roster review. Yemen: the table gives Democratic Yemen's acceptance
    # of 6 May 1968 (end note 13), not the date of the Yemen Arab Republic.
    ("WHO", "US"): "skip",
    ("WHO", "AR"): "skip",
    ("WHO", "YE"): "skip",
    # WHO: the record follows WHO's Basic Documents (Annex 1), which date Saint Vincent and the
    # Grenadines one day later (1983-09-02) and Niue one day earlier (1994-05-04) than the UNTC table.
    ("WHO", "VC"): "skip",
    ("WHO", "NU"): "skip",
    # UNWTO: the Bahamas entry repeats the region in its "Admission" field (membership 1975-1978
    # under "Previously"), so its current admission year is unknown.
    ("UNWTO", "BS"): "skip",
    # UNESCO: the Netherlands table gives the United States' return of 2003, not the one of 2023.
    # Israel withdrew at the end of 2018; it keeps its 1949 date as a former member.
    ("UNESCO", "US"): "skip",
    ("UNESCO", "IL"): "date_former",
    # WMO: the member territories (Curaçao and Sint Maarten, Hong Kong, Macao, New Caledonia,
    # French Polynesia) are not treaty parties; Timor-Leste is not in the Netherlands table.
    ("WMO", "CW"): "skip",
    ("WMO", "HK"): "skip",
    ("WMO", "MO"): "skip",
    ("WMO", "NC"): "skip",
    ("WMO", "PF"): "skip",
    ("WMO", "TL"): "skip",
    # ITSO: Estonia, Montenegro and Serbia are members but have no row in the Netherlands table.
    ("ITSO", "EE"): "skip",
    ("ITSO", "ME"): "skip",
    ("ITSO", "RS"): "skip",
    # IOM: the roster matches IOM's Member States page (174 states, checked 2026-12-10). The
    # Netherlands table lacks Barbados and the Russian Federation and still lists Nicaragua,
    # which is no longer on IOM's page.
    ("IOM", "BB"): "skip",
    ("IOM", "RU"): "skip",
    ("IOM", "NI"): "skip",
    # EUTELSAT: Montenegro is a member but has no row in the Netherlands table.
    ("EUTELSAT", "ME"): "skip",
    # Pelindaba: the Sahrawi Republic is listed by the record but not by UNODA.
    ("PELINDABA", "EH"): "skip",
    # Members that the Netherlands tables lack or show as withdrawn: EMBL: the Czech Republic, and
    # Italy (the table shows its 1994 withdrawal, not its return); ESA: Greece and Luxembourg
    # (2005); IEA: Norway, which takes part under a separate agreement, not the Program.
    ("EMBL", "CZ"): "skip",
    ("EMBL", "IT"): "skip",
    ("ESA", "GR"): "skip",
    ("ESA", "LU"): "skip",
    ("IEA", "NO"): "skip",
    # Space treaties: parties in UNOOSA's status table (A/AC.105/C.2/2026/CRP.9/Rev.1, as at
    # 1 January 2026) with no ratification date in the Netherlands table. Slovakia succeeded to
    # Czechoslovakia, whose row the table leaves out.
    ("RESCUEAGREEMENT", "GE"): "skip",
    ("RESCUEAGREEMENT", "PA"): "skip",
    ("RESCUEAGREEMENT", "SK"): "skip",
    ("LIABILITYCONVENTION", "BH"): "skip",
    ("LIABILITYCONVENTION", "CO"): "skip",
    ("LIABILITYCONVENTION", "LT"): "skip",
    ("LIABILITYCONVENTION", "PT"): "skip",
}

# Ninth batch: members of the record with no row in the Netherlands table (these tables lag behind
# the organizations' own lists of members), and parties in the table that the record does not list
# as members. The second group is left for a roster review against the organization's own list:
# the lists of the IIR, IDLO and ICSG could not be read (404 or a bot check, 2026-12-11).
NL_GAPS = {
    "CEB": ["AD", "UA", "XK"],
    # The Netherlands (an associate member for Aruba, Curaçao and Sint
    # Maarten) is not a country member.
    "ACS": ["NL"],
    "EBRD": [
        "AE", "AL", "AM", "AZ", "BA", "BJ", "BY", "CI", "CN", "CZ", "DZ", "EE", "GE", "GH", "GI",
        "HR", "IN", "IQ", "JO", "KE", "KG", "KZ", "LB", "LT", "LV", "MA", "MD", "ME", "MK", "MN",
        "NG", "NZ", "RS", "SI", "SK", "SM", "SN", "TJ", "TM", "UA", "UZ", "XK", "EU",
    ],
    "IHO": ["AL", "AO", "BG", "BS", "CV", "GH", "GM", "GY", "IQ", "KE", "KI", "LB", "LT", "MT", "PA", "SB", "SC", "VU", "WS"],
    "OIV": ["AL", "GB", "ME", "MX", "TR"],
    "EPPO": ["AZ", "BA", "BY", "CZ", "GE", "GG", "JE", "KG", "KZ", "LT", "MD", "ME", "MT", "RS", "SK", "TN", "UZ"],
    "IDEA": ["BB", "BE", "BJ", "BW", "DO", "EE", "FR", "ID", "LU", "PA", "PH", "PT", "TN"],
    # IDLO: the OPEC Fund for International Development is a member organization; Norway is a party
    # in the table but not in the record.
    "IDLO": ["BS", "CY", "HN", "LR", "ML", "MN", "MR", "NE", "PK", "QA", "SE", "TR", "UG", "VN", "OFID", "NO"],
    "IIR": [
        "AE", "BF", "BJ", "CG", "CZ", "HR", "IN", "JP", "LB", "MG", "MK", "PL", "QA", "RS", "SA",
        "SD", "SI", "SK", "TN", "TR", "US", "UZ", "VN", "BE", "CF", "CL", "PT", "SN", "ZA",
    ],
    "ICSG": ["AU", "CD", "IR", "IT", "KZ", "MN", "GR", "ZM"],
    # IPPC: the record lists the countries and territories on the IPPC website; the table has 171
    # states and the EU. The territories and the states it lacks (recent parties, or not parties)
    # are held.
    "IPPC": [
        "AD", "AF", "AI", "AO", "AS", "BJ", "BM", "BN", "CD", "GF", "GG", "GM", "GP", "GU", "JE",
        "KI", "KY", "KZ", "LI", "LS", "MC", "MH", "MP", "MQ", "MS", "NC", "NR", "PF", "PR", "RE",
        "SG", "SM", "SO", "SS", "TC", "TJ", "TK", "TL", "TM", "UZ", "VG", "VI", "VU", "WF", "YT",
        "ZW",
    ],
    # OIML: Member States the table lacks, and parties the record does not list as Member States
    # (Venezuela is a Corresponding Member; the others are on neither OIML list).
    "OIML": ["CA", "HR", "KE", "KH", "ME", "RS", "TN", "UA", "CM", "CU", "GN", "KP", "LB", "VE"],
    # EU-LAC Foundation: members on the Foundation's list that the table shows without ratification.
    "EULACFOUNDATION": ["BB", "BS", "CO", "CR", "GT", "GY", "HN", "HT", "SR", "TT", "VE"],
    # African Development Fund: State Participants the table lacks.
    "AFDF": ["AO", "IE", "LU", "TR"],
    "RECAAP": ["DE", "NO", "US"],
}
# Nuclear-weapon-free zones: the record lists the signatories of the Pelindaba Treaty that have not
# ratified it, the Sahrawi Republic (a party for the African Union, not in the UNODA table) and
# Mongolia, whose single-state status rests on General Assembly resolution 53/77 D, not on a
# zone treaty. The UNODA table gives the Marshall Islands as acceding to the Treaty of Rarotonga
# on 3 March 2025, which the Rarotonga record gives as a signature only.
# SELA: the record has Jamaica as a former member (roster check of 2026-10-22, when SELA counted 25
# Member States); the Member States page still lists it with its membership date.
REVIEWED[("SELA", "JM")] = "date_former"
NL_GAPS["NWFZ"] = ["CF", "DJ", "EG", "EH", "ER", "LR", "SD", "SL", "SO", "SS", "ST", "UG", "MN", "MH"]
REVIEWED.update({(bloc, code): "skip" for bloc, codes in NL_GAPS.items() for code in codes})
# Fifteenth batch, Fedlex scope tables: members with no row (the tables were last updated in 2020
# for WOAH and 2025 for ICCROM), territories the table lists under France and the Netherlands,
# Lithuania (two WOAH rows, 1931 and 1932), and parties that the organizations' own lists leave
# out (WOAH's list of Delegates has neither Dominica nor Monaco; ICCROM's 139 Member States leave
# out Denmark, North Korea, Latvia and Somalia, and the United States withdrew on 7 January 2026).
FEDLEX_GAPS = {
    "WOAH": ["CW", "NC", "EC", "VC", "LT", "DM", "MC"],
    "ICCROM": ["SM", "DK", "KP", "LV", "SO", "US"],
}
REVIEWED.update({(bloc, code): "skip" for bloc, codes in FEDLEX_GAPS.items() for code in codes})
# FAO: Nicaragua, an original member, has withdrawn; the record keeps it as a former member.
REVIEWED[("FAO", "NI")] = "date_former"
# Sixteenth batch. ECT: Belarus signed and applied the Treaty provisionally but never ratified it,
# so the Swiss scope table has no row for it; the former Contracting Parties take their entry into
# force from the 2006 table. IACA: the two founding member organizations ratified before the
# Agreement entered into force on 8 March 2011, on no date the notices give.
REVIEWED[("ECT", "BY")] = "skip"
REVIEWED.update({("ECT", code): "date_former" for code in ("DE", "DK", "ES", "FR", "GB", "IT", "LT", "LU", "NL", "PL", "PT", "SI")})
REVIEWED.update({("IACA", code): "skip" for code in ("EPLO", "ICMPD")})
REVIEWED.update({
    # The Democratic Republic of the Congo, Eritrea, Guinea and Somalia have not ratified the 2001
    # Protocol on the Pan-African Parliament (African Union status list of 16 May 2019).
    ("PAP", "CD"): "skip",
    ("PAP", "ER"): "skip",
    ("PAP", "GN"): "skip",
    ("PAP", "SO"): "skip",
    # The Czech Republic took Czechoslovakia's seat in 1993; the table gives no year for that.
    ("COPUOS", "CZ"): "skip",
    # Malta signed in 1995, suspended its participation in 1996 and returned in 2008; the page
    # gives only the first signature.
    ("PFP", "MT"): "skip",
    ("PFP", "FI"): "date_former",
    ("PFP", "SE"): "date_former",
})
REVIEWED.update({
    # AIIB: the five prospective members on the Bank's list, and Benin, which is on neither list.
    ("AIIB", "BJ"): "skip",
    ("AIIB", "BO"): "skip",
    ("AIIB", "CO"): "skip",
    ("AIIB", "LB"): "skip",
    ("AIIB", "NG"): "skip",
    ("AIIB", "VE"): "skip",
    # OSCE: the page gives 1973 for Serbia, whose participation as the Federal Republic of
    # Yugoslavia was suspended from 1992 until its admission on 10 November 2000.
    ("OSCE", "RS"): "skip",
})

# Blocs whose recorded ``joined`` values are kept where they differ from the source, which then dates
# only the members without one. ACWL: the record gives the accession month from the ACWL's list of members.
KEEP_RECORDED = {"ACWL"}
# Blocs whose source dates only some members (country pages that do not all give a year; for IUCN,
# the State Members among the countries on the roster): the members without a date are held without
# being listed.
PARTIAL_SOURCES = {"ISBD", "IUCN"}
# Statuses other than ``member`` whose entries are dated too, per bloc.
EXTRA_STATUSES = {"SCAR": {"associate_member"}, "FAO": {"associate_member"}, "BIPM": {"associate_member"}, "COST": {"cooperating"}}

# Recorded ``joined`` values that the source corrects, applied to the YAML files with --write: the
# AIIB record gave 16 January 2016, the day the Bank opened, to its founding members, including
# those that ratified later (Brazil in 2020), and Canada the date its membership was approved.
JOINED_FIXES = {"AIIB": {"2016-01-16", "2017-03-19"}}
# Signatories that left the Partnership for Peace when they joined NATO and are not in the record.
REVIEWED.update({("PFP", code): "skip" for code in ["AL", "BG", "CZ", "EE", "HR", "HU", "LT", "LV", "ME", "MK", "PL", "RO", "SI", "SK"]})

# Reviewed roster corrections, applied to the YAML files with --write. Space treaties: the parties
# are those marked R in UNOOSA's status table of 1 January 2026 (A/AC.105/C.2/2026/CRP.9/Rev.1),
# and on the Rescue Agreement also Oman and Paraguay, whose accessions of 4 February 2022 and 26
# January 2024 the Treaty Database of the Netherlands records and the UNOOSA table does not. The
# Rescue Agreement record listed eight states that neither source shows as parties or signatories.
ROSTER_ADD = {
    "RESCUEAGREEMENT": ["GE", "HR", "KP", "LY", "NI", "OM", "PA", "PY", "SA", "VC"],
    "LIABILITYCONVENTION": [
        "AE", "AM", "BA", "BH", "CU", "DZ", "ES", "HR", "IT", "KP",
        "KR", "KZ", "LT", "MA", "NI", "NO", "PE", "RS", "SY", "TT",
    ],
}
# IALA: the parties to the Convention on the International Organization for Marine Aids to Navigation
# that the Treaty Database of the Netherlands records and the record lacked (in force for them from
# 9 January to 21 June 2026; Vanuatu's ratification is of 23 April 2026).
ROSTER_ADD["IALA"] = ["AZ", "BN", "CM", "EC", "EE", "KW", "LY", "VU"]
# ACWL: Fiji and Tonga acceded on 31 August and 21 October 2026 (the Treaty Database of the
# Netherlands); the Agreement entered into force for them 30 days later.
ROSTER_ADD["ACWL"] = ["FJ", "TO"]
# Timor-Leste acceded to the Treaty of Bangkok on 25 October 2025 (UNODA; already on BANGKOK).
ROSTER_ADD["NWFZ"] = ["TL"]
ROSTER_REMOVE = {"RESCUEAGREEMENT": ["BD", "BH", "BN", "DM", "DZ", "EE", "GD", "SB"]}
# ECT: Contracting Parties in the Swiss scope table of 2 October 2025 that the record lacked, and
# the withdrawals that have taken effect, with the dates of notification and effect from the
# Official Compilation (RO 2024 158, 2025 482, 2025 668). The European Union and Euratom, which
# withdrew with effect from 28 June 2025, are not on the roster.
ROSTER_ADD["ECT"] = ["AF", "AT", "BE", "BG", "FI", "IE", "JO", "ME", "YE"]
ECT_WITHDRAWALS = {
    "IT": ("2014-12-31", "2016-01-01", "RO 2024 158"),
    "FR": ("2022-12-07", "2023-12-08", "RO 2024 158"),
    "DE": ("2022-12-19", "2023-12-20", "RO 2024 158"),
    "PL": ("2022-12-28", "2023-12-29", "RO 2024 158"),
    "LU": ("2023-06-16", "2024-06-17", "RO 2024 158"),
    "SI": ("2023-10-13", "2024-10-14", "RO 2024 158"),
    "PT": ("2024-02-01", "2025-02-02", "RO 2024 158"),
    "ES": ("2024-04-16", "2025-04-17", "RO 2025 482"),
    "GB": ("2024-04-26", "2025-04-27", "RO 2025 482"),
    "NL": ("2024-06-27", "2025-06-28", "RO 2025 482"),
    "DK": ("2024-09-03", "2025-09-04", "RO 2025 482"),
    "LT": ("2025-08-07", "2026-08-08", "RO 2025 668"),
}
# Artemis Accords: the signatories from 31 August to 28 October 2026 in NASA's list.
ROSTER_ADD["ARTEMISACCORDS"] = ["AL", "CI", "DJ", "HR", "SM", "TR", "UZ", "VN"]
ROSTER_FORMER = {
    "ECT": {
        code: (effect, f"Notified its withdrawal on {notified}, effective {effect} (Swiss Official Compilation, {ro})")
        for code, (notified, effect, ro) in ECT_WITHDRAWALS.items()
    },
    # Burkina Faso's EITI page gives "Left 3 December 2026", the date of its letter of withdrawal.
    "EITI": {"BF": ("2026-12-03", "Withdrew by a letter of 3 December 2026 to the EITI Board Chair (EITI country page)")},
}
REVIEWED[("EITI", "BF")] = "date_former"
# Kazakhstan's EHEA page gives no date of entry (it joined at the 2010 Budapest-Vienna conference).
REVIEWED[("EHEA", "KZ")] = "skip"


def edit_roster(text, bloc):
    """Apply ROSTER_ADD, ROSTER_REMOVE and ROSTER_FORMER; move ``membership_count``.

    A roster sorted by id stays sorted; new entries go at the end of an unsorted one.

    Corrections already in the file are skipped, so the script can be run again.
    """
    lines = text.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith("includes:"))
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^[A-Za-z_]", lines[i])), len(lines))
    entries, current = [], None
    for line in lines[start + 1:end]:
        if line.startswith("- "):
            current = [line]
            entries.append(current)
        else:
            current.append(line)
    ident = {i: re.match(r"- id: ['\"]?([^'\"\n]+)", e[0]).group(1) for i, e in enumerate(entries)}
    kept = [e for i, e in enumerate(entries) if ident[i] not in ROSTER_REMOVE.get(bloc, [])]
    present = {ident[i] for i in range(len(entries))}
    for code in ROSTER_ADD.get(bloc, []):
        if code in present:
            continue
        label = yaml.safe_load((ROOT / "data" / "countries" / f"{code}.yaml").read_text(encoding="utf-8"))["name"]
        quoted = code if isinstance(yaml.safe_load(code), str) else f"'{code}'"  # 'NO' would load as False
        kept.append([f"- id: {quoted}\n", f"  name: {label}\n", "  type: country\n", "  status: member\n"])
    former, converted, appended = ROSTER_FORMER.get(bloc, {}), 0, 0
    for entry in kept:
        code = re.match(r"- id: ['\"]?([^'\"\n]+)", entry[0]).group(1)
        if code in former and "  status: member\n" in entry:
            left, note = former[code]
            at = entry.index("  status: member\n")
            entry[at] = "  status: former_member\n"
            at += 2 if at + 1 < len(entry) and entry[at + 1].startswith("  joined:") else 1
            entry[at:at] = [f"  left: '{left}'\n", f"  note: {note}\n"]
            converted += 1
    for code, (left, note) in former.items():
        if code in present:
            continue
        label = yaml.safe_load((ROOT / "data" / "countries" / f"{code}.yaml").read_text(encoding="utf-8"))["name"]
        kept.append([f"- id: {code}\n", f"  name: {label}\n", "  type: country\n", "  status: former_member\n",
                     f"  left: '{left}'\n", f"  note: {note}\n"])
        appended += 1
    ids = [ident[i] for i in range(len(entries))]
    if ids == sorted(ids):
        kept.sort(key=lambda e: re.match(r"- id: ['\"]?([^'\"\n]+)", e[0]).group(1))
    delta = len(kept) - len(entries) - appended - converted
    body = "".join("".join(e) for e in kept)
    out = "".join(lines[:start + 1]) + body + "".join(lines[end:])
    return re.sub(r"^membership_count: (\d+)$", lambda m: f"membership_count: {int(m.group(1)) + delta}", out, flags=re.M)


def fix_joined(text, bloc, dates):
    """Replace the recorded ``joined`` values listed in JOINED_FIXES with the source's dates."""
    out, code = [], None
    for line in text.splitlines(keepends=True):
        match = re.match(r"- id: ['\"]?([^'\"\n]+)", line)
        if match:
            code = match.group(1)
        old = re.fullmatch(r"  joined: '?(\d{4}-\d\d-\d\d)'?\n", line)
        if old and old.group(1) in JOINED_FIXES[bloc] and code in dates:
            line = f"  joined: '{dates[code]}'\n"
        out.append(line)
    return "".join(out)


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
    candidates = [name, re.sub(r"\s*\([^)]*\)\s*$", "", name), re.sub(r"[,]?\s*Principality of$", "", name)]
    if name.count(",") == 1:
        # "Fiji, Republic of" -> "Republic of Fiji", then "Fiji". The reordered name comes first,
        # so "Congo, Democratic Republic of the" is not taken for the Congo.
        before, after = (part.strip() for part in name.split(","))
        candidates += [f"{after} {before}", before]
    for candidate in candidates:
        code = names.get(norm(candidate))
        if code:
            return code
    raise SystemExit(f"no country code for {raw!r}")


FORMAL_PREFIX = re.compile(
    r"^(?:Commonwealth of|Democratic Socialist Republic of|Federal Republic of|Islamic Republic of|Kingdom of|"
    r"People's Republic of|Republic of|Sultanate of|Union of|United Republic of)\s+"
)


def lookup_formal(names, name):
    """``lookup`` for formal names ("Republic of Maldives", "Union of Comoros"): the full name first,
    then without the prefix, so "Republic of Korea" keeps its own entry."""
    if norm(name) not in names:
        name = FORMAL_PREFIX.sub("", name)
    return lookup(names, name)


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


def nl_date(cell):
    match = re.search(r"(\d\d)-(\d\d)-(\d{4})", cell)
    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}" if match else None


ISDB_PREFIX = (
    r"^(?:the )?(?:(?:Islamic|Federal|Arab|Co-operative|People's|People's Democratic|Hashemite) )?"
    r"(?:Republic|Kingdom|State|Sultanate|Union) of (?:the )?"
)
ISDB_NAMES = {"Gabonese Republic": "Gabon", "Togolese Republic": "Togo", "Kyrgyz Republic": "Kyrgyzstan"}


def isdb_members(directory, names):
    """Date or year a member joined, from the IsDB page of each member country ("Kuwait joined the
    IsDB on August 12, 1974", "Since Albania's membership in 1993"); ``index.html`` is the Member
    Countries page that links them. Pages that give neither phrase leave the member undated."""
    index = (directory / "index.html").read_text(encoding="utf-8")
    links = {}
    for slug, label in re.findall(r'href="/([a-z0-9-]+)"[^>]*>(.*?)</a>', index[index.find("The present membership of the Bank"):], re.S):
        label = text_of(label).strip()
        if label and slug not in links and (directory / f"{slug}.html").exists():
            links[slug] = label
    out = {}
    for slug, label in links.items():
        for candidate in (label, re.sub(ISDB_PREFIX, "", label.replace("’", "'")), ISDB_NAMES.get(label, "")):
            code = names.get(norm(re.sub(r"[\d ,]+$", "", candidate).strip())) if candidate else None
            if code:
                break
        else:
            raise SystemExit(f"no country code for {label!r}")
        page = text_of((directory / f"{slug}.html").read_text(encoding="utf-8"))
        joined = re.search(
            r"joined (?:the )?(?:IsDB|Islamic Development Bank(?: \(IsDB\))?) (?:on|in) "
            r"((?:\d{1,2}(?:st|nd|rd|th)? )?(?:[A-Z][a-z]+ )?(?:\d{1,2}, )?\d{4})", page)
        since = re.search(r"Since (?:[A-Z][\w-]*(?:’|')s )?membership in (\d{4})", page)
        if joined:
            text = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", joined.group(1))
            for fmt, length in (("%d %B %Y", 10), ("%B %d, %Y", 10), ("%B %Y", 7), ("%Y", 4)):
                try:
                    out[code] = datetime.strptime(text, fmt).date().isoformat()[:length]
                    break
                except ValueError:
                    pass
            else:
                raise SystemExit(f"cannot read {text!r} on {slug}")
        elif since:
            out[code] = since.group(1)
    return out


# German names in the Austrian Federal Law Gazette (the country records carry no German names).
DE_NAMES = {
    "Ägypten": "EG", "Albanien": "AL", "Argentinien": "AR", "Armenien": "AM", "Aserbaidschan": "AZ",
    "Australien": "AU", "Bangladesch": "BD", "Bolivien": "BO", "Bosnien und Herzegowina": "BA", "Botsuana": "BW",
    "Brasilien": "BR", "Bulgarien": "BG", "Dschibuti": "DJ", "Ehemalige jugoslawische Republik Mazedonien": "MK",
    "Finnland": "FI", "Georgien": "GE", "Griechenland": "GR", "Indien": "IN", "Indonesien": "ID", "Irak": "IQ",
    "Jordanien": "JO", "Kambodscha": "KH", "Kasachstan": "KZ", "Katar": "QA", "Kenia": "KE", "Kirgisistan": "KG",
    "Kroatien": "HR", "Lettland": "LV", "Libanon": "LB", "Libyen": "LY", "Litauen": "LT", "Luxemburg": "LU",
    "Malediven": "MV", "Mexiko": "MX", "Moldau": "MD", "Mongolei": "MN", "Mosambik": "MZ", "Österreich": "AT",
    "Philippinen": "PH", "Republik Korea": "KR", "Rumänien": "RO", "Russische Föderation": "RU",
    "Saudi-Arabien": "SA", "Serbien": "RS", "Slowakei": "SK", "Slowenien": "SI", "Spanien": "ES",
    "Syrien – Arabische Republik": "SY", "Tschechische Republik": "CZ", "Türkei": "TR", "Ungarn": "HU",
    "Zypern": "CY", "Internationale Organisation für Migration (IOM)": "IOM",
    "EUCLID (Euclid University / Pôle Universitaire Euclide)": "EUCLID",
}
DE_MONTHS = dict(zip(
    "Jänner Februar März April Mai Juni Juli August September Oktober November Dezember".split(), range(1, 13), strict=True
))
DE_DATE = r"(\d{1,2})\. (" + "|".join(DE_MONTHS) + r") (\d{4})"


def iaca_parties(directory, names):
    """``{code: date}`` of deposit from the Austrian Federal Law Gazette (``iaca/BGBLA_*.html``).

    BGBl. III Nr. 22/2011 gives Austria's ratification; each later notice on the Agreement's scope
    (Geltungsbereich) gives the parties that deposited an instrument since the previous one, as a
    table of names and dates or as a sentence.
    """
    out = {}
    for path in sorted(directory.glob("BGBLA_*.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", page))))
        text = text[text.find("Kundmachung des Bundeskanzlers"):] if "Kundmachung des Bundeskanzlers" in text else text
        found = []
        table = re.search(r"Staaten: Datum der Hinterlegung der [^:]*: (.*?)(?: Anlässlich| [A-ZÄÖÜ][a-zäöü]+ $|$)", text)
        if table:
            found += re.findall(r"([A-ZÄÖÜ][^\d]*?) " + DE_DATE, table.group(1))
        found += re.findall(r"(?:hat|ist) (?:der |die |das )?([A-ZÄÖÜ][^\d]{1,60}?) am " + DE_DATE + r" (?:seine|ihre)", text)
        found += re.findall(r"ist (EUCLID \([^)]*\)) dem Übereinkommen .*? am " + DE_DATE + r" beigetreten", text)
        austria = re.search(r"Ratifikationsurkunde wurde am " + DE_DATE + " hinterlegt", text)
        if austria:
            found.append(("Österreich", *austria.groups()))
        for name, day, month, year in found:
            code = DE_NAMES.get(name.strip()) or lookup(names, name.strip())
            out[code] = f"{year}-{DE_MONTHS[month]:02d}-{int(day):02d}"
    return out


def nsg_participants(path, names):
    """Year of adherence of each Participating Government on the NSG's Participants page, rows
    "Argentina (1994)"; Czechia and Slovakia carry the page's note, participation from 5 March 1993."""
    text = text_of(path.read_text(encoding="utf-8"))
    body = text[text.find("respective year of adherence"):text.find("Chair Country")]
    note = re.search(r"participation date (\d{1,2} \w+ \d{4})", body)
    out = {}
    for name, year, star in re.findall(r"([A-Z][\w. ]*?[a-z.]) \((\d{4})(\*?)\)", body):
        name = {"Rep. of Korea": "Republic of Korea", "U.K.": "United Kingdom", "U.S.": "United States"}.get(name.strip(), name.strip())
        out[lookup(names, name)] = datetime.strptime(note.group(1), "%d %b %Y").date().isoformat() if star else year
    return out


SELA_NAMES = {
    "REPUBLIC OF ARGENTINA": "AR", "COMMONWEALTH OF THE BAHAMAS": "BS", "República de Barbados": "BB", "Belice": "BZ",
    "ESTADO PLURINACIONAL DE BOLIVIA": "BO", "REPÚBLICA FEDERATIVA DE BRASIL": "BR", "CHILE": "CL",
    "REPÚBLICA DE COLOMBIA": "CO", "REPÚBLICA DE CUBA": "CU", "REPÚBLICA DEL ECUADOR": "EC",
    "REPÚBLICA DE EL SALVADOR": "SV", "REPÚBLICA DE GUATEMALA": "GT", "REPÚBLICA COOPERATIVA DE GUYANA": "GY",
    "REPÚBLICA DE HAITÍ": "HT", "REPÚBLICA DE HONDURAS": "HN", "Jamaica": "JM", "UNITED MEXICAN STATES": "MX",
    "REPÚBLICA DE NICARAGUA": "NI", "REPUBLIC OF PANAMA": "PA", "REPÚBLICA DEL PARAGUAY": "PY",
    "REPÚBLICA DEL PERÚ": "PE", "República Dominicana": "DO", "SURINAME": "SR",
    "REPÚBLICA DE TRINIDAD Y TOBAGO": "TT", "REPÚBLICA ORIENTAL DEL URUGUAY": "UY",
    "REPÚBLICA BOLIVARIANA DE VENEZUELA": "VE",
}
MONTHS = {
    **dict(zip("january february march april may june july august september october november december".split(), range(1, 13), strict=True)),
    **dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), range(1, 13), strict=True)),
}


def sela_members(path):
    """"SELA Membership date" of each Member State on SELA's Member States page, written in English
    or Spanish ("January 10, 1977", "4 de junio de 1976")."""
    out = {}
    text = text_of(path.read_text(encoding="utf-8"))
    for name, raw in re.findall(r"Official Name: (.*?) Capital: .*? SELA Membership date: (.*?) Head of gov", text):
        words = re.sub(r"\bde\b|,", " ", raw.lower()).split()
        day = next(int(w) for w in words if w.isdigit() and len(w) <= 2)
        year = next(int(w) for w in words if w.isdigit() and len(w) == 4)
        month = next(MONTHS[w] for w in words if w in MONTHS)
        out[SELA_NAMES[name]] = f"{year:04d}-{month:02d}-{day:02d}"
    return out


def scar_members(path, names):
    """Start of each Member's current, unbroken membership (associate or full) from SCAR's table of
    Members: cells hold dates or ranges ("2 July 1990 – 3 July 1995; 29 August 2016"); a membership
    that ended and was taken up again more than a day later starts again."""
    page = path.read_text(encoding="utf-8")
    table = re.search(r"<table.*?</table>", page, re.S).group(0)
    day = r"\d{1,2} [A-Z][a-z]+ \d{4}"
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S)[1:]:
        cells = [text_of(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        spans = []
        for cell in cells[1:]:
            for part in filter(None, (p.strip() for p in cell.split(";"))):
                ends = [datetime.strptime(d, "%d %B %Y").date() for d in re.findall(day, part)]
                spans.append((ends[0], ends[1] if len(ends) > 1 else None))
        spans.sort()
        start, end = spans[0]
        for begin, finish in spans[1:]:
            if end is not None and (begin - end).days > 1:
                start = begin
            end = None if finish is None or end is None else max(end, finish)
        name = re.sub(r"\s*\(formerly .*\)$", "", cells[0])
        out[lookup(names, name)] = start.isoformat()
    return out


def nl_parties(path, names, column):
    """``{code: date}`` from a Netherlands party table; ``column`` is "deposit" or "eif"."""
    page = path.read_text(encoding="utf-8", errors="replace")
    table = re.search(r'<table[^>]*id="partijtabel".*?</table>', page, re.S)
    if not table:
        raise SystemExit(f"no party table in {path.name}")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table.group(0), re.S):
        head = re.search(r'<th[^>]*scope="row"[^>]*>(.*?)</th>', row, re.S)
        if not head:
            continue
        name = text_of(head.group(1)).strip()
        cells = [text_of(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        _signature, _provisional, ratification, in_force, renunciation, termination = (cells + [""] * 6)[:6]
        if "(<" in name.replace(" ", "") or name in NL_HISTORICAL or name.startswith(NL_ORGANIZATIONS):
            continue
        end = nl_date(termination) or nl_date(renunciation)
        date = nl_date(ratification) if column == "deposit" else nl_date(in_force)
        # Leave out signatories, parties whose withdrawal has taken effect, and parties for which
        # the treaty is not yet in force.
        if not date or (end and end <= RETRIEVED) or (column == "eif" and date > RETRIEVED):
            continue
        out[lookup(names, name)] = date
    return out


# French names in the Fedlex scope tables that the country records do not carry.
FEDLEX_NAMES = {
    "Bosnie et Herzégovine": "BA", "Chine": "CN", "Chine (Taiwan)": "TW", "Colombie": "CO", "Congo (Brazzaville)": "CG",
    "Congo (Kinshasa)": "CD", "Corée (Nord)": "KP", "Corée (Sud)": "KR", "Micronésie": "FM", "Nioué": "NU",
    "Pays-Bas": "NL", "République tchèque": "CZ", "Saint-Kitts-et-Nevis": "KN", "Union européenne": "EU",
    "États-Unis d’Amérique": "US", "Macédoine": "MK", "Cité du Vatican": "VA",
}
FEDLEX_MONTHS = dict(zip(
    "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(), range(1, 13), strict=True
))
# Rows the scope tables indent under a party, which are territories it extended the treaty to,
# except these members in their own right (the Cook Islands, and the FAO associate members).
FEDLEX_INDENTED_MEMBERS = {"fao": {"CK", "FO", "TK"}}


def fedlex_date(day_month, year):
    match = re.match(r"(\d{1,2})\s*(?:er)?\s+(\S+)$", day_month.strip())
    year_match = re.match(r"(\d{4})", year.strip())
    if not (match and year_match and match.group(2) in FEDLEX_MONTHS):
        return None
    return f"{year_match.group(1)}-{FEDLEX_MONTHS[match.group(2)]:02d}-{int(match.group(1)):02d}"


def fedlex_parties(path, names, column):
    """``{code: date}`` from the scope table (champ d'application) of a Fedlex consolidated text.

    The table has five cells per party: day and month, then year (with "A" for accession or "S"
    for succession) of the instrument, and day and month, then year of entry into force. A party
    listed twice is left out.
    """
    page = path.read_text(encoding="utf-8", errors="replace")
    page = page[page.find("Champ d"):]
    keep = FEDLEX_INDENTED_MEMBERS.get(path.stem, set())
    out, seen = {}, set()
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        raw = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
        if len(raw) != 5:
            continue
        cells = [text_of(re.sub(r"<sup.*?</sup>", "", cell, flags=re.S)).replace("\xa0", " ").strip() for cell in raw]
        name = re.sub(r"(\s+[a-z])?[\s*\d]*$", "", cells[0]).strip()
        dates = {"deposit": fedlex_date(cells[1], cells[2]), "eif": fedlex_date(cells[3], cells[4])}
        if not re.search(r"[A-Za-z]", name) or not dates[column]:
            continue
        if "<dl" in raw[0] or re.match(r"\s*<p[^>]*>\s*(&nbsp;){3}", raw[0]):
            if names.get(norm(name)) not in keep:
                continue
        code = FEDLEX_NAMES.get(name) or lookup(names, name)
        if code in seen:
            out.pop(code, None)
            continue
        seen.add(code)
        out[code] = dates[column]
    return out


def who_members(path, names):
    page = path.read_text(encoding="utf-8", errors="replace")
    start = page.find(f'id="{UNTC_GRID}"')
    table = page[start: page.find("</table>", start)]
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S):
        cells = [text_of(re.sub(r"<sup>.*?</sup>", "", c, flags=re.S)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        match = re.search(r"(\d{1,2} [A-Z][a-z]{2} \d{4})", cells[-1]) if cells else None
        if match:
            out[lookup(names, cells[0])] = datetime.strptime(match.group(1), "%d %b %Y").date().isoformat()
    return out


def unwto_members(path, names):
    page = path.read_text(encoding="utf-8", errors="replace")
    out = {}
    for item in page.split('aria-controls="itemId--')[1:]:
        name = text_of(item[item.find(">") + 1: item.find("</button>")]).strip()
        # "Admission" is the current membership; "Previously" lists earlier ones (Bahrain 1977-1984).
        year = re.search(r"Admission\s*:\s*(\d{4})", text_of(item))
        if year:
            out[lookup(names, name)] = year.group(1)
    return out


def find(names, raw):
    try:
        return lookup(names, raw)
    except SystemExit:
        return None


def split_names(names, line):
    """Split a run of country names with no separator ("Italy Kazakhstan Kyrgyzstan"), longest first."""
    words, out, i = line.split(), [], 0
    while i < len(words):
        for j in range(min(len(words), i + 6), i, -1):
            code = find(names, " ".join(words[i:j]))
            if code:
                out.append(code)
                i = j
                break
        else:
            return None
    return out


def wco_members(path, names):
    """WCO list of Members with membership date (text of the PDF, pages separated by =====)."""
    out, run, dates = {}, [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"Last update: \d{1,2} [A-Z][a-z]+ \d{4}|\d+ / \d+|\*\* Status akin to WCO membership", "", line).strip()
        match = re.fullmatch(r"(?:(.+?)\s+)?(\d\d)/(\d\d)/(\d{4})", line)
        if match and match.group(1):
            out[lookup(names, match.group(1))] = f"{match.group(4)}-{match.group(3)}-{match.group(2)}"
        elif match:
            dates.append(f"{match.group(4)}-{match.group(3)}-{match.group(2)}")
        elif line:
            # One page puts its names on one line and its dates in a column after it.
            codes = split_names(names, line)
            if codes and len(codes) > 1:
                run += codes
    if len(run) != len(dates):
        raise SystemExit(f"WCO: {len(run)} names but {len(dates)} dates in the split column")
    out.update(zip(run, dates, strict=True))
    return out


ROMAN = {r: i + 1 for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII".split())}


def hcch_members(path, names):
    """HCCH status table of the Statute: "EIF" is the date the membership took effect."""
    page = path.read_text(encoding="utf-8", errors="replace")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [text_of(c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) < 5:
            continue
        match = re.fullmatch(r"(\d{1,2})-([IVX]+)-(\d{4})", cells[4])
        if match:
            out[lookup(names, cells[0])] = f"{match.group(3)}-{ROMAN[match.group(2)]:02d}-{int(match.group(1)):02d}"
    return out


def record_members(bloc):
    """``{code: joined}`` of the current members of another intblock record."""
    path = next((ROOT / "data" / "intblocks").rglob(f"{bloc}.yaml"))
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {
        str(inc["id"]): str(inc["joined"])
        for inc in record["includes"]
        if inc.get("status") == "member" and not inc.get("left") and inc.get("joined")
    }


AU_DATE = r"(\d{2}/\d{2}/\d{4}|-)"


def au_date(cell):
    day, month, year = cell.split("/")
    return f"{year}-{month}-{day}"


def au_parties(path, names, in_force):
    """African Union status list (text of the PDF): No, Country, Signature, Ratification, Deposit.

    The date is the deposit of the instrument, or the treaty's entry into force (``in_force``)
    for a state that deposited before it. On one page the rows come out with their signature
    only and the ratification and deposit dates as pairs after them; they are paired in order.
    On another the names come out on one line ("No COUNTRY/PAYS 49 Eswatini 50 Tanzania ...") and
    the deposit dates one per line after the column heading; they are paired in order too.
    """
    rows, short, pairs, column, deposits, in_column = {}, [], [], [], [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        match = re.fullmatch(rf"\d+\s+(.+?)\s+{AU_DATE}\s+{AU_DATE}\s+{AU_DATE}", line)
        if line.startswith("No COUNTRY/PAYS ") and " Total countries" in line:
            head = line[len("No COUNTRY/PAYS "): line.index(" Total countries")]
            column = [lookup(names, m.group(1)) for m in re.finditer(r"\d+\s+(\D+?)(?=\s+\d+\s|$)", head)]
        elif column and line == "DATE DE DEPOT":
            in_column = True
        elif in_column and re.fullmatch(AU_DATE, line):
            deposits.append(line)
        elif in_column and line.startswith("of deposit"):
            in_column = False
        if match:
            rows[lookup(names, match.group(1))] = match.group(4)
        elif re.fullmatch(rf"{AU_DATE}\s+{AU_DATE}", line):
            pairs.append(line.split()[1])
        elif re.match(rf"\d+\s+\D+?\s+{AU_DATE}\s+\d+\s", line):
            head = line.split(" Total ")[0]
            short += [lookup(names, m.group(1)) for m in re.finditer(rf"\d+\s+(\D+?)\s+{AU_DATE}", head)]
    if len(short) != len(pairs):
        raise SystemExit(f"{path.name}: {len(short)} rows without dates but {len(pairs)} date pairs")
    if len(column) != len(deposits):
        raise SystemExit(f"{path.name}: {len(column)} names in a column but {len(deposits)} deposit dates")
    rows.update(zip(short, pairs, strict=True))
    rows.update(zip(column, deposits, strict=True))
    return {code: max(au_date(cell), in_force) for code, cell in rows.items() if cell != "-"}


# Former names on UNOOSA's COPUOS membership page, with the state that holds the seat now.
COPUOS_NAMES = {
    "union of soviet socialist republics": "RU",
    "united arab republic": "EG",
    "united republic of cameroon": "CM",
    "upper volta": "BF",
    "libyan arab jamahiriya": "LY",
}
# Seats of states that no longer exist and whose successors joined under their own names.
COPUOS_DISSOLVED = {"czechoslovakia", "german democratic republic", "yugoslavia"}


def copuos_members(path, names):
    """First year a state is listed on UNOOSA's "Committee on the Peaceful Uses of Outer Space:
    Membership Evolution" table, whose rows give the members after each enlargement."""
    page = path.read_text(encoding="utf-8", errors="replace")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [text_of(cell).strip() for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        members = re.sub(r"\(\s*now [^)]*\)", "", cells[3])
        for raw in re.split(r",\s*|\s&\s|\.\s|\sand (?=Zimbabwe)", members):
            name = re.sub(r"^(and|the)\s+", "", re.sub(r"\s+\d+\s*$", "", raw.strip(" .&"))).strip()
            if not name or norm(name) in COPUOS_DISSOLVED:
                continue
            code = COPUOS_NAMES.get(norm(name)) or lookup(names, name)
            out.setdefault(code, cells[0])
    return out


def pfp_signatories(path, names):
    """Date each state signed the Partnership for Peace Framework Document (nato.int page)."""
    page = html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", path.read_text(encoding="utf-8", errors="replace"))))
    page = re.sub(r'</p>\\r\\n"}}" id="text-[0-9a-f]+" class="cmp-text">', "|", page)
    out = {}
    for name, _signer, day, month, year in re.findall(r"([A-Z][^|]*?)\| \1 ([^|]+?)\| \2 (\d\d)\.(\d\d)\.(\d{4})\|", page):
        out[lookup(names, name.rstrip("*").strip())] = f"{year}-{month}-{day}"
    return out


def aiib_members(path, names):
    """Date of membership of each member on AIIB's "Members of the Bank" page (its voting-power.js,
    rows "Name| Mon D, YYYY| subscription |...")."""
    out = {}
    for name, month, day, year in re.findall(r'"([^"|]+)\|\s*([A-Z][a-z]+)\.? (\d{1,2}), (\d{4})\|', path.read_text(encoding="utf-8")):
        date = datetime.strptime(f"{month[:3]} {day} {year}", "%b %d %Y").date().isoformat()
        out[lookup(names, name.strip())] = date
    return out


def osce_states(directory, names):
    """"Participating since" year on the OSCE's page of each participating State."""
    out = {}
    for path in sorted(directory.glob("*.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        name = re.search(r"<title>(.*?) \| Organization for Security", page).group(1)
        year = re.search(r"Participating since (\d{4})", text_of(page))
        if not year:
            raise SystemExit(f"no year in {path.name}")
        out[lookup(names, html.unescape(name).removeprefix("The "))] = year.group(1)
    return out


def artemis_signatories(path, names):
    """Date each state signed the Artemis Accords, from the text of NASA's "List of the Signatories by
    Date" (rows "<n> <State> MM/DD/YYYY")."""
    out = {}
    for name, month, day, year in re.findall(r"^\d+\s+(.+?) (\d\d)/(\d\d)/(\d{4})\s*$", path.read_text(encoding="utf-8"), re.M):
        out[lookup(names, name.removeprefix("The "))] = f"{year}-{month}-{day}"
    return out


def eiti_countries(directory, names):
    """"Joined" date on the EITI page of each implementing country."""
    out = {}
    for path in sorted(directory.glob("*.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        name = html.unescape(re.search(r"<title>(.*?) \| EITI", page).group(1))
        date = re.search(r"Joined (\d{1,2} [A-Z][a-z]+ \d{4})", text_of(page))
        if not date:
            raise SystemExit(f"no date in {path.name}")
        out[lookup(names, name)] = datetime.strptime(date.group(1), "%d %B %Y").date().isoformat()
    return out


# "became a Member State on", "acceded again on" (after a withdrawal or exclusion), "became an
# Associate (Economy) of the CGPM on", "was reinstated as an Associate of the CGPM on"; a date or a year.
BIPM_EVENT = re.compile(
    r"(?:became an? (?:Member State|Associate(?: Economy)?(?: of the CGPM)?)|acceded again|reinstated as an Associate of the CGPM)"
    r" (?:on|in) (\d{1,2} [A-Z][a-z]+ \d{4}|\d{4})"
)


def bipm_states(directory):
    """Date on the BIPM page of each Member State (``m_<code>.html``) and Associate (``a_<code>.html``).

    The file names carry the codes of the BIPM's own URLs (ISO alpha-2, and ``caricom``). Where a page
    gives several dates (a withdrawal and a new accession, or a former membership), the latest is kept.
    """
    out = {}
    for path in sorted(directory.glob("[ma]_*.html")):
        text = text_of(path.read_text(encoding="utf-8", errors="replace"))
        text = re.split(r"CIPM MRA|Matrix of state", text[text.index("State title"):])[0]
        dates = [
            datetime.strptime(when, "%d %B %Y").date().isoformat() if " " in when else when
            for when in BIPM_EVENT.findall(text)
        ]
        if not dates:
            raise SystemExit(f"no date in {path.name}")
        out[path.stem[2:].upper()] = max(dates)
    return out


def ehea_members(directory, names):
    """"Date of entry" (a year) on the EHEA page of each member (``ehea/<slug>.html``).

    Belgium is a member through its Flemish and French Communities and the United Kingdom also
    through Scotland: each has its own page, with the same year. The European Commission is skipped.
    """
    out = {}
    for path in sorted(directory.glob("*.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        name = html.unescape(re.search(r"<title>(.*?) - EHEA", page).group(1))
        if name == "European Commission":
            continue
        name = re.sub(r" \((?:Suspended|Scotland)\)$| -? ?(?:Flemish|French) Community$", "", name).removeprefix("The ")
        year = re.search(r"Date of entry (\d{4})", text_of(page))
        if year:
            out[lookup(names, name)] = year.group(1)
    return out


def cost_members(directory, names):
    """"Member since" (a year) on the COST page of each member country (``cost/<slug>.html``)."""
    out = {}
    for path in sorted(directory.glob("*.html")):
        page = path.read_text(encoding="utf-8", errors="replace")
        name = html.unescape(re.search(r"<title>(.*?) - COST", page).group(1)).removeprefix("The ")
        year = re.search(r"Country data (?:Inclusiveness Target Country \(ITC\) )?Member since (\d{4})", text_of(page))
        if year:
            out[lookup(names, name)] = year.group(1)
    return out


def aalco_members(path, names):
    """Year of joining from the AALCO's "Membership of the AALCO (with year of joining)" list.

    The original members of 1956 include the "United Arab Republic (Syria and Egypt)"; Syria is
    listed again under 1970, so the 1956 entry dates Egypt only.
    """
    text = text_of(path.read_text(encoding="utf-8", errors="replace"))
    # The list ends with the permanent observers, Australia and New Zealand.
    text = text[text.index("(with year of joining)") + len("(with year of joining)"):text.index(" Australia (")]
    text = text.replace("United Arab Republic (Syria and Egypt)", "Egypt")
    out = {}
    for year, members in re.findall(r"(\d{4}) - (.*?)(?= \d{4} - |$)", text.strip()):
        for name in members.split(","):
            name = re.sub(r"\((?:Original Members|Rejoined)\)", "", name).strip(" .")
            if name:
                out[lookup_formal(names, name)] = year
    return out


def oecd_adherents(directory, instrument, names):
    """Date of adherence to an OECD legal instrument (``oecd/<instrument>.json``, with the country
    list ``oecd/lists.json``).

    The database dates the adherence of non-Members; the countries that were OECD Members when the
    Council adopted the instrument adhere by adoption and get the date of adoption. Abstentions,
    non-adherence and withdrawals are left out.
    """
    countries = {c["id"]: c for c in json.loads((directory / "lists.json").read_text(encoding="utf-8"))["countries"]}
    record = json.loads((directory / f"{instrument}.json").read_text(encoding="utf-8"))
    adopted = next(u["date"] for u in record["changeHistory"]["update"] if u["type"]["id"] == 1)
    out = {}
    for item in record["adherence"]["item"]:
        if item["status"]["id"] not in (1, 2):  # Adherence, Adherence as a non-Member
            continue
        country = countries[item["country"]["id"]]
        date = item.get("date")
        if not date:
            if country["kind"] != "Member" or country["accessionDate"] > adopted:
                raise SystemExit(f"no date for {country['name']}")
            date = adopted
        code = "EU" if country["name"] == "European Union (EU)" else lookup(names, country["name"])
        out[code] = date
    return out


def iora_members(path, names):
    """Year of membership after each name on the IORA Member States page ("Malaysia (1997)")."""
    text = text_of(path.read_text(encoding="utf-8", errors="replace"))
    text = text[text.index("IORA Member States") + len("IORA Member States"):text.index("All rights reserved")]
    return {lookup_formal(names, name.strip()): year for name, year in re.findall(r"([^()]+?) \((\d{4})\)", text)}


def iucn_states(directory, names):
    """Year in "Member since" on the IUCN page of each State Member (``iucn/state/<slug>.html``).

    The page gives a month too, January for most of the early members; only the year is kept.
    """
    aliases = {"Korea (RK)": "Korea, Republic of", "Lao": "Laos"}
    out = {}
    for path in sorted(directory.glob("*.html")):
        text = text_of(path.read_text(encoding="utf-8", errors="replace"))
        match = re.search(r"Membership category: State Member since: (?:[A-Z][a-z]{2}, )?(\d{4}) .*?State/Territory: (.+?) Learn more", text)
        if not match:
            raise SystemExit(f"no State Member date in {path.name}")
        year, name = match.groups()
        code = lookup(names, aliases.get(name, name).removeprefix("The "))
        if code in out:
            raise SystemExit(f"two State Member pages for {code}")
        out[code] = year
    return out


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
    "WHO": ("who", WHO_URL, "United Nations Treaty Collection, status of the Constitution of the World Health Organization",
            "Date the state accepted the Constitution of the World Health Organization by depositing an instrument "
            "of acceptance with the Secretary-General, or signed it without reservation as to approval, from the UN "
            "Treaty Collection; states become Members by doing so."),
    "UNWTO": ("unwto", UNWTO_URL, "UN Tourism - Member States (Admission)",
              "Year the state was admitted as a full Member of UN Tourism (the World Tourism Organization), from the "
              "'Admission' field of its Member States page."),
    "CITES": ("nl:002537:deposit", [(NL_SOURCE.format(title="Convention on International Trade in Endangered Species of Wild Fauna and Flora"), NL_URL.format(id="002537"))], None,
              "Date the state or regional economic integration organization deposited its instrument of ratification, "
              "acceptance, approval or accession with the depositary (Switzerland), from the party table of the "
              "Treaty Database of the Netherlands."),
    "RAMSAR": ("nl:002723:deposit", [(NL_SOURCE.format(title="Convention on Wetlands of International Importance especially as Waterfowl Habitat"), NL_URL.format(id="002723"))], None,
               "Date the state deposited its instrument of ratification or accession, or signed without reservation "
               "as to ratification, with the depositary (UNESCO), from the party table of the Treaty Database of the "
               "Netherlands."),
    "CMS": ("nl:000856:deposit", [(NL_SOURCE.format(title="Convention on the conservation of migratory species of wild animals"), NL_URL.format(id="000856"))], None,
            "Date the state or regional economic integration organization deposited its instrument of ratification, "
            "acceptance, approval or accession with the depositary (Germany), from the party table of the Treaty "
            "Database of the Netherlands."),
    "PCA": ("nl:002330+003316:eif", [
                (NL_SOURCE.format(title="Convention for the pacific settlement of international disputes (1899)"), NL_URL.format(id="002330")),
                (NL_SOURCE.format(title="Convention for the pacific settlement of international disputes (1907)"), NL_URL.format(id="003316")),
            ], None,
            "Date the state first became a Contracting Party to the 1899 or the 1907 Convention for the Pacific "
            "Settlement of International Disputes (the earlier entry into force of the two), from the party tables "
            "of the Treaty Database of the Netherlands, the depositary."),
    "UNESCO": ("nl:006612:eif", [(NL_SOURCE.format(title="Constitution of the United Nations Educational, Scientific and Cultural Organization"), NL_URL.format(id="006612"))], None,
               "Date the Constitution of UNESCO entered into force for the state, on the deposit of its instrument of "
               "acceptance with the depositary (the United Kingdom), from the party table of the Treaty Database of "
               "the Netherlands; for a state that withdrew and returned (the United Kingdom, Singapore, South Africa, "
               "Portugal), the date of its return."),
    "WMO": ("nl:006271:eif", [(NL_SOURCE.format(title="Convention of the World Meteorological Organization"), NL_URL.format(id="006271"))], None,
            "Date the Convention of the World Meteorological Organization entered into force for the state, thirty "
            "days after it deposited its instrument with the depositary (the United States), from the party table "
            "of the Treaty Database of the Netherlands."),
    "IRENA": ("nl:011984:eif", [(NL_SOURCE.format(title="Statute of the International Renewable Energy Agency (IRENA)"), NL_URL.format(id="011984"))], None,
              "Date the Statute of IRENA entered into force for the state, on the thirtieth day after it deposited its "
              "instrument with the depositary (Germany), from the party table of the Treaty Database of the "
              "Netherlands."),
    "ITSO": ("nl:002791:eif", [(NL_SOURCE.format(title="Agreement relating to the International Telecommunications Satellite Organization"), NL_URL.format(id="002791"))], None,
             "Date the Agreement relating to the International Telecommunications Satellite Organization entered into "
             "force for the state, from the party table of the Treaty Database of the Netherlands."),
    "IOM": ("nl:007952:eif", [
                (NL_SOURCE.format(title="Constitution of the International Organisation for Migration"), NL_URL.format(id="007952")),
                ("International Organization for Migration - Member States", IOM_URL),
            ], None,
            "Date the Constitution of the International Organization for Migration entered into force for the state, "
            "from the party table of the Treaty Database of the Netherlands; the roster was checked against IOM's "
            "Member States page."),
    # Fifth batch.
    "WCO": ("wco", WCO_URL, "World Customs Organization - List of Members with membership date (16 October 2025)",
            "Date of membership of the World Customs Organization (the Customs Co-operation Council), from the WCO's "
            "list of Members with membership date."),
    "HCCN": ("hcch", HCCH_URL, "HCCH - Status table of the Statute of the Hague Conference on Private International Law",
             "Date the membership of the Hague Conference on Private International Law took effect (\"EIF\" column of "
             "the HCCH status table of the Statute)."),
    "IOPCFUNDS": ("nl:012374:eif", [
                      (NL_SOURCE.format(title="Protocol of 1992 to amend the International Convention on the Establishment of an International Fund for Compensation for Oil Pollution Damage, 1971"), NL_URL.format(id="012374")),
                      ("IOPC Funds - Membership, A-Z listing", IOPC_URL),
                  ], None,
                  "Date the 1992 Fund Convention entered into force for the state, when it became a Member of the 1992 "
                  "Fund, from the party table of the Treaty Database of the Netherlands; the roster was checked against "
                  "the IOPC Funds A-Z listing."),
    "BERNECONVENTION": ("nl:000756:deposit", [(NL_SOURCE.format(title="Convention on the conservation of European wildlife and natural habitats"), NL_URL.format(id="000756"))], None,
                        "Date the state or the European Union deposited its instrument of ratification, acceptance, "
                        "approval or accession with the Secretary General of the Council of Europe, from the party table "
                        "of the Treaty Database of the Netherlands."),
    "OPENSKY": ("nl:004920:deposit", [(NL_SOURCE.format(title="Treaty on Open Skies"), NL_URL.format(id="004920"))], None,
                "Date the state deposited its instrument of ratification or accession with the depositaries (Canada and "
                "Hungary), from the party table of the Treaty Database of the Netherlands."),
    "IWC": ("nl:005119:deposit", [(NL_SOURCE.format(title="International Convention for the regulation of whaling"), NL_URL.format(id="005119"))], None,
            "Date the state deposited its instrument of ratification or adherence to the International Convention for "
            "the Regulation of Whaling with the depositary (the United States), from the party table of the Treaty "
            "Database of the Netherlands."),
    "EUTELSAT": ("nl:000457:eif", [(NL_SOURCE.format(title="Convention establishing the European Telecommunications Satellite Organization \"EUTELSAT\""), NL_URL.format(id="000457"))], None,
                 "Date the EUTELSAT Convention entered into force for the state, from the party table of the Treaty "
                 "Database of the Netherlands."),
    "ATS": ("unoda:3", UNODA_URL.format(short="antarctic"), "UNODA Treaties Database - Antarctic Treaty",
            "Earliest date the state deposited an instrument of ratification, accession or succession to the Antarctic "
            "Treaty with the depositary (the United States), from the UNODA Treaties Database."),
    "PELINDABA": ("unoda:13", UNODA_URL.format(short="pelindaba"), "UNODA Treaties Database - African Nuclear-Weapon-Free Zone (Pelindaba) Treaty",
                  "Date the state deposited its instrument of ratification or accession with the depositary (the "
                  "Chairperson of the African Union Commission), from the UNODA Treaties Database."),
    "SEABEDTREATY": ("unoda:15", UNODA_URL.format(short="sea_bed"), "UNODA Treaties Database - Sea-bed Treaty",
                     "Earliest date the state deposited an instrument of ratification, accession or succession with any "
                     "of the three depositary governments (Russian Federation, United Kingdom, United States), from the "
                     "UNODA Treaties Database."),
    "NWFZ": ("unoda:13+35+39+53+65", [
                 ("UNODA Treaties Database - African Nuclear-Weapon-Free Zone (Pelindaba) Treaty", UNODA_URL.format(short="pelindaba")),
                 ("UNODA Treaties Database - Treaty of Bangkok", UNODA_URL.format(short="bangkok")),
                 ("UNODA Treaties Database - Central Asian Nuclear-Weapon-Free Zone Treaty", UNODA_URL.format(short="canwfz")),
                 ("UNODA Treaties Database - Treaty of Rarotonga", UNODA_URL.format(short="rarotonga")),
                 ("UNODA Treaties Database - Treaty of Tlatelolco", UNODA_URL.format(short="tlatelolco")),
             ], None,
             "Date the state deposited its instrument of ratification of, or accession or succession to, the treaty "
             "establishing its zone (Tlatelolco, Rarotonga, Bangkok, Pelindaba or Central Asia), from the UNODA "
             "Treaties Database."),
    "ISBD": ("isdb", "https://www.isdb.org/isdb-member-countries", "Islamic Development Bank - Member Countries, country pages",
             "Date, month or year the country joined the IsDB as its page on the Bank's site gives it (12 August 1974 "
             "for most founding members); members whose page gives none are left undated."),
    "NSG": ("nsg", "https://www.nuclearsuppliersgroup.org/index.php/en/about/participants", "Nuclear Suppliers Group - Participants",
            "Year of adherence of the Participating Government on the NSG's list of participants (5 March 1993, the "
            "date the page gives, for Czechia and Slovakia)."),
    "SELA": ("sela", "https://sela.org/en/member-states/", "SELA - Member States",
             "SELA Membership date of the Member State on SELA's Member States page."),
    "SKAO": ("nl:013341:eif", [(NL_SOURCE.format(title="Convention establishing the Square Kilometre Array Observatory"), NL_URL.format(id="013341"))], None,
             "Date the Convention entered into force for the state (15 January 2021 for the states that ratified before), from the party table of the Treaty Database of the Netherlands."),
    "SCAR": ("scar", "https://scar.org/about-us/members", "SCAR - Members",
             "Start of the country's current, unbroken membership of SCAR, associate or full, from SCAR's table of "
             "Members (3 February 1958 for the founding members)."),
    "WOAH": ("fedlex:oie:eif", [(FEDLEX_SOURCE.format(sr="0.916.40", title="International Agreement for the creation of an Office International des Epizooties in Paris", date="11 June 2020"), FEDLEX_URL.format(eli="42/723_759_747"))], None,
             "Date the 1924 International Agreement creating the Office International des Epizooties entered into force for the state, from the scope of application in the Swiss Classified Compilation (France is the depositary)."),
    "ICCROM": ("fedlex:iccrom:eif", [(FEDLEX_SOURCE.format(sr="0.440.3", title="Statutes of the International Centre for the Study of the Preservation and Restoration of Cultural Property", date="25 February 2025"), FEDLEX_URL.format(eli="1976/2153_2153_2153"))], None,
             "Date the ICCROM Statutes entered into force for the state (membership by notification to UNESCO, the depositary), from the scope of application in the Swiss Classified Compilation."),
    "FAO": ("fedlex:fao:eif", [(FEDLEX_SOURCE.format(sr="0.910.5", title="Constitution of the Food and Agriculture Organization of the United Nations", date="5 July 2019"), FEDLEX_URL.format(eli="1948/334_326_441"))], None,
            "Date the FAO Constitution entered into force for the member or associate member (16 October 1945 for the original members; the date of return for China, Poland and Hungary, which withdrew and rejoined), from the scope of application in the Swiss Classified Compilation."),
    "ECT": ("fedlex:ect+ect2006:eif", [
        (FEDLEX_SOURCE.format(sr="0.730.0", title="Energy Charter Treaty", date="2 October 2025"), FEDLEX_URL.format(eli="1998/2734_2734_2734")),
        ("Fedlex, Official Compilation of Swiss federal law - RO 2024 158, RO 2025 482 and RO 2025 668, Energy Charter Treaty, withdrawals of Contracting Parties",
         "https://www.fedlex.admin.ch/eli/oc/2025/668/fr"),
    ], None,
            "Date the Energy Charter Treaty entered into force for the Contracting Party, from the scope of application in the Swiss Classified Compilation (2 October 2025; for the former Contracting Parties, the table of 18 September 2006). Portugal is the depositary."),
    "IACA": ("iaca", "https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=20007182",
             "Rechtsinformationssystem des Bundes (Austria) - BGBl. III Nr. 22/2011 and the notices of its scope (Geltungsbereich), Agreement for the establishment of the International Anti-Corruption Academy as an International Organization",
             "Date the party deposited its instrument of ratification or accession with Austria, the depositary, from the Austrian Federal Law Gazette (BGBl. III Nr. 22/2011 for Austria and the notices of the Agreement's scope from 2011 to 2026)."),
    # Seventeenth batch.
    "ARTEMISACCORDS": ("artemis", "https://www.nasa.gov/wp-content/uploads/2024/10/signatories-02.pdf",
                       "NASA - Artemis Accords, List of the Signatories by Date",
                       "Date the state signed the Artemis Accords, from NASA's list of the signatories by date; the "
                       "Accords are a non-binding political commitment, joined by signature."),
    "EITI": ("eiti", "https://eiti.org/countries", "EITI - Countries (country pages, Joined)",
             "Date the EITI Board admitted the country as an implementing country, from the 'Joined' date on its "
             "country page; for a country that was delisted or withdrew and was admitted again, the date of the "
             "latest admission. Supporting countries (partner) have no date."),
    "BIPM": ("bipm", "https://www.bipm.org/en/member-states", "BIPM - Member States and Associates (country pages)",
             "For a Member State, the date it became a State Party to the Metre Convention (for states that withdrew "
             "or were excluded and acceded again, the latest accession); for an Associate State or Economy, the date it "
             "became, or was reinstated as, an Associate of the CGPM. From the state's page on the BIPM site."),
    # Eighteenth batch.
    "EHEA": ("ehea", "https://ehea.info/page-full_members", "EHEA - Members (member pages, Date of entry)",
             "Year the country entered the Bologna Process, from the 'Date of entry' on its EHEA member page (for "
             "Belgium and the United Kingdom, the pages of their Communities and of Scotland give the same year)."),
    "COST": ("cost", "https://www.cost.eu/about/members/", "COST - Members (country pages, Member since)",
             "Year the country became a COST Member (for Israel, a Cooperating Member), from 'Member since' on its "
             "COST country page."),
    "AALCO": ("aalco", "https://www.aalco.int/listmemberstates",
              "AALCO - List of Member States (Membership of the AALCO with year of joining)",
              "Year the state joined the Asian-African Legal Consultative Organization, from the AALCO's list of members "
              "with year of joining; for the Philippines, which left and rejoined, the year it rejoined."),
    # Nineteenth batch.
    "OECDAIPRINCIPLES": ("oecd:oecd_0449", "https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0449",
                         "OECD Legal Instruments - Recommendation of the Council on Artificial Intelligence (OECD/LEGAL/0449), Adherents",
                         "Date of adherence from the OECD Legal Instruments database: for the countries that were OECD Members "
                         "when the Council adopted the Recommendation on 22 May 2019, the date of adoption (Members adhere by "
                         "adoption); for the other adherents, including the European Union, the date the database gives."),
    "IOR-ARC": ("iora", "https://www.iora.int/en/about/member-states", "IORA - Member States",
                "Year the state became a Member State of the Indian Ocean Rim Association, given after its name on the "
                "IORA Member States page. Dialogue Partners keep the years recorded from the IORA Dialogue Partners page."),
    # Twentieth batch.
    "IUCN": ("iucn", "https://iucn.org/our-union/members/iucn-members?mbr_cgry=1562",
             "IUCN - Members Directory, category State (State Member pages, Member since)",
             "Year the state became an IUCN State Member, from 'Member since' on the page of its State Member in the "
             "IUCN Members Directory (the month the page also gives is left out). The countries on the roster that "
             "have only other IUCN Members (government agencies, NGOs) and no State Member have no date."),
    "OPANAL": ("unoda:65", UNODA_URL.format(short="tlatelolco"), "UNODA Treaties Database - Treaty of Tlatelolco",
               "Date the state deposited its instrument of ratification of the Treaty of Tlatelolco with the depositary "
               "(Mexico); every Contracting Party is a member of the Agency (Treaty Art. 7). From the UNODA Treaties "
               "Database."),
    # Sixth batch.
    "PACE": ("record:COE", COE_URL, "Council of Europe Treaty Office - Chart of signatures and ratifications of Treaty 001 (Statute of the Council of Europe)",
             "Date the state became a member of the Council of Europe, taken from the COE record: every member is "
             "represented in the Parliamentary Assembly (Statute of the Council of Europe, Arts. 10 and 25)."),
    "EIB": ("record:EU", EU_URL, "European Union - EU countries",
            "Date the state became a member of the European Union (or of the European Economic Community, for the "
            "six founders and the states that joined before 1993), taken from the EU record: the Members of the "
            "Bank are the Member States (Statute of the European Investment Bank, Art. 3)."),
    "ECHR": ("nl:005132:eif", [(NL_SOURCE.format(title="Convention for the Protection of Human Rights and Fundamental Freedoms"), NL_URL.format(id="005132"))], None,
             "Date the European Convention on Human Rights entered into force for the state, from the party table of "
             "the Treaty Database of the Netherlands."),
    "EUROCONTROL": ("nl:008954+000512:eif", [
                        (NL_SOURCE.format(title="\"EUROCONTROL\" International Convention relating to co-operation for the Safety of Air Navigation"), NL_URL.format(id="008954")),
                        (NL_SOURCE.format(title="Protocol amending the EUROCONTROL International Convention relating to cooperation for the safety of air navigation"), NL_URL.format(id="000512")),
                    ], None,
                    "Date the EUROCONTROL Convention of 1960, or for later members the Convention as amended by the "
                    "Protocol of 1981, entered into force for the state (the earlier of the two), from the party tables "
                    "of the Treaty Database of the Netherlands."),
    "UNIDROIT": ("nl:006497:eif", [(NL_SOURCE.format(title="Statute of the International Institute for the Unification of Private Law"), NL_URL.format(id="006497"))], None,
                 "Date the Statute of UNIDROIT entered into force for the state, from the party table of the Treaty "
                 "Database of the Netherlands."),
    "IADB": ("nl:006929:eif", [(NL_SOURCE.format(title="Agreement establishing the Inter-American Development Bank"), NL_URL.format(id="006929"))], None,
             "Date the Agreement establishing the Inter-American Development Bank entered into force for the member, "
             "from the party table of the Treaty Database of the Netherlands."),
    "EMBL": ("nl:002480:eif", [(NL_SOURCE.format(title="Agreement establishing the European Molecular Biology Laboratory"), NL_URL.format(id="002480"))], None,
             "Date the Agreement establishing EMBL entered into force for the state, from the party table of the "
             "Treaty Database of the Netherlands."),
    "IEA": ("nl:002240:eif", [(NL_SOURCE.format(title="Agreement on an International Energy Program"), NL_URL.format(id="002240"))], None,
            "Date the Agreement on an International Energy Program entered into force for the state, when it became "
            "a member of the International Energy Agency, from the party table of the Treaty Database of the "
            "Netherlands."),
    "OTIF": ("nl:000642+009240:eif", [
                 (NL_SOURCE.format(title="Convention concerning International Carriage by Rail (COTIF)"), NL_URL.format(id="000642")),
                 (NL_SOURCE.format(title="Protocol of 3 June 1999 for the Modification of the Convention concerning International Carriage by Rail (COTIF)"), NL_URL.format(id="009240")),
             ], None,
             "Date COTIF entered into force for the member (the Convention of 1980, or the Convention as modified by "
             "the Vilnius Protocol of 1999 for members that joined later; the earlier of the two), from the party "
             "tables of the Treaty Database of the Netherlands."),
    "ESA": ("nl:002048:eif", [(NL_SOURCE.format(title="Convention for the establishment of a European Space Agency"), NL_URL.format(id="002048"))], None,
            "Date the ESA Convention entered into force for the state, from the party table of the Treaty Database of "
            "the Netherlands."),
    "CJEU": ("record:EU", EU_URL, "European Union - EU countries",
             "Date the state became a member of the European Union (or of the European Communities, for the states "
             "that joined before 1993), taken from the EU record: the Court's jurisdiction extends to each Member "
             "State from its accession."),
    "EFI": ("nl:010768:eif", [(NL_SOURCE.format(title="Convention on the European Forest Institute"), NL_URL.format(id="010768"))], None,
            "Date the Convention on the European Forest Institute entered into force for the state, from the party "
            "table of the Treaty Database of the Netherlands."),
    "ICMP": ("nl:010972:eif", [(NL_SOURCE.format(title="Agreement on the status and functions of the International Commission on Missing Persons"), NL_URL.format(id="010972"))], None,
             "Date the Agreement on the status and functions of the International Commission on Missing Persons "
             "entered into force for the state, from the party table of the Treaty Database of the Netherlands."),
    # Seventh batch (read on 2026-12-11).
    "ACTHPR": ("au:36393:2004-01-25", AU_URL.format(file="36393-sl-PROTOCOL_TO_THE_AFRICAN_CHARTER_ON_HUMAN_AND_PEOPLESRIGHTS_ON_THE_ESTABLISHMENT_OF_AN_AFRICAN_COURT_ON_HUMAN_AND_PEOPLES_RIGHTS_0.pdf"),
               "African Union - List of countries which have signed, ratified/acceded to the Protocol to the African Charter on Human and Peoples' Rights on the Establishment of an African Court on Human and Peoples' Rights",
               "Date the state deposited its instrument of ratification of the Protocol establishing the Court with the "
               "African Union Commission, or the date the Protocol entered into force (25 January 2004) for the states "
               "that deposited earlier, from the African Union status list of 14 February 2023."),
    "RESCUEAGREEMENT": ("nl:003127:deposit", [
        (NL_SOURCE.format(title="Agreement on the rescue of astronauts, the return of astronauts and the return of objects launched into outer space"), NL_URL.format(id="003127")),
        ("UNOOSA - Status of International Agreements relating to activities in outer space as at 1 January 2026 (A/AC.105/C.2/2026/CRP.9/Rev.1)", UNOOSA_URL),
    ], None,
        "Date the state's instrument of ratification or accession was deposited (with the first of the three "
        "depositary governments), from the party table of the Treaty Database of the Netherlands; the roster "
        "follows UNOOSA's status table."),
    "LIABILITYCONVENTION": ("nl:002628:deposit", [
        (NL_SOURCE.format(title="Convention on international liability for damage caused by space objects"), NL_URL.format(id="002628")),
        ("UNOOSA - Status of International Agreements relating to activities in outer space as at 1 January 2026 (A/AC.105/C.2/2026/CRP.9/Rev.1)", UNOOSA_URL),
    ], None,
        "Date the state's instrument of ratification or accession was deposited (with the first of the three "
        "depositary governments), from the party table of the Treaty Database of the Netherlands; the roster "
        "follows UNOOSA's status table."),
    "ESM": ("nl:012706:deposit", [(NL_SOURCE.format(title="Treaty establishing the European Stability Mechanism"), NL_URL.format(id="012706"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "ACS": ("nl:005913:deposit", [(NL_SOURCE.format(title="Convention establishing the Association of Caribbean States"), NL_URL.format(id="005913"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "CEB": ("nl:005357:deposit", [(NL_SOURCE.format(title="Articles of Agreement of the Council of Europe Development Bank"), NL_URL.format(id="005357"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "CIEC": ("nl:007620:deposit", [(NL_SOURCE.format(title="Protocol relating to the International Commission on Civil Status"), NL_URL.format(id="007620"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "IALA": ("nl:013796:eif", [(NL_SOURCE.format(title="Convention on the International Organization for Marine Aids to Navigation"), NL_URL.format(id="013796"))], None,
        "Date the Convention entered into force for the state (22 August 2024 for the states that ratified before), from the party table of the Treaty Database of the Netherlands: IALA became an intergovernmental organization on that day."),
    "IHO": ("nl:003477:deposit", [(NL_SOURCE.format(title="Convention on the International Hydrographic Organization"), NL_URL.format(id="003477"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "OIV": ("nl:009417:deposit", [(NL_SOURCE.format(title="Agreement establishing the International Organisation of Vine and Wine"), NL_URL.format(id="009417"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "EPPO": ("nl:007683:deposit", [(NL_SOURCE.format(title="Convention for the establishment of the European and Mediterranean Plant Protection Organization"), NL_URL.format(id="007683"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "EBRD": ("nl:004020:deposit", [(NL_SOURCE.format(title="Agreement establishing the European Bank for Reconstruction and Development"), NL_URL.format(id="004020"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "IDEA": ("nl:006040:deposit", [(NL_SOURCE.format(title="Agreement Establishing the International Institute for Democracy and Electoral Assistance"), NL_URL.format(id="006040"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "IDLO": ("nl:002227:deposit", [(NL_SOURCE.format(title="Agreement regarding the International Development Law Organization"), NL_URL.format(id="002227"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "IIR": ("nl:008253:deposit", [(NL_SOURCE.format(title="Agreement concerning the International Institute of Refrigeration"), NL_URL.format(id="008253"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "ICSG": ("nl:003759:deposit", [(NL_SOURCE.format(title="Terms of reference of the International Copper Study Group"), NL_URL.format(id="003759"))], None,
        "Date the state's notification of acceptance of the Terms of Reference was deposited, from the party table of the Treaty Database of the Netherlands."),
    "IPPC": ("nl:007232:deposit", [(NL_SOURCE.format(title="International Plant Protection Convention"), NL_URL.format(id="007232"))], None,
        "Date the state's instrument of ratification or adherence to the International Plant Protection Convention (1951, as revised) was deposited, from the party table of the Treaty Database of the Netherlands."),
    "OIML": ("nl:007518:deposit", [(NL_SOURCE.format(title="Convention establishing an International Organisation of Legal Metrology"), NL_URL.format(id="007518"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "EULACFOUNDATION": ("nl:013359:eif", [(NL_SOURCE.format(title="Agreement establishing the EU-LAC International Foundation"), NL_URL.format(id="013359"))], None,
        "Date the Agreement entered into force for the state (17 May 2019 for the states that ratified before), from the party table of the Treaty Database of the Netherlands: under Article 3 only the states that have consented to be bound are Members."),
    "AFDF": ("nl:002703:deposit", [(NL_SOURCE.format(title="Agreement establishing the African Development Fund"), NL_URL.format(id="002703"))], None,
        "Date the state's instrument of ratification, acceptance or accession was deposited, from the party table of the Treaty Database of the Netherlands."),
    "ACWL": ("nl:009244:eif", [(NL_SOURCE.format(title="Agreement Establishing the Advisory Centre on WTO Law"), NL_URL.format(id="009244"))], None,
        "Date the Agreement entered into force for the state (15 July 2001 for the original Members that ratified before), from the party table of the Treaty Database of the Netherlands; only members the record gave no accession month."),
    "RECAAP": ("nl:011780:eif", [(NL_SOURCE.format(title="Regional Cooperation Agreement on Combating Piracy and Armed Robbery against Ships in Asia"), NL_URL.format(id="011780"))], None,
        "Date the Agreement entered into force for the state (4 September 2006 for the states that ratified before), from the party table of the Treaty Database of the Netherlands."),
    "PAP": ("au:36301:2003-12-14", AU_URL.format(file="36301-sl-Protocol%20to%20the%20Treaty%20Establishing%20the%20African%20Economic%20Community%20Relating%20to%20the%20Pan-African%20Parliament.pdf"),
            "African Union - List of countries which have signed, ratified/acceded to the Protocol to the Treaty "
            "establishing the African Economic Community relating to the Pan-African Parliament (16 May 2019)",
            "Date the state deposited its instrument of ratification of the 2001 Protocol on the Pan-African "
            "Parliament with the African Union Commission, or the Protocol's entry into force (14 December 2003) for "
            "the states that deposited earlier."),
    "COPUOS": ("copuos", "https://www.unoosa.org/oosa/en/ourwork/copuos/members/evolution.html",
               "UNOOSA - Committee on the Peaceful Uses of Outer Space: Membership Evolution",
               "Year of the General Assembly resolution or decision that first made the state a member of the "
               "Committee (the Russian Federation and Egypt from the seats of the USSR and the United Arab Republic)."),
    "PFP": ("pfp", "https://www.nato.int/cps/en/natohq/topics_82584.htm",
            "NATO - Partnership for Peace Framework Document, signatories",
            "Date the state signed the Partnership for Peace Framework Document."),
    "AIIB": ("aiib", "https://www.aiib.org/en/about-aiib/governance/members-of-bank/index.html",
             "AIIB - Members and Prospective Members of the Bank",
             "Date of membership on AIIB's list of members (25 December 2015, when the Articles of Agreement "
             "entered into force, for the founding members that had ratified by then)."),
    "OSCE": ("osce", "https://www.osce.org/participating-states",
             "OSCE - Participating States, country pages",
             "Year the state has participated in the CSCE/OSCE since, as given on the OSCE's page of each "
             "participating State."),
    "AFREC": ("au:37310:2006-12-13", AU_URL.format(file="37310-sl-convention_of_the_african_energy_commission.pdf"),
              "African Union - List of countries which have signed, ratified/acceded to the Convention of the African Energy Commission",
              "Date the state deposited its instrument of ratification of the Convention of the African Energy "
              "Commission with the African Union Commission, or the date the Convention entered into force (13 "
              "December 2006) for the states that deposited earlier, from the African Union status list of 14 "
              "January 2019."),
}


def load_source(kind, sources, names, alpha3):
    if kind == "un":
        return un_admissions(sources / "un.html", names)
    if kind.startswith("unoda:"):
        out = {}
        for treaty in kind.split(":")[1].split("+"):
            for code, date in unoda_parties(sources / f"unoda_{treaty}.json", names, alpha3).items():
                out[code] = min(out.get(code, date), date)
        return out
    if kind == "iaca":
        return iaca_parties(sources / "iaca", names)
    if kind == "artemis":
        return artemis_signatories(sources / "artemis" / "signatories.txt", names)
    if kind == "eiti":
        return eiti_countries(sources / "eiti", names)
    if kind == "bipm":
        return bipm_states(sources / "bipm")
    if kind == "ehea":
        return ehea_members(sources / "ehea", names)
    if kind == "cost":
        return cost_members(sources / "cost", names)
    if kind.startswith("oecd:"):
        return oecd_adherents(sources / "oecd", kind.split(":")[1], names)
    if kind == "iucn":
        return iucn_states(sources / "iucn" / "state", names)
    if kind == "iora":
        return iora_members(sources / "iora" / "member-states.html", names)
    if kind == "aalco":
        return aalco_members(sources / "aalco" / "listmemberstates.html", names)
    if kind == "nsg":
        return nsg_participants(sources / "nsg.html", names)
    if kind == "sela":
        return sela_members(sources / "sela.html")
    if kind == "scar":
        return scar_members(sources / "scar.html", names)
    if kind == "isdb":
        return isdb_members(sources / "isdb", names)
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
    if kind == "who":
        return who_members(sources / "who_untc.html", names)
    if kind == "unwto":
        return unwto_members(sources / "unwto.html", names)
    if kind == "wco":
        return wco_members(sources / "wco.txt", names)
    if kind == "aiib":
        return aiib_members(sources / "aiib_voting_power.js", names)
    if kind == "osce":
        return osce_states(sources / "osce", names)
    if kind == "copuos":
        return copuos_members(sources / "copuos.html", names)
    if kind == "pfp":
        return pfp_signatories(sources / "pfp.html", names)
    if kind == "hcch":
        return hcch_members(sources / "hcch.html", names)
    if kind.startswith("au:"):
        _, number, in_force = kind.split(":")
        return au_parties(sources / f"au_{number}.txt", names, in_force)
    if kind.startswith("record:"):
        return record_members(kind.split(":")[1])
    if kind.startswith("fedlex:"):
        # Several tables joined with "+": a party takes its date from the first table that lists it.
        _, files, column = kind.split(":")
        out = {}
        for name in files.split("+"):
            for code, date in fedlex_parties(sources / "fedlex" / f"{name}.html", names, column).items():
                out.setdefault(code, date)
        return out
    if kind.startswith("nl:"):
        _, ids, column = kind.split(":")
        out = {}
        for treaty in ids.split("+"):
            for code, date in nl_parties(sources / "nl" / f"p_{treaty}.html", names, column).items():
                out[code] = min(out.get(code, date), date)
        return out
    raise ValueError(kind)


def retrieved_on(bloc):
    if bloc in TWENTIETH:
        return RETRIEVED_TWENTIETH
    if bloc in THIRTEENTH:
        return RETRIEVED_THIRTEENTH
    return RETRIEVED_SEVENTH if bloc in SEVENTH else RETRIEVED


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
        text = paths[bloc].read_text(encoding="utf-8")
        new_text = edit_roster(text, bloc) if bloc in ROSTER_ADD or bloc in ROSTER_REMOVE or bloc in ROSTER_FORMER else text
        new_text = fix_joined(new_text, bloc, dates) if bloc in JOINED_FIXES else new_text
        if write and new_text != text:
            paths[bloc].write_text(new_text, encoding="utf-8")
        record = yaml.safe_load(new_text)
        includes = {str(inc["id"]): inc for inc in record["includes"] if isinstance(inc, dict)}
        statuses = {"member"} | EXTRA_STATUSES.get(bloc, set())
        current = {c for c, inc in includes.items() if inc.get("status") in statuses and not inc.get("left")}
        joined = {}
        for code in sorted(set(dates) | current):
            action = REVIEWED.get((bloc, code))
            recorded = includes[code].get("joined") if code in includes else None
            if action == "skip" or (bloc in KEEP_RECORDED and recorded and str(recorded) != dates.get(code)):
                continue
            if code in current and code in dates:
                joined[code] = dates[code]
            elif action == "date_former" and code in includes:
                joined[code] = dates[code]
            elif code in current and bloc in PARTIAL_SOURCES:
                continue
            elif code in current:
                problems.append(f"{bloc}: {code} is a current member but has no date in {kind}")
            else:
                problems.append(f"{bloc}: {code} ({dates[code]}) is in {kind} but not a current member")
        set_dates = {c: str(includes[c]["joined"]) for c in joined if includes[c].get("joined")}
        conflicts = {c: (v, joined[c]) for c, v in set_dates.items() if v != joined[c]}
        if conflicts:
            problems.append(f"{bloc}: recorded joined dates differ: {conflicts}")
        print(f"{bloc}: source {len(dates)}, current members {len(current)}, dates {len(joined)}")
        pairs = url if isinstance(url, list) else [(source, url)]
        records[bloc] = {
            "definition": definition,
            "evidence": [
                {"source": name, "url": link, "retrieved_at": retrieved_on(bloc)}
                for name, link in pairs
            ],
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
            "verified_on": RETRIEVED_TWENTIETH,
            "description": (
                "Reviewed membership start dates (includes[].joined) read on "
                f"{RETRIEVED} to {RETRIEVED_TWENTIETH} from the UN Member States page, the UNODA Treaties Database, WIPO Lex, the IMF list of "
                "members, the ICAO list of parties, the OPCW Member State pages, the UN Treaty Collection, the UN "
                "Tourism Member States page, the Treaty Database of the Netherlands, Fedlex scope tables, the organizations' own member "
                "pages and African Union status lists by "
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
