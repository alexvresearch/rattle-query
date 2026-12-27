"""Mirror the retail report in workload.rt using in-memory SQLite."""

import sqlite3
import sys
from time import perf_counter_ns

REPORT = """
    SELECT region, category, COUNT(*), SUM(qty), SUM(qty * cents) AS revenue
    FROM sales
    JOIN stores ON sales.store_id = stores.id
    JOIN products ON sales.sku = products.id
    WHERE sale_day >= 90 AND settled = 1
    GROUP BY region, category
    HAVING COUNT(*) >= 80
    ORDER BY revenue DESC, region, category
"""


def describe():
    return {
        "peer": "SQLite",
        "version": sqlite3.sqlite_version,
        "python": sys.version.split()[0],
        "rows": {"sales": 100_000, "stores": 128, "products": 2048},
        "options": "in-memory, dimension primary keys, cached statement, fetchall",
    }


def setup():
    pass


def sales():
    seed = 1
    for _ in range(100_000):
        seed = (seed * 6364136223846793005 + 1442695040888963407) % (1 << 64)
        yield (
            seed >> 57,
            (seed >> 46) % 2048,
            (seed >> 30) % 65536 % 180,
            1 + (seed >> 22) % 4,
            int((seed >> 14) % 16 != 0),
        )


def peer():
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
            CREATE TABLE sales(store_id INTEGER, sku INTEGER, sale_day INTEGER,
                               qty INTEGER, settled INTEGER);
            CREATE TABLE stores(id INTEGER PRIMARY KEY, region INTEGER);
            CREATE TABLE products(id INTEGER PRIMARY KEY, category INTEGER, cents INTEGER);
        """)
        db.executemany("INSERT INTO stores VALUES (?, ?)", ((i, i % 16) for i in range(128)))
        db.executemany(
            "INSERT INTO products VALUES (?, ?, ?)",
            ((i, i % 32, 199 + (i * 37 % 400) * 25) for i in range(2048)),
        )
        db.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?)", sales())
        db.commit()
        db.execute(REPORT).fetchall()

        start = perf_counter_ns()
        rows = db.execute(REPORT).fetchall()
        elapsed = perf_counter_ns() - start
        return elapsed, rows
    finally:
        db.close()


def check(lines, expected):
    if not expected or len(lines) != len(expected):
        raise ValueError(f"expected {len(expected)} report rows, received {len(lines)}")
    for i, (line, row) in enumerate(zip(lines, expected)):
        if line != "".join(f" {value}" for value in row):
            raise ValueError(f"row {i}: expected {row}, received {line!r}")
    return {"groups": len(lines), "integer_cells": len(lines) * 5}
