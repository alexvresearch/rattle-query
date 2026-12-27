# Changelog

## Unreleased (main)

- `TRIM`, `LTRIM` and `RTRIM` now accept a second text argument listing the
  characters to remove. One argument still trims spaces.

## 0.1.0

The first release.

- Run `SELECT` with joins, groups, subqueries, set operations and ordering
  on tables in memory. The [SQL guide](docs/README.md) lists all of it.
- Parse once with `Statement` and run with other values in place of each `?`.
- Every error names its problem and the byte in the SQL text.
- Every function has a proved contract.

This replaces the earlier functions on `main`, such as `parse_projection`,
`execute` and `equijoin`. One call to `query` now does what they did.
