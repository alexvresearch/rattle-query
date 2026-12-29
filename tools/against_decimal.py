"""Random decimal arithmetic against Python's decimal module.

    python3 tools/against_decimal.py [COUNT] [SEED]
"""
import pathlib, random, subprocess, sys
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, getcontext

getcontext().prec = 80
count = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
root = pathlib.Path(__file__).resolve().parent.parent
LOW, HIGH = -2**63, 2**63 - 1

def units():
    kind = rng.random()
    if kind < .1: return rng.choice([LOW, HIGH, LOW + 1, 0, 1, -1])
    size = rng.choice([1, 2, 3, 5, 9, 14, 18])
    value = rng.randint(0, 10**size) * rng.choice([1, 1, 10, 100])
    if kind < .3: value = value // 10 * 10 + 5
    value = min(value, HIGH)
    return -value if rng.random() < .5 else value
def number(scale=None):
    scale = rng.choice([0, 1, 2, 2, 3, 6, 17, 18]) if scale is None else scale
    return units(), scale
def text(u, s):
    digits = str(abs(u)).rjust(s + 1, "0")
    return ("-" if u < 0 else "") + (digits if s == 0 else digits[:-s] + "." + digits[-s:])
def value(u, s): return Decimal(u).scaleb(-s)
def literal(u, s): return f"DECIMAL '{text(u, s)}'"
def fitted(it, s):
    u = it.scaleb(s)
    assert u == u.to_integral_value()
    return text(int(u), s) if LOW <= u <= HIGH else "Overflow"
def aligned(u, s, to): return LOW <= u * 10**(to - s) <= HIGH

def case():
    (a, s), (b, t) = number(), number()
    x, y, top = value(a, s), value(b, t), max(s, t)
    kind = rng.choice("add sub mul order order whole round round floor ceil abs neg cast cast digits int text".split())
    if kind in ("add", "sub"):
        sign = "+" if kind == "add" else "-"
        want = fitted(x + y if kind == "add" else x - y, top) if aligned(a, s, top) and aligned(b, t, top) else "Overflow"
        return f"{literal(a, s)} {sign} {literal(b, t)}", want
    if kind == "mul":
        if rng.random() < .7:
            a, b = a % 10**9, -(b % 10**9)
            s, t = rng.randint(0, 9), rng.randint(0, 9)
            x, y = value(a, s), value(b, t)
        return f"{literal(a, s)} * {literal(b, t)}", "Overflow" if s + t > 18 else fitted(x * y, s + t)
    if kind in ("order", "whole"):
        if kind == "whole": b, t = units(), 0
        elif rng.random() < .5 and s <= t and aligned(a, s, t): b = a * 10**(t - s) + rng.choice([-1, 0, 0, 1])
        if not LOW < b <= HIGH: b = 0
        x, y = value(a, s), value(b, t)
        op = rng.choice(["<", "<=", "=", "<>", ">", ">="])
        want = {"<": x < y, "<=": x <= y, "=": x == y, "<>": x != y, ">": x > y, ">=": x >= y}[op]
        other = f"{b}" if kind == "whole" else literal(b, t)
        return f"{literal(a, s)} {op} {other}", "true" if want else "false"
    if kind == "round":
        keep = rng.randint(-1, s + 1)
        step = Decimal(1).scaleb(-max(keep, 0))
        want = x if keep >= s else (x / step).to_integral_value(ROUND_HALF_UP) * step
        return f"ROUND({literal(a, s)}, {keep})", fitted(want, s)
    if kind in ("floor", "ceil"):
        return f"{kind.upper()}({literal(a, s)})", fitted(x.to_integral_value(ROUND_FLOOR if kind == "floor" else ROUND_CEILING), s)
    if kind == "abs": return f"ABS({literal(a, s)})", fitted(abs(x), s)
    if kind == "neg": return f"-{literal(a, s)}", fitted(-x, s)
    if kind == "cast":
        to = rng.randint(0, 18)
        moved = x.scaleb(to)
        fits = moved == moved.to_integral_value() and abs(moved) < 10**18
        source = f"'{text(a, s)}'" if rng.random() < .5 else literal(a, s)
        return f"CAST({source} AS DECIMAL(18, {to}))", text(int(moved), to) if fits else "Cast"
    if kind == "digits":
        most = rng.randint(max(s, 1), 18)
        return f"CAST({literal(a, s)} AS DECIMAL({most}, {s}))", text(a, s) if abs(a) < 10**most else "Cast"
    if kind == "int": return f"CAST({literal(a, s)} AS INTEGER)", str(int(x)) if x == x.to_integral_value() else "Cast"
    return f"CAST({literal(a, s)} AS TEXT)", text(a, s)

cases = [case() for _ in range(count)]
lines = ["use query::{Table, query};",
    "fn check(sql: &str, want: &str) -> usize {",
    "    let tables: Vec<Table> = Vec::new();",
    "    let got = match query(sql, &tables, &[]) { Ok(it) => it.line(0), Err(error) => format!(\"{:?}\", error.problem) };",
    "    if got.as_str() == want { return 0; }",
    "    println!(\"{sql}\\n  gives {got}\\n  not   {want}\");", "    1", "}"]
for start in range(0, count, 50):
    lines.append(f"fn part{start}() -> usize {{\n    let mut wrong = 0usize;")
    lines += [f'    wrong += check("SELECT {sql}", "{want}");' for sql, want in cases[start:start + 50]]
    lines.append("    wrong\n}")
lines.append("fn main() {\n    let mut wrong = 0usize;")
lines += [f"    wrong += part{start}();" for start in range(0, count, 50)]
lines.append(f'    println!("{count} answers, {{wrong}} differ");\n    if wrong > 0 {{ panic!("wrong decimals"); }}\n}}')
work = root / "examples" / "against_decimal_generated.rt"
work.write_text("\n".join(lines))
try: run = subprocess.run(["./run", "examples/against_decimal_generated.rt"], cwd=root, capture_output=True, text=True)
finally: work.unlink()
print(run.stdout[-3500:], end="")
if run.returncode: sys.exit(run.stderr[-2500:])
