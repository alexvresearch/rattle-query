<p align="center"><img src="assets/query.svg" width="90" alt=""></p>
<h1 align="center">SQL for Rattle</h1>
<p align="center">Run SQL on tables in memory, with every function proved.</p>
<p align="center">
  <a href="https://github.com/alexvresearch/rattle-query/releases/latest"><img src="https://img.shields.io/github/v/release/alexvresearch/rattle-query" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/alexvresearch/rattle-query" alt="Apache License 2.0"></a>
</p>
<p align="center">
  <strong><a href="#quick-start">Quick start</a></strong> ·
  <a href="docs/README.md">SQL guide</a> ·
  <a href="API.md">API reference</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#contributing">Get help</a>
</p>

**rattle-query** is a SQL engine for [Rattle](https://github.com/anthropics/rattle)
programs. Give it tables and a `SELECT`, and it returns a table.

- [**Inline rows**](docs/README.md#inline-rows) with `VALUES (2, 'Ben'), (1, 'Ada')`
- **Joins**: `INNER`, `LEFT`, `RIGHT`, `FULL` and `CROSS`, with `ON` or `USING`
- **Groups**: `GROUP BY`, `ROLLUP`, `CUBE`, `GROUPING SETS`, medians, quantiles, variances, `HAVING`, `DISTINCT` and `FILTER` inside aggregates
- [**Running and rolling totals**](docs/README.md#running-and-rolling-totals) with or without `ROWS` frames, including [centered and forward sums](examples/forecast.rt)
- [**Previous and next values**](docs/README.md#previous-and-next-values) with `LAG` and `LEAD`
- [**Window rankings**](docs/README.md#window-rankings) with `ROW_NUMBER`, `RANK` and `DENSE_RANK`
- **Subqueries**: `WITH`, [`WITH RECURSIVE`](docs/README.md#recursive-queries), `IN`, `EXISTS`, in `FROM` and as one value, also [with the outer row](docs/README.md#subqueries)
- **Sets**: `UNION`, `INTERSECT` and `EXCEPT`, each with or without `ALL`, and `UNION BY NAME`
- **Expressions**: `CASE`, `CAST`, `LIKE`, `BETWEEN`, `IS DISTINCT FROM` and [scalar functions](docs/README.md#functions)
- [**Dates and UTC times**](docs/README.md#dates-and-times) with `EXTRACT`, `DATE_TRUNC` and day arithmetic
- **Values** in place of each `?`, so text from a user never becomes SQL
- **Errors** with the byte in the SQL text where the problem shows

Every function has a [proved contract](CONTRIBUTING.md#proof-coverage), from the
first character of the SQL text to the last cell of the answer. The same
queries also run in SQLite, and the answers are compared.

[Version 0.4.0](CHANGELOG.md) includes the features marked as available on main.

## Quick start

You need Docker with Linux x86-64 and AVX2. On Apple silicon it runs under
translation. You can also [use a compiler that you built](docs/install.md#use-a-compiler-that-you-built).

```sh
git clone --branch v0.4.0 https://github.com/alexvresearch/rattle-query.git
cd rattle-query
./run
```

The [example](examples/quickstart.rt) adds up the sales of two shops.

```rust
use query::{Column, Table, query};

fn main() {
    let sales = Table::new("sales", vec![
        Column::texts("shop", vec![Some("Oslo".to_string()), Some("Rome".to_string()), Some("Oslo".to_string()), Some("Rome".to_string())]),
        Column::ints("cents", vec![Some(1250), Some(800), Some(2750), None]),
    ]);

    let sql = "SELECT shop, COUNT(*) AS visits, SUM(cents) / 100.0 AS total
               FROM sales GROUP BY shop ORDER BY total DESC";
    let report = query(sql, &[sales], &[]).unwrap();

    for row in 0..report.len() {
        println!("{}", report.line(row));
    }
}
```

```text
Oslo  2  40
Rome  2  8
```

[Add the library to a project](docs/install.md#import-the-bazel-library)

## Examples

| Program | What it shows |
| --- | --- |
| [join.rt](examples/join.rt) | Customers with and without invoices |
| [subqueries.rt](examples/subqueries.rt) | `WITH`, and a value from another query |
| [parts.rt](examples/parts.rt) | A tree of parts with `WITH RECURSIVE` |
| [parameters.rt](examples/parameters.rt) | Parse once and run with other values |
| [readings.rt](examples/readings.rt) | Compare each sensor with earlier readings at two different offsets |
| [dates.rt](examples/dates.rt) | Totals by month and late invoices, as JSON |
| [errors.rt](examples/errors.rt) | What went wrong, and where in the SQL text |
| [dataframe](examples/dataframe/main.rt) | SQL on a [DataFrame](https://github.com/alexvresearch/rattle-dataframe) batch |
| [Meter readings](examples/dataframe/readings/README.md) | Compare CSV, Parquet and in-memory data across a repeated local hour |

Run one with `./run examples/join.rt`. The last two examples use optional
libraries in neighboring checkouts.

### Reuse an invoice report on a DataFrame batch

With [DataFrame](https://github.com/alexvresearch/rattle-dataframe) checked
out beside this repository, run the [example](examples/dataframe/main.rt)
from the Query root.

```sh
sh examples/dataframe/run.sh ../rattle-dataframe
```

```text
Ada  2  Some(375.5)
Ben  2  Some(500.0)
Eli  0  None
```

To move from a one-off `query` call to a reusable report, convert the batch
once with `table` and parse the SQL once with [`Statement::parse`](API.md#run-a-query).
Bind the minimum invoice count in `HAVING COUNT(cents) >= ?` on each run.
With `Cell::Int(0)`, Eli appears with no paid invoices and a null average.
The second run binds `Cell::Int(1)` and checks that only Ada and Ben remain.
The last argument to `run` limits the number of row pairs examined.

The [adapter](examples/dataframe/adapter.rt) shared by the two examples
copies six nullable column types in both directions. DataFrame has no decimal
column, so `batch` gives `NoColumn` for one. Cast it to `TEXT` or `REAL` in SQL.

| DataFrame | Query |
| --- | --- |
| `Int64` | `Kind::Int` |
| `Float64` | `Kind::Float` |
| `Utf8` | `Kind::Text` |
| `Boolean` | `Kind::Bool` |
| `Date32` | `Kind::Date` |
| `Timestamp(Microsecond, Utc)` | `Kind::Timestamp` |

`None` maps to SQL `NULL` and back. Query also [reads NaN as null](API.md#cell).
The example checks a `SELECT *` round trip including names, column order,
row order and missing values. Both conversion helpers now return `Result`.
Handle `Unsupported` by selecting or converting the named input column
before calling `table`. When converting results with `batch`, `WrongCell`
identifies the column, zero-based row and expected kind. `InvalidBatch`
keeps the DataFrame error, such as duplicate names. Give repeated columns
distinct SQL aliases. These helpers live in the examples only.

### Compare meter readings across a clock change

Two readings in New York show 01:30 on the same day, an hour apart.
The [meter report](examples/dataframe/readings/README.md) sorts by UTC
and prints each local time with its offset. It runs one prepared query
on an in-memory batch, two combined CSV files and a Parquet round trip.
A left join keeps meters whose site is missing or unknown.

The [run guide](examples/dataframe/readings/README.md) lists the tested
revisions of DataFrame, Time Zones and Statistics. The optional Python
check compares the ordered rows, local times and sample covariance
against SQLite, `zoneinfo` and `statistics`. A second program there
[counts by local day](examples/dataframe/readings/README.md#count-by-local-day).

### Hourly pickup counts

[hourly.rt](examples/hourly.rt) reads one decimal hour ID per taxi pickup
from standard input, in any order. Hour 0 starts the 60-day window. Blank
lines, non-digits and IDs above 1439 cause an error. SQL groups the pickups
before joining them to all 1,440 hours, so the output includes a zero for
each hour without trips.

Print the first four counts. The runner passes the input to the compiled
program in the same environment as the other examples.

```sh
printf '2\n0\n2\n' | ./run hourly | sed -n '1,4p'
```

```text
1
0
2
0
```

To use the public [NYC green taxi records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page),
run the [DataFrame pickup export](https://github.com/alexvresearch/rattle-dataframe/tree/main/examples/fieldwork)
in a sibling checkout. From this repository run

```sh
mkdir -p .work
./run hourly < ../rattle-dataframe/.work/pickup-hours.txt > .work/hourly.txt
```

The January and February 2024 inputs give 1,440 hourly counts totaling
110,126 pickups. The first three counts are 88, 97 and 77. Run
`sh tests/hourly.sh` to exercise empty input, repeated hours and invalid IDs.

## Benchmarks

The [quarterly sales report](benches/workload-expressions.md) joins 100,000
sales to stores and products. Rattle took 35.55–36.24 ms and SQLite
took 48.53–49.51 ms. These are the medians of two seven-round runs
in x86-64 Linux Docker. All 464 groups matched.

One million rows, times in **milliseconds** on one core. Lower is faster.

| Query | Rattle | SQLite |
| --- | ---: | ---: |
| Filter and count | 77 | 46 |
| Calculate two columns of 499,603 rows | 86 | 234 |
| Group by integer | 247 | 309 |
| Group by text | 255 | 370 |
| Join and group | 289 | 544 |
| Sort and keep ten rows | 109 | 68 |
| Sort all rows | 372 | 596 |
| `IN` with a subquery of 143 values | 52 | 107 |
| Distinct pairs | 152 | 165 |

These are the best of five runs of `main` with SQLite 3.46.1 in Linux x86-64 Docker under
Rosetta on an Apple M4 Pro. [How to run them](benches/README.md)

## Documentation

[SQL guide](docs/README.md) · [API reference](API.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

## Contributing

[Report a bug](https://github.com/alexvresearch/rattle-query/issues) or read the
[contribution guide](CONTRIBUTING.md) for local tests and proof checks.

## License

Copyright 2026 [alexvresearch](https://github.com/alexvresearch). Licensed under the [Apache License 2.0](LICENSE).
