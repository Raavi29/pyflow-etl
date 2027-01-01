"""The e-commerce pipeline: messy CSVs in, a clean SQLite warehouse out.

Customers are loaded first; the order pipeline then rejects any order whose
customer is not on file, so referential integrity is enforced at the gate rather
than hoped for. Everything that fails a rule is quarantined with its reason.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from winnow import Pipeline
from winnow.analytics import run_analytics
from winnow.extractors import extract_csv
from winnow.loaders import load_sqlite
from winnow.transformers import cast_types, deduplicate

STATES = {"KA", "MH", "DL", "TN"}
CATEGORIES = {"electronics", "books", "home", "toys"}
DATE = r"\d{4}-\d{2}-\d{2}"


@dataclass
class Result:
    customers: dict
    orders: dict
    analytics: list


def run(data_dir: str | Path, db_path: str, quarantine_dir: str | Path) -> Result:
    data_dir = Path(data_dir)
    qdir = Path(quarantine_dir)
    qdir.mkdir(parents=True, exist_ok=True)

    # 1) customers
    cust = (
        Pipeline("customers")
        .extract(lambda: extract_csv(str(data_dir / "customers_raw.csv")))
        .transform(lambda rows: cast_types(rows, {"customer_id": int}))
        .transform(lambda rows: deduplicate(rows, ["customer_id"]))
        .validate({
            "customer_id": {"required": True, "type": int},
            "name": {"required": True},
            "state": {"required": True, "choices": STATES},
        })
        .load(lambda rows: load_sqlite(rows, db_path, "customers"))
    )
    cust_report = cust.run()
    cust.dump_quarantine(str(qdir / "customers.csv"))

    valid_ids = {r["customer_id"] for r in extract_valid(db_path, "customers", "customer_id")}

    # 2) orders — rejects unknown categories, bad dates, bad money, and any
    #    order whose customer was not loaded above.
    orders = (
        Pipeline("orders")
        .extract(lambda: extract_csv(str(data_dir / "orders_raw.csv")))
        .transform(lambda rows: cast_types(rows, {"order_id": int, "customer_id": int, "amount": float}))
        .transform(lambda rows: deduplicate(rows, ["order_id"]))
        .validate({
            "order_id": {"required": True, "type": int},
            "customer_id": {"required": True, "type": int, "check": lambda v: v in valid_ids},
            "order_date": {"required": True, "pattern": DATE},
            "category": {"required": True, "choices": CATEGORIES},
            "amount": {"required": True, "type": float, "min": 0},
        })
        .load(lambda rows: load_sqlite(rows, db_path, "orders"))
    )
    orders_report = orders.run()
    orders.dump_quarantine(str(qdir / "orders.csv"))

    analytics = run_analytics(db_path, Path(__file__).resolve().parent.parent / "sql" / "analytics.sql")
    return Result(cust_report, orders_report, analytics)


def extract_valid(db_path: str, table: str, col: str) -> list[dict]:
    import sqlite3
    con = sqlite3.connect(db_path)
    try:
        rows = con.execute(f'SELECT "{col}" FROM "{table}"').fetchall()
    finally:
        con.close()
    return [{col: r[0]} for r in rows]
