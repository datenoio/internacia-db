# trade-agreements Specification

## Purpose

Record every free trade, preferential and customs union agreement in the world, bilateral ones included, and every non-reciprocal preference scheme, as one source file per legal instrument in `data/trade_agreements/`. Each record has its parties, status, dates, catalogue identifiers (WTO RTA-IS, ADB ARIC, WTO PTA Database) and provenance. A multilateral agreement that is signed or in force keeps its roster in a linked intblock, so a roster is never stored twice. The records are exported as the `trade_agreements` and `trade_agreement_parties` tables and the `country_trade_agreements` view. These are reference data, not indicators: no trade values, tariff lines, depth scores or rankings.
## Requirements
### Requirement: Trade agreement source records

The repository SHALL keep trade agreements in `data/trade_agreements/<ID>.yaml`, one file per legal instrument, validated by `data/schemas/trade_agreements.schema.json`. Each record SHALL have `id`, `name`, `agreement_type`, `status`, `verification`, `last_verified` and a non-empty `provenance` list. `agreement_type` SHALL be one of `fta`, `customs_union`, `pta`, `preference_scheme`, `services`, `investment`, `digital`, `framework` or `other`. `status` SHALL be one of `proposed`, `negotiating`, `suspended`, `signed`, `in_force`, `terminated`, `abandoned` or `superseded`. `suspended` SHALL mean that negotiations were launched and then suspended, paused or put on hold without being formally ended; an agreement in force whose application is suspended SHALL keep `in_force`. `verification` SHALL be `official` or `catalogue`. After a linked record reads its intblock, an agreement SHALL have `signed` when its status is `signed`, `in_force` when its status is `in_force`, `terminated` or `superseded`, and `ended` when its status is `terminated` or `superseded`; a `superseded` record SHALL name `superseded_by`. A `proposed`, `negotiating`, `suspended`, `signed` or `abandoned` agreement SHALL NOT have an `in_force` date, and a `suspended` agreement SHALL NOT have `provisional_application` either. `ended` SHALL NOT be earlier than `signed` or `in_force`; `in_force` MAY be earlier than `signed`, because an agreement can apply retroactively.

#### Scenario: Valid bilateral record

- **WHEN** a record `AMGE` has `agreement_type: fta`, `status: in_force`, `signed`, `in_force`, two country parties and provenance
- **THEN** validation passes

#### Scenario: Unknown status

- **WHEN** a record declares `status: ratified`
- **THEN** JSON Schema validation rejects the record

#### Scenario: In force without a date

- **WHEN** a record has `status: in_force` and no `in_force` date
- **THEN** the validator reports an error

#### Scenario: Retroactive entry into force

- **WHEN** a record has `signed: '1983-03-28'` and `in_force: '1983-01-01'`
- **THEN** validation passes

#### Scenario: Suspended negotiations

- **WHEN** a record `EFTATSOUZ` has `status: suspended`, no dates, seven country parties and provenance
- **THEN** validation passes
- **AND** the quality report does not list it as an intblock candidate

#### Scenario: Suspended with an entry-into-force date

- **WHEN** a record has `status: suspended` and an `in_force` date
- **THEN** the validator reports a `TRADE_AGREEMENT_STATUS_DATE` error

### Requirement: Parties and intblock link

A record SHALL have either `parties` or `intblock`, not both. Each party SHALL have `id` and `type` (`country` or `intblock`), SHALL resolve to an existing country `code` or intblock `id`, and SHALL appear once. A record SHALL NOT link an intblock with fewer than three party entries.

The build SHALL derive the parties of a linked record from the intblock's `includes` entries whose status makes them parties. These statuses are `member`, `founding_member`, `former_member`, `participant` and the associate statuses, and `contributor` and `recipient` on preference schemes. The build SHALL take the record's name and Wikidata id from the intblock, its links from the intblock followed by the record's own `links` (a URL listed once), and its dates unless the record sets them.

A signed or in-force record that lists three or more current parties and has no `intblock` SHALL be reported by the quality report as an intblock candidate. Records with `agreement_type: preference_scheme` are not reported: a non-reciprocal scheme is a set of grantor–beneficiary links, not a country group.

#### Scenario: Both parties and intblock

- **WHEN** a record sets `intblock: RCEP` and also lists `parties`
- **THEN** the validator reports an error

#### Scenario: Unresolved party

- **WHEN** a party has `id: XZ` and no country or intblock has that id
- **THEN** the validator reports an error

#### Scenario: Derived parties

- **WHEN** the record `RCEP` sets `intblock: RCEP`
- **THEN** `trade_agreement_parties` has one row per entry of the `RCEP` intblock's `includes`, with `joined` as `in_force` and `left` copied

#### Scenario: Multilateral agreement in force without an intblock

- **WHEN** a record in force lists three country parties and no `intblock`
- **THEN** the quality report lists it as `TRADE_AGREEMENT_INTBLOCK_CANDIDATE`, and the validator does not fail

