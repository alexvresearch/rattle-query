# Benchmarks

[Latest comparison · Evaluating simple expressions without a stack](workload-expressions.md)

[Previous comparison · Reusing the expression stack](workload-stack.md)

See the [quarterly retail revenue report](workload.md) for a three-table
comparison with SQLite that checks every result row.

## Single-query timings

One million rows, times in milliseconds on one core. Lower is faster.

| Query | Rows returned | Rattle | SQLite | Rattle / SQLite |
| --- | ---: | ---: | ---: | ---: |
| Filter and count | 1 | 77 | 46 | 1.7 |
| Calculate two columns | 499,603 | 86 | 234 | 0.37 |
| Group by integer | 1,000 | 247 | 309 | 0.8 |
| Group by text | 100 | 255 | 370 | 0.69 |
| Join and group | 7 | 289 | 544 | 0.53 |
| Sort and keep ten rows | 10 | 109 | 68 | 1.6 |
| Sort all rows | 1,000,000 | 372 | 596 | 0.62 |
| `IN` with a subquery of 143 values | 1 | 52 | 107 | 0.49 |
| Distinct pairs | 1,000 | 152 | 165 | 0.92 |
| Running total | 1,000,000 | 309 | 963 | 0.32 |
| Total of each group on every row | 1,000,000 | 498 | 1,103 | 0.45 |

Measured on `main` on 28 December 2026, the last two rows a day later. Each time is the best of five runs.
Both programs make the same tables and read
the whole answer into memory. SQLite's times include turning rows into Python
objects, which matters most for the two queries with many rows. They ran in
Linux x86-64 Docker under Rosetta on an Apple M4 Pro, with SQLite 3.46.1 and
Python 3.12.16. Translation can affect each of them differently, so expect
other ratios on an x86-64 machine.

## Memory

The most memory each query adds to one million rows of three integers and a
text. Before is
[0ce6f80](https://github.com/alexvresearch/rattle-query/tree/0ce6f80). After it,
sorts and comparisons borrow the cells.

| Query | Before, MiB | After, MiB |
| --- | ---: | ---: |
| Filter and count | 61 | 13 |
| Sort all rows | 374 | 189 |
| Distinct pairs | 275 | 160 |
| Return two columns | 168 | 99 |

Each query ran in a new process. The figures are the rise in `VmHWM` while it
ran, so they include its answer.

## Reproduce

```sh
./run benches/speed.rt
docker run --rm -i --platform linux/amd64 --cpus 1 python:3.12-slim python - < benches/sqlite_speed.py
```
