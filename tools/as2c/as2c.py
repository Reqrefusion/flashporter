"""as2c: translate the ActionScript 3 sources of a Flixel game to C (the engine's conventions).

    python tools/as2c/as2c.py --src original/src --flixel original/src/org/flixel --out game/gen
                              [--skip REGEX ...] [--only Class ...] [--engine DIR]

--src      root of the game's .as files (the folder the packages start in)
--flixel   the game's own Flixel sources (any version): translated like the game
--skip     regular expressions of source paths to leave out
--out      folder for the generated files: one .c per class, gen.h, gen_report.txt

Read gen_report.txt after every run: it lists what the tool could not translate.
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from model import World, add_language_builtins  # noqa: E402
from players import use_prepared  # noqa: E402
from emit import Emitter  # noqa: E402
from reflect import emit_reflect, emit_class_table  # noqa: E402
import texts  # noqa: E402


def keep_used_library(w, lib, lib_files, src, game_files, more_files=(), exclude=(), always=()):
    """only the library classes the program names (and those they name, and what the runtime makes:
    as3_make_error -> ReferenceError) are translated: every game need not build all of flash.*"""
    for f in lib_files:
        f.lib = True
    text = {f: (lib / f.rel).read_text(encoding="utf-8", errors="replace") for f in lib_files}
    game_text = "\n".join((src / f.rel).read_text(encoding="utf-8", errors="replace") for f in game_files
                          if (src / f.rel).exists())
    game_text += "\n".join(f.path.read_text(encoding="utf-8", errors="replace") for f in more_files if getattr(f, "path", None))
    needed = {"Error", "ReferenceError"} | set(always)
    names = {getattr(c, "fn_name", None) or getattr(c, "simple", None) or c.name: f for f in lib_files for c in f.classes}
    needed |= {n for n in names if re.search(r"\b%s\b" % re.escape(n), game_text)}
    grow = True
    while grow:
        grow = False
        for n in list(needed):
            f = names.get(n)
            if f is None:
                continue
            for m in names:
                if m not in needed and re.search(r"\b%s\b" % re.escape(m), text[f]):
                    needed.add(m)
                    grow = True
    needed -= set(exclude)
    for f in lib_files:
        if all((getattr(c, "fn_name", None) or getattr(c, "simple", None) or c.name) not in needed for c in f.classes):
            w.files.remove(f)
            for c in f.classes:
                if c.name in w.classes and w.classes[c.name].file is f:
                    del w.classes[c.name]


_CODE_ONLY = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|//[^\n]*|/\*.*?\*/""", re.S)


def keep_linked(w, files, roots, always=(), unparsed=()):
    """only the classes the Flash compiler links into the SWF: the document classes (roots) and every
    class their code names, again and again (mxmlc leaves out a class nothing reaches; such a class
    never existed in the game and never ran). A name is any word of the code, a string included
    (getDefinitionByName("Intra"), a Preloader's main class), comments not. -> names of the classes
    left out (for the report)."""
    def key(c):
        return getattr(c, "fn_name", None) or getattr(c, "simple", None) or c.name

    by_name = {}
    for f in files:
        for c in f.classes:
            by_name.setdefault(key(c), []).append(f)
    words = {}
    for f in files:
        path = getattr(f, "path", None)
        text = path.read_text(encoding="utf-8", errors="replace") if path else ""
        words[f] = set(re.findall(r"[A-Za-z_$][\w$]*", _CODE_ONLY.sub(lambda m: m.group(1) or " ", text)))
    needed = {"Error", "ReferenceError", "TypeError"} | set(always) | set(roots)
    todo = list(needed)
    seen_files = set()
    while todo:
        n = todo.pop()
        for f in by_name.get(n, ()):
            if f in seen_files:
                continue
            seen_files.add(f)
            for word in words[f]:
                if (word in by_name or word in unparsed) and word not in needed:
                    needed.add(word)
                    todo.append(word)
    left_out = []
    for f in files:
        if f in seen_files:
            continue
        if f in w.files:
            w.files.remove(f)
        for c in f.classes:
            if c.name in w.classes and w.classes[c.name].file is f:
                del w.classes[c.name]
                left_out.append(c.name)
    return sorted(left_out), needed


_COMPUTED_LOOKUP = re.compile(r"\b(getDefinitionByName|getClass)\s*\(\s*(?![\"')])")


