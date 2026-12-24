"""Unit tests for PyFlow. Run:  pytest data-engineering/pyflow/tests -q"""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pyflow import Pipeline  # noqa: E402
from pyflow.extractors import extract_csv, extract_json, flatten  # noqa: E402
from pyflow.transformers import (cast_types, deduplicate, derive,  # noqa: E402
                                 drop_nulls, remove_outliers)
from pyflow.loaders import load_csv, load_sqlite  # noqa: E402
from pyflow.validators import validate_rows  # noqa: E402
from pyflow.utils import retry  # noqa: E402


def _write(text):
    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "w") as f:
        f.write(text)
    return path


def test_extract_csv_and_json():
    csv_path = _write("id,name\n1,Asha\n2,Bhavin\n")
    rows = extract_csv(csv_path)
    assert rows == [{"id": "1", "name": "Asha"}, {"id": "2", "name": "Bhavin"}]
    json_path = _write('[{"id": 1}, {"id": 2}]')
    assert extract_json(json_path) == [{"id": 1}, {"id": 2}]


def test_flatten_nested():
    assert flatten({"a": {"b": {"c": 1}}, "d": 2}) == {"a.b.c": 1, "d": 2}


def test_cast_and_bad_cast_becomes_none():
    rows = [{"age": "30"}, {"age": "oops"}]
    out = cast_types(rows, {"age": int})
    assert out[0]["age"] == 30 and out[1]["age"] is None


def test_dedupe_and_drop_nulls():
    rows = [{"id": 1}, {"id": 1}, {"id": 2}]
    assert deduplicate(rows, ["id"]) == [{"id": 1}, {"id": 2}]
    assert drop_nulls([{"x": 1}, {"x": None}, {"x": ""}], ["x"]) == [{"x": 1}]


def test_derive_and_outliers():
    rows = [{"p": 10, "q": 2}, {"p": 5, "q": 3}]
    out = derive(rows, "total", lambda r: r["p"] * r["q"])
    assert [r["total"] for r in out] == [20, 15]
    kept = remove_outliers([{"v": 1}, {"v": 100}, {"v": 5}], "v", high=50)
    assert [r["v"] for r in kept] == [1, 5]


def test_validation_splits_good_and_bad():
    rows = [{"age": 20}, {"age": 200}, {"age": None}]
    good, bad = validate_rows(rows, {"age": {"required": True, "type": int,
                                             "min": 0, "max": 120}})
    assert len(good) == 1 and len(bad) == 2
    assert "_errors" in bad[0]


def test_load_sqlite_roundtrip():
    rows = [{"id": 1, "name": "Asha"}, {"id": 2, "name": "Bhavin"}]
    db = _write("")
    n = load_sqlite(rows, db, "people")
    assert n == 2
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM people").fetchone()[0] == 2
    con.close()


def test_load_csv_roundtrip():
    out = _write("")
    load_csv([{"a": 1, "b": 2}], out)
    assert extract_csv(out) == [{"a": "1", "b": "2"}]


def test_retry_eventually_succeeds():
    calls = {"n": 0}

    @retry(times=3, delay=0, exceptions=(ValueError,))
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("not yet")
        return "ok"

    assert flaky() == "ok" and calls["n"] == 3


def test_full_pipeline_end_to_end():
    csv_path = _write("id,price,qty\n1,10,2\n1,10,2\n2,5,oops\n3,,4\n")
    db = _write("")
    report = (Pipeline("sales")
              .extract(lambda: extract_csv(csv_path))
              .transform(lambda rows: cast_types(rows, {"id": int, "price": float, "qty": int}))
              .transform(lambda rows: drop_nulls(rows, ["price"]))        # drops id=3
              .transform(lambda rows: deduplicate(rows, ["id"]))          # drops dup id=1
              .transform(lambda rows: derive(rows, "total",
                         lambda r: (r["price"] or 0) * (r["qty"] or 0)))
              .validate({"total": {"required": True, "type": float, "min": 0}})
              .load(lambda rows: load_sqlite(rows, db, "sales"))
              .run())
    assert report["extracted"] == 4
    assert report["after_transform"] == 2          # id=1 (deduped) and id=2
    assert report["loaded"] + report["quarantined"] == 2
    assert report["loaded"] == 2                    # id=1 total=20, id=2 total=0 (qty None->0)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS {name}")
    print("All PyFlow tests passed.")
