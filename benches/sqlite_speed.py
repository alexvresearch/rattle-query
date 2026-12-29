"""The same tables and queries as speed.rt, in SQLite in memory. Prints milliseconds, the best of five."""
import sqlite3, time

MASK = (1 << 64) - 1
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE sales (id INTEGER, key INTEGER, amount INTEGER, name TEXT)")
db.execute("CREATE TABLE labels (key INTEGER, label TEXT)")
seed, rows = 1, []
for row in range(1_000_000):
    seed = (seed * 6364136223846793005 + 1442695040888963407) & MASK
    draw = seed >> 33
    rows.append((row, draw % 1000, draw % 100_000 - 50_000, f"name {draw % 100}"))
db.executemany("INSERT INTO sales VALUES (?, ?, ?, ?)", rows)
db.executemany("INSERT INTO labels VALUES (?, ?)", [(key, f"label {key % 7}") for key in range(1000)])
queries = [
    ("filter and count", "SELECT COUNT(*) FROM sales WHERE amount > 0 AND key < 500"),
    ("project", "SELECT id, amount * 2 + key FROM sales WHERE amount > 0"),
    ("group by integer", "SELECT key, SUM(amount), COUNT(*) FROM sales GROUP BY key"),
    ("group by text", "SELECT name, SUM(amount) FROM sales GROUP BY name"),
    ("join and group", "SELECT label, SUM(amount) FROM sales JOIN labels ON sales.key = labels.key GROUP BY label"),
    ("top ten", "SELECT id, amount FROM sales ORDER BY amount DESC, id LIMIT 10"),
    ("sort", "SELECT id FROM sales ORDER BY amount, id"),
    ("in a subquery", "SELECT COUNT(*) FROM sales WHERE key IN (SELECT key FROM labels WHERE label = 'label 3')"),
    ("distinct", "SELECT DISTINCT key, name FROM sales"),
    ("running total", "SELECT SUM(amount) OVER (ORDER BY id) FROM sales"),
    ("total per group", "SELECT SUM(amount) OVER (PARTITION BY key, name) FROM sales"),
]
for name, sql in queries:
    best = float("inf")
    for _ in range(5):
        start = time.perf_counter()
        answer = db.execute(sql).fetchall()
        best = min(best, (time.perf_counter() - start) * 1000)
    print(f"{name:<18} {best:8.0f} ms {len(answer):8} rows")