def computed_class_lookups(files):
    """the calls of the linked code that look a class up by a name made at run time
    (getDefinitionByName(name), FlxU.getClass(prefix + n)): a class only such a name reaches is left
    out by keep_linked, as the Flash compiler does, and the lookup then throws ReferenceError. The report
    lists them; when the original SWF had such a class, name it in port.json "translated": {"keep"}.
    -> ["File.as:line: text"]"""
    out = []
    for f in files:
        path = getattr(f, "path", None)
        if not path:
            continue
        text = _CODE_ONLY.sub(lambda m: m.group(1) or " ", path.read_text(encoding="utf-8", errors="replace"))
        for m in _COMPUTED_LOOKUP.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            src = text.splitlines()[line - 1].strip()
            out.append("%s:%d: %s" % (path.name, line, src[:100]))
    return out


def package_base(folder):
    """the folder that the package names of `folder`'s classes start from (org/flixel/FlxG.as with
    `package org.flixel` -> the folder above org): a Flixel outside the game's sources then names its
    files (and its [Embed]s) org/flixel/... as one inside them would"""
    import re as _re
    folder = pathlib.Path(folder)
    for f in sorted(folder.glob("*.as")):
        m = _re.search(r"^\s*package\s+([\w.]+)", f.read_text(encoding="utf-8", errors="replace"), _re.M)
        if m:
            base = folder
            for _ in m.group(1).split("."):
                base = base.parent
            return base
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--flixel", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--roots", nargs="*", default=[],
                    help="translated: the document classes (the SWF's class and its [Frame] factoryClass): only the "
                         "classes they reach are translated, as the Flash compiler links only those")
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--trace", nargs="*", default=[],
                    help="C names of functions that get a log line (As3_stepHook) before each top-level statement: "
                         "to find a slow or hanging line on the console. Remove again when found.")
    ap.add_argument("--texts", default=None,
                    help="the game's port/texts.json: its \"code\" texts, word for word, are changed in the game's and its "
                         "Flixel's code (texts.py); a text that is nowhere stops the translation")
    ap.add_argument("--engine", default=str(pathlib.Path(__file__).resolve().parents[2]))
    # the game's own Flixel sources (any version) are translated like the game, on top of the flash.* runtime
    # (flash/, tools/as2c/lib)
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 when a source did not parse or a class crashed the tool (port.py gen: the "
                         "output is then not published and the last good translation stays)")
    a = ap.parse_args()

    engine = pathlib.Path(a.engine)
    w = World()
    add_language_builtins(w)
    headers = [engine / "as3" / "as3.h"] + sorted((engine / "flash").glob("*.h"))
    rt = engine / "as3" / "as3rt.h"
    if rt.exists():
        headers.append(rt)
    w.add_c_headers(headers)
    w.derive_builtin_methods()
    flixel = pathlib.Path(a.flixel).resolve()
    if not any(flixel.rglob("*.as")):
        # without the Flixel sources every Flixel name is unknown: hundreds of AS2C_TODOs, no clear error
        sys.exit("as2c: no Flixel sources (.as files) under --flixel %s (port.json \"translated\": {\"flixel\"})" % flixel)
    src = pathlib.Path(a.src).resolve()
    first_flixel = len(w.files)
    w.add_source_tree(flixel, engine=False, rel_root=src if src in flixel.parents else package_base(flixel))
    flixel_files = w.files[first_flixel:]
    rel_flixel = flixel.relative_to(src).as_posix() if src in flixel.parents else None
    skip = list(a.skip) + (["^" + rel_flixel + "/"] if rel_flixel else [])
    # tools/as2c/lib: the parts of the AS3 language and of flash.* that are written in AS3 (Error and its
    # subclasses...), translated like the game's classes. First, so a game's own class of the same name wins.
    lib = pathlib.Path(__file__).resolve().parent / "lib"
    first_lib = len(w.files)
    w.add_source_tree(lib, engine=False)
    lib_files = w.files[first_lib:]
    # tools/as2c/lib_native: declarations of the engine's C functions that the library calls (TextRender)
    w.add_source_tree(lib.parent / "lib_native", engine=True)
    first_game = len(w.files)
    w.add_source_tree(src, engine=False, skip=skip)
    try:
        text_table = texts.load(a.texts) if a.texts else []
    except texts.TextTableError as e:
        sys.exit("as2c: %s" % e)
    nowhere = texts.apply(text_table, flixel_files + w.files[first_game:])
    if nowhere:
        # a typing error in the table, or the game's code changed: the port would show the old text, unseen
        sys.exit("as2c: %s: no string of the code is %s" % (a.texts, ", ".join(repr(t) for t in nowhere)))
    players = use_prepared(flixel_files + w.files[first_game:])  # players.py
    w.register_sources()
    # the library's classes stand for the Flash Player's native ones: see Emitter.lib_fields_function
    for f in lib_files:
        for c in f.classes:
            ci = w.classes.get(getattr(c, "fn_name", None) or c.name)
            if ci is not None and ci.file is f:
                ci.lib = True
    not_linked, lookups = [], []
    if a.roots:
        # the game, its Flixel and the library: what the compiler links from the document class; the
        # Flash Player part (platform/flash) makes Stage, KeyboardEvent... by name
        # a file that did not parse still counts as a name (a linked class naming it keeps its error)
        error_stem = lambda e: pathlib.Path(e.split(":")[0] if not re.match(r"^[A-Za-z]:", e) else e[:2] + e[2:].split(":")[0]).stem  # noqa: E731
        not_linked, linked = keep_linked(w, list(w.files), a.roots, always=("Stage", "KeyboardEvent", "MouseEvent", "Bitmap", "DisplayObject"),
                                         unparsed={error_stem(e) for e in w.errors})
        # a file that did not parse: an error only when its class is linked (file name = class name)
        kept = [e for e in w.errors if error_stem(e) in linked]
        not_linked += ["%s (did not parse)" % e for e in w.errors if e not in kept]
        w.errors = kept
        lookups = computed_class_lookups(w.files)
    else:
        # no document class (the tests): the library classes the game and its Flixel use
        keep_used_library(w, lib, lib_files, src, w.files[first_game:], flixel_files, exclude=(),
                          always=("Stage", "KeyboardEvent", "MouseEvent", "Bitmap", "DisplayObject"))
    # an engine class (tools/as2c/lib_native: declarations of C) is not built on the library's AS3
    # classes: a C struct has no fields of an AS3 parent, and a member typed with a library class holds
    # no such object in C: it is used as an untyped value.
    lib_names = {c.name for f in lib_files for c in f.classes}
    for ci in w.classes.values():
        if not ci.engine:
            continue
        if ci.extends in lib_names:
            ci.extends = None
        for m in ci.members.values():
            if getattr(m, "type", None) in lib_names:
                m.type = "*"
            if getattr(m, "params", None):
                m.params = [(p[0], "*" if p[1] in lib_names else p[1]) + tuple(p[2:]) for p in m.params]
    # a translated class makes its own C functions (X_new, X_method): a C prototype of the same name
    # from the engine headers (filters.h Graphics_drawRect for the engine's Shape) is not its signature
    translated_classes = {ci.name for ci in w.classes.values() if not ci.engine and not ci.builtin}
    for cname in list(w.cprotos):
        if cname.split("_", 1)[0] in translated_classes:
            del w.cprotos[cname]
    w.link()
    # a static field whose C name Class_field is also the name of a class: its own C name
    for ci in w.classes.values():
        if ci.engine:
            continue
        for m in ci.members.values():
            if m.kind == "field" and (m.static or m.embed) and "%s_%s" % (ci.name, m.name) in w.classes:
                m.scname = m.name + "_"
    # a field that a parent class also has (AS3 keeps both: private fields of two classes): its own C name
    for ci in w.classes.values():
        if ci.engine or ci.interface:
            continue
        for m in ci.members.values():
            if m.kind != "field" or m.static:
                continue
            p = w.classes.get(ci.extends) if ci.extends else None
            seen = set()
            while p is not None and p.name not in seen:
                seen.add(p.name)
                pm = p.members.get(m.name)
                if pm is not None and pm.kind == "field" and not pm.static:
                    m.cname = "%s__%s" % (ci.name, m.name)
                    break
                p = w.classes.get(p.extends) if p.extends else None

    em = Emitter(w, src)
    em.undefined = []
    em.unparsed = {pathlib.Path(e.split(":")[0] if not re.match(r"^[A-Za-z]:", e) else e[:2] + e[2:].split(":")[0]).stem
                   for e in w.errors}
    em.trace = set(a.trace)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    header = []
    count = 0
    failed = []
    for f in w.files:
        for cnode in f.classes:
            ci = w.classes[cnode.name]
            if ci.node is not cnode:
                continue  # a second class with the same name: the last one wins
            if a.only and ci.name not in a.only:
                continue
            try:
                c, h = em.emit_class(ci)
            except Exception as e:  # report and go on: one bad class must not hide the others
                import traceback
                failed.append("%s: %s\n%s" % (f.rel, e, traceback.format_exc(limit=20)))
                continue
            header += h + [""]
            if c:
                (out / (ci.name + ".c")).write_text("\n".join(c) + "\n", encoding="utf-8", newline="\n")
                count += 1
    top = ["/* Generated by as2c from the game's ActionScript. Do not edit. */", "#ifndef GEN_H", "#define GEN_H", ""]
    # interfaces too: a variable of an interface type is a pointer to an (incomplete) struct
    top += ["typedef struct %s %s;" % (ci.name, ci.name) for ci in sorted(w.classes.values(), key=lambda c: c.name) if not ci.engine]
    top += [""] + em.emit_gvt_header() + [""] + em.h_macros + [""]
    header = top + header
    header += em.emit_gvt_dispatch()
    header += em.emit_interface_checks()
    refl, no_thunk = emit_reflect(em)
    (out / "reflect.c").write_text("\n".join(refl) + "\n", encoding="utf-8", newline="\n")
    names = sorted(ci.name for ci in w.classes.values() if not ci.engine and not ci.interface and (not a.only or ci.name in a.only))
    (out / "classes.c").write_text("\n".join(emit_class_table(em, names)) + "\n", encoding="utf-8", newline="\n")
    header += ["", "#endif"]
    (out / "gen.h").write_text("\n".join(header) + "\n", encoding="utf-8", newline="\n")

    rep = ["as2c report", "classes written: %d" % count, "parse errors: %d" % len(w.errors)] + w.errors + w.source_errors
    rep += ["", "classes not linked (nothing the document classes reach names them; the Flash compiler leaves them out): %d" % len(not_linked)]
    rep += ["  " + n for n in not_linked]
    if lookups:
        rep += ["", "class lookups by a name made at run time (a class only such a name reaches is not linked above, "
                "as the Flash compiler does; one the original SWF had: port.json \"translated\": {\"keep\": [names]}): %d" % len(lookups)]
        rep += ["  " + n for n in lookups]
    rep += ["", "classes that crashed the tool: %d" % len(failed)] + failed
    rep += ["", "names no source defines (ReferenceError #1065 when reached, as in Flash Player): %d" % len(em.undefined)]
    rep += ["  %s:%d %s" % u for u in em.undefined]
    rep += ["", "untranslated places (AS2C_TODO): %d" % len(em.todos)]
    kinds = {}
    for (file, line, reason) in em.todos:
        key = reason.split(":")[0].split(" ")[0:2]
        kinds.setdefault(" ".join(key), []).append("%s:%d %s" % (file, line, reason))
    for k in sorted(kinds, key=lambda k: -len(kinds[k])):
        rep.append("  [%d] %s" % (len(kinds[k]), k))
        rep += ["      " + x for x in kinds[k][:12]]
    rep += texts.report(text_table)
    rep += ["", "engine functions that are called but not declared in the engine headers: %d" % len(em.missing_c)]
    rep += ["  %4d %s" % (n, name) for name, n in sorted(em.missing_c.items(), key=lambda x: -x[1])]
    if em.case_fixes:
        rep += ["", "embedded files written with another letter case than the file has (fixed; the 3DS sees the case): %d" % len(em.case_fixes)]
        rep += ["  " + c for c in sorted(set(em.case_fixes))]
    rep += ["", "member names used on untyped values (dyn_get/dyn_set/dyn_call): %d" % len(em.dyn_names), "  " + " ".join(sorted(em.dyn_names))]
    linked_files = set(map(id, w.files))
    play = ["%s %s %s" % (c.name, method, f.rel) for c, method, f in players if id(f) in linked_files]
    if play:
        (out / "players.txt").write_text("\n".join(play) + "\n", encoding="utf-8", newline="\n")
    (out / "gen_report.txt").write_text("\n".join(rep) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(rep[:3]))
    print("crashed: %d, todo: %d, missing engine functions: %d, dynamic names: %d" % (len(failed), len(em.todos), len(em.missing_c), len(em.dyn_names)))
    for e in w.source_errors:
        print("as2c: " + e, file=sys.stderr)
    if a.strict and (w.errors or w.source_errors or failed):
        # a source that did not parse is a class the C does not have: the rest still compiles and the
        # game fails later where it reaches that class (audit F3DS-03, 2026-11-25)
        print("as2c: %d parse errors, %d classes crashed the tool (see %s)" % (len(w.errors), len(failed), out / "gen_report.txt"),
              file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
