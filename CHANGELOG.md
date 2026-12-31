# Changelog

## Unreleased

- [`TRY_CAST`](docs/README.md) gives `NULL` for text or a number that doesn't fit, where `CAST` is an error.
- [`GROUP BY CUBE`](docs/README.md#subtotals) groups by every choice of its keys.
- [`MEDIAN`, `QUANTILE_CONT`, `VAR_SAMP`, `VAR_POP`, `STDDEV_SAMP`, `STDDEV_POP` and `STRING_AGG`](docs/README.md#aggregates),
  with the names `VARIANCE`, `STDDEV` and `GROUP_CONCAT` too.
- [Calendar intervals](docs/README.md#calendar-intervals), as in `starts + INTERVAL 1 MONTH`, which keep to the
  last day of a shorter month.
- [`UNION BY NAME`](docs/README.md#union-by-name) and `UNION ALL BY NAME` match columns by name and fill gaps with nulls.
- [`GROUPS` frames](docs/README.md#running-and-rolling-totals) count tied rows as one, `RANGE` frames reach over a
  distance such as seven days, and `EXCLUDE` leaves out the current row, its ties or both.

## 0.3.0

This release changes public types. If you match every `Kind`, `Cell` or
`Problem`, or build `Limits` by hand, add the new cases and fields below.

- [`WITH RECURSIVE`](docs/README.md#recursive-queries) for trees, graphs and
  series, with at most 1000 rounds unless you set `max_rounds`. `Limits` has that
  new field, and `Problem` has the new variants `TooManyRounds` and `Recursion`.

- [Window functions](docs/README.md#window-rankings) take several `PARTITION BY`
  and `ORDER BY` keys. An aggregate with `OVER` no longer needs a
  [`ROWS` frame](docs/README.md#running-and-rolling-totals), and running totals
  take linear time.

- [Exact decimals](docs/README.md#decimals) with `DECIMAL` literals, columns and
  casts, `ROUND(value, digits)` and exact sums. `Kind` and `Cell` each have the
  new variant `Decimal`.

- [Dates and UTC times](docs/README.md#dates-and-times): `DATE` and `TIMESTAMP`
  literals and casts, day arithmetic, `EXTRACT` and `DATE_TRUNC`. `Kind` has two
  new variants, `Cell` has two and `Problem` has `UnknownPart`. If you match
  every `Cell`, add arms for `Cell::Date` and
  `Cell::Timestamp`, as [dates.rt](examples/dates.rt) does. `cell.to_text()`
  works for both.

- [Subqueries can use the row around them](docs/README.md#subqueries), as a
  value and in `IN` and `EXISTS`. Before, these gave `UnknownColumn`.

- [Limits](docs/README.md#limits) for the rows of intermediate results and the
  runs of subqueries, with `run_within`. `run` works as before. `Problem` has
  the new variant `TooManyRuns`.

- Subtotals with [`ROLLUP`, `GROUPING SETS` and `GROUPING`](docs/README.md#subtotals).

- [`INTERSECT ALL` and `EXCEPT ALL`](docs/README.md#set-operations) count the
  copies of a row.

- Sorting a million rows takes about a third of the time and half the memory.
  `DISTINCT`, filters and plain queries also copy less. The answers, their order
  and the errors stay the same. See the [benchmarks](benches/README.md).

- `ORDER BY` with any `LIMIT` sorts [only the rows of the page](docs/README.md#order).
  0.2.0 did so for up to 16 positions.

- `IN` and `NOT IN` subqueries [use an index](docs/README.md#subqueries) for all
  integers and text. 0.2.0 had one for small integers from zero up.

## 0.2.0

- **Fixed.** NaN in float columns, parameters and casts is now SQL `NULL`,
  including in comparisons, groups and joins. In 0.1.0 a NaN could give wrong
  rows, so please update.

- Compute [running and rolling aggregates](docs/README.md#running-and-rolling-totals)
  with explicit `ROWS` frames over preceding, current and following rows. An empty
  frame gives zero for a count and null for a sum.

- Compare a row with [earlier or later values](docs/README.md#previous-and-next-values)
  using `LAG` and `LEAD`. An existing null stays null even when you supply
  a default for missing rows.

- [Rank rows within partitions](docs/README.md#window-rankings) with
  `ROW_NUMBER()`, `RANK()` and `DENSE_RANK()` as standalone `SELECT` items.
  If you match every `Problem` variant, add cases for `MisplacedWindow`
  and `WindowSyntax`.

- Keep a [bounded prefix](docs/README.md#order) for `ORDER BY` when
  `LIMIT` plus `OFFSET` is at most 16 and the input is longer. Ties keep
  their input order.

- [Index small integer IDs](docs/README.md#subqueries) for `IN` and
  `NOT IN` subqueries. Prepared queries rebuild the index on each run.

- [Name the columns of a common table expression](docs/README.md#name-the-columns-of-a-common-table-expression)
  with `WITH places(id, station) AS (VALUES …)`. The names apply to the
  completed result and work with `SELECT` and set operations too.

- Create [inline tables](docs/README.md#inline-rows) with `VALUES` in a
  standalone query, subquery, join, set operation or `WITH` clause. Prepared
  queries infer column kinds again for each set of parameter values.

- Match [literal wildcards](docs/README.md#literal-wildcards) with `LIKE`
  and `ILIKE` using `ESCAPE`. If you match every `Problem` variant,
  add a case for `InvalidEscape`. Use `AS escape` for a column alias
  immediately after a pattern.

- [`BOOL_AND` and `BOOL_OR`](docs/README.md#aggregates) summarize boolean
  expressions across rows. They skip nulls and return null if no values remain.

- The [DataFrame example](README.md#reuse-an-invoice-report-on-a-dataframe-batch)
  reports unsupported columns and mismatched cells, checks nullable round trips
  and runs a prepared invoice report with two minimum counts.

- Find the first occurrence of a substring with [`INSTR`](docs/README.md#functions).
  Positions count Unicode characters from 1. A missing substring gives 0.

- Use the join index for repeated `USING` columns and for equality between
  integer and float columns. The [pair limit](API.md#run-a-query) still
  applies to duplicate keys and other candidates in a matching bucket.

- Evaluate a single step or two independent operands and a binary operator
  without allocating an expression stack for each row.

- Reuse the stack when evaluating a [row expression](benches/workload-stack.md).
  Nested calls can borrow their arguments before replacing them with the result.

- `TRIM`, `LTRIM` and `RTRIM` now accept a second text argument listing the
  characters to remove. One argument still trims spaces.

## 0.1.0

The first release.

- Run `SELECT` with joins, groups, subqueries, set operations and ordering
  on tables in memory. The [SQL guide](docs/README.md) lists all of it.
- Parse once with `Statement` and run with other values in place of each `?`.
- Every error names its problem and the byte in the SQL text.
- Every function has a proved contract.

This replaces the earlier functions on `main`, such as `parse_projection`,
`execute` and `equijoin`. One call to `query` now does what they did.
