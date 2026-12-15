# Intblock inclusion policy

Defines what belongs in the intblocks dataset and how to classify records with
`scope_category`.

## Inclusion criteria

An intblock is included when it is useful as a **stable join target** for
membership, hierarchy (`partof`), or named reference sets used by other
records in this repository.

| Kind | Include? | Examples |
|------|----------|----------|
| Intergovernmental organization (IGO) | Yes | UN, NATO, AU, ASEAN |
| Treaty / convention with parties roster | Yes | UNFCCC, CBD, UNCLOS |
| Standing policy forum / process | Yes | G7, G20, ARF, FATF |
| Named geographic / set groupings | Yes, labeled `reference_enumeration` | SIDS, Maghreb, Caribbean |
| Country attribute partitions | **No** — use country fields | Traffic hand, DVD region, scripts, legal tradition, rail gauge, broadcast systems |
| Ad-hoc news coalitions / one-off summits | Usually no | Unless membership is durable and sourced |
| Socioeconomic rankings / indices | No | HDI lists, GDP leagues (out of country & intblock scope) |
| Government form / regime typology | No on countries; not as intblock membership | Optional vocab only: `data/vocabs/government_forms.yaml` |

### Trade agreements: the registry and intblocks

Since 5.0.0 every free trade agreement, customs union, partial-scope or preferential
agreement and non-reciprocal preference scheme belongs in the **trade agreements
registry** (`data/trade_agreements/<ID>.yaml`, exported as `trade_agreements`,
`trade_agreement_parties` and the `country_trade_agreements` view), bilateral ones
included. So do services and digital agreements, bilateral investment treaties
(`investment`, `-BIT` ids), trade and investment framework agreements (`framework`,
`-TIFA` ids) and trade relations agreements (`trade_relations`, `-TRA` ids). The registry records agreements, parties, status, dates and catalogue ids. It
does not store trade values, tariff lines, depth scores or rankings
([OpenSpec change](../openspec/changes/archive/2026-11-23-add-trade-agreements-registry/design.md)).

| Agreement | Registry | Intblock |
|-----------|----------|----------|
| Two parties ever (a country, or a bloc that signs as one party such as the EU) | Record with `parties` | **No** — `USKR`, `CETA`, `EUJP` moved out in 5.0.0 with `moved` aliases |
| Three or more parties, signed or in force | Record with `intblock: <id>`; parties, name and dates are read from the intblock | Yes, with a roster from the official text (`RCEP`, `AGADIR`, `EFTAGCC`) |
| Three or more parties, proposed or under negotiation | Record with `parties` | Not until it is signed |
| Taken from a catalogue only (WTO RTA-IS, ADB ARIC) | `verification: catalogue`; a bloc may stand for its member states | A multilateral one is reported as an intblock candidate (`TRADE_AGREEMENT_INTBLOCK_CANDIDATE`) until its roster is sourced |

One record per legal instrument: WTO often lists goods (FTA) and services (EIA)
separately, and catalogues list upgrade protocols as separate rows; the registry keeps one
record. Instruments that amend or add to an agreement among its parties (upgrade and
amending protocols, CEPA Supplements, supplementary agreements, early harvest
arrangements, Joint Committee decisions) go in the record's `instruments` list and do not
change its `status` or dates. An agreement that replaces another is a separate record with
`supersedes`; an agreement concluded under an umbrella treaty with its own parties (LAIA
partial-scope agreements) is a separate record; an accession or withdrawal is party data.
An early harvest arrangement under an agreement that has a record is one of its
instruments; a record whose only signed instrument is an early harvest arrangement
describes that arrangement until the full agreement is signed
([OpenSpec change](../openspec/changes/archive/2026-12-15-add-trade-agreement-instruments/design.md)). Bilateral schedules inside a plurilateral agreement are part of it
(`USCR` merged into `CAFTADR`). UK continuity copies of EU agreements are separate legal
instruments and get their own registry records. Constitutive instruments of an IGO
already recorded (`EU`, `CCASG`) are not registry records of their own unless they are
the customs union or free trade area itself (`MERCOSUR`, `SACU`, `EAEU`).

Source rosters from the official treaty text or the depositary, not only the catalogue
card: the WTO Secretariat warns that accessions and withdrawals are under-notified, and
ADB ARIC lists only the parties that are ADB members on its index and lags on status.