#### Scenario: Preference scheme without an intblock

- **WHEN** the record `JP-GSP` is in force, has `agreement_type: preference_scheme` and lists one grantor and 130 beneficiaries
- **THEN** the quality report does not list it as `TRADE_AGREEMENT_INTBLOCK_CANDIDATE`

#### Scenario: Linked record overrides a date

- **WHEN** the record `EAEU` links the `EAEU` intblock, whose `founded` is the entry into force, and sets `signed: '2014-05-29'`
- **THEN** `trade_agreements` has `signed = '2014-05-29'` for `EAEU`

#### Scenario: Linked record adds a text link

- **WHEN** the record `SAFTA` links the `SAFTA` intblock and lists a `treaty_text` link
- **THEN** the exported `links` of `SAFTA` hold the intblock's links followed by the `treaty_text` link

### Requirement: Trade agreement identifiers

Registry ids SHALL be unique, SHALL be uppercase for new records (a linked record keeps its intblock's id, such as `AfCFTA`), and SHALL share one namespace with intblock ids and intblock aliases. A registry id MAY equal an intblock id only when the record's `intblock` names that id. Records moved from intblocks SHALL keep their ids, and each moved id SHALL be listed in `data/intblocks_aliases.yaml` with `reason: moved` and `target_dataset: trade_agreements`.

#### Scenario: Collision with an unrelated intblock

- **WHEN** a registry record `SAFTA` lists Australia and Singapore as parties while the intblock `SAFTA` is the South Asian Free Trade Area
- **THEN** the validator reports an id collision

#### Scenario: Moved id resolves

- **WHEN** a consumer looks up `USKR` in `intblocks_aliases`
- **THEN** it gets `reason: moved`, `target: USKR` and `target_dataset: trade_agreements`

### Requirement: Trade agreement exports

The build SHALL export a `trade_agreements` table (primary key `id`) and a `trade_agreement_parties` table (primary key `agreement_id`, `party_id`; foreign key `agreement_id` to `trade_agreements.id`) as Parquet, JSONL and DuckDB tables, listed in `contract.json` and `datapackage.json`. The enum columns SHALL be open. The DuckDB export SHALL include a view `country_trade_agreements` with one row per country and agreement, where country parties map directly and bloc parties expand to the bloc's current members with `via` set to the bloc id.

#### Scenario: Country agreements through a bloc

- **WHEN** a consumer queries `country_trade_agreements` for `country_code = 'FR'`
- **THEN** the result includes `EUJP` with `via = 'EU'`

#### Scenario: Former bloc member

- **WHEN** a consumer queries `country_trade_agreements` for `country_code = 'GB'`
- **THEN** the result does not include `EUKR`, because the United Kingdom is not a current EU member

### Requirement: Trade agreement scope

The registry SHALL record agreements, parties, status, dates, catalogue identifiers and provenance only. It SHALL NOT store trade values, tariff lines, preference margins, depth or coverage scores, or rankings, and the schema SHALL NOT define numeric trade fields.

#### Scenario: Numeric trade field rejected

- **WHEN** a record adds `trade_value_usd`
- **THEN** JSON Schema validation rejects the record

### Requirement: Catalogue-level records

Records taken only from a catalogue (WTO RTA-IS, the WTO Preferential Trade Arrangements Database, ADB ARIC or GPTAD) SHALL set `verification: catalogue` and SHALL cite the catalogue row in `provenance`. When the catalogue dates its roster, as the PTA Database does with "As of" versions, the provenance `source` SHALL include that date. Records linked to an intblock, and records moved from intblocks, SHALL set `verification: official`. The quality report SHALL count records by verification level. A record created from GPTAD SHALL NOT take its status from GPTAD alone, because GPTAD statuses date from around 2010: the status, and any `ended` date and successor, SHALL cite another source in `provenance`.

#### Scenario: ARIC row imported

- **WHEN** an ARIC row with `aric_id: 2` is imported without an official source
- **THEN** the record has `verification: catalogue` and a provenance entry citing `https://aric.adb.org/fta.php?id=2&ssid=3`

#### Scenario: PTA Database row imported

- **WHEN** the EU GSP row, whose latest version is dated 2017-06-29, is imported as `EU-GSP`
- **THEN** the record has `verification: catalogue`, `wto_pta_ids: [36]`, and a provenance entry citing `https://ptadb.wto.org/ptaList.aspx` whose `source` names the version date 2017-06-29

#### Scenario: Linked record must be official

- **WHEN** a record sets `intblock: RCEP` and `verification: catalogue`
- **THEN** the validator reports an error

#### Scenario: GPTAD agreement missing from the registry

- **WHEN** the GPTAD agreement Croatia - Lithuania (`gptad_id: 463`) has no registry record
- **THEN** the new record has `verification: catalogue`, a provenance entry citing the GPTAD text for its parties, and a provenance entry citing another source for its status

### Requirement: Preference scheme party roles

A party of a `preference_scheme` record SHALL be a `grantor` or a `beneficiary`.

- **Records that list `parties`.** Each party SHALL set `role` to `grantor` or `beneficiary`. The record SHALL have at least one grantor. It SHALL have at least one beneficiary, unless another preference scheme names it as `parent`. A record of any other `agreement_type` SHALL NOT set `role`.
- **Linked intblocks.** A linked preference-scheme intblock SHALL use only `contributor` and `recipient` as party statuses in its `includes`. The build SHALL map `contributor` to `grantor` and `recipient` to `beneficiary`.
- **Exports.** `trade_agreement_parties` and `country_trade_agreements` SHALL have a `role` column. It SHALL be `grantor` or `beneficiary` on preference schemes and `party` on all other agreements. A bloc party that `country_trade_agreements` expands to its current members SHALL keep its role. The `role` enum SHALL be open.

#### Scenario: Missing role on a preference scheme

- **WHEN** a record `CN-LDC` has `agreement_type: preference_scheme` and a party without `role`
- **THEN** the validator reports an error

#### Scenario: Role on a reciprocal agreement

- **WHEN** a record `AMGE` has `agreement_type: fta` and a party with `role: grantor`
- **THEN** the validator reports an error

#### Scenario: Scheme without a beneficiary

- **WHEN** a record `IN-DFTP` lists only a grantor, and no other record names it as `parent`
- **THEN** the validator reports an error

#### Scenario: Linked intblock with a member status

- **WHEN** the record `SPARTECA` links the `SPARTECA` intblock, and an entry of its `includes` has `status: member`
- **THEN** the validator reports an error

#### Scenario: Grantor bloc expanded

- **WHEN** a consumer queries `country_trade_agreements` for `country_code = 'FR'` and `agreement_id = 'EU-GSP'`
- **THEN** the row has `role = 'grantor'` and `via = 'EU'`

#### Scenario: Beneficiary row

- **WHEN** a consumer queries `country_trade_agreements` for `country_code = 'BD'` and `agreement_id = 'EU-GSP'`
- **THEN** the row has `role = 'beneficiary'` and `via` NULL

#### Scenario: Reciprocal agreement row

- **WHEN** a consumer queries `trade_agreement_parties` for `agreement_id = 'EUJP'`
- **THEN** every row has `role = 'party'`

### Requirement: Preference sub-schemes

A `preference_scheme` record MAY set `parent` to the id of the preference scheme it belongs to: a framework, or a national scheme of the same grantor.

- `parent` SHALL resolve to a `preference_scheme` record.
- A chain of parents SHALL NOT form a cycle.
- A record of any other `agreement_type` SHALL NOT set `parent`.
- When the parent lists at least one beneficiary, the record's current grantors SHALL equal the parent's current grantors, and its current beneficiaries SHALL be a subset of the parent's current beneficiaries.
- The `trade_agreements` table SHALL have a `parent` column, with a foreign key to `trade_agreements.id`.

#### Scenario: Valid sub-scheme

- **WHEN** `EU-GSP-EBA` sets `parent: EU-GSP`, both records have the `EU` intblock as grantor, and every `EU-GSP-EBA` beneficiary is also a current `EU-GSP` beneficiary
- **THEN** validation passes

#### Scenario: Beneficiary outside the parent

- **WHEN** `EU-GSP-EBA` lists `VU` as a current beneficiary, and `EU-GSP` does not
- **THEN** the validator reports an error

#### Scenario: Framework parent

- **WHEN** `EAEU-GSP` sets `parent: GSP`, and the `GSP` framework lists grantors but no beneficiaries
- **THEN** validation passes, even though `GSP` lists EAEU member states and not the `EAEU` intblock

#### Scenario: Unresolved parent

- **WHEN** a record sets `parent: XX-GSP` and no record has that id
- **THEN** the validator reports an error

### Requirement: WTO PTA Database identifiers

A record MAY set `wto_pta_ids`, a list of unique positive integers. Each integer SHALL be the PTA id of a row in the WTO Preferential Trade Arrangements Database that describes the record's legal instrument. A PTA id SHALL NOT appear in more than one record. The `trade_agreements` table SHALL have a `wto_pta_ids` column, a list of integers.

#### Scenario: One instrument notified by several members

- **WHEN** `EAEU-GSP` sets `wto_pta_ids: [87, 96, 98, 100]`
- **THEN** validation passes, and `trade_agreements` has the four ids for `EAEU-GSP`

#### Scenario: PTA id used twice

- **WHEN** `AGOA` and `US-AGOA` both set `wto_pta_ids: [37]`
- **THEN** the validator reports an error

### Requirement: Preference scheme beneficiary history

A `verification: catalogue` preference scheme imported from the WTO Preferential Trade Arrangements Database SHALL date its beneficiaries from the database's versions. Only versions that list at least one beneficiary count; they are called populated versions here.

- **Joining.** A beneficiary listed in a populated version after the earliest one SHALL have `in_force` set to the "As of" date of the first populated version that lists it in its latest spell.
- **Baseline.** A beneficiary already listed in the earliest populated version SHALL NOT have `in_force`, unless that version is the scheme's first version.
- **Leaving.** A beneficiary missing from the latest version SHALL have `left` set to the "As of" date of the first populated version that no longer lists it.
- **Former beneficiaries.** A beneficiary that appears only in versions before the latest SHALL be a party with `role: beneficiary` and `left`, and the export SHALL mark it `former_party`.
- **Earlier spells.** Each beneficiary SHALL have one party entry. The dates of spells before the latest SHALL be written in the party's `note`.
- **Provenance and notes.** The record's `parties` provenance SHALL name the range of versions read. Its notes SHALL say that the beneficiary dates are no-later-than dates.
- **Sub-schemes.** A sub-scheme's beneficiaries SHALL be dated by the same rules, from the sub-scheme's list in each version.

#### Scenario: Beneficiary added in a later version

- **WHEN** a country is missing from the AGOA-like scheme's version of 2011-10-25 and listed in its version of 2013-06-01 and every later version
- **THEN** its party has `in_force: '2013-06-01'` and no `left`

#### Scenario: Baseline beneficiary has no start date

- **WHEN** the earliest populated version of `EU-GSP` is dated 2011-12-09, the scheme's first version is dated 1971-07-01, and a country is listed in every version from 2011-12-09
- **THEN** its party has no `in_force` and no `left`

#### Scenario: Graduated beneficiary

- **WHEN** a country is listed in the `EU-GSP` version of 2011-12-09 and not in the version of 2014-01-01 or any later one
- **THEN** `EU-GSP` lists it with `role: beneficiary` and `left: '2014-01-01'`, and `trade_agreement_parties` has the row with `status = 'former_party'`

#### Scenario: Suspended and reinstated beneficiary

- **WHEN** a country is listed from 2011-10-25, missing from 2015-01-01, and listed again from 2018-06-01 to the latest version
- **THEN** its party has `in_force: '2018-06-01'` and no `left`, and its `note` names the earlier spell from 2011-10-25 to 2015-01-01

#### Scenario: Scheme that starts in the database

- **WHEN** the earliest populated version of `GB-DCTS` is also its first version, dated 2023-06-19
- **THEN** every beneficiary in that version has `in_force: '2023-06-19'`

### Requirement: Trade agreement party dates

A party's dates SHALL lie within the agreement's dates, compared at their shared precision:

- the party's `in_force` SHALL NOT be earlier than the agreement's `in_force`;
- the party's `left` SHALL NOT be later than the agreement's `ended`;
- the party's `left` SHALL be later than the party's own `in_force`.

The validator SHALL report a violation as `TRADE_AGREEMENT_PARTY_DATE`.

#### Scenario: Party joins before the agreement starts

- **WHEN** `GB-DCTS` has `in_force: '2023-06-19'` and a party with `in_force: '2021-01-01'`
- **THEN** the validator reports `TRADE_AGREEMENT_PARTY_DATE`

#### Scenario: Party leaves after the agreement ended

- **WHEN** `US-ATPA` has `ended: '2013-07-31'` and a party with `left: '2014-01-01'`
- **THEN** the validator reports `TRADE_AGREEMENT_PARTY_DATE`

#### Scenario: Dates at different precision

- **WHEN** an agreement has `in_force: '2014'` and a party has `in_force: '2014-01-01'`
- **THEN** validation passes

### Requirement: Linked preference scheme rosters are reviewed, not rewritten

The history walk SHALL NOT edit the `includes` of an intblock that a preference scheme links (`AGOA`, `CBERA`, `CARIBCAN`, `SPARTECA`, `GSPPLUS`). It SHALL write a review report for each such scheme. The report SHALL list the `joined` and `left` dates the versions suggest, and the countries the versions list that are missing from `includes`, or the other way round.

#### Scenario: AGOA difference reported

- **WHEN** the AGOA versions list a country that the `AGOA` intblock does not include
- **THEN** the review report lists that country with its suggested dates, and `data/intblocks/pta/AGOA.yaml` is unchanged

### Requirement: DESTA identifiers

A trade agreement record MAY set `desta_id`, the `number` of its base treaty in the DESTA (Design of Trade Agreements) list of treaties, as an integer of at least 1. The build SHALL export it as a nullable `int64` column `desta_id` of `trade_agreements`. `desta_id` SHALL be a catalogue identifier like `wto_rta_id`, `aric_id` and `gptad_id`: a value SHALL appear on at most one record, and the validator SHALL report a repeated value as `DUPLICATE_IDENTIFIER`. A DESTA row that is not a base treaty (an accession, withdrawal, protocol or amendment, consolidated version or negotiation) SHALL map to no record. The registry SHALL NOT store DESTA's design coding or depth indices.

#### Scenario: DESTA id exported

- **WHEN** the record `ARCR-1983` sets `desta_id: 37`
- **THEN** `trade_agreements` has `desta_id = 37` for `ARCR-1983`

#### Scenario: Repeated DESTA id

- **WHEN** two records set `desta_id: 37`
- **THEN** the validator reports `DUPLICATE_IDENTIFIER` on the second record

#### Scenario: Accession row

- **WHEN** DESTA lists `MERCOSUR Venezuela accession` with number `604+1`
- **THEN** no record takes that number, and Venezuela's dates on `MERCOSUR` come from an official source

### Requirement: Records created from DESTA

A record created because DESTA lists an agreement the registry lacks SHALL NOT take its status or dates from DESTA. Its status, its dates and any `ended` date or successor SHALL cite another source in `provenance`: a depositary, a party government, the UN Treaty Series, EUR-Lex or the WTO. An agreement without such a source SHALL NOT be added.

#### Scenario: ALADI agreement listed by DESTA

- **WHEN** DESTA lists `Argentina Costa Rica` of 1983 (number 37) and the registry has no record for AAP.A25TM 2
- **THEN** the new record `ARCR-1983` cites the ALADI record of AAP.A25TM 2 for its status and dates, and DESTA only for listing it

#### Scenario: No official source

- **WHEN** DESTA lists `Armenia Belarus` of 2000 and no official source found gives its dates
- **THEN** no record is added, and the match report lists the treaty as held

### Requirement: DTA identifiers

A trade agreement record MAY set `dta_id`, the agreement id (`WB ID`) of the World Bank Deep Trade Agreements database (DTA), as an integer of at least 1. The build SHALL export it as a nullable `int64` column `dta_id` of `trade_agreements`. `dta_id` SHALL be a catalogue identifier like `wto_rta_id`, `aric_id` and `gptad_id`: a value SHALL appear on at most one record, and the validator SHALL report a repeated value as `DUPLICATE_IDENTIFIER`. A DTA row for an accession or an EC/EU enlargement SHALL map to no record. The registry SHALL NOT store the DTA content data (policy-area coverage, legal enforceability, provision coding).

#### Scenario: DTA id exported

- **WHEN** the record `AANZFTA` sets `dta_id: 183`
- **THEN** `trade_agreements` has `dta_id = 183` for `AANZFTA`

#### Scenario: Repeated DTA id

- **WHEN** two records set `dta_id: 183`
- **THEN** the validator reports `DUPLICATE_IDENTIFIER` on the second record

#### Scenario: Agreement with a placeholder RTA ID

- **WHEN** DTA lists RCEP with `WB ID` 395 and RTA ID `999A1`
- **THEN** the record `RCEP` sets `dta_id: 395`, and its `wto_rta_id` is unchanged

#### Scenario: Accession row

- **WHEN** DTA lists `Eurasian Economic Union (EAEU) - Accession of Armenia` with `Accession?` set to `Yes`
- **THEN** no record takes its `WB ID`

### Requirement: EDIT walk

A registry record that matches an EDIT (Electronic Database of Investment Treaties) document SHALL keep its dates, status and verification level. It MAY gain a `treaty_text` link to the EDIT document page when EDIT has the text, and SHALL note in `notes` each date of signature, entry into force or termination where EDIT differs, citing EDIT in `provenance`. A treaty that only EDIT lists MAY be added at `verification: catalogue` with EDIT cited for every field only when EDIT gives its date of entry into force; its status SHALL be `terminated` with `ended` when EDIT gives a termination date, else `in_force`. A treaty that EDIT lists apart from an agreement that one record already covers (an investment agreement under a framework agreement, a protocol of a bloc) SHALL NOT get its own record.

#### Scenario: Record keeps UNCTAD's date

- **WHEN** UNCTAD gives 2013-06-15 and EDIT gives 2016-06-15 as the entry into force of the BLEU–Côte d'Ivoire BIT
- **THEN** `BLEUCI-BIT` keeps `in_force: '2013-06-15'`, gains a `treaty_text` link to its EDIT page, and its notes give EDIT's date

#### Scenario: EDIT-only treaty with an entry into force

- **WHEN** EDIT lists the Singapore–Taiwan BIT of 1990 with signature and entry into force on 1990-04-09, and the registry has no record of the pair
- **THEN** `SGTW-BIT` is added as `in_force` at `verification: catalogue`, citing EDIT

#### Scenario: EDIT-only treaty without an entry into force

- **WHEN** EDIT lists the Bahrain–Switzerland BIT of 2026 with no date of entry into force
- **THEN** no record is added, and the match report lists the treaty as held

#### Scenario: Investment agreement under a framework

- **WHEN** EDIT lists the ASEAN–China Investment Agreement of 2009
- **THEN** no record is added, because `ACFTA` covers the agreements under the framework agreement

### Requirement: EDIT identifiers

A trade agreement record MAY set `edit_uuid`, the uuid of its EDIT document, as a lower-case uuid string. The build SHALL export it as a nullable string column `edit_uuid` of `trade_agreements`. One `edit_uuid` MAY be set on several records only when they have the same date of signature (a treaty of a former federation that the registry records once per successor state); otherwise the validator SHALL warn.

#### Scenario: EDIT uuid exported

- **WHEN** the record `SGTW-BIT` sets `edit_uuid: fb0f5613-9129-452c-960e-0eea7fa95df0`
- **THEN** `trade_agreements` has that `edit_uuid` for `SGTW-BIT`

#### Scenario: Successor-state records

- **WHEN** `CZDE-BIT` and `DESK-BIT`, both signed on 1990-10-02, set the uuid of EDIT's Czech and Slovak Republic – Germany BIT
- **THEN** the validator reports nothing

#### Scenario: Same uuid on unrelated records

- **WHEN** two records with different dates of signature set the same `edit_uuid`
- **THEN** the validator warns on the second record

### Requirement: Trade relations agreement type

`agreement_type` SHALL also accept `trade_relations`, for a bilateral agreement or treaty that grants most-favoured-nation or normal trade relations treatment without preferential tariff commitments. A `trade_relations` record SHALL follow every other registry rule (parties, dates by status, verification, provenance).

#### Scenario: Trade relations record

- **WHEN** a record `AMUS-TRA` has `agreement_type: trade_relations`, `status: in_force`, `signed`, `in_force`, two country parties and provenance citing Treaties in Force
- **THEN** validation passes

#### Scenario: Unknown type rejected

- **WHEN** a record declares `agreement_type: mfn`
- **THEN** JSON Schema validation rejects the record

### Requirement: Instrument suffix for trade relations records

A new `trade_relations` record between two parties SHALL use the sorted alpha-2 pair followed by `-TRA`, or by the year of signature for an older treaty of commerce (`-1881`), so that the bare pair id stays available for a trade agreement between the same parties.

#### Scenario: Trade relations id

- **WHEN** a contributor adds the 1992 Armenia–United States agreement on trade relations
- **THEN** its id is `AMUS-TRA`, not `AMUS`

### Requirement: Provisional application

A trade agreement record and each of its parties MAY have `provisional_application`, the date from which at least two parties, or that party, applied the agreement provisionally. `in_force` SHALL mean the definitive entry into force. A record whose agreement applies only provisionally SHALL keep `status: in_force` and MAY leave out `in_force`. After a linked record reads its intblock, a record with `status` `in_force`, `terminated` or `superseded` SHALL have `in_force` or `provisional_application`. A `proposed`, `negotiating`, `signed` or `abandoned` record SHALL NOT have `provisional_application`. `ended` SHALL NOT be earlier than `provisional_application`. A linked record that sets `provisional_application` SHALL take `in_force` only from itself. The `trade_agreements`, `trade_agreement_parties` and `country_trade_agreements` exports SHALL carry a nullable `provisional_application` column, and `trade_agreement_parties.joined` SHALL be the earlier of the party's provisional application and entry into force, else its signature.

#### Scenario: Applied provisionally only

- **WHEN** a record has `status: in_force`, `provisional_application: '2021-01-01'` and no `in_force`
- **THEN** validation passes and the exported row has an empty `in_force` and `provisional_application = '2021-01-01'`

#### Scenario: Provisional date on a signed agreement

- **WHEN** a record has `status: signed` and `provisional_application: '2024-01-01'`
- **THEN** the validator reports a `TRADE_AGREEMENT_STATUS_DATE` error

#### Scenario: Party applied before entry into force

- **WHEN** a party has `provisional_application: '2021-12-01'` and `in_force: '2022-09-01'`
- **THEN** its `trade_agreement_parties` row has `joined = '2021-12-01'`

#### Scenario: Linked record applied provisionally

- **WHEN** a record linked to an intblock whose `active_period.start` is `2021-01-01` sets `provisional_application: '2021-01-01'` and no `in_force`
- **THEN** the exported `in_force` is empty

### Requirement: UN Treaty Series registration number

A trade agreement record MAY set `unts_registration`, the registration number of the treaty in the United Nations Treaty Series (`I-<number>` for registered treaties, `II-<number>` for treaties filed and recorded). The `trade_agreements` export SHALL carry it as a nullable string column. Two records SHALL NOT share a registration number.

#### Scenario: Registration number exported

- **WHEN** a record sets `unts_registration: I-7494`
- **THEN** its `trade_agreements` row has `unts_registration = 'I-7494'`

#### Scenario: Malformed registration number

- **WHEN** a record sets `unts_registration: 7494`
- **THEN** JSON Schema validation rejects the record

### Requirement: Trade relations walk status policy

`trade_relations` records from the world walk SHALL take their status from a party government's treaty database (`verification: official`) when one lists the agreement. A record found only in the UN Treaty Series SHALL be written, at `verification: catalogue`, only when it was concluded in 2000 or later and neither party is a current member state of the European Union (whose member states' own trade agreements gave way to the common commercial policy); its status SHALL be `in_force` when the UNTS gives an entry-into-force date and `signed` otherwise, with a note that the UNTS records no termination. Older UNTS-only agreements SHALL be listed in the import report as candidates, not written.

