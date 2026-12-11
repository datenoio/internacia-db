# Change: Add an advisory check on the form of intblock acronyms

## Why

The `acronyms` lists of intblocks held full names and wrong language tags. On the 5.3.0 data, 206 intblock acronym values contained a space and 167 were longer than 12 characters; `NATO` listed 北大西洋公约组织 as a `zh` acronym, and Korean, Armenian and Georgian forms sat under `lang: en`. The new `entity_names` table (datenoio/internacia-db#291) exposes these as `name_type = 'acronym'`, which adds noise to name lookup.

Two causes:

- Wikidata enrichment (`scripts/enrich_intblocks.py`) keeps an alias as an acronym when it is short, has no space and equals its upper-case form. Chinese, Arabic and other scripts without letter case pass that test whatever the alias is, so full Chinese names up to 12 characters became acronyms.
- Nothing reports an acronym in a script its `lang` does not use, or shaped like a name.

A data cleanup in the same pull request moves names to `other_names`, deletes non-acronyms and retags languages. This change keeps the data from drifting back.

## What Changes

- **Report-only rule `acronym form`** (`analyze-quality` only; the validators do not run it, so it never fails CI) with two issue types:
  - `ACRONYM_SCRIPT_MISMATCH`: the value has letters in a script that its `lang` is not written in. Latin letters are accepted under every language (`NATO` under `zh`).
  - `ACRONYM_LOOKS_LIKE_NAME`: the value has several words and none of them is abbreviated (no word with two capitals, a digit or a final dot), is several words in a script without case, has more than seven Chinese or Japanese characters, or is one capitalised word of more than 12 letters.
- **Enrichment filter.** An alias without upper-case letters counts as an acronym only up to four characters (北约, ناتو). Longer ones are names and are no longer imported as acronyms.

## Impact

- Affected specs: `intblocks-data-quality` (one requirement added, one modified).
- Affected code: `internacia_builder/validate/intblock_rules.py`, `internacia_builder/validate/registry.py`, `internacia_builder/quality_report.py`, `scripts/enrich_intblocks.py`, tests.
- Exports and schemas: unchanged.
- After the cleanup the rule reports 4 entries (two short forms of eight characters, 联合国教科文组织 and 聯合國經社理事會, and two values left for review); on 5.3.0 data it reported 312.
