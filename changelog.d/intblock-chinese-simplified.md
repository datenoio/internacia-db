### Fixed

- Intblock `other_names` in Chinese use `id: zh` and are Simplified. 282 of 870 entries had
  Traditional characters (`CIVETS` 靈貓六國, `G33` G33聯盟, `ALADI` 拉丁美洲一體化協會), so a
  Simplified query such as 拉丁美洲一体化协会 matched nothing. 280 records now carry the Wikidata
  `zh-hans` or `zh-cn` label, the zh.wikipedia `zh-cn` title, or a mainland or UN name where the
  old name used Taiwan vocabulary (`WIEMARTRIANGLE` 魏玛三角, `MTCR` 导弹及其技术控制制度, `AF`
  适应基金). The 11 `zh-hans`, `zh-hant`, `zh-Hant` and `zh-cn` entries become `zh` or are dropped
  as repeats. Wrong names are replaced: 非營利組織 on `UNDP`, `UNFPA`, `UNRWA`, `UNWOMEN` and `WFP`,
  and 赫雷罗人 on `UNEP` and `UNHABITAT`. `scripts/enrich_intblocks.py` now fills `zh` from the
  `zh-hans` label (else `zh-cn`), never the mixed-script `zh` label.
  `tests/test_intblock_chinese_names.py` uses OpenCC, a dev-only dependency, to reject
  Traditional characters (openspec: `normalize-intblock-chinese-names`).
