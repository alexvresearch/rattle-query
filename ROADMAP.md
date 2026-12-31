# Roadmap

[SQLite](https://www.sqlite.org/lang.html) and
[DuckDB](https://duckdb.org/docs/stable/sql/introduction) are the reference for
what a complete `SELECT` covers.

## Available today

| Area | Supported | Limits |
| --- | --- | --- |
| Inline rows | [`VALUES`](docs/README.md#inline-rows) with expressions, parameters and subqueries | One width for all rows and one kind per column |
| Joins | Inner, left, right, full and cross, with `ON` or `USING` | No `NATURAL` |
| Groups | `GROUP BY`, `HAVING`, `DISTINCT`, `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `FILTER` | |
| Groups | [`ROLLUP`, `CUBE`, `GROUPING SETS` and `GROUPING`](docs/README.md#subtotals) | No mix with other keys |
| Groups | [Medians, quantiles, variances, joined text, `BOOL_AND` and `BOOL_OR`](docs/README.md#aggregates) with `DISTINCT` and `FILTER` | No `ORDER BY` inside an aggregate, and a quantile's share is a constant |
| Windows | [Running and rolling aggregates](docs/README.md#running-and-rolling-totals) up to the current row, over the whole partition or over `ROWS`, `GROUPS` and `RANGE` frames, with `EXCLUDE` | No `DISTINCT` or `FILTER` |
| Windows | [`LAG` and `LEAD`](docs/README.md#previous-and-next-values) with per-row offsets and defaults | Same window clauses as rankings. No negative offsets |
| Rankings | [`ROW_NUMBER`, `RANK` and `DENSE_RANK`](docs/README.md#window-rankings) | Standalone `SELECT` items. No named windows |
| Common table expressions | [`WITH name(columns) AS (query)`](docs/README.md#name-the-columns-of-a-common-table-expression) | One distinct name per output column |
| Recursion | [`WITH RECURSIVE`](docs/README.md#recursive-queries) with `UNION` or `UNION ALL` | One use of the name. No `ORDER BY` or `LIMIT` in it. 1000 rounds by default |
| Subqueries | `WITH`, `IN`, `EXISTS`, in `FROM`, as one value, and [with the outer row](docs/README.md#subqueries) | Not with the outer row in `FROM`, `ON` or a set operation. |
| Sets | [`UNION`, `INTERSECT` and `EXCEPT`](docs/README.md#set-operations), each with or without `ALL`, and [`UNION BY NAME`](docs/README.md#union-by-name) | The others need the same number of columns on both sides |
| Types | 64-bit integers and floats, text, booleans, [dates and UTC times](docs/README.md#dates-and-times), moved by [months and other calendar parts](docs/README.md#calendar-intervals) | No interval columns or time zones |
| Types | [Exact decimals](docs/README.md#decimals) with up to 18 digits after the point | 64-bit units. No division or average |
| Text | [Find text with `INSTR`](docs/README.md#functions) and trim character sets with `TRIM`, `LTRIM` and `RTRIM` | Exact character matches |
| Patterns | [`LIKE` and `ILIKE` with `ESCAPE`](docs/README.md#literal-wildcards) | One Unicode code point as the escape |
| Speed | [Ordering only the rows of a page](docs/README.md#order) | Still builds all sort keys |
| Speed | [Indexed `IN` and `NOT IN` subqueries](docs/README.md#subqueries) | Integers and text. Floats and booleans scan |
| Speed | Sorts, `DISTINCT` and filters [borrow the cells](benches/README.md#memory) they compare | An answer in a new order is a copy |
| Limits | [Pairs, rows, subquery runs and rounds](docs/README.md#limits) | Rows, not bytes. Each join and expression has its own |
| Speed | Joins on equal columns use an index | One thread. See the [benchmarks](benches/README.md) |

## Next

1. More functions and aggregates.
2. More window functions, and rolling frames in linear time.

## Not planned

Tables on disk, `INSERT`, `UPDATE` and transactions. This library answers
questions about tables that a program already has in memory.
