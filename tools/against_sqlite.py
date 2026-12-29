"""Runs the same queries here and in SQLite, and lists every difference.

usage: python3 tools/against_sqlite.py [random queries] [seed]
"""
import math, pathlib, random, sqlite3, subprocess, sys

root = pathlib.Path(__file__).resolve().parent.parent
count, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 300, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rng = random.Random(seed)
words = ["Ada", "Ben", "", "ada", "Zoë", "100%", "a_b", "日本", "Ben Li", None]
floats = [0.0, -0.0, 1.5, -2.25, 1e300, 3.0, 0.1, None]
def ints(n, low, high, null): return [None if rng.random() < null else rng.randint(low, high) for _ in range(n)]
tables = {
    "a": {"id": ("INTEGER", ints(23, 0, 9, .1)), "k": ("INTEGER", ints(23, -3, 3, .2)),
          "s": ("TEXT", [rng.choice(words) for _ in range(23)]), "x": ("REAL", [rng.choice(floats) for _ in range(23)])},
    "b": {"id": ("INTEGER", ints(17, 0, 9, .1)), "v": ("INTEGER", ints(17, -50, 50, .1)),
          "t": ("TEXT", [rng.choice(words) for _ in range(17)])},
    "e": {"id": ("INTEGER", []), "s": ("TEXT", [])},
}
fixed = [q.strip() for q in (root / "tools" / "queries.sql").read_text().split(";") if q.strip()]

# Subqueries that use the row around them. A group's key has to repeat exactly, so those have none.
correlated = True
def inner(d, cols):
    name = rng.choice(["b", "a"])
    alias = f"q{rng.randint(0, 999)}"
    own = {"b": {"i": ["id", "v"], "t": ["t"]}, "a": {"i": ["id", "k"], "t": ["s"]}}[name]
    own = {kind: [f"{alias}.{c}" for c in names] for kind, names in own.items()}
    link = rng.choice([
        f"{rng.choice(own['i'])} {rng.choice(['=', '=', '<', '>='])} {rng.choice(cols['i'])}",
        f"{rng.choice(own['t'])} = {rng.choice(cols['t'])}",
        f"{rng.choice(own['i'])} = {rng.choice(cols['i'])} AND {test(max(d - 1, 0), {k: own[k] + cols[k] for k in own})}"])
    return own, f"FROM {name} AS {alias} WHERE {link}"
def asked(d, cols):
    own, rest = inner(d, cols)
    r = rng.random()
    if r < .4: return f"(SELECT COUNT(*) {rest})"
    if r < .8: return f"(SELECT {rng.choice(['MIN', 'MAX', 'SUM'])}({rng.choice(own['i'] + [own['i'][0] + ' + ' + cols['i'][0]])}) {rest})"
    return f"(SELECT {rng.choice(own['i'])} {rest} ORDER BY {', '.join(own['i'] + own['t'])} LIMIT 1)"
def number(d, cols):
    r = rng.random()
    if correlated and d > 0 and r > .93: return asked(d - 1, cols)
    if d == 0 or r < .45: return rng.choice(cols["i"]) if rng.random() < .75 else str(rng.randint(-4, 9))
    if r < .75: return f"({number(d-1, cols)} {rng.choice('+-*/%')} {number(d-1, cols)})"
    if r < .8: return f"(- {number(d-1, cols)})"
    if r < .87: return f"CASE WHEN {test(d-1, cols)} THEN {number(d-1, cols)} ELSE {number(d-1, cols)} END"
    if r < .92: return f"COALESCE({number(d-1, cols)}, {number(d-1, cols)})"
    if r < .96: return f"ABS({number(d-1, cols)})"
    return f"LENGTH({text(d-1, cols)})"
def text(d, cols):
    r = rng.random()
    if d == 0 or r < .6: return rng.choice(cols["t"]) if rng.random() < .8 else rng.choice(["'Ada'", "'b'", "''", "'%'"])
    if r < .7: return f"({text(d-1, cols)} || {text(d-1, cols)})"
    if r < .8: return f"SUBSTR({text(d-1, cols)}, {rng.randint(-4, 4)}, {rng.randint(-2, 4)})"
    if r < .87: return f"UPPER({text(d-1, cols)})"
    if r < .94: return f"REPLACE({text(d-1, cols)}, 'a', 'bb')"
    return f"TRIM({text(d-1, cols)})"
