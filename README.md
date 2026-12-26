<p align="center"><img src="assets/query.svg" width="90" alt=""></p>
<h1 align="center">SQL queries for Rattle</h1>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#choose-an-aggregate">Aggregates</a> · <a href="#execute-a-query">Execution</a> · <a href="#bind-a-schema">Binding</a> · <a href="#group-invoices-in-dataframe">DataFrame</a> · <a href="#grammar">Grammar</a> · <a href="#errors">Errors</a> · <a href="#verification">Verification</a> · <a href="LICENSE">License</a></p>

`query::parse` turns a grouped sum into a typed plan. On main,
`query::parse_aggregate` supports `SUM`, `COUNT`, `MIN`, `MAX` and `AVG`.
Pass the result to `query::execute` to filter, aggregate and sort nullable
columns in memory. For a separate execution engine, `query::bind` returns
the source column positions.

## Quick start

From the source checkout, run `./run example` with Docker running. The runner uses the x86-64 Linux Rattle image pinned in [toolchain.sh](toolchain.sh).

```rust
use query::{DataType, Field, bind, parse};

fn main() {
    let sql = "SELECT customer, SUM(cents) AS total FROM invoices WHERE cents >= 250 GROUP BY customer ORDER BY customer;";
    let plan = parse(sql).unwrap();
    let fields = [
        Field { name: "cents".to_string(), kind: DataType::Int64 },
        Field { name: "customer".to_string(), kind: DataType::Utf8 },
    ];
    let source = bind(&plan, "invoices", &fields).unwrap();
    println!("{}  {}  {}  {}  {}", plan.table, fields[source.key].name,
             fields[source.value].name, plan.alias, plan.minimum);
}
```

```text
invoices  customer  cents  total  250
```

The library target is `//:query` in Bazel module `rattle_query`. Its only dependency is the Rattle standard library. For a local Bazel consumer, add a `bazel_dep(name = "rattle_query")`, set a `local_path_override` for the checkout and depend on `@rattle_query//:query`.

## Choose an aggregate

Use `parse_aggregate(input: &str) -> Result<AggregatePlan, ParseError>` to
read the operation from SQL. With the invoice fields above, count each
customer's invoices of at least 250 cents.

```rust
use query::{Aggregate, parse_aggregate};

let sql = "SELECT customer, COUNT(cents) AS paid FROM invoices WHERE cents >= 250 GROUP BY customer ORDER BY customer;";
let report = parse_aggregate(sql).unwrap();
let source = bind(&report.plan, "invoices", &fields).unwrap();
assert_eq!(report.aggregate, Aggregate::Count);
assert_eq!(source.key, 1);
assert_eq!(source.value, 0);
```

`AggregatePlan.aggregate` selects `Aggregate::Sum`, `Count`, `Min`, `Max` or
`Avg`. Its `plan` field is the same `Plan` used by
`parse(input: &str) -> Result<Plan, ParseError>`. Keep the operation alongside
the plan when executing the query. Use `parse` when the caller only computes sums.

## Execute a query

On main, run `./run examples/execute.rt` for the [complete example](examples/execute.rt).
It averages qualifying invoice amounts for each customer.

```rust
use query::{Column, Values, execute, parse_aggregate};

let sql = "SELECT customer, AVG(cents) AS average FROM invoices WHERE cents >= 250 GROUP BY customer ORDER BY customer";
let report = parse_aggregate(sql).unwrap();
let columns = [
    Column { name: "customer".to_string(), data: Values::Utf8(vec![
        Some("Ben".to_string()), Some("Ada".to_string()), Some("Ada".to_string()),
        Some("Eli".to_string()), Some("Ben".to_string()), None,
    ]) },
    Column { name: "cents".to_string(), data: Values::Int64(vec![
        Some(100), Some(250), Some(501), None, Some(900), Some(300),
    ]) },
];
let groups = execute(&report, "invoices", &columns).unwrap();
assert_eq!(groups.len(), 3);
```

The example prints the alias, customer and average for each group.

```text
average  (unknown)  300
average  Ada  375.5
average  Ben  900
```

`execute(report: &AggregatePlan, table: &str, columns: &[Column]) -> Result<Vec<Group>, ExecuteError>`
borrows the input. Each `Group` has a `key` and a `value`. Their output names
are `report.plan.key` and `report.plan.alias`.

- A row qualifies when the value is present and at least `report.plan.minimum`. Eli has no qualifying invoice, so there is no Eli group. An empty input or a filter that rejects every row yields an empty vector.
- A missing customer with a qualifying amount goes into the single `Key::Null` group. It sorts first. Other keys sort numerically for `Key::Int64` and by UTF-8 bytes for `Key::Utf8`. Empty strings and nulls are distinct.
- `SUM`, `COUNT`, `MIN` and `MAX` return `Value::Int64`. `COUNT` counts qualifying rows. `SUM` checks each group's running total in source order.
- `AVG` returns `Value::Float64`. It accumulates an exact `i128` total and a `usize` count, rounds each to binary64 and divides. Two copies of `i64::MAX` can be averaged even though their sum overflows `i64`.

The executor looks up borrowed keys in a `BTreeMap` and copies each distinct
text key into the result once. It stores one accumulator per qualifying group.

## Bind a schema

Pass the source name and a slice of `Field` values in column order to
`bind(plan: &Plan, table: &str, fields: &[Field]) -> Result<Binding, BindError>`.
Use the returned zero-based `Binding.key` and `Binding.value` positions with that
same schema. Keep the output name and filter threshold from `Plan.alias` and
`Plan.minimum`.

