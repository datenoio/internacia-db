## ADDED Requirements

### Requirement: Country coverage report

The repository SHALL provide `scripts/country_coverage_report.py`, which reads the built DuckDB file and reports for each ISO 3166-1 country its current intblock memberships, its memberships in blocs of at most 25 country members, the number of memberships with a `joined` date, and the agreements it is a direct party to: trade agreements, bilateral trade agreements, `trade_relations`, `framework` and `investment` records, and how many trade and investment records have `verification: official`. The report SHALL also give dataset metrics: the share of memberships with `joined` overall, in blocs of more than 120 members and in blocs of up to 60 members, the number of blocs with no dated membership, the shares of `investment` and `fta` records with `verification: official`, the share of `fta` records with `signed`, the number of countries party to 15 or more `trade_relations` records, and the share of trade agreement records other than `investment` and `trade_relations` with a `wikidata_id`. With `--markdown` the script SHALL print these metrics and the UN member states with the lowest values, and pull request CI SHALL append that summary to the job summary. The report SHALL be advisory: no value SHALL fail the script or a CI step.

#### Scenario: Report on a build

- **WHEN** `python scripts/country_coverage_report.py` runs after a build
- **THEN** it prints JSON with the dataset metrics and one row for each ISO 3166-1 country, and exits 0

#### Scenario: Summary in CI

- **WHEN** pull request CI runs the full validation job
- **THEN** the job summary contains the Markdown country coverage summary

#### Scenario: No build

- **WHEN** the script runs and the DuckDB file does not exist
- **THEN** it names the missing file and the build command on standard error and exits 2

#### Scenario: Low coverage does not fail CI

- **WHEN** a pull request lowers a coverage value
- **THEN** the summary shows the new value and the step still exits 0
