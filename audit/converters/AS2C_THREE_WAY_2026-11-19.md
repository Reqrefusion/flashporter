# as2c, ax3 and as3-js side by side (2026-11-19)

What each tool turns an AS3 construct into, and whether that keeps the AS3 meaning.

* **ax3** (innogames/ax3, AS3 -> Haxe): read from its source: `src/ax3/ExprTyper.hx` (types of
  operators), `src/ax3/filters/*.hx` (one rewrite rule per file), `compat/ASCompat.hx` / `ASAny.hx`
  (run-time helpers).
* **as3-js** (johnbrandle/as3-js, AS3 -> JavaScript): read from `sweetrush/core/TranslatorPrototype.as`
  and the run time `_excluded/bootstrap/bootstrap.node.js` (`$es4.$$coerce`, `$$is`, `$$as`, `int()`,
  `uint()`). Arithmetic is plain JS (a double); a typed store goes through `$$coerce`, and `int(v)` is
  `v >> 0`.
* **as2c**: NOT read from the rules but **run**: one probe class with every construct below
  (`T_Probe`), translated, built with the engine (PC, address sanitizer), its trace compared with
  what AS3 prints. The probe is kept in the scratchpad (`T_Probe_full.as`), not in tests/cases yet,
  because 8 of its lines would fail.

## Fixed since (2026-11-19), each with a test whose expected output is what AS3 prints

| Row | Fix | Test |
|---|---|---|
| int / uint arithmetic, `uint > -1`, `-int` | + and - in `int64_t` (exact), * as a double (int64 only by a constant <= 2^22), cut only on a store (emit.py NUM_CT, x_Binary); mixed-sign compare in int64; gcc builds get `-fwrapv` | T_IntMath |
| `===`, `!==`, `switch`; `"1.0" == 1` | `any_strict_eq` (as3rt.c); switch cases compare with ===; String == number compares numbers | T_Equality |
| `Vector.<T>` element type | stores coerce to T, reads typed T, `new Vector.<T>(n)` holds T's default (List_filled), `new <T>[...]` | T_Vector |
| `String(null)` | `as3_String` / `any_String`: "null", "undefined" | T_Vector |
| Error objects | tools/as2c/lib/Error.as and subclasses (AS3 sources, translated when used); catch by the thrown value's type; runtime errors are objects (as3_make_error); `String(obj)` calls the class's toString | T_Errors |
| anonymous / local functions, apply / call | closure conversion (emit.py setup_env / emit_nested): heap environment per function, typed C function + thunk; local functions hoisted; `f.apply` in the runtime | T_Closures |
| untyped `v + 1` | `any_add` whenever one side is untyped (2 for 1, "11" for "1") | T_Closures |

| static initialisers before first use | X_inited guard; parent first; another class's run-time static, static method or `new X` initialises X on the spot (all still run at start, in name order) | T_Statics |
| flash.events | AS3 sources in tools/as2c/lib/flash/events (EventDispatcher with priority, the list fixed per dispatch, stopImmediatePropagation, re-dispatch clones) | T_Events |
| display list | lib/flash/display: tree, transforms, bounds, ADDED / ADDED_TO_STAGE / REMOVED / REMOVED_FROM_STAGE, capture and bubbling, ENTER_FRAME as a broadcast, the error numbers | T_Display |
| small flash.* classes | constants, Capabilities, System, Security, Multitouch, Touch/Progress/Text/Error/SecurityError/Focus events | T_FlashLib |
| `arguments`, `Function.length` | an Array of the parameters and ...rest; the closure carries its length (any_fn4, As3MethodInfo.length) | T_Functions |
| `this` in a function expression | the thisArg of call / apply (as3_take_this), undefined on a plain call | T_Functions |
| `x as int / uint / Number / String / Boolean` | the value when it is of that type, else null (any_as_prim) | T_Functions |

