# Change: Normalize Chinese country names to Simplified script

## Why

Country `other_names` hold one name per UN official language (`ar`, `zh`, `en`, `fr`, `ru`, `es`). The UN writes Chinese in Simplified characters, but the `zh` entries came from mixed sources. On 2026-12-11, OpenCC (`t2s`) found Traditional characters in 105 of the 246 `zh` names (`DE` 德國, `AL` 阿爾巴尼亞, `CG` 剛果共和國, `BY` 白俄羅斯). Another 9 Simplified-script names used Taiwan transliterations (`BI` 蒲隆地, `BN` 汶莱, `PW` 帛琉). `KR` held the formal 大韩民国, while its `en` entry is South Korea, so 韩国 matched nothing either. The other 131 names matched the Wikidata `zh-hans` label.

A Simplified query therefore misses about two in five countries. `德国` matches nothing in `internacia` SDK 0.7.0 `client.countries.normalize` or `search.fuzzy`, nor in the DuckDB fuzzy SQL of `docs/llm-scenarios.md` scenario 6. AI agents use these names to normalize country names, so script consistency decides recall.

Character conversion alone is not enough. 19 of the 105 Traditional names are Taiwan transliterations, which stay wrong after `t2s` (`BJ` 貝南 converts to 贝南, but mainland China and the UN write 贝宁).

## What Changes

- **`other_names` `zh` is Simplified (zh-Hans).** Each country's `zh` entry holds its common name in Simplified Chinese as written in mainland China and at the UN. The source is the Wikidata `zh-hans` label, or the `zh-cn` label when there is no `zh-hans` label. The rule matches the 131 names that were already correct.
- **Short name where `en` is short.** The `zh` entry uses the same register as the `en` entry. For `KR` (South Korea), `KP` (North Korea) and `TW` (Taiwan), the Wikidata label is the formal name. These three take the Wikidata short name (P1813) in Simplified characters instead: 韩国 (`zh-cn`), 朝鲜 (`zh-hans`) and 台湾 (`zh-tw` 臺灣 converted; also a `zh-hans` alias). `CN` and `NL` keep their formal names, because their `en` entries are formal too (People's Republic of China, Kingdom of the Netherlands).
- **115 records corrected.** 84 names change script only (德國 to 德国). 3 take the short name (大韩民国 to 韩国, 朝鮮民主主義人民共和國 to 朝鲜, 中華民國 to 台湾). 28 names also change vocabulary to the mainland or UN form (貝南 to 贝宁, 奈及利亞 to 尼日利亚, 蒙特內哥羅 to 黑山, 蒲隆地 to 布隆迪). Every vocabulary change matches the UN M49 Chinese name or its short form, checked on 2026-12-11.
- **No `zh-Hant` entries.** Traditional forms are not kept in `other_names`. The entity's own Traditional name for `TW`, `HK` and `MO` stays in `native_names.zh`, which follows the entity's script.
- **Regression test.** `tests/test_country_chinese_names.py` fails when a country `zh` name contains a character that OpenCC `t2s` changes. It also fails when `other_names` uses another Chinese id (`zh-hant`, `zh-tw`). OpenCC (`opencc-python-reimplemented`, Apache-2.0, pure Python) is a dev-only dependency in `requirements-dev.txt`. The builder, the validators and the exports do not import it.

## Alternatives considered

- **Keep both scripts with a `zh-Hant` id.** Rejected for now. `zh-Hant` is not a UN official language, so `other_names` would cover seven languages instead of six. Every record would need a second sourced name, and Taiwan, Hong Kong and Macao write many names differently. A consumer that wants Traditional matching can fold the query to Simplified (OpenCC `t2s`) before matching, which covers every Traditional variant with one converter. A later change can add `zh-Hant` from the Wikidata `zh-tw` and `zh-hk` labels if users ask for it.
- **Convert with OpenCC only.** Rejected: 19 Taiwan transliterations would stay (贝南, 奈及利亚, 东加).
- **Use the UN M49 Chinese name.** Rejected as the primary source: M49 uses formal names for some countries (美利坚合众国, 俄罗斯联邦, 大不列颠及北爱尔兰联合王国). The `zh` entries hold common names, like the `en` entries (Germany, Russia). M49 serves as the cross-check.

## Impact

- Affected specs: `countries-profile` (added: Chinese names in Simplified script).
- Affected data: `zh` entries of `other_names` in 115 `data/countries/*.yaml` records. No field, type or column changes, so the export schema hashes do not change.
- Affected code and tests: `tests/test_country_chinese_names.py`, `requirements-dev.txt`.
- Affected documentation: `data/schemas/countries.schema.json` (description of `other_names` only), `docs/data-dictionary.md` (regenerated), `docs/enrichment.md`, changelog fragment.
- Not in scope: intblocks. On 2026-12-11, 282 of their 870 Chinese `other_names` entries had Traditional characters, and 11 used ids other than `zh` (`zh-hans`, `zh-hant`, `zh-Hant`, `zh-cn`). `scripts/enrich_intblocks.py` copies the Wikidata `zh` label, which has no fixed script. A follow-up change can apply the same rule to intblocks.
- Versioning: a data correction with no schema change is a PATCH change.
