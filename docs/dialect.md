# Dialect

What each query gives, the version that first gave it, and SQLite 3.49.1's answer if it differs.
SQLite writes true and false as 1 and 0, which counts as the same here. `Overflow at 27`
is the problem and the byte in the query where it shows. Rows are separated by semicolons.

[dialect.rt](../tests/dialect.rt) checks these answers. The queries read this table `t`.

| id | n | s |
| --- | --- | --- |
| 1 | 5 | Ada |
| 2 | NULL | ada |
| 3 | 5 | NULL |
| 4 | 7 | Zoë |

## Values

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT 7 / 2, -7 / 2, -7 % 2` | `3, -3, -1` | 0.1.0 | Same |
| `SELECT 7 / 2.0` | `3.5` | 0.1.0 | Same |
| `SELECT 1 / 0, 1.0 / 0` | `NULL, NULL` | 0.1.0 | Same |
| `SELECT 9223372036854775807 + 1` | `Overflow at 27` | 0.1.0 | `9.223372036854776e+18` |
| `SELECT 1 + '1'` | `WrongKind at 9` | 0.1.0 | `2` |
| `SELECT 1 = '1'` | `WrongKind at 9` | 0.1.0 | `0` |
| `SELECT 1 = 1.0` | `true` | 0.1.0 | Same |
| `SELECT CAST('12' AS INTEGER), CAST(2.7 AS INTEGER)` | `12, 2` | 0.1.0 | Same |
| `SELECT CAST('12x' AS INTEGER)` | `Cast at 7` | 0.1.0 | `12` |
| `SELECT TRY_CAST('12x' AS INTEGER), TRY_CAST('12' AS INTEGER)` | `NULL, 12` | main | Error |

## Nulls

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT NULL = NULL, NULL IS NULL` | `NULL, true` | 0.1.0 | Same |
| `SELECT NULL AND FALSE, NULL OR TRUE` | `false, true` | 0.1.0 | Same |
| `SELECT 1 NOT IN (2, NULL), 1 IN (1, NULL)` | `NULL, true` | 0.1.0 | Same |
| `SELECT n FROM t ORDER BY n` | `NULL; 5; 5; 7` | 0.1.0 | Same |
| `SELECT n FROM t ORDER BY n DESC NULLS FIRST` | `NULL; 7; 5; 5` | 0.1.0 | Same |

## Text

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT s FROM t WHERE s LIKE 'a%'` | `ada` | 0.1.0 | `Ada; ada` |
| `SELECT s FROM t WHERE s ILIKE 'a%'` | `Ada; ada` | 0.1.0 | Error |
| `SELECT '10%' LIKE '10!%' ESCAPE '!'` | `true` | 0.2.0 | Same |
| `SELECT LENGTH('Zoë'), UPPER('Zoë')` | `3, ZOë` | 0.1.0 | Same |
| `SELECT SUBSTR('Zoë', 2), SUBSTR('Zoë', -1)` | `oë, ë` | 0.1.0 | Same |
| `SELECT INSTR('Zoë', 'ë'), TRIM('ëaë', 'ë')` | `3, a` | 0.2.0 | Same |

## Dates

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT DATE '2024-02-29' + 365, DATE '2026-12-28' - DATE '2026-01-01'` | `2025-02-28, 361` | 0.3.0 | Error |
| `SELECT CAST('2026-12-28T09:30Z' AS TIMESTAMP)` | `2026-12-28 09:30:00` | 0.3.0 | `2026` |
| `SELECT EXTRACT(WEEK FROM DATE '2027-01-01'), DATE_TRUNC('quarter', DATE '2026-12-28')` | `53, 2026-10-01` | 0.3.0 | Error |
| `SELECT DATE '2024-01-31' + INTERVAL 1 MONTH, DATE '2024-03-31' - INTERVAL '1 month'` | `2024-02-29, 2024-02-29` | main | Error |
| `SELECT DATE '2024-12-31' + INTERVAL 25 HOUR` | `2025-01-01 01:00:00` | main | Error |
| `SELECT DATE '9999-12-01' + INTERVAL 1 MONTH` | `Overflow at 25` | main | Same |
| `SELECT DATE '2023-02-29'` | `Cast at 12` | 0.3.0 | Same |
| `SELECT DATE '2026-12-28' = '2026-12-28'` | `WrongKind at 25` | 0.3.0 | Same |

## Decimals

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT DECIMAL '19.99' * 3, DECIMAL '1.5' + DECIMAL '0.25'` | `59.97, 1.75` | 0.3.0 | Error |
| `SELECT DECIMAL '2.5' = DECIMAL '2.50', DECIMAL '3.00' = 3` | `true, true` | 0.3.0 | Error |
| `SELECT ROUND(DECIMAL '1.255', 2), CAST(ROUND(DECIMAL '1.255', 2) AS DECIMAL(9, 2))` | `1.260, 1.26` | 0.3.0 | Error |
| `SELECT CAST(DECIMAL '1.255' AS DECIMAL(9, 2))` | `Cast at 7` | 0.3.0 | Same |
| `SELECT DECIMAL '19.99' / 3` | `WrongKind at 23` | 0.3.0 | Same |

## Aggregates

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT COUNT(*), COUNT(n), SUM(n), AVG(n) FROM t` | `4, 3, 17, 5.666666666666667` | 0.1.0 | Same |
| `SELECT COUNT(DISTINCT n) FROM t` | `2` | 0.1.0 | Same |
| `SELECT SUM(n) FROM t WHERE id > 9` | `NULL` | 0.1.0 | Same |
| `SELECT COUNT(*) FILTER (WHERE n = 5) FROM t` | `2` | 0.1.0 | Same |
| `SELECT BOOL_AND(id > 0), BOOL_OR(n > 6) FROM t` | `true, true` | 0.2.0 | Error |
| `SELECT s, COUNT(*) FROM t GROUP BY n` | `NotGrouped at 7` | 0.1.0 | `ada, 1; Ada, 2; Zoë, 1` |
| `SELECT n, COUNT(*) FROM t GROUP BY ROLLUP (n)` | `NULL, 1; 5, 2; 7, 1; NULL, 4` | 0.3.0 | Error |

