import sqlite3
import tempfile
from pathlib import Path

import pytest

from winnow.analytics import parse_queries, run_analytics
from winnow.validators import summarize_errors, validate_rows, write_quarantine

REPO = Path(__file__).resolve().parent.parent


def test_validate_pattern_and_check():
    rules = {
        "d": {"required": True, "pattern": r"\d{4}-\d{2}-\d{2}"},
        "n": {"type": int, "check": lambda v: v > 0},
    }
    good, bad = validate_rows(
        [{"d": "2026-01-02", "n": 5}, {"d": "02/01/2026", "n": -1}], rules)
    assert len(good) == 1
    assert len(bad) == 1
    reasons = " ".join(bad[0]["_errors"])
    assert "does not match" in reasons
    assert "failed the check" in reasons


def test_summarize_errors_counts_reasons():
    bad = [{"_errors": ["a: bad", "b: bad"]}, {"_errors": ["a: bad"]}]
    assert summarize_errors(bad) == [("a: bad", 2), ("b: bad", 1)]


def test_write_quarantine(tmp_path):
    bad = [{"id": 1, "x": "z", "_errors": ["x: bad", "id: bad"]}]
    out = tmp_path / "q.csv"
    assert write_quarantine(bad, str(out)) == 1
    text = out.read_text()
    assert "_errors" in text.splitlines()[0]
    assert "x: bad; id: bad" in text


def test_parse_queries_splits_on_marker():
    sql = "-- preamble\n-- @name: one\nSELECT 1;\n-- @name: two\nSELECT 2;\n"
    qs = parse_queries(sql)
    assert [n for n, _ in qs] == ["one", "two"]
    assert qs[0][1] == "SELECT 1"


@pytest.fixture(scope="module")
def ran():
    from pipelines.ecommerce import run
    with tempfile.TemporaryDirectory() as d:
        db = str(Path(d) / "shop.db")
        res = run(REPO / "data", db, Path(d) / "q")
        yield res, db, d


def test_pipeline_quarantines_the_injected_defects(ran):
    res, _, _ = ran
    assert res.customers["quarantined"] == 3
    assert res.orders["quarantined"] == 6   # the six bad order rows
    # the duplicate order and duplicate customer are dropped as duplicates, not quarantined
    assert res.orders["after_transform"] == res.orders["extracted"] - 1
    assert res.customers["after_transform"] == res.customers["extracted"] - 1


def test_orders_referencing_unknown_customers_are_rejected(ran):
    res, _, _ = ran
    reasons = dict(res.orders["quarantine_reasons"])
    assert any("failed the check" in r for r in reasons)   # customer 999 not on file


def test_only_clean_rows_reach_the_warehouse(ran):
    res, db, _ = ran
    con = sqlite3.connect(db)
    try:
        n_orders = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        min_amount = con.execute("SELECT MIN(amount) FROM orders").fetchone()[0]
        orphans = con.execute(
            "SELECT COUNT(*) FROM orders o LEFT JOIN customers c "
            "ON c.customer_id = o.customer_id WHERE c.customer_id IS NULL").fetchone()[0]
    finally:
        con.close()
    assert n_orders == res.orders["valid"]
    assert min_amount >= 0          # no negative amounts got through
    assert orphans == 0             # every loaded order has a real customer


def test_analytics_run_over_loaded_data(ran):
    res, db, _ = ran
    names = [n for n, _, _ in res.analytics]
    assert "monthly revenue with month-over-month growth" in names
    # re-running analytics gives the same shape
    again = run_analytics(db, REPO / "sql" / "analytics.sql")
    assert len(again) == len(res.analytics)
