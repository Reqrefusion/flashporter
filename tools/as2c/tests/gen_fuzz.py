#!/usr/bin/env python3
"""Generated as2c tests: random (but repeatable) AS3 programs of int / uint / Number arithmetic, bit
operations, comparisons, conversions and assignments used as values, with the expected output computed
here by a model of the AS3 rules (ECMA-262 3rd edition as the AVM2 runs it):

  + - * / %        on Numbers (an int sum that overflows is a Number); a typed variable coerces on store
  & | ^ ~ << >>    ToInt32 of the operands, an int; >>> a uint; the shift count is & 31
  int(x) uint(x)   ToInt32 / ToUint32 (NaN and +-Infinity -> 0)
  (v = e)          the value is e BEFORE v's coercion (the SWF bytecode: dup, then convert_i/convert_u)
  trace            Numbers as Number.prototype.toString (shortest digits, exponent from 1e21 / below 1e-6)

Hand-written tests check what someone thought of; these check hundreds of combinations nobody wrote by
hand (Fear Less!'s obstacles depended on `0 >= (u = u - p)` with a uint, 2026-11-21).

    python tools/as2c/tests/gen_fuzz.py [files=8] [statements=60]
writes tests/cases/T_Fuzz<k>.as and .expected (run_tests.py runs them with the others).
"""
import math
import pathlib
import random
import sys
from decimal import Decimal

HERE = pathlib.Path(__file__).resolve().parent
CASES = HERE / "cases"


# ---- the model --------------------------------------------------------------------------------
def to_int32(x):
    if math.isnan(x) or math.isinf(x):
        return 0
    v = int(math.trunc(x)) % (1 << 32)
    return v - (1 << 32) if v >= (1 << 31) else v


def to_uint32(x):
    if math.isnan(x) or math.isinf(x):
        return 0
    return int(math.trunc(x)) % (1 << 32)


def coerce(t, x):
    if t == "int":
        return float(to_int32(x))
    if t == "uint":
        return float(to_uint32(x))
    return x


def js_num(x):
    if math.isnan(x):
        return "NaN"
    if math.isinf(x):
        return "Infinity" if x > 0 else "-Infinity"
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    d = Decimal(repr(abs(x)))
    t = d.as_tuple()
    digits = "".join(map(str, t.digits)).rstrip("0") or "0"
    # value = 0.digits * 10^n
    n = len(t.digits) + t.exponent
    k = len(digits)
    if k <= n <= 21:
        s = digits + "0" * (n - k)
    elif 0 < n <= 21:
        s = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        s = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        s = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return sign + s


def fmt(t, x):
    if t in ("int", "uint"):
        return str(int(x))
    if t == "Boolean":
        return "true" if x else "false"
    return js_num(x)


def js_mod(a, b):
    if math.isnan(a) or math.isnan(b) or math.isinf(a) or b == 0:
        return float("nan")
    if math.isinf(b):
        return a
    return math.fmod(a, b)


def js_div(a, b):
    if b == 0:
        if a == 0 or math.isnan(a):
            return float("nan")
        neg = (a < 0) != (math.copysign(1, b) < 0)
        return float("-inf") if neg else float("inf")
    return a / b


