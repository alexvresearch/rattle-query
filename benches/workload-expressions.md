# Evaluating simple expressions without a stack

The [row evaluator](../src/rows.rt) can now evaluate a single step
or a simple binary expression without allocating a stack for each row.
A join condition such as `sales.store_id = stores.id` reads each operand
independently. The comparison receives both values directly. Nested
expressions still use the [expression stack](workload-stack.md).

## Quarterly retail revenue

Each row reports the median and range of seven rounds of the
[same workload](workload.md). Time changes are relative to the
[previous revision](https://github.com/alexvresearch/rattle-query/tree/3330f9af82026e76249853edabfe81ab0b01fd40).

| Run | Before (ms) | After (ms) | SQLite (ms) | Time change |
| --- | ---: | ---: | ---: | ---: |
| First | 39.890 (38.735–42.018) | 36.240 (34.621–37.181) | 49.508 (47.374–52.126) | -9.2% |
| Repeat | 39.348 (37.996–41.998) | 35.546 (34.332–37.344) | 48.534 (45.609–50.049) | -9.7% |

The new build took less time in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-expressions.json) · [Driver](revisions.py)

The report joins 100,000 sales to 128 stores and 2,048 products.
All 2,320 integers across 464 ordered groups matched in-memory SQLite.
The timing includes the [join and NaN fixes](../CHANGELOG.md) in the
same revision. It measures the complete report. Its keys are integers.

## Join coverage

The [join tests](../tests/join_keys.rt) exercise two other cases.
A second `USING (id)` can look up the first non-null key from earlier
tables. Comparing integer and float columns uses the same rounding
as the equality operator. Each query can join 20,000 distinct keys
under a limit of 20,000 candidate pairs per join. Repeated keys
still consume the [pair budget](../API.md#run-a-query).

## Reproduction

Build `./run build-workload` in each checkout using the
[workload instructions](workload.md). From this checkout run
`python3 benches/revisions.py /path/to/before /path/to/after` with
the two executables and the same Python dependencies.

On 28 December 2026 we used translated x86-64 Linux containers on an
Apple M4 Pro with eight virtual CPUs. The driver discards a warmup
round, rotates program order and starts each round in a fresh process.
It checks that the two builds print identical results and compares
them against the reference. We ran the proofs separately from the
`-O3 --unproved` timing builds. Results apply to this workload and host.
