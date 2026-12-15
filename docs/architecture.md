# Architecture

Internacia is a **data-as-code** pipeline: curated YAML is validated, then exported
to interchangeable artifacts. Do not hand-edit `data/datasets/`.

Current source scale (must match manifests; intblocks rounded down to the hundred):
**256** countries, **1700+** intblocks, **83** blocktypes.

```mermaid
flowchart LR
  subgraph sources [Source YAML]
    C["data/countries/*.yaml"]
    I["data/intblocks/**/*.yaml"]
    B[data/blocktypes/blocktypes.yaml]
    T["data/trade_agreements/*.yaml"]
    BS[data/borders/border_status.yaml]
    V[data/vocabs]
  end

  subgraph validate [Validation]
    VC[validate_countries]
    VI[validate_intblocks]
  end

  subgraph build [Builder]
    BL[internacia_builder.build]
  end

  subgraph exports [data/datasets]
    PQ[Parquet / DuckDB]
    JL[JSONL / JSON / CSV]
    MEM[memberships edge table]
    TA[trade agreements tables]
    META[manifests + datapackage]
  end

  C --> VC --> BL
  I --> VI --> BL
  B --> BL
  T --> VI
  BS --> VC
  V --> BL
  BL --> PQ
  BL --> JL
  BL --> MEM
  BL --> TA
  BL --> META
```

## Layers

1. **Source YAML** — one file per country, intblock or trade agreement, plus
   `data/borders/border_status.yaml`. Edit these.
2. **Validation** — JSON Schema, completeness gates, cross-dataset rules
   (`scripts/validate_*.py` → `internacia_builder.validate`).
3. **Build** — `internacia_builder.build` flattens, writes exports, embeds `_meta`.
4. **Consumers** — DuckDB/Parquet preferred; CSV/lite for spreadsheets and LLM context;
   Python SDK or self-hosted internacia-api for apps.

## Export field coverage

Nested membership is available on every consumer path:

| Path | Departure dates (`left`) |
|------|--------------------------|
| Source YAML / JSONL / JSON | `includes[].left` |
| Parquet / DuckDB `intblocks.includes` | `left` is part of the struct |
| `memberships` table / `memberships.parquet` / `memberships.csv.zst` | column `left` |

Prefer `memberships` for roster analytics (no `UNNEST`). Lite Parquet/CSV omit nested
rosters — join back to full tables on `code` / `id`.

Every release writes `migration.vX.Y.Z.json`, comparing recursive source and
export contracts with the identified previous release. `schema_hash` describes
the exported Arrow schema; source-only constraint changes can leave it unchanged.
See [versioning-policy.md](versioning-policy.md).

## Enrichment

Optional Wikidata/World Bank enrichment lives in `scripts/enrich_*.py`. Scheduled
freshness checks: `.github/workflows/enrichment-check.yml` (may open a review PR).
Country provenance and intblock `last_verified` share a **12-month** advisory SLA
([enrichment.md](enrichment.md)); tier-1 organizations (`data/watch/rosters.yaml`) have a 6-month
window. New or changed intblocks must carry `last_verified`, and roster changes must refresh it.
The never-verified and overdue counts are in `dataquality/last_verified_kpi.json`, the CI job
summary, and `scripts/last_verified_report.py`.

`scripts/country_coverage_report.py` reads the built DuckDB file and reports, per country, its
memberships, the share with a `joined` date and the agreements it is a direct party to. Its
summary is in the CI job summary; the baseline and targets are in
[data-quality-roadmap.md](data-quality-roadmap.md).

## Governance

- OpenSpec (`openspec/`) for schema and breaking export changes. After a change
  ships, archive it (`openspec archive <id> --yes`) so `openspec list` stays
  current. Completed-but-unarchived folders under `openspec/changes/` are process
  debt, not open product work.
- Quality analyzer (`builder.py analyze-quality`) and the CLI validators run the
  same rules from `internacia_builder/validate/registry.py`, which lists each rule
  once with its validator severity; add new rules there. CI fails on
  CRITICAL/IMPORTANT, and validator errors map to those priorities.
- [docs/history/improvement-plan.md](history/improvement-plan.md) and
  [docs/strategy-and-user-needs.md](strategy-and-user-needs.md) are **historical**
  planning snapshots — do not treat their gap lists as current.

## Related

- [getting-started.md](getting-started.md)
- [versioning-policy.md](versioning-policy.md)
- [enrichment.md](enrichment.md)
- [ai-consumers.md](ai-consumers.md)
- [intblock-inclusion-policy.md](intblock-inclusion-policy.md)
- [discovery.md](discovery.md)
- [intblock-sources.md](intblock-sources.md)
