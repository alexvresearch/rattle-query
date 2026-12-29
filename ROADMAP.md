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
| Groups | [`ROLLUP`, `GROUPING SETS` and `GROUPING`](docs/README.md#subtotals) | No `CUBE`, and no mix with other keys |
| Groups | [`BOOL_AND` and `BOOL_OR`](docs/README.md#aggregates) with `DISTINCT` and `FILTER` | Boolean inputs only |
| Windows | [Running and rolling aggregates](docs/README.md#running-and-rolling-totals) over explicit `ROWS` frames | No `DISTINCT` or `FILTER` |
| Windows | [`LAG` and `LEAD`](docs/README.md#previous-and-next-values) with per-row offsets and defaults | Same window clauses as rankings. No negative offsets |
| Rankings | [`ROW_NUMBER`, `RANK` and `DENSE_RANK`](docs/README.md#window-rankings) | Standalone `SELECT` items. One partition expression and one order expression |
| Common table expressions | [`WITH name(columns) AS (query)`](docs/README.md#name-the-columns-of-a-common-table-expression) | One distinct name per output column |
| Subqueries | `WITH`, `IN`, `EXISTS`, in `FROM`, as one value | An inner query can't use the outer row. No `WITH RECURSIVE` |
| Sets | [`UNION`, `INTERSECT` and `EXCEPT`](docs/README.md#set-operations), each with or without `ALL` | Both sides need the same number of columns |
| Types | 64-bit integers and floats, text, booleans | No dates or decimals |
| Text | [Find text with `INSTR`](docs/README.md#functions) and trim character sets with `TRIM`, `LTRIM` and `RTRIM` | Exact character matches |
| Patterns | [`LIKE` and `ILIKE` with `ESCAPE`](docs/README.md#literal-wildcards) | One Unicode code point as the escape |
| Speed | [Ordering only the rows of a page](docs/README.md#order) | Still builds all sort keys |
| Speed | [Indexed `IN` and `NOT IN` subqueries](docs/README.md#subqueries) | Integers and text. Floats and booleans scan |
| Speed | Joins on equal columns use an index | One thread. See the [benchmarks](benches/README.md) |

## Next

1. Multiple window keys and incremental running aggregates.
2. Dates and timestamps.
3. Subqueries that use the outer row.
4. More functions and aggregates.
5. A proof that a join on equal columns gives the same rows as testing every pair.

## Not planned

Tables on disk, `INSERT`, `UPDATE` and transactions. This library answers
questions about tables that a program already has in memory.
