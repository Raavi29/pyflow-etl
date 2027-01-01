"""Generate the raw, deliberately-messy CSVs winnow cleans. Deterministic (seeded).

Run:  python data/make_data.py
Writes data/customers_raw.csv and data/orders_raw.csv, each salted with the kinds
of defects a real extract carries: blanks, bad types, out-of-range values,
unknown categories, duplicates and broken references.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATES = ["KA", "MH", "DL", "TN"]
CATEGORIES = ["electronics", "books", "home", "toys"]
NAMES = ["Asha", "Mina", "Ravi", "Neel", "Priya", "Sana", "Arjun", "Devi",
         "Kiran", "Meera", "Vikram", "Leela"]


def main() -> None:
    rng = random.Random(42)

    # --- customers: 12 good, plus a few defects ---
    customers = [[i, NAMES[i - 1], rng.choice(STATES)] for i in range(1, 13)]
    customers.append([13, "", "KA"])          # missing name
    customers.append([14, "Tara", ""])        # missing state
    customers.append([3, "Ravi", "MH"])       # duplicate id (kept: first wins)
    customers.append(["x9", "Omar", "DL"])    # non-integer id
    with (HERE / "customers_raw.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "name", "state"])
        w.writerows(customers)

    # --- orders: a clean spine across three months, then defects ---
    orders = []
    oid = 1000
    for month in ("2026-10", "2026-11", "2026-12"):
        for _ in range(12):
            oid += 1
            day = rng.randint(1, 28)
            orders.append([oid, rng.randint(1, 12),
                           f"{month}-{day:02d}",
                           rng.choice(CATEGORIES),
                           round(rng.uniform(50, 900), 2)])

    oid += 1
    orders.append([oid, 2, "2026-11-05", "electronics", -120.0])     # negative amount
    oid += 1
    orders.append([oid, "", "2026-11-06", "books", 210.0])           # missing customer
    oid += 1
    orders.append([oid, 4, "06/11/2026", "home", 300.0])             # bad date format
    oid += 1
    orders.append([oid, 5, "2026-11-07", "jewellery", 180.0])        # unknown category
    oid += 1
    orders.append([oid, 6, "2026-11-08", "toys", "NA"])              # non-numeric amount
    oid += 1
    orders.append([oid, 999, "2026-11-09", "books", 95.0])           # customer not on file
    dup = orders[0][:]
    orders.append(dup)                                      # duplicate order_id

    with (HERE / "orders_raw.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "customer_id", "order_date", "category", "amount"])
        w.writerows(orders)

    print(f"wrote {len(customers)} customer rows and {len(orders)} order rows")


if __name__ == "__main__":
    main()
