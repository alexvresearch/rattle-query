# SQL guide

[Installation](install.md) · [API reference](../API.md) · [Roadmap](../ROADMAP.md)

One query with an optional semicolon at the end. Words of the language work in
any case. So do names, whether quoted or not. Quote a name with `"` if it is
also a word of the language or has a space in it. Comments start with `--` or
stand between `/*` and `*/`.

```sql
WITH name AS (query), …
SELECT [DISTINCT] expression [AS name], …
FROM table [AS name] [JOIN …]
WHERE condition
GROUP BY expression, …
HAVING condition
UNION | UNION ALL | INTERSECT | EXCEPT query
ORDER BY expression [ASC | DESC] [NULLS FIRST | NULLS LAST], …
LIMIT count OFFSET count
```

## Values

| Kind | Written as |
| --- | --- |
| Integer | `42`, up to 9223372036854775807. Results that don't fit in 64 bits are errors, they never wrap |
| Float | `1.5`, `.5`, `1.5e2` |
| Text | `'it''s'` |
| Boolean | `TRUE`, `FALSE` |
| Null | `NULL` belongs to every kind |

Integers turn into floats where the two meet. Other kinds don't mix, so
`1 + 'a'` is an error before any row is read. Use `CAST(value AS kind)` with
`INTEGER`, `REAL`, `TEXT` or `BOOLEAN`.

## Operators

From the loosest to the tightest:

| Operators | Notes |
| --- | --- |
| `OR` | |
| `AND` | |
| `NOT` | |
| `=`, `<>`, `!=`, `IS`, `IS DISTINCT FROM`, `IN`, `LIKE`, `ILIKE`, `BETWEEN` | `IS` treats nulls as equal to each other |
| `<`, `<=`, `>`, `>=` | |
| `+`, `-` | |
| `*`, `/`, `%` | Two integers divide to an integer, towards zero. Dividing by zero gives null |
| `\|\|` | Joins text |

An operator with a null gives null, except that `FALSE AND NULL` is false,
`TRUE OR NULL` is true and `IS` always answers. `WHERE` keeps a row only if its condition is true.

In a `LIKE` pattern `%` stands for any text and `_` for one character. `LIKE`
tells capitals apart and `ILIKE` doesn't, for ASCII letters.

## Functions

| Functions | Result |
| --- | --- |
| `ABS`, `CEIL`, `FLOOR`, `ROUND` | The argument's kind. `ROUND` moves halves away from zero |
| `SQRT` | A float |
| `LENGTH` | The number of characters, not bytes |
| `LOWER`, `UPPER` | ASCII letters only |
| `TRIM(text [, chars])`, `LTRIM`, `RTRIM` | Remove characters from both ends, the left or the right. Defaults to spaces |
| `SUBSTR(text, start [, length])` | Characters, counted from 1. Also `SUBSTRING` |
| `REPLACE(text, old, new)` | Every `old` replaced |
| `CONCAT(a, …)` | The arguments as one text, without nulls |
| `COALESCE(a, …)` | The first argument that isn't null. Also `IFNULL` |
| `NULLIF(a, b)` | Null if both are equal, otherwise `a` |
| `GREATEST(a, …)`, `LEAST(a, …)` | The largest or smallest argument that isn't null |

On `main` (unreleased), the optional second argument lists individual Unicode
characters. Trimming stops at the first character outside the set on each
chosen side. An empty set leaves the text unchanged. Both arguments must be
text, and a null in either gives null.

```sql
SELECT TRIM(' /reports/2026/ ', ' /'), LTRIM('00042', '0'), RTRIM('café…', '…')
-- reports/2026, 42, café
```

## Aggregates

`COUNT(*)` counts rows. `COUNT`, `SUM`, `AVG`, `MIN` and `MAX` skip nulls. Without
any value `COUNT` is 0 and the others are null.

```sql
SELECT shop,
       COUNT(DISTINCT customer) AS customers,
       SUM(cents) FILTER (WHERE paid) AS received
FROM invoices
GROUP BY shop
HAVING COUNT(*) > 10
```

An output column has to be grouped or inside an aggregate. `GROUP BY` and
`ORDER BY` also take an output's name or its position, such as `ORDER BY 2`.
`HAVING` doesn't, so repeat the aggregate there.

## Joins

| Join | Rows without a match |
| --- | --- |
| `JOIN`, `INNER JOIN` | Dropped |
| `LEFT JOIN`, `RIGHT JOIN`, `FULL JOIN` | Kept from that side, with nulls |
| `CROSS JOIN` or a comma | Every pair of rows |

`ON` takes any condition. If it has `a.x = b.y` in it, the join uses an index
instead of testing every pair. `USING (x)` joins on a column that both tables
have, and the answer has that column once.

## Subqueries

```sql
SELECT name FROM people WHERE team IN (SELECT id FROM teams)
SELECT name, score - (SELECT AVG(score) FROM people) FROM people
SELECT total FROM (SELECT SUM(cents) AS total FROM invoices GROUP BY shop) AS shops
```

A subquery runs once, before the query around it, and can't use the outer row.
`IN (SELECT …)` compares each row with each value. For a long list, a join is
much faster:

```sql
SELECT name FROM people JOIN (SELECT DISTINCT id AS team FROM teams) AS known USING (team)
```

## Order

Without `ORDER BY`, groups come out in the order of their keys, and joins in
the order of the left rows. `DISTINCT` and set operations keep the first of
equal rows in its place. Nulls come first when ascending and
last when descending, unless you write `NULLS FIRST` or `NULLS LAST`. Rows that
are equal keep their order.

## Differences from SQLite

- Values of different kinds are an error. SQLite compares and adds them anyway.
- `LIKE` tells capitals apart.
- An integer sum that doesn't fit is an error, as in SQLite. So is an integer
  `+`, where SQLite turns to floats.
- A column that is neither grouped nor inside an aggregate is an error.