(2026-11-23: of the list below, lazy initialisation (translated mode), namespaces (as public) and two
classes of one simple name (full names, names.py) are done; `arguments` with a left-out default and
Proxy are still open.)
Still open: fully lazy initialisation (no run at start); `arguments` with a left-out default
parameter (has the default); namespaces; Proxy; two classes with the same simple name.

Marks: OK = keeps the AS3 meaning; WRONG = gives another result; NO = not translated (error or
TODO); ? = not checked. For ax3 and as3-js, "OK" means "its rule does the right thing"; neither was
run.

## Numbers

| AS3 | AS3 result | ax3 | as3-js | as2c (run) |
|---|---|---|---|---|
| `var b:Number = i + 1` (i = int.MAX) | 2147483648 | WRONG: int+int is typed `Int` (ExprTyper typeBinop) | OK: JS double | **WRONG: -2147483648** (C `int32_t + int`, also undefined behaviour in C) |
| `w + w`, `w * 2` to a Number, `-w - 2` | 4294967294, -2147483649 | WRONG (same rule) | OK | **WRONG: -2, 2147483647** |
| `var w2:int = w * 2` | -2 (wraps on store) | WRONG on JS (no wrap), OK on C++ | OK (`>> 0`) | OK |
| `u = u - 1` (uint 0) | 4294967295 | ? (Haxe UInt) | OK (`>>> 0`) | OK |
| `uint > -1` | true | WRONG: literals are not retyped (UintComparison skips literals) | OK | **WRONG: false** (C converts -1 to 0xFFFFFFFF) |
| `var d:int = 7 / 2` | 3 | OK: `Std.int` (NumberToInt) | OK | OK |
| `-7 % 3` | -1 | OK | OK | OK |
| `var t:int = NaN` | 0 | depends on target (`Std.int(NaN)`) | OK | OK |
| `i /= 2`, `i *= 1.5` on int | via Number, then int | OK: RewriteAssignOps | OK | OK |
| `1 << 31`, `-1 >>> 0` | -2147483648, 4294967295 | OK | OK | OK |
| `int("12abc")`, `Number("0x10")` | 0, 16 | OK: ASCompat.toInt / toNumber | OK | OK |
| `(255).toString(16)`, `toFixed(2)`, `Math.round(-2.5)` | ff, 7.00, -2 | OK: ToString / ASCompat.toRadix | OK (JS) | OK |

## Truth, equality, strings

| AS3 | AS3 result | ax3 | as3-js | as2c (run) |
|---|---|---|---|---|
| `if (s)` / `if (n)` / `if (o)` | false for null, "", 0, NaN | OK: CoerceToBool | OK (JS) | OK |
| `s \|\| "def"`, `n && "yes"` | the value, not a Boolean | OK: RewriteNonBoolOr | OK | OK |
| `"1" == 1`, `null == undefined` | true, true | Haxe type error | OK | OK |
| `"1" === 1` | **false** | Haxe type error | OK (JS `===`) | **WRONG: true** (compared as strings) |
| `switch ("7") { case 7: }` | no match (switch is strict) | Haxe type error | OK (JS switch is strict) | **WRONG: matches** |
| `"v" + 0.1 + 1e21 + 1/3 + true + null` | v0.11e+210.3333333333333333truenull | OK | OK | OK |
| `String(null)` | the string "null" | OK: ASCompat | WRONG: `$$coerce` gives null | **WRONG: NULL** (prints "null", but `.length` fails) |
| `Boolean("false")` | true | OK | OK | OK |

## Classes and functions

