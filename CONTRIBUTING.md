# Contributing to Rattle Query

## Run the checks

Use Docker with Linux x86-64 and AVX2. On Apple silicon it runs under
translation. The [runner](run) pins the Rattle image and streams the source
into it. To use your own build of the compiler instead, set
[`RATTLE_SOURCE`](docs/install.md#use-a-compiler-that-you-built).

| Command | What it checks |
| --- | --- |
| `./run test` | Known answers and errors |
| `./run test-optimized` | The same programs built with `-O3` |
| `./run prove` | The proofs of the whole library |
| `./run check` | Tests, examples and proofs |
| `python3 tools/against_decimal.py 1500 7` | 1,500 random decimal expressions from seed 7 against Python's `decimal` |
| `python3 tools/against_sqlite.py 1000 7` | 1,000 random queries from seed 7, and the [fixed ones](tools/queries.sql), against SQLite |
| `./run benches/speed.rt` | [Times of nine queries](benches/README.md) |

Tests, examples and benchmarks are built without proofs, and the compiler
prints a note about it. Check the exit status of `./run prove` for the library.

## Change or add something

1. Write what it returns in [specs](specs) first. Every function has a contract, without exceptions.
2. Add a query to [queries.sql](tools/queries.sql) if SQLite has the same feature.
3. Add a known answer or an error to the [tests](tests/main.rt).
4. Update the [SQL guide](docs/README.md) and the [changelog](CHANGELOG.md).

The code is plain Rattle. No file uses the Rust dialect.

## Proof coverage

Every function has a proved contract, public or not. It says that the function
returns what its specification returns, for every input, including which error
and at which byte. The proofs also rule out bad indices, integer overflow,
endless loops and panics in the library's own code.

| Specification | What it covers |
| --- | --- |
| [Lexing](specs/Lexing.antt) | Text to tokens |
| [Parsing](specs/Parsing.antt) | The grammar, with the order in which operators apply |
| [Binder](specs/Binder.antt) | Which column each name means, the kind of each expression, and which rows a join may match |
| [Cells](specs/Cells.antt), [Functions](specs/Functions.antt) | Every operator, cast and function, with nulls |
| [Dates](specs/Dates.antt) | The calendar, dates and times as text, and their parts |
| [Rows](specs/Rows.antt), [Summary](specs/Summary.antt) | An expression for one row, and an aggregate for a group |
| [Keys](specs/Keys.antt) | The order of rows, groups and distinct rows |
| [Runner](specs/Runner.antt) | Joins, filters, groups, set operations, `ORDER BY` and `LIMIT` |
| [Api](specs/Api.antt) | The public functions |

[Lookup](proofs/Lookup.antt) proves that probing the index built from
a subquery returns the same result as scanning its cells, including
nulls and errors.

[Calendar](proofs/Calendar.antt) proves that every date and time in the years
1 through 9999 reads back from its own text.

[Sorting](proofs/Sorting.antt) proves that sorting the keys with their row
numbers gives the order that filing each row under its key gives.
[Around](proofs/Around.antt) proves that a subquery with an outer row gives the
answer that its specification describes, however deeply queries nest.
[Recursion](proofs/Recursion.antt) proves that a recursive answer equals its
rounds written out, that a higher limit never changes it and that `UNION` adds no
row of an earlier round.
[Shortcuts](proofs/Shortcuts.antt) proves that the direct paths for a first
table, an empty filter, an answer in its own order and an operator with simple
operands give what the general rules give.

[Pages](proofs/Pages.antt) proves that bounded insertion keeps exactly
the first requested positions of the existing grouped sort and that
applying the offset and limit yields the same page.

[Rankings](proofs/Rankings.antt) checks successful assignments within a
partition against counts of earlier rows and earlier peer groups. It takes
the ordered groups from [Keys](specs/Keys.antt) as given. The
[ranking tests](tests/rankings.rt) independently count better scores and
earlier ties directly from input rows.

For `LAG` and `LEAD`, [the window lemmas](proofs/Lib.antt) check that a real
null wins over the default, a missing row uses the current row’s default
and the bounds check on a forward offset agrees with a lookup at the
mathematical sum.

[Frames](proofs/Frames.antt) proves that aggregating a clipped slice of
an ordered partition gives the same answer or error as visiting those
rows one at a time and applying the aggregate to the collected rows.
The [frame tests](tests/frames.rt) compare counts and sums with a
direct walk over the observations.

[Running](proofs/Running.antt) proves that one tally over a frame that only
grows gives the answer or error of every frame added up on its own.

### What is not proved

A specification can itself be wrong about SQL. That is why the same queries run
in SQLite too. It also describes the method: a join is specified with its
index, and nothing proves yet that this equals testing every pair of rows.
The proofs don't cover speed or memory. They rely on the toolchain and its
standard library.