#### Scenario: Agreement confirmed by a national database

- **WHEN** the Swiss classified compilation lists a 2011 trade and economic cooperation agreement with Tajikistan as in force, and the UNTS registers it
- **THEN** the record is `official`, `in_force`, and carries the UNTS registration number

#### Scenario: Old UNTS-only agreement

- **WHEN** the UNTS registers a 1958 trade agreement that no national database lists
- **THEN** no record is written and the import report lists it as a candidate

### Requirement: UNCTAD IIA Navigator walk

The walk of the UNCTAD IIA Navigator SHALL import every BIT row whose two parties resolve to a country or intblock record as an `investment` record at `verification: catalogue`, unless it maps to an existing investment record. A row maps to an existing record with the same two parties and the same signature date or year, or with the same signature date and a party list that contains both parties (a treaty UNCTAD splits by successor state). A mapped record gains `unctad_iia_id`, keeps its own dates and status, and notes the UNCTAD values that differ. Status SHALL map as `In force` → `in_force`, `Signed (not in force)` → `signed`, and `Terminated` → `terminated` with the termination date as `ended`, or `abandoned` with a note when the Navigator gives no date of entry into force.

#### Scenario: Official record keeps its dates

- **WHEN** the Navigator gives 1999-12-11 as the entry into force of the Georgia–United States BIT and trade.gov gives 1997-08-17
- **THEN** `GEUS-BIT` keeps `in_force: '1997-08-17'`, gains `unctad_iia_id`, and its notes give the UNCTAD date