| AS3 | ax3 | as3-js | as2c (run) |
|---|---|---|---|
| constructor with default and `...rest` | OK: RestArgs | OK | OK |
| implicit `super()` | OK: AddSuperCtorCall | OK | OK |
| getter / setter, `x.p += 2` | OK: HaxeProperties | OK | OK |
| `override` + `super.m()` | OK | OK | OK |
| interface call | OK | OK | OK |
| static initialiser order (class first used) | ? | NO for package-level statics (README) | runs all at start (`Game_static_init`); a game needs work-arounds (Kingdom's Citizen) |
| `x as T`, `x is T` | OK (Std.is, type check) | OK (`$$as`, `$$is`) | OK |
| `as` with int / Number / String | NO: reported error | OK | ? |
| bound method `f = x.m; f()` | OK | OK | OK |
| **anonymous function** `function (q) {...}` | OK (Haxe closure) | OK | **NO** (AS2C_TODO) |
| **local named function** | OK | OK (not in a conditional, README) | **NO** (AS2C_TODO) |
| **`f.apply(t, args)`, `f.call(t, a)`** | OK: Reflect.callMethod (FunctionApply) | OK (JS) | **NO**: "no such method: Function.apply" |
| `arguments` | ? | OK (JS) | ? |
| getter overridden by a field | ? | ? | NO (README) |
| `with` | partly (WithMacro) | NO (README) | NO |
| namespaces | public only (NamespacedToPublic) | OK (`$$namespace`) | ? |

## Dynamic values, collections, errors

| AS3 | ax3 | as3-js | as2c (run) |
|---|---|---|---|
| `o.x`, `o["x"]`, `o.m()` on `*` | OK: ASAny / Reflect (warns: slow) | OK (`$$get`, `$$call`) | OK (dyn_get / dyn_callv) |
| `"c" in o`, `delete o["c"]` | OK: RewriteHasOwnProperty, RewriteDelete | OK | OK |
| `for (k in o)`, `for each (v in o)` | OK: RewriteForIn | OK | OK |
| `a[5] = 9`, `a.length = 2`, `sort(NUMERIC)`, `splice` | OK: ArrayApi, ASCompat | OK (JS) | OK |
| `new Array(3)` | OK: allocArray | OK | OK |
| **`Vector.<int>.push(1.7)`** | OK (typed, Std.int) | ? | **WRONG: stores 1.7** (element type not applied) |
| `Dictionary` with object keys | OK: ASDictionary | OK | OK |
| **`throw new Error("boom")` ... `err.message`** | OK (flash Error) | OK (JS Error) | **WRONG: undefined** (an Error is thrown as the string "Error: boom") |
| `finally` | NO: "finally is unsupported" (ExprTyper) | OK | OK |
| labelled `continue outer` | ? (no label in its parser) | OK | OK |
| `getDefinitionByName` + `new cls(4)` | ? | OK | OK |
| E4X `xml.a.@b`, filters | small subset (RewriteE4X) | NO for `@` ("E4X is not supported" in the translator, despite the README) | OK (T_Xml, T_Xml2) |
| Proxy | ? | OK (`$$isProxy`) | ? |
| `typeof` | ? | OK | OK |

## What as2c lacks, by importance

1. **int / uint arithmetic** (wrong results, and undefined behaviour in C): `int + int`,
   `int * int`, `-int - n` must be computed as Number (double, or int64 where exact) and cut only
   when stored into an int or uint. Comparing a uint with a negative value must compare the
   values. as3-js has it right by construction (double arithmetic + coerce on store); that is the
   rule to copy.
2. **Anonymous and local functions** (with captured variables), and **Function.apply / call**.
   Flixel and most AS3 code use them (event listeners, sort functions, callbacks).
3. **Strict equality and switch**: `===`, `!==` and `switch` must compare the type too.
4. **Error objects**: `throw new Error(...)` must throw the object (message, name, errorID,
   subclasses), not a string.
5. **Vector element types**: every store into `Vector.<int|uint|Number|String|T>` goes through the
   element type's coercion.
6. **String(null) / String(undefined)** give "null" / "undefined".
7. Static initialisers when the class is first used (AS3 rule), instead of all at start.
8. Not checked yet in as2c: `arguments`, namespaces, Proxy, `as` with basic types, getters
   overridden by fields.

ax3 and as3-js are not right everywhere either (ax3: int+int, uint literals, `finally`; as3-js:
String(null), E4X attributes). Where all three differ, the AS3 rule decides, then a test.

## Next

Each line above becomes an as2c test case whose expected output is what AS3 prints (the probe
already has the values), the fix goes into emit.py or the runtime, and the line moves to OK.
