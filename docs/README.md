# SQL guide

[Installation](install.md) · [API reference](../API.md) · [Roadmap](../ROADMAP.md)

One query with an optional semicolon at the end. Words of the language work in
any case. So do names, whether quoted or not. Quote a name with `"` if it is
also a word of the language or has a space in it. Comments start with `--` or
stand between `/*` and `*/`.

```sql
WITH [RECURSIVE] name [(column, …)] AS (query), …
SELECT [DISTINCT] expression [AS name], …
FROM table [AS name] [JOIN …]
WHERE condition
GROUP BY expression, … | ROLLUP (expression, …) | CUBE (expression, …) | GROUPING SETS ((expression, …), …)
HAVING condition
UNION | INTERSECT | EXCEPT [ALL] query
UNION [ALL] BY NAME query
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
| Date | `DATE '2028-02-29'` |
| UTC time | `TIMESTAMP '2028-02-29 13:45:00.5'` |
| Decimal | `DECIMAL '19.99'`, exactly |
| Null | `NULL` belongs to every kind |

Integers turn into floats where the two meet. Other kinds don't mix, so
`1 + 'a'` is an error before any row is read. Use `CAST(value AS kind)` with
`INTEGER`, `REAL`, `TEXT`, `BOOLEAN`, `DATE`, `TIMESTAMP` or `DECIMAL(digits, scale)`.

A value that doesn't fit the kind is a `Cast` error. `TRY_CAST(value AS kind)` gives
`NULL` for it instead, so you can find the bad rows of an import:

```sql
SELECT id, raw FROM form WHERE raw IS NOT NULL AND TRY_CAST(raw AS INTEGER) IS NULL
```

An error inside `value`, such as an overflow, is still an error.

NaN from a column, a parameter or a cast gives SQL `NULL`, just
as it does in arithmetic. For example, `CAST('nan' AS REAL) = 1` gives
`NULL` and `CAST('nan' AS REAL) IS NULL` gives `TRUE`. NaNs group with
nulls, do not match in equality joins and do not contribute to `COUNT(x)`.
Positive and negative infinity keep their usual order.

## Inline rows

`VALUES` creates a table directly in a query.
Each parenthesized row must have the same positive number of expressions.
Rows keep their written order and duplicates. Columns are named `column1`,
`column2` and so on.

```sql
VALUES (2, 'Ben'), (1, 'Ada'), (2, 'Ben')
```

Use the table in a subquery, join, set operation or `WITH` clause. For
example, this query puts the two customers in price order.

```sql
WITH prices AS (VALUES ('Ada', 2), ('Ben', 3))
SELECT column1, column2 FROM prices ORDER BY column2
```

For a reusable fixture, parse `VALUES (?, NULL), (?, NULL)` once with
[`Statement::parse`](../API.md#run-a-query). Each run infers a common kind
for each column from that run's expressions. Integers and floats together
give a float column. Untyped nulls fit any kind. A column of only untyped
nulls defaults to text. Use `CAST(NULL AS INTEGER)` to give a null a kind.
A row can contain scalar expressions and subqueries. It has no input
columns of its own and cannot contain an aggregate directly.

The parser reports `ColumnCount` at the opening parenthesis of a row with
the wrong width. Evaluation checks columns from left to right and reports
`WrongKind` at an incompatible expression.

### Name the columns of a common table expression

List the output names after a `WITH` name to
replace `column1`, `column2` or the names returned by a `SELECT`.
The names apply in order, after the inner query finishes sorting and
limiting its rows. Later common table expressions and the outer query
see the new names.

```sql
WITH places(id, station) AS (VALUES (7, 'west'), (8, 'east'), (NULL, 'bad')),
     events(seq, site) AS (VALUES (1, 8), (2, 7), (3, NULL), (4, 8), (5, 9))
