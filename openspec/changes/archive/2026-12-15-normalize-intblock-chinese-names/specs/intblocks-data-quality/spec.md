## ADDED Requirements

### Requirement: Chinese intblock names in Simplified script

Every intblock `other_names` entry in Chinese SHALL use `id: zh` and hold a name in Simplified Chinese, as written in mainland China and at the United Nations (zh-Hans). The name SHALL come from the Wikidata `zh-hans` label, the `zh-cn` label, or a `zh-hans` or `zh-cn` alias, in that order. When the entity has none, the name SHALL come from the zh.wikipedia article title in the `zh-cn` variant or from a mainland or UN source. Character conversion alone SHALL NOT be the source of a name that uses Taiwan vocabulary or transliteration. The name SHALL contain no character that the OpenCC Traditional-to-Simplified converter (`t2s`) changes. `zh` SHALL be the only Chinese id: no `zh-hans`, `zh-hant`, `zh-Hant`, `zh-cn`, `zh-tw` or `zh-hk` entries. A record MAY hold several `zh` names, but not the same name twice.

#### Scenario: Simplified query finds the intblock

- **WHEN** the builder exports `intblocks`
- **THEN** the `zh` entry of `ALADI` is 拉丁美洲一体化协会, and a query for 拉丁美洲一体化协会 on `other_names` matches `ALADI`

#### Scenario: Mainland vocabulary instead of conversion

- **WHEN** the only Chinese name of an intblock uses Taiwan vocabulary, such as 威瑪三角 for the Weimar Triangle
- **THEN** its `zh` entry is the mainland name 魏玛三角, not the character conversion 威玛三角

#### Scenario: Traditional characters rejected

- **WHEN** an intblock Chinese entry contains a Traditional character, such as 上海合作組織
- **THEN** the test suite fails and names the record and the characters

#### Scenario: Other Chinese ids rejected

- **WHEN** an intblock `other_names` entry uses `id: zh-hant` or `id: zh-hans`
- **THEN** the test suite fails and names the record

## MODIFIED Requirements

### Requirement: Multilingual alias enrichment

Enrichment SHALL backfill multilingual `other_names` (keyed by language code) and acronym aliases
from Wikidata labels and aliases for records with a resolved `wikidata_id`, without removing existing
entries. The `zh` entry SHALL be filled from the Wikidata `zh-hans` label, or the `zh-cn` label when
there is no `zh-hans` label, and never from the Wikidata `zh` label. An alias with no upper-case
letter (Chinese, Arabic and other scripts without letter case) SHALL count as an acronym only when it
has at most four characters.

#### Scenario: Other-name added for a UN language

- **WHEN** a record has a `wikidata_id` and Wikidata has a French label not already in `other_names`
- **THEN** enrichment adds an `other_names` entry with `id: fr` and the French label

#### Scenario: Existing names preserved

- **WHEN** a record already has an `other_names` entry for a language
- **THEN** enrichment does not overwrite that entry

#### Scenario: Chinese name from the Simplified label

- **WHEN** a record has no `zh` entry and Wikidata has the `zh` label 拉丁美洲一體化協會 and the `zh-hans` label 拉丁美洲一体化协会
- **THEN** enrichment adds an `other_names` entry with `id: zh` and the name 拉丁美洲一体化协会

#### Scenario: No Simplified label

- **WHEN** a record has no `zh` entry and Wikidata has a `zh` label but no `zh-hans` or `zh-cn` label
- **THEN** enrichment adds no `zh` entry

#### Scenario: Long caseless alias not imported as an acronym

- **WHEN** Wikidata lists 北大西洋公约组织 as a Chinese alias of a record
- **THEN** enrichment does not add it to `acronyms`
