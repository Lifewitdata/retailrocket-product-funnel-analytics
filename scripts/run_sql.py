"""Run one of the sql/*.sql files with DuckDB and print the result.

Usage (from the project root):
    python scripts/run_sql.py sql/01_funnel_visitor_level.sql
    python scripts/run_sql.py sql/05_data_quality_checks.sql

sql/04_category_funnel.sql needs outputs/tables/item_category_latest.csv,
which the notebook writes in §6 — run the notebook first.
"""

import sys
from pathlib import Path

import duckdb


def main(paths):
    con = duckdb.connect()
    for path in paths:
        text = Path(path).read_text()
        # Drop full-line comments and the trailing "Expected output" block.
        body = "\n".join(
            line for line in text.splitlines()
            if not line.strip().startswith("--")
        )
        body = body.split("-- Expected output")[0].strip().rstrip(";")
        print(f"=== {path} ===")
        cur = con.execute(body)
        cols = [d[0] for d in cur.description] if cur.description else []
        print(cols)
        for row in cur.fetchall():
            print(row)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    main(sys.argv[1:])
