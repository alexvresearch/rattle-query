# API reference

Import from `query`. The [SQL guide](docs/README.md) covers the language itself.

## Run a query

| Call | Result |
| --- | --- |
| `query(sql, &tables, &values)` | Parse and run one query. Each join may look at 100 million pairs of rows. |
| `Statement::parse(sql)` | A parsed query, to run any number of times. |
| `statement.run(&tables, &values, max_pairs)` | The answer as a `Table`. The values replace each `?` in order. |
| `statement.run_within(&tables, &values, limits)` | The same with a [`Limits`](docs/README.md#limits). |

The first table in `FROM` costs one pair per row. Each later join gets its
own `max_pairs` budget. The engine returns `TooManyRows` before testing a
pair beyond that limit.

Chained `USING` joins and integer-to-float equality joins can
use the [join index](docs/README.md#joins). Only pairs in the same index
bucket count, including duplicates and candidates that fail a further
condition. Without an index, every pair counts.

Every table's rows and columns are checked before a query uses the table.
`BadTable` means that its columns differ in length or hold a cell of another kind.

## Table

| Call | Result |
| --- | --- |
| `Table::new(name, columns)` | A table. An answer's name is empty. |
| `name`, `columns` | Public fields. |
| `len()` | The number of rows, which is the length of the first column. |
| `column(name)` | The first column with this name in any ASCII case, or `None`. |
| `line(row)` | One row as text, with two spaces between values. |

## Column

| Call | Result |
| --- | --- |
| `Column::ints(name, values)` | A column from a `Vec<Option<i64>>`. `None` is null. |
| `Column::floats(name, values)` | From a `Vec<Option<f64>>`. |
| `Column::texts(name, values)` | From a `Vec<Option<String>>`. |
| `Column::bools(name, values)` | From a `Vec<Option<bool>>`. |
| `Column::dates(name, values)` | From a `Vec<Option<i64>>` of days since 1970-01-01. |
| `Column::timestamps(name, values)` | From a `Vec<Option<i64>>` of microseconds since 1970-01-01 in UTC. |
| `Column::decimals(name, scale, values)` | From a `Vec<Option<i64>>` of units, so 1999 at scale 2 is 19.99. |
| `name`, `kind`, `cells` | Public fields. `kind` is `Kind::Int`, `Float`, `Text`, `Bool`, `Date`, `Timestamp` or `Decimal(scale)`. |

## Cell

`Cell` is `Null`, `Bool(bool)`, `Int(i64)`, `Float(f64)`, `Text(String)`,
`Date(i64)`, `Timestamp(i64)` or `Decimal(units, scale)`.
`to_text()` gives the value as text, with `NULL` for null.

| Call | Result |
| --- | --- |
| `Cell::date(year, month, day)` | A date in the years 1 through 9999, or `None` if the calendar lacks it. |
| `Cell::timestamp(year, month, day, microseconds)` | A UTC time this long after the day begins, or `None`. |
| `Cell::decimal(text)` | An exact number from text such as `"19.99"`, or `None`. |

A date or time outside those years is `BadTable` in a table and `Overflow` in a
parameter. So is a scale above 18. In a table, each decimal needs its column's
scale.

Queries read a NaN in a float column or a `Cell::Float` parameter
as a null of kind `Float`. The input cells keep their original values.
Positive and negative infinity remain numbers.

## Errors

`Error` has a `problem` and `at`, the byte in the SQL text where it shows.

| Problem | Meaning |
| --- | --- |
| `Character` | A character that starts no token. |
| `Unclosed` | A quote or a comment without its end. |
| `Number` | An integer above 9223372036854775807. |
| `Expected(wanted)` | Something else has to stand here. `wanted` says what. |
| `TooDeep` | Expressions or subqueries nested about 100 levels deep. |
| `UnknownTable`, `UnknownColumn`, `UnknownFunction` | A name that nothing has. |
| `AmbiguousColumn` | A name that several columns have, including a repeated name in a `WITH` column list. |
| `Arguments` | A function called with the wrong number of arguments, or `CUBE` with more than 12 keys. |
| `InvalidEscape` | [`ESCAPE`](docs/README.md#literal-wildcards) has a length other than one character, or the pattern ends with an unpaired escape. |
| `WrongKind` | A value of the wrong kind, such as text in a sum. |
| `MisplacedWindow` | A window function outside a standalone `SELECT` item, including a nested window or grouping by its alias. |
| `WindowSyntax` | A missing `OVER`, unsupported window clause or missing or invalid [aggregate frame](docs/README.md#running-and-rolling-totals). |
| `NotGrouped` | A column that is neither grouped nor inside an aggregate. |
| `MisplacedAggregate` | An aggregate in `WHERE` or inside another one. |
| `Position` | A number in `GROUP BY` or `ORDER BY` that selects no column. |
| `ColumnCount` | A subquery, `WITH` column list, set operation or [`VALUES` row](docs/README.md#inline-rows) with the wrong number of columns. |
| `RowCount` | A subquery used as one value that returned several rows. |
| `MissingParameter` | A `?` without a value. |
| `Limit` | A quantile's share outside 0 through 1, or a negative or noninteger limit or offset, including offsets in [`LAG` and `LEAD`](docs/README.md#previous-and-next-values). |
| `Overflow` | An integer or decimal result that doesn't fit in 64 bits, a scale above 18, or a date outside the years 1 through 9999. |
| `Cast` | Text or a number that doesn't fit the kind it is cast to, such as `DATE '2023-02-29'`, or a decimal that would lose digits. |
| `TooManyRows` | More pairs in a join, or rows in an intermediate result, than the [limits](docs/README.md#limits) allow. |
| `TooManyRuns` | An expression whose subqueries would run more often than the [limits](docs/README.md#limits) allow. |
| `TooManyRounds` | A [recursive query](docs/README.md#recursive-queries) that still adds rows after `max_rounds` rounds. |
| `Recursion` | A recursive query that uses its own name more than once. |
| `BadTable` | A table whose columns differ in length, or hold a cell of another kind or a date outside the years 1 through 9999. |
| `UnknownPart` | A part that [`EXTRACT` or `DATE_TRUNC`](docs/README.md#dates-and-times) doesn't have. |