- Match the table and both columns by exact spelling. Only names referenced by the plan need to be unique in the input.
- Use `DataType::Utf8` or `DataType::Int64` for a grouping key. Every operation, including `COUNT`, needs an `Int64` value because `WHERE` compares that column with an integer. Mark all other field types `DataType::Other`. Unused fields may have any type.
- The output alias can reuse any input name except the projected key. An integer key may also be the aggregate argument.

Binding checks schema metadata only. Use it directly to supply your own execution engine.

## Group invoices in DataFrame

The [invoice example](examples/dataframe/main.rt) reads field names and types
from a `RecordBatch` and binds five queries against it. Each query uses the
resolved positions to filter and group rows, runs the selected operation
and sorts the result by customer.
Run it with a local checkout of
[DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/c164179bcbc6dc7d1c728339dd7c07ad260cbd65).

```sh
./examples/dataframe/run.sh ../rattle-dataframe
```

```text
total  Ada  751
total  Ben  900
paid  Ada  2
paid  Ben  1
smallest  Ada  250
smallest  Ben  900
largest  Ada  501
largest  Ben  900
average  Ada  375.5
average  Ben  900
```

Ada's invoices of 250 and 501 cents both pass the inclusive filter. Ben's
100-cent invoice and Eli's missing amount drop out before grouping.
`COUNT(cents)` counts qualifying non-null amounts. The example uses
`Agg::mean` for `AVG`, which returns `Float64`. The other four operations return
`Int64`. DataFrame sorts null keys first. The example returns distinct binding,
filter, report and sort errors, including sum overflow from the report.

## Grammar

```sql
SELECT key, aggregate(value) AS alias
FROM table
WHERE value >= minimum
GROUP BY key
ORDER BY key
```

- The four identifier positions use `[A-Za-z_][A-Za-z_0-9]*`. The parser retains their spelling in the `String` fields `Plan.key`, `Plan.value`, `Plan.alias` and `Plan.table`. The grammar checks the shape of each name. Binding checks the supplied schema.
- `aggregate` is one of `SUM`, `COUNT`, `MIN`, `MAX` or `AVG`. Each takes one column. `COUNT(*)` and `COUNT(DISTINCT value)` are outside the grammar.
- The filter column must equal the aggregate argument. The grouping and ordering columns must equal the first selected column. Both comparisons are case-sensitive.
- The literal is one or more decimal digits in the range 0 through 9223372036854775807. Leading zeros are allowed. The result is `Plan.minimum`, an `i64`.
- Keywords use uppercase letters. Separate words with spaces, tabs, carriage returns or line feeds. Whitespace around punctuation is optional. The two bytes of `>=` must be adjacent.
- One trailing semicolon is optional. Comments, multiple statements, quoted names, expressions, joins, other aggregates and explicit sort directions are outside this grammar.

## Errors

Both parsers stop at the first failed expectation from left to right.
`ParseError.offset` is the zero-based byte offset of the unexpected token,
or the input length if a token is missing at the end. `ParseError.expected`
identifies the required token or role in the [Expected enum](src/lib.rt).

1. Both parsers check `SELECT`, the key and the comma before looking for an operation.
2. At the operation, `parse` requires `SUM`. It reports `Expected::Sum` at byte 9 of `SELECT x,COUNT(*)`. `parse_aggregate` reports `Expected::AggregateName` for a missing or unknown operation, including lowercase names.
3. After recognizing an operation, `parse_aggregate` checks its argument. The same `COUNT(*)` example fails at byte 15 with `Expected::Value`. Both parsers check the alias and source before the predicate, then check `GROUP BY`, `ORDER BY` and the end of input. `Expected::SameValue` and `Expected::SameKey` identify mismatched column references.

Exhaustive matches on `Expected` need a branch for `AggregateName` on main.

`bind` reports the first error in this order.

1. `BindError::MissingTable` means the plan names a different table.
2. `BindError::AliasConflict` means the alias repeats the output key.
3. For `Role::Key`, then `Role::Value`, `Missing(role)` and `Ambiguous(role)` report zero or multiple matches. A unique match of the wrong type gives `Unsupported(role, actual)`. Use `plan.key` or `plan.value` for the offending name.

`execute` reports `ExecuteError::Bind(error)` first, using the binding rules above.
It then checks every column, including unused ones. `LengthMismatch(index)`
identifies the first zero-based column whose length differs from column zero.
`Overflow` means a running total or count exceeded its accumulator type.
An error discards the entire result.

## Verification

- `./run test` runs the [SUM parser cases](tests/main.rt), [aggregate cases](tests/aggregate.rt), [schema cases](tests/bind.rt) and [execution cases](tests/execute.rt) against the public interface.
- `./run prove` checks the library against the [AnTT specification](specs/Lib.antt). The contract relates the input bytes to the complete plan or the first error, including its byte position and expected token. The binding contract specifies the exact positions or binding error and guarantees that both positions are in bounds on success.
- `./run check` runs the tests, standalone examples and proofs. The runner compiles executable examples and tests with `--unproved` separately from the Bazel proof build.

The execution contract specifies binding and length errors, the filtered rows, key order, aggregate arithmetic and overflow. The separate DataFrame example is outside the library proof.

Licensed under [Apache-2.0](LICENSE).

## Next steps

Define quoted identifier rules before adding projections and joins.
