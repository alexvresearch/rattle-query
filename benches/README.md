# Benchmarks

[Latest comparison · Evaluating simple expressions without a stack](workload-expressions.md)

[Previous comparison · Reusing the expression stack](workload-stack.md)

See the [quarterly retail revenue report](workload.md) for a three-table
comparison with SQLite that checks every result row.

## Single-query timings

One million rows, times in milliseconds on one core. Lower is faster.

| Query | Rows returned | Rattle | SQLite | Rattle / SQLite |
| --- | ---: | ---: | ---: | ---: |
| Filter and count | 1 | 174 | 46 | 3.8 |
| Calculate two columns | 499,603 | 170 | 232 | 0.73 |
| Group by integer | 1,000 | 291 | 295 | 0.99 |
| Group by text | 100 | 309 | 360 | 0.86 |
| Join and group | 7 | 398 | 520 | 0.77 |
| Sort and keep ten rows | 10 | 1243 | 71 | 18 |
| Sort all rows | 1,000,000 | 1211 | 583 | 2.1 |
| `IN` with a subquery of 143 values | 1 | 1307 | 99 | 13 |
| Distinct pairs | 1,000 | 227 | 158 | 1.4 |

Each time is the best of five runs. Both programs make the same tables and read
the whole answer into memory. SQLite's times include turning rows into Python
objects, which matters most for the two queries with many rows. They ran in
Linux x86-64 Docker under Rosetta on an Apple M4 Pro, with SQLite 3.46.1 and
Python 3.12.16. Translation can affect each of them differently, so expect
other ratios on an x86-64 machine.

## Reproduce

```sh
./run benches/speed.rt
docker run --rm -i --platform linux/amd64 --cpus 1 python:3.12-slim python - < benches/sqlite_speed.py
```
