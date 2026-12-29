# Report meter readings when the clock repeats an hour

On 1 November 2026, meter `A_1` reported 01:30 in New York at two distinct
UTC instants. The offsets were −04:00 and −05:00. Sort on
the UTC instant and keep the offset alongside the local time so the two
readings stay distinct.

Run the [report](main.rt) from a checkout of Query with these optional
libraries alongside it. The links point to the revisions used together.

- [DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/b24ac41580ed9272b56ddbc02e6c6eb18f4808e9) reads the two CSV files and writes and reads Parquet.
- [Time Zones](https://github.com/alexvresearch/rattle-timezones/tree/cbd2f7476fa91b752ac2782e0ec74d08a36659ef) supplies the New York clock rules.
- [Statistics](https://github.com/alexvresearch/rattle-statistics/tree/397d533848f966650d64e46e5715e51f56b22614) computes sample covariance on complete pairs.

Use Query from `main` with support for named `WITH` columns. Run these
commands from the Query root. The script builds the application without
proofs in a temporary Docker environment. The Parquet file stays there.
Only the redirected report is saved on the host.

```sh
mkdir -p .work
sh examples/dataframe/readings/run.sh ../rattle-dataframe ../rattle-statistics ../rattle-timezones > .work/readings.txt
```

## Follow a reading through the report

1. The first supplier sends 32-bit site identifiers and the second sends
   64-bit identifiers. Use `concat_promoting` to widen the narrow column.
   Empty numeric fields and `N/A` in numeric columns represent missing values.
2. The [adapter](../adapter.rt) converts the batch into a Query table.
   Run the same prepared statement on a batch built in memory, the
   combined CSV batch and the batch read back from Parquet.
   The statement binds `A!_%` with `ESCAPE '!'` to match the
   literal prefix `A_`. A left join keeps readings without a matching site.
3. Order by UTC seconds and the input sequence number. Display local time
   and the offset in seconds. Readings 1 and 5 illustrate the clock change.

```text
csv|1|1793511000|2026-11-01T01:30:00|-14400|A_1|west
csv|5|1793514600|2026-11-01T01:30:00|-18000|A_1|west
```

4. Keep the complete pairs for site 7. Reading 2 has no baseline, so the
   sample uses only readings 1, 5 and 7.

## Cross-check the output

The optional [checker](check.py) uses Python 3.10 or newer, SQLite and the
system time zone database. It reads the CSV files independently and checks
all seven rows from each input path, including their order.

```sh
python3 examples/dataframe/readings/check.py < .work/readings.txt
```

The expected result is seven matching readings per input path, three
complete pairs and a sample covariance of 9.333333333.

The sample uses small local files, one zone and UTC timestamps in whole
seconds. It holds a complete table in memory. The application uses assertions
for these known fixtures. Handle parse, conversion and query errors explicitly
when adapting it to other files.

## Count by local day

[days.rt](days.rt) counts rides per New York day. Pass its name last.

```sh
sh examples/dataframe/readings/run.sh ../rattle-dataframe ../rattle-statistics ../rattle-timezones days.rt
```

The clock skips an hour on 8 March 2026 and repeats one on 1 November, so
those days last 23 and 25 hours. Time Zones turns each UTC instant into the
date on the clock, and SQL groups by that date. A missing time stays missing.

```text
day  2026-03-08  3
hours  2026-03-08  2026-03-08 05:00:00  23  3
hours  2026-11-01  2026-11-01 04:00:00  25  3
```

SQL holds a clock reading as a plain `TIMESTAMP`. To turn one back into an
instant, choose what a skipped or repeated reading means.

| `Choice` | 02:30 on 8 March | 01:30 on 1 November |
| --- | --- | --- |
| `Only` | Error with the row, `Skipped` | Error with the row, `Repeated` |
| `Earliest` | 07:30 UTC | 05:30 UTC |
| `Latest` | 06:30 UTC | 06:30 UTC |