### Preferential trade arrangements (WTO PTA Database)

The WTO PTA Database lists **non-reciprocal** schemes (national GSP, LDC-only
DFQF, and waiver programmes). These are distinct from RTAs. Every scheme may get a
registry record with `agreement_type: preference_scheme` (see above); the table below is
the bar for an **intblock**, which needs a named, durable join target with a roster
distinct from `GSP` (grantors) and `LDC`:

| Include | Skip |
|---------|------|
| Named waiver programmes with an official acronym and a distinct beneficiary roster (`AGOA`, `CBERA`, `CARIBCAN`) | National GSP ID cards (`GSP – Japan`, `GSP – Armenia`, …) — already the `GSP` grantor record |
| Named GSP **arrangements** whose beneficiary list is not the UN LDC list (`GSPPLUS`) | LDC-only DFQF schemes (India DFTP, Chile/Korea/Morocco/Taipei DFQF, …) — roster ≈ `LDC` |
| Historical predecessors that complete a lineage already in the dataset (`ATPA` → `USPE`/`USCO`) | Untitled or one-country preferences (US–Nepal, EU–Pakistan 2012–13, EU–Moldova 2008–15) |
| | GSP successors already noted on `GSP` (`UK DCTS`); Everything But Arms (join via `LDC`) |
| | Constitutive or political instruments that are not this PTA (`COFA` vs “Former Trust Territory of the Pacific Islands”) |

One intblock per legal instrument: CBERA and CBTPA stay one `CBERA` record; EU
GSP+ is one `GSPPLUS` record, not a split of `GSP`. Source rosters from the
grantor’s official list (USTR, Canada/WTO waiver, EU GSP regulation). Eligibility
on these schemes is reviewed annually and is under-notified in the Secretariat
database.

### International investment agreements (UNCTAD IIA Navigator)

