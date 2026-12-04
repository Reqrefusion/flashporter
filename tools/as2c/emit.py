"""as2c: syntax tree + World -> C in the engine's conventions (docs/PORTING_GUIDE.md section 3).

Every expression becomes an E: C text, AS3 type, C type. Conversions are inserted from the types.
What the tool cannot translate is written as  AS2C_TODO("reason")  and counted in the report.
"""
import copy
import os
import re
from collections import OrderedDict

from parse import Node, NAMESPACES

PRIM_CT = {"int": "int32_t", "uint": "uint32_t", "Number": "Number", "Boolean": "bool", "String": "const char *",
           "void": "void", "*": "Any", "Object": "Any", "Function": "Any", "Class": "const void *",
           "Array": "As3List *", "XML": "As3Xml *", "XMLList": "As3List *", "Dictionary": "As3Dict *", "ByteArray": "As3Bytes *"}
NUMERIC = ("int", "uint", "Number")
NUM_CT = ("int32_t", "uint32_t", "Number", "double", "float", "int", "unsigned", "uint8_t", "int16_t", "uint16_t", "int64_t")
# int64_t: the exact value of an int/uint + - (and * by a small constant). AS3 computes these as Number
# (int.MAX + 1 is 2147483648) and cuts only when the result is stored into an int / uint; in the C
# int32_t the sum overflowed (undefined behaviour, and the wrong Number). The AS3 type of such an
# expression is "Number", its C type int64_t (cheap on ARM, exact; ax3 got this wrong: int + int is
# Int there; as3-js right by construction: JS doubles + coerce on store).
# the classes of the AS3 language and Flash Player that need no import (the top level)
AS3_TOP_LEVEL = {"ArgumentError", "Array", "Boolean", "Class", "Date", "DefinitionError", "Error", "EvalError", "Function",
                 "JSON", "Math", "Namespace", "Number", "Object", "QName", "RangeError", "ReferenceError", "RegExp",
                 "SecurityError", "String", "SyntaxError", "TypeError", "URIError", "Vector", "VerifyError", "XML", "XMLList"}
VALUE_STRUCTS = {"Point", "Rectangle", "Matrix", "ColorTransform"}
C_KEYWORDS = {"auto", "break", "case", "char", "const", "continue", "default", "do", "double", "else", "enum", "extern", "float", "for",
              "goto", "if", "inline", "int", "long", "register", "restrict", "return", "short", "signed", "sizeof", "static", "struct",
              "switch", "typedef", "union", "unsigned", "void", "volatile", "while", "bool", "true", "false", "NULL", "main", "near", "far",
              "abs", "exit", "rand", "time", "random", "index", "remove", "stdin", "stdout", "errno", "y0", "y1", "j0", "j1", "div", "exp", "log",
              # C math functions the translation calls (Math.cos -> cos): a variable named `cos` would hide
              # the function (Kingdom's ColorMatrix: var cos:Number; ... cos = Math.cos(a))
              "sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sqrt", "pow", "floor", "ceil", "round", "trunc", "fabs",
              "fmod", "isnan", "isinf",
              # names the translation itself uses in every function (the object, the closure environments)
              "self", "_env", "_penv", "_this"}



class E:
    __slots__ = ("c", "t", "ct", "kind", "val")

    def __init__(self, c, t, ct=None, kind=None, val=None):
        self.c = c      # C text
        self.t = t      # AS3 type
        self.ct = ct    # C type
        self.kind = kind  # 'class' (a class name), 'method' (a method reference), 'super', 'assign', 'setter', None
        self.val = val    # 'setter': E of the assigned value (the C setter returns nothing)


