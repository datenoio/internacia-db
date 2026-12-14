# Change: Normalize Chinese intblock names to Simplified script

## Why

Intblock `other_names` hold names keyed by language code, filled from Wikidata labels by `scripts/enrich_intblocks.py`. For Chinese, the enricher copied the Wikidata `zh` label, which has no fixed script: editors write it in Simplified or Traditional characters, often with Taiwan vocabulary. On 2026-12-11, OpenCC (`t2s`) found Traditional characters in 282 of the 870 Chinese `other_names` entries (`CIVETS` 靈貓六國, `G33` G33聯盟, `ALADI` 拉丁美洲一體化協會, `SCO` 上海合作組織). 11 entries used ids other than `zh` (`zh-hans` 5, `zh-hant` 4, `zh-Hant` 1, `zh-cn` 1), mostly repeating a `zh` name in the other script.

A Simplified query such as 拉丁美洲一体化协会 therefore matched nothing. AI agents use `other_names` to normalize names in any language through the `internacia` SDK, so script consistency decides recall. Some entries were also wrong outright: `UNDP`, `UNFPA`, `UNRWA`, `UNWOMEN` and `WFP` were named 非營利組織 ("non-profit organization"), and `UNEP` and `UNHABITAT` were named 赫雷罗人 (the Herero people).

Change `normalize-country-chinese-names` set the same rule for countries. This change applies it to intblocks.

## What Changes

- **`zh` is Simplified.** Each intblock `zh` entry is a name in Simplified Chinese as written in mainland China and at the UN. It comes from the Wikidata `zh-hans` label, else the `zh-cn` label, else a `zh-hans`/`zh-cn` alias. Without one, it comes from the zh.wikipedia article title in the `zh-cn` variant, or from a mainland or UN source. A record may keep more than one `zh` name (aliases such as 慕安会 for `MSC`), but not the same name twice.
- **No Taiwan vocabulary from conversion.** Character conversion alone is not a source where the name uses Taiwan vocabulary or transliteration (威瑪三角 converts to 威玛三角, but mainland sources write 魏玛三角). Such names take a sourced mainland name, or are dropped when there is none.
- **`zh` is the only Chinese id.** `zh-hans` and `zh-cn` entries become `zh`. `zh-hant` and `zh-Hant` entries are converted like any other Traditional name. A converted entry that repeats a name already in the record is dropped.
- **Enricher.** `enrich_intblocks.py` fills a missing `zh` entry from the Wikidata `zh-hans` label, else `zh-cn`, and never from the `zh` label. It fetches the two labels with the others.
- **288 entries in 280 records corrected.** 216 change script only (靈貓六國 to 灵猫六国). 55 also change vocabulary or take the Wikidata or mainland name (七大工業國組織 to 七国集团, 跨太平洋夥伴全面進展協定 to 全面与进步跨太平洋伙伴关系协定, 非營利組織 to 联合国开发计划署). 14 converted entries repeated another `zh` name and are dropped, as are 2 Taiwan names with no Simplified source (`IPETCA` 原住民族經濟貿易合作協議, `AAEAELECTION` 亞洲選舉官署協會). One `zh-cn` entry only changes its id. The Simplified 赫雷罗人 of `UNEP` and `UNHABITAT` and a typo in `NPAFC` (鱼类类) are also corrected. After the change, the 854 Chinese entries all use id `zh` and contain no Traditional character.
- **Regression test.** `tests/test_intblock_chinese_names.py` fails when an intblock Chinese name contains a character that OpenCC `t2s` changes, uses an id other than `zh`, or repeats within a record. OpenCC (`opencc-python-reimplemented`, Apache-2.0, pure Python) is a dev-only dependency in `requirements-dev.txt`. The builder, the validators and the exports do not import it.

## Alternatives considered

- **Keep `zh-hant` entries.** Rejected for the reasons in `normalize-country-chinese-names`: `zh-Hant` is not a UN language, and Taiwan and Hong Kong names often differ in vocabulary, not only in script. A consumer that wants Traditional matching can fold the query to Simplified with OpenCC `t2s` first.
- **Convert every entry with OpenCC.** Rejected: 威瑪三角, 飛彈科技管制建制 and 氣候調適基金 would become 威玛三角, 飞弹科技管制建制 and 气候调适基金, which mainland sources do not use (魏玛三角, 导弹及其技术控制制度, 适应基金).
- **Use the Wikidata `zh` label when it is Simplified.** Rejected for the enricher: a label in Simplified characters can still use Taiwan transliterations, and `zh-hans` is the label editors maintain for mainland usage. The `zh` label was used once in this correction, for `UNFPA` (联合国人口基金), where it was Simplified and matched the zh.wikipedia title.

## Impact

- Affected specs: `intblocks-data-quality` (added: Chinese intblock names in Simplified script; modified: multilingual alias enrichment).
- Affected data: Chinese `other_names` entries in 280 `data/intblocks/**/*.yaml` records. No field, type or column changes, so the export schema hashes do not change. The edits are metadata-only (`intblock-metadata`), so `last_verified` is not touched.
- Affected code and tests: `scripts/enrich_intblocks.py`, `tests/test_enrich_intblocks.py`, `tests/test_intblock_chinese_names.py`, `requirements-dev.txt`.
- Affected documentation: `docs/enrichment.md`, changelog fragment.
- Versioning: a data correction with no schema change is a PATCH change.
