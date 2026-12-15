## 1. Implementation
- [x] 1.1 `internacia_builder/coverage.py`: per-country rows, dataset metrics, UN member summary and Markdown from the built DuckDB file
- [x] 1.2 `scripts/country_coverage_report.py` (JSON by default, `--markdown`, `--db`; exit 2 without a build)
- [x] 1.3 Append the Markdown summary to the job summary in `.github/workflows/validate.yml`
- [x] 1.4 Tests: counts on a small in-memory database, the Markdown summary, the script on the build and without one
- [x] 1.5 Update `docs/data-quality-roadmap.md` (stage 0) and `docs/architecture.md`; changelog fragment
