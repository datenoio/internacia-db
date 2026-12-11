### Fixed

- Country `other_names` in Chinese (`id: zh`) are Simplified. 105 of them had Traditional
  characters (`DE` 德國, `BY` 白俄羅斯, `CG` 剛果共和國), and 9 more used Taiwan
  transliterations (`BI` 蒲隆地, `PW` 帛琉). So a Simplified query such as 德国 matched
  nothing. 114 records now carry the Wikidata `zh-hans` label (德国, 白俄罗斯, 刚果共和国,
  布隆迪, 帕劳). `KR`, `KP` and `TW` take the short name that matches their `en` entry
  (韩国, 朝鲜, 台湾), so `KR` changes from 大韩民国 to 韩国. Each vocabulary change matches the UN M49 Chinese name or its short form,
  checked on 2026-12-11. `TW`, `HK` and `MO` keep their Traditional names in `native_names`.
  `tests/test_country_chinese_names.py` uses OpenCC, a new dev-only dependency, to reject
  Traditional characters (openspec: `normalize-country-chinese-names`).
