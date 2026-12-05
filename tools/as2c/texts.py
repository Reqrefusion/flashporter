"""texts.py: a game's own texts, changed word for word (port/texts.json, "code").

A game's texts name the keys of a keyboard or a mouse, or are in a language the port changes: the game's
port/texts.json lists them, each as it is written in the game's code ("was") and as the port shows it
("now"). as2c changes a string in the code only when the WHOLE string is one of the "was" texts, letter for
letter: never a part of a longer text, never a text made at run time (port/texts.json "screen" is the
engine's table for those: platform/flash/flash_port.c, NativeText_screen). A string written in pieces that
are all literals ("a" + "b") counts as the one string it makes.

    {"code": [{"was": "SPACE BAR TO START", "now": "PRESS START TO PLAY", "in": "titleScreen",
               "why": "Space is START (port.json keys)"}]}

"in" (a class name or a list of them; optional) limits the change to the code of those classes. A "was"
that no string of the code is (a typing error, or the game changed) stops the translation, as does the same
"was" twice for the same classes: the table never does less than it says, unseen.
"""
import json

from parse import Node


class TextTableError(Exception):
    pass


def load(path):
    """port/texts.json -> the "code" list (dicts was/now/in), checked; [] without the file"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        return []
    except ValueError as e:
        raise TextTableError("%s: %s" % (path, e))
    if not isinstance(data, dict) or set(data) - {"code", "screen", "why"}:
        raise TextTableError('%s: an object with "code" and/or "screen" lists (and "why")' % path)
    out, seen = [], set()
    for i, e in enumerate(data.get("code", [])):
        if not isinstance(e, dict) or set(e) - {"was", "now", "in", "why"}:
            raise TextTableError('%s: code[%d]: an object with "was", "now", and optionally "in" and "why"' % (path, i))
        was, now, where = e.get("was"), e.get("now"), e.get("in")
        if not isinstance(was, str) or not was or not isinstance(now, str):
            raise TextTableError('%s: code[%d]: "was" (a text, not empty) and "now" (a text)' % (path, i))
        if isinstance(where, str):
            where = [where]
        if where is not None and (not isinstance(where, list) or not where or not all(isinstance(c, str) and c for c in where)):
            raise TextTableError('%s: code[%d]: "in" is a class name or a list of them' % (path, i))
        key = (was, tuple(sorted(where)) if where else None)
        if key in seen:
            raise TextTableError("%s: code[%d]: the same \"was\" twice: %r" % (path, i, was))
        seen.add(key)
        out.append({"was": was, "now": now, "in": set(where) if where else None, "used": []})
    return out


def screen_texts(path):
    """port/texts.json -> the "screen" list as (was, now) pairs, checked; [] without the file"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        return []
    except ValueError as e:
        raise TextTableError("%s: %s" % (path, e))
    out, seen = [], set()
    for i, e in enumerate(data.get("screen", []) if isinstance(data, dict) else []):
        if not isinstance(e, dict) or set(e) - {"was", "now", "why"} or not isinstance(e.get("was"), str) \
                or not e["was"] or not isinstance(e.get("now"), str):
            raise TextTableError('%s: screen[%d]: an object with "was" (a text, not empty), "now", and optionally "why"' % (path, i))
        if e["was"] in seen:
            raise TextTableError("%s: screen[%d]: the same \"was\" twice: %r" % (path, i, e["was"]))
        seen.add(e["was"])
        out.append((e["was"], e["now"]))
    return out


def literal_text(node):
    """the text of a string literal, or of literals joined with + ("a" + "b"); None for anything else"""
    if node.kind == "Str":
        return node.value
    if node.kind == "Binary" and node.op == "+":
        a, b = literal_text(node.a), literal_text(node.b)
        if a is not None and b is not None:
            return a + b
    return None


def apply(table, files):
    """changes the strings of the files' classes that are a "was" of the table; each entry's "used" gets
    "file:line" of every change. -> the "was" texts no string was (the caller stops on them)"""
    if not table:
        return []
    by_text = {}
    for e in table:
        by_text.setdefault(e["was"], []).append(e)

    def entry(text, cls):
        for e in by_text.get(text, ()):
            if e["in"] is None or cls in e["in"]:
                return e
        return None

    def walk(x, cls, f):
        if isinstance(x, Node):
            if x.kind in ("Str", "Binary"):
                text = literal_text(x)
                e = entry(text, cls) if text is not None else None
                if e is not None:
                    line = x.line
                    x.__dict__.clear()
                    x.__dict__.update(kind="Str", line=line, value=e["now"], raw=None)
                    e["used"].append("%s:%d" % (f.rel, line))
                    return
            for k, v in list(x.__dict__.items()):
                if k not in ("kind", "line"):
                    walk(v, cls, f)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v, cls, f)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v, cls, f)

    for f in files:
        for c in f.classes:
            walk(c, c.name, f)
    return [e["was"] for e in table if not e["used"]]


def report(table):
    """the lines for gen_report.txt"""
    if not table:
        return []
    out = ["", "texts changed by port/texts.json \"code\": %d of %d" % (sum(1 for e in table if e["used"]), len(table))]
    for e in table:
        out.append("  %r -> %r: %s" % (e["was"], e["now"], " ".join(e["used"]) or "NOWHERE"))
    return out
