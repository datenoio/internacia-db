## ADDED Requirements

### Requirement: Entity name lookup recipe

`docs/query-examples.md` SHALL include a recipe that looks up entities by any name through `entity_names`. The recipe SHALL normalize both sides of the match with the same DuckDB function and SHALL say that one name can belong to more than one entity. `tests/test_documented_queries.py` SHALL assert the recipe's result as a set of (`entity_kind`, `entity_id`) pairs. The entity-linking guidance in `docs/ai-consumers.md` and `docs/agents/query.md` SHALL point to `entity_names` instead of listing the source name columns. `docs/data-contract.md` SHALL describe the table, including the meaning of `und`, in its canonical views and reference tables.

#### Scenario: Recipe returns both MERCOSUR entities

- **WHEN** the documented-queries test runs the recipe for `Mercosul`
- **THEN** the result is exactly (`intblock`, `MERCOSUR`) and (`trade_agreement`, `MERCOSUR`)

#### Scenario: Recipe stays valid after a data change

- **WHEN** a pull request adds names to other entities
- **THEN** the recipe's asserted result does not change, because the test asserts id sets and not row counts
