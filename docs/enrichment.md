# Country data enrichment

Externally sourced country fields (`population`, `area`, `gini`, `timezones`, `native_names`, World Bank classifications) are populated by `scripts/enrich_countries.py` and validated on every PR.

## Refresh cadence

| Field group | Source | Suggested refresh |
|---|---|---|
| `population`, `area`, `gini` | World Bank API | Annually (after WB spring update) |
| `timezones` | IANA `zone1970.tab` | When tzdata bundle is updated in `scripts/data/` |
| `native_names`, `wikidata_id` | Wikidata | Annually or when labels change |
| `region`, `adminregion`, `incomeLevel`, `lendingType` | World Bank API (`/v2/country`); M49 inference for entities the Bank does not classify | Monthly `enrich`; at the latest after the Bank's 1 July reclassification |

**Provenance staleness threshold:** 12 months (`provenance.max_age_months` in `data/schemas/countries_completeness.yaml`). Validation warns when `retrieved_at` is older than this.

**Intblock `last_verified` SLA:** 12 months (`quality.last_verified_max_age_months` in `data/schemas/intblocks_completeness.yaml`), and 6 months for the tier-1 organizations in `data/watch/rosters.yaml` (`last_verified_tier1_max_age_months`). Validation warns (`STALE_LAST_VERIFIED`) when `last_verified` is older. Stamp `last_verified` whenever you check a roster against an official source. A new or changed intblock without `last_verified` is a validation **error** (changes limited to Wikidata metadata or `scope_category` are exempt; see [CONTRIBUTING.md](../CONTRIBUTING.md)); on records the change does not touch, a missing `last_verified` is only counted in the KPI.

Catalogues already searched for missing intblocks, and the roster authorities used
to compile membership, are listed in [intblock-sources.md](intblock-sources.md).
How to search those catalogues and improve existing country / intblock records:
[discovery.md](discovery.md).

**Provenance depth threshold:** at least four field-level entries per record (`provenance.min_count` in `data/schemas/countries_completeness.yaml` and `data/schemas/intblocks_completeness.yaml`). Validation warns via `INSUFFICIENT_PROVENANCE` when below the minimum.

## Maintainer workflow

### 1. Check current state (no network)

```bash
python scripts/enrich_countries.py check
python scripts/validate_countries.py
```

`check` reports stale provenance entries and fields still missing enrichment targets.

### 2. Refresh from sources

```bash
# Full enrichment (World Bank + Wikidata + timezones)
python scripts/enrich_countries.py enrich

# World Bank classifications only, plus the wbgroup rosters derived from them
python scripts/enrich_countries.py refresh-classifications

# Targeted backfills (no Wikidata fetch)
python scripts/enrich_countries.py backfill-classifications
python scripts/enrich_countries.py backfill-gini

# Preserve existing provenance; unknown historical retrieval dates are not invented
python scripts/enrich_countries.py backfill-provenance

# Rebuild native_names only (Wikidata official name P1448, label, native label P1705)
python scripts/enrich_countries.py refresh-native-names
```

`native_names` keys are the record's own `languages[]`, mapped through
`data/vocabs/language_codes.yaml` (ISO 639-3 code → map key and the Wikidata label codes to
try). `official` is the current P1448 statement in that language (preferred rank first);
`common` is the Wikidata label, or a P1705 value when the label repeats `official`. Aliases
are never used. Chinese follows the entity's script (Simplified for CN and SG, Traditional for
TW, HK and MO). `enrich` refreshes the field on every run. A new code in `languages[]` needs a
vocabulary entry first (`tests/test_native_names.py` checks coverage).

`other_names` holds one common name per UN official language (`ar`, `zh`, `en`, `fr`, `ru`,
`es`) and is edited by hand. The `zh` entry is always Simplified Chinese: the Wikidata
`zh-hans` label, or `zh-cn` when there is no `zh-hans` label, never the Wikidata `zh` label,
which mixes scripts and Taiwan transliterations. It uses the same register as the `en` entry:
`KR`, `KP` and `TW` (South Korea, North Korea, Taiwan) take the Wikidata short name (P1813) in
Simplified characters (韩国, 朝鲜, 台湾) instead of the formal label. `tests/test_country_chinese_names.py` uses
OpenCC (`t2s`, a dev-only dependency) to reject Traditional characters and any Chinese id other
than `zh`.

