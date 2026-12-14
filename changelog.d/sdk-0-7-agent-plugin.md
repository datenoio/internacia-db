### Changed

- Docs: `internacia` 0.7.0, now on PyPI, reads data contracts 3.x to 5.x, so the SDK status
  in `docs/llm-scenarios.md`, `llms.txt`, `AGENTS.md`, the agent query guides and the other
  docs no longer warns that the SDK cannot read current data, and its snippets drop
  `check_contract=False`. They point to `client.countries.normalize` for messy country names
  and codes, and to the internacia plugin in internacia-python (MCP server `internacia-mcp`
  and an Agent Skills skill) for AI agents.
