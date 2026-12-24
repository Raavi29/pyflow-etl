"""Validators: check rows against rules before loading.

A rule is {column: {...constraints}}. Supported constraints:
  required (bool), type (python type), min/max (numbers), choices (iterable).
validate_rows returns (good_rows, errors); it never raises on bad data so a
pipeline can quarantine bad rows and still load the good ones.
"""
from typing import Dict, List, Tuple


class ValidationError(Exception):
    pass


def _check(row: Dict, rules: Dict) -> List[str]:
    problems = []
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
            problems.append(f"{col}: {val} < min {rule['min']}")
        if "max" in rule and val > rule["max"]:
            problems.append(f"{col}: {val} > max {rule['max']}")
        if "choices" in rule and val not in rule["choices"]:
            problems.append(f"{col}: {val!r} not in {list(rule['choices'])}")
    return problems


def validate_rows(rows: List[Dict], rules: Dict) -> Tuple[List[Dict], List[Dict]]:
    """Split rows into (valid, invalid). Each invalid row gets an `_errors` list."""
    good, bad = [], []
    for row in rows:
        problems = _check(row, rules)
        if problems:
            bad.append({**row, "_errors": problems})
        else:
            good.append(row)
    return good, bad