#### Scenario: Treaty split by successor state

- **WHEN** the Navigator lists the 1990 Canada–Czechoslovakia BIT as a Czech and a Slovak row, and the registry has `CACZSK-BIT` with parties CA, CZ and SK signed on the same date
- **THEN** the first row maps to `CACZSK-BIT`, the second is reported, and no new record is written

#### Scenario: Terminated without entry into force

- **WHEN** the Navigator lists a treaty as terminated and gives no date of entry into force
- **THEN** the record is `abandoned` with a note giving the termination date

### Requirement: GPTAD identifiers

A trade agreement record MAY set `gptad_id`, the agreement id of the World Bank Global Preferential Trade Agreements Database (GPTAD), as an integer of at least 1. The build SHALL export it as a nullable `int64` column `gptad_id` of `trade_agreements`. Each catalogue identifier (`wto_rta_id`, `aric_id`, `gptad_id`) SHALL appear on at most one record, and the validator SHALL report a repeated value as `DUPLICATE_IDENTIFIER`. A GPTAD agreement that duplicates another GPTAD agreement for the same instrument SHALL map to no record.

#### Scenario: GPTAD id exported

- **WHEN** the record `AFIN` sets `gptad_id: 459`
- **THEN** `trade_agreements` has `gptad_id = 459` for `AFIN`

