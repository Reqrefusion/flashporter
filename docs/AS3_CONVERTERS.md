# AS3 -> C / Haxe / JS converters compared

> **Historical comparison, 2026-11-16.** The table and tool descriptions below retain the
> original test snapshot. The later 2026-11-23 [converter audit](../audit/converters/CONVERTER_GAPS.md)
> ran 131 cases through AX3 and as3-js, including an actual as3-js run on portable Node.js.
> The later as2c record is 398/398 PC-suite runs. Both function expressions and local functions
> are covered by `T_Closures`. See the [as2c plan](AS2C_GENERAL_PLAN.md#state-2026-11-23) for
> dated verification and the current 3DS priority.

Date: 2026-11-16. This compares the translator used by this engine (`tools/as2c`)
with two public AS3 converters:

* [innogames/ax3](https://github.com/innogames/ax3) - AS3 -> Haxe
* [johnbrandle/as3-js](https://github.com/johnbrandle/as3-js) - AS3 -> JavaScript

A third, much smaller pattern-based tool ([EricBishton/Flaxe](https://github.com/EricBishton/Flaxe))
is covered in its own section below. It is not a converter in the same sense and is included only
as a counter-example and a source of small, reusable mappings.

The question is narrow: which one is useful for the Flixel/Starling 3DS ports, and what
should as2c borrow from the other two?

## Method

* Cloned both repositories and read the converter sources, READMEs, tests and build files.
* Ran AX3's `converter.jar` on small AS3 classes with a real
  `playerglobal32_0.swc` (FFDec's copy). Tested: a plain typed class, `try/finally`,
  an XML literal, `with`, a local function and an anonymous function.
* In the November 16 pass, as3-js was reviewed from source, README and package metadata.
  The November 23 audit also ran it on portable Node.js.
* as2c evidence is the suite in `tools/as2c/tests` and the game/crawl results in
  `anodyne-3ds/PORT_NOTES.md`.

## Short result from the November 16 snapshot

| | as2c | AX3 | as3-js |
|---|---|---|---|
| Output | C (engine conventions) | Haxe | JavaScript |
| Direct 3DS use | **yes** | no (no official Haxe 3DS target) | no (JS runtime) |
| Type source | C headers + Flixel AS3 declarations | SWC libraries | SWC + bundled playerglobal |
| Typed front end | expression types + C conversions | full typed tree + filters | analyzer + translator |
| Dynamic AS3 | `Any`, `As3List`, `As3Dict`, `As3Xml`, reflection | `ASAny`, `ASObject`, `ASDictionary`, `XML` | `$es4` runtime, Proxy/Dictionary/XML |
| `try/finally` | **yes** (`T_Try`) | **no** (verified: "finally is unsupported") | source has finally support; not run |
| XML literals | **yes** (`T_Xml`) | **no** (verified: "XML is not supported yet!") | README: XML/XMLList/E4X |
| `with` | no | no (parse error) | no (README) |
| labelled break/continue | **yes** (`T_Labels`, fixed 2026-11-16) | no (parser has no label) | source has LabelStatement |
| anonymous functions | no (`AS2C_TODO`) | **yes** (`ASFunction`) | README: almost all AS3 |
| local functions | no (`AS2C_TODO`) | **no** (verified: "Unknown ident") | README: almost all AS3 |
| Converter test suite | **20 AS3 cases, 40 PC runs, 20 3DS runs** | 4 compatibility tests, no converter golden tests | no test script; one `StaticTest.as` |
| Real game validation | Anodyne 45k lines, 1,253 rooms; 23 games check | none in repo | none in repo |
| Maintenance | active in this workspace | last commit 2021, "NOT planning to maintain" | last commit 2023, low activity |
| License | project-local, Flixel MIT | MIT | MIT/NOTICE |

> **Haxe on 3DS (2026-11-25 check):** there is still no *official* Haxe 3DS target, but a
> community haxelib, [Haxe3DS](https://github.com/Haxe3DS/Haxe3DS) (2025, 24 stars, no license),
> compiles Haxe via a modified hxcpp to 3DSX/CIA with devkitARM/libctru; it recommends Haxe 4.3.7
> and its APIs change between releases. [CitroEngine](https://github.com/Haxe3DS/CitroEngine)
> adds a HaxeFlixel-based 2D layer (WIP, no license). Neither is a production path for this
> project; details in `removed (Flaxe review deleted)`.

## AX3 (AS3 -> Haxe)

**Strengths**

* The most compiler-like design of the three: parser -> typed tree (with SWC type
  information) -> filter pipeline -> Haxe output. The filter set is broad and readable
  (`RewriteCFor`, `RewriteForIn`, `RewriteSwitch`, `RewriteE4X`, `ArrayApi`, `StringApi`,
  `CoerceToBool`, `FixImports`, ...).
* It keeps source trivia/formatting; a tiny class produced clean Haxe in 0.38 s:
  ```haxe
  class Test {
      public static function add(a:Int, b:Int):Int {
          return a + b;
      }
  }
  ```
* Anonymous functions work and become the `ASFunction` compatibility type.
* Haxe is a good target for browser/desktop/server; the output is typed and editable.

**Gaps found by running it**

* `try { ... } finally { ... }` fails with `finally is unsupported`
  (`ExprTyper.hx:997`), and the converter then hits an assert.
* XML literals (`return <root/>;`) fail in the scanner with `XML is not supported yet!`
  (`Scanner.hx:635`). E4X field/attribute access exists, but literal XML does not.
* `with (o) { ... }` is a parse error ("Semicolon expected after block expression").
* A local function fails with `Unknown ident: g`; `TypedTreeTools.hx:535` has a
  `TELocalFunction ... throw "TODO"`.
* The README itself lists no ASI (except the last expression of a block) and only a
  small E4X subset.
* No converter regression suite: `compat-test` has four uTest files for `ASAny`,
  `ASCompat`, `ASDictionary` and `XML`; there are no AS3 -> Haxe golden tests.
* Requires an external `playerglobal` SWC (and library SWCs). The repository does not
  ship them; a fresh checkout needs the right Flash/Flex SDK.
* The project is explicitly unmaintained (last commit 2021).

**Verdict:** good architecture and a useful source of ideas, but not a drop-in
replacement for as2c on 3DS, and its `finally`/XML-literal gaps are serious for real
game code.

## as3-js (AS3 -> JavaScript)

**Strengths**

* Broad Flash runtime coverage: it ships `playerglobal` and `builtin` SWCs and a large
  JavaScript compatibility layer (`$es4`), with browser, Node and "player" targets.
* Supports runtime compilation, SWC input, XML/XMLList, Proxy, Dictionary and E4X
  (README).
* Self-hosted: the compiler itself is written in AS3 and compiled by itself; the
  generated JS is ordinary `Object.create`/`defineProperty` code.
* Self-contained enough to run from npm; MIT/NOTICE licensing is clear.

**Gaps / risks**

* No automated test suite: `package.json` has
  `"test": "echo \"Error: no test specified\" && exit 1"`; the only test file is
  `_excluded/tests/StaticTest.as`. `docs/index.md` is empty.
* README does not support `with`, package-level static initializers, lazy non-static
  property initializers, weak references, named closures in conditionals, or non-unique
  custom namespace identifiers. Missing semicolons can also fail.
* Low activity: 48 commits, 21 stars, last commit 2023; one fork.
* JavaScript target only. A 3DS port would need a JS engine and would not match the
  native C/GPU path used by this project.

**Verdict:** interesting for web/Node migrations and a good reference for Flash API
stubs, but not suitable for the 3DS engine and not verifiable from its own repository.

## Flaxe (AS3 -> Haxe, pattern-based)

Reviewed 2026-11-25. [EricBishton/Flaxe](https://github.com/EricBishton/Flaxe) is Apache-2.0,
21 stars, 5 Java classes / ~550 lines, 15 commits between 2019 and 2021. It is **not** a
converter in the AX3/as3-js sense: it does not parse AS3, read SWF/ABC, or build a typed tree.
It walks `.as` files and applies 25 `String.replace` patterns (`Patterns.java:33-55`) plus three
line heuristics: file-name constructor -> `new`, `package` braces -> semicolon, and an
`openfl.Vector` import injected before the first line containing `import`.

Run on a small AS3 class with a string literal, it produced:

* rewrites inside the string literal (`:Number` -> `:Float`, `import flash.` -> `import openfl.`),
* an extra semicolon on a string line containing `package` (`";;`),
* `import openfl.Vector;` inside the class body because the string contained `import`,
* `Map<>` / `new Map<>()` (Haxe `Map` needs `K,V`),
* `get_value`/`set_value` with no property declaration and no call-site rewrite.

The code only accepts `.as` sources; it never reads SWF or ABC. The published `1.0` jar (2019)
also has a different 4-argument CLI than the master README (2021), and its own usage text says
`copy`/`replace` while the jar requires `copy`/`convert`.

**Useful bits:** the type table (`int`->`Int`, `uint`->`UInt`, `Number`->`Float`,
`Boolean`->`Bool`, `Vector.<T>`->`Vector<T>`) is a ready regression checklist, and the stated
policy ("only do things that cannot introduce errors; leave logic to humans") matches as2c's
`AS2C_TODO`/fail-closed model. The implementation is the counter-example: line-based replacement
is exactly how not to do it.

**Verdict:** do not adopt. For AS3 -> Haxe, as3hx or AX3 are the serious tools; for 3DS, direct C
stays. Details: `removed (Flaxe review deleted)`.

## as2c (this project)

**Strengths**

* Direct C output in the engine's conventions; no intermediate language or runtime
  toolchain beyond the C compiler/devkitARM.
* The strongest verification loop: 20 small AS3 classes with Flash's expected output,
  each run normally and with the collector stress test on PC (40 runs), then the same
  classes on 3DS/Azahar (20 runs) with the emulator log checked for bad accesses.
* Real-game evidence: Anodyne (45k lines, 129 classes) has 0 parse/crash/compiler errors,
  and its 1,253-room crawl passes on PC and Azahar with 0 bad accesses; 23 games pass
  `all_games.py check`.
* Supports `finally`, XML literals/E4X filters and (since 2026-11-16) labelled
  `break`/`continue`; AX3 does not.
* A conservative collector (`as3gc.c`) plus `as3_free`/quarantine/stress checks; the
  generated code allocates like AS3 and the collector keeps long games alive.

**Gaps**

* No `with`, anonymous functions or local functions (`AS2C_TODO`). Anodyne still has
  2 anonymous + 1 local function in its report.
* `BitmapData.copyPixels` accepts but ignores the alpha bitmap/point arguments.
* `dyn_get` by string and `AS3_CAT` allocation are hot-loop costs; the collector pause
  is 250-600 ms on 3DS.
* Generated C is verbose and has no `#line` mapping back to AS3; debugging relies on
  `--trace`, `AS2C_TODO`, `as3:` warnings and the crawl.
* The Anodyne report still has 567 `AS2C_TODO` entries (mostly Flash/AIR-only), so a
  full game is not "zero work"; they need triage.

## Translation gaps observed in the November 16 snapshot

This is the static gap list. It is deliberately split into "language" and "Flash API";
the second group is much larger, but most of it is platform code that a 3DS game would
hand-adapt anyway.

### Language features

| feature | AX3 | as3-js | as2c | evidence |
|---|---|---|---|---|
| anonymous function (`function(x:int):int {}`) | yes, `ASFunction` | yes (named function expressions) | **no**: `AS2C_TODO("anonymous function")` | `emit.py:533`; AX3 `Test5.hx` produced `ASFunction` |
| local/nested named function | no | yes (named function expressions) | **no**: `AS2C_TODO("local function")` + `unknown name` | `emit.py:1930`; AX3 fails with `Unknown ident: g` |
| custom namespace / QName / `ns::member` | namespace AST + filters (partial) | yes (README; unique namespaces) | **no**: parser error `unexpected 'namespace'` | as2c `GapTest.as` parse error; as3-js `Namespace`/`QName` in playerglobal |
| getter/setter overridden as a field | `HaxeProperties` / `RewriteRedefinedPrivate` filters | likely (README "almost all") | **no**: documented known limit | as2c README "getters that are overridden as fields" |
| full RegExp patterns | `compat/RegExp` | yes (JS RegExp) | **partial**: plain text patterns only | `as3rt.c:314` "only plain text patterns are supported" |
| package-level static initializer | partial (`WrapModuleLevelDecls`) | **no** (README) | **no** (package-level vars skipped) | as2c `parse.py:245`; as3-js README |
| `with` | no | no | no | all three: not supported |
| `try/finally` | **no** | yes | **yes** | AX3 `ExprTyper.hx:997`; as2c `T_Try` |
| XML literal / E4X filter | **no** (literal), partial access | yes | **yes** | AX3 `Scanner.hx:635`; as2c `T_Xml` |
| labelled `break`/`continue` | no | yes (`LabelStatement`) | **yes** (`T_Labels`) | as2c test; AX3 parser has no label |

### Flash API / runtime surface

as2c's built-in list is intentionally "only what games use" (`model.py:330`). The
following are recognized by AX3's SWC/OpenFL layer or by as3-js's bundled
`playerglobal`/`builtin` SWCs, but become `AS2C_TODO` in as2c unless a game supplies a
hand-written function:

* `flash.net`: `URLRequest`, `URLLoader`, `Loader`, `LoaderInfo`, `File`,
  `FileStream`, `FileReference`, `Socket`, `NetStream`, `SharedObject`.
* `flash.display`: `Shader`, `ShaderFilter`, `Stage3D`, the vector `Graphics` API,
  `SimpleButton`, `BitmapDataChannel`, `BlendMode` constants, stage/display events.
* `flash.filters`: `BlurFilter`, `ColorMatrixFilter`, `DropShadowFilter`,
  `BevelFilter`, `ConvolutionFilter`, ... (as2c has Glow/Pixelation/Displacement only).
* `flash.text`: `TextFormat`, advanced `TextField` HTML/CSS, `Font`, `TextLineMetrics`.
* `flash.media`: `Microphone`, `Camera`, `Video`, advanced `Sound`/`SoundChannel`.
* `flash.system`: `Capabilities`, `System`, `Security`, `ApplicationDomain`.
* `flash.utils`: `Proxy` (as3-js has it; as2c has no `Proxy`), `Timer`/interval APIs.
* `flash.desktop`/AIR: `Clipboard`, `NativeDragManager`, `File`-based save/load.

The concrete as2c list for Anodyne is in `anodyne-3ds/game/gen/gen_report.txt`:
`File`, `FileStream`, `URLRequest`, `Shader`, `ShaderFilter`, `BlurFilter`,
`KeyboardEvent`, `BitmapDataChannel`, `BlendMode`, `StageOrientationEvent`,
`MacJoystickManager`, `FRESteamWorks`, `Keyboard.BACK`, `Keyboard.MENU` (567
`AS2C_TODO` entries in total). Most are Flash/AIR-only and would be replaced by
console code, not translated literally.

### What as2c has that they do not

For balance: as2c supports `try/finally`, XML literals/E4X filters, labelled
`break`/`continue`, a C runtime with a conservative collector, and a much stronger
test/real-game validation loop. AX3 lacks the first three; as3-js has no converter test
suite and no 3DS path.



1. **AX3's typed filter pipeline.** A separate typed tree with filters would catch more
   AS3 type errors before C generation and make rewrites (for-in, switch, casts,
   default arguments) easier to test.
2. **AX3's anonymous-function approach.** AX3 maps a function expression to `ASFunction`;
   as2c already has `As3Closure` in `as3rt`, so anonymous/local functions are a realistic
   next feature.
3. **as3-js's Flash API inventory.** Its `playerglobal`/`builtin` stubs are a useful
   checklist for the `AS2C_TODO` names (File, Shader, KeyboardEvent, BlendMode,
   BitmapDataChannel, ...).
4. **AX3's source-preserving output style.** as2c already keeps AS3 comments, but adding
   `#line`-style source references (or an option for them) would make debugging generated
   C much easier.
5. **as3-js's runtime-compilation tests are not needed for 3DS**, but its Proxy/
   Dictionary/XML coverage is a reminder to keep extending `as3rt` tests.

## Recommendation

For the Flixel/Starling 3DS work, **as2c is the right tool**; AX3 and as3-js solve
different targets and do not remove the need for a C runtime, GPU adapter and collector.
AX3 is the best source of compiler-architecture ideas; as3-js is the best source of
Flash-API coverage ideas. Neither is a substitute for as2c's 3DS test loop.

## Evidence commands and results from November 16

```
# as2c
python tools/as2c/tests/run_tests.py
# 40 of 40 test runs passed (PC: address sanitizer + collector stress)

python tools/as2c/tests/run_tests.py --3ds
# 20 of 20 test runs passed ON THE 3DS

python tools/all_games.py check
# 23 games, 0 failures

# AX3, tiny class
java -jar converter.jar config.json
# -- TOTAL 0.3809998035430908, output hx/Test.hx

# AX3, unsupported cases
# Test2.as:4: finally is unsupported
# Test2.as:6: XML is not supported yet!
# Test3.as:4: Semicolon expected after block expression
# Test4.as:5: Unknown ident: g   (local function)

# as3-js
# package.json: "test": "echo \"Error: no test specified\" && exit 1"
```
