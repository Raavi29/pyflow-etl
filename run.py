"""Run the e-commerce pipeline and print a report.

    python run.py                 # uses ./data, a temp db, ./quarantine
    python run.py --db shop.db
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from pipelines.ecommerce import run


def _print_stage(title: str, report: dict) -> None:
    print(f"\n{title}")
    print(f"  extracted       {report['extracted']}")
    print(f"  after transform {report['after_transform']}  (duplicates dropped here)")
    print(f"  loaded (clean)  {report['valid']}")
    print(f"  quarantined     {report['quarantined']}")
    for reason, n in report.get("quarantine_reasons", []):
        print(f"      {n:>2}x  {reason}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="winnow", description="Run the e-commerce ETL pipeline.")
    p.add_argument("--data", default="data")
    p.add_argument("--db", default=str(Path(tempfile.gettempdir()) / "winnow_shop.db"))
    p.add_argument("--quarantine", default="quarantine")
    args = p.parse_args(argv)

    result = run(args.data, args.db, args.quarantine)
    _print_stage("Customers", result.customers)
    _print_stage("Orders", result.orders)
    print(f"\nQuarantined rows written to {args.quarantine}/ (customers.csv, orders.csv)")
    print(f"Clean warehouse: {args.db}")

    print("\n--- Analytics over the clean data ---")
    for name, cols, rows in result.analytics:
        print(f"\n{name}")
        print("  " + " | ".join(cols))
        for row in rows:
            print("  " + " | ".join("" if v is None else str(v) for v in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