#### Scenario: Repeated catalogue identifier

- **WHEN** two records set `gptad_id: 459`
- **THEN** the validator reports `DUPLICATE_IDENTIFIER` on the second record

### Requirement: Treaty text links

`links[].type` SHALL accept `treaty_text`: a URL of the full text of the agreement, published by a depositary, a party government or a catalogue (such as a GPTAD PDF). The registry SHALL store the URL and SHALL NOT store the text.

#### Scenario: GPTAD text link

- **WHEN** a record lists `{url: 'https://wits.worldbank.org/GPTAD/PDF/archive/Afghanistan-India.pdf', type: treaty_text}`
- **THEN** the record validates and the exported `links` hold that entry

### Requirement: Trade agreement instruments

A trade agreement record MAY have an `instruments` list of the instruments that amend or add to the agreement among its parties. Each item SHALL have:

- `id`: matching `^[a-z0-9][a-z0-9-]*$` and unique within the record;
- `kind`: one of `amending_protocol`, `supplementary_agreement`, `early_harvest`, `joint_committee_decision`, `exchange_of_letters` or `other`;
- `name`;
- `status`: one of `negotiating`, `signed`, `in_force`, `terminated` or `abandoned`;
- a non-empty `provenance` list with the same shape as record provenance.

An item MAY have `other_names`, `signed`, `in_force`, `ended`, `coverage` (a subset of `goods`, `services` and `investment`) and `notes`, and SHALL NOT have other properties.

