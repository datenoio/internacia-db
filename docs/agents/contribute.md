# Agent guide: contributing Internacia data

Platform-neutral workflow for editing country, intblock and trade agreement YAML safely.
Works with Cursor, Claude Code, Copilot, Codex, and any coding agent in this repository.

## Before editing

1. Read [CONTRIBUTING.md](../../CONTRIBUTING.md) and [country-code-policy.md](../country-code-policy.md).
2. For **consumers** querying exported data, use [ai-consumers.md](../ai-consumers.md) — do not parse YAML unless authoring.
3. **Scope guardrail:** countries are reference data only. Do **not** add HDI, GDP, government type, internet penetration, or similar socioeconomic profile fields.

## Source layout

| Path | Rule |
|------|------|
| `data/countries/{CODE}.yaml` | One file per entity; filename = ISO alpha-2 `code` |
| `data/intblocks/{category}/{ID}.yaml` | Filename must match `id`; directory = first `blocktype` value; `id` unique globally |
| `data/blocktypes/blocktypes.yaml` | Taxonomy; every intblock `blocktype` value must exist here. Read each key's `description` before choosing a directory |
| `data/trade_agreements/{ID}.yaml` | Trade agreements registry; filename must match `id`; ids share one namespace with intblock ids and aliases. Rules: [CONTRIBUTING.md](../../CONTRIBUTING.md#trade-agreements-registry) |
| `data/borders/border_status.yaml` | Closed or restricted land borders. Rules: [CONTRIBUTING.md](../../CONTRIBUTING.md#border-status) |
| `data/datasets/` | **Generated only** — never hand-edit |

## Countries checklist

- Required: `code`, `name`, `iso3code`, `numeric_code`, `entity_type`, `code_status`
- Non-ISO codes (`user_assigned`, `obsolete`): document in [country-code-policy.md](../country-code-policy.md); add `recognition_status` when needed
- `population` / `area` / `gini`: struct `{value, year, source, source_id}` — omit `year` in source YAML if unknown (exports use null), **never `year: 0`**; values must be plausible (no negative population, gini in 0–100, no future years)
- `borders`: ISO **alpha-3** neighbor codes (e.g. `CAN`, `MEX`); each must resolve to an existing country's `iso3code` and should be reciprocal (neighbor lists you back) — exceptions go in `borders.reciprocity_allowlist` of `countries_completeness.yaml`
- `un_member`/`independent` must not be `true` on dependent territories, SARs, or statistical areas
- `tld` is `.xx`-style lowercase; `calling_codes` are `+digits`; `timezones` must be IANA tz names; `flag_emoji` must match the code's regional-indicator pair; `landlocked: true` requires non-empty `borders`
- `capital_city` coordinates must be plausible: the analyzer flags capitals beyond an area-scaled distance from `centroid` (`CAPITAL_FAR_FROM_CENTROID`) — a flag usually means swapped lat/lng; legit outliers go in `geography.capital_distance.allowlist`
- `subregion` must belong to one of the record's `continents`; transcontinental exceptions go in `region_hierarchy.allowlist` of `countries_completeness.yaml`
- Add `provenance` when setting or updating enriched fields (aim for at least four entries per record — see `provenance.min_count` in completeness schemas; validation warns via `INSUFFICIENT_PROVENANCE`)
- Refresh via `python scripts/enrich_countries.py` (see [enrichment.md](../enrichment.md))

## Intblocks checklist

- Required: `id`, `name`, `blocktype`, `status`
- `id` is uppercase ASCII (official acronym; see [intblock-inclusion-policy.md](../intblock-inclusion-policy.md))
- `includes[].id` is **authoritative** for joins (country alpha-2); `name` is display-only
- `includes[].status` must be a key from `data/schemas/includes_status.yaml`
- Records without `includes` must set `membership_applicability: not_applicable` when membership is intentionally absent
- Completeness priorities: see `data/schemas/intblocks_completeness.yaml` (high: includes; medium: wikidata_id, non-templated description; low: languages, headquarters, regions, other_names, provenance, links). `provenance` should list at least four field-level entries (`min_count: 4`; warns via `INSUFFICIENT_PROVENANCE`).
- Dissolved orgs: `status: historical` + `dissolved` date; do not invent membership. every date (`founded`, `dissolved`, `active_period`, `includes[].joined`/`left`, trade agreement dates) must be a real calendar date at the precision the source gives (`YYYY`, `YYYY-MM`, `YYYY-MM-DD`) — **never `YYYY-00-00` or `1990s`**; a founding known only to a decade is the interval `founded: 1990/1999` (only `founded` accepts it); `dissolved` must not precede `founded` (`PARTIAL_DATE_FORMAT` fails validation)
- `predecessor`/`successor`/`suborganizations[].id` must resolve to an existing intblock `id` or alias; affiliated bodies without their own record go in `references.org_ref_allowlist` of `intblocks_completeness.yaml`
- `headquarters.country` must resolve to a `data/countries/{code}.yaml` file
- `wikidata_id` must be unique across all records; intentionally shared concept Q-ids go in `references.wikidata_duplicate_allowlist` with a reason comment
- `membership_count`, when set, should match the `includes` count (total or member-class entries)
- `includes[].joined`/`left` must be real dates, `left` not before `joined`, neither after `dissolved` (joining before `founded` is fine — ratification precedes entry into force)
- A country that left and came back keeps **one** include: `joined`, `left` and `status` describe its latest period, and each earlier period goes in `prior_periods` (oldest first, `left` required, `joined` and `note` optional). Periods must not overlap and must end before the include's `joined`, which is then required (`PRIOR_PERIOD_ORDER` fails validation). A second include for the same country fails as `DUPLICATE_INCLUDE_ENTRY`. A suspension is not a departure: keep it in `note`.
  ```yaml
  - id: ES
    type: country
    status: member
    joined: '1956-05-28'
    prior_periods:
    - joined: '1919'
      left: '1941'
      note: Withdrew in 1941.
  ```
- `founding_members` entries must resolve to country codes and appear in `includes` (use `former_member` for founders that left)
- Historical entity countries (e.g. `AN`, `SU`) must not carry active statuses in non-historical blocks — use `former_member`
- Topic keys must exist in `data/schemas/topics.yaml`; genuinely new keys are added to that catalog in the same PR
- Cite the official membership roster in `provenance` (see [discovery.md](../discovery.md) for how to search and improve records; [intblock-sources.md](../intblock-sources.md) for catalogues searched and roster authorities)
- Lineage: when `predecessor`/`successor` resolves to a record whose inverse field is empty, add the back-reference; a record listed in a parent's `suborganizations` must declare that parent in `partof`
- Shared English acronyms across same-blocktype records flag `DUPLICATE_ACRONYM`; real-world collisions go in `references.acronym_duplicate_allowlist`
- `acronyms` holds abbreviations only (`NATO`, `北约`, `НАТО`), each under the language it belongs to; full names and nicknames (`Warsaw Pact`, `北大西洋公约组织`) go in `other_names`. `analyze-quality` reports acronyms in a script their `lang` does not use (`ACRONYM_SCRIPT_MISMATCH`) or shaped like a name (`ACRONYM_LOOKS_LIKE_NAME`)
- Quote YAML boolean lookalikes: `'NO'` (Norway), `'no'` (Norwegian)
- A key may appear once per mapping: YAML keeps only the last value, so a repeated key (often two `links:` blocks after a `git merge` that reported no conflict) fails validation as `DUPLICATE_YAML_KEY`; merge the two blocks into one
- New blocktype: add to `data/blocktypes/blocktypes.yaml` first, with a `description`; a blocktype names a domain, never an entity form
- Do not use the deprecated `intorg` blocktype; set `scope_category` for entity form (see [intblock-inclusion-policy.md](../intblock-inclusion-policy.md#blocktype-semantics))
- Do not use the deprecated composite blocktypes `eccurr` and `cuscurr`; list `economic` or `customs` with `currency` instead. A currency union gets its own `currency/` record

## Validate before PR

```bash
python scripts/validate_countries.py --fail-on-warning
python scripts/validate_intblocks.py --fail-on-warning
python scripts/validate_countries.py --json   # structured output for agents; exit 0 = no errors, 1 = errors
python scripts/validate_intblocks.py --json
# --fail-on-warning: warnings fail too (exit 1), as in CI. The date-based staleness warnings
# (last_verified and provenance age) are reported but do not fail it.
python scripts/builder.py build             # regenerate every committed format
# INTERNACIA_ZSTD_LEVEL=3 python scripts/builder.py build  # nearly 2x faster; CI does this, releases use 22
python scripts/check_generated_artifacts.py
pytest tests/
ruff check internacia_builder/ scripts/ tests/
python scripts/generate_data_dictionary.py --check
python scripts/check_doc_counts.py
python scripts/check_markdown_links.py
```

Build manifests (`*.manifest.json`), `datapackage.json` and the binary and bulk exports
are build outputs that git ignores, so a data change normally leaves `data/datasets/`
clean. Commit the descriptors git still tracks there (`contract.json`, dataset card,
alias JSON, `border_status.json`) when the build changes them. A partial build does not
refresh every descriptor and cannot replace this full build. Documentation states the
intblock count rounded down to the hundred (for example, 1304 records are written
`1300+`): update it only when
`scripts/check_doc_counts.py` reports a new hundred. Update affected cookbook
expectations when adding or removing records.

CI rebuilds into `.ci-datasets`, checks the committed descriptors against it, checks
that a second build is identical, and tests that staging directory
(`.github/workflows/validate.yml`).

## Schema or breaking changes

New capabilities, schema changes, or breaking exports require an OpenSpec proposal first:

1. Read [openspec-quickstart.md](openspec-quickstart.md) or full [openspec/AGENTS.md](../../openspec/AGENTS.md)
2. Scaffold `openspec/changes/<change-id>/` with `proposal.md`, `tasks.md`, spec deltas
3. Run `openspec validate <change-id> --strict`
4. Do **not** implement until approved

For every consumer-visible change (new or retired records, roster repairs, schema or
semantic changes) add a `changelog.d/<slug>.md` fragment with Keep a Changelog subsections; do not edit `CHANGELOG.md` and do not write running totals such
as "(1304 intblocks)". See [changelog.d/README.md](../../changelog.d/README.md).

## Common fixes

| Mistake | Fix |
|---------|-----|
| Alpha-2 in `borders` | Use alpha-3 (`iso3code` of neighbor) |
| Plain number for `population` | Use struct with `value`, `source` |
| Intblock id collision | Pick a new unique `id`. To rename or merge an existing id, add an entry to `data/intblocks_aliases.yaml` in the same change (`reason`, `since`; see the file header) |
| Invalid `blocktype` | Add entry to `blocktypes.yaml`, re-validate |
| Missing provenance on enrichment | Append `{field, source, retrieved_at}` to `provenance` list |
| Missing `includes` on non-membership record | Set `membership_applicability: not_applicable` |

## Related

- [AGENTS.md](../../AGENTS.md) — root routing hub
- [AGENTS.zh.md](../../AGENTS.zh.md) — 中文路由入口
- [query.md](query.md) — querying exported data
- [discover.md](discover.md) — find missing intblocks / improve existing records
- [add-intblock-example.md](add-intblock-example.md) — worked add-a-record walkthrough
- [discovery.md](../discovery.md) — hunt patterns and improvement loops
- [intblock-sources.md](../intblock-sources.md) — catalogues searched and roster authorities
- [zh/contribute.md](zh/contribute.md) — 中文编辑指南