# ---- the generator ------------------------------------------------------------------------------
class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.vars = {}  # name -> (type, value)

    def literal(self):
        r = self.r
        pick = r.random()
        if pick < 0.45:
            v = r.randint(-20, 20)
        elif pick < 0.6:
            v = r.choice([0, 1, -1, 2, 255, 256, 65535, 2147483647, -2147483648, 4294967295, 3000000000])
        elif pick < 0.85:
            v = r.choice([0.5, 1.5, -2.5, 3.75, 0.1, 100.25, -0.75])
        else:
            v = r.randint(-100000, 100000)
        text = repr(v) if isinstance(v, float) else str(v)
        return "(%s)" % text if v < 0 else text, float(v)

    def expr(self, depth):
        r = self.r
        if depth <= 0 or r.random() < 0.25:
            if self.vars and r.random() < 0.6:
                name = r.choice(sorted(self.vars))
                return name, self.vars[name][1]
            return self.literal()
        kind = r.random()
        if kind < 0.45:
            op = r.choice(["+", "-", "*", "/", "%"])
            a, av = self.expr(depth - 1)
            b, bv = self.expr(depth - 1)
            v = {"+": lambda: av + bv, "-": lambda: av - bv, "*": lambda: av * bv,
                 "/": lambda: js_div(av, bv), "%": lambda: js_mod(av, bv)}[op]()
            return "(%s %s %s)" % (a, op, b), v
        if kind < 0.7:
            op = r.choice(["&", "|", "^", "<<", ">>", ">>>"])
            a, av = self.expr(depth - 1)
            b, bv = self.expr(depth - 1)
            ia, ib = to_int32(av), to_uint32(bv) & 31
            if op == "&":
                v = to_int32(ia & to_int32(bv))
            elif op == "|":
                v = to_int32(ia | to_int32(bv))
            elif op == "^":
                v = to_int32(ia ^ to_int32(bv))
            elif op == "<<":
                v = to_int32(ia << ib)
            elif op == ">>":
                v = ia >> ib
            else:
                v = to_uint32(av) >> ib
            return "(%s %s %s)" % (a, op, b), float(v)
        if kind < 0.8:
            op = r.choice(["-", "~"])
            a, av = self.expr(depth - 1)
            if op == "-":
                return "(-%s)" % a, -av
            return "(~%s)" % a, float(to_int32(~to_int32(av)))
        if kind < 0.9:
            f = r.choice(["int", "uint", "Number"])
            a, av = self.expr(depth - 1)
            return "%s(%s)" % (f, a), coerce(f, av)
        # an assignment used as a value
        if not self.vars:
            return self.literal()
        name = r.choice(sorted(self.vars))
        t = self.vars[name][0]
        a, av = self.expr(depth - 1)
        self.vars[name] = (t, coerce(t, av))
        return "(%s = %s)" % (name, a), av

    def program(self, name, statements, debug=False):
        r = self.r
        lines, out = [], []
        decls = []
        for i in range(6):
            t = ["int", "uint", "Number"][i % 3]
            v = "v%d" % i
            lit, lv = self.literal()
            self.vars[v] = (t, coerce(t, lv))
            decls.append("\t\t\tvar %s:%s = %s;" % (v, t, lit))
        for _ in range(statements):
            s = r.random()
            if s < 0.35:
                e, ev = self.expr(3)
                lines.append("\t\t\ttrace(%s);" % e)
                out.append(js_num(ev))
            elif s < 0.6:
                v = r.choice(sorted(self.vars))
                t = self.vars[v][0]
                e, ev = self.expr(3)
                self.vars[v] = (t, coerce(t, ev))
                lines.append("\t\t\t%s = %s;" % (v, e))
                lines.append("\t\t\ttrace(%s);" % v)
                out.append(fmt(t, self.vars[v][1]))
            elif s < 0.75:
                v = r.choice(sorted(self.vars))
                t = self.vars[v][0]
                op = r.choice(["+=", "-=", "*=", "|=", "&=", "<<="])
                cur = self.vars[v][1]  # a op= e: a is read first, then e (which may assign a)
                e, ev = self.expr(2)
                if op == "+=":
                    nv = cur + ev
                elif op == "-=":
                    nv = cur - ev
                elif op == "*=":
                    nv = cur * ev
                elif op == "|=":
                    nv = float(to_int32(to_int32(cur) | to_int32(ev)))
                elif op == "&=":
                    nv = float(to_int32(to_int32(cur) & to_int32(ev)))
                else:
                    nv = float(to_int32(to_int32(cur) << (to_uint32(ev) & 31)))
                self.vars[v] = (t, coerce(t, nv))
                lines.append("\t\t\t%s %s %s;" % (v, op, e))
                lines.append("\t\t\ttrace(%s);" % v)
                out.append(fmt(t, self.vars[v][1]))
            elif s < 0.85:
                v = r.choice(sorted(self.vars))
                t = self.vars[v][0]
                inc = r.choice(["++", "--"])
                self.vars[v] = (t, coerce(t, self.vars[v][1] + (1 if inc == "++" else -1)))
                lines.append("\t\t\t%s%s;" % (v, inc))
                lines.append("\t\t\ttrace(%s);" % v)
                out.append(fmt(t, self.vars[v][1]))
            else:
                op = r.choice(["<", ">", "<=", ">=", "==", "!="])
                a, av = self.expr(2)
                b, bv = self.expr(2)
                if math.isnan(av) or math.isnan(bv):
                    res = op == "!="
                else:
                    res = {"<": av < bv, ">": av > bv, "<=": av <= bv, ">=": av >= bv, "==": av == bv, "!=": av != bv}[op]
                lines.append("\t\t\ttrace(%s %s %s);" % (a, op, b))
                out.append("true" if res else "false")
            if debug:  # every variable after each statement: the first difference shows where
                names = sorted(self.vars)
                lines.append("			trace(\"#\", %s);" % ", ".join(names))
                out.append("# " + " ".join(fmt(self.vars[n][0], self.vars[n][1]) for n in names))
        src = ["// GENERATED by tools/as2c/tests/gen_fuzz.py: do not edit; the expected output is the model's.",
               "package", "{", "\tpublic class %s" % name, "\t{", "\t\tpublic static function run():void", "\t\t{"]
        src += decls + lines + ["\t\t}", "\t}", "}", ""]
        return "\n".join(src), "\n".join(out) + "\n"


