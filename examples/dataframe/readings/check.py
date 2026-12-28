"""Compare the report on standard input with an independent SQLite query."""

import csv
import datetime
import math
import sqlite3
import statistics
import sys
from pathlib import Path
from zoneinfo import ZoneInfo


def reference():
    root = Path(__file__).resolve().parent
    ny = ZoneInfo("America/New_York")
    db = sqlite3.connect(":memory:")
    db.executescript("""
        PRAGMA case_sensitive_like = ON;
        CREATE TABLE events(seq INTEGER, at INTEGER, site INTEGER, meter TEXT,
                            measured REAL, baseline REAL);
        CREATE TABLE places(id INTEGER, station TEXT);
        INSERT INTO places VALUES (7, 'west'), (8, 'east'), (NULL, 'bad');
    """)
    for name in ("first.csv", "second.csv"):
        with (root / name).open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source):
                at = datetime.datetime.strptime(row["at"], "%Y-%m-%dT%H:%M:%SZ")
                seconds = int(at.replace(tzinfo=datetime.timezone.utc).timestamp())
                db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)", (
                    int(row["seq"]), seconds, int(row["site"]) if row["site"] else None,
                    row["meter"], number(row["measured"]), number(row["baseline"]),
                ))

    expected, measured, baseline = [], [], []
    rows = db.execute("""
        SELECT seq, at, site, meter, station, measured, baseline
        FROM events LEFT JOIN places ON site = id
        WHERE meter LIKE ? ESCAPE '!' ORDER BY at, seq
    """, ("A!_%",))
    for seq, at, site, meter, station, x, y in rows:
        local = datetime.datetime.fromtimestamp(at, ny)
        offset = int(local.utcoffset().total_seconds())
        expected.append([
            str(seq), str(at), local.strftime("%Y-%m-%dT%H:%M:%S"), str(offset),
            meter, station or "missing",
        ])
        if site == 7 and x is not None and y is not None:
            measured.append(x)
            baseline.append(y)

    db.close()
    return expected, len(measured), statistics.covariance(measured, baseline)


def number(field):
    return None if field in ("", "N/A") else float(field)


def check(stream):
    expected, count, covariance = reference()
    reports = {name: [] for name in ("memory", "csv", "parquet")}
    summary = {}
    for line in stream:
        label, *fields = line.rstrip("\n").split("|")
        if label == "pairs":
            name, pairs, value = fields
            if name in summary or name not in reports:
                raise ValueError(f"Unexpected summary for {name}")
            summary[name] = (int(pairs), float(value))
        else:
            reports[label].append(fields)
    for name, actual in reports.items():
        if actual != expected:
            raise ValueError(f"{name} rows differ from SQLite and zoneinfo")
        n, value = summary[name]
        if n != count or not math.isclose(value, covariance, abs_tol=1e-8, rel_tol=0):
            raise ValueError(f"{name} paired covariance differs from Python")
    print(f"All three reports agree on {len(expected)} readings, "
          f"{count} complete pairs and covariance {covariance:.9f}.")


if __name__ == "__main__":
    check(sys.stdin)
