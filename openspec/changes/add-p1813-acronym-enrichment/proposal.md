# Change: Add Wikidata short names (P1813) as an acronym source for intblocks

## Why

`scripts/enrich_intblocks.py` takes intblock acronyms only from Wikidata aliases in eight languages (`en`, `ar`, `zh`, `fr`, `ru`, `es`, `de`, `pt`). Editors often put foreign acronyms among the aliases of a language they do not belong to (the `ru` aliases of NATO include `NATO` and `OTAN`), and national acronyms in other languages are not imported at all. That is how many national acronyms of `IMF`, `PACE`, `OSCE` and others came to sit under `en` or `ru`.

The Wikidata short name property (P1813) is a monolingual text: each statement carries one value and one language. The IMF item has 64 of them, such as `XVF` in `tt`, `ММФ` in `sr-cyrl`, `XVJ` in `uz-latn`, `ХВЖ` in `uz-cyrl` and `IMA` in `de`. The acronym cleanup (datenoio/internacia-db#299) retagged 86 acronyms by hand from these statements. Reading them in the enricher gives each new acronym the language Wikidata records for it.

## What Changes

- **P1813 as an acronym source.** For records with a `wikidata_id`, enrichment reads the short name statements of the item. A value is added to `acronyms` when it passes the acronym test that aliases already pass (`is_acronym`, including the four-character limit for scripts without letter case from `add-acronym-form-advisory`).
- **Language mapping.** The statement's language becomes `lang`, with script and region subtags dropped: `sr-cyrl` and `sr-latn` become `sr`, `uz-latn` and `uz-cyrl` become `uz`, `en-gb` becomes `en`, `ja-kana` becomes `ja`. Chinese follows the rule of `normalize-intblock-chinese-names`: `zh-hans` and `zh-cn` become `zh`, and every other Chinese code is skipped, as for labels: `zh`, `zh-hant`, `zh-tw` and `zh-hk` are mixed-script or Traditional, and `zh-sg` and `zh-my` may use local vocabulary. Values in `mul`, `und`, `zxx` and `mis`, which name no single language, are skipped.
- **Skips and duplicates.** Statements with deprecated rank are skipped, as are "some value" and "no value" statements. A value already in the record under the same `lang` is not added again. The same value under another language is added (`FMI` is Spanish, Catalan, Italian and Portuguese in Wikidata).
- **Fetching.** `enrich` requests entity claims with `wbgetentities` (unless `--skip-names`), 50 ids per request with the existing 0.1 s delay between requests. When Wikidata rate-limits with HTTP 429 (or sheds load with 503), the enricher waits for the `Retry-After` value, else 5 s doubling per attempt, at most 120 s, and tries up to five times. A request that still fails is reported on stderr and its batch is skipped, as before.
- **Alias import unchanged.** Aliases are read in the same eight languages under the same test.

## Alternatives considered

- **Restrict P1813 to the eight alias languages.** Rejected: the national acronyms the enricher misses are in the other languages (`tt`, `uz`, `sr`, `ba`, `hy`, `ka`).
- **Accept every P1813 value as an acronym, since Wikidata declares it a short name.** Rejected: P1813 also holds short names that are words or names (`Parlasur`, `Global Fund`, `Istanbul Convention`, ラムサール条約), and those belong to `name` or `other_names`. The test keeps out some real short forms too: caseless ones of five or more characters (亚太经合组织, SAARC as सार्क) under the four-character limit, and mixed-case acronyms (`ECtHR`, `UfM`). That is the alias rule, unchanged here; such forms can be added by hand.
- **Fold `sr-cyrl` and `sr-latn` into separate codes.** Rejected: `lang` holds a language code, and the value shows its script.
- **Use the language vocabulary `data/vocabs/language_codes.yaml` to map codes.** Rejected: it lists the languages of countries only and lacks codes the acronyms already use (`tt`, `ba`, `cv`, `crh`).

## Impact

- Affected specs: `intblocks-data-quality` (modified: multilingual alias enrichment). The delta carries the text of `add-acronym-form-advisory` and `normalize-intblock-chinese-names`, which modify the same requirement, so the three changes can be archived in any order.
- Affected code: `scripts/enrich_intblocks.py`. Tests: `tests/test_enrich_intblocks.py`, with fixture entities and no network calls.
- Affected docs: `docs/enrichment.md`, changelog fragment.
- Exports and schemas: unchanged.
- Data: this change does not edit records. The next run of `enrich_intblocks.py enrich`, monthly in `enrichment-check.yml`, adds the short names. Measured on 2026-12-14 against the data of datenoio/internacia-db#299 and its acronym test, with Wikidata fetched the same day: the 1,444 items of the records with a `wikidata_id` have 1,589 short name statements. 3 are deprecated, 76 are in a skipped language (`mul` 28; `zh-hant`, `zh-tw`, `zh` and other Chinese variants 48), 170 fail the acronym test and 791 are already in the records. The other 515 would be added to 120 records, in 99 languages (`uk` 30, `fr` 24, `ca` and `pt` 21); most go to `CIS` (48), `IMF` (28), `AFUNION` (25), `EAEU` (23) and `IOC` (22). With the acronym test on `main`, before #299, the count is 568 in 134 records. Those additions only add items, so the `intblock-metadata` enrichment pull request qualifies for auto-merge under `split-enrichment-by-source`; review the first one by hand.
- Wikidata load: claims make each `wbgetentities` response larger (about 0.25 MB per large item), so a full run downloads more; the request count is unchanged.
