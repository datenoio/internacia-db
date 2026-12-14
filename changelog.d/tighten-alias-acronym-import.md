### Changed

- Wikidata enrichment (`scripts/enrich_intblocks.py`) imports fewer wrong acronyms from aliases.
  An alias is skipped under a language when the item's short names (P1813) give that value only
  under other languages, so NATO's `ru` aliases `OTAN` and `NATO` are no longer filed under `ru`.
  `zh` acronyms come only from the `zh-hans` and `zh-cn` alias lists, not from the mixed-script
  `zh` list. Chinese, Japanese or Korean text with Latin capitals (`G8工业国集团`, `UKUSA協定`) no
  longer counts as an acronym. This stops the monthly enrichment from re-adding seven entries
  that the acronym cleanup removed (openspec: `tighten-alias-acronym-import`, awaiting approval).
