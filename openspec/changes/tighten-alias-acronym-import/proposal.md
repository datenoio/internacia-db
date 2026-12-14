# Change: Tighten Wikidata alias import for intblock acronyms

## Why

The acronym cleanup (datenoio/internacia-db#299) removed names, Traditional Chinese forms and wrong-language entries from intblock `acronyms` by hand. The monthly `enrichment-check.yml` run calls `enrich_intblocks.py enrich`, and its alias path would add many of them back. Measured on 2026-12-14 against the data and acronym test of #299, with Wikidata fetched the same day, the alias path would add 761 acronyms. 7 of them re-add entries that #299 removed:

- `D8`: `D-8经济合作组织`, `D-8經濟合作組織`, `D-8經濟合作發展組織`
- `G8`: `G8工业国集团`
- `G7`: `G7成员国峰会`
- `NINEEYES`: `UKUSA協定`
- `NATO`: `{lang: ru, value: OTAN}`

The additions-only enrichment pull request can auto-merge under `split-enrichment-by-source`, so these entries would come back without review.

There are two causes.

- **The `zh` alias list mixes scripts.** Alias import reads the Wikidata `zh` aliases, which hold Simplified, Traditional and Japanese forms (北約, 北約組織, UKUSA協定). `normalize-intblock-chinese-names` stopped using the `zh` label for `other_names`, but acronyms still come from the `zh` aliases: 157 of the 761 additions. Strings that mix Chinese characters with Latin capitals (`G8工业国集团`) also pass the acronym test, because they do not change when upper-cased.
- **Foreign acronyms are filed among the aliases of the wrong language.** NATO's `ru` aliases include `OTAN` and `NATO`. Its short name (P1813) statements give `OTAN` under `fr`, `es`, `ca` and `pt`, and `NATO` under `en`, `nb`, `nn` and `it`. Each P1813 statement has its own language, so the short names show that neither value is Russian. `add-p1813-acronym-enrichment` adds those values under their own languages, but alias import still files them under `ru`.

## What Changes

- **Short names as evidence against an alias.** Alias import skips an alias value under language L when the item's short name statements (deprecated ones excluded) give that value, and give it only under languages other than L. Languages are compared by their primary subtag: `en-gb` counts as `en`, and `zh-hant` counts as `zh`. The rule does not apply to a value that has no short name statement. It also does not apply when one of the value's short names is in `mul`, `und`, `zxx` or `mis`, because those codes name no single language.
- **`zh` acronyms only from Simplified aliases.** Alias import reads `zh` acronyms from the Wikidata `zh-hans` and `zh-cn` alias lists, and never from the `zh` alias list. This matches the Simplified rule for `other_names` and for short names.
- **No acronyms that mix CJK characters and Latin capitals.** A value that contains both Chinese, Japanese or Korean characters and Latin capital letters is not an acronym (`G8工业国集团`, `UKUSA協定`, `BBNJ协定`). This is part of the acronym test, so it applies to aliases and short names alike.
- **Short names unchanged.** Short names are read as `add-p1813-acronym-enrichment` describes. Enrichment still never removes an entry.

## Alternatives considered

- **Take an alias only when a short name confirms it.** Rejected: most items have no short name statement for most of their aliases, and the rule would drop real acronyms that Wikidata files correctly.
- **Apply the short-name rule only to non-Latin values.** Rejected: the misfiled values are Latin (`OTAN` and `NATO` under `ru`, `PNUD` under `en`, `CEPAL` under `de`). The rule also skips Latin acronyms that other languages borrow when the short names list them only under `en` (`UNHCR` under `de`, `es`, `pt` and `ru`). In the measurement, every one of those values stays in its record under another language, so entity linking by value loses nothing.
- **Convert the `zh` or `zh-hant` aliases to Simplified with OpenCC.** Rejected: character conversion does not show which word a mainland source uses (see the Chinese names section of `docs/enrichment.md`).
- **Remove existing entries that break the new rules.** Rejected: enrichment only adds. #299 cleaned the existing data, and its report-only `acronym form` rule flags what remains.

## Impact

- Affected specs: `intblocks-data-quality` (modified: "Multilingual alias enrichment"). The delta carries the text of `add-acronym-form-advisory`, `normalize-intblock-chinese-names` and `add-p1813-acronym-enrichment`, which modify the same requirement. Archive this change after those three. A delta archived later would replace the requirement with a text that lacks these rules.
- Affected code: `scripts/enrich_intblocks.py` (`is_acronym`, `enrich_acronyms` and helpers). Tests: `tests/test_enrich_intblocks.py`, with fixture entities and no network calls.
- Affected docs: `docs/enrichment.md` and a changelog fragment.
- Exports and schemas: unchanged.
- Data: this change does not edit records. Measured on 2026-12-14 with the same snapshot and baseline as above (the data and acronym test of #299, Wikidata fetched the same day), the alias path would add 463 acronyms instead of 761:
  - `zh`: 29 instead of 157. Of the 157 additions from the mixed `zh` list, 140 are not in the `zh-hans` or `zh-cn` lists, including five of the six Chinese re-adds listed above. 6 are in the Simplified lists but fail a new rule: `G7成员国峰会` fails the CJK test, and `UNCLOS`, `EAC`, `UNFCCC`, `RCEP` and `WFP` fail the short-name rule (their short names are in `en` only). The other 11 remain. 18 additions come only from the Simplified lists. 3 more Simplified aliases fail the CJK test: `BBNJ协定`, and `UKUSA协定` on both `NINEEYES` and `UKUSAAGREEMENT`.
  - Other languages: 434 instead of 604. The short-name rule skips 170 additions, `NATO`'s `ru` `OTAN` among them.
  - Each of the 175 values that the short-name rule skips stays in its record. It is already there under another language, or the short name path adds it under its own language.
  - Short names: 515 additions, as `add-p1813-acronym-enrichment` measured. None fails the new CJK test.
  - In total, the next enrichment run would add 978 acronyms to 353 records, instead of 1,276 to 423.