def test(d, cols):
    r = rng.random()
    if correlated and d > 0 and rng.random() < .12:
        own, rest = inner(d - 1, cols)
        if r < .5: return f"{rng.choice(['', 'NOT '])}EXISTS (SELECT 1 {rest})"
        return f"{number(d - 1, cols)} {rng.choice(['', 'NOT '])}IN (SELECT {rng.choice(own['i'])} {rest})"
    if d == 0 or r < .4: return f"{number(max(d-1,0), cols)} {rng.choice(['=','<>','<','<=','>','>='])} {number(max(d-1,0), cols)}"
    if r < .5: return f"{text(d-1, cols)} {rng.choice(['=','<>','<','>='])} {text(d-1, cols)}"
    if r < .6: return f"({test(d-1, cols)} {rng.choice(['AND','OR'])} {test(d-1, cols)})"
    if r < .66: return f"NOT ({test(d-1, cols)})"
    if r < .74: return f"{number(d-1, cols)} IS {rng.choice(['','NOT '])}NULL"
    if r < .78: return f"{number(d-1, cols)} {rng.choice(['','NOT '])}IN (SELECT {rng.choice(['v FROM b', 'id FROM b', 'v FROM b WHERE v IS NOT NULL', 'id FROM e', 'v * 1000 FROM b WHERE id > 4'])})"
    if r < .8: return f"{text(d-1, cols)} {rng.choice(['','NOT '])}IN (SELECT {rng.choice(['t FROM b', 't FROM b WHERE t IS NOT NULL', 's FROM e'])})"
    if r < .84: return f"{number(d-1, cols)} {rng.choice(['','NOT '])}IN ({number(0, cols)}, {number(0, cols)}, NULL)"
    if r < .9: return f"{number(d-1, cols)} {rng.choice(['','NOT '])}BETWEEN {number(0, cols)} AND {number(0, cols)}"
    return f"{text(d-1, cols)} LIKE {rng.choice(['%', '_da', 'A%', '%n%', '__', '%_%', '日_']).join([chr(39)]*2)}"
one = {"i": ["a.id", "a.k"], "t": ["a.s"]}
two = {"i": ["a.id", "a.k", "b.v", "b.id"], "t": ["a.s", "b.t"]}
def random_query():
    global correlated
    correlated = False
    joined = rng.random() < .5
    cols = two if joined else one
    source = "a" + (f" {rng.choice(['JOIN','LEFT JOIN','RIGHT JOIN','FULL JOIN'])} b ON {rng.choice(['a.id = b.id', 'a.id = b.id AND a.k < b.v', 'b.id = a.k AND a.s = b.t', test(1, two)])}" if joined else "")
    correlated = True
    where = f" WHERE {test(2, cols)}" if rng.random() < .6 else ""
    if rng.random() < .5:
        correlated = False
        keys = [rng.choice([number(1, cols), text(1, cols)]) for _ in range(rng.randint(0, 2))]
        keys = [k for k in keys if ("." in k) and not k.lstrip("-").isdigit() and not k.startswith("'")]
        correlated = True
        sums = [f"{rng.choice(['COUNT','SUM','MIN','MAX','AVG','COUNT(DISTINCT','SUM(DISTINCT'])}" for _ in range(rng.randint(1, 3))]
        sums = [(s if "(" in s else s + "(") + (" " + number(1, cols)) + ")" for s in sums] + ["COUNT(*)"]
        having = f" HAVING COUNT(*) > {rng.randint(0, 2)}" if rng.random() < .4 else ""
        return f"SELECT {', '.join(keys + sums)} FROM {source}{where}" + (f" GROUP BY {', '.join(keys)}" if keys else "") + having
    items = [rng.choice([number, text])(2, cols) for _ in range(rng.randint(1, 3))]
    items += [f"CASE WHEN {test(2, cols)} THEN 1 ELSE 0 END"]
    order = " ORDER BY " + ", ".join(f"{i+1}{rng.choice(['', ' DESC'])}" for i in range(len(items))) if rng.random() < .5 else ""
    limit = f" LIMIT {rng.randint(0, 40)} OFFSET {rng.randint(0, 30)}" if order and rng.random() < .5 else ""
    return f"SELECT {rng.choice(['', 'DISTINCT '])}{', '.join(items)} FROM {source}{where}{order}{limit}"
