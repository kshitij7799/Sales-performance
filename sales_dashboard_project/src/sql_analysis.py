"""Load the clean data into SQLite and run the analytical queries in sql/queries.sql.

Run directly:  python -m src.sql_analysis
"""
from __future__ import annotations

import re
import sqlite3

import pandas as pd

from src import config


def parse_queries(text: str) -> dict:
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
    # parts = [preamble, name1, sql1, name2, sql2, ...]
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def main() -> dict:
    config.ensure_dirs()
    df = pd.read_csv(config.DATA_PROCESSED)
    queries = parse_queries(config.SQL_FILE.read_text())
    results = {}
    with sqlite3.connect(config.DB) as con:
        df.to_sql("sales", con, if_exists="replace", index=False)
        for name, sql in queries.items():
            res = pd.read_sql_query(sql, con)
            res.to_csv(config.TABLES / f"sql_{name}.csv", index=False)
            results[name] = res
            print(f"[sql] {name}: {len(res)} rows")
    print(f"[sql] database -> {config.DB.relative_to(config.ROOT)}")
    return results


if __name__ == "__main__":
    main()
