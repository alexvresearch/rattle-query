<p align="center"><img src="assets/query.svg" width="90" alt=""></p>
<h1 align="center">SQL queries for Rattle</h1>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#bind-a-schema">Binding</a> · <a href="#group-invoices-in-dataframe">DataFrame</a> · <a href="#grammar">Grammar</a> · <a href="#errors">Errors</a> · <a href="#verification">Verification</a> · <a href="LICENSE">License</a></p>

`query::parse` turns one SQL query into a typed plan for a grouped sum. `query::bind` on main checks it against a table schema and returns the source column positions. A caller can then filter rows, sum one integer column per key and return the groups in ascending key order.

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

## Bind a schema

Pass the source name and a slice of `Field` values in column order to
`bind(plan: &Plan, table: &str, fields: &[Field]) -> Result<Binding, BindError>`.
Use the returned zero-based `Binding.key` and `Binding.value` positions with that
same schema. Keep the output name and filter threshold from `Plan.alias` and
`Plan.minimum`.

- Match the table and both columns by exact spelling. Only names referenced by the plan need to be unique in the input.
- Use `DataType::Utf8` or `DataType::Int64` for a grouping key. The filter and sum need `DataType::Int64`. Mark all other field types `DataType::Other`. Unused fields may have any type.
- The output alias can reuse any input name except the projected key. An integer key may also be the summed column.

Binding checks schema metadata only. The caller supplies the table and decides how to handle nulls and arithmetic overflow during execution.

## Group invoices in DataFrame

The [invoice example](examples/dataframe/main.rt) reads field names and types
from a `RecordBatch`, binds the plan and uses the resolved positions to select
the filter, grouping and sum columns. It sorts the result by customer.
Run it with a local checkout of
[DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/c164179bcbc6dc7d1c728339dd7c07ad260cbd65).

```sh
./examples/dataframe/run.sh ../rattle-dataframe
```

```text
Ada  750
Ben  900
```

The amount of 250 counts toward Ada's total. A missing amount fails the
filter. DataFrame sorts null keys first. The example returns distinct binding,
filter, report and sort errors, including sum overflow from the report.

## Grammar

```sql
SELECT key, SUM(value) AS alias
FROM table
WHERE value >= minimum
GROUP BY key
ORDER BY key
```

- The four identifier positions use `[A-Za-z_][A-Za-z_0-9]*`. The parser retains their spelling in the `String` fields `Plan.key`, `Plan.value`, `Plan.alias` and `Plan.table`. The grammar checks the shape of each name. Binding checks the supplied schema.
- The filter column must equal the summed column. The grouping and ordering columns must equal the first selected column. Both comparisons are case-sensitive.
- The literal is one or more decimal digits in the range 0 through 9223372036854775807. Leading zeros are allowed. The result is `Plan.minimum`, an `i64`.
- Keywords use uppercase letters. Separate words with spaces, tabs, carriage returns or line feeds. Whitespace around punctuation is optional. The two bytes of `>=` must be adjacent.
- One trailing semicolon is optional. Comments, multiple statements, quoted names, expressions, joins, other aggregates and explicit sort directions are outside this grammar.

## Errors

`parse(input: &str) -> Result<Plan, ParseError>` reports the first failed expectation. `ParseError.offset` is the zero-based byte offset of the unexpected token, or the input length if a token is missing at the end. `ParseError.expected` identifies the required token or role in the [Expected enum](src/lib.rt). For example, `SELECT *` gives `Expected::Key` at byte 7. `Expected::SameValue` and `Expected::SameKey` identify repeated column references.

`bind` reports the first error in this order.

1. `BindError::MissingTable` means the plan names a different table.
2. `BindError::AliasConflict` means the alias repeats the output key.
3. For `Role::Key`, then `Role::Value`, `Missing(role)` and `Ambiguous(role)` report zero or multiple matches. A unique match of the wrong type gives `Unsupported(role, actual)`. Use `plan.key` or `plan.value` for the offending name.

## Verification

- `./run test` runs the [parser cases](tests/main.rt) and [schema cases](tests/bind.rt) against the public interface.
- `./run prove` checks the library against the [AnTT specification](specs/Lib.antt). The contract relates the input bytes to the complete plan or the first error, including its byte position and expected token. The binding contract specifies the exact positions or binding error and guarantees that both positions are in bounds on success.
- `./run check` runs the tests, example and proofs. The runner compiles executable examples and tests with `--unproved` separately from the Bazel proof build.

The proofs cover parsing and binding. The DataFrame example and aggregate arithmetic are outside the library proof.

Licensed under [Apache-2.0](LICENSE).

## Next steps

Define quoted identifier rules and null ordering before adding projections and joins.
