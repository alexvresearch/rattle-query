# Roadmap

[SQLite](https://www.sqlite.org/lang.html) and
[DuckDB](https://duckdb.org/docs/stable/sql/introduction) are the reference for
what a complete `SELECT` covers.

## Available today

| Area | Supported | Limits |
| --- | --- | --- |
| Inline rows on `main` (unreleased) | [`VALUES`](docs/README.md#inline-rows) with expressions, parameters and subqueries | One width for all rows and one kind per column |
| Joins | Inner, left, right, full and cross, with `ON` or `USING` | No `NATURAL` |
| Groups | `GROUP BY`, `HAVING`, `DISTINCT`, `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `FILTER` | No `ROLLUP` or `GROUPING SETS` |
| Groups on `main` (unreleased) | [`BOOL_AND` and `BOOL_OR`](docs/README.md#aggregates) with `DISTINCT` and `FILTER` | Boolean inputs only |
| Windows on `main` (unreleased) | [Running and rolling aggregates](docs/README.md#running-and-rolling-totals) over explicit `ROWS` frames | Current and preceding rows only. No `DISTINCT` or `FILTER` |
| Windows on `main` (unreleased) | [`LAG` and `LEAD`](docs/README.md#previous-and-next-values) with per-row offsets and defaults | Same window clauses as rankings. No negative offsets |
| Rankings on `main` (unreleased) | [`ROW_NUMBER`, `RANK` and `DENSE_RANK`](docs/README.md#window-rankings) | Standalone `SELECT` items. One partition expression and one order expression |
| Common table expressions on `main` (unreleased) | [`WITH name(columns) AS (query)`](docs/README.md#name-the-columns-of-a-common-table-expression) | One distinct name per output column |
| Subqueries | `WITH`, `IN`, `EXISTS`, in `FROM`, as one value | An inner query can't use the outer row. No `WITH RECURSIVE` |
| Sets | `UNION`, `UNION ALL`, `INTERSECT`, `EXCEPT` | No `INTERSECT ALL` or `EXCEPT ALL` |
| Types | 64-bit integers and floats, text, booleans | No dates or decimals |
| Text on `main` (unreleased) | [Find text with `INSTR`](docs/README.md#functions) and trim character sets with `TRIM`, `LTRIM` and `RTRIM` | Exact character matches |
| Patterns on `main` (unreleased) | [`LIKE` and `ILIKE` with `ESCAPE`](docs/README.md#literal-wildcards) | One Unicode code point as the escape |
| Speed on `main` (unreleased) | [Bounded ordering for small pages](docs/README.md#order) | Up to 16 positions including the offset. Still builds all sort keys |
| Speed on `main` (unreleased) | [Indexed `IN` and `NOT IN` subqueries](docs/README.md#subqueries) | Small nonnegative integer IDs |
| Speed | Joins on equal columns use an index | One thread. See the [benchmarks](benches/README.md) |

## Next

1. Extend indexed `IN (SELECT …)` to sparse integer and text keys, and extend bounded ordering to larger pages.
2. Multiple window keys, `FOLLOWING` bounds and incremental running aggregates.
3. Dates and timestamps.
4. Subqueries that use the outer row.
5. More functions and aggregates.
6. A proof that a join on equal columns gives the same rows as testing every pair.

## Not planned

Tables on disk, `INSERT`, `UPDATE` and transactions. This library answers
questions about tables that a program already has in memory.