Use `--code XX` on `enrich` for a single country. Use `--dry-run` to preview YAML diffs.

`refresh-classifications` (and `enrich`) copy the Bank's ids and labels verbatim for every
economy it classifies, with provenance source `World Bank` and the economy's API URL. Entities
the Bank does not classify keep their inferred values, recoded to current ids (`OEC`/`NOC` →
`HIC`, `NC` → `LNX`); a high-income entity has no `adminregion`. The run then rebuilds the
`wbgroup` rosters (`EAS` … `SSF`, `ECA`/`LAC`/`MNA`/`SSA`, `HIC`/`UMC`/`LMC`/`LIC`, `MIC`,
`LMY`) from the refreshed fields; the `World Bank group rosters` validation rule warns when a
roster and the country fields disagree. A single-country `enrich --code` run does not touch
the rosters.
Usable World Bank responses refresh existing World Bank observations without
regressing their observation year. Other curated sources remain unchanged unless
`--force` is used. Failed, unused, and unchanged observations retain their retrieval
dates. New Wikidata fallback values omit unknown years; they never write zero.
Sources are schema/date-validated before atomic replacement. Metadata enrichment
on intblocks does not advance `last_verified`, which denotes roster verification.

### 3. Validate and build

```bash
python scripts/validate_countries.py --report completeness-report.json
pytest tests/
python scripts/builder.py build
```

### 4. Review diffs

- Confirm `year` values are positive integers (never `year: 0` for World Bank indicators).
- Confirm each updated field has a matching `provenance` entry with today's `retrieved_at`.
- Expect `gini` to remain null for 86 records in the current snapshot; missing
  observations are expected for many territories and other uncovered entities.

## Gini completeness ratcheting

Current coverage: ~170/256 records with `gini` (~33.6% null). `countries_completeness.yaml` sets `gini.max_null_rate: 0.40` in **warn** mode. When coverage improves materially, lower `max_null_rate` and optionally switch `mode` to `error` in a documented release.

## Out of scope

Socioeconomic profile fields (HDI, GDP per capita, government type, internet penetration) are **not** part of this dataset. See `openspec/AGENTS.md` — countries are reference data only.

## Automation

`.github/workflows/enrichment-check.yml` runs monthly (and on `workflow_dispatch`):

1. Freshness `check` and validation report.
2. `enrich_countries.py enrich` and `enrich_intblocks.py enrich`.
3. `scripts/enrichment_split.py snapshot` records the changed records and splits them by source,
   following [`data/schemas/enrichment_sources.yaml`](../data/schemas/enrichment_sources.yaml):

   | Source | Fields |
   |---|---|
   | `wb-indicators` | `population`, `area`, `gini` |
   | `wb-classifications` | `region`, `adminregion`, `incomeLevel`, `lendingType` (always reviewed) |
   | `wikidata-countries` | `wikidata_id`, `native_names`, `common_names` |
   | `iana-timezones` | `timezones`, `timezone_status` |
   | `intblock-metadata` | intblock `description`, `other_names`, `acronyms`, `founded`, `headquarters`, `wikidata_id` |
   | `other` | anything else (always reviewed) |

   Provenance entries go with their field. The report and the snapshot are uploaded as the
   `enrichment-check-report` artifact.
4. For each source with changes, a job applies only that source's changes to `main`, validates,
   rebuilds and runs the quality gate, then opens or refreshes a PR on `enrichment/<source>`.

**Auto-merge.** A PR merges by itself once CI passes when every change fills an empty value, only
adds list items or mapping keys, or stays within the field's threshold (population ±10%, area
±2%, Gini ±5 points), and the source is not always reviewed. Otherwise it is labelled
`needs-review` and assigned to the reviewer in the `ENRICHMENT_REVIEWER` repository variable.
Enrichment never changes ids, `includes` or enum values: those fields belong to no source, so
such a change would land in the reviewed `other` PR.

