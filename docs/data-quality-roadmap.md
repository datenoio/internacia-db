# Data quality and coverage roadmap

> **Baseline:** 2026-12-10, build of commit `72fc5fe1` (data version 5.3.0).
> **Scope:** intblock memberships and the trade agreements registry, seen per country.
> **Status:** proposal. The targets in [Target metrics](#target-metrics) are suggestions, not
> commitments.

This roadmap answers one question: for which countries does Internacia hold too little about
their international blocs and trade agreements, and in what order should that be fixed. It
complements [discovery.md](discovery.md) (how to find and add records) and
[strategy-and-user-needs.md](strategy-and-user-needs.md) (who uses the data).

A low count is not always a gap. North Korea, Eritrea and the European microstates take part in
few organizations and agreements. The figures below show where to look, and each finding needs a
source before a record changes.

## Baseline

All figures cover the 193 UN member states unless stated otherwise. They come from
`data/datasets/internacia.duckdb`; the queries are in [How the baseline was measured](#how-the-baseline-was-measured).

### Intblocks

- No country is empty. Every UN member has at least 146 current memberships and the median is 347.
- The fewest memberships: FM 146, TV 161, KP 163, PW 170, NR 171, ER 172, SS 173, BT 176, MH 179,
  TL 193, KI 199, AD 200.
- The regional layer is thin in some subregions. Counting only blocs with at most 25 current
  country members, the median per country is 14 in Micronesia, 19 in Polynesia, 22 in Southern
  Africa, 27 in the Caribbean, 29 in Melanesia and 29.5 in Middle Africa, against 66.5 in South
  America and 65 in South-Eastern Asia.
- Accession dates are missing for half of the memberships. 48.0% of the 72,761 current country
  memberships have `joined`. 805 of the 1,649 blocs with country members have no dated membership
  and 660 are fully dated.

| Bloc size (current country members) | Blocs | Memberships | With `joined` |
|---|---|---|---|
| up to 25 | 868 | 9,253 | 42.6% |
| 26 to 60 | 437 | 17,961 | 37.8% |
| 61 to 120 | 162 | 14,207 | 51.7% |
| more than 120 | 182 | 31,340 | 53.8% |

- The share of dated memberships is lowest for SO, TD, SS and ER (35%), SD (37%), ET (38%), and
  BI, KM and CD (39%).
- Of the 1,775 intblock records, 81.7% have `wikidata_id` and 62.9% have `headquarters` (72% of
  the `formal` ones). 72 records have no `includes`; most have non-state members (IATA, IFOAM,
  university associations).
- 591 records were last verified before 2026-09-01. The oldest `last_verified` date, 2026-07-12,
  becomes stale on 2027-08-01.

### Trade agreements

- Sub-Saharan Africa has a median of 4 agreements in force per country and almost no bilateral
  records.

| Country | Population, million | Agreements as direct party | Of them bilateral |
|---|---|---|---|
| ET | 132.1 | 4 | 0 |
| NG | 232.7 | 6 | 2 |
| CD | 109.3 | 6 | 1 |
| TZ | 68.6 | 7 | 1 |
| UG | 50.0 | 5 | 0 |
| AO | 37.9 | 3 | 1 |
| ZM | 21.3 | 5 | 0 |

- In the Middle East, YE is a direct party to 2 agreements and IQ to 4. SA has 1 bilateral record
  and IR has 9.
- `trade_relations` records exist only for parties whose treaty register or agreement list was
  walked: CH 85, NL 81, AU 58, CA 51, the `BENELUX` intblock 34, US 33, TR 33, AR 19, AM 17. No
  other country is party to 15 or more. Large economies with a long record of bilateral trade
  agreements, such as RU, CN, IN, JP, KR, BR, DE, FR, IT and GB, have almost none of their own.
- `framework` records are concentrated in US 73, CN 41, CH 30, LI 29, IS 28 and NO 28. No other
  party has more than 8.
- Many records rest on a catalogue only. `verification` is `official` for 49% of `fta` records
  and 77% of `pta` records. Among the agreements a country is a direct party to, it is `official`
  for JP 11 of 38, IN 21 of 55, ID 19 of 50, KR 21 of 50, SA 8 of 21, IR 7 of 16, UA 12 of 33 and
  LK 5 of 18.
- Other field gaps: `signed` is set on 77% of `fta` records, a `treaty_text` link on 56% of `fta`
  and 19% of `pta` records, and `wikidata_id` on 85 of the 1,389 records that are neither
  `investment` nor `trade_relations`.
- Per-party dates are sparse in agreements with three or more parties: of 5,913 party rows, 17.8%
  have `in_force` and 33.0% have `joined`.

### Investment treaties

- 3,375 of the 3,507 `investment` records (96%) have `verification: catalogue`: their status and
  dates come from the UNCTAD IIA Navigator alone.
- Only Canada (65 of 66) and the United States (41 of 47) are checked against an official source.
  DE (155 records), CN (152), TR (143), EG (118), FR (116), GB (110), KR (107), IT (105) and RO
  (100) each have between 0 and 4 `official` records.

### Entities outside the UN

- The Holy See (VA) has 101 memberships and no agreement record. TW has 93 memberships, HK 78 and
  MO 43. Dependent territories have a median of 19.

## Stage 0. Measure

The baseline was computed by hand. The figures need to be tracked before the work starts.

- **Done:** `scripts/country_coverage_report.py` reports, per country, the current memberships,
  the memberships in blocs of at most 25 members, the share of memberships with `joined`, and
  the agreements it is a direct party to with the share of `official` records. Its summary, with
  the metrics of [Target metrics](#target-metrics) that the build can answer, is in the CI job
  summary of every pull request. The report is advisory and fails no check.
- The quality reports of [issue 20](https://github.com/datenoio/internacia-db/issues/20) can no
  longer go stale in the repository: `/dataquality/` is ignored by git and CI uploads the report
  as an artifact. The issue was closed on 2026-12-15.

## Stage 1. Quality of existing records

These steps add no records. They are cheap and raise the value of every country row.

1. **Accession dates.** Start with the 182 blocs of more than 120 members (31,340 memberships,
   53.8% dated): a depositary list gives every party's date in one page. Sources with access
   checked in November 2026: the UN Treaty Collection, WIPO, IMO, WCO, HCCH, the ICRC treaty
   database and the Dutch Treaty Database. Then the blocs of 26 to 60 members (37.8% dated).

   **Progress, 2026-12-10:** 21 treaties deposited with the UN Secretary-General got 3,562 dates
   from the UN Treaty Collection status tables (see [intblock-sources.md](intblock-sources.md)).
   The share of dated memberships rose from 48.0% to 52.8% overall and from 53.8% to 63.8% in
   blocs of more than 120 members; blocs with no dated membership fell from 805 to 786. The
   walk also added 43 parties the records lacked and recorded three withdrawals.

   A second batch gave 1,269 dates to `UNGA`, `ICJ`, `NPT`, `BWC`, `OUTERTREATY`, `WIPO` and
   `IMF` from the UN Member States page, the UNODA Treaties Database, WIPO Lex and the IMF
   list of members. A third batch gave 730 dates to `ICAO`, `OPCW`, `ISA_SEABED` and `ITLOS`
   from the ICAO list of parties, the OPCW Member State pages and the UNCLOS status table.
   A fourth batch gave 1,842 dates to `WHO`, `UNWTO`, `CITES`, `RAMSAR`, `CMS`, `PCA`,
   `UNESCO`, `WMO`, `IRENA`, `ITSO` and `IOM`, mostly from the party tables of the Treaty
   Database of the Netherlands, which also cover treaties deposited with other governments.
   Dated memberships: 58.1% overall, 75.6% in blocs of more than 120 members; 765 blocs have
   none. A fifth batch gave 1,224 dates to treaty bodies of all sizes: `WCO` (its own list of
   Members), `HCCN` (the HCCH status table), `TPNW`, `COMMONFUND`, `ITTO`, `OIS`, `IGC` and
   `IOOC` (UN Treaty Collection), `ATS`, `PELINDABA`, `SEABEDTREATY` and `OPANAL` (UNODA), and
   `IOPCFUNDS`, `BERNECONVENTION`, `OPENSKY`, `IWC` and `EUTELSAT` (Treaty Database of the
   Netherlands). Dated memberships: 59.8% overall, 76.5% in blocs of more than 120 members; 750
   blocs have none. A sixth batch gave 473 dates to European treaty bodies and the
   Inter-American Development Bank from the same Netherlands tables (`ECHR`, `EUROCONTROL`,
   `UNIDROIT`, `IADB`, `EMBL`, `IEA`, `OTIF`, `ESA`, `EFI`, `ICMP`) and to `PACE`, `EIB` and
   `CJEU`, whose membership follows that of `COE` or `EU`: 60.4% overall, 42.0% in blocs of 26
   to 60 members (37.8% at the baseline); 739 blocs have none. A seventh batch, on 2026-12-11,
   gave 291 dates: `AFDB`, `ADB`, `CDB`, `SOUTHCENTRE` and `AIBD` from the UN Treaty Collection
   (the three banks' Agreements are deposited with the Secretary-General), and `ACTHPR` and
   `AFREC` from the African Union status lists: 60.8% overall, 42.9% in blocs of 26 to 60
   members; 734 blocs have none. The `ADB` members admitted from 1991 on are not in the UN
   table, and `EBRD` and `ISBD` need their own member lists: their sites refuse curl and the
   Netherlands tables lag behind. The African Union lists of the Pan-African Parliament Protocol
   and the revised AFCAC Constitution cover far fewer states than the `PAP` and `AFCAC` rosters,
   whose membership follows the AU's. An eighth batch reviewed the space treaty rosters against
   UNOOSA's status table as at 1 January 2026: `LIABILITYCONVENTION` gained 20 parties and
   `RESCUEAGREEMENT` ten, eight it listed in error were removed, and both got their deposit dates
   from the Netherlands tables (195 dates): 61.1% overall; 732 blocs have none. A ninth batch
   took the Netherlands party tables of 13 more treaty-based bodies (`ESM`, `ACS`, `CEB`, `CIEC`,
   `IALA`, `IHO`, `OIV`, `EPPO`, `EBRD`, `IDEA`, `IDLO`, `IIR`, `ICSG`; 444 dates, eight IALA
   parties added) and the UNTC table of `IVI` (28): 61.7% overall, 44.6% for blocs of 26–60
   members; 720 blocs have none. Those tables lag behind the members of `EBRD`, `IHO`, `EPPO`,
   `IIR`, `IDLO` and `IDEA`, whose own sites give no dates or block automated clients; the
   missing members need another source. A tenth batch added `PAP` (African Union status list,
   51), `COPUOS` (UNOOSA's membership table, years only, 109) and `PFP` (NATO's list of
   signatories, 19): 61.9% overall, 44.9% for blocs of 26–60 members; 717 blocs have none. The
   AU lists of `AFCAC` (revised Constitution only), `AFRICACDC` and `AFRIPOL` (statutes with no
   deposits) give no membership dates. An eleventh batch took `AIIB` from the Bank's own list
   (105 dates, 34 of them correcting the opening day recorded for founding members) and `OSCE`
   from its country pages (56 years): 62.1% overall, 64.0% for blocs of 61–120 members. A
   twelfth batch read `IPPC`, `OIML`, `AFDF`, `EULACFOUNDATION`, `RECAAP` and `ACWL` from
   Netherlands party tables, holding the entries the tables lack (355 dates): 62.6% overall,
   77.3% for blocs of more than 120 members, 45.3% for 26–60; 713 blocs have none. A
   thirteenth batch dated `NWFZ` from the five zone treaties in the UNODA database and `ISBD`
   from the IsDB country pages (132 dates): 62.8% overall, 64.9% for 61–120; 711 blocs have
   none. A fourteenth batch read `NSG`, `SELA` and `SCAR` from their member pages and `SKAO`
   from the Netherlands table (136 dates): 63.0% overall, 45.9% for 26–60; 708 blocs have
   none. A fifteenth batch read `WOAH`, `ICCROM` and `FAO` from the scope tables of the Swiss
   Classified Compilation (Fedlex; 511 dates): 63.7% overall, 78.9% for >120; 705 blocs have
   none. A sixteenth batch corrected the `ECT` roster and dated it from Fedlex, and read `IACA`
   from the Austrian Federal Law Gazette (132 dates): 63.8% overall, 65.4% for 61–120, 46.2%
   for 26–60; 703 blocs have none. A seventeenth batch read `ARTEMISACCORDS` from NASA's list
   of signatories (eight added), and `EITI` and `BIPM` from their country pages (237 dates):
   64.1% overall, 67.0% for 61–120; 702 blocs have none. An eighteenth batch read years of
   entry for `EHEA`, `COST` and `AALCO` from their member pages and lists (139 dates): 64.3%
   overall, 46.9% for 26–60; 699 blocs have none. A nineteenth batch dated `OECDAIPRINCIPLES`
   from the OECD Legal Instruments API and `IOR-ARC` from the IORA member page (59 dates): 64.4%
   overall, 47.3% for 26–60; 699 blocs have none. A twentieth batch (2026-12-14) read the 89
   IUCN State Members from the IUCN Members Directory: 64.5% overall, 79.2% for >120; 698 blocs
   have none. The `IUCN` roster (198 countries) is wider than its State Members and needs a
   review against the directory. The withdrawals of the United States and Argentina from `WHO`
   are annotated, with both kept as members while WHO counts them (PR 307). Still open in this
   group: the UN programmes whose membership follows the UN's (`UNEP`, `UNHABITAT`,
   `UNCTAD`), which need their own membership dates, not the UN admission date, and bodies
   with no treaty at all (the sports federations, `ICSU`, `IPU`, `EGMONTGROUP`).
2. **Official check of investment treaties.** Use the national treaty registers that were already
   walked for other record types: the Netherlands, Switzerland (Fedlex), Australia (DFAT), Norway
   (Lovdata), the United Kingdom (gov.uk), Türkiye, Chile and Mexico. Sources for DE, CN, EG, FR,
   KR and IT still have to be found and their access checked.
3. **FTA and PTA fields.** Fill `signed`, add `treaty_text` links and raise catalogue-only records
   to `official` from party government sources.
4. **Per-party dates** in agreements with three or more parties, from depositary notifications.
5. **Wikidata.** Backfill `wikidata_id` and `headquarters` on intblocks, and match trade
   agreement records ([issue 205](https://github.com/datenoio/internacia-db/issues/205)).
6. **Re-verification.** Re-check the 591 intblock records verified before 2026-09-01 in monthly
   batches, so that none is stale on 2027-08-01.

## Stage 2. More trade agreements

1. **Trade relations agreements.** The walk recorded in
   `openspec/changes/add-trade-relations-walk/` left 685 older UNTS-only agreements as report
   candidates, because the UN Treaty Series rarely records terminations. Walk the national treaty
   registers of large economies that have few records of their own: DE, FR, GB, IT, JP, KR, RU,
   CN, IN and BR. Known access: the gov.uk Content API and the Indian Department of Commerce API
   work with plain requests; the Japanese Ministry of Foreign Affairs returns HTTP 403 and needs a
   browser; the others are unchecked.
2. **Historical parties.** Agreements with the USSR, Czechoslovakia, Yugoslavia and the GDR are
   out of scope today because these states have no country record. Decide through an OpenSpec
   proposal whether and how to record them.
3. **Framework agreements.** Add the European Union's partnership and cooperation agreements from
   the EUR-Lex Cellar SPARQL endpoint (access checked, no rate limit), then those of JP, KR, IN
   and ASEAN.
4. **Sub-Saharan Africa.** Take bilateral agreements from WTO Trade Policy Review reports
   (chapter II), the tralac library, African Union treaty status lists and the South African
   Revenue Service. Start with ET, NG, CD, TZ, UG, AO and ZM.
5. **Middle East.** YE, IQ, SA and IR: WTO Trade Policy Reviews and the bilateral agreements
   concluded under the Greater Arab Free Trade Area. Sources are unchecked.
6. **Held items.** Resolve the records held in earlier walks for want of a status: about 28 ALADI
   agreements, about 30 older Indian trade agreements, 11 U.S. trade and investment framework
   agreements and the remaining Australian Treaties Database candidates
   ([issue 194](https://github.com/datenoio/internacia-db/issues/194)).

## Stage 3. More intblocks

1. **Regional bodies in thin subregions.** Micronesia, Polynesia and Melanesia (Pacific Islands
   Forum and the CROP agencies), Southern Africa (SADC and SACU bodies), the Caribbean (CARICOM
   and OECS institutions) and Middle Africa (ECCAS and CEMAC institutions).
2. **Triage of known absent formats**
   ([issue 22](https://github.com/datenoio/internacia-db/issues/22)). `PSI`, `MINAMATA` and `B9`
   are now records. A search by name finds none of the Aarhus Convention, the Escazú Agreement,
   Lancang-Mekong Cooperation, the Three Seas Initiative, the Abraham Accords, GCAP, China-CEEC,
   PROSUR, the Lublin Triangle, the Craiova Group and the Blue Dot Network.
3. **Entities outside the UN.** Check VA, TW, HK, MO, PS, XK, CK and NU against depositary party
   lists, which often include them.
4. **Roster watch.** [roster-watch.md](roster-watch.md) compares 29 tier-1 organizations with
   Wikidata each week. Extend `data/watch/rosters.yaml` to more blocs that have a `wikidata_id`.
5. **Records without `includes`.** For each of the 72, either record that its members are not
   states or fill the roster.

## Stage 4. Process

- **Done, 2026-12-15:** the OpenSpec tasks that later changes had already carried out are
  closed, and the 15 completed changes are archived. `add-investment-agreements` keeps 3 open
  tasks: the `UAIA` record, the DFAT investment treaties and the EFTA investment agreements.
- Publish a machine-readable release diff (item A4 in
  [strategy-and-user-needs.md](strategy-and-user-needs.md)), so that consumers see coverage
  changes per release.

## Target metrics

| Metric | Baseline | Target |
|---|---|---|
| Memberships with `joined`, blocs of more than 120 members | 53.8% | 90% |
| Memberships with `joined`, blocs of up to 60 members | about 40% | 60% |
| Blocs with no dated membership | 805 | under 400 |
| `investment` records with `verification: official` | 4% | 25% |
| `fta` records with `verification: official` | 49% | 75% |
| `fta` records with `signed` | 77% | 95% |
| Countries party to 15 or more `trade_relations` records | 8 | 25 |
| Trade agreement records with `wikidata_id` (not `investment`, not `trade_relations`) | 6% | 50% |
| Organizations in the roster watch | 29 | 100 |

## How the baseline was measured

Build the datasets (`python scripts/builder.py build`). `python scripts/country_coverage_report.py`
prints the per-country rows as JSON, and `--markdown` prints the summary. The queries below give
the same figures on `data/datasets/internacia.duckdb`.

Share of dated memberships by bloc size:

```sql
WITH sz AS (
  SELECT intblock_id, count(*) AS n
  FROM current_memberships WHERE include_type = 'country' GROUP BY 1
)
SELECT CASE WHEN n <= 25 THEN '1: up to 25' WHEN n <= 60 THEN '2: 26 to 60'
            WHEN n <= 120 THEN '3: 61 to 120' ELSE '4: more than 120' END AS size,
       count(DISTINCT intblock_id) AS blocs,
       count(*) AS memberships,
       round(100.0 * count(m.joined) / count(*), 1) AS pct_joined
FROM current_memberships m JOIN sz USING (intblock_id)
WHERE m.include_type = 'country'
GROUP BY 1 ORDER BY 1;
```

Memberships per country, in all blocs and in blocs of at most 25 members:

```sql
WITH sz AS (
  SELECT intblock_id, count(DISTINCT country_code) AS n
  FROM current_memberships WHERE include_type = 'country' GROUP BY 1
)
SELECT c.code, c.subregion,
       count(DISTINCT m.intblock_id) AS blocs,
       count(DISTINCT m.intblock_id) FILTER (WHERE sz.n <= 25) AS small_blocs,
       round(100.0 * count(DISTINCT m.intblock_id) FILTER (WHERE m.joined IS NOT NULL)
             / count(DISTINCT m.intblock_id)) AS pct_joined
FROM countries c
JOIN current_memberships m ON m.country_code = c.code AND m.include_type = 'country'
JOIN sz USING (intblock_id)
WHERE c.un_member
GROUP BY 1, 2 ORDER BY blocs;
```

Verification level and field completeness by agreement type:

```sql
SELECT agreement_type, count(*) AS n,
       round(100.0 * count(*) FILTER (WHERE verification = 'official') / count(*)) AS pct_official,
       round(100.0 * count(signed) / count(*)) AS pct_signed,
       round(100.0 * count(wikidata_id) / count(*)) AS pct_wikidata
FROM trade_agreements GROUP BY 1 ORDER BY n DESC;
```

Agreements a country is a direct party to, by group:

```sql
SELECT p.party_id AS code,
       count(*) FILTER (WHERE a.agreement_type NOT IN
         ('investment', 'trade_relations', 'framework', 'preference_scheme')) AS trade,
       count(*) FILTER (WHERE a.agreement_type NOT IN
         ('investment', 'trade_relations', 'framework', 'preference_scheme')
         AND a.party_count = 2) AS bilateral,
       count(*) FILTER (WHERE a.agreement_type = 'trade_relations') AS trade_relations,
       count(*) FILTER (WHERE a.agreement_type = 'framework') AS framework,
       count(*) FILTER (WHERE a.agreement_type = 'investment') AS investment,
       count(*) FILTER (WHERE a.agreement_type = 'investment'
         AND a.verification = 'official') AS investment_official
FROM trade_agreement_parties p
JOIN trade_agreements a ON a.id = p.agreement_id
WHERE p.party_type = 'country'
GROUP BY 1 ORDER BY trade;
```
