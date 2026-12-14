### Changed

- Wikidata enrichment (`scripts/enrich_intblocks.py`) also takes intblock acronyms from the
  item's short name (P1813) statements, which carry one language per value (`IMF`: `XVF` in
  `tt`, `ММФ` in `sr-cyrl`). A value that passes the acronym test is added under its
  statement's language, with script and region subtags dropped (`sr-cyrl` to `sr`). Deprecated
  statements, Chinese other than `zh-hans`/`zh-cn`, and values without a single language
  (`mul`) are skipped, and an acronym already listed under the same language is not repeated.
  The enricher now fetches entity claims for this and backs off and retries when Wikidata
  answers HTTP 429 (openspec: `add-p1813-acronym-enrichment`, awaiting approval).