# ---- strings ------------------------------------------------------------------------------------
# ECMA-262 String methods with every kind of position: negative, past the end, empty searches. Long
# strings too (as3rt.c keeps facts about long strings: str_info).
def s_index_of(s, sub, frm):
    frm = min(max(frm, 0), len(s))
    return s.find(sub, frm)


def s_last_index_of(s, sub, frm):
    frm = min(max(frm, 0), len(s))
    return s.rfind(sub, 0, frm + len(sub))


def s_substring(s, a, b):
    a, b = min(max(a, 0), len(s)), min(max(b, 0), len(s))
    if a > b:
        a, b = b, a
    return s[a:b]


def s_substr(s, start, n):
    if start < 0:
        start = max(len(s) + start, 0)
    start = min(start, len(s))
    n = min(max(n, 0), len(s) - start)
    return s[start:start + n]


def s_slice(s, a, b):
    a = max(len(s) + a, 0) if a < 0 else min(a, len(s))
    b = max(len(s) + b, 0) if b < 0 else min(b, len(s))
    return s[a:b] if a < b else ""


def as3_str(v):
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


class StrGen:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def text(self):
        r = self.r
        alpha = r.choice(["ab", "abc,", "xyz ", "aAbB-", "0123456789"])
        n = r.choice([0, 1, 2, 5, 9, 20, 70, 200])
        return "".join(r.choice(alpha) for _ in range(n))

    def pos(self, s):
        return self.r.choice([-100, -3, -1, 0, 1, 2, len(s) // 2, len(s) - 1, len(s), len(s) + 1, len(s) + 50])

    def program(self, name, statements):
        r = self.r
        lines, out = [], []
        for _ in range(statements):
            s = self.text()
            lit = as3_str(s)
            lines.append("\t\t\ts = %s;" % lit)
            k = r.randint(0, 11)
            i, j = self.pos(s), self.pos(s)
            sub = r.choice(["", "a", "b", ",", "ab", " ", "zz", s[i:i + 2] if 0 <= i < len(s) else "q"])
            if k == 0:
                lines.append("\t\t\ttrace(s.length);"); out.append(str(len(s)))
            elif k == 1:
                lines.append("\t\t\ttrace(\"[\" + s.charAt(%d) + \"]\");" % i); out.append("[%s]" % (s[i] if 0 <= i < len(s) else ""))
            elif k == 2:
                lines.append("\t\t\ttrace(s.charCodeAt(%d));" % i); out.append(str(ord(s[i])) if 0 <= i < len(s) else "NaN")
            elif k == 3:
                lines.append("\t\t\ttrace(s.indexOf(%s, %d));" % (as3_str(sub), i)); out.append(str(s_index_of(s, sub, i)))
            elif k == 4:
                lines.append("\t\t\ttrace(s.lastIndexOf(%s, %d));" % (as3_str(sub), i)); out.append(str(s_last_index_of(s, sub, i)))
            elif k == 5:
                lines.append("\t\t\ttrace(\"[\" + s.substring(%d, %d) + \"]\");" % (i, j)); out.append("[%s]" % s_substring(s, i, j))
            elif k == 6:
                lines.append("\t\t\ttrace(\"[\" + s.substr(%d, %d) + \"]\");" % (i, j)); out.append("[%s]" % s_substr(s, i, j))
            elif k == 7:
                lines.append("\t\t\ttrace(\"[\" + s.slice(%d, %d) + \"]\");" % (i, j)); out.append("[%s]" % s_slice(s, i, j))
            elif k == 8:
                sep = r.choice([",", " ", "a", "ab"])
                parts = s.split(sep)
                lines.append("\t\t\ttrace(s.split(%s).length, s.split(%s).join(\"|\"));" % (as3_str(sep), as3_str(sep)))
                out.append("%d %s" % (len(parts), "|".join(parts)))
            elif k == 9:
                lines.append("\t\t\ttrace(s.toUpperCase());"); out.append(s.upper())
            elif k == 10:
                # walk it as a parser does: every position, charAt and indexOf
                lines.append("\t\t\tn = 0; for (i = 0; i < s.length; i++) if (s.charAt(i) == \"a\" && s.indexOf(\"b\", i) >= 0) n++;")
                lines.append("\t\t\ttrace(n);")
                out.append(str(sum(1 for q in range(len(s)) if s[q] == "a" and s.find("b", q) >= 0)))
            else:
                lines.append("\t\t\tt = s + s.substring(%d) + s.charAt(%d);" % (i, j))
                lines.append("\t\t\ttrace(t.length, t.lastIndexOf(\"a\"));")
                t = s + s_substring(s, i, len(s)) + (s[j] if 0 <= j < len(s) else "")
                out.append("%d %d" % (len(t), t.rfind("a")))
        src = ["// GENERATED by tools/as2c/tests/gen_fuzz.py: do not edit; the expected output is the model's.",
               "package", "{", "\tpublic class %s" % name, "\t{", "\t\tpublic static function run():void", "\t\t{",
               "\t\t\tvar s:String, t:String;", "\t\t\tvar n:int, i:int;"]
        src += lines + ["\t\t}", "\t}", "}", ""]
        return "\n".join(src), "\n".join(out) + "\n"


def main():
    files = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    statements = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    debug = "--debug" in sys.argv
    for k in range(1, files + 1):
        name = "T_Fuzz%d" % k
        src, expected = Gen(1000 + k).program(name, statements, debug)
        (CASES / (name + ".as")).write_text(src, encoding="utf-8", newline="\n")
        (CASES / (name + ".expected")).write_text(expected, encoding="utf-8", newline="\n")
    for k in range(1, files // 2 + 1):
        name = "T_FuzzStr%d" % k
        src, expected = StrGen(5000 + k).program(name, statements)
        (CASES / (name + ".as")).write_text(src, encoding="utf-8", newline=chr(10))
        (CASES / (name + ".expected")).write_text(expected, encoding="utf-8", newline=chr(10))
    print("wrote %d number tests and %d string tests of %d statements" % (files, files // 2, statements))


if __name__ == "__main__":
    main()