SELECT events.seq, places.station
FROM events LEFT JOIN places ON events.site = places.id
ORDER BY events.seq
```

Both visits to site 8 return `east`. Events 3 and 5 have a null station.
A null site never matches the null ID through `=`.

Supply one nonempty name per output column, or omit the list to keep the
original names. The parser rejects repeated names with `AmbiguousColumn`
even when they differ only in ASCII case. A width mismatch raises
`ColumnCount` at the start of the inner query when it runs, even if it
returns no rows.

## Recursive queries

A query after `WITH RECURSIVE` can use its own rows. This walks a
tree of parts from the top and counts the levels.

```sql
WITH RECURSIVE t(id, level) AS (
    SELECT id, 0 FROM parts WHERE parent IS NULL
    UNION ALL
    SELECT parts.id, t.level + 1 FROM t JOIN parts ON parts.parent = t.id
)
SELECT id, level FROM t
```

The first part runs once. The second part then runs in rounds, and in each round
the name stands for only the rows that the round before added. The query ends
when a round adds no rows. Rows come out round by round.

- `UNION ALL` keeps every row, so a cycle in the data never ends.
- `UNION` drops a row that any round had before, so it ends on a cycle as long as
  the rows themselves repeat. A column that counts levels makes each row new.
- The first part sets the names and kinds. An integer may join a float column.
  Any other new kind is `WrongKind`, so start with `CAST` if the second part
  gives floats.
- The second part may use the name once. A second use is the error `Recursion`.
  The first part can't use it.
- Only `)` may follow the second part. Put `ORDER BY` and `LIMIT` in the query
  that reads the rows. A `LIMIT` there doesn't end the rounds.
- An aggregate or a subquery in the second part sees the rows of one round.

The second part runs at most 1000 times. After that the answer is the error
`TooManyRounds`, never some of the rows. Set another number with
[`max_rounds`](#limits). A higher number never changes an answer that a lower one
gave, and each answer equals its rounds written out one after another. Both are
proved in [Recursion.antt](../proofs/Recursion.antt).

Each round reads the tables it joins again, and `UNION` compares with all rows so
far. Few rounds with many rows are fast, and thousands of small rounds are slow.
A tree with a million parts in seven levels takes 1.5 seconds.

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

### Literal wildcards

Add `ESCAPE` to `LIKE`, `NOT LIKE`, `ILIKE` or
`NOT ILIKE` to quote the next character in the pattern. With `!` as the
escape character, `!%` matches a percent sign, `!_` matches an underscore
and `!!` matches an exclamation mark. Without `ESCAPE` no character quotes
the next one.

```sql
SELECT '100%' LIKE '100!%' ESCAPE '!', '1000' LIKE '100!%' ESCAPE '!'
-- true, false
```

The escape expression can be a parameter, as in `SELECT ? LIKE ? ESCAPE ?`.
It must evaluate to one Unicode code point. Even with `ILIKE`, the escape
character itself is recognized exactly before ASCII case folding. All
three operands must be text or null. A null operand gives null.

An empty or multi-character escape or an unpaired escape at the end of
the pattern raises [`InvalidEscape`](../API.md#errors) at the `ESCAPE`
keyword when the expression runs.

## Functions

| Functions | Result |
| --- | --- |
| `ABS`, `CEIL`, `FLOOR`, `ROUND` | The argument's kind. `ROUND` moves halves away from zero |
| `SQRT` | A float |
| `LENGTH` | The number of characters, not bytes |
| `LOWER`, `UPPER` | ASCII letters only |
| `TRIM(text [, chars])`, `LTRIM`, `RTRIM` | Remove characters from both ends, the left or the right. Defaults to spaces |
| `INSTR(text, part)` | First matching character position from 1, or 0 if absent |
| `SUBSTR(text, start [, length])` | Characters, counted from 1. Also `SUBSTRING` |
| `REPLACE(text, old, new)` | Every `old` replaced |
| `CONCAT(a, …)` | The arguments as one text, without nulls |
| `COALESCE(a, …)` | The first argument that isn't null. Also `IFNULL` |
| `NULLIF(a, b)` | Null if both are equal, otherwise `a` |
| `GREATEST(a, …)`, `LEAST(a, …)` | The largest or smallest argument that isn't null |

`INSTR` searches for an exact, case-sensitive match.
Both arguments must be text. A null in either gives null. An empty search
string matches at position 1, even in empty text. Positions count Unicode
code points, so you can pass a match directly to `SUBSTR`.

```sql
SELECT INSTR('🥝日本日本', '日本')
-- 2
```

The optional second argument of `TRIM`, `LTRIM`
and `RTRIM` lists individual Unicode
characters. Trimming stops at the first character outside the set on each
chosen side. An empty set leaves the text unchanged. Both arguments must be
text, and a null in either gives null.

```sql
SELECT TRIM(' /reports/2026/ ', ' /'), LTRIM('00042', '0'), RTRIM('café…', '…')
-- reports/2026, 42, café
```

## Decimals

A decimal is an exact number such as a price. Its kind includes its
scale, the number of digits after the point, from 0 to 18. A decimal is stored
as a 64-bit count of its smallest unit, so 19.99 is 1999 at scale 2.

```sql
SELECT SUM(price * quantity) AS total,
       CAST(ROUND(SUM(price * quantity) * DECIMAL '0.0825', 2) AS DECIMAL(18, 2)) AS tax