Metadata-only intblock changes (the `intblock-metadata` fields, `scope_category`, and their
provenance) do not need `last_verified`, which attests the roster; the validator's changed-record
rule skips them.

**Requirements:** the internacia-bot GitHub App secrets (`INTERNACIA_BOT_CLIENT_ID`,
`INTERNACIA_BOT_PRIVATE_KEY`), "Allow auto-merge", and branch protection on `main` requiring the
validation checks. The workflow never pushes to `main`.

Crosswalk seeding: `scripts/seed_country_crosswalks.py` (`--check` by default). The one-off
`scope_category` backfill is in `scripts/oneoff/label_scope_category.py`.

## Intblock Wikidata completeness

Every intblock must have `wikidata_id` **or** appear in
[`data/schemas/wikidata_exclusions.yaml`](../data/schemas/wikidata_exclusions.yaml).

Exclusion entries require: `id`, `reason`, `verified_at`, `source`.

**Criteria for exclusion:** no Wikidata item exists after search; regional
sub-bodies without distinct Q-ids; ephemeral enumerations; pending enrichment
backfill after a documented audit.

**Review cadence:** re-run `python scripts/enrich_intblocks.py enrich` (or the
monthly enrichment workflow) and remove ids from the exclusion list when a
Q-id is found. Validation fails (`MISSING_WIKIDATA_ID`) for records missing both.

## Intblock Chinese names

Intblock `other_names` entries in Chinese use `id: zh` and are Simplified Chinese, as for
countries. `enrich_intblocks.py` fills a missing `zh` entry from the Wikidata `zh-hans` label, or
`zh-cn` when there is no `zh-hans` label. It never uses the Wikidata `zh` label, which mixes
scripts and Taiwan vocabulary. A name added by hand comes from the same labels or a `zh-hans`/`zh-cn`
alias, else from the zh.wikipedia article title in the `zh-cn` variant, else from a mainland or UN
source. Character conversion alone is no source for a name with Taiwan vocabulary (威瑪三角 is
魏玛三角 in mainland sources, not 威玛三角). A record may hold several `zh` names, but no `zh-hant`,
`zh-hans` or other Chinese id. `tests/test_intblock_chinese_names.py` uses OpenCC (`t2s`, a dev-only
dependency) to reject Traditional characters, other Chinese ids and repeated names.

## Intblock acronyms

`enrich_intblocks.py` adds acronyms from two Wikidata sources. Aliases in the UN languages and
`de` and `pt` count when they pass the acronym test (`is_acronym`: short, no space, unchanged by
upper-casing, and not Chinese, Japanese or Korean text with Latin capitals such as `G8工业国集团`).
`zh` aliases come from the `zh-hans` and `zh-cn` alias lists only; the `zh` list mixes Simplified,
Traditional and Japanese forms. An alias is skipped under a language when the item's short names
give the same value only under other languages: NATO's `ru` aliases include `OTAN` and `NATO`, but
its short names give `OTAN` in `fr`, `es`, `ca` and `pt` and `NATO` in `en`, `nb`, `nn` and `it`. A
value with no short name, or with one in `mul`, is not affected. The short name (P1813) statements of the item count in any language, because each
value carries its own language (`IMF`: `XVF` in `tt`, `ММФ` in `sr-cyrl`, `IMA` in `de`). A short
name must pass the same test and goes under the statement's language with script and region
subtags dropped (`sr-cyrl` and `sr-latn` to `sr`, `uz-latn` to `uz`). `zh-hans` and `zh-cn` become
`zh`; `zh`, `zh-hant` and the other Chinese variants are skipped, as are `mul`, `und`, `zxx` and
`mis` and deprecated statements. An acronym already in the record under the same language is not
added again. The `enrich` command fetches entity claims for this; Wikidata answers HTTP 429 when
it rate-limits, and the enricher then waits (the `Retry-After` value, else 5 s doubling, at most
120 s) and retries up to five times.