UNCTAD’s IIA Navigator lists thousands of bilateral investment treaties (BITs)
and treaties with investment provisions (TIPs), including a [by-country-grouping](https://investmentpolicy.unctad.org/international-investment-agreements/by-country-grouping)
index. Internacia does **not** import that catalogue. Include an IIA only when
it is a **named, durable join target** whose parties roster is distinct from an
existing IGO or FTA:

| Include | Skip |
|---------|------|
| Named plurilateral investment treaties with an official short title and a ratifiers list that is not the parent IGO (`OICIA`, `ACIA`, `UAIA`, `CJKIA`) | Bilateral `Country A – Country B` BITs and FIPAs, including the treaties of the Belgium–Luxembourg Economic Union: they go in the trade agreements registry as `agreement_type: investment` records with `-BIT` ids (`AMCA-BIT`), not in intblocks. A Belgium–Luxembourg treaty lists the `BLEU` intblock as one party |
| Named CIS/REC services-and-investment instruments whose extra or missing parties make a distinct roster (`CISFTASERVICES`, `PCFI`) | FTA investment chapters of an FTA already recorded (`RCEP`, `CETA`, `ACFTA`/`AHKIA`, EU and EFTA extra-regional deals) |
| Plurilateral termination or reform instruments whose parties are a subset of an IGO (`INTRAEUBIT`) | Community acts whose roster equals the parent IGO (ECOWAS Supplementary Act A/SA.3/12/08; SADC FIP after Comoros accession) — note on the parent |
| Historical predecessors that complete a lineage already in the dataset | Constitutive instruments of an IGO already recorded (COMESA Treaty, ECOWAS Treaty, Revised Treaty of Chaguaramas) |
| | Framework / TIFA rows (registry `framework` records, not intblocks) and UNCTAD TIP type-3 cooperation mandates |
| | Not-in-force protocols (`AfCFTA` Investment Protocol until 22 ratifications; COMESA CCIA; MERCOSUR Protocol of Colonia) and non-binding models (Pan-African Investment Code) |

One intblock per legal instrument: ASEAN+1 investment agreements stay notes on
the parent FTA (`ACFTA`, `AHKFTA`, `AKFTA`, `AIFTA`). Source rosters from the
depositary (OIC General Secretariat / COMCEC annex, ASEAN Secretariat, League of
Arab States, CIS Executive Committee, Council of the EU treaty office, Chinese MFA
treaty texts, Paraguay MFA for MERCOSUR protocols), not only the UNCTAD grouping card
(signatories are often listed alongside ratifiers). Signature-only participants
are omitted, as with UNTC records.

ICSID, MIGA, the New York Convention, the Mauritius Transparency Convention, and
the Energy Charter Treaty are already recorded as `ICSID`, `MIGA`, `NYC`,
`MAURITIUS`, and `ECT`.

### Attribute partitions → country fields

These classifications were previously inverted as intblocks and are now country
properties (with controlled vocabs under `data/vocabs/`):

| Former blocktype | Country field |
|------------------|---------------|
| `traffichand` | `car_side` (`left` \| `right`) |
| `writingdirection` | `writing_directions` |
| `writingsystem` | `writing_systems` |
| `dvdregion` | `dvd_region` |
| `teleregion` | `broadcast_systems` |
| `lawsystem` | `legal_systems` |
| `railgauge` | `rail_gauges` |
| `govform` | *(retired; vocab-only, not on countries)* |

Retired intblock ids map via `data/attribute_intblock_migrations.yaml`
(exported as `data/datasets/attribute_intblock_migrations.json`).

## `scope_category` values

| Value | Meaning |
|-------|---------|
| `igo` | Standing intergovernmental organization with independent institutional identity or juridical personality |
| `treaty_body` | Treaty, protocol, or convention (parties are members) |
| `policy_forum` | Ongoing forum, process, club, or intergovernmental implementation/cooperation platform without independent IGO personality |
| `reference_enumeration` | Named geographic or set grouping (not attribute partitions) |
| `intergovernmental_body` | Standing subsidiary/intergovernmental organ, commission, office, fund, or joint multilateral fund partnership without independent IGO status |
| `non_state_organization` | International NGO, professional/industry association, or federation not constituted by states as an IGO |

Source JSON Schema keeps this field optional for non-formal historical/de-facto records;
**every `status: formal` intblock must set it**. The CLI validator and quality analyzer
now treat a missing formal category as a blocking error/IMPORTANT issue.

`igo` requires independent institutional identity, so it is incompatible with
`status: informal` or `status: de-facto`. Informal coalitions, caucuses, and
intelligence-sharing groups (for example `QSD`, `BASIC`, `MIKTA`, `CLUBDEBERNE`,
and the five UN regional groups) are `policy_forum`; an analyst classification
such as `3GC` is a `reference_enumeration`. The validators report the
combination as `SCOPE_CATEGORY_STATUS_CONFLICT` (a blocking error/IMPORTANT issue).

`scope_category` classifies the **record's entity**, not the role or nationality of
entries in `includes`. An independent treaty-established institution with its
own juridical personality remains `igo` even if affiliated with a larger group
(e.g. African Development Fund, `AFDF`). A dependent commission established by
a FAO Article XIV agreement may be `intergovernmental_body` when the record is
the **commission**, not the agreement (e.g. `APFIC`). FAO Article VI commissions,
the joint FAO/WHO Codex Commission, and the GCC Secretariat's Patent Office are
other examples. The Asian Development Fund (`ADF`) and Adaptation Fund (`AF`)
are funds without their own country-member rosters, not independent IGOs.

The legally independent African Development Fund (`AFDF`) is instead an `igo`:
its 29 dated State Participants must not be confused with the 82 mixed country
links previously ascribed to the Fund or with financing recipients. The Climate Investment Funds (`CIF`) are a standing
two-fund partnership, not a third IGO and not an enumeration of their 15
contributors. CIF is an `intergovernmental_body` with no country-member roster.
The ESCAP Trans-Asian Railway Network (`TAR`) is a cooperation platform and
`policy_forum`; its geographic coverage of 28 countries is not membership.
Its **separate** Intergovernmental Agreement (`TARAGREEMENT`) is a `treaty_body`
with 22 parties. Do not attach treaty accession dates to the network or infer
that a country served by a railway is a party to the treaty.

For an NGO such as MSF or an industry association such as CANTO, offices and
member organizations' locations are **not** countries that belong to the NGO.
Where an entity has no meaningful country-level membership list, omit `includes`
and `membership_count`, and set `membership_applicability: not_applicable`.
Do not turn a parent organization's country members (GCC), funding beneficiaries
(ADF), donors (AF), or representatives' countries (RDR) into member states of a
subsidiary. Retain documented `participant` links only when the country itself
participates; subnational members are not their entire parent countries.

**Compatibility:** these two additional enum values are additive for open-string
consumers but potentially breaking for SDKs or queries with a closed four-value
enum. Extend downstream parsers and regenerate data exports together; do not
interpret `intergovernmental_body` as a synonym of `igo` or as proof that
`includes` contains a complete country roster.

An out-of-scope corporate media operator cannot acquire a false category merely
to satisfy validation. `TELESUR` was retired from intblocks after its legal form
was confirmed; see [retired intblock IDs](retired-intblock-ids.md). Its ID stays in
`intblocks_aliases.yaml` with `reason: retired` and no `target`, so it never
resolves to an unrelated intblock.

World Bank regional, income, lending, and analytical aggregates under the `wbgroup`
blocktype are always `reference_enumeration`, even when their source is formal and
their `status` is `formal`. They are published classification sets, not organizations.
World Bank institutions such as `WB` and `IBRD` remain `igo` records.

## `institutional_design`

`institutional_design` records what a record's founding instrument and rules of procedure let the
organization decide and enforce. Its values and their boundary cases are defined in
[`data/schemas/institutional_design.yaml`](../data/schemas/institutional_design.yaml). The rules are:

- It is optional. An absent object or subfield means unknown; record only what the source settles.
- It is allowed only on `igo`, `treaty_body`, `policy_forum` and `intergovernmental_body` records.
  A named country set (`reference_enumeration`) has no organs, and states do not take a
  `non_state_organization`'s decisions.
- `decision_rule` and `decision_force` describe the principal decision-making organ: the organ of
  member-state representatives that adopts the main acts. Record its default rule; use `mixed`
  only when the instrument names no default.
- A general secretariat is not an independent organ. An organ that never became operational, or is
  suspended, is not a standing organ. Ad hoc arbitration with a binding award is `dispute_panel`.
- An automatic loss of vote for arrears is not an enforcement measure; a suspension that an organ
  decides is.
- `mutual_defence` counts only an instrument binding all members of the record. A separate pact
  that binds only its ratifying members does not count.
- `veto_holders` lists only treaty-granted vetoes that other members lack, and each holder must be a
  current member.
- Every populated record needs a `provenance` entry with `field: institutional_design`, citing the
  instrument from the organization's or a government's site, or a recognized legal-text repository.
- Values are never inferred from `blocktype`, directory or `topics`. Batch changes go through a
  reviewed manifest and `scripts/backfill_institutional_design.py` (dry run by default).

The field is not a ranking. It does not store influence scores, vote shares, quotas or budget
contributions, and capacity indicators such as GDP or military spending stay out of countries.

## `includes[].role` on infrastructure records

`includes[].role` records a country's function on an infrastructure route. Values and kinds are
defined in [`data/schemas/include_roles.yaml`](../data/schemas/include_roles.yaml):

- Pipelines (`gaspipeline`, `oilpipeline`) are directional: `origin` (the route starts here),
  `transit` (crosses and continues), `destination` (the route ends here; a branch end counts).
  Offtake along the route does not change `transit`. A pipeline needs at least one `origin` and
  one `destination`.
- Linear transport corridors (`corridor`, usually an additional blocktype) run both ways:
  `terminal` (an end country) and `transit`. A corridor needs at least two `terminal` entries. A
  network of routes, such as the Asian Highway or the Trans-Asian Railway, is not a corridor.
- `status` keeps saying how a country relates to the record; `role` says what it does on the route.
- Once any current country entry has a role, every current country entry needs one, and the
  record needs a `provenance` entry with `field: includes` citing the route (operator, government,
  intergovernmental or project-finance source).
- A country listed on the record but not on its own route (for example on a connected pipeline) is
  a roster question: the record is deferred instead of forcing a role.

## Boundaries vs treaties in `partof`

`partof` expresses **organizational hierarchy**, not “established by treaty X”.
Treaty nesting (protocol → convention) is allowed. Organization → pure treaty
links should be described in text instead (see `partof` hierarchy validation).

Specialized UN agencies prefer `partof: UN` (not ECOSOC alone).

## Intblock `id` naming

- **Uppercase ASCII** letters and digits only. Filename stem must match `id` exactly
  (case-sensitive).
- Prefer the **official acronym** the organization uses (`NATO`, `OECD`, `AUKUS`).
- No hyphens or spaces: drop punctuation (`NORTHSEASUMMIT`, `FATFGREYLIST`).
- If two bodies share an acronym, keep the well-known id and disambiguate the other
  (`sports/ICC` vs criminal-court alias) with a `reason: disambiguated` entry in
  `data/intblocks_aliases.yaml`, added in the same change (the build generates
  `intblocks_aliases.json`) — do not silently reuse an id.
- Do not invent nonce abbreviations that the organization itself does not use.
- Typos in existing ids are fixed through the alias mechanism (rename + alias), not
  by leaving a misspelled primary key.

## Directory vs `blocktype`

- The **directory** under `data/intblocks/` is the **primary** `blocktype`: it is the
  first value of the record's `blocktype` list and must exist in
  `data/blocktypes/blocktypes.yaml`. The validator reports `PRIMARY_BLOCKTYPE_MISMATCH`
  otherwise.
- The YAML `blocktype` list may include additional keys (`military` + `political`).
- Thin categories (few records) are allowed; **empty directories should be removed**.
- Do not create a new category folder without adding the blocktype to the taxonomy in
  the same PR.

## Blocktype semantics

A blocktype says **what an entity does** (its domain or function). `scope_category`
says **what kind of entity it is** (IGO, treaty, forum, non-state organization). Do not
encode entity form in a blocktype: a regional fisheries management organization is
`fisheries` with `scope_category: igo`.

- Every taxonomy entry has a `description` (scope note). Where keys overlap, the notes
  state the boundary: `maritime` / `ocean` / `fisheries`, `research` / `scientific`,
  `bank` / `fund` / `financial`, `political` / `forum`, `legal` / `court`. Read them
  before choosing a directory.
- Multipurpose regional organizations (AU, ASEAN, Nordic Council of Ministers) are
  `political`. Development cooperation is `development`, financial regulation and
  anti-money-laundering bodies are `financial`, public administration and
  anti-corruption bodies are `governance`, and intergovernmental commodity bodies and
  study groups are `commodity`.
- **`intorg` is deprecated.** It described entity form, which `scope_category` holds.
  It stays as the last blocktype of the 358 records listed in
  `data/schemas/deprecated_blocktypes_baseline.yaml` until the next MAJOR release, so
  existing queries return the same rows. Do not add it to any record, and never use it
  as the primary blocktype. To select IGOs, filter on `scope_category = 'igo'`.
- **A blocktype never combines two other blocktypes.** A bloc in several domains lists
  each of them. `eccurr` and `cuscurr` are deprecated: use `[economic, currency]` and
  `[customs, currency]`. They stay as the last blocktype of `OECS`, `CEMAC` and `UEMOA`
  until the next MAJOR release.
- **Currency unions are their own `currency` records** (`EUROAREA`, `CFAWEST`, `ECCU`),
  whose `includes` list the countries that use the currency. An organization in another
  domain adds `currency` as a secondary blocktype only when its own treaties establish
  the currency and every full member uses it (`UEMOA`, `CEMAC`, `OECS`; not `EU`).
  Central banks are `bank`. Passport-free travel areas such as Schengen are `travel`,
  not `customs`.

## Discovery catalogues

Gap-finding lists (UN Treaty Collection, WTO RTA-IS, ADB ARIC, WTO PTA Database,
UNCTAD IIA Navigator, Wikipedia `.int` organizations) and the roster authorities used to
compile membership are documented in [intblock-sources.md](intblock-sources.md).
How to search those catalogues and improve existing records:
[discovery.md](discovery.md). Do not import those catalogues wholesale; every
candidate still has to meet the inclusion criteria above.

## Related

- [discovery.md](discovery.md) — how to search catalogues and improve records
- [intblock-sources.md](intblock-sources.md) — catalogues searched and roster authorities
- [entity-classification-policy.md](entity-classification-policy.md)
- [ai-consumers.md](ai-consumers.md)
- [agents/add-intblock-example.md](agents/add-intblock-example.md) — worked add-a-record walkthrough
- [enrichment.md](enrichment.md) — Wikidata completeness exclusions