FROM lines
```

| Expression | Result |
| --- | --- |
| `DECIMAL '19.99'` | Scale 2, from the digits written after the point. `19.99` alone is a float |
| `CAST(value AS DECIMAL(9, 2))` | At most 9 digits, 2 of them after the point. Up to 18. Also `NUMERIC`, and `DECIMAL(9)` for scale 0 |
| `a + b`, `a - b` | The larger scale of the two |
| `a * b` | Both scales added together. More than 18 is `Overflow` |
| `ROUND(value, 2)` | The nearest number with 2 digits after the point. Halves go away from zero. The scale stays, so 1.255 becomes 1.260 |
| `ROUND`, `FLOOR`, `CEIL`, `ABS`, `-value` | The same scale |
| `SUM`, `MIN`, `MAX` | Exact, at the column's scale |

No digit is lost unless you ask. `CAST(DECIMAL '1.255' AS DECIMAL(9, 2))` is a
`Cast` error, so use `ROUND` first. A cast to `INTEGER` needs a whole number.
A float casts by its shortest text, so `CAST(0.1 AS DECIMAL(9, 1))` is 0.1. A
result that needs more than 64 bits is `Overflow`.

Decimals of any scale compare with each other and with integers as numbers, in
joins and `IN` too, so 2.5 equals 2.50. Columns that share one kind, such as the
sides of a `UNION` or the arguments of `COALESCE`, need the same scale, so cast
one. Decimals don't mix with floats. `/`, `%`, `AVG` and `SQRT` have no exact
result and are `WrongKind`. Cast to `REAL` for those.

[Decimals.antt](../proofs/Decimals.antt) proves that a change of scale keeps the
number and that `ROUND` moves it by at most half of the last digit it keeps.

## Dates and times

A date is a day in the years 1 through 9999, and a timestamp is a
microsecond of such a day in UTC.

```sql
SELECT DATE_TRUNC('month', due) AS month, SUM(cents)
FROM invoices
WHERE due + 14 < DATE '2028-03-15'
GROUP BY DATE_TRUNC('month', due)
```

| Expression | Result |
| --- | --- |
| `DATE '2028-02-29'` | A date. The month and the day need two digits, the year four |
| `TIMESTAMP '2028-02-29 13:45:00.5'` | A time with up to six decimal places. `T`, a final `Z` and no seconds or time at all are fine too. Also `DATETIME` |
| `date + 7`, `7 + date`, `date - 7` | A date some days away |
| `date - date` | The days between, as an integer |
| `value + INTERVAL 1 MONTH`, `value - INTERVAL '2 weeks'` | A date or time [some calendar parts away](#calendar-intervals) |
| `EXTRACT(part FROM value)` | An integer for `YEAR`, `QUARTER`, `MONTH`, `WEEK`, `DAY`, `ISODOW`, `DOY`, `HOUR`, `MINUTE`, `SECOND` or `EPOCH` |
| `DATE_TRUNC('part', value)` | The start of the `year`, `quarter`, `month`, `week`, `day`, `hour`, `minute` or `second`, as the same kind |

`WEEK` is the ISO week, in which weeks begin on Monday and `ISODOW` is 1. `EPOCH`
counts whole seconds since 1970-01-01. A date counts as its midnight.

`MIN`, `MAX`, `COUNT`, comparisons, joins, groups and `ORDER BY` take both kinds. A
date and a timestamp don't compare, so cast one, as in
`CAST(sent AS DATE) = DATE '2028-02-29'`. Text needs a cast too.

`DATE '2023-02-29'` and offsets such as `+02:00` are `Cast` errors. A result
outside the years 1 through 9999 is `Overflow`. Every date and time reads back
from its own text, which is proved in [Calendar.antt](../proofs/Calendar.antt).
The [dates example](../examples/dates.rt) prints a report as JSON.

### Calendar intervals

```sql
SELECT id, starts + INTERVAL 1 MONTH AS due
FROM plans
WHERE starts + INTERVAL (term) YEAR > DATE '2027-01-01'
```

- The count is an integer, an integer in quotes, a `?` or an expression in
  parentheses. The unit is `YEAR`, `QUARTER`, `MONTH`, `WEEK`, `DAY`, `HOUR`,
  `MINUTE` or `SECOND`, with or without an S. `INTERVAL '1 month'` has both
  in one text.
- A move by months keeps the day of the month, or takes the last day of a
  shorter month. January 31 plus a month is February 29 in 2024, and
  one more month gives March 29. Add two months at once for March 31.
- A date stays a date, but a move by hours, minutes or seconds makes it a
  timestamp. DuckDB and PostgreSQL turn every such sum into a timestamp.
- An interval stands to the right of `+` or `-`. It isn't a value of its own,
  so it can't be a column or a parameter.

A result outside the years 1 through 9999 is `Overflow`. It is proved that every
month in those years has the day that such a move picks.

## Aggregates

`COUNT(*)` counts rows. `COUNT`, `SUM`, `AVG`, `MIN` and `MAX` skip nulls. Without
any value `COUNT` is 0 and the others are null.

`BOOL_AND` returns true if every non-null input is
true. `BOOL_OR` returns true if any non-null input is true. Both accept a
boolean expression and skip nulls. Both return null when no non-null
values remain, including when `FILTER` excludes every row. Passing a number
or text raises `WrongKind` even on an empty table.

```sql
SELECT team, BOOL_AND(id < 3), BOOL_OR(DISTINCT id < 3)
FROM people
GROUP BY team
ORDER BY team
```

For a team with IDs 1 and 3, the results are false and true. A team with
only null IDs gets two nulls.

`MEDIAN(x)` is the middle number, and `QUANTILE_CONT(x, share)` the one that lies
`share` of the way from the least to the greatest, such as 0.9. Between two
numbers both take a point on the line between them, like SQL's `PERCENTILE_CONT`
and NumPy's default. `share` is a number from 0 through 1, not an expression.

`VAR_SAMP` and `STDDEV_SAMP` give the variance and standard deviation of a sample,
also as `VARIANCE` and `STDDEV`. One number alone has none, so it gives null.
`VAR_POP` and `STDDEV_POP` take the numbers as the whole population. All of these
give a `REAL`, and take no decimals, so cast those first.

`STRING_AGG(text, ', ')` puts texts together in the order of the rows, also as
`GROUP_CONCAT`. The mark between them is a text in quotes, or a comma if you leave
it out. Sort in a subquery to choose the order.

```sql
SELECT team, MEDIAN(score), QUANTILE_CONT(score, 0.9), STDDEV(score), STRING_AGG(name, ', ')
FROM (SELECT team, score, name FROM people ORDER BY name) AS sorted
GROUP BY team
```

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

## Subtotals

`GROUP BY ROLLUP (a, b)` groups by `a` and `b`, then by `a` alone, then takes
all rows together. This gives sales per shop and month, a subtotal per shop and
a grand total.

```sql
SELECT shop, month, SUM(cents) AS cents, GROUPING(month) AS is_subtotal
FROM sales GROUP BY ROLLUP (shop, month)
```

`GROUP BY CUBE (shop, month)` takes every choice of the keys: both, `shop` alone,
`month` alone and none. It takes up to 12 keys.

`GROUP BY GROUPING SETS ((shop, month), (month), ())` lists the sets yourself.
The rows come out set by set, as in a `UNION ALL` of one query for each set, and
a set that you write twice counts twice. The empty set gives one row even for an
empty table.

A key that a set leaves out is null in its rows. `GROUPING(key)` is 1 there and
0 elsewhere, which tells it from a null in the data. It takes one key, and works
in `HAVING` and `ORDER BY` too. `ROLLUP`, `CUBE` or
`GROUPING SETS` must be the whole `GROUP BY`.

## Window rankings

Use a ranking in a `SELECT` list to give each row a position within
its partition. For example, this query picks one person per team. If two
people share the best score, it picks the first one in the input.

```sql
WITH w AS (
  SELECT id, ROW_NUMBER() OVER (PARTITION BY team ORDER BY score DESC) AS rn
  FROM people
)
SELECT id FROM w WHERE rn = 1 ORDER BY id NULLS LAST
```

For scores `90, 90, 80` in descending order, the functions give these
integer results.

| Function | Results | Ties |
| --- | --- | --- |
| `ROW_NUMBER()` | 1, 2, 3 | Keep input order |
| `RANK()` | 1, 1, 3 | Share the first position |
| `DENSE_RANK()` | 1, 1, 2 | Count distinct scores |

Each `OVER (...)` accepts an optional `PARTITION BY` and an optional
`ORDER BY`, each with one or more expressions. Every order key has the usual
direction and null placement. Null partition keys belong together. Tied nulls share a rank. Without a
partition key all rows belong together. Without an order key all rows tie,
and `ROW_NUMBER()` counts them in input order. Use `OVER ()` to omit both.

Every row gets exactly one answer, and a partition holds exactly the rows that
share its key, in input order. Both are proved in
[Partitions.antt](../proofs/Partitions.antt), for rankings, shifts and running
totals.

Rankings see rows after `WHERE`, grouping and `HAVING`, before `DISTINCT`,
the final `ORDER BY` and pagination. The window order alone leaves the
output in its original order. To sort the result by a ranking, use its
alias or column position in the final `ORDER BY`.

A ranking must be a complete `SELECT` item. To filter or calculate with a
rank, put the ranking in a subquery as above. Nested windows, named
windows and explicit frames on rankings are unsupported.
Window expressions refer to input columns, so `ORDER BY 1` inside `OVER`
is a constant.

## Previous and next values

Use `LAG(value [, offset [, default]])` for an earlier row and
`LEAD(value [, offset [, default]])` for a later one. Both use the same
[window syntax and placement rules](#window-rankings) as rankings.
Their offsets count rows within a partition, including rows with null
values. Ties keep their input order.

```sql
WITH compared AS (
  SELECT sensor, minute, reading,
         LAG(reading, ?) OVER (PARTITION BY sensor ORDER BY minute) AS previous
  FROM readings
)
SELECT sensor, minute, reading, previous, reading - previous AS change
FROM compared ORDER BY minute, sensor
```

Run [the example](../examples/readings.rt) with `./run examples/readings.rt`.
It binds the offset to 1 and then 2. Sensor 1 has readings 10, null and 14.
At the third row the previous reading is null, while two rows earlier it
was 10, giving a change of 4.

- The offset defaults to 1. Zero selects the current row. A null offset
  selects the default. A negative or noninteger offset raises
  [`Limit`](../API.md#errors).
- An offset beyond either end of the partition selects the default, which
  is null when omitted. For example, `LAG(reading, 1, -1)` gives -1 on
  the first row of a partition, and null after an actual null reading.
- The offset and default expressions use the current row. Query evaluates
  the default only when there is no target row. It checks that the value
  and default have compatible kinds, widening integers to floats when needed.
- Put the window function in its own `SELECT` item and use a subquery or
  common table expression to calculate with the result.

## Running and rolling totals

Add `OVER (...)` to an aggregate to keep one result per input row.
Without a frame, it covers the rows of the partition up to the current one and
every row that ties with it in the window order. Without an `ORDER BY` all
rows tie, so it covers the whole partition.

```sql
SELECT day, SUM(cents) OVER (ORDER BY day) AS so_far,
       SUM(cents) OVER () AS whole
