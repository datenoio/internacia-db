#!/usr/bin/env python3
"""Print how much the build holds about each country's blocs and trade agreements.

Reads the built DuckDB file (INTERNACIA_DATASETS_DIR, else data/datasets). JSON by default,
with one row per country; --markdown prints the summary for a CI job summary.
"""
import argparse
import json
import sys
from pathlib import Path

import _checkout  # noqa: F401  (this checkout's internacia_builder, not an installed one)
import duckdb

from internacia_builder.coverage import coverage_markdown, coverage_report
from internacia_builder.paths import datasets_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="DuckDB file (default: internacia.duckdb in the datasets directory)")
    parser.add_argument("--markdown", action="store_true", help="Markdown summary (CI job summary)")
    args = parser.parse_args()
    path = args.db or datasets_dir() / "internacia.duckdb"
    if not path.is_file():
        print(f"{path} not found: run `python scripts/builder.py build` first", file=sys.stderr)
        return 2
    con = duckdb.connect(str(path), read_only=True)
    try:
        report = coverage_report(con)
    finally:
        con.close()
    sys.stdout.write(coverage_markdown(report) if args.markdown else json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
