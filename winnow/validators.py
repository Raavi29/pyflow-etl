"""Validate rows against rules, and set aside the ones that fail — with reasons.

A rule is {column: {...constraints}}. Supported constraints:
  required (bool), type (python type), min / max (numbers),
  choices (iterable of allowed values), pattern (regex string the value must
  fully match), check (callable value -> bool for anything custom).

validate_rows never raises on bad data: it returns (good, bad), where every bad
row carries an `_errors` list naming exactly which rules it broke. That list is
the quarantine's lineage — you can see why each row was held back.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from collections.abc import Callable


class ValidationError(Exception):
    pass


def _check(row: dict, rules: dict) -> list[str]:
    problems: list[str] = []
    for col, rule in rules.items():
        val = row.get(col)
        if rule.get("required") and val in (None, ""):
            problems.append(f"{col}: required but missing")
            continue
        if val in (None, ""):
            continue
        want = rule.get("type")
        if want and not isinstance(val, want):
            problems.append(f"{col}: expected {want.__name__}, got {type(val).__name__}")
            continue
        if "min" in rule and val < rule["min"]:
            problems.append(f"{col}: {val} below min {rule['min']}")
        if "max" in rule and val > rule["max"]:
            problems.append(f"{col}: {val} above max {rule['max']}")
        if "choices" in rule and val not in rule["choices"]:
            problems.append(f"{col}: {val!r} not an allowed value")
        if "pattern" in rule and not re.fullmatch(rule["pattern"], str(val)):
            problems.append(f"{col}: {val!r} does not match {rule['pattern']}")
        check: Callable | None = rule.get("check")
        if check is not None and not check(val):
            problems.append(f"{col}: {val!r} failed the check")
    return problems


def validate_rows(rows: list[dict], rules: dict) -> tuple[list[dict], list[dict]]:
    """Split rows into (valid, invalid). Each invalid row gets an `_errors` list."""
    good, bad = [], []
    for row in rows:
        problems = _check(row, rules)
        if problems:
            bad.append({**row, "_errors": problems})
        else:
            good.append(row)
    return good, bad


def summarize_errors(bad: list[dict]) -> list[tuple[str, int]]:
    """Count how often each distinct reason occurred, most common first."""
    counter: Counter[str] = Counter()
    for row in bad:
        for reason in row.get("_errors", []):
            counter[reason] += 1
    return counter.most_common()


def write_quarantine(bad: list[dict], path: str) -> int:
    """Write quarantined rows to a CSV, with their reasons joined into one column."""
    if not bad:
        open(path, "w").close()
        return 0
    cols = [c for c in bad[0] if c != "_errors"] + ["_errors"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for row in bad:
            out = {c: row.get(c) for c in cols if c != "_errors"}
            out["_errors"] = "; ".join(row.get("_errors", []))
            w.writerow(out)
    return len(bad)
