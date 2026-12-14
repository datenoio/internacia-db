## MODIFIED Requirements

### Requirement: Multilingual alias enrichment

Enrichment SHALL backfill multilingual `other_names` (keyed by language code) and acronym aliases
from Wikidata labels and aliases for records with a resolved `wikidata_id`, without removing existing
entries. The `zh` entry SHALL be filled from the Wikidata `zh-hans` label, or the `zh-cn` label when
there is no `zh-hans` label, and never from the Wikidata `zh` label. An alias with no upper-case
letter (Chinese, Arabic and other scripts without letter case) SHALL count as an acronym only when it
has at most four characters.

Enrichment SHALL also read the short name (P1813) statements of the record's Wikidata item and add
each value that counts as an acronym under the same test to `acronyms`, with the statement's language
as `lang`. Statements with deprecated rank SHALL be skipped. The language SHALL be mapped to the
repository's code: script and region subtags are dropped (`sr-cyrl` and `sr-latn` become `sr`,
`uz-latn` becomes `uz`, `en-gb` becomes `en`); `zh-hans` and `zh-cn` become `zh`; values in `zh`,
`zh-hant` and other Chinese variants, and in the codes `mul`, `und`, `zxx` and `mis`, which name no
single language, SHALL be skipped. Enrichment SHALL NOT add an acronym whose `lang` and `value` are
already in the record.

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

#### Scenario: Short name added under its own language

- **WHEN** the Wikidata item of `IMF` has the short name `XVF` in language `tt` and the record has no `tt` acronym `XVF`
- **THEN** enrichment adds `{lang: tt, value: XVF}` to `acronyms`

#### Scenario: Script subtag dropped from the short name language

- **WHEN** the Wikidata item of `IMF` has the short names `ММФ` in `sr-cyrl` and `XVJ` in `uz-latn`
- **THEN** enrichment adds `{lang: sr, value: ММФ}` and `{lang: uz, value: XVJ}`

#### Scenario: Deprecated short name skipped

- **WHEN** a short name statement has deprecated rank
- **THEN** enrichment does not add its value to `acronyms`

#### Scenario: Chinese short name only from a Simplified code

- **WHEN** the Wikidata item of `NATO` has the short names 北约 in `zh-hans` and 北約 in `zh-hant`
- **THEN** enrichment adds `{lang: zh, value: 北约}` and does not add 北約

#### Scenario: Short name without a single language skipped

- **WHEN** a short name statement has the language `mul`
- **THEN** enrichment does not add its value to `acronyms`

#### Scenario: Short name that is not an acronym skipped

- **WHEN** a short name such as `Mercosur` or `Fund` fails the acronym test
- **THEN** enrichment does not add it to `acronyms`

#### Scenario: Existing acronym not duplicated

- **WHEN** a record lists `{lang: fr, value: FMI}` and Wikidata has the short name `FMI` in `fr`
- **THEN** enrichment adds no second `{lang: fr, value: FMI}` entry
