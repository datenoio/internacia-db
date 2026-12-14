## ADDED Requirements

### Requirement: Chinese country names in Simplified script

The `other_names` entry of a country record with `id: zh` SHALL hold the country's common name in Simplified Chinese, as written in mainland China and at the United Nations (zh-Hans). The name SHALL come from the Wikidata `zh-hans` label, or from the `zh-cn` label when the entity has no `zh-hans` label. When the `en` entry is the short name and that label is the formal name, the name SHALL be the Wikidata short name (P1813) in Simplified characters. It SHALL contain no character that the OpenCC Traditional-to-Simplified converter (`t2s`) changes. `zh` SHALL be the only Chinese id in country `other_names`: no `zh-hant`, `zh-Hant`, `zh-tw`, `zh-hk`, `zh-hans` or `zh-cn` entries. The entity's own name in Traditional characters for TW, HK and MO belongs in `native_names.zh`.

#### Scenario: Germany in Simplified characters

- **WHEN** the builder exports `countries`
- **THEN** the `zh` entry of `DE` is 德国, and a query for 德国 on `other_names` matches `DE`

#### Scenario: Mainland transliteration

- **WHEN** a Wikidata `zh` label uses a Taiwan transliteration, such as 貝南 for Benin
- **THEN** the `zh` entry of `BJ` is the `zh-hans` label 贝宁, not 貝南 or its character conversion 贝南

#### Scenario: Traditional characters rejected

- **WHEN** a country `zh` entry contains a Traditional character, such as 德國
- **THEN** the test suite fails and names the record and the characters

#### Scenario: Taiwan keeps its own script in native names

- **WHEN** the builder exports `TW`
- **THEN** its `other_names` `zh` entry is 台湾, the short name that matches its `en` entry Taiwan, and its `native_names.zh` keeps the Traditional 中華民國 and 臺灣

#### Scenario: Short name where English is short

- **WHEN** the `en` entry of `KR` is South Korea and its Wikidata `zh-hans` label is the formal 大韩民国
- **THEN** its `zh` entry is the Wikidata short name 韩国, and a query for 韩国 matches `KR`
