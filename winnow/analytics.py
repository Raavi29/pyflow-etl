"""Run a file of named SQL queries against a SQLite warehouse.

Queries in the .sql file are separated by a marker line `-- @name: <title>`.
Each query is run in turn and its rows returned, so the pipeline can load clean
data and then answer business questions over exactly that data.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

_MARKER = re.compile(r"^--\s*@name:\s*(.+)$", re.MULTILINE)


def parse_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split a .sql file into (name, query) pairs on `-- @name:` markers."""
    parts = _MARKER.split(sql_text)
    # parts = [preamble, name1, body1, name2, body2, ...]
    out = []
    for i in range(1, len(parts), 2):
        name = parts[i].strip()
        body = parts[i + 1].strip().rstrip(";").strip()
        if body:
            out.append((name, body))
    return out


def run_analytics(db_path: str, sql_file: str | Path) -> list[tuple[str, list[str], list[tuple]]]:
    """Run every named query and return (name, column_names, rows) for each."""
    queries = parse_queries(Path(sql_file).read_text(encoding="utf-8"))
    results = []
    con = sqlite3.connect(db_path)
    try:
        for name, body in queries:
            cur = con.execute(body)
            cols = [c[0] for c in cur.description]
            results.append((name, cols, cur.fetchall()))
    finally:
        con.close()
    return results
