"""Extractors: read raw data from a file into a list of dict rows.

Each extractor returns List[dict]; keys are column names, values are strings
(CSV) or native JSON types (JSON). Transformers do the typing later.
"""
import csv
import json
from typing import Dict, Iterator, List


def extract_csv(path: str, encoding: str = "utf-8") -> List[Dict]:
    """Read a CSV with a header row into a list of dicts."""
    with open(path, newline="", encoding=encoding) as f:
        return list(csv.DictReader(f))


def iter_csv(path: str, encoding: str = "utf-8") -> Iterator[Dict]:
    """Stream a large CSV one row at a time (generator — low memory)."""
    with open(path, newline="", encoding=encoding) as f:
        yield from csv.DictReader(f)


def extract_json(path: str, encoding: str = "utf-8") -> List[Dict]:
    """Read a JSON file. Accepts either a list of objects or a single object."""
    with open(path, encoding=encoding) as f:
        data = json.load(f)
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return data
    raise ValueError("JSON must be an object or a list of objects")


def flatten(row: Dict, parent: str = "", sep: str = ".") -> Dict:
    """Flatten a nested dict: {'a': {'b': 1}} -> {'a.b': 1}."""
    out: Dict = {}
    for key, val in row.items():
        name = f"{parent}{sep}{key}" if parent else key
        if isinstance(val, dict):
            out.update(flatten(val, name, sep))
        else:
            out[name] = val
    return out