The date rules for items are the same as for records:

- a `signed` item SHALL have `signed`;
- an `in_force` or `terminated` item SHALL have `in_force`;
- a `terminated` item SHALL have `ended`;
- a `negotiating`, `signed` or `abandoned` item SHALL NOT have `in_force`;
- `ended` SHALL NOT be earlier than `signed` or `in_force`.

Instrument ids SHALL NOT change once published.

#### Scenario: Upgrade protocol in force

- **WHEN** the record `CNSG` has an instrument `upgrade-2018` with `kind: amending_protocol`, `status: in_force`, `signed: '2018-11-12'`, `in_force: '2019-10-16'` and provenance
- **THEN** validation passes

#### Scenario: Unknown instrument kind

- **WHEN** an instrument declares `kind: upgrade`
- **THEN** JSON Schema validation rejects the record

#### Scenario: Instrument in force without a date

- **WHEN** an instrument has `status: in_force` and no `in_force` date
- **THEN** the validator reports `TRADE_AGREEMENT_INSTRUMENT_DATE`

#### Scenario: Duplicate instrument id

- **WHEN** two instruments of the record `CNMO` have `id: supplement-10`
- **THEN** the validator reports `DUPLICATE_TRADE_AGREEMENT_INSTRUMENT`

#### Scenario: Numeric field on an instrument

