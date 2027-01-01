"""Transformers: clean and reshape rows (pure functions over List[dict])."""
from collections.abc import Callable


def cast_types(rows: list[dict], schema: dict[str, Callable]) -> list[dict]:
    """Cast columns using a {column: callable} schema, e.g. {'age': int}.
    A value that fails to cast becomes None (so one bad cell can't crash a run).
    """
    out = []
    for row in rows:
        new = dict(row)
        for col, fn in schema.items():
            if col in new and new[col] not in (None, ""):
                try:
                    new[col] = fn(new[col])
                except (ValueError, TypeError):
                    new[col] = None
        out.append(new)
    return out


def drop_nulls(rows: list[dict], required: list[str]) -> list[dict]:
    """Drop rows where any required column is None or empty string."""
    return [r for r in rows
            if all(r.get(c) not in (None, "") for c in required)]


def deduplicate(rows: list[dict], key: list[str]) -> list[dict]:
    """Keep the first row for each unique combination of key columns."""
    seen = set()
    out = []
    for r in rows:
        k = tuple(r.get(c) for c in key)
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def derive(rows: list[dict], column: str, fn: Callable[[dict], object]) -> list[dict]:
    """Add a new column computed from each row, e.g. total = price * qty."""
    out = []
    for r in rows:
        new = dict(r)
        new[column] = fn(r)
        out.append(new)
    return out


def filter_rows(rows: list[dict], predicate: Callable[[dict], bool]) -> list[dict]:
    """Keep only rows where predicate(row) is true."""
    return [r for r in rows if predicate(r)]


def remove_outliers(rows: list[dict], column: str,
                    low: float | None = None,
                    high: float | None = None) -> list[dict]:
    """Drop rows whose numeric `column` falls outside [low, high]."""
    out = []
    for r in rows:
        v = r.get(column)
        if v is None:
            continue
        if low is not None and v < low:
            continue
        if high is not None and v > high:
            continue
        out.append(r)
    return out
