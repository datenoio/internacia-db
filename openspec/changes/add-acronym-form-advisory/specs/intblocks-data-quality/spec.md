## ADDED Requirements

### Requirement: Acronym form advisory

`analyze-quality` SHALL report, without failing validation, intblock acronyms whose letters belong to a script that their `lang` is not written in (`ACRONYM_SCRIPT_MISMATCH`; Latin letters are accepted under every language) and acronyms shaped like a full name (`ACRONYM_LOOKS_LIKE_NAME`): several words none of which is abbreviated, several words in a script without letter case, more than seven Chinese or Japanese characters, or a single capitalised word longer than 12 letters.

#### Scenario: Korean acronym under English reported

- **WHEN** `NATO` lists `{lang: en, value: 나토}`
- **THEN** `analyze-quality` reports `ACRONYM_SCRIPT_MISMATCH` for that entry
- **AND** `validate_intblocks` reports nothing for it

#### Scenario: Latin acronym under Chinese passes

- **WHEN** `NATO` lists `{lang: zh, value: NATO}`
- **THEN** no `ACRONYM_SCRIPT_MISMATCH` is reported

#### Scenario: Full name under acronyms reported

- **WHEN** a record lists `{lang: en, value: Warsaw Pact}` or `{lang: zh, value: 红十字会与红新月会国际联合会}`
- **THEN** `analyze-quality` reports `ACRONYM_LOOKS_LIKE_NAME`

#### Scenario: Short form with a space passes

- **WHEN** a record lists `NATO PA`, `Paris MoU`, `AP II`, `Ph. Eur.` or `ACE 33`
- **THEN** no `ACRONYM_LOOKS_LIKE_NAME` is reported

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
