<p align="center"><img src="assets/query.svg" width="90" alt=""></p>
<h1 align="center">SQL queries for Rattle</h1>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#group-invoices-in-dataframe">DataFrame</a> · <a href="#grammar">Grammar</a> · <a href="#errors">Errors</a> · <a href="#verification">Verification</a> · <a href="LICENSE">License</a></p>

`query::parse` turns one SQL query into a typed plan for a grouped sum. A caller can use the plan to find a table, filter rows, sum one integer column per key and return the groups in ascending key order. The caller owns schema checks and execution.

## Quick start

From the source checkout, run `./run example` with Docker running. The runner uses the x86-64 Linux Rattle image pinned in [toolchain.sh](toolchain.sh).

```rust
use query::parse;

fn main() {
    let sql = "SELECT customer, SUM(cents) AS total FROM invoices WHERE cents >= 250 GROUP BY customer ORDER BY customer;";
    let plan = parse(sql).unwrap();
    println!("{}  {}  {}  {}  {}", plan.table, plan.key, plan.value, plan.alias, plan.minimum);
}
```

```text
invoices  customer  cents  total  250
```

The library target is `//:query` in Bazel module `rattle_query`. Its only dependency is the Rattle standard library. For a local Bazel consumer, add a `bazel_dep(name = "rattle_query")`, set a `local_path_override` for the checkout and depend on `@rattle_query//:query`.

## Group invoices in DataFrame

The [invoice example](examples/dataframe/main.rt) binds the plan above to
a known schema. It filters the rows, updates a grouped report and sorts
the result by customer. Run it with a local checkout of
[DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/c164179bcbc6dc7d1c728339dd7c07ad260cbd65).

```sh
./examples/dataframe/run.sh ../rattle-dataframe
```

```text
Ada  750
Ben  900
```

The amount of 250 counts toward Ada's total. A missing amount fails the
filter. The example assumes present customer names and an integer amount.
It propagates sum overflow. Check the schema before running a query from
another source.

## Grammar

```sql
SELECT key, SUM(value) AS alias
FROM table
WHERE value >= minimum
GROUP BY key
ORDER BY key
```

- The four identifier positions use `[A-Za-z_][A-Za-z_0-9]*`. The parser retains their spelling in the `String` fields `Plan.key`, `Plan.value`, `Plan.alias` and `Plan.table`. The grammar checks the shape of each name. A consumer must decide which names its schema and SQL dialect permit.
- The filter column must equal the summed column. The grouping and ordering columns must equal the first selected column. Both comparisons are case-sensitive.
- The literal is one or more decimal digits in the range 0 through 9223372036854775807. Leading zeros are allowed. The result is `Plan.minimum`, an `i64`.
- Keywords use uppercase letters. Separate words with spaces, tabs, carriage returns or line feeds. Whitespace around punctuation is optional. The two bytes of `>=` must be adjacent.
- One trailing semicolon is optional. Comments, multiple statements, quoted names, expressions, joins, other aggregates and explicit sort directions are outside this grammar.

## Errors

`parse(input: &str) -> Result<Plan, ParseError>` reports the first failed expectation. `ParseError.offset` is the zero-based byte offset of the unexpected token, or the input length if a token is missing at the end. `ParseError.expected` identifies the required token or role in the [Expected enum](src/lib.rt). For example, `SELECT *` gives `Expected::Key` at byte 7. `Expected::SameValue` and `Expected::SameKey` identify repeated column references.

## Verification

- `./run test` runs the [parser cases](tests/main.rt) against the public interface.
- `./run prove` checks the library against the [AnTT specification](specs/Lib.antt). The contract relates the input bytes to the complete plan or the first error, including its byte position and expected token.
- `./run check` runs the tests, example and proofs. The runner compiles executable examples and tests with `--unproved` separately from the Bazel proof build.

The specification covers this grammar. Database behavior, schema binding and aggregate arithmetic are outside the parser.

Licensed under [Apache-2.0](LICENSE).

## Next steps

Bind plans to a schema with typed errors for missing columns and unsupported types. Check identifier rules and null ordering before adding projections and joins.