- **WHEN** an instrument adds `tariff_lines_liberalized: 8000`
- **THEN** JSON Schema validation rejects the record

### Requirement: Instrument or separate record

An instrument that amends or adds to an agreement among its parties SHALL be an item of that agreement's record, not a separate record. This includes an instrument that enters into force for some parties first.

Other instruments SHALL be recorded differently:

- An agreement that replaces another SHALL be a separate record with `supersedes`.
- An agreement concluded under an umbrella treaty with its own parties SHALL be a separate record.
- The accession of a new party SHALL be recorded as party data (`parties[].in_force`, or the linked intblock's `includes[].joined`), not as an instrument.

An early harvest arrangement under an agreement that has a record SHALL be an instrument with `kind: early_harvest`. A record whose only signed instrument so far is an early harvest arrangement MAY describe that arrangement itself. When the full agreement is signed, the record SHALL take the agreement's name and dates, the arrangement SHALL become an instrument, and the record id SHALL NOT change.

#### Scenario: Early harvest before the agreement

- **WHEN** China and Nicaragua sign an early harvest arrangement in 2022 and the full FTA in 2023
- **THEN** the record `CNNI` describes the FTA and lists the arrangement as an instrument with `kind: early_harvest`, `signed: '2022-07-12'` and `in_force: '2023-05-01'`

#### Scenario: Replacing agreement

- **WHEN** a modernized agreement replaces the original one between the same parties
- **THEN** it is a separate record with `supersedes` naming the original record, and not an instrument of it

#### Scenario: Partial-scope agreement under an umbrella treaty

- **WHEN** the WTO lists a LAIA partial-scope agreement between Argentina and Uruguay as a change to the LAIA treaty
- **THEN** it is not imported as an instrument of the `ALADI` record

### Requirement: Agreement fields independent of instruments

A record's `status`, `signed`, `in_force` and `ended` SHALL describe the agreement itself. An instrument SHALL NOT change them.

The quality report SHALL list an instrument, other than an early harvest arrangement, whose `signed` date is earlier than its record's `signed` date as `TRADE_AGREEMENT_INSTRUMENT_BEFORE_AGREEMENT`, and the validator SHALL NOT fail on it.

#### Scenario: Upgrade in force

- **WHEN** the Optimization Protocol of `CNPE` enters into force on 2026-11-01
- **THEN** the record keeps `in_force: '2010-03-01'`, and the instrument has `in_force: '2026-11-01'`

#### Scenario: Instrument dated before a linked record's signature

- **WHEN** the record `ACFTA` reads `signed: '2004-11-29'` from its intblock and lists an instrument signed in 2002
- **THEN** the quality report lists `TRADE_AGREEMENT_INSTRUMENT_BEFORE_AGREEMENT`, and the validator does not fail

### Requirement: Trade agreement instruments export

The build SHALL export a `trade_agreement_instruments` table with one row per record and instrument. Its primary key SHALL be `agreement_id` and `instrument_id`, and `agreement_id` SHALL be a foreign key to `trade_agreements.id`. Its columns SHALL be:

- `agreement_id` and `instrument_id`;
- `kind`, `name`, `status`, `signed`, `in_force`, `ended`;
- `coverage`, `other_names`, `notes` and `provenance`.

The table SHALL be exported as Parquet, JSONL and a DuckDB table, and listed in `contract.json` and `datapackage.json`. `kind`, `status` and `coverage` SHALL be open enums. Adding the table SHALL be released as a MINOR change.

#### Scenario: Instruments of an agreement

- **WHEN** a consumer selects from `trade_agreement_instruments` where `agreement_id = 'CNSG'`, ordered by `signed`
- **THEN** the result lists the 2018 Upgrade Protocol and the 2023 further upgrading protocol

#### Scenario: Record without instruments

- **WHEN** a record has no `instruments` list
- **THEN** `trade_agreement_instruments` has no rows for it, and its `trade_agreements` row is unchanged