def recursive_query():
    """Walks the pairs in b, or counts, with rows that SQLite and these rounds find alike."""
    every = rng.choice(["", " ALL"])
    seed = rng.choice(["SELECT 1, 0", "SELECT id, 0 FROM a", "SELECT DISTINCT id, k FROM a", "VALUES (1, 0), (4, 2), (1, 0)", "SELECT id, 0 FROM e"])
    deep = rng.randint(1, 5)
    item = rng.choice(["b.v % 10", "b.id", "r.n + 1", "(r.n * 3 + b.id) % 7", "ABS(b.v) % 4 - r.n"])
    link = rng.choice(["JOIN b ON b.id = r.n", "JOIN b ON b.id = r.n AND b.v > 0", "JOIN b ON b.id = r.n + r.d", "JOIN (SELECT DISTINCT id, v FROM b WHERE v % 2 = 0) AS b ON b.id = r.n"])
    more = rng.choice(["", " AND r.n IS NOT NULL", f" AND r.n <> {rng.randint(0, 9)}", " AND r.n IN (SELECT id FROM a)", " AND EXISTS (SELECT 1 FROM a WHERE a.id = r.n)"])
    step = f"SELECT {item}, r.d + 1 FROM r {link} WHERE r.d < {deep}{more}"
    if every == "" and rng.random() < .5:
        step = f"SELECT {rng.choice(['b.v % 10', 'b.id', '(r.n * 3 + b.id) % 7'])}, r.d FROM r {link} WHERE 1 = 1{more}"
    after = rng.choice(["SELECT n, d FROM r", "SELECT d, COUNT(*), SUM(n) FROM r GROUP BY d", "SELECT n FROM r ORDER BY n LIMIT 5", "SELECT a.s, r.n FROM a JOIN r ON a.id = r.n"])
    return f"WITH RECURSIVE r(n, d) AS ({seed} UNION{every} {step}) {after}"
def window_query():
    """One window with several keys. The last order key is the row's own place, or ties decide."""
    keys = ["id", "k", "s", "k % 2", "id > 4"]
    part = rng.sample(keys, rng.randint(0, 3))
    order = [f"{key}{rng.choice(['', ' DESC'])}" for key in rng.sample(keys, rng.randint(0, 3))]
    total = rng.choice(["SUM(k)", "COUNT(*)", "COUNT(k)", "AVG(id)", "MIN(s)", "MAX(id)", "MIN(k * id)", "SUM(id + k)", "RANK()", "DENSE_RANK()"])
    if total.endswith("K()") and not order: order = ["id"]
    frame = ""
    if not total.endswith("K()") and rng.random() < .4:
        order.append("n")
        frame = " ROWS " + rng.choice(["UNBOUNDED PRECEDING", "BETWEEN UNBOUNDED PRECEDING AND 2 PRECEDING", "BETWEEN UNBOUNDED PRECEDING AND 1 FOLLOWING",
            "BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING", "BETWEEN 2 PRECEDING AND 1 FOLLOWING", "BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING"])
    over = " ".join((["PARTITION BY " + ", ".join(part)] if part else []) + (["ORDER BY " + ", ".join(order)] if order else [])) + frame
    return f"WITH w AS (SELECT id, k, s, id * 100 + COALESCE(k, 9) AS n FROM a WHERE id IS NOT NULL GROUP BY id, k, s) SELECT id, k, s, {total} OVER ({over}) AS o FROM w ORDER BY 1, 2, 3, 4"
def any_query():
    pick = rng.random()
    return random_query() if pick < .7 else recursive_query() if pick < .85 else window_query()
queries = fixed + [any_query() for _ in range(count)]

base = sqlite3.connect(":memory:")
base.execute("PRAGMA case_sensitive_like = ON")
for name, cols in tables.items():
    base.execute(f"CREATE TABLE {name} ({', '.join(f'{c} {t}' for c, (t, _) in cols.items())})")
    base.executemany(f"INSERT INTO {name} VALUES ({','.join('?' * len(cols))})", list(zip(*[v for _, v in cols.values()])))

