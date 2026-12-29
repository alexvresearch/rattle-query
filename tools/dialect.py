"""Writes docs/dialect.md from the cases in tests/dialect.rt and SQLite's answers.

usage: python3 tools/dialect.py [--check]
"""
import pathlib, re, sqlite3, sys

root = pathlib.Path(__file__).resolve().parent.parent
source = (root / "tests" / "dialect.rt").read_text()
cases = re.findall(r'^    case\(t, "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)"\);$', source, re.M)
assert len(cases) == source.count("    case(t,"), "a case has another form"

base = sqlite3.connect(":memory:")
base.execute("CREATE TABLE t (id INTEGER, n INTEGER, s TEXT)")
base.executemany("INSERT INTO t VALUES (?, ?, ?)", [(1, 5, "Ada"), (2, None, "ada"), (3, 5, None), (4, 7, "Zoë")])

def shown(cell): return "NULL" if cell is None else str(cell)
def theirs(sql):
    try: return "; ".join(", ".join(map(shown, row)) for row in base.execute(sql).fetchall())
    except sqlite3.Error: return "Error"
def plain(answer): return re.sub(r"\btrue\b", "1", re.sub(r"\bfalse\b", "0", answer))
def code(text): return "`" + text.replace("|", "\\|") + "`"

lines = ["# Dialect", "",
    "What each query gives, the version that first gave it, and SQLite " + sqlite3.sqlite_version + "'s answer if it differs.",
    "SQLite writes true and false as 1 and 0, which counts as the same here. `Overflow at 27`",
    "is the problem and the byte in the query where it shows. Rows are separated by semicolons.", "",
    "[dialect.rt](../tests/dialect.rt) checks these answers. The queries read this table `t`.", "",
    "| id | n | s |", "| --- | --- | --- |", "| 1 | 5 | Ada |", "| 2 | NULL | ada |", "| 3 | 5 | NULL |", "| 4 | 7 | Zoë |"]
area = None
for version, part, sql, answer in cases:
    if part != area:
        lines += ["", f"## {part}", "", "| Query | Answer | Since | SQLite |", "| --- | --- | --- | --- |"]
        area = part
    other = theirs(sql)
    same = other == plain(answer) or (other == "Error" and re.fullmatch(r"\w+ at \d+", answer))
    moved = sorted(other.split("; ")) == sorted(plain(answer).split("; "))
    verdict = "Same" if same else "Same rows, other order" if moved else other if other == "Error" else code(other)
    lines.append(f"| {code(sql)} | {code(answer)} | {version} | {verdict} |")
text = "\n".join(lines) + "\n"
page = root / "docs" / "dialect.md"
if "--check" in sys.argv[1:]:
    if page.read_text() != text: sys.exit("docs/dialect.md is out of date, run python3 tools/dialect.py")
else: page.write_text(text)
