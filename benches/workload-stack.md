# Reusing the expression stack

[Latest comparison · Evaluating simple expressions without a stack](workload-expressions.md)

The [row evaluator](../src/rows.rt) used to split the arguments for
each operation into a new vector. It now reads them from the end of the
stack, truncates the stack and pushes the result. Earlier operands stay
in place. A [regression test](../tests/main.rt) nests scalar calls and
arithmetic while another operand is waiting on the stack.

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-query/tree/5fd07a6d35588c33bfc48c19962a5449fb9b9459).

| Run | Before (ms) | After (ms) | SQLite (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 44.439 (43.093–46.785) | 36.475 (36.150–37.567) | 46.095 (43.589–46.718) | 17.9% |
| Repeat | 44.052 (43.060–47.031) | 36.349 (35.691–36.785) | 45.284 (43.476–49.342) | 17.5% |

The new build took less time in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-stack.json) · [Driver](revisions.py)

The report joins 100,000 sales to 128 stores and 2,048 products.
All 2,320 integers across 464 ordered groups matched in-memory SQLite.
The ranges for the two Rattle builds are separate in both runs.
Queries that spend less time evaluating expressions may see less benefit.

## Reproduction

Build `./run build-workload` in each checkout using the
[workload instructions](workload.md). From this checkout run
`python3 benches/revisions.py /path/to/before /path/to/after` with
the two executables and the same Python dependencies.

On 27 December 2026 we used translated x86-64 Linux containers on an
Apple M4 Pro with eight virtual CPUs. The driver discards a warmup
round, rotates program order and starts each round in a fresh process.
It checks that the two builds print identical results and compares
them against the reference. We ran the proofs separately from the
`-O3 --unproved` timing builds. Results apply to this workload and host.