def quoted(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
def cell(v, kind):
    if v is None: return "None"
    return f"Some({quoted(v)}.to_string())" if kind == "TEXT" else f"Some({float(v)!r})" if kind == "REAL" else f"Some({v})"
make = {"INTEGER": "ints", "REAL": "floats", "TEXT": "texts"}
lines = ["use query::{Cell, Column, Table, query};", (root / "tools" / "show.rt").read_text(), "fn tables() -> Vec<Table> { vec!["]
for name, cols in tables.items():
    lines.append(f"Table::new({quoted(name)}, vec![")
    for c, (t, v) in cols.items(): lines.append(f"Column::{make[t]}({quoted(c)}, vec![{', '.join(cell(x, t) for x in v)}]),")
    lines.append("]),")
lines.append("] }")
for start in range(0, len(queries), 50):
    lines.append(f"fn part{start}(t: &[Table]) {{")
    lines += [f"show({i}, {quoted(q)}, t);" for i, q in list(enumerate(queries))[start:start + 50]]
    lines.append("}")
lines.append("fn main() { let t = tables(); " + " ".join(f"part{s}(&t);" for s in range(0, len(queries), 50)) + " }")
work = root / "examples" / "against_sqlite_generated.rt"
work.write_text("\n".join(lines))
try: run = subprocess.run(["./run", "examples/against_sqlite_generated.rt"], cwd=root, capture_output=True, text=True)
finally: work.unlink()
if run.returncode: sys.exit(run.stderr[-3000:])

# show emits one header per query, even for an empty table.
ours = []
for line in run.stdout.splitlines():
    index, *record = line.split("\x1f")
    if record == ["ok"] or (len(record) == 2 and record[0] == "error" and record[1]):
        if len(ours) >= len(queries) or index != str(len(ours)):
            sys.exit(f"unexpected query header {line!r}, expected #{len(ours)}")
        ours.append([record])
    elif (len(record) >= 2 and record[0] == "row" and ours
          and index == str(len(ours) - 1) and ours[-1][0] == ["ok"]):
        ours[-1].append(record)
    else:
        sys.exit(f"invalid query output: {line!r}")
if len(ours) != len(queries):
    sys.exit(f"missing result for #{len(ours)} {queries[len(ours)]}")

def norm(v):
    if v is None: return ("n",)
    if isinstance(v, (int, float)): return ("f", float(f"{v:.12g}") + 0.0)
    return ("t", v)
def parse(c):
    if c == "n": return ("n",)
    if c.startswith("t"): return ("t", c[1:])
    if c in ("btrue", "bfalse"): return ("f", 1.0 if c == "btrue" else 0.0)
    try:
        if c.startswith("i"): return norm(float(int(c[1:])))
        if c.startswith("f"): return norm(float(c[1:]))
    except (ValueError, OverflowError):
        pass
    sys.exit(f"invalid query cell: {c!r}")
def outside(q):
    """The text outside all parentheses."""
    depth, kept = 0, []
    for c in q:
        depth += (c == "(") - (c == ")")
        if depth == 0: kept.append(c)
    return "".join(kept)
wrong = errors = 0
for i, q in enumerate(queries):
    mine = ours[i]
    try: theirs = [tuple(map(norm, r)) for r in base.execute(q).fetchall()]
    except sqlite3.Error as e: theirs = f"error {e}"
    if mine[0][0] == "error":
        errors += 1
        if isinstance(theirs, str) or i >= len(fixed) and "Overflow" in mine[0][1]: continue
        print(f"#{i} {q}\n  here   {mine[0][1:]}\n  sqlite {theirs[:4]}"); wrong += 1; continue
    got = [tuple(map(parse, r[1:])) for r in mine[1:]]
    same = got == theirs if " ORDER BY " in outside(q.upper()) else sorted(got) == sorted(theirs) if not isinstance(theirs, str) else False
    if not same:
        wrong += 1
        if isinstance(theirs, str): print(f"#{i} {q}\n  here   {got[:3]}\n  sqlite {theirs}"); continue
        if wrong <= 25: print(f"#{i} {q}\n  here   {len(got)} {[r for r in got if r not in theirs][:3]}\n  sqlite {len(theirs) if not isinstance(theirs, str) else theirs} {[r for r in theirs if r not in got][:3]}")
print(f"{len(queries)} queries, {wrong} differ, {errors} errors in both or overflows")
sys.exit(wrong > 0)
