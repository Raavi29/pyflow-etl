"""End-to-end PyFlow demo (no external data needed).

Generates a small 'sales' CSV with some messy rows, runs a full pipeline, and
prints the run report. Run:  python data-engineering/pyflow/run_demo.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))

from pyflow import Pipeline
from pyflow.extractors import extract_csv
from pyflow.loaders import load_sqlite
from pyflow.transformers import cast_types, deduplicate, derive, drop_nulls

SAMPLE = """order_id,product,price,qty
1,Phone,20000,1
1,Phone,20000,1
2,Laptop,60000,1
3,Novel,500,oops
4,Laptop,,2
"""


def main():
    tmp = tempfile.mkdtemp(prefix="pyflow_demo_")
    csv_path = os.path.join(tmp, "sales.csv")
    db_path = os.path.join(tmp, "warehouse.db")
    with open(csv_path, "w") as f:
        f.write(SAMPLE)

    report = (Pipeline("sales_demo")
              .extract(lambda: extract_csv(csv_path))
              .transform(lambda r: cast_types(r, {"order_id": int,
                                                   "price": float, "qty": int}))
              .transform(lambda r: drop_nulls(r, ["price"]))     # drop order 4
              .transform(lambda r: deduplicate(r, ["order_id"])) # drop dup order 1
              .transform(lambda r: derive(r, "revenue",
                         lambda x: (x["price"] or 0) * (x["qty"] or 0)))
              .validate({"revenue": {"required": True, "type": float, "min": 0}})
              .load(lambda r: load_sqlite(r, db_path, "sales"))
              .run())

    print("\nRun report:")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print(f"\nWarehouse written to: {db_path}")


if __name__ == "__main__":
    main()
