# Quarterly retail revenue

[Latest comparison · Evaluating simple expressions without a stack](workload-expressions.md)

[Previous comparison · Reusing the expression stack](workload-stack.md)

A retailer wants to rank regional product categories by revenue over the
last 90 days. Both programs generate the same 100,000 sales lines over 180
days from a fixed seed. Each line names one of 128 stores and one of 2,048
products. The stores span 16 regions and the products span 32 categories.

The report joins sales with both dimension tables, keeps settled lines from
days 90 through 179, and groups by region and category. It drops groups with
fewer than 80 qualifying lines. Each row gives the region, category, line
count, units sold and revenue in cents (quantity times catalog price, summed
over the group). Revenue sorts highest first, with region and category
ascending to break ties. The checker compares every integer in order with
SQLite, with zero tolerance. The fixture yields 464 rows.

## What the time covers

SQLite through Python's `sqlite3` provides an embedded SQL comparison that
can execute the same report in memory. Its dimension IDs are integer primary
keys for direct lookups. Rattle uses ordinary in-memory tables and builds its
join structures during execution. Neither side has a sales index.

Each side runs the report once to warm up, then times one complete execution
in nanoseconds. Rattle reuses a parsed statement and returns a table. SQLite
reuses its statement cache and returns all rows as Python tuples through
`fetchall()`, so Python conversion is included. Data generation, loading,
initial statement preparation, printing and comparison are outside the timer.

This synthetic fixture uses roughly uniform keys, fixed catalog prices and
complete dimension records. It measures a recurring in-memory report and
doesn't exercise disk reads, price history or seasonal demand.

## Local measurements

| Implementation | Median (ms) | Min–max (ms) |
| --- | ---: | ---: |
| Rattle | 44.464 | 44.163–46.236 |
| SQLite 3.46.1 | 46.422 | 45.319–48.738 |

All 2,320 integers across 464 ordered groups matched. SQLite materializes its result through the Python driver. The sample ranges overlap, so the ordering is inconclusive.

[All seven pairs and source hashes](workload.json) · [Rattle program](workload.rt) · [Reference and checks](workload.py) · [Timing driver](measure.py)

Measured on 27 December 2026 using [library revision c543154](https://github.com/alexvresearch/rattle-query/tree/c543154a323727c0323701dd8eaa9adc2cf24fe6).
An Apple M4 Pro ran Linux x86-64 containers under translation in an eight-vCPU
ARM Linux VM. These timings describe this workload and environment. Native
hardware, other inputs and different compiler settings can change the result.

The driver checks a preliminary pair and rejects missing, extra and malformed
output. It then runs seven pairs in fresh processes with one warm-up per side,
alternating which side goes first. Every pair must pass the output checks.
The library proof build ran separately. The timed program uses `-O3` and
`--unproved`. The timing harness and comparison are runtime checks.

## Reproduce the comparison

Use a Linux x86-64 environment with Python 3.12 and the repository’s usual build prerequisites. From the repository root run

```sh
set -e
mkdir -p .work/bench
./run build-workload > .work/bench/workload
chmod +x .work/bench/workload
python3.12 -B benches/measure.py .work/bench/workload
```

Append `--smoke` to the last command for a single correctness check.