## Windows

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT id, RANK() OVER (ORDER BY n) FROM t` | `1, 2; 2, 1; 3, 2; 4, 4` | 0.2.0 | Same rows, other order |
| `SELECT id, LAG(id) OVER (ORDER BY id) FROM t` | `1, NULL; 2, 1; 3, 2; 4, 3` | 0.2.0 | Same |
| `SELECT id, SUM(id) OVER (ORDER BY id ROWS 1 PRECEDING) FROM t` | `1, 1; 2, 3; 3, 5; 4, 7` | 0.2.0 | Same |
| `SELECT id, SUM(id) OVER (ORDER BY n) FROM t` | `1, 6; 2, 2; 3, 6; 4, 10` | 0.3.0 | Same rows, other order |
| `SELECT id, RANK() OVER (PARTITION BY n = 5 ORDER BY n DESC, id) FROM t` | `1, 1; 2, 1; 3, 2; 4, 1` | 0.3.0 | Same rows, other order |
| `SELECT id, COUNT(*) OVER (ORDER BY n GROUPS 1 PRECEDING) FROM t` | `1, 3; 2, 1; 3, 3; 4, 3` | main | Same rows, other order |
| `SELECT id, SUM(id) OVER (ORDER BY n RANGE CURRENT ROW EXCLUDE TIES) FROM t` | `1, 1; 2, 2; 3, 3; 4, 4` | main | Same rows, other order |
| `SELECT id, SUM(id) OVER (ORDER BY id ROWS UNBOUNDED PRECEDING EXCLUDE CURRENT ROW) FROM t` | `1, NULL; 2, 1; 3, 3; 4, 6` | main | Same |
| `SELECT id, SUM(id) OVER (ORDER BY id RANGE 1 PRECEDING) FROM t` | `1, 1; 2, 3; 3, 5; 4, 7` | main | Same |

## Sets

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT n FROM t UNION SELECT 5` | `5; NULL; 7` | 0.1.0 | Same rows, other order |
| `SELECT n FROM t EXCEPT SELECT 7` | `5; NULL` | 0.1.0 | Same rows, other order |
| `SELECT n FROM t EXCEPT ALL SELECT 5` | `NULL; 5; 7` | 0.3.0 | Error |
| `SELECT n FROM t INTERSECT ALL SELECT 5` | `5` | 0.3.0 | Error |
| `SELECT n FROM t UNION SELECT s FROM t` | `WrongKind at 0` | 0.1.0 | `NULL; 5; 7; Ada; Zoë; ada` |
| `SELECT 1 AS a, 2 AS b UNION ALL BY NAME SELECT 3 AS c, 4 AS a` | `1, 2, NULL; 4, NULL, 3` | main | Error |

## Joins

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT a.id, b.id FROM t AS a LEFT JOIN t AS b ON a.n = b.n AND a.id < b.id` | `1, 3; 2, NULL; 3, NULL; 4, NULL` | 0.1.0 | Same |
| `SELECT id FROM t AS a JOIN t AS b USING (id) WHERE a.n = 5` | `1; 3` | 0.1.0 | Same |

## Subqueries

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT (SELECT MAX(n) FROM t), EXISTS (SELECT 1 FROM t WHERE n = 6)` | `7, false` | 0.1.0 | Same |
| `SELECT (SELECT n FROM t)` | `RowCount at 7` | 0.1.0 | `5` |
| `SELECT id FROM t AS a WHERE EXISTS (SELECT 1 FROM t AS b WHERE b.n = a.n AND b.id <> a.id)` | `1; 3` | 0.3.0 | Same |
| `SELECT id, (SELECT COUNT(*) FROM t AS b WHERE b.n < a.n) FROM t AS a ORDER BY id LIMIT 2` | `1, 0; 2, 0` | 0.3.0 | Same |
| `WITH big AS (SELECT * FROM t WHERE n > 5) SELECT id FROM big` | `4` | 0.1.0 | Same |
| `WITH v(a, b) AS (VALUES (1, 'x'), (2, 'y')) SELECT b FROM v` | `x; y` | 0.2.0 | Same |

## Recursion

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n * 2 FROM r WHERE n < 9) SELECT n FROM r` | `1; 2; 4; 8; 16` | 0.3.0 | Same |
| `WITH RECURSIVE r(n) AS (SELECT 1 UNION SELECT (n + 2) % 5 FROM r) SELECT n FROM r` | `1; 3; 0; 2; 4` | 0.3.0 | Same |
| `WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT a.n FROM r AS a JOIN r AS b ON a.n = b.n) SELECT n FROM r` | `Recursion at 71` | 0.3.0 | Same |

## Pages

| Query | Answer | Since | SQLite |
| --- | --- | --- | --- |
| `SELECT id FROM t ORDER BY id DESC LIMIT 2 OFFSET 1` | `3; 2` | 0.1.0 | Same |
| `SELECT id FROM t LIMIT -1` | `Limit at 23` | 0.1.0 | `1; 2; 3; 4` |