def cstr(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif o == 0:
            # U+0000 inside a C string would end it: kept as C0 80 (as Java's modified UTF-8);
            # as3rt counts it as one character of code 0 (2026-11-22: it was lost)
            out.append("\\300\\200")
        elif 0xD800 <= o <= 0xDFFF:
            # a lone UTF-16 surrogate ("\uD83D"): its 3-byte form (WTF-8), see as3.h as3_surrogate_join
            out.append("\\%03o\\%03o\\%03o" % (0xE0 | (o >> 12), 0x80 | ((o >> 6) & 63), 0x80 | (o & 63)))
        elif o < 32:
            out.append("\\%03o" % o)
        else:
            out.append(ch)
    if len(out) > 1500:
        # MSVC refuses one string literal longer than about 16000 bytes: adjacent pieces
        pieces = ["".join(out[i:i + 1500]) for i in range(0, len(out), 1500)]
        return '"' + '" "'.join(pieces) + '"'
    return '"' + "".join(out) + '"'


# the names as2c gives its own temporaries (new_tmp _t1, switch _s1, dyn sites _ds1...): a game's
# variable of that name gets a "_" (code scan KS-18: `var _t1:int` was declared twice)
GENERATED_NAME = re.compile(r"^_(t|s|ds|i|l|lbl|table|try)\d+$")


def cid(name):
    return name + "_" if name in C_KEYWORDS or GENERATED_NAME.match(name) else name


def scid(m):
    """the C name of a static field after `Class_`: a field whose Class_field is also a class's name
    (FlxG.ImgDefaultCursor next to the asset class FlxG_ImgDefaultCursor) gets a _ (as2c.py m.scname)"""
    if getattr(m, "static_twin", False):  # model.add_member: a static and an instance member of one name
        return m.name + "_static"
    return cid(getattr(m, "scname", None) or m.name)


def fcid(m):
    """the C name of an instance field: a field of the same name as a parent class's field (AS3: two
    private fields, two variables) gets the class's name in front (as2c.py sets m.cname)"""
    return cid(getattr(m, "cname", None) or m.name)


class CtlTry(str):
    """a try body (or a catch body of a try with finally) on Emitter.ctl: equal to "try", with the
    try's `finally` block (or None) that a jump out of it runs first (Emitter.leave_tries)"""

    def __new__(cls, final):
        s = str.__new__(cls, "try")
        s.final = final
        return s


class Emitter:
    def __init__(self, world, src_root):
        self.w = world
        self.src_root = src_root
        self.todos = []          # (file, line, reason)
        self.ctl = []            # see stmt / try_leaves
        self.loop_labels = []    # labelled loops around the current statement (break/continue label)
        self.case_fixes = []     # embedded file names whose letter case was corrected
        self.missing_c = {}      # engine C function that is called but not declared -> count
        self.h_macros = []       # #define lines of gen.h (embeds, *_FIELDS)
        self.closure_fns = set() # C functions that are used as Function values
        self.dyn_names = set()   # member names used on untyped values
        self.reflect_all = set() # classes whose members are reached with a computed name: obj[expr]
        self.gslots = OrderedDict()  # (root class, method) -> slot name
        self.cls = None
        self.fn = None
        self.scopes = []
        self.tmp = 0
        self.memo = {}
        self.in_condition = False
        self.seq_stack = []
        self.no_flatten = set()
        self.pre = []
        self.hoisted = []
        self.fn_static = False
        self.find_game_virtuals()

    # ------------------------------------------------------------ helpers
    undefined = None

    def todo(self, node, reason):
        line = getattr(node, "line", 0)
        self.todos.append((self.cls.file.rel if self.cls else "?", line, reason))
        return 'AS2C_TODO(%s)' % cstr(reason)

    def ctype(self, t):
        if t in PRIM_CT:
            return PRIM_CT[t]
        if t is None:
            return "Any"
        if t.startswith("Vector."):
            return "As3List *"
        ci = self.w.classes.get(t)
        if ci is None:
            return "Any"
        if ci.interface:
            return "void *"
        return t + " *"

    def is_ptr(self, ct):
        return ct is not None and ct.endswith("*") and ct != "const char *"

    @staticmethod
    def vector_elem(t):
        """Vector.<T> -> T (None for anything else). A Vector is an As3List of Any in C; its element type
        is applied by the translation, as as3-js's analyzer does (Identifier.vectorType): every store
        coerces to T (Vector.<int>.push(1.7) stores 1), every read is typed T."""
        if t and t.startswith("Vector.<") and t.endswith(">"):
            return t[len("Vector.<"):-1].strip()
        return None

    def to_elem(self, e, et):
        """an item stored into a Vector.<et>, as an Any"""
        if et in ("int", "uint", "Number", "Boolean", "String") or et in self.w.classes:
            return self.conv(E(self.conv(e, et), et), "*", "Any")
        return self.conv(e, "*", "Any")

    def elem_default(self, et):
        if et in ("int", "uint", "Number"):
            return "any_num(0)"
        if et == "Boolean":
            return "any_bool(false)"
        return "ANY_NULL"

    def end_return(self):
        """the end of a function that returns a value: AS3 returns undefined when the code runs off the
        end (`function f():* { if (a) g(); }`, as Flash converts it to the declared type). C returned
        whatever was in the register: The Blocks Cometh's blockCollidePlayer (type *, no return) made
        FlxQuadTree call any_to_bool on garbage and crash on the first collision (2026-11-21)."""
        if self.fn_rct == "void":
            return []
        if self.fn_rct in VALUE_STRUCTS:
            return ["\treturn (%s){0};" % self.fn_rct]
        return ["\treturn %s;" % self.default_value(self.fn_rtype)]

    def default_value(self, t):
        if t in ("int", "uint"):
            return "0"
        if t == "Number":
            return "NAN"
        if t == "Boolean":
            return "false"
        if t in ("Object", "Function"):
            return "ANY_NULL"  # only * starts undefined; an Object or Function is null (audit AUD-030, T_AuditInit)
        if self.ctype(t) == "Any":
            return "ANY_UNDEF"
        return "NULL"

    def game_class(self, name):
        ci = self.w.classes.get(name)
        return ci is not None and not ci.engine

    def find_game_virtuals(self):
        """methods that are overridden somewhere and are not one of the engine's fixed slots; and every method
        of an interface: a call through an interface type goes to the method of the object's own class"""
        w = self.w
        for ci in w.classes.values():
            if ci.engine:
                continue
            if ci.interface:
                for name, m in ci.members.items():
                    if m.kind in ("method", "get", "set") and not m.static:
                        self.gslots.setdefault((ci.name, name), self.slot_name(ci.name, m))
                continue
            for name, m in ci.members.items():
                # getters and setters too: an overridden `get x` read through the parent's type is the child's
                if m.kind not in ("method", "get", "set") or m.static or name == "$ctor":
                    continue
                root = w.root_owner(ci.name, name)
                if root is ci and not w.overridden_below(ci.name, name):
                    continue
                if root.builtin or root.engine:
                    continue
                self.gslots.setdefault((root.name, name), self.slot_name(root.name, m))

    @staticmethod
    def slot_name(cls, m):
        """the C name of a virtual member: Class_method, Class_get_x, Class_set_x"""
        if m.kind == "get":
            return "%s_get_%s" % (cls, m.name)
        if m.kind == "set":
            return "%s_set_%s" % (cls, m.name.rstrip("="))
        return "%s_%s" % (cls, m.name)

    def is_virtual(self, owner, name):
        root = self.w.root_owner(owner, name)
        return root is not None and (root.name, name) in self.gslots

    # ------------------------------------------------------------ conversions
    @staticmethod
    def list_get_obj(c):
        """`List_get(l, i)` (alone, or last in a comma expression that orders its operands: `(_t1 = a,
        _t2 = b, List_get(_t1, _t2))`) read as an object: the same text with List_getObj (as3rt.h: the
        pointer straight from the item, no Any). None for any other text."""
        k = c.rfind("List_get(")
        if k < 0 or (k > 0 and (c[k - 1].isalnum() or c[k - 1] == "_")):
            return None
        depth = 0
        end = -1
        for j in range(k + len("List_get"), len(c)):
            if c[j] == "(":
                depth += 1
            elif c[j] == ")":
                depth -= 1
                if depth == 0:
                    end = j
                    break
        if end < 0:
            return None
        rest = c[end + 1:]
        if k == 0 and rest == "":
            return "List_getObj(" + c[k + len("List_get("):]
        # the ordered form: "(" + assignments to temporaries + ", " + List_get(...) + ")"
        if rest == ")" and c.startswith("(_t") and c[k - 2:k] == ", ":
            depth = 0
            for j, ch in enumerate(c):  # the first "(" must close at the very end
                depth += ch == "("
                depth -= ch == ")"
                if depth == 0 and j < len(c) - 1:
                    return None
            return c[:k] + "List_getObj(" + c[k + len("List_get("):]
        return None

    as_text = False  # conv() makes a text, not a value for a String variable (text())

    def text(self, e):
        """e as a text (`+`, trace, String(x), a key): undefined is "undefined" there; conv(e, "String") is a store"""
        saved, self.as_text = self.as_text, True
        try:
            return self.conv(e, "String")
        finally:
            self.as_text = saved

    def conv(self, e, t, ct=None, node=None):
        """E -> C text of type (t, ct)"""
        if ct is None:
            ct = self.ctype(t)
        sct = e.ct or self.ctype(e.t)
        c = e.c
        if c.startswith("AS2C_TODO("):
            sct = "Any"
        if ct == "As3Array" and c == "List_new()":
            return "AS3_ARRAY()"  # `new Array()` into an array field of an engine class (Kingdom: _animations = new Array())
        if e.kind in ("method", "super_method"):  # (super.f as a value: the parent's f, bound to this)
            e = self.closure(e)
            sct, c = e.ct, e.c
        if e.kind == "class":
            if ct == "Any":
                return "any_class(%s)" % c
            if ct == "const char *":
                # "[class Name]" (code scan KS-07: the class object's bytes were read as text)
                return "any_to_str(any_class(%s))" % c
            return c
        if e.kind == "setter":
            # a = b.solid = false: the setter call, then the value
            return "(%s, %s)" % (c, self.conv(e.val, t, ct))
        if e.kind == "assign":
            e = E("(%s)" % c, e.t, e.ct)
            c = e.c
        if sct == ct:
            return c
        if sct.endswith(" *") and sct[:-2] in VALUE_STRUCTS and sct[:-2] in ("Point", "Rectangle", "Matrix", "ColorTransform"):
            # a value struct (no class header) as a String or a Number: Flash's toString, NaN (code scan
            # KS-03: as3_obj_str / as3_obj_num read its first number as a class pointer)
            if ct == "const char *":
                return "%s_toString(%s)" % (sct[:-2], c)
            if ct in NUM_CT:
                return "as3_struct_num(%s)" % c if ct == "Number" else "((void)(%s), 0)" % c
        if ct == "As3List *" and sct.replace("const ", "") in ("int32_t *", "uint32_t *", "Number *"):
            # a C array has no length: casting it to an Array would read garbage
            raise ValueError("C array %s used as an AS3 Array: an engine function must return an As3List" % c)
        if sct.startswith("As3Array"):
            arr = "&" + self.paren(c) if sct == "As3Array" else c
            if ct == "As3List *":
                return "List_fromArray(%s)" % arr
            if ct == "Any":
                return "any_obj(List_fromArray(%s))" % arr
            if ct == "bool":
                return "true"
        if ct == "void":
            return c
        if sct == "void":
            # the result of a void function used as a value: undefined (code scan KS-20: any_obj(f()) did not
            # compile)
            undef = {"Any": "ANY_UNDEF", "Number": "NAN", "bool": "false"}.get(ct, "0" if ct in NUM_CT else "NULL")
            return "((void)(%s), %s)" % (c, undef)
        if ct == "Any":
            if e.t == "Class" and sct == "const void *":
                return "any_classref(%s)" % c  # a class or an embedded file: decided at run time
            if sct in NUM_CT:
                return "any_num(%s)" % c
            if sct == "bool":
                return "any_bool(%s)" % c
            if sct == "const char *":
                return "any_str(%s)" % c
            if sct in VALUE_STRUCTS:
                ptr = "&%s" % c if self.is_lvalue(c) else "as3_copy((%s[]){%s}, sizeof(%s))" % (sct, c, sct)
                return "%s(%s)" % (self.box_fn(sct), ptr)
            if sct == "As3Callback0":
                return "any_cb0(%s)" % c
            return "%s(%s)" % (self.box_fn(sct.replace("const ", "").replace(" *", "").strip()), c)
        if sct == "Any":
            if ct == "Number":
                return "any_to_num(%s)" % c
            if ct == "int32_t":
                return "AS3_INT(any_to_num(%s))" % c
            if ct == "uint32_t":
                return "AS3_UINT(any_to_num(%s))" % c
            if ct == "bool":
                return "any_to_bool(%s)" % c
            if ct == "const char *":
                return "%s(%s)" % ("any_to_str" if self.as_text else "any_coerce_str", c)
            if ct in ("As3Callback0", "As3Callback2", "As3AnimCallback"):
                return "any_to_%s(%s)" % (ct[3:].lower(), c)
            if ct in VALUE_STRUCTS:
                return "(*(%s *)any_to_obj(%s))" % (ct, c)
            if ct == "const void *" and t == "Class":
                return "any_to_classref(%s)" % c  # a class object or an embedded file's path
            if ct == "As3Xml *":
                # checked: an XML object, a String parsed (XML(text)), else null. A save file's Object
                # read as XML crashed Anodyne's Registry.patch_some_tree (load.data.stateful)
                return "any_to_xml(%s)" % c
            direct = self.list_get_obj(c)
            if direct is not None:
                return "((%s)%s)" % (ct, direct)
            return "((%s)any_to_obj(%s))" % (ct, c)
        if ct == "bool":
            if sct in NUM_CT:
                return "as3_truthy(%s)" % c if sct == "Number" else "(%s != 0)" % c
            if sct == "const char *":
                return "as3_str_truthy(%s)" % c
            return "(%s != NULL)" % c
        if ct in NUM_CT:
            if sct == "bool":
                return "(%s)(%s)" % (ct, c)
            if sct == "const char *":
                inner = "as3_str_num(%s)" % c
                return inner if ct == "Number" else ("AS3_INT(%s)" if ct == "int32_t" else "AS3_UINT(%s)") % inner
            if sct in NUM_CT:
                if re.match(r"^\d+$", c) and ct in ("uint32_t", "int32_t", "Number"):
                    return c
                if sct == "int64_t" and ct in ("int32_t", "uint32_t"):
                    # an exact integer: ToInt32 / ToUint32 are its low 32 bits
                    return "(int32_t)(uint32_t)(%s)" % c if ct == "int32_t" else "(uint32_t)(%s)" % c
                if ct == "int32_t":
                    return "AS3_INT(%s)" % c if sct in ("Number", "double", "float") else "(int32_t)(%s)" % c
                if ct == "uint32_t":
                    return "AS3_UINT(%s)" % c if sct in ("Number", "double", "float", "int32_t") else "(uint32_t)(%s)" % c
                return c if sct in ("int32_t", "float", "double", "int", "uint8_t", "int16_t", "uint16_t") else "(Number)(%s)" % c
            if c == "NULL":
                return "0"
            if sct == "As3Xml *" or (sct == "As3List *" and e.t == "XMLList"):
                # Number(xml): the number its text reads as (int(vars.savex) in Snailiad's save); the
                # pointer was taken for the number
                inner = "as3_str_num(%s(%s))" % ("Xml_toString" if sct == "As3Xml *" else "XmlList_toString", c)
                return inner if ct == "Number" else ("AS3_INT(%s)" if ct == "int32_t" else "AS3_UINT(%s)") % inner
            if e.t not in ("Class", "Function") and sct.endswith("*") and sct not in ("void *", "const void *"):
                # an object as a number: its valueOf() (as3rt.c as3_obj_num); the address was compared before
                # (`new Date(5) < new Date(6)`, T_Date)
                inner = "as3_obj_num(%s)" % c
                return inner if ct == "Number" else ("AS3_INT(%s)" if ct == "int32_t" else "AS3_UINT(%s)") % inner
            return "(%s)(intptr_t)(%s)" % (ct, c)
        if ct == "const char *":
            if sct in ("const void *", "void *"):
                if e.t == "Class" and c != "NULL" and not c.startswith('"'):
                    # a class ("[class Name]") or an embedded file (its path): decided at run time
                    return "any_to_str(any_classref(%s))" % c
                return c if c == "NULL" or c.startswith('"') or e.t == "Class" else "(const char *)%s" % c
            if sct in NUM_CT:
                return "as3_num_str(%s)" % c
            if sct == "bool":
                return "as3_bool_str(%s)" % c
            if sct == "As3Xml *":
                return "Xml_toString(%s)" % c
            if sct == "As3List *":
                # an XMLList is its text or its XML (two elements: their XML on two lines, not "1,2": code
                # scan KS-35)
                return "%s(%s)" % ("XmlList_toString" if e.t == "XMLList" else "List_toString", c)
            if c == "NULL":
                return c
            if e.t == "Class":  # a class object (getDefinitionByName): "[class Name]", not an object's text
                return "any_to_str(any_classref(%s))" % c
            return "as3_obj_str(%s)" % c
        if ct == "As3Xml *" and sct == "As3List *":
            return "Xml_first(%s)" % c
        if ct in VALUE_STRUCTS:
            if sct == ct + " *" or sct == "const " + ct + " *":
                return "(*%s)" % c
            if c == "NULL":
                return "(%s){0}" % ct
            return "(*(%s *)%s)" % (ct, c)
        if sct in VALUE_STRUCTS:
            if ct.endswith("*"):
                addr = "&%s" % c if self.is_lvalue(c) else "(%s[]){%s}" % (sct, c)  # a temporary that lives until the block ends
                return addr if sct + " *" == ct or "const " + sct + " *" == ct else "(%s)%s" % (ct, addr)
        if ct in ("As3Callback0", "As3Callback2", "As3AnimCallback"):
            if c == "NULL":
                return "(%s)AS3_NULL_FN" % ct
            return "any_to_%s(%s)" % (ct[3:].lower(), self.conv(e, "*", "Any"))
        if self.is_ptr(ct) or ct == "const void *":
            if c == "NULL" or sct in ("void *", "const void *"):
                return c
            if sct in NUM_CT or sct == "bool":
                return "(%s)(intptr_t)(%s)" % (ct, c)
            return "(%s)%s" % (ct, c)
        return "(%s)%s" % (ct, c)

    HAS_KLASS = {"As3List", "As3Dict", "As3Xml", "As3Bytes", "As3Closure", "NativeBitmap", "void", "As3Object"}

    def box_fn(self, base):
        """which any_* function boxes a pointer to C struct `base`"""
        # the engine's value structs only: a translated Flixel's FlxPoint / FlxRect are objects with a class
        # header (as2c.py takes them out of VALUE_STRUCTS); boxed as a Point, a write to .x went over the
        # class pointer (Anodyne's Frog: EventScripts.scale_vector(this, player, b.velocity, ...), a crash later)
        if base == "Point" or (base == "FlxPoint" and base in VALUE_STRUCTS):
            return "any_point"   # {Number x, y}: no class header in C
        if base == "Rectangle" or (base == "FlxRect" and base in VALUE_STRUCTS):
            return "any_rect"    # {Number x, y, width, height}
        if base in self.HAS_KLASS or self.game_class(base) or (base + "_class") in self.w.cnames:
            return "any_obj"
        ci = self.w.classes.get(base)
        if ci is not None and not ci.engine:
            return "any_obj"
        return "any_raw"         # an engine struct without a class header (BitmapData, FlxAnim...): opaque

    def as_bool(self, e):
        if e.t == "void" or e.ct == "void":
            return "((void)(%s), false)" % e.c  # a void call in a condition: undefined, false
        return self.conv(e, "Boolean", "bool")

    @staticmethod
    def is_lvalue(c):
        """can C take the address of this text? (a variable or a member chain, no call)"""
        return re.match(r"^\(?\*?[A-Za-z_][\w\.\->\[\]]*\)?$", c) is not None

    def closure(self, e):
        """a method reference used as a value"""
        self.closure_fns.add(e.c.split(", (void *)")[-1])
        return E("any_fn(%s)" % e.c, "Function", "Any")

    # ------------------------------------------------------------ names
    def lookup_local(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def name(self, n):
        name = n.name
        loc = self.lookup_local(name)
        if loc is not None:
            return E(loc[1], loc[0], self.ctype(loc[0]))
        if self.cls is not None and not self.fn_static and self.array_member(self.cls.name, name) \
                and self.w.find("Array", name) is not None:
            return self.expr(Node("Member", n.line, object=Node("This", n.line), name=name))
        m = self.w.find_static(self.cls.name, name) if self.fn_static else self.w.find(self.cls.name, name)
        if m is None and (name + "=") in [k for ci in self.w.chain(self.cls.name) for k in ci.members]:
            m = self.w.find(self.cls.name, name + "=")
        if m is not None and self.fn_static and not (m.static or (m.kind == "field" and m.embed)):
            # AVM2: a static method's scope is the class object, not an instance: an instance member's
            # name is not found there (the rules below: the class object's own `length`, a global...)
            m = None
        if m is not None:
            this = E("self", self.cls.name, self.cls.name + " *")
            if m.static or (m.kind == "field" and m.embed):
                return self.static_member(m, n)
            return self.member_of(this, m, n)
        if name in self.w.classes:
            ci = self.w.classes[name]
            if (name + "_class") not in self.w.cnames and (ci.builtin or ci.engine):
                # a class of the runtime without a C class object (String, Object, int, XML...): the runtime's
                # one for that name. &Object_class did not link (code scan KS-07, T_ScanLang)
                return E('as3_builtin_class("%s")' % name, name, "const void *", kind="class")
            return E("&%s_class" % name, name, "const void *", kind="class")
        if name == "NaN":
            return E("NAN", "Number")
        if name == "Infinity":
            return E("INFINITY", "Number")
        if name == "length" and self.cls is not None:
            # the class's static scope is its Class object, whose `length` is the number of the
            # constructor's parameters (AVM2). Flixel 2.55 FlxObject.overlaps loops `while(i < length)`
            # and so looks at the group's first 4 members, in Flash as here.
            ctor = self.cls.members.get("$ctor")
            count = len([p for p in (ctor.params or []) if not (len(p) > 3 and p[3])]) if ctor is not None else 0
            return E(str(count), "int", "int32_t")
        if name in NAMESPACES:
            # a namespace as a value (new QName(mx_internal, "x")): its URI, what Namespace.toString gives
            return E(cstr(NAMESPACES[name]), "String")
        if name == "global":
            # a script's global object (FFDec writes `global.Void = ...` in a script's initialiser)
            return E("as3_global()", "Object", "Any")
        if getattr(self, "e4x_item", None):
            # inside xmlList.(condition): a name is the children of that name of the node tested
            return E("Xml_child(%s, %s)" % (self.e4x_item, cstr(name)), "XMLList", "As3List *")
        if self.undefined_class_name(name):
            return E(self.undefined_name(n, name), "*", "Any")
        return E(self.todo(n, "unknown name %s" % name), "*", "Any")

    def undefined_class_name(self, name):
        """a class name (capitalised) that no source and no library defines, and that is not a Flash
        Player class (an import from flash.*: a gap of the library, a TODO) nor a class whose file did not
        parse (a parse error)"""
        if not name or not name[0].isupper() or "." in name or "<" in name or name in getattr(self, "unparsed", ()):
            return False
        if name in AS3_TOP_LEVEL:
            return False
        imports = getattr(self.cls.file, "imports", None) or [] if self.cls is not None else []
        return not any(i.startswith("flash.") and (i.endswith("." + name) or i.endswith(".*")) for i in imports)

    def undefined_name(self, node, name):
        """a class the program's sources do not have (Kingdom's MochiWrapper, kept out of its repository):
        Flash Player throws ReferenceError #1065 when the code reaches it (as3rt.c as3_undefined_name);
        listed in gen_report.txt"""
        self.undefined.append((self.cls.file.rel if self.cls else "?", getattr(node, "line", 0), name))
        return "as3_undefined_name(%s)" % cstr(name)

    def static_member(self, m, n):
        owner = m.owner.name
        if m.kind == "field":
            if m.embed:
                return E("%s_%s" % (owner, scid(m)), "Class", "const void *")
            if m.owner.engine and not m.owner.builtin:
                full = "%s_%s" % (owner, m.name)
                if full not in self.w.cnames and m.name in self.w.cnames:
                    return E(m.name, m.type, self.ctype(m.type))  # an enum member of the engine: LEFT, FLOOR...
                if full not in self.w.cnames:
                    self.missing_c[full + " (constant)"] = self.missing_c.get(full + " (constant)", 0) + 1
                return E(full, m.type, self.ctype(m.type))
            if owner == "Math":
                return E("Math_%s" % m.name, "Number")
            if owner in ("Number", "int", "uint"):
                k = {"int_MAX_VALUE": "2147483647", "int_MIN_VALUE": "(-2147483647 - 1)", "uint_MAX_VALUE": "4294967295u", "uint_MIN_VALUE": "0u",
                     "Number_MAX_VALUE": "1.7976931348623157e+308", "Number_MIN_VALUE": "AS3_NUMBER_MIN_VALUE", "Number_NaN": "NAN",
                     "Number_POSITIVE_INFINITY": "INFINITY", "Number_NEGATIVE_INFINITY": "(-INFINITY)"}["%s_%s" % (owner, m.name)]
                return E(k, owner)
            guard = self.init_guard(m.owner) if (not self.static_is_const(m) or "$static" in m.owner.members) else None
            if guard:
                return E("(*(%s, &%s_%s))" % (guard, owner, scid(m)), m.type, self.ctype(m.type))
            return E("%s_%s" % (owner, scid(m)), m.type, self.ctype(m.type))
        if m.kind == "get":
            p = self.w.cprotos.get("%s_get_%s" % (owner, m.name))
            call = "%s_get_%s()" % (owner, m.name)
            guard = None if m.owner.engine else self.init_guard(m.owner)  # a static getter of another class: it is initialised first
            if guard:
                call = "(%s, %s)" % (guard, call)
            return E(call, m.type, p.ret if p else self.ctype(m.type))
        if m.kind == "method":
            return E("NULL, (void *)%s_%s" % (owner, m.name), "Function", kind="method")
        return E(self.todo(n, "static %s" % m.name), "*", "Any")

    def member_of(self, obj, m, n):
        """obj.m for a resolved member"""
        owner = m.owner.name
        cstruct = m.owner.name
        deref = "." if (obj.ct in VALUE_STRUCTS) else "->"
        if m.static or (m.kind == "field" and m.embed):
            return self.static_member(m, n)
        if m.kind == "field":
            ct = None
            if m.owner.engine:
                ct = self.w.cfield(cstruct, m.name)
                if ct is None and ("%s_get_%s" % (owner, m.name)) in self.w.cprotos:
                    # an AS3 field that the engine keeps differently
                    p = self.w.cprotos["%s_get_%s" % (owner, m.name)]
                    return E("%s_get_%s(%s)" % (owner, m.name, self.conv(obj, m.owner.name, cstruct + " *")), m.type, p.ret)
                if ct is None and not m.owner.builtin:
                    # an engine class (tools/as2c/lib_native: declarations of C) without that field in C: the
                    # declaration and the C struct disagree
                    return E(self.todo(n, "field %s.%s is not in the C struct %s" % (m.owner.name, m.name, cstruct)), "*", "Any")
                cnt = self.w.count_field(cstruct, m.name) if ct is not None else None
                if cnt is not None:
                    # a C array of objects with its count beside it: read as an Array (a copy)
                    o = self.paren(obj.c)
                    if ct.replace(" ", "").endswith("**"):
                        return E("List_ofPointers((void *const *)%s%s%s, %s%s%s)" % (o, deref, m.name, o, deref, cnt), "Array", "As3List *")
                    return E("List_ofInts((const int32_t *)%s%s%s, %s%s%s, %s)" % (o, deref, m.name, o, deref, cnt,
                             "true" if "uint32_t" in ct else "false"), "Array", "As3List *")
                if ct is not None:
                    return E("%s%s%s" % (self.paren(obj.c), deref, m.name), m.type, ct)  # an engine field: its C name as it is
            if ct is None:
                ct = self.ctype(m.type)
            return E("%s%s%s" % (self.null_checked(obj, deref), deref, fcid(m)), m.type, ct)
        if m.kind in ("get", "set"):
            getter = self.w.find(owner, m.name) if m.kind == "set" else m
            name = m.name.rstrip("=")
            p = self.w.cprotos.get("%s_get_%s" % (owner, name))
            if p is None and m.owner.engine and self.w.cfield(cstruct, name) is not None:
                return E("%s%s%s" % (self.paren(obj.c), deref, cid(name)), m.type, self.w.cfield(cstruct, name))  # a plain field in C
            if getter is not None and getter.kind == "get" and not getter.static and self.is_virtual(getter.owner.name, name) \
                    and getattr(n, "kind", None) != "Super" and not (n is not None and getattr(n, "object", None) is not None and n.object.kind == "Super"):
                root = self.w.root_owner(getter.owner.name, name)
                return E("V_%s(%s)" % (self.gslots[(root.name, name)], obj.c), m.type, self.ctype(m.type))
            return E("%s_get_%s(%s)" % (owner, name, self.conv(obj, m.owner.name, cstruct + " *")), m.type, p.ret if p else self.ctype(m.type))
        if m.kind == "method":
            via_super = getattr(n, "kind", None) == "Super" or (n is not None and getattr(n, "object", None) is not None
                                                                 and n.object.kind == "Super")
            root = self.w.root_owner(m.owner.name, m.name)
            if not m.static and not via_super and root is not None and not root.interface and self.is_virtual(m.owner.name, m.name) \
                    and self.is_lvalue(obj.c):
                # a method that a subclass overrides, taken as a value: the object's own override (AS3 binds
                # `create` in FlxGame's addEventListener(ENTER_FRAME, create) to Core.create). It was always
                # the class's own function: Fear Less!'s Core.create never ran, Core.MCscore stayed null and
                # every button of the results screen stopped at it (2026-11-23, T_MethodValue)
                slot = self.gslots[(root.name, m.name)]
                for ci in self.w.classes.values():
                    om = ci.members.get(m.name) if not ci.engine and not ci.builtin else None
                    if om is not None and om.kind == "method" and self.w.root_owner(ci.name, m.name) is root:
                        self.closure_fns.add(self.fn_cname(ci, om))  # their thunks (reflect.py)
                return E("%s, (void *)VF_%s(%s)" % (obj.c, slot, obj.c), "Function", kind="method")
            if not m.static and not via_super and root is not None and root.interface and self.is_lvalue(obj.c) \
                    and (root.name, m.name) in self.gslots:
                # a method taken as a value through an interface: the object's class's own (its interface slot).
                # IScanRun_go is no function: the C did not compile (code scan KS-06, T_ScanLang)
                slot = self.gslots[(root.name, m.name)]
                for ci in self.w.classes.values():
                    om = ci.members.get(m.name) if not ci.engine and not ci.builtin and not ci.interface else None
                    if om is not None and om.kind == "method" and self.w.implements(ci.name, root.name):
                        self.closure_fns.add(self.fn_cname(ci, om))  # their thunks (reflect.py)
                return E("%s, (void *)VF_%s(%s)" % (obj.c, slot, obj.c), "Function", kind="method")
            return E("%s, (void *)%s_%s" % (obj.c, owner, m.name), "Function", kind="method")
        return E(self.todo(n, "member %s" % m.name), "*", "Any")

    def null_checked(self, obj, deref):
        """obj in obj->field checked for null (Flash: TypeError #1009, as3rt.h AS3_NN).
        Not `self` (a method checks it once, AS3_SELF) nor a value struct."""
        c = obj.c
        if deref != "->" or c == "self" or re.match(r"^\(\([\w ]+\*\)self\)$", c):
            return self.paren(c)
        ct = obj.ct or self.ctype(obj.t)
        if not ct or not ct.endswith("*") or ct in ("void *", "const void *"):
            return self.paren(c)
        return "AS3_NN(%s, %s)" % (ct, c)

    def class_value(self, cname):
        """a class as an Any value: its class object; a built-in class (Math, String...) through
        as3_builtin_class"""
        ci = self.w.classes.get(cname)
        if (cname + "_class") in self.w.cnames or (ci is not None and not ci.builtin and not ci.engine):
            return "any_class(&%s_class)" % cname
        return "any_class(as3_builtin_class(%s))" % cstr(cname)

    def scope_c(self):
        """the class whose code reaches members by name (as3rt.h dyn_get_in): Flash finds a private
        member only from its own class. NULL: a class without private members (no private member of
        any class is reached)."""
        ci = self.cls
        if ci is None or not any(m.access == "'p'" for m in ci.members.values()):
            return "NULL"
        return "&%s_class" % ci.name

    @staticmethod
    def paren(c):
        return c if re.match(r"^[\w\.\->\[\]]+$", c) or (c.startswith("(") and c.endswith(")")) else "(%s)" % c

    # ------------------------------------------------------------ expressions
    def expr(self, n):
        # every node is translated once: the code below often asks for the same sub-expression
        # again (to look at its type), and translating twice would also repeat its side effects
        # The node itself is stored with the result: the translator makes temporary nodes
        # (`a += b` becomes `a = a + b`), and Python gives the id of a freed node to the next one.
        key = (id(n), self.in_condition)
        hit = self.memo.get(key)
        if hit is None or hit[0] is not n:
            hit = (n, getattr(self, "x_" + n.kind)(n))
            self.memo[key] = hit
        return hit[1]

    def x_Num(self, n):
        t = n.text
        if t.lower().startswith("0x"):
            v = int(t, 16)
            if v > 0xffffffff:  # past 32 bits: a Number (C would make it a 64-bit integer)
                return E("%d.0" % v, "Number")
            return E(t + "u" if v > 0x7fffffff else t, "uint" if v > 0x7fffffff else "int")
        # AS3 has no octal: 010 is ten. In C a leading 0 is octal (010 is eight, 08 does not compile),
        # so the zeros in front go
        if re.match(r"^\d", t):
            m = re.match(r"^0+(?=\d)", t)
            if m:
                t = t[m.end():]
        if re.match(r"^\d+$", t):
            v = int(t)
            if v > 0xffffffff:
                return E(t + ".0", "Number")
            return E(t + "u" if v > 0x7fffffff else t, "uint" if v > 0x7fffffff else "int")
        return E(t if not t.endswith(".") else t + "0", "Number")

    def x_Str(self, n):
        # A string that is the name of a member of some class may be used as a member name later
        # (EventScripts.send_property_to(light, "base_x_scale", ...) -> o[prop] = v): such names
        # must be in the reflection tables, whatever object they will be used on.
        v = n.value
        # (not for tools/as2c/lib: Event.RENDER = "render" is an event name there, not a member name)
        lib = getattr(getattr(getattr(self, "cls", None), "file", None), "lib", False)
        if not lib and re.match(r"^[A-Za-z_]\w*$", v) and v in self.all_member_names():
            self.dyn_names.add(v)
        return E(cstr(v), "String")

    def all_member_names(self):
        if getattr(self, "_member_names", None) is None:
            self._member_names = {m.rstrip("=") for ci in self.w.classes.values() if not ci.builtin for m in ci.members}
        return self._member_names

    def lib_regexp(self):
        """the AS3 library's RegExp (tools/as2c/lib/RegExp.as) is part of the program"""
        ci = self.w.classes.get("RegExp")
        return ci is not None and not ci.engine and not ci.builtin

    def x_Regex(self, n):
        if self.lib_regexp():
            # /source/flags -> new RegExp("source", "flags")
            text = n.text
            end = text.rfind("/")
            source, flags = text[1:end], text[end + 1:]
            return self.expr(Node("New", n.line, type=Node("Name", n.line, name="RegExp"),
                                  args=[Node("Str", n.line, value=source, raw=None), Node("Str", n.line, value=flags, raw=None)]))
        return E("AS3_REGEX(%s)" % cstr(n.text), "RegExp", "const char *")

    REGEXP_STRING_METHODS = {"match": "stringMatch", "search": "stringSearch", "replace": "stringReplace", "split": "stringSplit"}

    def regexp_string_call(self, n):
        """s.match / search / replace / split with a RegExp of the library -> RegExp.stringMatch(s, re, ...)"""
        callee = n.callee
        helper = self.REGEXP_STRING_METHODS[callee.name]
        call = Node("Call", n.line, callee=Node("Member", n.line, object=Node("Name", n.line, name="RegExp"), name=helper),
                    args=[callee.object] + list(n.args))
        return self.x_Call(call)

    def x_Null(self, n):
        return E("NULL", "null", "void *")

    def x_Undefined(self, n):
        return E("ANY_UNDEF", "*", "Any")

    def x_True(self, n):
        return E("true", "Boolean")

    def x_False(self, n):
        return E("false", "Boolean")

    def x_This(self, n):
        if getattr(self, "nested_this", False):
            return E("_this", "*", "Any")  # a function expression: the thisArg of call / apply (emit_nested)
        return E("self", self.cls.name, self.cls.name + " *")

    def x_Super(self, n):
        return E("self", self.cls.extends or "Object", (self.cls.extends or "As3Object") + " *", kind="super")

    def x_Name(self, n):
        return self.name(n)

    def x_Paren(self, n):
        e = self.expr(n.value)
        return E("(%s)" % e.c, e.t, e.ct, e.kind)

    def x_Comma(self, n):
        es = [self.expr(i) for i in n.items]
        return E("(%s)" % ", ".join(e.c for e in es), es[-1].t, es[-1].ct)

    def constant_table(self, items):
        """a long literal of constants only -> (C table name, "Nums" / "Strs"), the table declared at file
        level; else None"""
        if len(items) < 32:
            return None

        def num(x):
            return x.kind == "Num" or (x.kind == "Unary" and x.op == "-" and x.value.kind == "Num")
        if all(num(x) for x in items):
            kind, ctype = "Nums", "Number"
        elif all(x.kind == "Str" for x in items):
            kind, ctype = "Strs", "const char *const"
        else:
            return None
        self.table_uid = getattr(self, "table_uid", 0) + 1
        name = "_table%d" % self.table_uid
        vals = [self.expr(x).c for x in items]
        lines = ["static const %s %s[%d] = {" % (ctype, name, len(vals))]
        for k in range(0, len(vals), 16):
            lines.append("\t" + ", ".join(vals[k:k + 16]) + ",")
        lines.append("};")
        self.nested_decls += lines
        return name, kind

    def in_order_texts(self, nodes, texts, ct):
        """the C texts of AS3 expressions that C would evaluate in any order (the items of LIST(...) /
        Dict_of(...) / AS3_CAT(...)): when a later one has an effect, the ones up to it go into temporaries
        first, as call_args does with arguments. [n(), n()] and {a: n(), b: n()} came out reversed with MSVC
        (audit, T_AuditLang). The temporaries ride in the enclosing seq frame (with_seq), else before the
        statement."""
        last = max([j for j, x in enumerate(nodes) if self.has_effects(x)], default=-1)
        out = []
        for j, (x, t) in enumerate(zip(nodes, texts)):
            if j <= last and j < len(nodes) - 1 and x.kind not in ("Num", "Str", "Undefined", "Null", "True", "False"):
                tmp = self.new_tmp(ct)
                if self.seq_stack:
                    self.seq_stack[-1].append("%s = %s" % (tmp, t))
                else:
                    self.pre.append("%s = %s;" % (tmp, t))
                t = tmp
            out.append(t)
        return out

    def x_Array(self, n):
        return self.with_seq(self.x_Array_inner, n)

    def x_Array_inner(self, n):
        if not n.items:
            return E("List_new()", "Array")
        table = self.constant_table(n.items)
        if table is not None:
            return E("List_of%s(%s, %d)" % (table[1], table[0], len(n.items)), "Array", "As3List *")
        items = ", ".join(self.in_order_texts(n.items, [self.conv(self.expr(i), "*", "Any") for i in n.items], "Any"))
        return E("LIST(%s)" % items, "Array")

    def x_VectorLit(self, n):
        """new <T>[a, b]: the items coerced to T"""
        vt = "Vector.<%s>" % n.type
        if not n.items:
            return E("Vector_make(List_new(), false)", vt, "As3List *")
        return E("Vector_make(LIST(%s), false)" % ", ".join(self.to_elem(self.expr(i), n.type) for i in n.items), vt, "As3List *")

    def x_Object(self, n):
        return self.with_seq(self.x_Object_inner, n)

    def x_Object_inner(self, n):
        if not n.items:
            return E("any_obj(Dict_new())", "Object", "Any")
        values = self.in_order_texts([v for k, v in n.items], [self.conv(self.expr(v), "*", "Any") for k, v in n.items], "Any")
        parts = ", ".join("%s, %s" % (cstr(k), t) for (k, v), t in zip(n.items, values))
        return E("any_obj(Dict_of(%d, %s))" % (len(n.items), parts), "Object", "Any")

    def x_XmlLit(self, n):
        if n.text is None:
            # E4X {expression}s (parse.py xml_literal): the text around them and each value, escaped as
            # XML text or written as a quoted attribute value (Xml_value), made into one literal
            parts = []
            for text, expr, attr in n.pieces:
                if text:
                    parts.append(cstr(text))
                parts.append("Xml_value(%s, %s)" % (self.conv(self.expr(expr), "*", "Any"), "true" if attr else "false"))
            if n.tail:
                parts.append(cstr(n.tail))
            return E("Xml_parse(AS3_CAT(%s))" % ", ".join(parts), "XML")
        return E("Xml_parse(%s)" % cstr(n.text), "XML")

    def x_FunctionExpr(self, n):
        cname, thunk = self.emit_nested(n.function)
        return E("any_fn4(%s, (void *)%s, %s, %d)" % ("_env" if self.env else "NULL", cname, thunk, self.fn_length(n.function)),
                 "Function", "Any")

    def x_SelfFunction(self, n):
        """the function expression the code is in (parse.py: its own name inside it)"""
        return E("any_fn4(_penv, (void *)%s, %s_thunk, %d)" % (self.self_fn[0], self.self_fn[0], self.self_fn[1]), "Function", "Any")

    def x_Cond(self, n):
        a, b = self.expr(n.a), self.expr(n.b)
        t, ct = self.common(a, b)
        return E("(%s ? %s : %s)" % (self.as_bool(self.expr(n.cond)), self.conv(a, t, ct), self.conv(b, t, ct)), t, ct)

    def common(self, a, b):
        act, bct = a.ct or self.ctype(a.t), b.ct or self.ctype(b.t)
        if act == bct:
            return a.t, act
        # null with a number or a Boolean: an untyped value (code scan KS-16: `c ? null : 5` gave 0)
        if a.c == "NULL":
            return (b.t, bct) if bct not in NUM_CT and bct != "bool" else ("*", "Any")
        if b.c == "NULL":
            return (a.t, act) if act not in NUM_CT and act != "bool" else ("*", "Any")
        if act in NUM_CT and bct in NUM_CT:
            return "Number", "Number"
        if self.is_ptr(act) and self.is_ptr(bct) and act != "Any" and bct != "Any":
            for ci in self.w.chain(a.t):
                if self.w.is_subclass(b.t, ci.name):
                    return ci.name, ci.name + " *"
            return "*ptr", "void *"
        return "*", "Any"

    def x_Unary(self, n):
        op = n.op
        if op in ("++", "--"):
            return self.incdec(n.value, op, prefix=True, node=n)
        if op == "delete":
            v = n.value
            if v.kind == "Index":
                e = self.ordered(v, ("object", "index"), lambda v2: self.x_Unary(self.with_fields(n, value=v2)))
                if e is not None:
                    return e
                o = self.expr(v.object)
                return E("dyn_delete(%s, %s)" % (self.conv(o, "*", "Any"), self.conv(self.expr(v.index), "*", "Any")), "Boolean")
            if v.kind == "Member":
                o = self.expr(v.object)
                return E("dyn_delete(%s, any_str(%s))" % (self.conv(o, "*", "Any"), cstr(v.name)), "Boolean")
            if v.kind == "Attr" and v.object is not None and isinstance(v.name, str):
                # delete xml.@name: the runtime's XML delete takes the attribute as "@name" (T_AuditXml)
                o = self.expr(v.object)
                return E("dyn_delete(%s, any_str(%s))" % (self.conv(o, "*", "Any"), cstr("@" + v.name)), "Boolean")
            return E(self.todo(n, "delete"), "Boolean")
        e = self.expr(n.value)
        if op == "!":
            return E("!%s" % self.paren(self.as_bool(e)), "Boolean")
        if op == "typeof":
            return E("any_typeof(%s)" % self.conv(e, "*", "Any"), "String")
        if op == "void":
            return E("((void)%s, ANY_UNDEF)" % e.c, "*", "Any")
        ect = e.ct or self.ctype(e.t)
        if op == "~":
            return E("(~%s)" % self.paren(self.conv(e, "int", "int32_t")), "int")
        if ect not in NUM_CT:
            e = E(self.conv(e, "Number", "Number"), "Number")
        if op == "-" and e.t == "uint":
            return E("(-(Number)%s)" % self.paren(e.c), "Number")
        if op == "-" and re.fullmatch(r"0+|0[xX]0+", e.c):
            return E("(-0.0)", "Number")  # the literal -0 is the Number -0 (C's (-0) is the int 0)
        if op == "-" and ect in ("int32_t", "int64_t") and not re.match(r"^\d+$", e.c):
            # -int is a Number in AS3: -int.MIN == 2147483648 (in int32_t: overflow), and -0 is -0
            # (1 / -i is -Infinity for i = 0; int64_t lost the sign: gen_fuzz.py, 2026-11-21)
            return E("(-(Number)%s)" % self.paren(e.c), "Number")
        return E("(%s%s)" % (op, self.paren(e.c)), e.t, e.ct)

    def x_Postfix(self, n):
        return self.incdec(n.value, n.op, prefix=False, node=n)

    @staticmethod
    def has_writes(node):
        """does this expression write a variable (++, --, an assignment)? Calls are not counted."""
        found = []

        def walk(n):
            if found:
                return
            if isinstance(n, Node):
                if n.kind in ("Assign", "Postfix") or (n.kind == "Unary" and n.op in ("++", "--")):
                    found.append(n)
                    return
                if n.kind == "FunctionExpr":
                    return
                for v in n.__dict__.values():
                    walk(v)
            elif isinstance(n, (list, tuple)):
                for v in n:
                    walk(v)
        walk(node)
        return bool(found)

    @staticmethod
    def has_effects(node):
        """can evaluating this expression change something (a call, ++, an assignment, new)?"""
        found = []

        def walk(n):
            if found:
                return
            if isinstance(n, Node):
                if n.kind in ("Call", "New", "Assign", "Postfix") or (n.kind == "Unary" and n.op in ("++", "--", "delete")):
                    found.append(n)
                    return
                if n.kind in ("FunctionExpr",):
                    return
                for v in n.__dict__.values():
                    walk(v)
            elif isinstance(n, (list, tuple)):
                for v in n:
                    walk(v)
        walk(node)
        return bool(found)

    def stable_target(self, target):
        """-> (target node whose object/index are temporaries, [C assignments to do first])"""
        parts = []
        if target.kind == "Index":
            parts = [("object", target.object), ("index", target.index)]
        elif target.kind == "Member":
            parts = [("object", target.object)]
        if not any(self.has_effects(p) for _, p in parts):
            return target, []
        setup = []
        fields = dict(target.__dict__)
        for key, part in parts:
            e = self.expr(part)
            ct = e.ct or self.ctype(e.t)
            if ct in VALUE_STRUCTS:
                return target, []  # a struct value cannot be copied into a temporary and written back
            tmp = self.new_tmp(ct)
            name = "$" + tmp
            self.scopes[-1][name] = (e.t, tmp)
            setup.append("%s = %s" % (tmp, e.c))
            fields[key] = Node("Name", part.line, name=name)
        kind = fields.pop("kind")
        line = fields.pop("line")
        return Node(kind, line, **fields), setup

    def incdec(self, target, op, prefix, node):
        stable, setup = self.stable_target(target)
        if setup:
            inner = self.incdec(stable, op, prefix, node)
            return E("(%s, %s)" % (", ".join(setup), inner.c), inner.t, inner.ct)
        t = self.expr(target)
        if self.simple_lvalue(target, t):
            if (t.ct or self.ctype(t.t)) in NUM_CT:
                return E(("%s%s" if prefix else "%s%s") % ((op, t.c) if prefix else (t.c, op)), t.t, t.ct)
        # setter / dynamic target: x = x + 1
        one = Node("Num", node.line, text="1")
        assign = self.x_Assign(Node("Assign", node.line, op="+=" if op == "++" else "-=", target=target, value=one))
        if prefix:
            return assign
        # a postfix expression is the OLD value, as a number (SharedObject.decode: s.charAt(at[0]++))
        old = self.new_tmp("Number")
        return E("(%s = %s, %s, %s)" % (old, self.conv(t, "Number", "Number"), assign.c, old), "Number", "Number")

    def simple_lvalue(self, node, e):
        """is e.c something C can assign to?"""
        c = e.c
        return not c.endswith(")") or c.startswith("(*")

    def inst(self, v):
        """the operand of `is` / `as` as a pointer to an object with a class (as3rt.h any_to_inst), else NULL"""
        if (v.ct or self.ctype(v.t)) == "Any":
            return "any_to_inst(%s)" % v.c
        return self.conv(v, "*ptr", "void *")

    def x_TypeOp(self, n):
        v = self.expr(n.value)
        tn = n.type.name if n.type.kind == "Name" else None
        if tn is None and n.type.kind == "Member":
            tn = n.type.name
        if n.op in ("is", "instanceof"):
            if tn in ("int", "uint", "Number"):
                return E("any_is_%s(%s)" % ({"Number": "num"}.get(tn, tn), self.conv(v, "*", "Any")), "Boolean")
            if tn == "String":
                return E("any_is_str(%s)" % self.conv(v, "*", "Any"), "Boolean")
            if tn == "Boolean":
                return E("any_is_bool(%s)" % self.conv(v, "*", "Any"), "Boolean")
            if tn in ("Array", "XMLList"):  # an XMLList is a list of XML here (as3rt.h)
                return E("as3_is(%s, &As3List_class)" % self.inst(v), "Boolean")
            if tn == "Dictionary":
                return E("as3_is(%s, &As3Dict_class)" % self.inst(v), "Boolean")
            if tn == "XML":
                return E("as3_is(%s, &As3Xml_class)" % self.inst(v), "Boolean")
            if tn == "Function":
                return E("as3_is(%s, &As3Closure_class)" % self.inst(v), "Boolean")
            if tn == "Object":  # every value but null and undefined is an Object (strings and numbers too)
                return E("(!any_is_null(%s))" % self.conv(v, "*", "Any"), "Boolean")
            if tn == "Class":  # a class value (LoaderMax.contentDisplayClass is Class)
                return E("(%s.tag == ANY_T_CLASS)" % self.paren(self.conv(v, "*", "Any")), "Boolean")
            if tn in VALUE_STRUCTS:
                # ADAPTATION: Point/Rectangle objects carry no class in C: any non-null object passes
                return E("(%s != NULL)" % self.conv(v, "*ptr", "void *"), "Boolean")
            if tn in self.w.classes and self.w.classes[tn].interface:
                return E("as3_is_%s(%s)" % (tn, self.inst(v)), "Boolean")
            if tn in self.w.classes:
                return E("as3_is(%s, &%s_class)" % (self.inst(v), tn), "Boolean")
            if n.type.kind == "Name" and tn not in self.w.classes and self.lookup_local(tn) is None and self.w.find(self.cls.name, tn) is None:
                return E(self.todo(n, "is %s" % tn), "Boolean")
            # the right side is a value (a Class in a variable): checked at run time
            return E("as3_is_value(%s, %s)" % (self.conv(v, "*", "Any"), self.conv(self.expr(n.type), "*", "Any")), "Boolean")
        # as
        if tn in self.w.classes and self.w.classes[tn].interface:
            return E("as3_as_%s(%s)" % (tn, self.inst(v)), tn, tn + " *")
        if tn in VALUE_STRUCTS or (tn in self.w.classes and self.w.classes[tn].engine and not self.w.classes[tn].builtin and (tn + "_class") not in self.w.cnames):
            return E("((%s *)%s)" % (tn, self.conv(v, "*ptr", "void *")), tn, tn + " *")  # no class object in C: a plain cast
        if tn in self.w.classes and not self.w.classes[tn].builtin:
            return E("AS3_AS(%s, %s)" % (self.inst(v), tn), tn, tn + " *")
        if tn in ("int", "uint", "Number", "String", "Boolean"):
            # AVM2: the value itself when it is of that type (3 as int, "a" as String), else null
            # (3.5 as int, "a" as Number, -1 as uint); typed already: itself
            if v.t == tn:
                return v
            return E("any_as_prim(%s, '%s')" % (self.conv(v, "*", "Any"), {"int": "i", "uint": "u", "Number": "n", "String": "s", "Boolean": "b"}[tn]), "*", "Any")
        if tn in PRIM_CT or tn in self.w.classes:
            return E(self.conv(v, tn), tn)
        if n.type.kind != "Name" or self.lookup_local(tn) is not None or self.w.find(self.cls.name, tn) is not None:
            # the right side is a value (a Class in a variable): checked at run time, null when not one
            return E("as3_as_value(%s, %s)" % (self.conv(v, "*", "Any"), self.conv(self.expr(n.type), "*", "Any")), "*", "Any")
        return E(self.todo(n, "as %s" % tn), "*", "Any")

    LITERALS = ("Num", "Str", "Undefined", "Null", "True", "False")

    def x_Binary(self, n):
        """AS3 evaluates a before b, C either first (f() + g(), FlxG.random() * 40 + FlxG.random()): when
        b has an effect, a goes into a temporary first (in a comma expression)"""
        # Only for a NUMBER a (2026-11-21, found by the generated tests gen_fuzz.py: Number(v5) / (x >> (v5 = 18))
        # read v5 after the assignment). Strings and untyped values keep the old way: the temporary broke
        # string chains and T_Date/T_DictKeys/T_Globals when it was on for everything (2026-11-20).
        if n.op == "in":
            e = self.ordered(n, ("a", "b"), self.x_Binary)
            if e is not None:
                return e
        if n.op in ("&&", "||", "??") or n.a.kind in self.LITERALS or not self.has_effects(n.b):
            return self.x_Binary_inner(n)
        a = self.expr(n.a)
        act = a.ct or self.ctype(a.t)
        if a.kind not in (None, "assign") or act not in NUM_CT or a.c == "NULL":
            return self.x_Binary_inner(n)
        tmp = self.new_tmp(act)
        key = (id(n.a), self.in_condition)
        old = self.memo.get(key)
        self.memo[key] = (n.a, E(tmp, a.t, a.ct))
        self.no_flatten.add(id(n.a))  # cat_parts must take the temporary, not a's parts again
        e = self.x_Binary_inner(n)
        # the same node may be used again elsewhere: `v += e` is `v = v + e` with ONE node v, and the
        # target must stay v, not the temporary (gen_fuzz.py, 2026-11-21)
        if old is not None:
            self.memo[key] = old
        else:
            self.memo.pop(key, None)
        if e.kind is not None:
            self.pre.append("%s = %s;" % (tmp, a.c))
            return e
        return E("(%s = %s, %s)" % (tmp, a.c, e.c), e.t, e.ct)

    def x_Binary_inner(self, n):
        op = n.op
        a, b = self.expr(n.a), self.expr(n.b)
        act, bct = a.ct or self.ctype(a.t), b.ct or self.ctype(b.t)
        if op in ("&&", "||"):
            if act == "bool" and bct == "bool":
                return E("(%s %s %s)" % (a.c, op, b.c), "Boolean")
            t, ct = self.common(a, b)
            if ct == "bool" or self.in_condition:
                return E("(%s %s %s)" % (self.as_bool(a), op, self.as_bool(b)), "Boolean")
            # value-returning && / ||
            tmp = self.new_tmp(ct)
            ca = self.conv(a, t, ct)
            test = self.conv(E(tmp, t, ct), "Boolean", "bool")
            if op == "||":
                return E("((%s = %s), %s ? %s : %s)" % (tmp, ca, test, tmp, self.conv(b, t, ct)), t, ct)
            return E("((%s = %s), %s ? %s : %s)" % (tmp, ca, test, self.conv(b, t, ct), tmp), t, ct)
        if op in ("==", "!=", "===", "!=="):
            neg = "!" if op.startswith("!") else ""
            strict = len(op) == 3
            num_like = NUM_CT + ("bool",)
            if (a.c == "NULL" and bct in num_like) or (b.c == "NULL" and act in num_like):
                # a number or a Boolean is never null (nor == null: null is only == undefined). `n == NULL`
                # did not compile for a Number (code scan KS-17)
                other = b if a.c == "NULL" else a
                return E("((void)%s, %s)" % (self.paren(other.c), "true" if neg else "false"), "Boolean")
            if (a.kind == "attr" and bct in num_like) or (b.kind == "attr" and act in num_like):
                # E4X: an attribute (an XMLList in AS3) against a Boolean or a number compares as text, ToString of
                # both (ECMA-357 11.5.1): xml.@alive == true is "true" == "true". As a String it was a number
                # comparison, NaN == 1 (Anodyne's KeyBlock, 2026-12-02, T_XmlEqualsBool). An XMLList is never === one
                s, other = (a, b) if a.kind == "attr" else (b, a)
                if strict:
                    return E("((void)%s, (void)%s, %s)" % (self.paren(a.c), self.paren(b.c), "true" if neg else "false"), "Boolean")
                return E("%sas3_streq(%s, %s)" % (neg, s.c, self.text(other)), "Boolean")
            if (act == "As3List *" and bct in num_like) or (bct == "As3List *" and act in num_like):
                # a typed Array against a number or Boolean: its text read as a number ([5] == 5, [] == 0: any_eq, as
                # when it is untyped); the pointer was compared. Never ===
                if strict:
                    return E("((void)%s, (void)%s, %s)" % (self.paren(a.c), self.paren(b.c), "true" if neg else "false"), "Boolean")
                return E("%sany_eq(%s, %s)" % (neg, self.conv(a, "*", "Any"), self.conv(b, "*", "Any")), "Boolean")
            if (act == "const char *" and bct in num_like) or (bct == "const char *" and act in num_like) or \
                    (act == "bool" and bct in NUM_CT) or (bct == "bool" and act in NUM_CT):
                if strict:
                    # different AS3 types are never === (a String may be null, a number never is)
                    return E("((void)%s, (void)%s, %s)" % (self.paren(a.c), self.paren(b.c), "true" if neg else "false"), "Boolean")
                # ==: both sides as numbers ("1.0" == 1, "" == 0, true == 1), not as strings. A null String
                # equals no number (null == 0 is false: null is only == undefined)
                if act == "const char *" or bct == "const char *":
                    s, other = (a, b) if act == "const char *" else (b, a)
                    return E("%sas3_str_eq_num(%s, %s)" % (neg, s.c, self.conv(other, "Number", "Number")), "Boolean")
                return E("(%s %s %s)" % (self.conv(a, "Number", "Number"), op[:2], self.conv(b, "Number", "Number")), "Boolean")
            if act == "const char *" or bct == "const char *":
                if a.c == "NULL" or b.c == "NULL":
                    return E("(%s %s %s)" % (a.c, op[:2], b.c), "Boolean")
                return E("%sas3_streq(%s, %s)" % (neg, self.text(a), self.text(b)), "Boolean")
            if act == "Any" or bct == "Any":
                if (a.c == "NULL" or b.c == "NULL") and not strict:
                    other = b if a.c == "NULL" else a
                    if other.kind == "method":  # a method (`init != null`): never null
                        return E("true" if neg else "false", "Boolean")
                    return E("%sany_is_null(%s)" % (neg, self.conv(other, "*", "Any")), "Boolean")
                return E("%s%s(%s, %s)" % (neg, "any_strict_eq" if strict else "any_eq", self.conv(a, "*", "Any"), self.conv(b, "*", "Any")), "Boolean")
            if (a.t in ("XML", "XMLList") or b.t in ("XML", "XMLList")) and a.c != "NULL" and b.c != "NULL" and (a.t != b.t or not strict):
                # E4X: XML against a String, a number... compares its text (npc_list.(ID == 3)); XML against XML and
                # XMLList against XMLList by content (any_eq, ECMA-357 11.5.1), not as the same object: x.p == y.p
                # was false for two <p>5</p> (2026-12-02, T_XmlEqualsE4X). === stays identity
                return E("%s%s(%s, %s)" % (neg, "any_strict_eq" if strict else "any_eq", self.conv(a, "*", "Any"), self.conv(b, "*", "Any")), "Boolean")
            if (act.startswith("As3") and "Callback" in act) or (bct.startswith("As3") and "Callback" in bct):
                cb = a if "Callback" in act else b
                return E("(%s.fn %s NULL)" % (self.paren(cb.c), op[:2]), "Boolean")
            if act.startswith("As3Array") or bct.startswith("As3Array"):
                return E("true" if neg else "false", "Boolean")  # an engine array is never null
            if act in VALUE_STRUCTS or bct in VALUE_STRUCTS:
                pa = self.conv(a, "*ptr", "void *") if act not in VALUE_STRUCTS else "(void *)&" + a.c
                pb = self.conv(b, "*ptr", "void *") if bct not in VALUE_STRUCTS else "(void *)&" + b.c
                return E("(%s %s %s)" % (pa, op[:2], pb), "Boolean")
            if self.is_ptr(act) and self.is_ptr(bct) and act != bct and a.c != "NULL" and b.c != "NULL":
                return E("((void *)%s %s (void *)%s)" % (a.c, op[:2], b.c), "Boolean")
            if self.mixed_sign(act, bct):  # uint == int compares the values: 4294967295 != -1
                return E("((int64_t)%s %s (int64_t)%s)" % (self.paren(a.c), op[:2], self.paren(b.c)), "Boolean")
            return E("(%s %s %s)" % (a.c, op[:2], b.c), "Boolean")
        if op == "+" and (act == "const char *" or bct == "const char *" or act == "Any" or bct == "Any"):
            if act == "Any" or bct == "Any":
                if act != "const char *" and bct != "const char *":
                    # an untyped value + anything: number addition or string concatenation, decided by the
                    # value at run time (v + 1 is 2 for 1 and "11" for "1")
                    return E("any_add(%s, %s)" % (self.conv(a, "*", "Any"), self.conv(b, "*", "Any")), "*", "Any")
            parts = self.cat_parts(n)
            return E("AS3_CAT(%s)" % ", ".join(parts), "String")
        if op == "in":
            return E("dyn_has_in(AS3_SCOPE_PUBLIC, %s, %s)" % (self.conv(b, "*", "Any"), self.conv(a, "*", "Any")), "Boolean")
        if op in ("<", ">", "<=", ">="):
            if act == "const char *" and bct == "const char *":
                # as3_str_compare: by characters when both are strings, else as numbers (null -> 0; a NaN
                # makes every comparison false). strcmp crashed on a null String.
                return E("(as3_str_compare(%s, %s) %s 0)" % (a.c, b.c, op), "Boolean")
            na, nb = self.num(a, b), self.num(b, a)
            if self.mixed_sign(act, bct):
                na, nb = "(int64_t)%s" % self.paren(na), "(int64_t)%s" % self.paren(nb)
            return E("(%s %s %s)" % (na, op, nb), "Boolean")
        if op in ("<<", ">>", ">>>", "&", "|", "^"):
            ia, ib = self.conv(a, "int", "int32_t"), self.conv(b, "int", "int32_t")
            if op == ">>>":
                return E("AS3_SHR(%s, %s)" % (ia, ib), "uint")
            if op == ">>":
                return E("AS3_SAR(%s, %s)" % (ia, ib), "int")
            if op == "<<":
                return E("((int32_t)((uint32_t)%s << (%s & 31)))" % (self.paren(ia), ib), "int")
            # & | ^ give an int whatever the operands (AVM2 bitand / bitor / bitxor): uint(0xFFFFFFFF) & 1 is
            # int, -1 & a uint is negative. A uint result made 13 > (-7 | x) false (gen_fuzz.py, 2026-11-21).
            return E("(%s %s %s)" % (ia, op, ib), "int")
        # arithmetic
        na, nb = self.num(a, b), self.num(b, a)
        if op == "%":
            # always a Number: x % 0 is NaN, also for ints (as3_imod gave 0: gen_fuzz.py, 2026-11-21)
            return E("as3_mod(%s, %s)" % (na, nb), "Number")
        if op == "/":
            # parentheses, minus signs and (Number) casts around a 0: `1 / (-0.0)`, `1 / -(0)` (T_NegZero)
            if re.fullmatch(r"0+(\.0*)?|0[xX]0+", re.sub(r"\(Number\)|[\s()-]", "", nb)):
                # a constant 0: C compilers refuse to divide by it at compile time (AS3: Infinity / NaN)
                return E("as3_div(%s, %s)" % (na, nb), "Number")
            return E("((Number)%s / %s)" % (self.paren(na), self.paren(nb)), "Number")
        # AS3 computes int / uint arithmetic as Number and cuts only on a store into int / uint
        # (int.MAX + 1 == 2147483648, uint(0) - 1 == -1). + and -: exact in int64_t, the same value as
        # the double. *: the double product is rounded above 2^53, so int64_t only when one side is a
        # constant of at most 2^22 (|product| <= 2^53); otherwise a double, as AS3.
        act, bct = a.ct or self.ctype(a.t), b.ct or self.ctype(b.t)
        exact = ("int32_t", "uint32_t", "int64_t")
        if act in exact and bct in exact and op in ("+", "-", "*"):
            if op in ("+", "-"):  # every int64_t value here is below 2^54: sums of them cannot overflow
                return E("((int64_t)%s %s %s)" % (self.paren(na), op, self.paren(nb)), "Number", "int64_t")
            # *: a double, as AS3 (0 * -5 is -0; an int64_t product lost the sign)
            return E("((Number)%s %s %s)" % (self.paren(na), op, self.paren(nb)), "Number")
        return E("(%s %s %s)" % (na, op, nb), "Number")

    @staticmethod
    def mixed_sign(act, bct):
        """one side uint32_t, the other a signed integer: C would turn the signed one into unsigned
        (uint(4294967295) > -1 was false); AS3 compares the values"""
        signed = ("int32_t", "int", "int16_t", "int64_t")
        return (act == "uint32_t" and bct in signed) or (bct == "uint32_t" and act in signed)

    @staticmethod
    def small_const(c):
        """a C integer constant of at most 2^22 (an int / uint * it is exact in int64_t and in a double)"""
        m = re.match(r"^\(?(-?)(\d+)u?\)?$", c.strip())
        return m is not None and int(m.group(2)) <= (1 << 22)

    def num(self, e, other=None):
        ct = e.ct or self.ctype(e.t)
        if ct in NUM_CT:
            return e.c
        if e.c == "NULL":
            return "0"
        return self.conv(e, "Number", "Number")

    def cat_parts(self, n):
        """flatten a + b + c of strings"""
        if n.kind == "Binary" and n.op == "+":
            a, b = self.expr(n.a), self.expr(n.b)
            act, bct = a.ct or self.ctype(a.t), b.ct or self.ctype(b.t)
            if act == "const char *" or bct == "const char *":
                chain = n.a.kind == "Binary" and n.a.op == "+" and act == "const char *" and id(n.a) not in self.no_flatten
                left = self.cat_parts(n.a) if chain else [self.text(a)]
                right = self.text(b)
                # AVM2's add concatenates only when an operand IS a string at run time; a null String with
                # a number is a number addition (null -> 0): Flixel's arrayToCSV starts with
                # `var csv:String; csv += index`, which is "41", not "null41" (that dropped the first tile
                # of every Anodyne room: a black 16x16 square in the top left corner)
                if not chain and act == "const char *" and bct in NUM_CT and not left[0].startswith('"'):
                    left = ["as3_str_or_empty(%s)" % left[0]]
                if bct == "const char *" and act in NUM_CT and not right.startswith('"'):
                    right = "as3_str_or_empty(%s)" % right
                # ... and with an UNTYPED operand it depends on what that holds at run time: as3rt.c decides
                # (Flixel 1.x's arrayToCSV: `csv += Data[0]`, Data an Array: Robot Wants Kitty's title lost
                # its first tile, T_StrNullAny)
                if not chain and act == "const char *" and bct == "Any" and not left[0].startswith('"'):
                    return ["as3_str_add_any(%s, %s)" % (left[0], b.c)]
                # a Boolean the same: null + true is 1 (code scan KS-15: `var s:String; s += true` was "nulltrue")
                if not chain and act == "const char *" and bct == "bool" and not left[0].startswith('"'):
                    return ["as3_str_add_any(%s, any_bool(%s))" % (left[0], b.c)]
                if bct == "const char *" and act == "bool" and not right.startswith('"'):
                    return ["as3_any_add_str(any_bool(%s), %s)" % (a.c, right)]
                if bct == "const char *" and act == "Any" and not right.startswith('"'):
                    return ["as3_any_add_str(%s, %s)" % (a.c, right)]
                return left + [right]
        return [self.text(self.expr(n))]

    def new_tmp(self, ct):
        self.tmp += 1
        name = "_t%d" % self.tmp
        self.hoisted.append("%s %s;" % (ct, name) if not ct.endswith("*") else "%s%s;" % (ct, name))
        return name

    # ---- member / index
    def x_Member(self, n):
        if n.object.kind == "Super":
            m = self.w.find(self.cls.extends, n.name)
            if m is None:
                return E(self.todo(n, "super.%s" % n.name), "*", "Any")
            e = self.member_of(E("self", m.owner.name, self.cls.name + " *"), m, n)
            e.kind = "super_method" if m.kind == "method" else e.kind
            return e
        if n.object.kind == "Name" and n.object.name == "String" and n.name == "fromCharCode" and self.lookup_local("String") is None:
            return E("as3_fromCharCode_value()", "Function", "Any")
        obj = self.expr(n.object)
        name = n.name
        if self.array_member(obj.t, name):
            obj = self.listify(obj)
        if obj.kind == "class":
            cname = obj.t
            m = self.w.find_static(cname, name) or self.w.find(cname, name + "=")
            if name == "length" and (m is None or not m.static):
                # a Class object's `length`: its constructor's parameters (AVM2); 1 for the built-in
                # classes (String.length, Array.length). String_length did not link (code scan KS-27)
                ci = self.w.classes.get(cname)
                if ci is None or ci.builtin or ci.engine:
                    return E("1", "int", "int32_t")
                ctor = ci.members.get("$ctor")
                count = len([p for p in (ctor.params or []) if not (len(p) > 3 and p[3])]) if ctor is not None else 0
                return E(str(count), "int", "int32_t")
            if m is None:
                # AVM2: a class object is a dynamic object with a prototype (Math.NaN = ...,
                # Array.prototype): by name at run time (as3rt.c class_extra)
                return E("dyn_get_in(%s, %s, %s)" % (self.scope_c(), self.class_value(cname), cstr(name)), "*", "Any")
            if cname == "Math" and m.kind == "method":
                # Math.floor as a value (the calls themselves are inlined C): as3rt.c as3_math_fn
                return E("as3_math_fn(%s)" % cstr(name), "Function", "Any")
            return self.static_member(m, n)
        oct_ = obj.ct or self.ctype(obj.t)
        if oct_ == "As3Bytes *" and name == "bytesAvailable":
            return E("As3Bytes_get_bytesAvailable(%s)" % obj.c, "uint", "uint32_t")
        if oct_ == "const char *":
            if name == "length":
                # null.length: TypeError #1009 in Flash (translated mode; as3_strlen itself takes null as "")
                s = obj.c
                if not s.startswith('"'):
                    s = "AS3_NN(const char *, %s)" % s
                return E("as3_strlen(%s)" % s, "int")
        if oct_ == "As3List *":
            if obj.t == "XMLList" and name != "length" and self.w.find("XMLList", name) is None and not getattr(n, "is_callee", False):
                # E4X: list.child, the children of that name of every element (Snailiad's save:
                # PlayState.saveData.xml.vars.savex; it was looked up as a member of an Array)
                return E("XmlList_child(%s, %s)" % (obj.c, cstr(name)), "XMLList", "As3List *")
            if name == "length":
                # a null Array: TypeError #1009 (code scan KS-02/KS-14: l->length read through NULL)
                return E("%s->length" % self.null_checked(obj, "->"), "uint")
            if name == "fixed" and self.vector_elem(obj.t):
                return E("Vector_get_fixed(%s)" % obj.c, "Boolean", "bool")
        if oct_ in ("As3Array", "As3Array *") and name == "length":
            return E("%s%slength" % (self.paren(obj.c), "." if oct_ == "As3Array" else "->"), "uint")
        if oct_ in ("int32_t *", "const int32_t *") and name == "length":
            return E("%s_length" % obj.c, "uint")  # the engine keeps `frames` and `frames_length`
        if oct_ == "As3Xml *":
            # E4X: xml.child
            return E("Xml_child(%s, %s)" % (obj.c, cstr(name)), "XMLList")
        t = obj.t if obj.t in self.w.classes else (oct_[:-2] if oct_.endswith(" *") and oct_[:-2] in self.w.classes else oct_ if oct_ in self.w.classes else None)
        if t is not None and oct_ != "Any":
            m = self.w.find(t, name) or self.w.find(t, name + "=")
            if m is not None:
                return self.member_of(obj, m, n)
            if not self.w.classes[t].builtin or t in ("Object",):
                pass
        # untyped
        self.dyn_names.add(name)
        return E("dyn_get_in(%s, %s, %s)" % (self.scope_c(), self.conv(obj, "*", "Any"), cstr(name)), "*", "Any")

    def x_Attr(self, n):
        if n.object is None:
            if getattr(self, "e4x_item", None):
                key = cstr(n.name) if isinstance(n.name, str) else self.text(self.expr(n.name))
                return E("Xml_attr(%s, %s)" % (self.e4x_item, key), "String", kind="attr")
            return E(self.todo(n, "@attribute outside an E4X filter"), "String")
        obj = self.expr(n.object)
        key = cstr(n.name) if isinstance(n.name, str) else self.text(self.expr(n.name))
        # kind "attr": an E4X attribute (an XMLList in AS3) held as its text; == compares it as text (x_Binary_inner)
        return E("Xml_attr(%s, %s)" % (self.conv(obj, "XML"), key), "String", kind="attr")

    def x_Descend(self, n):
        obj = self.expr(n.object)
        return E("Xml_descendants(%s, %s)" % (self.conv(obj, "XML"), cstr(n.name)), "XMLList")

    def x_Filter(self, n):
        """xmlList.(condition): the nodes for which the condition is true. Inside the condition,
        @name and child names refer to the node being tested. Written as a loop before the
        statement (it must not be inside a loop condition: then the list would be stale)."""
        src = self.expr(n.object)
        sct = src.ct or self.ctype(src.t)
        if sct == "As3Xml *":
            src_c = "LIST(any_obj(%s))" % src.c
        else:
            src_c = self.conv(src, "XMLList", "As3List *")
        lst, i, item, out = self.new_tmp("As3List *"), self.new_tmp("uint32_t"), self.new_tmp("As3Xml *"), self.new_tmp("As3List *")
        saved_pre, saved_item = self.pre, getattr(self, "e4x_item", None)
        self.pre, self.e4x_item = [], item
        cond = self.as_bool(self.expr(n.cond))
        inner = self.pre
        self.pre, self.e4x_item = saved_pre, saved_item
        self.pre += ["%s = %s;" % (lst, src_c), "%s = List_new();" % out,
                     "for (%s = 0; %s != NULL && %s < %s->length; %s++) {" % (i, lst, i, lst, i),
                     "\t%s = (As3Xml *)any_to_obj(List_get(%s, (int32_t)%s));" % (item, lst, i)]
        self.pre += ["\t" + p for p in inner]
        self.pre += ["\tif (%s != NULL && %s)" % (item, cond), "\t\tList_push(%s, any_obj(%s));" % (out, item), "}"]
        return E(out, "XMLList", "As3List *")

    def note_computed_member(self, obj, idx):
        """`obj[name]` on an object of a known class: every field of that class (and of the
        classes it extends) must be in the reflection table, the name is only known at run time"""
        ict = idx.ct or self.ctype(idx.t)
        if ict in NUM_CT:
            return
        ci = self.w.classes.get(obj.t)
        while ci is not None and not ci.builtin:
            self.reflect_all.add(ci.name)
            ci = self.w.classes.get(ci.extends) if ci.extends else None

    def x_Index(self, n):
        e = self.ordered(n, ("object", "index"), self.x_Index)
        if e is not None:
            return e
        obj = self.listify(self.expr(n.object))
        idx = self.expr(n.index)
        oct_ = obj.ct or self.ctype(obj.t)
        if oct_ == "As3Bytes *" and (idx.ct or self.ctype(idx.t)) in NUM_CT:
            return E("As3Bytes_get(%s, %s)" % (obj.c, self.conv(idx, "int", "int32_t")), "int", "int32_t")
        ict = idx.ct or self.ctype(idx.t)
        self.note_computed_member(obj, idx)
        if oct_ == "As3List *":
            if ict in NUM_CT and obj.t == "XMLList":
                # an item of an XMLList is an XML node: typed, so its methods are called directly
                return E("((As3Xml *)any_to_obj(List_get(%s, %s)))" % (obj.c, self.conv(idx, "int", "int32_t")), "XML", "As3Xml *")
            if ict in NUM_CT:
                got = E("List_get(%s, %s)" % (obj.c, self.conv(idx, "int", "int32_t")), "*", "Any")
                et = self.vector_elem(obj.t)
                if et and (et in PRIM_CT or et in self.w.classes):
                    return E(self.conv(got, et), et)
                return got
            return E("dyn_index_in(%s, any_obj(%s), %s)" % (self.scope_c(), obj.c, self.conv(idx, "*", "Any")), "*", "Any")
        if oct_ in ("As3Array", "As3Array *"):
            return E("As3Array_get(%s%s, %s)" % ("&" if oct_ == "As3Array" else "", obj.c, self.conv(idx, "uint", "uint32_t")), "*ptr", "void *")
        if oct_ == "const char *":
            return E("as3_str_charAt(%s, %s)" % (obj.c, self.conv(idx, "int", "int32_t")), "String")
        if oct_ == "As3Dict *":
            return E("Dict_get(%s, %s)" % (obj.c, self.conv(idx, "*", "Any")), "*", "Any")
        return E("dyn_index_in(%s, %s, %s)" % (self.scope_c(), self.conv(obj, "*", "Any"), self.conv(idx, "*", "Any")), "*", "Any")

    # ---- assignment
    def site_caches(self, lines):
        """each dyn_get_in / dyn_set_in / dyn_callv_in of a function body -> dyn_get_site / dyn_set_site /
        dyn_callv_site with a `static As3DynSite` of its own (as3/as3rt.h). Returns (declarations, lines)."""
        decls = []

        def sub(m):
            name = "_ds%d" % (len(decls) + 1)
            decls.append("\tstatic As3DynSite %s;" % name)
            return "%s(&%s, " % (m.group(1).replace("_in", "_site"), name)
        out = [re.sub(r"\b(dyn_get_in|dyn_set_in|dyn_callv_in|List_seek_in)\(", sub, line) for line in lines]
        return decls, [self.bool_sites(line) for line in out]

    @staticmethod
    def closing(text, j):
        """the index behind the `)` that closes the `(` before text[j]; -1: none in the line"""
        depth, quote = 1, None
        while j < len(text):
            ch = text[j]
            if quote:
                if ch == "\\":
                    j += 1
                elif ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            else:
                depth += (ch == "(") - (ch == ")")
                if depth == 0:
                    return j + 1
            j += 1
        return -1

    def push_rect(self, line):
        """the statement `a.push(new Rectangle(x, y, w, h))`: the rectangle in the item, as for a[i] = (x_Assign). The
        older FlxTilemap makes _rects so (Level Up!: one for each of 46 000 tiles, five maps; 2026-12-04)"""
        m = re.match(r"(\t+)List_push\((.*), any_rect\(Rectangle_alloc\((.*)\)\)\);$", line)
        if m is None or "Rectangle_alloc(" in m.group(2) or self.closing(line, m.end(1) + len("List_push(")) != len(line) - 1:
            return line
        args = self.split_args(m.group(3))
        if len(args) != 4:
            return line
        return "%sList_pushNewRect(%s, %s);" % (m.group(1), m.group(2), ", ".join(args))

    def xml_lists(self, line):
        """`x.child(n)[i]`, `x.children().length()`, and an XMLList used as its one element: the list is made for one look
        at it, so the element or the number is asked for at once (as3rt.h Xml_childAt, Xml_childCount; T_XmlLists).
        Anodyne's patch_some_tree asks so for every object of a room, for each one of them (2026-12-04)"""
        k = 0
        while True:
            m = re.compile(r"Xml_(child|children)\(").search(line, k)
            if m is None:
                return line
            k = m.end()
            end = self.closing(line, k)
            if end < 0:
                return line
            args = line[k:end - 1] + (', "*"' if m.group(1) == "children" else "")
            before, after = line[:m.start()], line[end:]
            new = None
            head = "(int32_t)AS3_NN(As3List *, "
            if before.endswith(head) and after.startswith(")->length"):
                new = (before[:-len(head)], "Xml_childCount(%s)" % args, after[len(")->length"):])
            elif before.endswith("Xml_first(") and after.startswith(")"):
                new = (before[:-len("Xml_first(")], "Xml_childAt(%s, 0)" % args, after[1:])
            head = "((As3Xml *)any_to_obj(List_get("
            if new is None and before.endswith(head):
                i = re.match(r", (\w+)\)\)\)", after)
                if i is not None:
                    new = (before[:-len(head)], "Xml_childAt(%s, %s)" % (args, i.group(1)), after[i.end():])
            if new is None:  # the same, its operands in temporaries (ordered)
                a = re.search(r"\((_t\d+) = $", before)
                i = a and re.match(r", (_t\d+) = (\w+), \(\(As3Xml \*\)any_to_obj\(List_get\(%s, (_t\d+)\)\)\)\)" % a.group(1), after)
                if i and i.group(1) == i.group(3) and not re.search(r"\b%s\b\s*(=[^=]|\+\+|--)|(\+\+|--)\s*%s\b" % (i.group(2), i.group(2)), args):
                    new = (before[:a.start()], "Xml_childAt(%s, %s)" % (args, i.group(2)), after[i.end():])
            if new is not None:
                line = "".join(new)
                k = len(new[0]) + len("Xml_child")

    @staticmethod
    def bool_sites(line):
        """any_to_bool(dyn_get_site(...)) -> dyn_bool_site(...) (as3/as3rt.h), when the read is the whole argument"""
        head = "any_to_bool(dyn_get_site("
        k = line.find(head)
        while k >= 0:
            j, depth, quote = k + len(head), 1, None
            while j < len(line) and depth:
                ch = line[j]
                if quote:
                    if ch == "\\":
                        j += 1
                    elif ch == quote:
                        quote = None
                elif ch in "\"'":
                    quote = ch
                else:
                    depth += (ch == "(") - (ch == ")")
                j += 1
            if depth == 0 and line[j:j + 1] == ")":
                line = line[:k] + "dyn_bool_site(" + line[k + len(head):j] + line[j + 1:]
            k = line.find(head, k + 1)
        return line

    def ffdec_flag_ternary(self, n):
        """FFDec writes `frame = (this.list = flag) ? 0 : 2` (AVM2: getlocal flag; dup; setlocal; initproperty
        list; getlocal; iffalse ...) without the parentheses: `frame = this.list = flag ? 0 : 2`, which in AS3
        stores Boolean(0 or 2) in list. Fear Less!'s MenuBtn.Set (checked against the SWF's bytecode with
        kingdom-3ds tools/abc_dump.py): the tutorial switched itself off at the first start and the option
        buttons showed the wrong frames (2026-11-21). Read that shape as the bytecode means it: a Boolean
        target in the middle, a number target outside, two number literals."""
        v = n.value
        if self.cls is None or not getattr(self.cls.file, "decompiled", False):
            return None  # in a hand-written source the shape means what AS3 says (LSCAN-01)
        if n.op != "=" or v is None or v.kind != "Assign" or v.op != "=" or v.value is None or v.value.kind != "Cond":
            return None
        c = v.value
        if c.a.kind != "Num" or c.b.kind != "Num":
            return None
        inner, outer = self.expr(v.target), self.expr(n.target)
        if inner.t != "Boolean" or outer.t == "Boolean" or (outer.ct or self.ctype(outer.t)) not in NUM_CT:
            return None
        cond = Node("Assign", v.line, op="=", target=v.target, value=c.cond)
        return Node("Assign", n.line, op="=", target=n.target, value=Node("Cond", c.line, cond=cond, a=c.a, b=c.b))

    def x_Assign(self, n):
        fixed = self.ffdec_flag_ternary(n)
        if fixed is not None:
            n = fixed
        op = n.op
        target = n.target
        if op != "=":
            # a op= b  ->  a = a op b. The target is read and written: its object and index must be
            # computed once (arr[i++] += 5, next().x += 1), so those go into temporaries first.
            target, setup = self.stable_target(target)
            if setup:
                inner = self.x_Assign(Node("Assign", n.line, op=op, target=target, value=n.value))
                return E("(%s, %s)" % (", ".join(setup), inner.c), inner.t, inner.ct)
            binop = op[:-1]
            value = Node("Binary", n.line, op=binop, a=target, b=n.value)
            te = self.expr(target)
            tct = te.ct or self.ctype(te.t)
            if binop == "+" and target.kind == "Name" and tct == "const char *" and self.owned_string(target.name, te):
                parts = self.cat_parts(value)
                if len(parts) >= 2:
                    own = self.string_own(te.c)
                    return E("%s = AS3_CAT_OWN(&%s, %s)" % (te.c, own, ", ".join(parts)), te.t, tct, kind="assign")
            if self.simple_lvalue(target, te) and tct in NUM_CT and binop in ("+", "-", "*", "/"):
                v = self.expr(n.value)
                vct = v.ct or self.ctype(v.t)
                # int += int: the same low 32 bits as AS3's int(i + j) (the builds use -fwrapv).
                # Not *=: AS3 multiplies as a double, rounded above 2^53.
                # Number += String concatenates first ("1" + "2", then 12): not in place (code scan KS-12)
                if (tct == "Number" and (binop != "+" or vct in NUM_CT or vct == "bool")) or                         (tct == vct and binop in ("+", "-") and tct == "int32_t"):
                    return E("%s %s %s" % (te.c, op, self.num(v)), te.t, te.ct, kind="assign")
            return self.x_Assign(Node("Assign", n.line, op="=", target=target, value=value))
        newRect = target.kind == "Index" and n.value is not None and n.value.kind == "New" and \
            getattr(n.value, "type", None) is not None and n.value.type.kind == "Name" and \
            n.value.type.name == "Rectangle" and len(n.value.args) == 4 and n is getattr(self, "stmt_expr", None)
        if newRect:
            # `a[i] = new Rectangle(x, y, w, h)` as a statement: the object, the index and the four numbers
            # in source order (temporaries only when one has an effect), then the rectangle is made in the
            # slot (List_setNewRect below). Ordering the `new` itself as one operand put it into a temporary,
            # and the slot form was never seen: 242 249 Rectangles of 32 bytes in Snailiad's world map,
            # 7.7 MB made and 9 MB more live (audit, 2026-11-26).
            hold = Node("RectSet", n.line, object=target.object, index=target.index,
                        a0=n.value.args[0], a1=n.value.args[1], a2=n.value.args[2], a3=n.value.args[3])

            def rebuild(p):
                m = self.with_fields(n, target=self.with_fields(target, object=p.object, index=p.index),
                                     value=self.with_fields(n.value, args=[p.a0, p.a1, p.a2, p.a3]))
                self.stmt_expr = m  # still a statement
                return self.x_Assign(m)
            e = self.ordered(hold, ("object", "index", "a0", "a1", "a2", "a3"), rebuild)
            if e is not None:
                return e
        elif target.kind == "Index":
            parts = self.with_fields(target, value=n.value)
            e = self.ordered(parts, ("object", "index", "value"), lambda p: self.x_Assign(self.with_fields(
                n, target=self.with_fields(target, object=p.object, index=p.index), value=p.value)))
            if e is not None:
                return e
        v = self.expr(n.value)
        if target.kind == "Index":
            obj = self.listify(self.expr(target.object))
            idx = self.expr(target.index)
            if (obj.ct or self.ctype(obj.t)) == "As3Bytes *" and (idx.ct or self.ctype(idx.t)) in NUM_CT:
                return E("As3Bytes_set(%s, %s, %s)" % (obj.c, self.conv(idx, "int", "int32_t"), self.conv(v, "int", "int32_t")), "void", "void")
            oct_ = obj.ct or self.ctype(obj.t)
            ict = idx.ct or self.ctype(idx.t)
            self.note_computed_member(obj, idx)
            if oct_ == "As3List *" and ict in NUM_CT:
                et = self.vector_elem(obj.t)
                val = self.to_elem(v, et) if et else self.conv(v, "*", "Any")
                # `a[i] = new Rectangle(x, y, w, h)` as a statement: the rectangle may be kept in the item
                # itself (as3rt.h ANYBOX_T_RECT_IN; Flixel's FlxTilemap._rects: one Rectangle per tile)
                m = re.fullmatch(r"any_rect\(Rectangle_alloc\((.*)\)\)", val, re.S)
                if m and not et and n is getattr(self, "stmt_expr", None):
                    args = self.split_args(m.group(1))
                    if len(args) == 4:
                        return E("List_setNewRect(%s, %s, %s)" % (obj.c, self.conv(idx, "int", "int32_t"), ", ".join(args)), "void", "void")
                return E("List_set(%s, %s, %s)" % (obj.c, self.conv(idx, "int", "int32_t"), val), "*", "Any")
            if oct_ in ("As3Array", "As3Array *"):
                return E("As3Array_set(%s%s, %s, %s)" % ("&" if oct_ == "As3Array" else "", obj.c, self.conv(idx, "uint", "uint32_t"), self.conv(v, "*ptr", "void *")), "*ptr", "void *")
            if oct_ == "As3Dict *":
                return E("Dict_set(%s, %s, %s)" % (obj.c, self.conv(idx, "*", "Any"), self.conv(v, "*", "Any")), "*", "Any")
            return E("dyn_index_set_in(%s, %s, %s, %s)" % (self.scope_c(), self.conv(obj, "*", "Any"), self.conv(idx, "*", "Any"), self.conv(v, "*", "Any")), "*", "Any")
        if target.kind == "Member" and target.object.kind != "Super":
            sobj = self.expr(target.object)
            if (sobj.ct or self.ctype(sobj.t)) == "As3Xml *" and getattr(n, "op", "=") == "=":
                # E4X: xml.vars = list (Snailiad's PlayState.saveData.xml.vars = ...)
                return E("Xml_setChild(%s, %s, %s)" % (sobj.c, cstr(target.name), self.conv(v, "*", "Any")), "*", "Any")
            if (sobj.ct or self.ctype(sobj.t)) == "As3List *" and sobj.t == "XMLList" and getattr(n, "op", "=") == "=":
                # E4X: list.child = v sets it in the list's element (Snailiad's new game:
                # saveData.xml.vars.savex = start; it was a member write on an Array, lost, the player at 0, 0)
                return E("Xml_setChild(Xml_first(%s), %s, %s)" % (sobj.c, cstr(target.name), self.conv(v, "*", "Any")), "*", "Any")
            sci = self.w.classes.get(sobj.t)
            setter = "%s_set_%s" % (sobj.t, target.name)
            if sci is not None and sci.builtin and setter in self.w.cprotos and sobj.kind != "class":
                # a property of an engine struct with a C setter (Rectangle.left, ColorTransform.color)
                p = self.w.cprotos[setter]
                pct = p.params[-1][0] if p.params else "Number"
                m = self.w.find(sobj.t, target.name)
                return E("%s(%s, %s)" % (setter, sobj.c, self.conv(v, m.type if m else "*", pct)), "void", "void")
        if target.kind == "Member" and target.name == "fixed":
            fobj = self.expr(target.object)
            if (fobj.ct or self.ctype(fobj.t)) == "As3List *" and self.vector_elem(fobj.t):
                return E("Vector_set_fixed(%s, %s)" % (fobj.c, self.conv(v, "Boolean", "bool")), "void", "void")
        if target.kind == "Member" and target.name == "length":
            lobj = self.expr(target.object)
            if self.array_member(lobj.t, "length"):
                lobj = self.listify(lobj)
            if self.array_member(lobj.t, "length") and self.is_array_sub(lobj.t, "ByteArray"):
                lobj = self.listify(lobj)
            if (lobj.ct or self.ctype(lobj.t)) == "As3Bytes *":
                return E("As3Bytes_set_length(%s, %s)" % (lobj.c, self.conv(v, "uint", "uint32_t")), "void", "void")
            if (lobj.ct or self.ctype(lobj.t)) == "As3List *":
                # arr.length = n: the array grows (new slots undefined, a Vector's default) or shrinks
                et = self.vector_elem(lobj.t)
                fill = self.elem_default(et) if et else "ANY_UNDEF"
                return E("List_setLength(%s, %s, %s)" % (lobj.c, self.conv(v, "uint", "uint32_t"), fill), "uint", "uint32_t")
        if target.kind == "Attr":
            obj = self.expr(target.object)
            key = cstr(target.name) if isinstance(target.name, str) else self.text(self.expr(target.name))
            return E("Xml_setAttr(%s, %s, %s)" % (self.conv(obj, "XML"), key, self.text(v)), "String")
        setter = self.find_setter(target)
        if setter is not None:
            obj_c, m = setter
            owner = m.owner.name
            name = m.name.rstrip("=")
            p = self.w.cprotos.get("%s_set_%s" % (owner, name))
            pct = p.params[-1][0] if p and p.params else self.ctype(m.type)
            arg = self.conv(v, m.type, pct)
            if p is None and m.owner.engine and not m.static and self.w.cfield(owner, name) is not None:
                fct = self.w.cfield(owner, name)  # a setter in AS3, a plain field in C
                field = "%s->%s" % (self.paren(obj_c), name)
                return E(self.wb_assign(field, fct, self.conv(v, m.type, fct)), m.type, fct, kind="assign")
            owner = owner
            vv = E(arg, m.type, pct)
            if not m.static and self.is_virtual(m.owner.name, m.name) and (getattr(target, "object", None) is None or target.object.kind != "Super"):
                root = self.w.root_owner(m.owner.name, m.name)
                return E("V_%s(%s, %s)" % (self.gslots[(root.name, m.name)], obj_c, arg), "void", "void", kind="setter", val=vv)
            if m.static:
                guard = None if m.owner.engine else self.init_guard(m.owner)
                return E("%s%s_set_%s(%s)%s" % ("(%s, " % guard if guard else "", owner, name, arg, ")" if guard else ""),
                         "void", "void", kind="setter", val=vv)
            return E("%s_set_%s(%s, %s)" % (owner, name, obj_c, arg), "void", "void", kind="setter", val=vv)
        te = self.expr(target)
        if te.c.startswith("dyn_get_in("):
            inner = te.c[len("dyn_get_in("):-1]
            return E("dyn_set_in(%s, %s)" % (inner, self.conv(v, "*", "Any")), "*", "Any")
        if te.c.startswith("AS2C_TODO"):
            return E(te.c, "*", "Any")
        tct = te.ct or self.ctype(te.t)
        vct = v.ct or self.ctype(v.t)
        if tct in ("int32_t", "uint32_t") and (vct in ("Number", "int64_t") or (vct in ("int32_t", "uint32_t") and vct != tct))                 and n is not getattr(self, "stmt_expr", None):
            # An assignment used as a value: AS3 gives the value BEFORE the int/uint coercion of the target
            # (ASC: subtract, dup, convert_u, setlocal; the dup is tested). Fear Less!'s Gen.Determine picks
            # an obstacle with `if (0 >= (_loc7_ = _loc7_ - p))` on a uint: the coerced value wrapped to
            # 4 billion, never <= 0, and every obstacle was the fallback skull (2026-11-21).
            tmp = self.new_tmp("Number")
            return E("(%s = %s, %s = %s, %s)" % (tmp, self.num(v), te.c, self.conv(E(tmp, "Number", "Number"), te.t, tct), tmp),
                     "Number", "Number")
        return E(self.wb_assign(te.c, tct, self.conv(v, te.t, tct)), te.t, tct, kind="assign")

    @staticmethod
    def wb_assign(target_c, ct, value_c):
        """Stores into object and closure fields with the incremental write barrier.
        Probe builds also record the destination field for pointer and Any stores."""
        if "->" in target_c:
            if ct == "Any":
                return "AS3_STORE_WB_ANY(%s, %s)" % (target_c, value_c)
            if ct.endswith("*") and ct not in ("int32_t *", "uint32_t *", "Number *", "const int32_t *"):
                return "AS3_STORE_WB(%s, %s, %s)" % (ct, target_c, value_c)
        return "%s = %s" % (target_c, value_c)

    def find_setter(self, target):
        """-> (object C text, Member) when the target is a property with a setter"""
        w = self.w
        if target.kind == "Name":
            if self.lookup_local(target.name) is not None:
                return None
            m = w.find(self.cls.name, target.name + "=")
            f = w.find(self.cls.name, target.name)
            if m is not None and (f is None or f.kind != "field"):
                return ("(%s *)self" % m.owner.name, m)
            if f is not None and f.kind == "field" and f.owner.engine and not f.static and not f.owner.builtin:
                if w.cfield(f.owner.name, f.name) is None and ("%s_set_%s" % (f.owner.name, f.name)) in w.cprotos:
                    return ("(%s *)self" % f.owner.name, self.fake_setter(f))
            return None
        if target.kind == "Member":
            if target.object.kind == "Super":
                # super.v = x: the parent's setter itself (not the virtual one)
                m = w.find(self.cls.extends, target.name + "=") if self.cls.extends else None
                return ("(%s *)self" % m.owner.name, m) if m is not None and m.kind == "set" else None
            obj = self.expr(target.object)
            if obj.kind == "class":
                m = w.find_static(obj.t, target.name + "=")
                return ("", m) if m is not None and m.static else None
            oct_ = obj.ct or self.ctype(obj.t)
            t = obj.t if obj.t in w.classes else (oct_[:-2] if oct_.endswith(" *") else None)
            if t is None or t not in w.classes or oct_ == "Any":
                return None
            m = w.find(t, target.name + "=")
            f = w.find(t, target.name)
            if m is not None and (f is None or f.kind != "field"):
                return (self.conv(obj, m.owner.name), m)
            if f is not None and f.kind == "field" and f.owner.engine and not f.static and not f.owner.builtin:
                if w.cfield(f.owner.name, f.name) is None and ("%s_set_%s" % (f.owner.name, f.name)) in w.cprotos:
                    return (self.conv(obj, f.owner.name), self.fake_setter(f))
        return None

    @staticmethod
    def fake_setter(f):
        from model import Member
        return Member(f.owner, f.name + "=", "set", f.type)

    # ---- calls
    def in_order(self, nodes):
        """nodes that a rewritten call uses in another order (applyFilter -> filter.applyTo): when any has an
        effect, each is evaluated into a temporary now, left to right (in the call's ordered frame), and
        stands for it as a CText node"""
        if not self.seq_stack or not any(self.has_effects(x) for x in nodes):
            return list(nodes)
        out = []
        for x in nodes:
            if x.kind in ("Num", "Str", "Undefined", "Null", "True", "False", "This", "CText"):
                out.append(x)
                continue
            e = self.expr(x)
            ct = e.ct or self.ctype(e.t)
            tmp = self.new_tmp(ct)
            self.seq_stack[-1].append("%s = %s" % (tmp, e.c))
            out.append(Node("CText", x.line, c=tmp, t=e.t, ct=ct))
        return out

    def x_CText(self, n):
        return E(n.c, n.t, n.ct)

    @staticmethod
    def with_fields(n, **fields):
        """a copy of node n with these fields replaced"""
        import copy
        m = copy.copy(n)
        for k, v in fields.items():
            setattr(m, k, v)
        return m

    def ordered(self, n, names, fn):
        """AS3 evaluates the operands `names` of n left to right; C passes them in any order (MSVC and the
        3DS's GCC differ: audit LSCAN-05/09, 2026-11-25). When one of them has an effect, each goes into a
        temporary first, in source order, and fn gets n with those temporaries; else None (fn not needed)"""
        nodes = [getattr(n, k) for k in names]
        if sum(1 for x in nodes if x is not None and x.kind not in self.LITERALS) < 2 or \
                not any(x is not None and self.has_effects(x) for x in nodes):
            return None

        def go(n):
            got = self.in_order([x for x in nodes if x is not None])
            it = iter(got)
            return fn(self.with_fields(n, **{k: (next(it) if x is not None else None) for k, x in zip(names, nodes)}))
        return self.with_seq(go, n)

    def with_seq(self, fn, n):
        """fn(n) with a frame for the ordered call arguments (call_args): (t1 = a, t2 = b, call)"""
        self.seq_stack.append([])
        try:
            e = fn(n)
        finally:
            seq = self.seq_stack.pop()
        if not seq:
            return e
        if e is None or e.kind is not None:
            # a value that is not plain C text (a method reference, a setter...): before the statement
            self.pre += [x + ";" for x in seq]
            return e
        return E("(%s, %s)" % (", ".join(seq), e.c), e.t, e.ct)

    def x_New(self, n):
        return self.with_seq(self.x_New_inner, n)

    def x_New_inner(self, n):
        tn = n.type
        if tn.kind == "Name":
            name = tn.name
            loc = self.lookup_local(name)
            if loc is None and name in ("int", "uint", "Number", "String", "Boolean") and len(n.args) <= 1:
                # `new int(x)` is `int(x)` (a value, not an object, in AS3); `new int()` is 0
                if not n.args:
                    return E({"String": '""', "Boolean": "false"}.get(name, "0"), name)
                return self.expr(Node("Call", n.line, callee=tn, args=n.args))
            if loc is None:
                m = self.w.find(self.cls.name, name)
                if m is not None and m.kind == "field" and m.embed:
                    return self.new_embed(m, n)
                if m is None or m.kind != "field":
                    return self.new_class(name, n)
        elif tn.kind == "Member":
            obj = self.expr(tn.object)
            if obj.kind == "class":
                m = self.w.find(obj.t, tn.name)
                if m is not None and m.embed:
                    return self.new_embed(m, n)
        cls = self.expr(tn)
        return E("as3_newv(%s, %s)" % (self.conv(cls, "Class", "const void *"), self.argv(n.args)), "*", "Any")

    def argv(self, arg_nodes):
        """`count, array of Any` for the runtime's ...v functions"""
        if not arg_nodes:
            return "0, NULL"
        return "%d, (Any[]){%s}" % (len(arg_nodes), ", ".join(self.conv(self.expr(a), "*", "Any") for a in arg_nodes))

    def new_embed(self, m, n):
        mime = m.embed[1]
        ref = "%s_%s" % (m.owner.name, m.name)
        if mime and "octet" in mime:
            return E("Embed_bytes(%s)" % ref, "ByteArray")
        return E("Embed_object(%s)" % ref, "*", "Any")

    def new_class(self, name, n):
        w = self.w
        if name == "Array":
            if len(n.args) == 1:
                # new Array(3) has 3 empty places, new Array("text") has ONE item "text"
                a = self.expr(n.args[0])
                act = a.ct or self.ctype(a.t)
                if act in NUM_CT:
                    # -1 or 1.5 is RangeError #1005 (audit LSCAN-12): the Number, checked at run time
                    return E("List_newLength(%s)" % self.conv(a, "Number", "Number"), "Array")
                if act == "Any":
                    return E("List_new1(%s)" % a.c, "Array")  # decided at run time
                return self.x_Array(Node("Array", n.line, items=n.args))
            if not n.args:
                return E("List_new()", "Array")
            return self.x_Array(Node("Array", n.line, items=n.args))
        if name.startswith("Vector."):
            vt = name if name.startswith("Vector.<") else None
            if n.args and vt is not None:
                # new Vector.<T>(length, fixed): a Vector (As3List.vector: bounds, fixed length)
                fixed = self.conv(self.expr(n.args[1]), "Boolean", "bool") if len(n.args) > 1 else "false"
                return E("Vector_make(List_filled(%s, %s), %s)" % (self.conv(self.expr(n.args[0]), "int", "int32_t"),
                         self.elem_default(self.vector_elem(vt)), fixed), vt, "As3List *")
            if vt is not None:
                return E("Vector_make(List_new(), false)", vt, "As3List *")
            return E("List_new()", "Array", "As3List *")
        if name == "Object":
            return E("any_obj(Dict_new())", "Object", "Any")
        if name == "Dictionary":
            if n.args:
                # new Dictionary(weakKeys): the argument is evaluated, and weak keys are kept weakly (LSCAN-08)
                return E("Dict_newWeak(%s)" % self.conv(self.expr(n.args[0]), "Boolean", "bool"), "Dictionary")
            return E("Dict_new()", "Dictionary")
        if name == "XML":
            if not n.args:
                return E('Xml_parse("")', "XML")
            e = self.expr(n.args[0])
            if e.t == "String":
                return E("Xml_parse(%s)" % self.text(e), "XML")
            # an XML / XMLList argument is copied, not turned into its text (as3rt.c Xml_new, T_XmlNew)
            return E("Xml_new(%s)" % self.conv(e, "*", "Any"), "XML")
        if name == "String":
            return E(self.text(self.expr(n.args[0])) if n.args else '""', "String")
        ci = w.classes.get(name)
        if ci is None:
            if self.undefined_class_name(name):
                return E(self.undefined_name(n, name), "*", "Any")
            return E(self.todo(n, "new %s: unknown class" % name), "*", "Any")
        ctor = w.find(name, "$ctor") if "$ctor" in ci.members else None
        cname = "%s_alloc" % name if name in VALUE_STRUCTS else "%s_new" % (name if ci.builtin else name)
        if name in ("Matrix", "ColorTransform"):
            # new Matrix(a=1, b=0, c=0, d=1, tx=0, ty=0), new ColorTransform(1, 1, 1, 1, 0, 0, 0, 0): the
            # defaults of the Flash constructors (the C Matrix_new() takes no arguments)
            dflt = {"Matrix": ["1", "0", "0", "1", "0", "0"], "ColorTransform": ["1", "1", "1", "1", "0", "0", "0", "0"]}[name]
            vals = [self.conv(self.expr(x), "Number", "Number") for x in n.args[:len(dflt)]] + dflt[len(n.args):]
            return E("as3_copy((%s[]){{%s}}, sizeof(%s))" % (name, ", ".join(vals), name), name, name + " *")
        if name == "ByteArray":
            return E("As3Bytes_new()", "ByteArray")
        params = ctor.params if ctor is not None else []
        if name in VALUE_STRUCTS and cname not in w.cprotos and (name + "_new") in w.cprotos:
            args = self.call_args(n.args, params, w.cprotos.get(name + "_new"), False, n, name + "_new", engine=True)
            return E("as3_copy((%s[]){%s_new(%s)}, sizeof(%s))" % (name, name, ", ".join(args), name), name, name + " *")
        argc = self.ctor_reads_arguments(ci, ctor)
        args = self.call_args(n.args, params, w.cprotos.get(cname), False, n, cname, engine=ci.engine, order_all=argc)
        e = E("%s(%s)" % (cname, ", ".join(args)), name, self.ctype(name))
        return self.argc_set(e, len(n.args)) if argc else e

    def ctor_reads_arguments(self, ci, ctor):
        """a translated constructor that reads `arguments`: new and super() set as3_argc as a method call
        does, or arguments.length counted the defaults too (audit AUD-004, T_AuditInit)"""
        node = getattr(ctor, "node", None) if ctor is not None else None
        body = getattr(node, "body", None) if node is not None else None
        return not ci.builtin and not ci.engine and body is not None and self.uses_own(body, "Name", "arguments")

    def call_args(self, arg_nodes, params, proto, has_self, node, cname, engine=False, order_all=False):
        """C argument texts (without self). params: AS3 [(name, type, default, rest)] or None."""
        out = []
        cparams = None
        if proto is not None:
            cparams = proto.params[1:] if has_self else list(proto.params)
        elif engine:
            self.missing_c[cname] = self.missing_c.get(cname, 0) + 1
        ci = 0  # index into cparams
        nparams = len(params) if params is not None else len(arg_nodes)
        # AS3 evaluates the arguments from left to right, C in any order (MSVC and the 3DS's GCC differ):
        # when a later argument has an effect (`addKey(String.fromCharCode(i), i++)`, and calls:
        # `new FlxSprite(FlxG.random() * 40, FlxG.random() * 30)` put FlxCollisions' blocks elsewhere on
        # the 3DS than on the PC, 2026-11-20), the arguments up to it go into temporaries, in order (the
        # effectful one too, so that the arguments after it see what it did). The assignments ride in a
        # comma expression around the call (x_Call / x_New), so a call in a condition stays in place.
        last_write = max([j for j, a in enumerate(arg_nodes) if self.has_effects(a)], default=-1)
        if order_all and last_write >= 0:
            last_write = len(arg_nodes)  # as3_argc is set after the arguments (argc_set): all of them first

        def ordered(text, ct, j):
            if j > last_write or (j == len(arg_nodes) - 1 and not order_all) or                     arg_nodes[j].kind in ("Num", "Str", "Undefined", "Null", "True", "False"):
                return text
            tmp = self.new_tmp(ct)
            if self.seq_stack:
                self.seq_stack[-1].append("%s = %s" % (tmp, text))
            else:
                self.pre.append("%s = %s;" % (tmp, text))
            return tmp
        i = 0
        while i < max(nparams, len(arg_nodes)):
            p = params[i] if params is not None and i < len(params) else None
            if p is None and params is not None and not engine and proto is None:
                break  # more arguments than the AS3 function declares (decompiled code): AS3 would not compile it
            if p is not None and p[3]:  # ...rest
                rest = [self.conv(self.expr(a), "*", "Any") for a in arg_nodes[i:]]
                out.append("LIST(%s)" % ", ".join(rest) if rest else "List_new()")
                break
            if i < len(arg_nodes):
                e = self.expr(arg_nodes[i])
                anode = arg_nodes[i]
            elif p is not None and p[2] is not None:
                d = p[2]
                anode = d if isinstance(d, Node) else None
                e = self.default_expr(d, cname) if isinstance(d, Node) else self.default_text(d, p[1])
            elif p is not None and cparams is not None and ci < len(cparams):
                cct = cparams[ci][0]  # the AS3 call leaves it out (an AS3 default that the C function spells out)
                out.append("false" if cct == "bool" else "0" if cct in NUM_CT else "(%s){0}" % cct if cct in VALUE_STRUCTS else "NULL")
                ci += 1
                i += 1
                continue
            elif p is not None:
                e = E(self.todo(node, "missing argument %s of %s" % (p[0], cname)), p[1])
                anode = None
            else:
                break
            pt = p[1] if p is not None else "*"
            if cparams is not None and ci >= len(cparams) and (p is None or not p[3]):
                if i < len(arg_nodes):
                    self.missing_c[cname + " (AS3 passes more arguments than C takes)"] = self.missing_c.get(cname + " (AS3 passes more arguments than C takes)", 0) + 1
                break
            if cparams is not None and ci < len(cparams):
                cct = cparams[ci][0]
                # Array -> pointer + length
                if cct in ("const int32_t *", "int32_t *") and ci + 1 < len(cparams) and cparams[ci + 1][0] == "uint32_t" and (e.ct or self.ctype(e.t)) in ("As3List *", "Any", "void *"):
                    if anode is not None and anode.kind == "Array" and all(x.kind in ("Num", "Unary") for x in anode.items) and anode.items:
                        out.append("ARR(%s)" % ", ".join(self.expr(x).c for x in anode.items))
                    else:
                        out.append("LIST_INTS(%s)" % self.conv(e, "Array", "As3List *"))
                    ci += 2
                    i += 1
                    continue
                # Array -> a C array of uint / Number / Point, and its count when the next C parameter is one
                # (Kingdom: perlinNoise(..., [offset]) went to C as `(const Point *)LIST(...), 0`)
                if cct in self.w.C_ARRAYS and (e.ct or self.ctype(e.t)) in ("As3List *", "Any", "void *"):
                    elem = cct.replace("const ", "").replace("*", "").strip()
                    has_count = ci + 1 < len(cparams) and cparams[ci + 1][0] in ("uint32_t", "int32_t")
                    if anode is not None and anode.kind == "Array" and anode.items:
                        astype = {"int32_t": "int", "uint32_t": "uint", "Number": "Number", "Point": "Point"}[elem]
                        items = []
                        for x in anode.items:
                            xc = self.conv(self.expr(x), astype, elem + (" *" if elem == "Point" else ""))
                            items.append("*%s" % self.paren(xc) if elem == "Point" else xc)
                        out.append("((%s[]){%s})" % (cct.replace("*", "").strip(), ", ".join(items)))
                        count = str(len(anode.items))
                    else:
                        lc = self.conv(e, "Array", "As3List *")
                        if anode is not None and self.has_effects(anode):
                            tmp = self.new_tmp("As3List *")
                            self.pre.append("%s = %s;" % (tmp, lc))
                            lc = tmp
                        out.append("List_c_%s(%s)" % ({"int32_t": "ints", "uint32_t": "uints", "Number": "nums", "Point": "points"}[elem], lc))
                        count = "((%s) ? (%s)->length : 0)" % (lc, lc)
                    if has_count:
                        out.append(count)
                        ci += 1
                    ci += 1
                    i += 1
                    continue
                if cct in ("As3Callback0", "As3Callback2", "As3AnimCallback", "fnptr"):
                    out.append(self.callback(e, cct, anode if anode is not None else node))
                else:
                    out.append(self.conv(e, pt, cct) if i >= len(arg_nodes) else ordered(self.conv(e, pt, cct), cct, i))
                ci += 1
            else:
                if cparams is not None and i >= len(arg_nodes):
                    break  # the C function has fewer parameters than AS3 declares defaults for
                out.append(self.conv(e, pt) if i >= len(arg_nodes) else ordered(self.conv(e, pt), self.ctype(pt), i))
            i += 1
        if cparams is not None and ci < len(cparams) and len(out) < len(cparams):
            # the C function takes more than the AS3 declaration: neutral values, and a note in the report
            self.missing_c[cname + " (C has extra parameters)"] = self.missing_c.get(cname + " (C has extra parameters)", 0) + 1
            for cct, _ in cparams[len(out):]:
                out.append("false" if cct == "bool" else "0" if cct in NUM_CT else "(%s)AS3_NULL_FN" % cct if cct.startswith("As3") and "Callback" in cct else "NULL")
        return out

    def default_expr(self, d, cname):
        """a default argument that is an expression (`AutoTile:uint = OFF`): its names belong to
        the class that declares the function, not to the class that calls it"""
        owner = None
        for name in self.w.classes:
            if cname.startswith(name + "_") and (owner is None or len(name) > len(owner.name)):
                owner = self.w.classes[name]
        if owner is None or owner is self.cls:
            return self.expr(d)
        saved = (self.cls, self.scopes, self.fn_static)
        self.cls, self.scopes, self.fn_static = owner, [{}], True
        try:
            return self.expr(d)
        finally:
            self.cls, self.scopes, self.fn_static = saved

    def default_text(self, d, t):
        if d in ("null",):
            return E("NULL", "null", "void *")
        if d in ("true", "false"):
            return E(d, "Boolean")
        if d.startswith("'") or d.startswith('"'):
            return E(cstr(d[1:-1]), "String")
        return E(d, t if t in NUMERIC else "Number")

    def callback_fits(self, node, cct):
        """can this method be called by the engine as `fn(self, ...)` of callback type cct?"""
        m = self.resolve_method(node) if node is not None and node.kind in ("Name", "Member") else None
        if m is None or m.static or m.kind != "method":
            return False
        cts = [self.ctype(p[1]) for p in m.params]
        if any(p[3] for p in m.params):
            return False
        ret = self.ctype(m.type)
        if cct == "As3Callback0":
            return not cts and ret == "void"
        if cct == "As3Callback2":
            return len(cts) == 2 and all(ct.endswith(" *") and ct != "const char *" for ct in cts) and ret in ("bool", "void")
        if cct == "As3AnimCallback":
            return cts == ["const char *", "uint32_t", "uint32_t"] and ret == "void"
        return False

    def callback(self, e, cct, node):
        if e.c == "NULL":
            return "(%s)AS3_NULL_FN" % cct if cct != "fnptr" else "NULL"
        if e.kind == "method" and cct != "fnptr" and not self.callback_fits(node, cct):
            # a static function or other parameter types: through a closure and a trampoline (as3rt.h)
            return "any_to_%s(%s)" % (cct[3:].lower(), self.conv(e, "*", "Any"))
        if e.kind == "method":
            obj, fn = e.c.split(", (void *)")
            if cct == "fnptr":
                return "(void *)%s" % fn
            sig = {"As3Callback0": "void (*)(void *)", "As3Callback2": "bool (*)(void *, FlxObject *, FlxObject *)",
                   "As3AnimCallback": "void (*)(void *, const char *, uint32_t, uint32_t)"}[cct]
            return "(%s)AS3_FN(%s, (%s)%s)" % (cct, obj, sig, fn)
        if cct == "fnptr" and node is not None and node.kind == "Name" and node.name in self.w.classes \
                and not self.w.classes[node.name].engine and not self.lookup_local(node.name):
            # a class where C takes its constructor (FlxGame(w, h, InitialState): FlxState *(*)(void))
            return "(void *)%s_new" % node.name
        if cct == "fnptr":
            return self.todo(node, "function value where C wants a function pointer")
        return "any_to_%s(%s)" % (cct[3:].lower(), self.conv(e, "*", "Any"))

    GLOBAL_FUNCS = {"trace", "int", "uint", "Number", "String", "Boolean", "parseInt", "parseFloat", "isNaN", "getTimer", "Array",
                    "XML", "isFinite", "getQualifiedClassName", "getQualifiedSuperclassName", "getDefinitionByName", "describeType",
                    "§§push", "§§pop", "§§newclass"}

    def has_dyn_slot(self, ci):
        """the class or one of its translated parents is declared `dynamic`: its objects have the _dyn
        dictionary (AS3: only a class declared dynamic takes new properties; the slot is inherited)"""
        seen = set()
        while ci is not None and ci.name not in seen and not ci.engine:
            seen.add(ci.name)
            if ci.node is not None and "dynamic" in (getattr(ci.node, "mods", None) or ()):
                return True
            ci = self.w.classes.get(ci.extends) if ci.extends else None
        return False

    def is_array_sub(self, t, base="Array"):
        """a class of the program that extends Array (Flixel 1.x FlxArray) or ByteArray (a SWF's binary
        asset, ByteArrayAsset): its objects are As3Lists / As3Bytes"""
        seen = set()
        while t and t in self.w.classes and t not in seen:
            seen.add(t)
            ci = self.w.classes[t]
            if ci.builtin:
                return False
            if ci.extends == base:
                return True
            t = ci.extends
        return False

    def listify(self, e):
        """an object of an Array / ByteArray subclass used as one (index, length, push, readInt...)"""
        if e.t and self.is_array_sub(e.t):
            return E("((As3List *)%s)" % self.paren(e.c), "Array", "As3List *")
        if e.t and self.is_array_sub(e.t, "ByteArray"):
            return E("((As3Bytes *)%s)" % self.paren(e.c), "ByteArray", "As3Bytes *")
        return e

    def array_member(self, t, name):
        """does `name` on an object of class t mean the Array's own member (not one the class declares)?"""
        if not (self.is_array_sub(t) or self.is_array_sub(t, "ByteArray")):
            return False
        m = self.w.find(t, name) or self.w.find(t, name + "=")
        return m is None or m.owner.builtin

    def is_lib_subclass(self, t, base):
        """t is base or a translated class below it (not an engine struct)"""
        seen = set()
        while t and t in self.w.classes and t not in seen:
            seen.add(t)
            ci = self.w.classes[t]
            if ci.engine or ci.builtin:
                return False
            if t == base:
                return True
            t = ci.extends
        return False

    def is_display(self, t):
        """a class of the AS3 library's display list (DisplayObject and below), not an engine struct"""
        seen = set()
        while t and t in self.w.classes and t not in seen:
            seen.add(t)
            ci = self.w.classes[t]
            if ci.engine:
                return False
            if t == "DisplayObject":
                return True
            t = ci.extends
        return False

    def draw_display(self, n):
        """bitmapData.draw(displayObject, matrix, colorTransform, ...) -> displayObject.drawOnto(bitmapData,
        hasMatrix, matrix, hasColorTransform, colorTransform): the library draws its display objects
        (TextField, Sprite...); the engine's BitmapData_draw takes only a BitmapData"""
        line = n.line
        # the bitmap, then the arguments, in AS3's order (the rewrite made the source the receiver and C
        # evaluated it first: audit GFX-04, 2026-11-25)
        parts = self.in_order([n.callee.object] + list(n.args))
        target, args = parts[0], parts[1:]
        def given(i):
            return i < len(args) and args[i].kind not in ("Null", "Undefined")
        def dflt(cls):
            return Node("New", line, type=Node("Name", line, name=cls), args=[])
        new_args = [target,
                    Node("True" if given(1) else "False", line), args[1] if given(1) else dflt("Matrix"),
                    Node("True" if given(2) else "False", line), args[2] if given(2) else dflt("ColorTransform")]
        # blendMode, clipRect, smoothing: passed on (they were dropped, and not evaluated: GFX-03)
        for i in (3, 4, 5):
            if i < len(args):
                new_args.append(args[i])
        call = Node("Call", line, callee=Node("Member", line, object=args[0], name="drawOnto"), args=new_args)
        return self.x_Call(call)

    def x_Call(self, n):
        return self.with_seq(self.x_Call_inner, n)

    def x_Call_inner(self, n):
        callee = n.callee
        w = self.w
        if getattr(n, "numbers", False):  # split_numbers
            return E("as3_split_nums(%s, %s, %s)" % (self.conv(self.expr(callee.object), "*", "Any"), cstr(n.args[0].value), self.scope_c()), "Array")
        if callee.kind == "Member":
            callee.is_callee = True  # list.appendChild(x) is a method of the list, not its children (x_Member)
        if callee.kind == "Member" and callee.name in self.REGEXP_STRING_METHODS and n.args and self.lib_regexp() \
                and self.expr(n.args[0]).t == "RegExp" and self.expr(callee.object).t in ("String", "*"):
            return self.regexp_string_call(n)
        if callee.kind == "Member" and callee.name == "applyFilter" and len(n.args) == 4 and self.expr(callee.object).t == "BitmapData" \
                and self.is_lib_subclass(self.expr(n.args[3]).t, "BitmapFilter"):
            # a filter of the AS3 library (BlurFilter, GlowFilter...): filter.applyTo(bitmapData, source, rect, point).
            # The filter moves to the front: the bitmap, source, rect, point and filter are evaluated first, in
            # AS3's order, when any of them has an effect (2026-11-22)
            parts = self.in_order([callee.object] + list(n.args[:4]))
            return self.x_Call(Node("Call", n.line, callee=Node("Member", n.line, object=parts[4], name="applyTo"),
                                    args=parts[:4]))
        if callee.kind == "Member" and callee.name == "copyPixels" and len(n.args) > 3 and not getattr(n, "mapped", False) \
                and self.expr(callee.object).t == "BitmapData":
            # Flash: copyPixels(source, sourceRect, destPoint, alphaBitmapData, alphaPoint, mergeAlpha); the engine's
            # BitmapData_copyPixels has no alpha bitmap (mergeAlpha is its 4th argument): with an alpha bitmap
            # that is not a literal null, BitmapData_copyPixelsMasked (flash.h). The mask was dropped before.
            merge = n.args[5] if len(n.args) >= 6 else Node("False", n.line)
            if n.args[3].kind != "Null":
                apt = n.args[4] if len(n.args) >= 5 and n.args[4].kind != "Null" else \
                    Node("New", n.line, type=Node("Name", n.line, name="Point"), args=[])
                masked = Node("Member", n.line, object=callee.object, name="copyPixelsMasked")
                return self.x_Call(Node("Call", n.line, callee=masked, args=list(n.args[:4]) + [apt, merge], mapped=True))
            if len(n.args) >= 5:
                # the call without the alpha bitmap does not need alphaPoint, but AS3 still evaluates it, left to
                # right with the others (audit AUD-005, T_AuditOrder)
                parts = self.in_order([callee.object] + list(n.args[:5]) + [merge])
                callee = Node("Member", callee.line, object=parts[0], name=callee.name)
                return self.x_Call(Node("Call", n.line, callee=callee, args=parts[1:4] + [parts[6]], mapped=True))
            return self.x_Call(Node("Call", n.line, callee=callee, args=list(n.args[:3]) + [merge], mapped=True))
        if callee.kind == "Member" and callee.name == "draw" and n.args and self.expr(callee.object).t == "BitmapData" \
                and self.is_display(self.expr(n.args[0]).t):
            return self.draw_display(n)
        # super(...)
        if callee.kind == "Super":
            parent = self.cls.extends
            if parent == "ByteArray" and w.classes[parent].builtin:
                return E("As3Bytes_init((As3Bytes *)self)", "void")
            if parent is None or parent not in w.classes or parent == "Object" or (w.classes[parent].builtin and parent == "Array"):
                return E("/* super() */ (void)0", "void")
            ctor = w.find(parent, "$ctor") if "$ctor" in w.classes[parent].members else None
            cname = "%s_ctor" % parent
            argc = self.ctor_reads_arguments(w.classes[parent], ctor)
            args = self.call_args(n.args, ctor.params if ctor else [], w.cprotos.get(cname), True, n, cname,
                                  engine=w.classes[parent].engine, order_all=argc)
            e = E("SUPER(%s(%s))" % (cname, ", ".join(["(%s *)self" % parent] + args)), "void")
            return self.argc_set(e, len(n.args)) if argc else e
        if callee.kind == "Name" and self.cls is not None and not self.fn_static and self.lookup_local(callee.name) is None \
                and self.array_member(self.cls.name, callee.name) and w.find("Array", callee.name) is not None:
            return self.x_Call(Node("Call", n.line, callee=Node("Member", n.line, object=Node("This", n.line), name=callee.name), args=n.args))
        if callee.kind == "Name" and getattr(self, "e4x_item", None) and callee.name in self.XML_M and self.lookup_local(callee.name) is None:
            # inside xmlList.(condition) the node tested is in front of every other scope: x.item.(text() == "5") calls
            # its method. It was an unknown function, the filter found nothing
            item = Node("CText", n.line, c=self.e4x_item, t="XML", ct="As3Xml *")
            return self.x_Call(Node("Call", n.line, callee=Node("Member", n.line, object=item, name=callee.name), args=n.args))
        if callee.kind == "Name":
            name = callee.name
            if self.lookup_local(name) is None and w.find(self.cls.name, name) is None:
                if name in self.GLOBAL_FUNCS or name in w.classes or name.startswith("Vector.<"):
                    return self.global_call(name, n)
                if name in ("hasOwnProperty", "propertyIsEnumerable") and self.cls is not None and not self.fn_static:
                    # Object's own methods called without `this.` (Anodyne's FlxSprite: hasOwnProperty("player"))
                    return self.x_Call(Node("Call", n.line, callee=Node("Member", n.line, object=Node("This", n.line), name=name),
                                            args=n.args))
        if callee.kind == "Member":
            r = self.builtin_method_call(callee, n)
            if r is not None:
                return r
        f = self.expr(callee)
        if f.kind in ("method", "super_method"):
            return self.method_call(callee, f, n)
        if f.c.startswith("dyn_get_in("):
            inner = f.c[len("dyn_get_in("):-1]
            return E("dyn_callv_in(%s, %s)" % (inner, self.argv(n.args)), "*", "Any")
        if f.c.startswith("dyn_index_in(") and callee.kind == "Index":
            return E("dyn_call_index_in(%s, %s)" % (f.c[len("dyn_index_in("):-1], self.argv(n.args)), "*", "Any")
        return E("any_callv(%s, %s)" % (self.conv(f, "*", "Any"), self.argv(n.args)), "*", "Any")

    def method_call(self, callee, f, n):
        w = self.w
        # the object expression itself may contain ", (void *)" (a callback argument in a `new`
        # expression, e.g. `new MenuBtn(..., any_fn(self, (void *)State_open)).hasState`): the
        # method reference is always the LAST part
        obj_c, fn = f.c.rsplit(", (void *)", 1)
        owner, _, mname = fn.partition("_")
        # owner names may contain underscores: find the member again
        m = self.resolve_method(callee)
        if m is None:
            return E(self.todo(n, "call of %s" % fn), "*", "Any")
        owner = m.owner.name
        cname = self.fn_cname(m.owner, m) if getattr(m, "static_twin", False) else "%s_%s" % (owner, m.name)
        proto = w.cprotos.get(cname)
        # AS3 evaluates the object before the arguments: when both have effects (`next().copyPixels(src(),
        # ...)`), the object goes into a temporary first, in the same ordered frame as the arguments
        # (call_args); in C it was evaluated last (2026-11-22)
        if callee.kind == "Member" and callee.object.kind != "Super" and not m.static and self.seq_stack \
                and self.has_effects(callee.object) and any(self.has_effects(a) for a in n.args):
            oe = self.expr(callee.object)
            if (oe.ct or self.ctype(oe.t)) not in VALUE_STRUCTS and (oe.ct is None or oe.ct.endswith("*")):
                tmp = self.new_tmp(oe.ct or self.ctype(oe.t))
                self.seq_stack[-1].append("%s = %s" % (tmp, obj_c))
                obj_c = tmp
        is_super = f.kind == "super_method"
        # a virtual call takes its arguments as the root method declares them (below): only once, the
        # arguments with effects ran twice when both lists were made (applyFilter -> filter.applyTo, 2026-11-22)
        virtual = not m.static and not is_super and self.is_virtual(owner, m.name)
        argc = self.argc_needed(m)
        if virtual:
            args = None
        else:
            args = self.call_args(n.args, m.params, proto, not m.static, n, cname, engine=m.owner.engine, order_all=argc)
        if argc:
            return self.argc_set(self.method_call_rest(callee, f, n, m, owner, cname, proto, obj_c, is_super, virtual, args),
                                 len(n.args))
        return self.method_call_rest(callee, f, n, m, owner, cname, proto, obj_c, is_super, virtual, args)

    def method_call_rest(self, callee, f, n, m, owner, cname, proto, obj_c, is_super, virtual, args):
        w = self.w
        if virtual:
            root = w.root_owner(owner, m.name)
            rm = root.members[m.name]
            rargs = self.call_args(n.args, rm.params, w.cprotos.get("%s_%s" % (root.name, m.name)), True, n, cname,
                                   engine=root.engine, order_all=self.argc_needed(m))
            return E("V_%s_%s(%s)" % (root.name, m.name, ", ".join([obj_c] + rargs)), rm.type, self.ctype(rm.type))
        rct = proto.ret if proto else self.ctype(m.type)
        if m.static:
            guard = self.init_guard(m.owner) if not m.owner.engine else None
            if guard:
                return E("(%s, %s(%s))" % (guard, cname, ", ".join(args)), m.type, rct)
            return E("%s(%s)" % (cname, ", ".join(args)), m.type, rct)
        selfarg ="(%s *)%s" % (m.owner.name, self.paren(obj_c))
        if callee.kind == "Member" and callee.object.kind != "Super":
            oe = self.expr(callee.object)
            if (oe.ct or self.ctype(oe.t)) in VALUE_STRUCTS:
                selfarg = self.conv(oe, m.owner.name, m.owner.name + " *")
            elif oe.ct is not None and not oe.ct.endswith("*") and oe.ct in w.ctypedefs and m.owner.builtin:
                selfarg = "&%s" % self.paren(oe.c)  # a struct field (Shape.graphics): its address
        if is_super:
            return E("SUPER(%s(%s))" % (cname, ", ".join([selfarg] + args)), m.type, rct)
        call ="%s(%s)" % (cname, ", ".join([selfarg] + args))
        return E(call, m.type, rct)

    def resolve_method(self, callee):
        w = self.w
        if callee.kind == "Name":
            return (w.find_static if self.fn_static else w.find)(self.cls.name, callee.name)
        if callee.kind == "Member":
            if callee.object.kind == "Super":
                return w.find(self.cls.extends, callee.name)
            obj = self.expr(callee.object)
            if obj.kind == "class" and obj.t in w.classes:
                return w.find_static(obj.t, callee.name)
            oct_ = obj.ct or self.ctype(obj.t)
            t = obj.t if obj.t in w.classes else (oct_[:-2] if oct_.endswith(" *") else oct_)
            return w.find(t, callee.name)
        return None

    def global_call(self, name, n):
        args = [self.expr(a) for a in n.args]
        if name == "getDefinitionByName" and args:
            # a class of the game or the engine by its name; ReferenceError when there is none
            return E("as3_getDefinitionByName(%s)" % self.text(args[0]), "Class", "const As3Class *")
        if name == "trace":
            if not args:
                return E("(void)0", "void")
            strs = self.in_order_texts(n.args, [self.text(x) for x in args], "const char *")
            text = strs[0] if len(args) == 1 else "AS3_CAT(%s)" % ", ".join(
                p for i, s in enumerate(strs) for p in ([s] if i == 0 else ['" "', s]))
            return E("(As3_traceOn ? as3_trace(%s) : (void)0)" % text, "void")
        if name == "int":
            return E(self.conv(args[0], "int", "int32_t"), "int")
        if name == "uint":
            return E(self.conv(args[0], "uint", "uint32_t"), "uint")
        if name == "Number":
            return E(self.conv(args[0], "Number", "Number"), "Number")
        if name == "String":
            # the conversion function: String(null) == "null", String(undefined) == "undefined"
            sct = args[0].ct or self.ctype(args[0].t)
            if sct in NUM_CT or sct == "bool":
                return E(self.text(args[0]), "String")
            if sct == "const char *":
                return E("as3_String(%s)" % args[0].c, "String")
            if (sct.endswith(" *") and sct[:-2] in ("Point", "Rectangle", "Matrix", "ColorTransform")) or \
                    (sct == "As3List *" and args[0].t == "XMLList"):
                # their own text (an XMLList's XML: as an untyped value it would be an Array's, "1,2")
                return E("as3_String(%s)" % self.text(args[0]), "String")
            return E("any_String(%s)" % self.conv(args[0], "*", "Any"), "String")
        if name == "Boolean":
            return E(self.as_bool(args[0]), "Boolean")
        if name == "parseInt":
            if len(args) > 1:  # the radix (as3.h parseIntRadix; it was dropped: T_ParseInt)
                return E("parseIntRadix(%s, %s)" % (self.text(args[0]), self.conv(args[1], "int", "int32_t")), "Number")
            return E("parseInt(%s)" % self.text(args[0]), "Number")
        if name == "parseFloat":
            return E("as3_str_num(%s)" % self.text(args[0]), "Number")
        if name == "isNaN":
            return E("isnan(%s)" % self.conv(args[0], "Number", "Number"), "Boolean")
        if name == "isFinite":
            return E("isfinite(%s)" % self.conv(args[0], "Number", "Number"), "Boolean")
        if name == "getTimer":
            return E("as3_getTimer()", "int")
        if name == "Array":
            return self.new_class("Array", n)
        if name == "XML":
            e = args[0]
            if e.t == "String":  # XML("<break />") reads the text; it was a cast of the characters' address (T_XmlIndex)
                return E("Xml_parse(%s)" % self.text(e), "XML")
            return E(self.conv(e, "XML"), "XML")
        if name == "describeType":
            # flash.utils.describeType(SomeClass): the list of its variables, from the reflection table
            if args[0].kind == "class":
                self.reflect_all.add(args[0].t)
            return E("as3_describeType(%s)" % self.conv(args[0], "*", "Any"), "XML")
        if name == "§§push":  # FFDec: the AVM2 operand stack across statements (as3rt.c as3_dstack_*)
            return E("as3_dstack_push(%s)" % self.conv(args[0], "*", "Any"), "void", "void")
        if name == "§§pop":
            return E("as3_dstack_pop()", "*", "Any")
        if name == "§§newclass":  # FFDec: a script defines its class: the class object
            return args[0]
        if name == "getQualifiedClassName":
            return E("any_className(%s)" % self.conv(args[0], "*", "Any"), "String")
        if name == "getQualifiedSuperclassName":
            return E("any_superclassName(%s)" % self.conv(args[0], "*", "Any"), "String")
        if name.startswith("Vector.<") and name.endswith(">") and len(n.args) == 1:
            # Vector.<T>(array): a new Vector of the items, each converted to T
            elem = name[len("Vector.<"):-1]
            if n.args[0].kind == "Array":
                return self.x_VectorLit(Node("VectorLit", n.line, type=elem, items=n.args[0].items))
            return E("List_toVector(%s, %s)" % (self.conv(args[0], "Array", "As3List *"), cstr(elem)), name, "As3List *")
        if name in self.w.classes:  # a cast: Player(x)
            ci = self.w.classes[name]
            if ci.builtin and name not in VALUE_STRUCTS:
                return E(self.conv(args[0], name), name)
            act = args[0].ct or self.ctype(args[0].t)
            known = args[0].t in self.w.classes and any(c.name == name for c in self.w.chain(args[0].t))
            if not known and not ci.engine and not ci.builtin and name not in VALUE_STRUCTS and (act == "Any" or act.endswith(" *")) \
                    and act not in ("const char *", "const void *"):
                if ci.interface:
                    t = self.new_tmp("void *")
                    v = self.conv(args[0], "*ptr", "void *")
                    return E("(%s = %s, %s == NULL || as3_is_%s(%s) ? (%s *)%s : (%s *)as3_cast_fail(any_obj(%s), %s))" %
                             (t, v, t, name, t, name, t, name, t, cstr(name)), name, name + " *")
                return E("((%s *)%s(%s, &%s_class))" % (name, "any_cast" if act == "Any" else "as3_cast",
                                                         args[0].c if act == "Any" else "(void *)" + self.paren(args[0].c), name), name, name + " *")
            return E("((%s *)%s)" % (name, self.conv(args[0], "*ptr", "void *")), name, name + " *")
        return E(self.todo(n, "global function %s" % name), "*", "Any")

    STRING_M = {"charAt", "charCodeAt", "indexOf", "lastIndexOf", "substr", "substring", "slice", "split", "toLowerCase", "toUpperCase",
                "replace", "toString", "concat", "search", "match"}
    LIST_M = {"push", "pop", "shift", "unshift", "indexOf", "join", "concat", "slice", "splice", "reverse", "sort", "sortOn", "toString", "lastIndexOf"}
    XML_M = {"name", "attribute", "child", "children", "elements", "appendChild", "toXMLString", "toString", "parent", "length", "attributes",
             "copy", "localName", "text", "hasOwnProperty", "childIndex", "setName"}

    def builtin_method_call(self, callee, n):
        """String / Array / XML / Math / Object methods; None = not one of them"""
        name = callee.name
        if callee.object.kind == "Super":
            return None
        if callee.object.kind == "Name" and callee.object.name == "Math" and self.lookup_local("Math") is None:
            args = [self.conv(self.expr(a), "Number", "Number") for a in n.args]
            fn = {"floor": "floor", "ceil": "ceil", "sin": "sin", "cos": "cos", "tan": "tan", "atan": "atan", "asin": "asin", "acos": "acos",
                  "exp": "exp", "log": "log"}.get(name, "Math_" + name)
            if name in ("max", "min") and len(args) < 2:
                # Math.max() is -Infinity, Math.min() Infinity; one argument: that number
                return E(args[0] if args else ("(-INFINITY)" if name == "max" else "INFINITY"), "Number")
            if name in ("max", "min") and len(args) > 2:
                c = args[0]
                for a in args[1:]:
                    c = "Math_%s(%s, %s)" % (name, c, a)
                return E(c, "Number")
            return E("%s(%s)" % (fn, ", ".join(args)), "Number")
        if callee.object.kind == "Name" and callee.object.name == "String" and name == "fromCharCode":
            if not n.args:
                return E('""', "String")
            parts = ["as3_fromCharCode(%s)" % self.conv(self.expr(a), "int", "int32_t") for a in n.args]
            return E(parts[0] if len(parts) == 1 else "AS3_CAT(%s)" % ", ".join(parts), "String")
        obj = self.expr(callee.object)
        if self.array_member(obj.t, name):
            obj = self.listify(obj)
        if obj.kind == "class":
            return None
        oct_ = obj.ct or self.ctype(obj.t)
        if name == "hasOwnProperty" and n.args:
            self.note_computed_member(obj, self.expr(n.args[0]))
            return E("dyn_has_in(AS3_SCOPE_PUBLIC, %s, %s)" % (self.conv(obj, "*", "Any"), self.conv(self.expr(n.args[0]), "*", "Any")), "Boolean")
        if oct_ in ("As3Array", "As3Array *") and name in ("indexOf", "push"):
            arr = "&" + self.paren(obj.c) if oct_ == "As3Array" else obj.c
            arg = self.conv(self.expr(n.args[0]), "*ptr", "void *")
            if name == "indexOf":
                return E("As3Array_indexOf(%s, %s)" % (arr, arg), "int")
            return E("(As3Array_push(%s, %s), (%s)->length)" % (arr, arg, arr), "uint")
        if oct_ == "const char *" and (name == "concat" or name in self.STRING_M) \
                and not obj.c.startswith('"'):
            # a method of a null String: TypeError #1009 in Flash (the as3_str_ functions take null as "")
            obj = E("AS3_NN(const char *, %s)" % obj.c, obj.t, obj.ct)
        if oct_ == "const char *" and name == "concat":
            parts = [obj.c] + [self.text(self.expr(a)) for a in n.args]
            return E("AS3_CAT(%s)" % ", ".join(parts), "String")
        if oct_ in ("As3Array", "As3Array *") and name in self.LIST_M:
            # any other Array method on an engine array (FlxGroup.members.splice...): through a list
            # view of it; List_fromArray writes every change back into the engine array
            arr = "&" + self.paren(obj.c) if oct_ == "As3Array" else obj.c
            view = E("List_fromArray(%s)" % arr, "Array", "As3List *")
            self.tmp += 1
            vname = "$view%d" % self.tmp  # unique: members.unshift(members.pop()) nests two of them
            fake = Node("Member", callee.line, object=Node("Name", callee.line, name=vname), name=name)
            scope = self.scopes[-1]
            scope[vname] = ("Array", view.c)
            try:
                return self.builtin_method_call(fake, n)
            finally:
                scope.pop(vname, None)
        if oct_ == "const char *" and name == "toXMLString":
            return obj  # xml.@name.toXMLString(): an attribute is already a String here
        if oct_ == "const char *" and name == "split" and not n.args:
            return E("as3_str_split1(%s)" % obj.c, "Array")  # the whole String (code scan KS-13)
        if oct_ == "const char *" and name in self.STRING_M:
            m = self.w.find("String", name)
            args = self.simple_args(n.args, m)
            return E("as3_str_%s(%s)" % (name, ", ".join([obj.c] + args)), m.type)
        if oct_ == "As3List *" and name in self.LIST_M:
            # a method of a null Array: TypeError #1009 in Flash (code scan KS-02: List_push read through NULL)
            obj = E(self.null_checked(obj, "->"), obj.t, obj.ct)
            if name in ("push", "unshift"):
                et = self.vector_elem(obj.t)
                items = [self.to_elem(self.expr(a), et) if et else self.conv(self.expr(a), "*", "Any") for a in n.args]
                if len(items) == 1:
                    return E("List_%s(%s, %s)" % (name, obj.c, items[0]), "uint")
                if not items:
                    return E("%s->length" % obj.c, "uint")

                def several(_):
                    # one call for all the items: the receiver once, the items left to right, and inside a
                    # condition only when it is taken (code scan KS-05: each push went before the statement)
                    recv = obj.c
                    if self.has_effects(callee.object) and any(self.has_effects(a) for a in n.args):
                        tmp = self.new_tmp("As3List *")
                        self.seq_stack[-1].append("%s = %s" % (tmp, recv))
                        recv = tmp
                    texts = self.in_order_texts(n.args, items, "Any")
                    return E("List_%sAll(%s, %d, (Any[]){%s})" % (name, recv, len(texts), ", ".join(texts)), "uint")
                return self.with_seq(several, n)
            if name in ("pop", "shift", "reverse", "toString"):
                t = {"pop": "*", "shift": "*", "reverse": "Array", "toString": "String"}[name]
                et = self.vector_elem(obj.t)
                if et and name in ("pop", "shift"):
                    return E(self.conv(E("List_%s(%s)" % (name, obj.c), "*", "Any"), et), et)
                return E("List_%s(%s)" % (name, obj.c), obj.t if (et and name == "reverse") else t)
            if name in ("indexOf", "lastIndexOf"):
                if len(n.args) > 1:  # fromIndex (it was dropped: audit AUD-031, T_AuditArgs)
                    return E("List_%sFrom(%s, %s, %s)" % (name, obj.c, self.conv(self.expr(n.args[0]), "*", "Any"),
                                                          self.conv(self.expr(n.args[1]), "Number")), "int")
                return E("List_%s(%s, %s)" % (name, obj.c, self.conv(self.expr(n.args[0]), "*", "Any")), "int")
            if name == "join":
                return E("List_join(%s, %s)" % (obj.c, self.text(self.expr(n.args[0])) if n.args else '","'), "String")
            if name == "slice":
                a0 = self.conv(self.expr(n.args[0]), "int", "int32_t") if n.args else "0"
                a1 = self.conv(self.expr(n.args[1]), "int", "int32_t") if len(n.args) > 1 else "16777215"
                return E("List_slice(%s, %s, %s)" % (obj.c, a0, a1), "Array")
            if name == "splice":
                a0 = self.conv(self.expr(n.args[0]), "int", "int32_t")
                a1 = self.conv(self.expr(n.args[1]), "int", "int32_t") if len(n.args) > 1 else "16777215"
                et = self.vector_elem(obj.t)
                ins = ", ".join(self.to_elem(self.expr(a), et) if et else self.conv(self.expr(a), "*", "Any") for a in n.args[2:])
                if n is getattr(self, "stmt_expr", None):
                    # a statement: the Array of the removed items is not used (audit 2026-11-26)
                    return E("List_spliceDrop(%s, %s, %s, %s)" % (obj.c, a0, a1, "LIST(%s)" % ins if ins else "NULL"), "void", "void")
                return E("List_splice(%s, %s, %s, %s)" % (obj.c, a0, a1, "LIST(%s)" % ins if ins else "NULL"), "Array")
            if name == "concat":
                # concat(a, b, c): each argument in turn (only the first was kept: audit AUD-031)
                c = obj.c if n.args else "List_slice(%s, 0, 0x7fffffff)" % obj.c  # concat(): a copy
                for a in n.args:
                    c = "List_concat(%s, %s)" % (c, self.conv(self.expr(a), "*", "Any"))
                return E(c, "Array")
            if name in ("sort", "sortOn"):
                args = ", ".join(self.conv(self.expr(a), "*", "Any") for a in n.args)
                return E("List_%s(%s, %d%s)" % (name, obj.c, len(n.args), ", " + args if args else ""), "Array")
        if oct_ == "As3Bytes *" and self.w.find("ByteArray", name) is not None:
            m = self.w.find("ByteArray", name)
            args = self.simple_args(n.args, m)
            return E("As3Bytes_%s(%s)" % (name, ", ".join([obj.c] + args)), m.type)
        if oct_ == "As3Xml *" and name in self.XML_M:
            m = self.w.find("XML", name)
            args = self.simple_args(n.args, m)
            return E("Xml_%s(%s)" % (name, ", ".join([obj.c] + args)), m.type)
        if oct_ == "As3List *" and obj.t == "XMLList" and name in ("length",):
            return E("(int32_t)%s->length" % self.null_checked(obj, "->"), "int")
        if oct_ == "As3List *" and obj.t == "XMLList" and name in ("appendChild", "name", "localName", "setName", "childIndex", "parent"):
            # E4X: a method of XML called on an XMLList of one element is that element's (Snailiad's save:
            # PlayState.saveData.xml.vars.appendChild(<hasWonBossRush>true</hasWonBossRush>))
            m = self.w.find("XML", name)
            args = self.simple_args(n.args, m)
            return E("Xml_%s(%s)" % (name, ", ".join(["Xml_first(%s)" % obj.c] + args)), m.type)
        if oct_ == "As3List *" and obj.t == "XMLList" and name in ("toXMLString", "toString", "attribute", "children"):
            m = self.w.find("XMLList", name)
            args = self.simple_args(n.args, m)
            return E("XmlList_%s(%s)" % (name, ", ".join([obj.c] + args)), m.type)
        if oct_.endswith(" *") and oct_[:-2] in ("Point", "Rectangle", "Matrix", "ColorTransform") and name == "toString" and not n.args:
            return E("%s_toString(%s)" % (oct_[:-2], self.null_checked(obj, "->")), "String")
        if oct_ in NUM_CT and name in ("toString", "toFixed"):
            a = self.conv(self.expr(n.args[0]), "int", "int32_t") if n.args else ("10" if name == "toString" else "0")
            return E("as3_num_%s(%s, %s)" % (name, obj.c, a), "String")
        if oct_ == "Any" and name == "toString":
            return E("any_to_str(%s)" % obj.c, "String")
        return None

    def simple_args(self, arg_nodes, m):
        out = []
        for i, p in enumerate(m.params):
            if i < len(arg_nodes):
                out.append(self.conv(self.expr(arg_nodes[i]), p[1]))
            elif p[2] is not None:
                out.append(self.default_text(p[2], p[1]).c)
        return out

    # ------------------------------------------------------------ statements
    def comments_before(self, line, ind):
        out = []
        cs = self.comments
        while self.cpos < len(cs) and cs[self.cpos][0] < line:
            out.extend(self.comment_lines(cs[self.cpos][1], ind))
            self.cpos += 1
        return out

    @staticmethod
    def comment_lines(text, ind):
        if text.startswith("//"):
            body = text[2:].strip().replace("*/", "* /")
            return ["%s/* %s */" % (ind, body)] if body else []
        body = text.replace("\r", "")
        lines = [l.strip() for l in body.split("\n")]
        return [ind + (l if i == 0 else " " + l) for i, l in enumerate(lines)]

    def block_lines(self, n, ind):
        """statements of a Block or a single statement, without the braces"""
        body = n.body if n.kind == "Block" else [n]
        out = []
        tracing = getattr(self, "tracing", False) and ind == "\t"
        for s in body:
            if tracing:
                # as2c --trace: a log line before each statement of the function's top level
                out.append('%sif (As3_stepHook) As3_stepHook("%s line %d");' % (ind, self.cls.file.rel, s.line))
            out.extend(self.stmt(s, ind))
        if n.kind == "Block":
            out.extend(self.comments_before(n.end_line, ind))
        return out

    def stmt(self, n, ind):
        out = self.comments_before(n.line, ind)
        self.pre = []
        kind = {"While": "loop", "DoWhile": "loop", "For": "loop", "ForIn": "loop", "Switch": "switch"}.get(n.kind)
        if kind:
            self.ctl.append(kind)
        try:
            lines = getattr(self, "s_" + n.kind)(n, ind)
        finally:
            if kind:
                self.ctl.pop()
        return out + lines

    def try_leaves(self, until):
        """as3_try_leave() calls for a jump out of the try bodies we are in: `return` leaves all of them,
        `break` those inside the nearest loop or switch, `continue` those inside the nearest loop"""
        idxs = []
        for i in range(len(self.ctl) - 1, -1, -1):
            c = self.ctl[i]
            if c in until:
                break
            if c == "try":
                idxs.append(i)
        return self.leave_tries(idxs)

    def try_leaves_to(self, depth):
        """as3_try_leave() calls for a labelled jump: leave only the try bodies ABOVE the
        target loop (self.ctl[depth:]), not a try that contains the target loop."""
        return self.leave_tries([i for i in range(len(self.ctl) - 1, depth - 1, -1) if self.ctl[i] == "try"])

    def leave_tries(self, idxs):
        """leaves the try bodies self.ctl[i] (innermost first). A try with a `finally` runs it on the way
        out (AS3: return / break / continue out of a try or catch run the finally block first): its
        statements are emitted here again, in the context outside that try (a jump in the finally block
        itself leaves only the trys around it)."""
        out = []
        for i in idxs:
            out.append("as3_try_leave();")
            fin = getattr(self.ctl[i], "final", None)
            if fin is None:
                continue
            saved = self.ctl
            self.ctl = saved[:i]
            try:
                out += ["/* finally (on the way out of the try) */ {"] + self.block_lines(fin, "\t") + ["}"]
            finally:
                self.ctl = saved
        return out

    def begin_label(self, n):
        """A labelled AS3 loop needs a C label for `break label` / `continue label`.
        The continue label goes at the end of the body (so the for/while step still runs)."""
        label = getattr(n, "label", None)
        if not label:
            return None
        self.tmp += 1
        info = {"label": label, "end": "_lbl%d_end" % self.tmp,
                "cont": "_lbl%d_cont" % self.tmp, "ctl": len(self.ctl) - 1}
        self.loop_labels.append(info)
        return info

    def end_label(self, out, ind, info):
        """close a for/for-in/while body, adding the continue and end labels"""
        if info is None:
            return out + [ind + "}"]
        out.append(ind + "\t" + info["cont"] + ": ;")
        out.append(ind + "}")
        out.append(ind + info["end"] + ": ;")
        self.loop_labels.pop()
        return out

    def with_pre(self, ind, line):
        pre = [ind + p for p in self.pre]
        self.pre = []
        return pre + [line]

    def cond(self, n):
        saved, self.in_condition = self.in_condition, True
        c = self.as_bool(self.expr(n))
        self.in_condition = saved
        if c.startswith("(") and c.endswith(")") and self.balanced(c[1:-1]):
            c = c[1:-1]
        return c

    @staticmethod
    def balanced(s):
        d = 0
        for ch in s:
            if ch == "(":
                d += 1
            elif ch == ")":
                d -= 1
                if d < 0:
                    return False
        return d == 0

    @staticmethod
    def split_args(s):
        """the top-level comma-separated parts of a C argument list (brackets and strings kept whole)"""
        parts, d, cur, q = [], 0, "", None
        i = 0
        while i < len(s):
            ch = s[i]
            if q:
                cur += ch
                if ch == "\\" and i + 1 < len(s):
                    cur += s[i + 1]
                    i += 1
                elif ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
                cur += ch
            elif ch in "([{":
                d += 1
                cur += ch
            elif ch in ")]}":
                d -= 1
                cur += ch
            elif ch == "," and d == 0:
                parts.append(cur.strip())
                cur = ""
            else:
                cur += ch
            i += 1
        if cur.strip():
            parts.append(cur.strip())
        return parts

    def s_Block(self, n, ind):
        self.scopes.append({})
        out = [ind + "{"] + self.block_lines(n, ind + "\t") + [ind + "}"]
        self.scopes.pop()
        return out

    def s_Empty(self, n, ind):
        return []

    def s_Expr(self, n, ind):
        self.stmt_expr = n.expr  # an assignment here is a statement: its value is not used (x_Assign)
        e = self.expr(n.expr)
        c = e.c
        if c.startswith("(") and c.endswith(")") and self.balanced(c[1:-1]):
            c = c[1:-1]
        if c.startswith("AS2C_TODO(") or n.expr.kind in ("Name", "Member"):
            c = "(void)" + c  # a value alone as a statement (`Reed;` in Kingdom): no "statement with no effect"
        return self.with_pre(ind, ind + c + ";")

    def type_null_locals(self, node):
        """`var x:* = null as T`: how a decompiler writes a local whose type (T) the bytecode knows (a Haxe
        program's locals are typed, their first value is a null of that type). With T a class of the game and
        every value given to it one that can be a T, the variable is a T: its members are read as fields,
        not looked up by name (LevelUp's MOD player, 60 look-ups for each sound sample: two frames of more
        than 6 s on the 3DS, 2026-12-04; T_NullAsLocal)"""
        found, other = {}, set()

        def can_be(v):
            """an expression that can be an object of the class (not a number, a text, a sum, another class's new)"""
            return v.kind in ("Index", "Member", "Call", "Name", "Null", "This")

        def walk(n, own):
            if isinstance(n, Node):
                if n.kind in ("FunctionExpr", "LocalFunction", "Function"):
                    own = False
                if n.kind == "VarDecl":
                    for name, typ, init in n.decls:
                        if own and typ == "*" and init is not None and init.kind == "TypeOp" and init.op == "as" \
                                and init.value.kind == "Null" and init.type.kind == "Name" and name not in found:
                            found[name] = init.type.name
                        elif not (init is None and typ == "*" and own):
                            other.add(name)
                if n.kind == "Assign" and n.target.kind == "Name":
                    v = n.value
                    while v.kind == "Assign" and v.op == "=":  # a = b = value
                        v = v.value
                    same = v.kind == "New" and getattr(v.type, "kind", "") == "Name" and v.type.name == found.get(n.target.name)
                    if n.op != "=" or not (can_be(v) or same):
                        other.add(n.target.name)
                if n.kind in ("Postfix", "Unary") and getattr(n, "op", "") in ("++", "--", "delete"):
                    v = getattr(n, "value", None)
                    if v is not None and v.kind == "Name":
                        other.add(v.name)
                if n.kind == "ForIn" and n.target is not None and n.target.kind == "Name":
                    other.add(n.target.name)
                for v in n.__dict__.values():
                    walk(v, own)
            elif isinstance(n, (list, tuple)):
                for v in n:
                    walk(v, own)
        walk(node, True)
        types = {}
        for name, t in found.items():
            ci = self.w.classes.get(t)
            if name not in other and ci is not None and not ci.builtin and not ci.engine and not ci.interface:
                types[name] = t
        if not types:
            return

        def retype(n):
            if isinstance(n, Node):
                if n.kind in ("FunctionExpr", "LocalFunction", "Function"):
                    return
                if n.kind == "VarDecl":
                    n.decls = [(name, types.get(name, typ), init) for name, typ, init in n.decls]
                for v in n.__dict__.values():
                    retype(v)
            elif isinstance(n, (list, tuple)):
                for v in n:
                    retype(v)
        retype(node)

    NUMBER_CALLS = ("int", "uint", "Number", "parseInt", "parseFloat")

    def type_value_locals(self, node):
        """Untyped locals whose type their values show (T_ValueLocals):
        `var x:* = 0` with a number in every later value is a Number: its sums are plain C, not Any values;
        `var t:* = wave` with no other value, used only as `t[i]` (FFDec's copies of the operand stack), has the
        type of the value when that is a ByteArray, an Array or a Vector (s_VarDecl): `t[i] = v` is a store, not a
        look-up (two of them for each sound sample of LevelUp's MOD player, 2026-12-04).
        Only a variable that is never read before its declaration ran (it is undefined there, a Number NaN) and
        that no inner function uses."""
        FN = ("FunctionExpr", "LocalFunction", "Function")
        decls, values, mentions, bad, indexed, first = {}, {}, {}, set(), {}, {}

        def see(name, place):
            mentions.setdefault(name, []).append(place)

        def walk(n, place, inner):
            """place: the statement lists around the node, each with the number of its statement"""
            if isinstance(n, (list, tuple)):
                for v in n:
                    walk(v, place, inner)
                return
            if not isinstance(n, Node):
                return
            if n.kind in FN:
                inner = True
            if n.kind == "Name":
                see(n.name, place)
                if inner:
                    bad.add(n.name)
            elif n.kind == "VarDecl":
                for name, typ, init in n.decls:
                    if inner:
                        bad.add(name)
                        walk(init, place, inner)
                        continue
                    walk(init, place, inner)  # `var x = x`: read before it has a value
                    if name not in first:
                        first[name] = (place, init is not None and not mentions.get(name))
                    see(name, place)
                    decls.setdefault(name, []).append((n, typ, init))
                    if init is not None:
                        values.setdefault(name, []).append(init)
                return
            elif n.kind == "Assign" and n.target.kind == "Name":
                values.setdefault(n.target.name, []).append(n)
            elif n.kind == "Index" and n.object.kind == "Name":
                indexed[n.object.name] = indexed.get(n.object.name, 0) + 1
            elif n.kind == "Unary" and n.op == "delete" and n.value.kind == "Name":
                bad.add(n.value.name)
            elif n.kind in ("Unary", "Postfix") and n.op in ("++", "--") and n.value.kind == "Name":
                values.setdefault(n.value.name, []).append(n)
            elif n.kind == "ForIn":
                for name in [n.target.name] if n.target is not None and n.target.kind == "Name" else \
                        [d[0] for d in n.decl.decls] if n.decl is not None else []:
                    bad.add(name)
            elif n.kind == "Try":
                for c in n.catches:
                    bad.update(x for x in (c if isinstance(c, (list, tuple)) else c.__dict__.values()) if isinstance(x, str))
            for v in n.__dict__.values():
                if n.kind == "Block" and isinstance(v, list):
                    in_list(v, place, inner)
                elif n.kind == "Switch" and isinstance(v, list):
                    for e, body in v:
                        walk(e, place, inner)
                        in_list(body, place, inner)
                elif v is not getattr(n, "init", None) and isinstance(v, Node) and v.kind in ("VarDecl", "Expr") \
                        and n.kind in ("If", "While", "DoWhile", "For", "ForIn", "Labelled"):
                    in_list([v], place, inner)  # `if (c) var x = 1;` without braces
                else:
                    walk(v, place, inner)

        def in_list(body, place, inner):
            for i, x in enumerate(body):
                walk(x, place + ((id(body) if len(body) > 1 else id(x), i),), inner)
        walk(node, (), False)

        def runs_first(name):
            """the first mention is the declaration, and every other one is in or after its statement, in the same list"""
            place, starts = first[name]
            if not starts or not place:
                return False
            depth, (which, at) = len(place) - 1, place[-1]
            return all(len(m) > depth and m[:depth] == place[:depth] and m[depth][0] == which and m[depth][1] >= at
                       for m in mentions[name])

        free = {name for name, d in decls.items()
                if name not in bad and self.lookup_local(name) is None and all(x[1] == "*" for x in d) and runs_first(name)}
        numbers = {name for name in free if values.get(name)}

        def number(v):
            """a value that is a number whatever the program does"""
            k = v.kind
            if k == "Num":
                return True
            if k == "Paren":
                return number(v.value)
            if k == "Name":
                if v.name in numbers:
                    return True
                if v.name in decls:
                    return all(d[1] in NUMERIC for d in decls[v.name])
                loc = self.lookup_local(v.name)
                if loc is not None:
                    return loc[0] in NUMERIC
                if self.cls is None or self.nested_this:
                    return False
                m = self.w.find_static(self.cls.name, v.name) if self.fn_static else self.w.find(self.cls.name, v.name)
                return m is not None and m.kind == "field" and not m.embed and m.type in NUMERIC
            if k == "Unary":
                return v.op in ("-", "+", "~", "++", "--")
            if k == "Postfix":
                return v.op in ("++", "--")
            if k == "Binary":
                return v.op in ("-", "*", "/", "%", "&", "|", "^", "<<", ">>", ">>>") or v.op == "+" and number(v.a) and number(v.b)
            if k == "Cond":
                return number(v.a) and number(v.b)
            if k == "Assign":
                if v.op == "=":
                    return number(v.value)
                if v.op == "+=":
                    return number(v.target) and number(v.value)
                return v.op not in ("&&=", "||=")
            if k == "Call":
                c = v.callee
                if c.kind == "Name":
                    return c.name in self.NUMBER_CALLS and c.name not in decls and self.lookup_local(c.name) is None
                return c.kind == "Member" and c.object.kind == "Name" and c.object.name == "Math" and "Math" not in decls
            return False
        while True:
            wrong = {name for name in numbers if not all(number(v) for v in values[name])}
            if not wrong:
                break
            numbers -= wrong
        for name in free:
            if name in numbers:
                for n, _typ, _init in decls[name]:
                    n.decls = [(a, "Number" if a == name else b, c) for a, b, c in n.decls]
            elif len(decls[name]) == 1 and len(values[name]) == 1 and indexed.get(name, 0) == len(mentions[name]) - 1 > 0:
                n = decls[name][0][0]
                n.by_value = getattr(n, "by_value", ()) + (name,)

    def split_numbers(self, node):
        """A local Array that only ever is `text.split(",")` (or null) and is only read as `uint(a[i])`, int or
        Number, and `a.length`: the rows of a tile map's CSV in every Flixel. The program never sees the pieces, so
        split gives their numbers at once (as3rt.h as3_split_nums; T_MapNumbers). Snailiad's four maps, 2.5 MB,
        were most of its 11 s world setup on the 3DS (2026-12-04)."""
        calls, bad = {}, set()
        declared = set()

        def value(name, v):
            if v.kind == "Call" and v.callee.kind == "Member" and v.callee.name == "split" and len(v.args) == 1 \
                    and v.args[0].kind == "Str" and v.args[0].value in (",", ";", "|", ":", "\t"):
                calls.setdefault(name, []).append(v)
                walk(v.callee.object, False)
            else:
                if v.kind != "Null":
                    bad.add(name)
                walk(v, False)

        def walk(n, inner):
            if isinstance(n, (list, tuple)):
                for v in n:
                    walk(v, inner)
                return
            if not isinstance(n, Node):
                return
            if n.kind in ("FunctionExpr", "LocalFunction", "Function"):
                inner = True
            if n.kind == "Name":
                bad.add(n.name)  # any use but the ones below
                return
            if not inner:
                if n.kind == "VarDecl":
                    for name, typ, init in n.decls:
                        declared.add(name)
                        if typ != "Array":
                            bad.add(name)
                            walk(init, inner)
                        elif init is not None:
                            value(name, init)
                    return
                if n.kind == "ForIn" and n.decl is not None:
                    bad.update(d[0] for d in n.decl.decls)
                if n.kind == "Expr" and n.expr.kind == "Assign" and n.expr.op == "=" and n.expr.target.kind == "Name":
                    value(n.expr.target.name, n.expr.value)
                    return
                if n.kind in ("Assign", "Postfix", "Unary"):
                    t = n.target if n.kind == "Assign" else n.value
                    if t.kind == "Member" and t.object.kind == "Name":
                        bad.add(t.object.name)
                if n.kind == "Call" and n.callee.kind == "Name" and n.callee.name in ("uint", "int", "Number") and len(n.args) == 1 \
                        and n.args[0].kind == "Index" and n.args[0].object.kind == "Name":
                    walk(n.callee, inner)
                    walk(n.args[0].index, inner)
                    return
                if n.kind == "Member" and n.name == "length" and n.object.kind == "Name":
                    return
            for v in n.__dict__.values():
                walk(v, inner)
        walk(node, False)
        if not {"uint", "int", "Number"} & declared:
            for name in (set(calls) & declared) - bad:
                if self.lookup_local(name) is None:
                    for c in calls[name]:
                        c.numbers = True

    def hoist_vars(self, node):
        """AS3 `var` belongs to the whole function, wherever it is written: a variable can be used
        above its declaration (it is 0 / null / NaN there). Declare all of them first."""
        self.type_null_locals(node)
        self.type_value_locals(node)
        self.split_numbers(node)
        def walk(n):
            if isinstance(n, Node):
                if n.kind in ("FunctionExpr", "LocalFunction"):
                    return  # their variables are their own
                if n.kind == "VarDecl":
                    for name, typ, init in n.decls:
                        if name in getattr(n, "by_value", ()):
                            continue  # s_VarDecl declares it with the type of its value
                        if self.lookup_local(name) is None or (name in getattr(self, "outer_names", ()) and name not in self.fn_locals):
                            self.declare(name, typ)
                for v in n.__dict__.values():
                    walk(v)
            elif isinstance(n, (list, tuple)):
                for v in n:
                    walk(v)
        walk(node)

    def declare(self, name, typ):
        """a local variable: declared once at the top of the function (AS3 variables are function scoped)"""
        cap = getattr(self, "captured_map", {}).get(name)
        if cap is not None:  # used by a closure: a field of the function's environment (setup_env)
            self.scopes[-1][name] = cap
            self.scopes[0][name] = cap
            return cap[1]
        cname = cid(name)
        known = self.fn_locals.get(name)
        if known is None:
            self.fn_locals[name] = [(typ, cname)]
        else:
            for t, c in known:
                if self.ctype(t) == self.ctype(typ):
                    cname = c
                    break
            else:
                cname = "%s_%d" % (cid(name), len(known) + 1)
                known.append((typ, cname))
        self.scopes[-1][name] = (typ, cname)
        # function scoped in AS3: visible in the outer blocks as well
        self.scopes[0].setdefault(name, (typ, cname))
        return cname

    def s_VarDecl(self, n, ind):
        out = []
        for name, typ, init in n.decls:
            if init is not None:
                e = self.expr(init)
                if name in getattr(n, "by_value", ()) and e.kind is None and (e.t in ("ByteArray", "Array") or (e.t or "").startswith("Vector.<")):
                    typ = e.t
                cname = self.declare(name, typ)
                # a variable a closure uses is a field of the function's scope (_env->x): its first value goes
                # through the barrier too. The scope may be old by then: as3gc.c's nursery lost the young object
                # (T_NurseryStores, 2026-11-27); an incremental marking would not see it either
                out.extend(self.with_pre(ind, "%s%s;" % (ind, self.wb_assign(cname, self.ctype(typ), self.conv(e, typ)))))
            else:
                cname = self.declare(name, typ)
        return out

    def s_If(self, n, ind):
        out = self.with_pre(ind, "%sif (%s) {" % (ind, self.cond(n.cond)))
        self.scopes.append({})
        out += self.block_lines(n.then, ind + "\t")
        self.scopes.pop()
        other = n.other
        while other is not None:
            if other.kind == "If":
                out += self.comments_before(other.line, ind)
                self.pre = []
                c = self.cond(other.cond)
                if self.pre:
                    out.append(ind + "} else {")
                    out += self.stmt(other, ind + "\t")
                    break
                out.append("%s} else if (%s) {" % (ind, c))
                self.scopes.append({})
                out += self.block_lines(other.then, ind + "\t")
                self.scopes.pop()
                other = other.other
            else:
                out.append(ind + "} else {")
                self.scopes.append({})
                out += self.block_lines(other, ind + "\t")
                self.scopes.pop()
                break
        out.append(ind + "}")
        return out

    def cond_with_pre(self, node):
        """(C condition, the statements it needs before it): a condition such as an E4X filter
        (xml.i.(@id == "a").length() > 0) needs statements (self.pre) that must run before EVERY test of a
        loop's condition. They ran once before a while loop and never in a do / for loop: an uninitialised
        list was read (audit, T_AuditLang)."""
        saved, self.pre = self.pre, []
        c = self.cond(node)
        pre, self.pre = self.pre, saved
        return c, pre

    def expr_with_pre(self, node):
        saved, self.pre = self.pre, []
        c = self.strip_paren(self.expr(node).c)
        pre, self.pre = self.pre, saved
        return c, pre

    def s_While(self, n, ind):
        info = self.begin_label(n)
        c, cpre = self.cond_with_pre(n.cond)
        if cpre:
            # for (;;) { pre; if (!cond) break; body }: `continue` tests the condition again
            out = self.with_pre(ind, ind + "for (;;) {") + [ind + "\t" + p for p in cpre] + \
                [ind + "\tif (!(%s))" % c, ind + "\t\tbreak;"]
        else:
            out = self.with_pre(ind, "%swhile (%s) {" % (ind, c))
        self.scopes.append({})
        body = self.block_lines(n.body, ind + "\t")
        self.scopes.pop()
        if not cpre:
            body = self.name_search(c, body, ind + "\t") + self.push_numbers(c, body, ind + "\t") + body
        return self.end_label(out + body, ind, info)

    def name_search(self, cond, body, ind):
        """`while (i < n) { if (list[i].name == key) { ... } i++; }`, the search for a named item (FlxSprite.play
        of every Flixel): the items before the first that may match are passed over in one call (as3rt.h
        List_seek_site), which reads only plain String fields, so nothing the program can see is left out.
        Snailiad's mini map searches 572 x 240 times, 57 % of its 10 s world setup on the 3DS (2026-12-03).
        Returns the lines to put before the body, or []."""
        m = re.match(r"(\w+) < (\w+)$", cond)
        if m is None or len(body) < 3:
            return []
        i, n = m.groups()
        f = re.match(re.escape(ind) + r"if \(as3_streq\(any_to_str\(dyn_get_in\((\w+|&\w+), List_get\(((?:self->)?\w+), \(int32_t\)\(%s\)\), "
                     r"(\"\w+\")\)\), ((?:self->)?\w+)\)\) \{$" % re.escape(i), body[0])
        if f is None or body[-1] != "%s%s++;" % (ind, i):
            return []
        # one statement before the step: the if, without an else (only its closing line stands at this depth)
        if [l for l in body[1:-1] if not l.startswith(ind + "\t")] != [ind + "}"]:
            return []
        scope, lst, name, key = f.groups()
        return ["%s%s = List_seek_in(%s, %s, %s, %s, %s, %s);" % (ind, i, scope, lst, i, n, name, key),
                "%sif (!(%s))" % (ind, cond), ind + "\tbreak;"]

    def push_numbers(self, cond, body, ind):
        """`while (i < n) data.push(uint(row[i++]));`, also with i++ as a statement of its own: the items that are
        short whole numbers already are copied in one call (as3rt.h List_pushShorts), the loop does the rest.
        Returns the lines to put before the body, or []."""
        m = re.match(r"(\w+) < ((?:self->)?\w+)$", cond)
        if m is None or not 1 <= len(body) <= 2 or not body[0].startswith(ind + "List_push("):
            return []
        i, n = m.groups()
        f = re.match(re.escape(ind) + r"List_push\((AS3_NN\(As3List \*, .*?\)), any_num\(AS3_U?INT\(any_to_num\((.*)\)\)\)\);$", body[0])
        if f is None:
            return []
        to, item = f.groups()
        if len(body) == 1:
            g = re.match(r"\((\w+) = (\w+), (\w+) = %s\+\+, List_get\(\1, (?:\(int32_t\)\(\3\)|\3)\)\)$" % i, item)
            row = g and g.group(2)
        else:
            g = re.match(r"List_get\((\w+), (?:\(int32_t\)\(%s\)|%s)\)$" % (i, i), item)
            row = g and body[1] == "%s%s++;" % (ind, i) and g.group(1)
        if not row or re.search(r"[^\w\s*>()-]|\w+\(\w", to.replace("AS3_NN(As3List *, ", "", 1)):
            return []  # only a variable or a field of the object
        return ["%s%s = List_pushShorts(%s, %s, %s, %s);" % (ind, i, to, row, i, n), "%sif (!(%s)) {" % (ind, cond), ind + "\tbreak;", ind + "}"]

    def s_DoWhile(self, n, ind):
        info = self.begin_label(n)
        self.scopes.append({})
        body = self.block_lines(n.body, ind + "\t")
        self.scopes.pop()
        c, cpre = self.cond_with_pre(n.cond)
        if cpre:
            # for (first = true;; ) { if (!first) { pre; if (!cond) break; } first = false; body }: the
            # condition with its statements after each pass, `continue` included
            first = self.new_tmp("bool")
            out = [ind + "for (%s = true;; ) {" % first, ind + "\tif (!%s) {" % first] + [ind + "\t\t" + p for p in cpre] + \
                [ind + "\t\tif (!(%s))" % c, ind + "\t\t\tbreak;", ind + "\t}", ind + "\t%s = false;" % first] + body
            return self.end_label(out, ind, info)
        out = [ind + "do {"] + body
        if info is not None:
            out.append(ind + "\t" + info["cont"] + ": ;")
            out.append("%s} while (%s);" % (ind, c))
            out.append(ind + info["end"] + ": ;")
            self.loop_labels.pop()
        else:
            out.append("%s} while (%s);" % (ind, c))
        return out

    def s_For(self, n, ind):
        info = self.begin_label(n)
        out = []
        init = ""
        if n.init is not None:
            if n.init.kind == "VarDecl":
                lines = self.s_VarDecl(n.init, "")
                init = ", ".join(l.strip().rstrip(";") for l in lines)
            else:
                init = self.strip_paren(self.expr(n.init).c)
        out += [ind + p for p in self.pre]
        self.pre = []
        cond, cpre = self.cond_with_pre(n.cond) if n.cond is not None else ("", [])
        step, spre = self.expr_with_pre(n.step) if n.step is not None else ("", [])
        if cpre or spre:
            # statements before the condition or the step (cond_with_pre): for (init, first = true;; ) {
            # if (!first) { step } first = false; if (!cond) break; body }; `continue` runs the step and the test
            first = self.new_tmp("bool")
            out.append("%sfor (%s%s = true;; ) {" % (ind, init + ", " if init else "", first))
            if step:
                out += [ind + "\tif (!%s) {" % first] + [ind + "\t\t" + p for p in spre] + [ind + "\t\t%s;" % step, ind + "\t}"]
            out.append(ind + "\t%s = false;" % first)
            if cond:
                out += [ind + "\t" + p for p in cpre] + [ind + "\tif (!(%s))" % cond, ind + "\t\tbreak;"]
        else:
            out.append("%sfor (%s; %s; %s) {" % (ind, init, cond, step))
        self.scopes.append({})
        out += self.block_lines(n.body, ind + "\t")
        self.scopes.pop()
        return self.end_label(out, ind, info)

    def strip_paren(self, c):
        if c.startswith("(") and c.endswith(")") and self.balanced(c[1:-1]):
            return c[1:-1]
        return c

    def s_ForIn(self, n, ind):
        info = self.begin_label(n)
        obj = self.expr(n.object)
        oct_ = obj.ct or self.ctype(obj.t)
        self.tmp += 1
        i, lst = "_i%d" % self.tmp, "_l%d" % self.tmp
        self.hoisted.append("uint32_t %s;" % i)
        self.hoisted.append("As3List *%s;" % lst)
        if n.decl is not None:
            name, typ, _ = n.decl.decls[0]
            var = E(self.declare(name, typ), typ, self.ctype(typ))
            target = Node("Name", n.line, name=name)
        else:
            var = self.expr(n.target)
            target = n.target

        def store(item):
            """the loop variable = item. Anything but a C local is an ordinary assignment (a field with a setter or
            a write barrier, a variable a closure uses, `for (list[list.length] in o)`)"""
            if target.kind == "Name" and self.lookup_local(target.name) is not None and re.match(r"^\w+$", var.c):
                return ["%s\t%s = %s;" % (ind, var.c, self.conv(item, var.t, var.ct))]
            value = Node("CText", n.line, c=item.c, t=item.t, ct=item.ct)
            return self.stmt(Node("Expr", n.line, expr=Node("Assign", n.line, op="=", target=target, value=value)), ind + "\t")
        if n.each and oct_ in ("As3Array", "As3Array *"):
            arr = ("&%s" % obj.c) if oct_ == "As3Array" else obj.c
            out = self.with_pre(ind, "%sfor (%s = 0; %s < (%s)->length; %s++) {" % (ind, i, i, arr, i))
            item = E("As3Array_get(%s, %s)" % (arr, i), "*ptr", "void *")
            out += store(item)
            self.scopes.append({})
            out += self.block_lines(n.body, ind + "\t")
            self.scopes.pop()
            return self.end_label(out, ind, info)
        if n.each:
            src = obj.c if oct_ == "As3List *" else "any_values(%s)" % self.conv(obj, "*", "Any")
        else:
            src = "any_keys(%s)" % self.conv(obj, "*", "Any")
        out = self.with_pre(ind, "%sfor (%s = %s, %s = 0; %s != NULL && %s < %s->length; %s++) {" % (ind, lst, src, i, lst, i, lst, i))
        item = E("List_get(%s, %s)" % (lst, i), "*", "Any")
        if n.each:
            # an Array's holes (`members.length = 10` leaves 0..9 unset: Flixel 2.55 FlxGroup) are not
            # enumerated by for each (as3rt.c any_keys: nor by for in); an item SET to undefined is
            # ([undefined, 42]: audit LSCAN-11, as3rt.h ANYBOX_T_UNDEF_SET)
            out.append("%s\tif (!list_has_item(%s, %s))" % (ind, lst, i))
            out.append("%s\t\tcontinue;" % ind)
        out += store(item)
        self.scopes.append({})
        out += self.block_lines(n.body, ind + "\t")
        self.scopes.pop()
        return self.end_label(out, ind, info)

    def s_Switch(self, n, ind):
        v = self.expr(n.value)
        vct = v.ct or self.ctype(v.t)
        # a C switch only for whole numbers the value's type can hold, each once: case 5.5 does not compile,
        # case 4294967295 on an int matched -1, and a repeated case is a C error (AS3: the first one wins).
        # Anything else takes the general form below (code scan KS-19).
        def case_num(c):
            t = c.text.lower()
            try:
                return int(t, 16) if t.startswith("0x") else float(t)
            except ValueError:
                return None
        lo, hi = (-2 ** 31, 2 ** 31 - 1) if vct == "int32_t" else (0, 2 ** 32 - 1)
        nums = [case_num(c) for c, _ in n.cases if c is not None and c.kind == "Num"]
        simple = vct in ("int32_t", "uint32_t") and all(c is None or c.kind == "Num" for c, _ in n.cases) and \
            all(x is not None and x == int(x) and lo <= x <= hi for x in nums) and len(set(nums)) == len(nums)
        out = []
        if simple:
            out += self.with_pre(ind, "%sswitch (%s) {" % (ind, v.c))
            for c, body in n.cases:
                out.append("%scase %s:" % (ind, self.expr(c).c) if c is not None else ind + "default:")
                self.scopes.append({})
                for s in body:
                    out += self.stmt(s, ind + "\t")
                self.scopes.pop()
            return out + [ind + "\t;", ind + "}"]  # `;`: a label must be followed by a statement
        # general form: find the case first, then a C switch over its number (keeps fall-through)
        self.tmp += 1
        sel = "_s%d" % self.tmp
        self.hoisted.append("int %s;" % sel)
        tv = self.new_tmp(vct)
        out += self.with_pre(ind, "%s%s = %s;" % (ind, tv, v.c))
        tests = []
        default = -1
        for k, (c, body) in enumerate(n.cases):
            if c is None:
                default = k
                continue
            ce = self.expr(c)
            eq = self.x_Binary_eq(E(tv, v.t, vct), ce)
            if eq == "false":
                # the case can never match, but its expression still runs when the cases before it did not
                # match (a call: audit EKT-09, 2026-11-25)
                eq = "((void)(%s), false)" % ce.c
            tests.append("%s ? %d" % (eq, k))
        out.append("%s%s = %s : %d;" % (ind, sel, " : ".join(tests) if tests else "0 ? 0", default))
        out.append("%sswitch (%s) {" % (ind, sel))
        for k, (c, body) in enumerate(n.cases):
            out.append("%scase %d:" % (ind, k))
            self.scopes.append({})
            for s in body:
                out += self.stmt(s, ind + "\t")
            self.scopes.pop()
        return out + [ind + "\t;", ind + "}"]

    def x_Binary_eq(self, a, b):
        """a switch case: AS3 compares with === (switch ("7") { case 7: } does not match)"""
        act, bct = a.ct or self.ctype(a.t), b.ct or self.ctype(b.t)
        num_like = NUM_CT + ("bool",)
        if (act == "const char *" and bct in num_like) or (bct == "const char *" and act in num_like) or \
                (act == "bool" and bct in NUM_CT) or (bct == "bool" and act in NUM_CT):
            return "false"
        if act == "const char *" and bct == "const char *":
            return "as3_streq(%s, %s)" % (a.c, b.c)
        if act == "Any" or bct == "Any" or act == "const char *" or bct == "const char *":
            return "any_strict_eq(%s, %s)" % (self.conv(a, "*", "Any"), self.conv(b, "*", "Any"))
        if self.mixed_sign(act, bct):
            return "((int64_t)%s == (int64_t)%s)" % (self.paren(a.c), self.paren(b.c))
        return "(%s == %s)" % (a.c, b.c)

    def s_Return(self, n, ind):
        leave = [ind + x for x in self.try_leaves(())]
        if n.value is None:
            if self.fn_rct != "void":
                # `return;` in a function with a return type: AS3 gives undefined (as the type's value)
                return leave + [ind + "return %s;" % self.default_value(self.fn_rtype)]
            return leave + [ind + "return;"]
        e = self.expr(n.value)
        rt = self.fn_rtype
        if rt == "void":
            return self.with_pre(ind, "%s%s;" % (ind, e.c)) + leave + [ind + "return;"]
        if leave:
            # the value first (it may throw: still inside the try), then leave the try bodies
            ct = self.fn_rct
            return self.with_pre(ind, "%s{ %s%s_ret = %s;" % (ind, ct, "" if ct.endswith("*") else " ", self.conv(e, rt, ct))) + \
                leave + [ind + "return _ret; }"]
        return self.with_pre(ind, "%sreturn %s;" % (ind, self.conv(e, rt, self.fn_rct)))

    def s_Labelled(self, n, ind):
        """`label: statement` where the statement is no loop: `break label` goes to its end"""
        info = self.begin_label(Node("Label", n.line, label=n.label))
        out = self.stmt(n.body, ind)
        self.loop_labels.pop()
        if any("goto %s;" % info["end"] in x for x in out):
            out.append(ind + info["end"] + ": ;")
        return out

    def s_Break(self, n, ind):
        label = getattr(n, "label", None)
        if label:
            for info in reversed(self.loop_labels):
                if info["label"] == label:
                    return [ind + x for x in self.try_leaves_to(info["ctl"] + 1)] + [ind + "goto %s;" % info["end"]]
            return [ind + self.todo(n, "break label %s" % label) + ";"]
        return [ind + x for x in self.try_leaves(("loop", "switch"))] + [ind + "break;"]

    def s_Continue(self, n, ind):
        label = getattr(n, "label", None)
        if label:
            for info in reversed(self.loop_labels):
                if info["label"] == label:
                    return [ind + x for x in self.try_leaves_to(info["ctl"] + 1)] + [ind + "goto %s;" % info["cont"]]
            return [ind + self.todo(n, "continue label %s" % label) + ";"]
        return [ind + x for x in self.try_leaves(("loop",))] + [ind + "continue;"]

    def s_Throw(self, n, ind):
        return ["%sas3_throw(%s);" % (ind, self.conv(self.expr(n.value), "*", "Any"))]

    def s_Try(self, n, ind):
        """try / catch / finally with setjmp/longjmp (as3/as3rt.h As3Try): as3_throw jumps to the innermost
        try. A catch runs when the error's type matches (`e:Error` or no type: every error); else the error
        goes on to the next try out, after the finally block. Locals of such a function are volatile
        (emit_function: their values must survive the jump)."""
        self.tmp += 1
        t = "_try%d" % self.tmp
        out = [ind + "{", ind + "\tAs3Try %s;" % t, ind + "\tbool %s_pass = false;" % t, ind + "\tas3_try_enter(&%s);" % t,
               ind + "\tif (setjmp(%s.jb) == 0) {" % t]
        self.ctl.append(CtlTry(n.final))
        try:
            out += self.block_lines(n.body, ind + "\t\t")
        finally:
            self.ctl.pop()
        out.append(ind + "\t\tas3_try_leave();")
        out.append(ind + "\t}")
        for (name, typ, block) in n.catches:
            # any value can be thrown (throw "text", throw 5, throw new RangeError()): a catch matches by
            # the value's type, as AS3 does. The variable has the catch's type (e.message is a field).
            err = "%s.error" % t
            if typ in ("*", "Object", None):
                test, vt = "true", "*"
            elif typ in PRIM_CT:
                test = {"String": "any_is_str(%s)", "Boolean": "any_is_bool(%s)", "int": "any_is_int(%s)", "uint": "any_is_uint(%s)"}.get(typ, "any_is_num(%s)") % err
                vt = typ
            elif typ in self.w.classes and not self.w.classes[typ].builtin:
                ci = self.w.classes[typ]
                test = ("as3_is_%s(any_to_inst(%s))" % (typ, err)) if ci.interface else ("as3_is(any_to_inst(%s), &%s_class)" % (err, typ))
                vt = typ
            else:
                test, vt = "((void)%s, false)" % self.todo(n, "catch of type %s" % typ), "*"  # never matches
            vct = self.ctype(vt)
            out.append(ind + "\telse if (%s) {" % test)
            cap = self.captured_map.get(name)
            if cap is not None and self.scopes[0].get(name) == cap:
                # used by a closure: the variable is the environment's (setup_env, catch_vars)
                self.scopes.append({name: cap})
                out.append(ind + "\t\t%s = %s;" % (cap[1], self.conv(E(err, "*", "Any"), cap[0], self.ctype(cap[0]))))
            else:
                self.scopes.append({name: (vt, cid(name))})
                out.append(ind + "\t\t%s%s%s = %s;" % (vct, "" if vct.endswith("*") else " ", cid(name), self.conv(E(err, "*", "Any"), vt, vct)))
                out.append(ind + "\t\t(void)%s;" % cid(name))
            if n.final is None:
                out += self.block_lines(block, ind + "\t\t")
            else:
                # an error thrown in the catch body still runs the finally block, then goes on out:
                # the catch body has a try of its own; a jump out of it runs the finally (leave_tries)
                c2 = "%s_c" % t
                out += [ind + "\t\tAs3Try %s;" % c2, ind + "\t\tas3_try_enter(&%s);" % c2,
                        ind + "\t\tif (setjmp(%s.jb) == 0) {" % c2]
                self.ctl.append(CtlTry(n.final))
                try:
                    out += self.block_lines(block, ind + "\t\t\t")
                finally:
                    self.ctl.pop()
                out += [ind + "\t\t\tas3_try_leave();", ind + "\t\t} else {",
                        ind + "\t\t\t%s.error = %s.error;" % (t, c2), ind + "\t\t\t%s_pass = true;" % t, ind + "\t\t}"]
            self.scopes.pop()
            out.append(ind + "\t}")
        out.append(ind + "\telse")
        out.append(ind + "\t\t%s_pass = true; /* no catch for this error: on to the next try, after finally */" % t)
        if n.final is not None:
            out += [ind + "\t/* finally */ {"] + self.block_lines(n.final, ind + "\t\t") + [ind + "\t}"]
        out.append(ind + "\tif (%s_pass)" % t)
        out.append(ind + "\t\tas3_throw(%s.error);" % t)
        out.append(ind + "}")
        return out

    def has_try(self, node):
        found = []

        def walk(x):
            if found:
                return
            if isinstance(x, Node):
                if x.kind in ("FunctionExpr", "LocalFunction"):
                    return
                if x.kind == "Try":
                    found.append(x)
                    return
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(node)
        return bool(found)

    def s_LocalFunction(self, n, ind):
        return []  # made at the start of the function (setup_env): AS3 hoists function declarations

    # ------------------------------------------------------------ closures
    # AS3 functions are closures: a function expression or a local function sees the variables of the
    # functions around it (alive after they return) and the method's object. ax3 and as3-js leave
    # that to Haxe / JS. In C (closure conversion): every function that contains such functions gets
    # an environment struct on the heap (`_env`) holding the variables they use (and `self`, and `up`:
    # the environment around it); the variables live only there, for the function and its closures
    # alike. A nested function is a C function whose first argument is that environment (`_penv`),
    # plus a thunk for any_callv; its value is any_fn3(_env, fn, thunk). A typed nested function
    # (function (a:FlxObject, b:FlxObject):Boolean) has the C shape of an engine callback as well.

    @staticmethod
    def nested_functions(roots):
        """Function nodes of the function expressions / local functions in roots (not inside them)"""
        found = []

        def walk(x):
            if isinstance(x, Node):
                if x.kind in ("FunctionExpr", "LocalFunction"):
                    found.append(x.function)
                    return
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        for r in roots:
            walk(r)
        return found

    @staticmethod
    def used_names(fnode):
        """names a nested function may take from outside: every Name inside it (at any depth) minus
        the names it or its own nested functions declare (parameters, var, local function names)"""
        used, own = set(), set()

        def walk(x):
            if isinstance(x, Node):
                if x.kind == "Name":
                    used.add(x.name)
                elif x.kind == "VarDecl":
                    for name, typ, init in x.decls:
                        own.add(name)
                elif x.kind == "Function":
                    for p in x.params:
                        own.add(p.name)
                    if x.name:
                        own.add(x.name)
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(fnode.params)
        walk(fnode.body)
        for p in fnode.params:
            own.add(p.name)
        return used - own

    def setup_env(self, cname, roots, params, penv_type):
        """the environment of a function that contains closures: -> C lines for the start of its body"""
        nested = self.nested_functions(roots)
        if not nested:
            self.env = None
            return []
        used = set()
        for f in nested:
            used |= self.used_names(f)
        local_fns = [f for f in nested if f.name and self.is_local_function(roots, f)]
        mine = OrderedDict()  # name -> AS3 type, of this function's own variables that closures use
        for (pn, pt, pd, rest) in params:
            if pn in used:
                mine[pn] = "Array" if rest else pt
        for name, variants in list(self.fn_locals.items()):
            if name in used and name not in mine:
                mine[name] = variants[0][0]
        for f in local_fns:
            if f.name in used:
                mine[f.name] = "Function"
        # a catch variable a closure uses lives in the environment too (code scan KS-21: `catch (e) {
        # return function() { return e.message; } }` was "unknown name e")
        for name, typ in self.catch_vars(roots):
            if name in used and name not in mine:
                mine[name] = typ
        etype = "%s_env" % cname
        fields = ["\t%s *up;" % penv_type if penv_type else "\tvoid *up;"]
        if not self.fn_static:
            fields.append("\t%s *self;" % self.cls.name)
        for name, typ in mine.items():
            ct = self.ctype(typ)
            fields.append("\t%s%s%s;" % (ct, "" if ct.endswith("*") else " ", cid(name)))
        self.nested_decls += ["typedef struct %s %s;" % (etype, etype), "struct %s {" % etype] + fields + ["};"]
        self.env = {"type": etype}
        lines = ["\t%s *_env = as3_alloc_obj(sizeof *_env);" % etype, "\t_env->up = %s;" % ("_penv" if penv_type else "NULL")]
        if not self.fn_static:
            lines.append("\t_env->self = self;")
        param_names = {p[0] for p in params}
        for name, typ in mine.items():
            text = "_env->%s" % cid(name)
            self.captured_map[name] = (typ, text)
            if name in param_names:
                lines.append("\t%s = %s;" % (text, cid(name)))
                self.scopes[0][name] = (typ, text)
            elif name in self.fn_locals:
                del self.fn_locals[name]
                self.scopes[0][name] = (typ, text)
                lines.append("\t%s = %s;" % (text, self.default_value(typ)))
            else:
                self.scopes[0][name] = (typ, text)
        # local functions exist from the start of the function (AS3 hoists them)
        for f in local_fns:
            fcname, thunk = self.emit_nested(f)
            if f.name not in self.captured_map:
                self.declare(f.name, "Function")
            target = self.lookup_local(f.name)[1]
            lines.append("\t%s = any_fn4(_env, (void *)%s, %s, %d);" % (target, fcname, thunk, self.fn_length(f)))
        return lines

    def catch_type(self, typ):
        """the AS3 type of a catch variable (s_Try): its class or primitive type, else untyped"""
        if typ in ("*", "Object", None):
            return "*"
        if typ in PRIM_CT or (typ in self.w.classes and not self.w.classes[typ].builtin):
            return typ
        return "*"

    def catch_vars(self, roots):
        """(name, AS3 type) of the catch variables of these statements, not inside nested functions"""
        found = OrderedDict()

        def walk(x):
            if isinstance(x, Node):
                if x.kind in ("FunctionExpr", "LocalFunction"):
                    return
                if x.kind == "Try":
                    for (name, typ, _block) in x.catches:
                        ct = self.catch_type(typ)
                        found[name] = ct if found.get(name, ct) == ct else "*"
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(roots)
        return list(found.items())

    @staticmethod
    def is_local_function(roots, fnode):
        found = []

        def walk(x):
            if isinstance(x, Node):
                if x.kind == "LocalFunction" and x.function is fnode:
                    found.append(1)
                    return
                if x.kind == "FunctionExpr":
                    return
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        for r in roots:
            walk(r)
        return bool(found)

    CTX = ("fn", "fn_body", "fn_static", "fn_rtype", "fn_rct", "fn_locals", "hoisted", "tmp", "memo", "in_condition", "ctl",
           "scopes", "pre", "captured_map", "env", "outer_names", "tracing", "nested_this", "seq_stack", "self_fn")

    @staticmethod
    def fn_length(fnode):
        """Function.length: the declared parameters without ...rest"""
        return len([p for p in fnode.params if not p.rest])

    def owned_string(self, name, te):
        """`name += ...` may grow its string in place (AS3_CAT_OWN, as3/as3.h): a local of this function
        (not captured: no _env->), and every use of it in the function is `name = ...`, `name += ...` or
        `return name`. Its string then never reaches anyone else while it grows. Flixel's
        FlxTilemap.arrayToCSV builds a level map tile by tile with `csv += ", " + index`: each step copied
        the whole string so far, Robot Wants Kitty ~940 MB in one frame, out of memory on the 3DS
        (2026-11-21). Not in a function with try (a longjmp could leave the length behind)."""
        body = getattr(self, "fn_body", None)
        if body is None or not re.match(r"^[A-Za-z_]\w*$", te.c) or self.has_try(body):
            return False
        key = (id(body), name)
        cache = self.__dict__.setdefault("owned_cache", {})
        if key in cache:
            return cache[key]
        ok = [True]

        def walk(x, parent, field, nested):
            if not ok[0]:
                return
            if isinstance(x, Node):
                inner = nested or x.kind in ("FunctionExpr", "LocalFunction")
                if x.kind == "Name" and getattr(x, "name", None) == name:
                    allowed = not nested and parent is not None and (
                        (parent.kind == "Assign" and field == "target" and parent.op in ("=", "+=")) or
                        (parent.kind == "Return" and field == "value"))
                    if not allowed:
                        ok[0] = False
                    return
                for k, v in x.__dict__.items():
                    walk(v, x, k, inner)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v, parent, field, nested)
        walk(body, None, None, False)
        cache[key] = ok[0]
        return ok[0]

    def string_own(self, cname):
        """the companion of a local grown by AS3_CAT_OWN: its block and length (declared once a function)"""
        own = cname + "_own"
        decl = "As3StrOwn %s = {0};" % own
        if decl not in self.hoisted:
            self.hoisted.append(decl)
        return own

    @staticmethod
    def uses_own(body, kind, name=None):
        """does the function body itself (not a function nested in it) use a node of this kind
        (`This`), or the Name `name` (`arguments`)?"""
        found = []

        def walk(x):
            if found:
                return
            if isinstance(x, Node):
                if x.kind in ("FunctionExpr", "LocalFunction"):
                    return
                if x.kind == kind and (name is None or getattr(x, "name", None) == name):
                    found.append(1)
                    return
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(body)
        return bool(found)

    def arguments_lines(self, body, params, name=None):
        """`arguments` used in the body: an Array of the arguments the caller passed (AVM2): the declared
        parameters up to as3_argc (the C caller fills every default in; the call sets as3_argc, see
        argc_set) and the ...rest items. A method of a name some other class reads `arguments` in only
        resets as3_argc (a virtual call sets it for whichever override runs)."""
        if body is None or any(p[0] == "arguments" for p in params) or "arguments" in self.fn_locals \
                or not self.uses_own(body, "Name", "arguments"):
            return ["\tas3_argc = -1, as3_argv = NULL;"] if name is not None and name in self.args_names() else []
        fixed = [self.conv(E(cid(pn), pt, None), "*", "Any") for (pn, pt, pd, rest) in params if not rest]
        rest = [cid(pn) for (pn, pt, pd, r) in params if r]
        lst = "LIST(%s)" % ", ".join(fixed) if fixed else "List_new()"
        self.scopes[0]["arguments"] = ("Array", "arguments")
        lines = ["\tint32_t _argc = as3_argc;", "\tconst Any *_argv = as3_argv;", "\tas3_argc = -1, as3_argv = NULL;",
                 "\tAs3List *arguments = %s;" % lst]
        if any(pd is not None for (pn, pt, pd, r) in params if not r):
            # left-out parameters with a default are not in `arguments` (arguments.length counts the passed ones)
            lines.append("\tif (_argc >= 0 && _argc < %d) List_setLength(arguments, (uint32_t)_argc, ANY_UNDEF);" % len(fixed))
        else:
            lines.append("\t(void)_argc;")
        if rest:
            lines += ["\t(void)_argv;", "\targuments = List_concat(arguments, any_obj(%s));" % rest[0]]
        else:
            lines += ["\tfor (int32_t _a = %d; _argv != NULL && _a < _argc; _a++) {" % len(fixed), "\t\tList_push(arguments, _argv[_a]);", "\t}"]
        return lines

    def args_names(self):
        """names of the methods of the program (not the engine's or the library's C) that read `arguments`"""
        names = getattr(self.w, "_args_names", None)
        if names is None:
            names = set()
            for ci in self.w.classes.values():
                if ci.builtin:
                    continue
                for mname, m in getattr(ci, "members", {}).items():
                    node = getattr(m, "node", None)
                    body = getattr(node, "body", None) if node is not None else None
                    if body is not None and m.kind == "method" and self.uses_own(body, "Name", "arguments"):
                        names.add(mname)
            self.w._args_names = names
        return names

    def argc_needed(self, m):
        owner = getattr(m, "owner", None)
        return owner is not None and not owner.builtin and getattr(m, "name", None) in self.args_names()

    def argc_set(self, e, count):
        """the call e sets as3_argc = count right before it runs (its arguments are in temporaries
        already: call_args order_all)"""
        if self.seq_stack:
            self.seq_stack[-1].append("as3_argc = %d" % count)
            return e
        return E("(as3_argc = %d, %s)" % (count, e.c), e.t, e.ct)

    def emit_nested(self, fnode):
        """a function expression / local function -> (C function name, thunk name); its code goes to
        self.nested_decls (prototype) and self.nested_defs (body)"""
        saved = {k: getattr(self, k, None) for k in self.CTX}
        penv = self.env["type"] if self.env else None
        visible = {}
        for sc in saved["scopes"] or []:
            for name, (typ, text) in sc.items():
                if text.startswith("_env->") or text.startswith("_penv->"):
                    visible[name] = (typ, text)
        self.nested_uid += 1
        cname = "%s_fn%d" % (self.cls.name, self.nested_uid)
        self.self_fn = (cname, self.fn_length(fnode))
        try:
            params = [(p.name, p.type or "*", p.default, p.rest) for p in fnode.params]
            rtype = fnode.rtype or "*"
            self.fn_rtype = "void" if rtype == "void" else rtype
            self.fn_rct = self.ctype(self.fn_rtype)
            self.fn_locals, self.hoisted, self.tmp, self.memo = OrderedDict(), [], 0, {}
            self.fn_body = fnode.body
            self.in_condition, self.ctl, self.pre, self.tracing, self.seq_stack = False, [], [], False, []
            self.captured_map, self.env = {}, None
            self.scopes = [{}]
            for name, (typ, text) in visible.items():
                # one environment further out: _env (of the outer function) is our _penv, its _penv our _penv->up
                if text.startswith("_penv->"):
                    text = "_penv->up->" + text[len("_penv->"):]
                else:
                    text = "_penv->" + text[len("_env->"):]
                self.scopes[0][name] = (typ, text)
            self.outer_names = set(visible)
            for (pn, pt, pd, rest) in params:
                self.scopes[0][pn] = ("Array" if rest else pt, cid(pn))
            self.hoist_vars(fnode.body)
            self.nested_this = self.uses_own(fnode.body, "This")
            body = self.arguments_lines(fnode.body, params)
            body += self.setup_env(cname, [fnode.body], params, penv)
            if not self.fn_static and penv:
                body.insert(0, "\t%s *self = _penv->self;" % self.cls.name)
                body.insert(1, "\t(void)self;")
            body += self.block_lines(fnode.body, "\t")
            body += self.end_return()
            vol = "volatile " if self.has_try(fnode.body) else ""
            decls = []
            for name, variants in self.fn_locals.items():
                for typ, vc in variants:
                    ct = self.ctype(typ)
                    v = vol if ct not in VALUE_STRUCTS else ""
                    decls.append("\t%s%s%s%s = %s;" % (ct, " " if not ct.endswith("*") else "", v, vc,
                                                       self.default_value(typ) if ct not in VALUE_STRUCTS else "{0}"))
            decls += ["\t" + h for h in self.hoisted]
            plist = ["%s *_penv" % penv if penv else "void *_penv"]
            uses_this = self.nested_this
            if uses_this:
                plist.append("Any _this")
            for (pn, pt, pd, rest) in params:
                ct = "As3List *" if rest else self.ctype(pt)
                plist.append(ct + ("" if ct.endswith("*") else " ") + cid(pn))
            rct = self.fn_rct
            head = "static %s%s%s(%s)" % (rct, "" if rct.endswith("*") else " ", cname, ", ".join(plist))
            self.nested_decls.append(head + ";")
            fn_lines = [head, "{", "\t(void)_penv;"] + decls + body
            if rct != "void":
                fn_lines.append("\treturn %s;" % self.default_value(self.fn_rtype))
            fn_lines += ["}", ""]
            # the thunk: any_callv(f, argc, argv) -> the typed function
            thunk = cname + "_thunk"
            self.pre, self.scopes = [], [{}]
            args = ["_penv"] + (["_this"] if uses_this else [])
            for i, (pn, pt, pd, rest) in enumerate(params):
                if rest:
                    args.append("List_of((uint32_t)(argc > %d ? argc - %d : 0), argv + %d)" % (i, i, i))
                    break
                ct = self.ctype(pt)
                val = self.conv(E("argv[%d]" % i, "*", "Any"), pt, ct)
                dflt = None
                if pd is not None:
                    try:
                        dflt = self.conv(self.expr(pd) if isinstance(pd, Node) else self.default_text(pd, pt), pt, ct)
                    except Exception:
                        dflt = None
                if dflt is None or "AS2C_TODO" in dflt:
                    dflt = self.conv(E("ANY_UNDEF", "*", "Any"), pt, ct)
                args.append("(argc > %d ? %s : %s)" % (i, val, dflt))
            call = "%s(%s)" % (cname, ", ".join(args))
            th = ["static Any %s(void *_penv, int argc, const Any *argv)" % thunk, "{", "\t(void)argc, (void)argv;"]
            if self.uses_own(fnode.body, "Name", "arguments"):
                th.append("\tas3_argc = argc, as3_argv = argv; /* arguments (arguments_lines) */")
            if uses_this:
                th.append("\tAny _this = as3_take_this();")
            if rct == "void":
                th += ["\t%s;" % call, "\treturn ANY_UNDEF;"]
            else:
                th.append("\treturn %s;" % self.conv(E(call, self.fn_rtype, rct), "*", "Any"))
            th += ["}", ""]
            self.nested_decls.append("static Any %s(void *_penv, int argc, const Any *argv);" % thunk)
            self.nested_defs += fn_lines + th
            return cname, thunk
        finally:
            for k, v in saved.items():
                setattr(self, k, v)

    # ------------------------------------------------------------ classes
    def class_embed_lines(self, ci):
        """[Embed(source="...")] on a class (the asset classes of a compiled SWF, as FFDec writes them:
        `class X_ImgFoo extends BitmapAsset`): the Flex compiler fills the asset in the constructor; here
        the picture becomes its bitmapData, a sound is loaded into it (Sound.loadEmbedded)"""
        meta = [mt for mt in (getattr(ci.node, "meta", None) or []) if mt.name == "Embed"]
        if not meta:
            return []
        source = meta[0].args.get("source") or meta[0].args.get("")
        if not source:
            return []
        path = self.embed_path(ci, source.lstrip("/")) if source.startswith("/") else self.embed_path(ci, source)
        if source.startswith("/"):
            path = self.real_case(source.lstrip("/"))
        ext = path.rsplit(".", 1)[-1].lower()
        if ext in ("png", "jpg", "jpeg", "gif") and self.w.find(ci.name, "bitmapData") is not None:
            owner = self.w.find(ci.name, "bitmapData").owner.name
            return ["\t((%s *)self)->bitmapData = Embed_bitmapData(%s);" % (owner, cstr(path))]
        if ext in ("png", "jpg", "jpeg", "gif") and self.is_array_sub(ci.name, "BitmapData"):
            # `class FlxLoaderPlay extends BitmapData` with [Embed]: the picture, whatever size the
            # constructor was given (Flash does the same)
            return ["\tBitmapData_fromEmbed((BitmapData *)self, %s);" % cstr(path)]
        if self.is_array_sub(ci.name, "ByteArray"):
            return ["\tAs3Bytes_loadEmbedded((As3Bytes *)self, %s);" % cstr(path)]
        if ext in ("mp3", "wav") and self.w.find(ci.name, "loadEmbedded") is not None:
            owner = self.w.find(ci.name, "loadEmbedded").owner.name
            return ["\t%s_loadEmbedded((%s *)self, %s);" % (owner, owner, cstr(path))]
        if ext == "swf":
            # a movie embedded in the SWF (a sponsor intro): the console cannot play SWF frames, the asset
            # stays an empty MovieClip (as flash.display.Loader gives for a SWF, tools/as2c/lib)
            return ["\t/* embedded movie %s: an empty MovieClip on the console */" % path]
        if ext in ("ttf", "otf"):
            # a font: its glyphs are made by the asset step (tools/port.py convert_font) under its fontName
            return ["\t/* embedded font %s */" % path]
        return ["\t/* %s */" % self.todo(ci.node, "embedded %s asset class %s" % (ext, ci.name))]

    def embed_path(self, ci, source):
        base = os.path.dirname(ci.file.rel)
        path = os.path.normpath(os.path.join(base, source)).replace("\\", "/")
        path = self.real_case(path)
        # a file above the sources ([Embed(source="../../sfx/dustpoof.mp3")]: Anodyne keeps its sounds
        # next to src/): "_up" for each "..", the name tools/port.py assets packs it under. Before, the
        # name kept its "..", nothing was packed and the game had no sound at all (2026-11-21).
        parts = path.split("/")
        k = 0
        while k < len(parts) and parts[k] == "..":
            parts[k] = "_up"
            k += 1
        return "/".join(parts)

    def real_case(self, path):
        """the path with the letter case the file really has. Windows and the Flash compiler do not
        care ([Embed(source="csv/Bedroom_BG.csv")] finds BEDROOM_BG.csv); the 3DS file system does."""
        parts = path.split("/")
        here = str(self.src_root)
        out = []
        for i, part in enumerate(parts):
            if part in ("..", "."):
                out.append(part)
                here = os.path.normpath(os.path.join(here, part))
                continue
            try:
                names = os.listdir(here)
            except OSError:
                return "/".join(out + parts[i:])  # outside the sources (not packed): keep it
            if part not in names:
                match = [n for n in names if n.lower() == part.lower()]
                if match:
                    self.case_fixes.append("%s -> %s" % ("/".join(parts), "/".join(out + [match[0]] + parts[i + 1:])))
                    part = match[0]
            out.append(part)
            here = os.path.join(here, part)
        return "/".join(out)

    def fn_cname(self, ci, m):
        cn = ci.name
        if m.name == "$ctor":
            return "%s_ctor" % cn
        twin = "_static" if getattr(m, "static_twin", False) else ""  # model.add_member
        if m.kind == "get":
            return "%s_get_%s%s" % (cn, m.name, twin)
        if m.kind == "set":
            return "%s_set_%s%s" % (cn, m.name[:-1], twin)
        return "%s_%s%s" % (cn, m.name, twin)

    def fn_signature(self, ci, m, names=True, volatile=False):
        """volatile: the parameters are volatile (a function with try: setjmp/longjmp, see emit_function)"""
        params = []
        if not m.static:
            params.append("%s *self" % ci.name)
        for (pn, pt, pd, rest) in (m.params or []):
            ct = "As3List *" if rest else self.ctype(pt)
            v = "volatile " if volatile and ct not in VALUE_STRUCTS else ""
            params.append((ct + ("" if ct.endswith("*") else " ") + v + cid(pn)) if names else ct)
        rct = "void" if m.name == "$ctor" or m.kind == "set" else self.ctype(m.type)
        return rct, "%s(%s)" % (self.fn_cname(ci, m), ", ".join(params) if params else "void")

    def emit_function(self, ci, m):
        self.fn = m
        self.fn_body = m.node.body if m.node is not None else None
        self.fn_static = m.static
        self.fn_rtype = "void" if m.name == "$ctor" or m.kind == "set" else m.type
        self.fn_rct = self.ctype(self.fn_rtype)
        self.fn_locals = OrderedDict()
        self.hoisted = []
        self.tmp = 0
        self.memo = {}
        self.in_condition = False
        self.ctl = []  # loops, switches and try bodies around the current statement (try_leaves)
        self.scopes = [{}]
        for (pn, pt, pd, rest) in (m.params or []):
            self.scopes[0][pn] = ("Array" if rest else pt, cid(pn))
        self.captured_map, self.env, self.outer_names = {}, None, set()
        self.nested_this = False
        if m.node is not None and m.node.body is not None:
            self.hoist_vars(m.node.body)
        # setjmp/longjmp (s_Try): a parameter changed in the try body and read after the jump is volatile too, as
        # the locals below (C leaves it undefined otherwise, seen with optimization: audit AUD-006, T_AuditOrder).
        # (A qualifier on a parameter is not part of the function's type: the prototypes stay as they are.)
        rct, sig = self.fn_signature(ci, m, volatile=m.node is not None and m.node.body is not None and self.has_try(m.node.body))
        node = m.node
        body = []
        if node is not None and node.body is not None:
            body += self.arguments_lines(node.body, m.params, m.name)
            roots = [node.body] + ([f.node.init for f in ci.members.values() if m.name == "$ctor" and f.kind == "field"
                                    and not f.static and f.node is not None and getattr(f.node, "init", None) is not None])
            body += self.setup_env(self.fn_cname(ci, m), roots, m.params, None)
        if m.name == "$ctor":
            if not getattr(ci, "lib", False):
                body += self.field_inits(ci, slots=False)
            has_super = self.calls_super(node.body)
            parent = ci.extends
            if not has_super and parent and parent in self.w.classes and parent != "Object":
                # AS3 calls super() itself when a constructor does not: the same call as a written super()
                # (a built-in parent such as Array or ByteArray has its own rule there)
                self.pre = []
                call = self.expr(Node("Call", node.line, callee=Node("Super", node.line), args=[]))
                body += ["\t" + p for p in self.pre]
                body.append("\t%s;" % call.c)
        self.tracing = self.fn_cname(ci, m) in getattr(self, "trace", ())
        body += self.block_lines(node.body, "\t")
        if node is not None and node.body is not None:
            body += self.end_return()
        self.tracing = False
        if m.name == "$ctor":
            body += self.class_embed_lines(ci)
        body = [self.push_rect(line) if "any_rect(Rectangle_alloc(" in line else line for line in body]
        if any("Xml_child" in line for line in body):
            body = [self.xml_lists(line) for line in body]
            text = "\n".join(body)
            self.hoisted = [h for h in self.hoisted if not (g := re.search(r"\b(_t\d+);$", h)) or re.search(r"\b%s\b" % g.group(1), text)]
        siteDecls, body = self.site_caches(body)
        decls = list(siteDecls)
        # setjmp/longjmp (s_Try): a local changed in the try body and read after the jump must not live
        # only in a register
        vol = "volatile " if node is not None and node.body is not None and self.has_try(node.body) else ""
        for name, variants in self.fn_locals.items():
            for typ, cname in variants:
                ct = self.ctype(typ)
                v = vol if ct not in VALUE_STRUCTS else ""
                decls.append("\t%s%s%s%s = %s;" % (ct, " " if not ct.endswith("*") else "", v, cname, self.default_value(typ) if ct not in VALUE_STRUCTS else "{0}"))
        decls += ["\t" + h for h in self.hoisted]
        if not m.static and m.name != "$ctor" and "self" in sig:
            # a method called on null (obj.f() with obj null): Flash throws TypeError #1009
            decls.append("\tAS3_SELF(self);")
        head = "%s%s%s" % (rct, "" if rct.endswith("*") else " ", sig)
        return [head, "{"] + decls + body + ["}", ""]

    def calls_super(self, block):
        found = []

        def walk(x):
            if isinstance(x, Node):
                if x.kind == "Call" and x.callee.kind == "Super":
                    found.append(1)
                for v in x.__dict__.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(block)
        return bool(found)

    def lib_fields_function(self, ci):
        """X_fields(self) of a library class (flash.display.DisplayObjectContainer...): its field
        initialisers. They stand for the Flash Player's native classes, whose objects are complete as
        soon as they exist: a game's constructor may use them before super() (Snailiad's Preloader:
        addChild(bg); ... super()). Every X_new runs the X_fields of its library ancestors first."""
        self.fn = None
        self.fn_static = False
        self.fn_rtype, self.fn_rct = "void", "void"
        self.fn_locals = OrderedDict()
        self.hoisted = []
        self.tmp = 0
        self.memo = {}
        self.in_condition = False
        self.ctl = []
        self.scopes = [{}]
        self.captured_map, self.env, self.outer_names = {}, None, set()
        body = self.field_inits(ci)
        decls = ["\t" + h for h in self.hoisted]
        return ["/* the field initialisers of a library class: run by every X_new before the constructors */",
                "void %s_fields(%s *self)" % (ci.name, ci.name), "{"] + decls + body + ["}", ""]

    def lib_ancestors(self, ci):
        """the library classes among ci and its ancestors, the root first (their X_fields)"""
        out = []
        for a in self.w.chain(ci.name):
            if getattr(a, "lib", False) and not a.builtin and not a.engine and not a.interface:
                out.append(a.name)
        return list(reversed(out))

    def slot_default(self, m):
        """C text of an instance field's value when the object is made, or None: in AVM2 a field without an
        initialiser or with a literal one has that value from the start (the slot's default), before any
        constructor runs; only the other initialisers run in the class's constructor. "" = nothing to set
        (the zeroed memory is the value)."""
        if m.node.init is None:
            dv = self.default_value(m.type)
            return "" if dv in ("NULL", "0", "false", "ANY_UNDEF") else dv
        k = self.const_init(m.node.init)
        if k is None:
            return None
        return self.conv(k, m.type)

    def slot_defaults(self, ci):
        """X_new: the slot defaults of ci and its translated ancestors (the root first), so a subclass's
        initialiser or its code before super() sees the parent's constant values (y = x + 1 read 0), and the
        parent's constructor does not set them again over what the subclass wrote (audit AUD-029, T_AuditInit)"""
        out = []
        for a in reversed(self.w.chain(ci.name)):
            if getattr(a, "lib", False) or a.builtin or a.engine or a.interface:
                continue
            for m in a.members.values():
                if m.kind != "field" or m.static or m.embed:
                    continue
                v = self.slot_default(m)
                if v:
                    out.append("\t%s;" % self.wb_assign("self->%s" % fcid(m), self.ctype(m.type), v))
        return out

    def field_inits(self, ci, slots=True):
        """instance field initialisers: they run before the constructor body. slots=False: without the
        slot defaults (X_new sets those: slot_defaults)"""
        out = []
        self.pre = []
        for m in ci.members.values():
            if m.kind != "field" or m.static or m.embed:
                continue
            if not slots and self.slot_default(m) is not None:
                continue
            if m.node.init is not None:
                e = self.expr(m.node.init)
                out += self.with_pre("\t", "\t%s;" % self.wb_assign("self->%s" % fcid(m), self.ctype(m.type), self.conv(e, m.type)))
            elif m.type == "Number":
                out.append("\tself->%s = NAN;" % fcid(m))
            elif self.ctype(m.type) == "Any":
                out.append("\tself->%s = %s;" % (fcid(m), self.default_value(m.type)))
        return out

    def const_init(self, node):
        """C constant text of a literal initialiser, or None"""
        if node is None:
            return None
        if node.kind in ("Num", "Str", "True", "False", "Null"):
            return self.expr(node)
        if node.kind == "Unary" and node.op == "-" and node.value.kind == "Num":
            return self.expr(node)
        return None

    # ---- static initialisers: AS3 initialises a class before its first use. A class whose statics are
    # computed at run time gets a guard (X_inited), runs its parent's first, and is initialised when code
    # first reaches it: a static field, a static method, `new X`. (Before: all in name order at start,
    # so A's initialiser could read B's statics before B's ran.)
    CONST_TEXT = re.compile(r'^(-?[\w\.]+u?|\(-[\w\.]+\)|".*"|NULL|true|false)$')

    def static_is_const(self, m):
        """is this static field fully set by its C initialiser (no code in X_static_init)?"""
        if m.node is None or m.owner.builtin or m.owner.engine or getattr(m.node, "init", None) is None:
            return True
        k = self.const_init(m.node.init)
        if k is None:
            return False
        try:
            ktext = self.conv(k, m.type)
        except Exception:
            return False
        return self.ctype(m.type) != "Any" and self.CONST_TEXT.match(ktext) is not None

    def needs_static_init(self, ci):
        memo = self.__dict__.setdefault("_needs_init", {})
        if ci.name in memo:
            return memo[ci.name]
        memo[ci.name] = False
        r = False
        if not ci.engine and not ci.builtin and not ci.interface:
            r = "$static" in ci.members or any(m.kind == "field" and m.static and not m.embed and not self.static_is_const(m)
                                              for m in ci.members.values())
            parent = self.w.classes.get(ci.extends) if ci.extends else None
            if parent is not None and self.needs_static_init(parent):
                r = True
        memo[ci.name] = r
        return r

    def init_guard(self, owner_ci):
        """C text that initialises owner first, for code outside it (None when not needed)"""
        if owner_ci is None or owner_ci is self.cls or not self.needs_static_init(owner_ci):
            return None
        return "(%s_inited ? (void)0 : %s_static_init())" % (owner_ci.name, owner_ci.name)

    def emit_statics(self, ci, h, c):
        """the static variables of a class: declarations into h, definitions into c.
        -> (statics, static_init lines, hoisted, locals) for X_static_init"""
        name = ci.name
        statics = [m for m in ci.members.values() if m.kind == "field" and m.static and not m.embed]
        static_init = []
        self.fn_static = True
        self.env, self.captured_map, self.outer_names = None, {}, set()  # a function expression here captures nothing
        self.memo = {}
        self.fn_locals = OrderedDict()
        self.hoisted = []
        self.scopes = [{}]
        self.in_condition = False
        self.pre = []
        for m in statics:
            ct = self.ctype(m.type)
            sp = "" if ct.endswith("*") else " "
            h.append("extern %s%s%s_%s;" % (ct, sp, name, scid(m)))
            k = self.const_init(m.node.init)
            ktext = self.conv(k, m.type) if k is not None else None
            if ktext is not None and ct != "Any" and re.match(r'^(-?[\w\.]+u?|\(-[\w\.]+\)|".*"|NULL|true|false)$', ktext):
                c.append("%s%s%s_%s = %s;" % (ct, sp, name, scid(m), ktext))
            else:
                dv = self.default_value(m.type)
                if dv == "ANY_NULL":
                    dv = "{.tag = ANY_T_NULL}"  # (a constant initialiser at file scope, not a compound literal)
                c.append("%s%s%s_%s%s;" % (ct, sp, name, scid(m), " = " + dv if dv not in ("NULL", "0", "false", "ANY_UNDEF") else ""))
                if m.node.init is not None:
                    e = self.expr(m.node.init)
                    # (its source line: emit_class runs these in order with the class body's statements)
                    static_init.append((m.node.line, self.with_pre("\t", "\t%s_%s = %s;" % (name, scid(m), self.conv(e, m.type)))))
                elif ct == "Any":
                    pass
        static_hoisted = self.hoisted
        static_locals = self.fn_locals
        if statics:
            c.append("")
        return statics, static_init, static_hoisted, static_locals

    def emit_class(self, ci):
        """-> (c_lines, h_lines) for one game class"""
        self.cls = ci
        self.comments = ci.file.comments if hasattr(ci.file, "comments") else []
        self.cpos = 0
        w = self.w
        name = ci.name
        parent = ci.extends if ci.extends in w.classes else None
        h, c = [], []
        hm = self.h_macros
        c.append("/* %s (translated by as2c: do not edit, fix the tool) */" % ci.file.rel)
        c.append('#include "../game.h"')
        c.append("")
        # function expressions and local functions (closures): their environment structs and prototypes
        # go here, their bodies at the end (emit_nested)
        self.nested_decls, self.nested_defs, self.nested_uid = [], [], 0
        nested_at = len(c)
        h.append("/* ---- %s ---- */" % ci.file.rel)
        # embeds
        for m in ci.members.values():
            if m.kind == "field" and m.embed:
                if ci.interface:
                    hm.append("#define %s_%s %s" % (name, scid(m), cstr(self.embed_path(ci, m.embed[0]))))
                else:
                    # one array per embed: `cls == SomeClass.Embedded` compares addresses, and two copies
                    # of the same string literal need not have the same address
                    hm.append("extern const char %s_%s[];" % (name, scid(m)))
                    c.append("const char %s_%s[] = %s;" % (name, scid(m), cstr(self.embed_path(ci, m.embed[0]))))
        if ci.interface:
            return [], h
        # struct
        fields_macro = "%s_FIELDS" % name.upper()
        parent_macro = "%s_FIELDS" % parent.upper() if parent and parent != "Object" else "AS3_OBJECT_FIELDS"
        own = [m for m in ci.members.values() if m.kind == "field" and not m.static and not m.embed]
        # a `dynamic` class: the properties added at run time (dyn_set on a name the class does not
        # declare) live in a dictionary of the object (as3rt.c dyn_props; offset in the reflection table)
        own_c = [("struct As3Dict *", "_dyn")] if self.has_dyn_slot(ci) and not self.has_dyn_slot(w.classes.get(parent)) else []
        own_c += [(self.ctype(m.type), fcid(m)) for m in own]
        hm.append("#define %s \\" % fields_macro)
        hm.append("\t%s%s" % (parent_macro, " \\" if own_c else ""))
        for k, (ct, fname) in enumerate(own_c):
            hm.append("\t%s%s%s;%s" % (ct, "" if ct.endswith("*") else " ", fname, " \\" if k < len(own_c) - 1 else ""))
        h.append("struct %s {" % name)
        h.append("\t%s" % fields_macro)
        h.append("};")
        h.append("extern const As3Class %s_class;" % name)
        statics, static_init, static_hoisted, static_locals = self.emit_statics(ci, h, c)
        # prototypes
        methods = [m for m in ci.members.values() if m.kind in ("method", "get", "set") and m.node.body is not None and m.name != "$static"]
        ctor = ci.members.get("$ctor")
        if ctor is None:
            from model import Member
            ctor = Member(ci, "$ctor", "method", "void", False, Node("Function", ci.node.line, name=name, params=[], rtype="void",
                          body=Node("Block", ci.node.line, body=[], end_line=ci.node.line), mods=set(), meta=[], accessor=None))
            ctor.params = []
            methods.insert(0, ctor)
        nparams = ", ".join((lambda ct, pn: ct + ("" if ct.endswith("*") else " ") + cid(pn))("As3List *" if rest else self.ctype(pt), pn) for (pn, pt, pd, rest) in ctor.params)
        h.append("%s *%s_new(%s);" % (name, name, nparams or "void"))
        for m in methods:
            rct, sig = self.fn_signature(ci, m)
            h.append("%s%s%s;" % (rct, "" if rct.endswith("*") else " ", sig))
        h.append("void %s_static_init(void);" % name)
        # class object
        construct = "(void *(*)(void))%s_new" % name if not ctor.params else "NULL"
        gvt = self.gvt_init(ci)
        if gvt:
            c.append("static const GameVT %s_gvt = {" % name)
            c += ["\t%s," % g for g in gvt]
            c.append("};")
        c.append("const As3Class %s_class = {" % name)
        # the class's AS3 name (getDefinitionByName("main"), getQualifiedClassName), not the C key of a
        # renamed class (main_, flash_ui_Mouse)
        as3name = getattr(ci.node, "simple", None) or name
        c.append("\t%s, %s, %s," % (cstr(as3name), "&%s_class" % parent if parent and parent != "Object" else "NULL", construct))
        if gvt:
            c.append("\t.gvt = &%s_gvt," % name)
        c.append("};")
        c.append("")
        # new
        c.append("%s *%s_new(%s)" % (name, name, nparams or "void"))
        c.append("{")
        if self.needs_static_init(ci):
            c.append("\tif (!%s_inited)" % name)
            c.append("\t\t%s_static_init();" % name)
        # as3_alloc_obj: may be young (as3gc.c the nursery); every store into it goes through AS3_STORE_WB*
        c.append("\t%s *self = as3_alloc_obj(sizeof *self);" % name)
        c.append("\tself->klass = &%s_class;" % name)
        for a in self.lib_ancestors(ci):  # the library's (native) part of the object first
            c.append("\t%s_fields((%s *)self);" % (a, a))
        c += self.slot_defaults(ci)
        c.append("\t%s_ctor(%s);" % (name, ", ".join(["self"] + [cid(p[0]) for p in ctor.params])))
        c.append("\treturn self;")
        c.append("}")
        c.append("")
        for m in methods:
            self.cpos = self.comment_pos(m.node.line)
            c += self.comments_before_fn(m.node.line)
            c += self.emit_function(ci, m)
        if getattr(ci, "lib", False):
            h.append("void %s_fields(%s *self);" % (name, name))
            c += self.lib_fields_function(ci)
        # static init
        if self.needs_static_init(ci):
            h.append("extern bool %s_inited;" % name)
            c.append("bool %s_inited;" % name)
        c.append("void %s_static_init(void)" % name)
        c.append("{")
        if self.needs_static_init(ci):
            c += ["\tif (%s_inited)" % name, "\t\treturn;", "\t%s_inited = true;" % name]
            if parent and self.needs_static_init(w.classes[parent]):
                c.append("\t%s_static_init();" % parent)
        for nm, variants in static_locals.items():
            for typ, cn in variants:
                c.append("\t%s %s;" % (self.ctype(typ), cn))
        c += ["\t" + x for x in static_hoisted]
        # the static variables' initialisers and the statements of the class body (parse.static_statement) run
        # in source order: `static var a = 1; { a = 5; } static var b = a;` gives b 5. They all ran after
        # every initialiser (b was 1: code scan KS-24). The statements stay one function unless an
        # initialiser lies between them (the class body is one scope in AS3: a local of one block is seen
        # by the next).
        st = ci.members.get("$static")
        stmts = list(st.node.body.body) if st is not None and st.node is not None and st.node.body is not None else []
        chunks = []  # [statement, ...] per function, each called in its place
        events = sorted([(ln, 0, lines) for ln, lines in static_init] + [(s.line, 1, s) for s in stmts], key=lambda e: e[:2])
        pending = None
        for ln, kind, x in events:
            if kind == 0:
                pending = None
                c += x
            else:
                if pending is None:
                    pending = []
                    chunks.append(pending)
                    c.append("\t%s_static_block%s();" % (name, len(chunks) if len(chunks) > 1 else ""))
                pending.append(x)
        c.append("}")
        for k, chunk in enumerate(chunks):
            node = st.node
            part = copy.copy(st)  # the same member with only this part of the statements
            part.node = Node("Function", node.line, name=node.name, params=[], rtype="void",
                             body=Node("Block", chunk[0].line, body=chunk, end_line=getattr(node.body, "end_line", chunk[-1].line)),
                             mods=node.mods, meta=[], accessor=None)
            lines = self.emit_function(ci, part)
            lines[0] = "static void %s_static_block%s(void)" % (name, k + 1 if k > 0 else "")
            at = c.index("void %s_static_init(void)" % name)
            c[at:at] = ["/* the statements written in the class body (outside any function) */"] + lines
        if self.nested_decls:
            c[nested_at:nested_at] = self.nested_decls + [""]
            c += [""] + self.nested_defs
        return c, h

    def comment_pos(self, line):
        """index of the first comment that belongs to the function starting at `line`"""
        cs = self.comments
        k = 0
        while k < len(cs) and cs[k][0] < line:
            k += 1
        # go back over the comment block directly above the function
        j = k
        last = line
        while j > 0 and cs[j - 1][0] >= last - 1 - cs[j - 1][1].count("\n") - 1 and cs[j - 1][2]:
            last = cs[j - 1][0]
            j -= 1
        self._fn_comments = cs[j:k]
        return k

    def comments_before_fn(self, line):
        out = []
        for (_, text, _) in self._fn_comments:
            out.extend(self.comment_lines(text, ""))
        return out

    def emit_interface_checks(self):
        """`x is I` / `x as I` for each interface I: true for the classes that implement it and their subclasses"""
        h = []
        for ci in sorted(self.w.classes.values(), key=lambda c: c.name):
            if not ci.interface or ci.engine:
                continue
            impl = self.w.implementers(ci.name)
            test = " || ".join("as3_is(o, &%s_class)" % c for c in impl) or "false"
            h.append("/* interface %s: %s */" % (ci.name, ", ".join(impl) or "no class implements it"))
            # the interface as a value (`instanceClass:Class = IEffectInstance`): defined in classes.c
            h.append("extern const As3Class %s_class;" % ci.name)
            h.append("static inline bool as3_is_%s(const void *o) { return o != NULL && (%s); }" % (ci.name, test))
            h.append("static inline %s *as3_as_%s(const void *o) { return as3_is_%s(o) ? (%s *)o : NULL; }" % (ci.name, ci.name, ci.name, ci.name))
        return h

    def gvt_init(self, ci):
        """entries of this class in the game's own virtual table"""
        out = []
        w = self.w
        for (root, mname), slot in self.gslots.items():
            if not w.is_subclass(ci.name, root):
                continue
            m = w.find_instance(ci.name, mname)
            if m is None and mname.endswith("="):
                m = w.find_instance(ci.name, mname[:-1])
                if m is not None and m.kind != "field":
                    m = None
            if m is None or m.owner.engine:
                continue
            if m.kind == "field":
                # an interface getter / setter that the class has as a plain variable (Flex's
                # IFlexDisplayObject.visible is DisplayObject's field): a small function reads / writes it
                out.append(".%s = (void *)%s" % (slot, self.field_thunk(ci, m, slot, w.classes[root].members[mname])))
                continue
            out.append(".%s = (void *)%s" % (slot, self.fn_cname(w.classes[m.owner.name], m)))
        return out

    def field_thunk(self, ci, field, slot, im):
        """static function <Class>__<slot> for gvt_init: the variable `field` behind interface member `im`"""
        name = "%s__%s" % (ci.name, slot)
        owner = field.owner.name
        fct = self.ctype(field.type)
        if im.kind == "set":
            pt = im.params[0][1] if im.params else field.type
            v = self.conv(E("v", pt, self.ctype(pt)), field.type, fct)
            pct = self.ctype(pt)
            self.nested_defs += ["static void %s(void *self, %s%sv)" % (name, pct, "" if pct.endswith("*") else " "),
                                 "{", "\t%s;" % self.wb_assign("((%s *)self)->%s" % (owner, fcid(field)), fct, v), "}"]
        else:
            rct = self.ctype(im.type)
            v = self.conv(E("((%s *)self)->%s" % (owner, fcid(field)), field.type, fct), im.type, rct)
            self.nested_defs += ["static %s%s%s(void *self)" % (rct, "" if rct.endswith("*") else " ", name),
                                 "{", "\treturn %s;" % v, "}"]
        self.nested_decls.append("static %s;" % self.nested_defs[-4].replace("static ", "", 1))
        return name

    def emit_gvt_header(self):
        """GameVT struct and the V_ dispatch functions"""
        h = ["/* ---- virtual methods of the translated classes ---- */",
             "typedef struct GameVT {"]
        if not self.gslots:
            # C refuses an empty struct; a game whose virtual methods are never called through
            # the game's own dispatch table still needs a valid type here
            h.append("\tint _unused;")
        for (root, mname), slot in self.gslots.items():
            h.append("\tvoid *%s;" % slot)
        h.append("} GameVT;")
        h.append("#define GVT(object) ((const GameVT *)((const As3Object *)(object))->klass->gvt)")
        return h

    def emit_gvt_dispatch(self):
        w = self.w
        h = []
        for (root, mname), slot in self.gslots.items():
            rci = w.classes[root]
            m = rci.members.get(mname)
            self.cls = rci
            field = m if m is not None and m.kind == "field" else None
            if m is None and mname.endswith("="):
                field = rci.members.get(mname[:-1])
            if field is not None:
                # the root class has a plain variable that a subclass overrides with a getter / setter
                # (Flash's Event.target is a getter; the library has a field): without an override,
                # the variable itself
                fct = self.ctype(field.type)
                ref = "((%s *)self)->%s" % (root, fcid(field))
                h.append("static inline %s V_%s(void *self%s)" % (
                    "void" if mname.endswith("=") else fct, slot, (", %s%sa0" % (fct, "" if fct.endswith("*") else " ")) if mname.endswith("=") else ""))
                h.append("{")
                h.append("\tconst GameVT *t = GVT(self);")
                if mname.endswith("="):
                    h.append("\tif (t != NULL && t->%s != NULL) { ((void (*)(void *, %s))t->%s)(self, a0); return; }" % (slot, fct, slot))
                    h.append("\t%s = a0;" % ref)
                else:
                    h.append("\tif (t != NULL && t->%s != NULL) return ((%s (*)(void *))t->%s)(self);" % (slot, fct, slot))
                    h.append("\treturn %s;" % ref)
                h.append("}")
                continue
            rct, _ = self.fn_signature(rci, m)
            pts = ["As3List *" if rest else self.ctype(pt) for (pn, pt, pd, rest) in (m.params or [])]
            names = ["a%d" % i for i in range(len(pts))]
            fnptr = "%s (*)(%s)" % (rct, ", ".join(["void *"] + pts))
            decl = ", ".join(["void *self"] + ["%s%s%s" % (t, "" if t.endswith("*") else " ", nm) for t, nm in zip(pts, names)])
            call_args = ", ".join(["self"] + names)
            fallback = "%s(%s)" % (self.fn_cname(rci, m), ", ".join(["(%s *)self" % root] + names))
            if rci.interface:  # an object whose class does not implement it (Flash: a TypeError before the call)
                fallback = "(void)0" if rct == "void" else self.default_value(m.type)
            h.append("static inline %s V_%s(%s)" % (rct, slot, decl))
            h.append("{")
            h.append("\tAS3_SELF(self); /* Flash: TypeError #1009 */")
            h.append("\tconst GameVT *t = GVT(self);")
            ret = "" if rct == "void" else "return "
            h.append("\tif (t != NULL && t->%s != NULL) { %s((%s)t->%s)(%s); %s}" % (slot, ret, fnptr, slot, call_args, "return; " if rct == "void" else ""))
            h.append("\t%s%s;" % (ret, fallback))
            h.append("}")
            if m.kind == "method":
                # the method as a VALUE (obj.method, `create` passed to addEventListener): the override of
                # the object's class, as AS3 binds it (member_ref); through an interface the implementing
                # class's method (none: null)
                h.append("static inline void *VF_%s(const void *self)" % slot)
                h.append("{")
                h.append("\tconst GameVT *t = self != NULL ? GVT(self) : NULL;")
                h.append("\treturn t != NULL && t->%s != NULL ? t->%s : %s;" % (
                    slot, slot, "NULL" if rci.interface else "(void *)" + self.fn_cname(rci, m)))
                h.append("}")
        return h