FROM sales
```

An explicit `ROWS` frame counts single rows instead. This report totals the current and previous reading for
each sensor. It also counts the non-null readings among the two preceding
rows, excluding the current one.

```sql
WITH r(seq, sensor, v) AS (
  VALUES (1, 1, 4), (2, NULL, 10), (3, 1, NULL),
         (4, NULL, 5), (5, 1, 8), (6, 1, 3)
)
SELECT seq,
       SUM(v) OVER (PARTITION BY sensor ORDER BY seq ROWS 1 PRECEDING) AS rolling,
       COUNT(v) OVER (PARTITION BY sensor ORDER BY seq
                     ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING) AS prior
FROM r ORDER BY seq
```

| seq | rolling | prior |
| ---: | ---: | ---: |
| 1 | 4 | 0 |
| 2 | 10 | 0 |
| 3 | 4 | 1 |
| 4 | 15 | 1 |
| 5 | 8 | 1 |
| 6 | 11 | 1 |

Use `ROWS UNBOUNDED PRECEDING` for a running total from the start of
each partition. A single bound ends at the current row. For two inclusive
bounds use `ROWS BETWEEN start AND end`. Each bound can be `CURRENT ROW`
or a nonnegative integer literal followed by `PRECEDING` or `FOLLOWING`.
Only the start can be `UNBOUNDED PRECEDING`. Only the end can be
`UNBOUNDED FOLLOWING`. The end cannot be in an earlier category than
the start (preceding, current, following).

The [forecast example](../examples/forecast.rt) computes a centered sum
with `ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING` and remaining orders
with `ROWS BETWEEN 1 FOLLOWING AND UNBOUNDED FOLLOWING`. Run it with
`./run examples/forecast.rt`.

`ROWS` frames count individual rows, including nulls and ties. They stop at both
partition edges. A reversed interval such as `2 FOLLOWING AND 1 FOLLOWING`
is empty, as is a frame entirely outside the partition. `COUNT(*)` counts all
rows, `COUNT(value)` counts non-null values and `SUM(value)` returns null
when there are no non-null values. Integer overflow is an error.

The same syntax works with `AVG`, `MIN`, `MAX`, `BOOL_AND`, `BOOL_OR`, medians,
quantiles and variances. Use one complete `SELECT` item, with the same keys as for
[rankings](#window-rankings). A `ROWS` frame without an `ORDER BY` uses input
order. Query rejects `STRING_AGG`, `DISTINCT` and `FILTER` on a window aggregate.

`GROUPS` counts groups of tied rows instead of single rows. `GROUPS BETWEEN 1
PRECEDING AND CURRENT ROW` covers the current row, everything that ties with it and the whole
group before.

`RANGE` measures distances in the order key itself. This adds up the last
seven days, however many rows each day has:

```sql
SELECT day, SUM(cents) OVER (
  ORDER BY day RANGE BETWEEN 6 PRECEDING AND CURRENT ROW
) AS week FROM sales
```

- The distance is a number, which moves a date by days, or an
  [interval](#calendar-intervals) such as `INTERVAL 1 MONTH PRECEDING`.
- It needs exactly one `ORDER BY` key, a number, date or timestamp. The limit is
  that key plus or minus the distance, so it can overflow like any other sum.
- `CURRENT ROW` includes ties. Rows with a null key are only near each other.
- Without a distance, `RANGE` means the same as `GROUPS`.

`EXCLUDE` after the bounds leaves rows out of the frame:

| Ending | Leaves out |
| --- | --- |
| `EXCLUDE CURRENT ROW` | The current row |
| `EXCLUDE GROUP` | The current row and its ties |
| `EXCLUDE TIES` | Its ties, but not the row itself |
| `EXCLUDE NO OTHERS` | Nothing, as without `EXCLUDE` |

This compares each score with the average of everyone else:

```sql
SELECT name, score - others AS ahead FROM (
  SELECT name, score, AVG(score) OVER (
    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING EXCLUDE CURRENT ROW
  ) AS others FROM scores
) AS it
```

A frame that starts at the first row of its partition and leaves nothing out,
as it does by default, takes time in proportion to the rows. One tally grows from row to row,
and [Running.antt](../proofs/Running.antt) proves that it gives the same values
and errors as adding up each frame. `COUNT(*)` only counts. Any other frame is
added up on its own, so a frame that ends with `UNBOUNDED FOLLOWING` can take
quadratic time in the partition size.

## Joins

| Join | Rows without a match |
| --- | --- |
| `JOIN`, `INNER JOIN` | Dropped |
| `LEFT JOIN`, `RIGHT JOIN`, `FULL JOIN` | Kept from that side, with nulls |
| `CROSS JOIN` or a comma | Every pair of rows |

`USING (x)` joins on a shared column and includes it once in `SELECT *`.
The next join can use that column too.

```sql
SELECT id, a.name, b.city, c.zone
FROM a FULL JOIN b USING (id) LEFT JOIN c USING (id)
```

The second join looks up the first non-null `id` from `a` and
`b`. Rows supplied only by `b` can still match `c`.

A required equality such as `a.x = b.y` in `ON` can supply an index key.
`AND` can combine keys. An equality inside `OR` alone cannot narrow the
search. Null keys never match. Integer keys stay exact when both sides
are integers. If a key can come from a float column, the index rounds
integers to floats. Distinct large integers can then share a bucket.
Every candidate still has to pass the original condition. See the
[pair limit](../API.md#run-a-query).

An index changes nothing but the speed. If testing every pair of rows succeeds,
the join gives the same rows in the same order, unless it stops at the pair
limit. The limit counts exactly the pairs that the index leaves. Both are proved
in [Joins.antt](../proofs/Joins.antt) for any condition. A pair that the index
skips can't raise an error, such as an overflow in the rest of the condition.

## Subqueries

```sql
SELECT name FROM people WHERE team IN (SELECT id FROM teams)
SELECT name, score - (SELECT AVG(score) FROM people) FROM people
SELECT total FROM (SELECT SUM(cents) AS total FROM invoices GROUP BY shop) AS shops
```

A subquery that uses only its own tables runs once, before the query around it.

A subquery used as a value or in `IN` or `EXISTS` can also use the
row around it:

```sql
SELECT name FROM people AS p WHERE score = (SELECT MAX(score) FROM people WHERE team = p.team)
SELECT id FROM teams WHERE NOT EXISTS (SELECT 1 FROM people WHERE people.team = teams.id)
```

- It then runs once for every row that reaches it, so its cost grows with the
  rows on both sides. A join or an `IN` that runs once is faster on large tables.
- A name belongs to the nearest query that has it. Use an alias when an inner
  table has a column of the same name.
- It works in `WHERE`, `SELECT`, `GROUP BY`, `HAVING`, `ORDER BY` and inside
  aggregates. After `GROUP BY` it can use the columns that are keys.
- It can't use an outer row from `FROM`, `ON`, `LIMIT` or a window function, or
  as one side of a set operation. The name is then an `UnknownColumn`.
- More than one row as a value is a `RowCount` error, where SQLite takes the first.
- Without outer rows it runs once with nulls, so a wrong name is still an error.
- An aggregate whose input has only outer columns is a `MisplacedAggregate`
  error. In SQL it would belong to the outer query.
- `run_within` can [limit the number of runs](#limits).

`IN` and `NOT IN` look values up in an index that each run builds from the
subquery's result. Small integers from zero up get a table of flags. On `main`,
other integers and text get sorted keys and a binary search. Finding 20,000
values among 5,000 scattered integers takes 1.1 ms instead of 186 ms.

A match wins even when the list contains a null. A miss against a list
containing a null returns null. An empty list gives false for `IN` and true for
`NOT IN`, even for a null input. The index gives exactly the scan's answers,
which is proved in [Lookup.antt](../proofs/Lookup.antt).

Lists of floats or booleans, and a float looked up among integers, still use
the scan. For a long list of floats in a `WHERE`
filter, consider a join with distinct keys:

```sql
SELECT name FROM people JOIN (SELECT DISTINCT id AS team FROM teams) AS known USING (team)
```

## Limits

Queries from users can ask for a lot of work. `max_pairs` always limits the
pairs of rows that each join looks at. On `main`, `run_within` takes three more:

```rust
let limits = Limits { max_pairs: 1_000_000, max_rows: Some(100_000), max_runs: Some(10_000), max_rounds: 500 };
let answer = statement.run_within(&tables, &values, limits)?;
```

| Limit | Counts | Error |
| --- | --- | --- |
| `max_pairs` | The candidate pairs of each join | `TooManyRows` |
| `max_rows` | The rows of the first table, of each join, of all grouping sets together of both sides of a set operation and of a recursive query so far | `TooManyRows` |
| `max_runs` | For each expression, its rows times its subqueries that use the outer row | `TooManyRuns` |
| `max_rounds` | How often the second part of a [recursive query](#recursive-queries) runs, with the last run that finds nothing | `TooManyRounds` |

- A query at a limit runs. One row or one run more is an error, and never part
  of an answer.
- A join is checked before its rows are put together, and an expression before
  its first subquery runs.
- Each join, set operation and expression has the whole limit. A subquery that
  runs for many rows starts from zero each time.
- `None` means no limit. `Limits::new(pairs)` sets only `max_pairs`, as `run` does, with 1000 rounds.
- The limits count rows and not bytes, so long text can still use much memory.

## Set operations

`UNION`, `INTERSECT` and `EXCEPT` give each row once, at the place of its first
copy. Nulls count as equal here. With `ALL`, copies count.

| Operation | Copies of a row found `l` times on the left and `r` times on the right |
| --- | --- |
| `UNION ALL` | `l + r` |
| `INTERSECT ALL` | The first `min(l, r)` on the left |
| `EXCEPT ALL` | Those on the left after the first `r` |

For example, this lists the invoices that one export has and the other lacks,
including a second copy of an invoice that the other has once.

```sql
SELECT number, cents FROM ours EXCEPT ALL SELECT number, cents FROM theirs
```

`INTERSECT` and `INTERSECT ALL` bind tighter than the others. The copy counts
are proved in [Copies.antt](../proofs/Copies.antt).

### Union by name

`UNION BY NAME` and `UNION ALL BY NAME` put columns together by name, not by
place. Use them to stack exports whose columns moved or grew over time.

```sql
SELECT 1 AS id, 'Ada' AS name UNION ALL BY NAME SELECT 5 AS cents, 2 AS id
```

This gives `id`, `name`, `cents` with the rows `1, 'Ada', NULL` and
`2, NULL, 5`. The left side's columns come first, then those that only the
right side has. Letters match in either case. A name that one side has twice is
`AmbiguousColumn`. The second part of a recursive query can't use its own name
in a union by name.

## Order

Without `ORDER BY`, groups come out in the order of their keys, and joins in
the order of the left rows. `DISTINCT` and set operations keep the first of
equal rows in its place. Nulls come first when ascending and
last when descending, unless you write `NULLS FIRST` or `NULLS LAST`. Rows that
are equal keep their order.

If `LIMIT` plus `OFFSET` is less than the number of rows to sort,
Query keeps only that many positions in an ordered index, plus any that tie
with the last one. It skips a row that comes after all of them. On 200,000 rows in
scattered order, the best 1,000 take 8 ms instead of 88 ms. For example, this
query keeps the first twelve positions and returns up to ten.

```sql
SELECT id, score FROM people ORDER BY score DESC NULLS LAST LIMIT 10 OFFSET 2
```

The limit applies after `DISTINCT`. Query still evaluates output expressions
and sort keys for all rows, including for `LIMIT 0`, so errors remain visible.
Queries without a limit use the full sort, which
[Sorting.antt](../proofs/Sorting.antt) covers. The two give the same page, which is
proved in [Pages.antt](../proofs/Pages.antt).

## Differences from SQLite

[Dialect](dialect.md) lists answers next to SQLite's, with the version that
first gave each.

- `LAG` and `LEAD` reject negative offsets and text offsets such as `'1'`.
- SQLite keeps dates as text. Here they are kinds of their own.
- Values of different kinds are an error. SQLite compares and adds them anyway.
- `CAST('12x' AS INTEGER)` is an error. SQLite takes the 12. `TRY_CAST` gives `NULL`.
- `(SELECT n FROM t)` as a value needs at most one row. SQLite takes the first.
  Add `ORDER BY` and `LIMIT 1` to choose it.
- `LIKE` tells capitals apart. Use `ILIKE` for ASCII case-insensitive matching.
- A trailing unpaired escape raises `InvalidEscape`. SQLite 3.49.1
  returns false for `'a' LIKE 'a!' ESCAPE '!'`.
- An integer sum that doesn't fit is an error, as in SQLite. So is an integer
  `+`, where SQLite turns to floats.
- A column that is neither grouped nor inside an aggregate is an error.
