"""Loaders: write transformed rows to a destination."""
import csv
import sqlite3
from typing import Dict, List


def load_csv(rows: List[Dict], path: str) -> int:
    """Write rows to a CSV. Columns come from the first row. Returns row count."""
    if not rows:
        open(path, "w").close()
        return 0
    cols = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c) for c in cols})
    return len(rows)


_PY2SQL = {int: "INTEGER", float: "REAL", str: "TEXT", bool: "INTEGER"}


def load_sqlite(rows: List[Dict], db_path: str, table: str,
                replace: bool = True) -> int:
    """Create `table` (inferring column types from the first row) and insert rows.
    Uses a transaction: either every row loads or none does. Returns row count.
    """
    if not rows:
        return 0
    cols = list(rows[0].keys())
    coldefs = ", ".join(
        f'"{c}" {_PY2SQL.get(type(rows[0][c]), "TEXT")}' for c in cols)
    placeholders = ", ".join("?" for _ in cols)
    con = sqlite3.connect(db_path)
    try:
        cur = con.cursor()
        if replace:
            cur.execute(f'DROP TABLE IF EXISTS "{table}"')
        cur.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({coldefs})')
        cur.executemany(
            f'INSERT INTO "{table}" VALUES ({placeholders})',
            [[r.get(c) for c in cols] for r in rows],
        )
        con.commit()          # COMMIT: make every insert permanent at once
    except Exception:
        con.rollback()        # ROLLBACK: on any error, undo the whole batch
        raise
    finally:
        con.close()
    return len(rows)
