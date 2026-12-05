#!/usr/bin/env python3
"""as2c regression tests: small ActionScript classes with the output Flash Player prints.

    python tools/as2c/tests/run_tests.py            all tests
    python tools/as2c/tests/run_tests.py T_Arrays   only these
    python tools/as2c/tests/run_tests.py --3ds      the same tests on the 3DS, in the Azahar emulator
    python tools/as2c/tests/run_tests.py --no-asan  PC: without the address sanitizer (faster build)

Every test is checked four ways, a test passes only if all of them are clean:
  PC, address sanitizer   any read/write outside a block or into freed memory stops the test
                          with the place in the C code (MSVC /fsanitize=address, gcc -fsanitize=address)
  PC, collector stress    the same run again with the memory collector on, collecting at EVERY
                          allocation: an object that C code keeps where the collector does not
                          look is freed while in use (shows as a sanitizer error or wrong output)
  PC, incremental         the collection spread over the program (as3.h as3_gc_incremental): a marking
                          step at every allocation, each collection checked against a full marking
                          (AS3_GC_VERIFY): a pointer stored without the write barrier stops the test
  3DS (--3ds)             the output on the console, AND Azahar's own log: a NULL pointer or a
                          write past an array only gives "unmapped Read/Write" there and the
                          program goes on, while a real 3DS crashes. Such a line fails the test that
                          caused it (found by running the tests one by one) with its C function.

What it does:
  1. translates tests/cases/ with as2c, with Flixel 2.55 (tools/flixel_src) translated as a game's own,
  2. compiles the result with the engine (as3/, flash/, platform/) for the PC (Visual Studio or gcc),
  3. runs every class T_<Name>: its static run() prints with trace(),
  4. compares with cases/T_<Name>.expected, line by line.

A test that fails shows the lines that differ. Fix the TOOL or the runtime (as3/as3rt.c), never
the expected file, unless you are sure Flash prints something else (write down why in the .as).

To add a test: cases/T_Something.as (package-less class with `public static function run():void`)
and cases/T_Something.expected. Helper classes without T_ in front are allowed.
--3ds: compiles with devkitARM (main_3ds.c), copies as2c_tests.3dsx to Azahar's SD card, runs it with
tools/azahar/azahar_shot.ps1 (it never touches an Azahar it did not start) and reads the output files
from sdmc/3ds/as2c_tests/. The 3DS is a 32-bit ARM: struct layouts, pointer sizes and the C
library differ from the PC, so a test can pass on one and fail on the other.
Exit code 0 = all passed.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE.parents[2]
CASES = HERE / "cases"
WORK = HERE / "build"
# the Flixel the tests are translated with, as a game's own
FLIXEL = ENGINE / "tools" / "flixel_src" / "2.55" / "org" / "flixel"
FILES = WORK / "files"  # the embedded files as the game reads them (pictures converted like port.py assets)
ASAN = True  # --no-asan switches it off
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")
    except Exception:
        pass


def vcvars():
    vswhere = pathlib.Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if not vswhere.exists():
        return None
    out = subprocess.run([str(vswhere), "-all", "-products", "*", "-property", "installationPath"],
                         capture_output=True, text=True).stdout.split("\n")
    for line in out:
        p = pathlib.Path(line.strip()) / "VC/Auxiliary/Build/vcvars64.bat"
        if line.strip() and p.is_file():
            return p
    return None


RELIEF_MAP = 45  # @relief: a map of so many tiles of 8 x 8, rooms of 5 x 5 tiles; room 40 has no depth map


def relief_block(i):
    """@relief: the tiles of the map that are a block (the others are ground); the same in C, write_main"""
    return i % 7 == 3 and i // RELIEF_MAP % 3 == 1


def depth_files():
    """build/files/_depth: the depth maps of @stereo_picture and @relief, through port.py as a game's"""
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return
    from port import depth_file
    src = FILES / "_depth_png"
    src.mkdir(parents=True, exist_ok=True)

    def write(name, frames):
        path = src / ("%s@%d.png" % (name, frames[0].shape[0]))
        Image.fromarray(np.concatenate(frames).astype(np.uint8)).save(path)
        depth_file(path, FILES / "_depth" / (name + ".depth"))

    for name, w, at in (("small", 60, 24), ("wide", 160, 80)):  # a block before the ground; then ten columns of ground, the rest near
        a, b = np.zeros((20, w)), np.full((20, w), 255)
        a[:, at:at + 12], b[:, :10] = 255, 0
        write(name, [a, b])
    side = np.full((6, 160), 255)
    side[:, :5] = 0
    write("side", [side])
    write("slope", [np.tile(np.round(np.arange(160) * 255 / 159), (20, 1))])
    tiles = np.array([255 if relief_block(i) else 0 for i in range(RELIEF_MAP ** 2)]).reshape(RELIEF_MAP, RELIEF_MAP)
    field = np.kron(tiles, np.ones((8, 8)))
    field[0, 0::40] = 1  # (a room without a block would be a black frame: none)
    field[0::40, 0::40] = np.maximum(field[0::40, 0::40], 1)
    rooms = [field[y:y + 40, x:x + 40] for y in range(0, 360, 40) for x in range(0, 360, 40)]
    rooms[40] = rooms[40] * 0
    write("rooms", rooms)


def embed_files():
    """cases/pics -> build/files/pics with every .png also as .png.argb (what BitmapData loading reads; the
    engine never reads a .png): without it a test that DRAWS an embedded picture gets an empty one"""
    sys.path.insert(0, str(ENGINE / "tools"))
    from port import convert_png, convert_font
    shutil.copytree(CASES / "pics", FILES / "pics")
    for png in sorted((FILES / "pics").rglob("*.png")):
        convert_png(png, png.with_name(png.name + ".argb"), rle=True, palette=True, deflate=True)  # as a translated game's (port.py)
    depth_files()
    # Flixel's font (nokiafc22) as the engine reads it: TextField tests measure and draw with it
    for size in (8, 16):
        convert_font(FLIXEL / "data" / "nokiafc22.ttf", "system", size, FILES / "fonts")
    # T_PreparedSong: the ready song of a module (port.py make_songs): 100 ms of silence, one frame after another
    import struct
    import zlib
    song = FILES / "_made/music" / ("%08x.dsp" % zlib.crc32(b"a ready song"))
    song.parent.mkdir(parents=True)
    raw = WORK / "silence.raw"
    raw.write_bytes(struct.pack("<h", 0) * 3272)
    from port import dspenc_tool
    subprocess.run([str(dspenc_tool()), str(raw), "1", "32728", str(song)], check=True, capture_output=True)


def translate():
    # everything of the last test build goes, but not build/translated: translated_survey / translated_check
    # keep the games' generated code there (audit AUD-009: a test run deleted it)
    for old in (WORK.iterdir() if WORK.exists() else ()):
        if old.name == "translated":
            continue
        if old.is_dir():
            shutil.rmtree(old)
        else:
            old.unlink()
    for d in ("as3", "flash", "vendor", "platform"):
        shutil.copytree(ENGINE / d, WORK / d)
    embed_files()
    gen = WORK / "game" / "gen"
    r = subprocess.run([sys.executable, str(HERE.parent / "as2c.py"), "--src", str(CASES), "--flixel", str(FLIXEL),
                        "--out", str(gen), "--engine", str(ENGINE), "--texts", str(HERE / "texts.json")],
                       capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "", r.stderr.strip())
    if r.returncode != 0:
        sys.exit("as2c failed")
    report = (gen / "gen_report.txt").read_text(encoding="utf-8")
    (WORK / "game" / "game.h").write_text(
        "/* as2c tests */\n#ifndef GAME_H\n#define GAME_H\n#include \"../as3/as3rt.h\"\n#include \"../flash/flash.h\"\n"
        "#include \"../flash/text.h\"\n#include \"../flash/filters.h\"\n#include \"../flash/sound_backend.h\"\n"
        "#include \"gen/gen.h\"\n#endif\n", encoding="utf-8")
    return report


def write_main(tests):
    lines = ['#include "game/game.h"', '#include "flash/gpu.h"', '#include "flash/filters.h"', "#include <stdio.h>", "#include <string.h>",
             "#include <math.h>", "#include <stdlib.h>", "#include \"platform/common/script.h\"", "#include \"platform/common/playlog.h\"", "#include \"platform/common/pen.h\"", "#include \"platform/common/mapview.h\"", "#include \"platform/common/relief.h\"",
             "enum { RELIEF_MAP = %d }; static int relief_map[RELIEF_MAP * RELIEF_MAP]; static int relief_tile(const void *map, int col, int row) { return ((const int *)map)[row * RELIEF_MAP + col]; }" % RELIEF_MAP,
             "static const uint8_t *depth_mid(uint32_t key) { static uint8_t v[16 * 16]; memset(v, key == 1000 ? 0 : 85, sizeof v); return key == 1001 ? NULL : v; }",
             "static uint32_t xml_sum(const As3Xml *x, uint32_t h)", "{",
             "\tfor (const char *c = x->name; *c; c++) h = (h ^ (uint8_t)*c) * 16777619u;",
             "\tfor (const char *c = x->text; *c; c++) h = (h ^ (uint8_t)*c) * 16777619u;",
             "\tfor (uint32_t i = 0; i < x->attrCount; i++) {",
             "\t\tfor (const char *c = x->attrNames[i]; *c; c++) h = (h ^ (uint8_t)*c) * 16777619u;",
             "\t\tfor (const char *c = x->attrValues[i]; *c; c++) h = (h ^ (uint8_t)*c ^ 0x100u) * 16777619u;", "\t}",
             "\tfor (uint32_t i = 0; i < x->childList->length; i++) {",
             "\t\tconst As3Xml *c = LIST_AT(x->childList, i).u.p;",
             "\t\th = (xml_sum(c, h) ^ (c->parentNode == x)) * 16777619u;", "\t}", "\treturn h;", "}",
             "static uint32_t playLogState;", "static uint32_t play_log_state(void) { return playLogState; }", "void Game_static_init(void);",
             "void host_gc_roots(void); /* platform/host/gcroots.c */", "",
             "static int saveWakes; /* @save_queue */", "static void save_wake(void) { saveWakes++; }", "",
             "/* @pack_dead: bitmaps with pixels (in flash.c's pack list), then dropped. After a collection they are",
             "   dead, but the pool is swept lazily: their finalizers have not run, their pixels (large blocks) are",
             "   dead already. packIdle must skip them (as3_gc_doomed); it read the freed pixels (2026-11-23). */",
             "static void pack_dead_make(int n)", "{",
             "\tfor (int i = 0; i < n; i++) {",
             "\t\tBitmapData *b = BitmapData_new(128, 128, true, 0xFF00FF00u);",
             "\t\tBitmapData_pixelsNow(b);", "\t\tb->pixels[i] = 0xFFFF0000u;", "\t}", "}", "",
             "#if defined(_MSC_VER)", "#define TEST_NOINLINE __declspec(noinline)", "#else",
             "#define TEST_NOINLINE __attribute__((noinline))", "#endif",
             "/* @gc_young_marking (as3gc.c deadIndexed, 2026-11-27): a minor collection frees a big young block while a",
             "   major marking goes on. The marking's address index still lists it, and find() reads its header: its memory",
             "   must stay until the marking ends. Given back at once, a stale word (a number that looks like its address,",
             "   here in staleRoot) made find() read freed memory: canabalt and anodyne crashed there under collector",
             "   stress. The block's address is kept hidden (xor) so that nothing keeps it alive. */",
             "#define STALE_MASK ((uintptr_t)0x5A5A5A5Au)", "static uintptr_t staleRoot[4];", "static void **markingChain;",
             "/* @heap_region (as3gc.c the two-ended heap): a fake heap, its malloc limit and the end of malloc's memory */",
             "static char *regionLimit, *regionMallocEnd;", "static char *region_malloc_end(void) { return regionMallocEnd; }",
             "/* small blocks on a chain from markingChain, n of them (in a function: no pointer to them stays on the caller's stack) */",
             "static void chain_blocks(int n) { for (int i = 0; i < n; i++) { void **b = as3_gc_alloc(64, 0); b[0] = markingChain; markingChain = b; } }",
             "static unsigned char *regionBig; /* @heap_region: a large block in the region; the pointers to it stay in this call's frame */",
             "static TEST_NOINLINE int region_big(size_t freeBytes, char *regionTop)", "{", "	enum { MB = 1 << 20 };",
              "	as3_gc_failBig = true;",
              "	as3_gc_add_root(&regionBig, sizeof regionBig);",
              "	regionBig = as3_alloc(MB);",
              "	if ((char *)regionBig < regionLimit || (char *)regionBig >= regionTop) { printf(\"the large block is not in the region\\n\"); return 1; }",
              "	for (int i = 0; i < MB; i++) if (regionBig[i] != 0) { printf(\"the large block is not zeroed\\n\"); return 1; }",
              "	memset(regionBig, 0xA5, MB);",
              "	if (as3_gc_region_free_bytes() >= freeBytes) { printf(\"the region's free superblocks did not go down\\n\"); return 1; }",
              "	for (int i = 0; i < 3; i++) as3_gc_collect();",
              "	as3_gc_failBig = false;",
              "	chain_blocks(20000); /* the pool takes others, not the block's */",
              "	if (!as3_gc_is_live(regionBig)) { printf(\"the large block was freed\\n\"); return 1; }",
              "	for (int i = 0; i < MB; i++) if (regionBig[i] != 0xA5) { printf(\"the large block was written over at %d\\n\", i); return 1; }",
              "	regionBig = as3_gc_grow(regionBig, 2 * MB);",
              "	for (int i = 0; i < 2 * MB; i++) if (regionBig[i] != (i < MB ? 0xA5 : 0)) { printf(\"the grown block is wrong at %d\\n\", i); return 1; }",
             "	return 0;", "}",
             "/* @gc_huge: the platform's other memory: pieces of malloc's, counted; hugeLeft: how many bytes it has */",
             "static size_t hugeLeft; static int hugeHeld; static struct { char *p; size_t n; } hugeAt[16];",
             "static void *huge_take(size_t n, size_t back, bool last)", "{",
             "	if (n > hugeLeft || n + (last ? 0 : 8u << 20) > hugeLeft + back) return NULL;",
             "	for (int i = 0; i < 16; i++) if (hugeAt[i].p == NULL) { hugeAt[i].p = malloc(n); memset(hugeAt[i].p, 0x5A, n); hugeAt[i].n = n; hugeLeft -= n; hugeHeld++; return hugeAt[i].p; }",
             "	return NULL;", "}",
             "static void huge_free(void *p)", "{",
             "	for (int i = 0; i < 16; i++) if (hugeAt[i].p == p) { hugeLeft += hugeAt[i].n; hugeAt[i].p = NULL; hugeHeld--; free(p); return; }",
             "	printf(\"a wrong address given back\\n\"); exit(1);", "}",
             "static bool huge_has(const void *p)", "{",
             "	for (int i = 0; i < 16; i++) if (hugeAt[i].p != NULL && (const char *)p >= hugeAt[i].p && (const char *)p < hugeAt[i].p + hugeAt[i].n) return true;",
             "	return false;", "}",
             "static unsigned char *hugeBlock, *hugeSmall; static As3Bytes *hugeSong; static const char *hugeText;",
             "static TEST_NOINLINE int huge_part(void)", "{", "	enum { MB = 1 << 20 };",
             "	hugeBlock = as3_alloc_atomic(MB / 2); memset(hugeBlock, 0xA5, MB / 2);",
             "	if (hugeHeld != 0) { printf(\"a block of 512 KB is in the huge ones' place\\n\"); return 1; }",
             "	for (int mb = 1; mb <= 6; mb++) {",
             "		hugeBlock = as3_gc_grow(hugeBlock, (size_t)mb * MB);",
             "		if (!huge_has(hugeBlock) || hugeHeld != 1) { printf(\"%d MB: %d blocks in the huge ones' place\\n\", mb, hugeHeld); return 1; }",
             "		for (int i = 0; i < mb * MB; i++) if (hugeBlock[i] != (i < (mb == 1 ? MB / 2 : (mb - 1) * MB) ? 0xA5 : 0)) { printf(\"%d MB: wrong at %d\\n\", mb, i); return 1; }",
             "		memset(hugeBlock, 0xA5, (size_t)mb * MB);",
             "	}",
             "	for (int i = 0; i < 3; i++) as3_gc_collect();",
             "	if (!as3_gc_is_live(hugeBlock) || hugeBlock[6 * MB - 1] != 0xA5) { printf(\"the huge block was freed\\n\"); return 1; }",
             "	hugeLeft = 9u << 20; /* 9 MB free: 7 MB fit because the 6 MB of now go back */",
             "	hugeBlock = as3_gc_grow(hugeBlock, 7 * MB - 4096);",
             "	if (!huge_has(hugeBlock) || hugeHeld != 1 || hugeBlock[6 * MB - 1] != 0xA5 || hugeBlock[6 * MB] != 0) { printf(\"the block did not grow on in its place\\n\"); return 1; }",
             "	/* given back by its owner: at once; and a dead one that waits, when the platform asks */",
             "	as3_gc_drop(hugeBlock); hugeBlock = NULL;",
             "	if (hugeHeld != 0) { printf(\"a dropped block was not given back\\n\"); return 1; }",
             "	hugeLeft = 32u << 20;",
             "	As3Bytes *song = As3Bytes_new(); hugeSong = song;",
             "	As3Bytes_set_length(song, 3 * MB); /* in pages, made when they are written */",
             "	if (hugeHeld != 0 || song->data != NULL || As3Bytes_get(song, 2 * MB) != 0) { printf(\"a ByteArray of 3 MB is not in pages\\n\"); return 1; }",
             "	as3_gc_failBig = true; /* the heap is full: its pages are in the other memory */",
             "	for (int i = 0; i < 3 * MB; i++) As3Bytes_set(song, i, i * 7 + (i >> 12));",
             "	as3_gc_failBig = false;",
             "	if (hugeHeld != 13) { printf(\"%d pages in the other memory\\n\", hugeHeld); return 1; }",
             "	as3_gc_collect();",
             "	for (int i = 0; i < 3 * MB; i++) if (As3Bytes_get(song, i) != ((i * 7 + (i >> 12)) & 255)) { printf(\"the pages are wrong at %d\\n\", i); return 1; }",
             "	As3Bytes_set_length(song, MB);",
             "	if (hugeHeld != 5) { printf(\"%d pages for 1 MB\\n\", hugeHeld); return 1; }",
             "	As3Bytes_set_length(song, 0);",
             "	if (hugeHeld != 0) { printf(\"length = 0 kept the memory\\n\"); return 1; }",
             "	As3Bytes_set_length(song, 300000); memset(song->data, 'x', 300000);",
             "	const char *text = as3_obj_str(song); /* the same memory: it must outlive the array's */",
             "	hugeText = text;",
             "	As3Bytes_clear(song);",
             "	if (!as3_gc_is_live(text) || text[0] != 'x' || text[299999] != 'x') { printf(\"the text of a cleared ByteArray is gone\\n\"); return 1; }",
             "	hugeText = NULL; hugeSong = NULL;",
             "	hugeBlock = as3_alloc_atomic(6 * MB); memset(hugeBlock, 0xA5, 6 * MB);",
             "	hugeLeft = 9u << 20; /* too little stays free: the heap again */",
             "	hugeSmall = as3_alloc_atomic(2 * MB);",
             "	if (huge_has(hugeSmall)) { printf(\"a block took the last of the other memory\\n\"); return 1; }",
             "	as3_gc_failBig = true; /* the heap is full: 200 KB from there all the same */",
             "	hugeSmall = as3_alloc_atomic(200 * 1024);",
             "	as3_gc_failBig = false;",
             "	if (!huge_has(hugeSmall) || hugeSmall[200 * 1024 - 1] != 0) { printf(\"no block with the heap full\\n\"); return 1; }",
             "	return 0;", "}",
             "static TEST_NOINLINE void scrub_stack(void);", "static int huge_blocks(void)", "{",
             "	as3_gc_add_root(&hugeBlock, sizeof hugeBlock); as3_gc_add_root(&hugeSmall, sizeof hugeSmall);",
             "	as3_gc_add_root(&hugeSong, sizeof hugeSong); as3_gc_add_root(&hugeText, sizeof hugeText);",
             "	hugeLeft = 32u << 20; as3_gc_spare_alloc = huge_take; as3_gc_spare_free = huge_free; as3_gc_spare_has = huge_has;",
             "	if (huge_part()) return 1;",
             "	hugeBlock = hugeSmall = NULL;",
             "	scrub_stack();",
             "	for (int i = 0; i < 3; i++) as3_gc_collect();",
             "	as3_gc_spare_give(); if (hugeHeld != 0) { printf(\"%d dead huge blocks not given back\\n\", hugeHeld); return 1; }",
             "	printf(\"ok\\n\");", "	return 0;", "}",
             "/* @final_full (code scan KS-49): finalizers that ran */", "static int finalsRun;",
             "static void count_final(void *p) { (void)p; finalsRun++; }",
             "/* the stack below the caller zeroed: pointers a returned function left there (the scan is conservative) */",
             "static TEST_NOINLINE void scrub_stack(void) { volatile char pad[32768]; for (int i = 0; i < (int)sizeof pad; i++) pad[i] = 0; }",
             "/* @bake_idle (code scan KS-59): a frame that bakes one layer (a draw with colour offsets); the layer's address, hidden */", "static TEST_NOINLINE uintptr_t bake_one_hidden(void)", "{", "	BitmapData *screen = BitmapData_new(8, 8, true, 0xFF000000u);", "	BitmapData_pixelsNow(screen);", "	BitmapData *src = BitmapData_new(4, 4, true, 0xFF808080u);", "	BitmapData_pixelsNow(src);", "	BitmapData_setPixel32(src, 0, 0, 0xFF123456u);", "	Gpu_beginFrame(screen);", "	Gpu_recording = true;", "	ColorTransform ct = ColorTransform_new(1, 1, 1, 1, 40, 0, 0, 0);", "	BitmapData_draw(screen, src, NULL, &ct, NULL, NULL, false);", "	uintptr_t layer = Gpu_list.count > 0 && Gpu_list.cmds[Gpu_list.count - 1].src != src ? (uintptr_t)Gpu_list.cmds[Gpu_list.count - 1].src ^ STALE_MASK : 0;", "	Gpu_recording = false;", "	Gpu_playSoftware(&Gpu_list, screen, false);", "	Gpu_beginFrame(screen); /* the list lets go of it */", "	return layer;", "}",
             "static TEST_NOINLINE void make_finals(int from, int to)", "{",
             "	for (int i = from; i < to; i++) { void *b = as3_gc_alloc(32, 0); as3_gc_set_finalizer(b, count_final); }", "}",
             "static TEST_NOINLINE uintptr_t big_young_hidden(void)", "{",
             "\tuint32_t *b = as3_gc_alloc(8192, AS3_GC_ATOMIC | AS3_GC_NEW);", "\tb[0] = 7;",
             "\treturn (uintptr_t)b ^ STALE_MASK;", "}", "",
             "/* @gc_young_final (as3gc.c youngFinal, 2026-11-27): a young pool block with a finalizer (a BitmapData) that",
             "   points to a big young block (its pixels) dies in a minor collection. Its finalizer must run in that minor,",
             "   before the big block is freed: run later by the lazy sweep of the nursery chunks, it found the pixels freed",
             "   (mode crashed in pack_now). The finalizer checks that the pixels are still alive. */",
             "static int youngFinalBad, youngFinalRan;",
             "static void young_final(void *p)", "{",
             "\tuint32_t *pix = ((void **)p)[0];", "\tyoungFinalRan++;",
             "\tif (!as3_gc_is_live(pix) || pix[0] != 0xC0FFEEu) youngFinalBad++;", "}",
             "static TEST_NOINLINE void young_final_make(int n)", "{",
             "\tfor (int i = 0; i < n; i++) {",
             "\t\tvoid **o = as3_gc_alloc(2 * sizeof(void *), AS3_GC_NEW);",
             "\t\tuint32_t *pix = as3_gc_alloc(8192, AS3_GC_ATOMIC | AS3_GC_NEW);",
             "\t\tpix[0] = 0xC0FFEEu;", "\t\to[0] = pix; /* a young block: no barrier needed */",
             "\t\tas3_gc_set_finalizer(o, young_final);", "\t}", "}", "",
             "/* @gfx_gradient (flash/raster.c gradient_rect, flash/gpu.c Gpu_gradientStrip, 2026-11-27): a linear gradient over",
             "   a rectangle, turned 90 degrees as Utils.gradientOverlay's createGradientBox turns it (cos(pi/2) is not 0 in",
             "   doubles), recorded as ONE strip command must show the pixels the CPU fills (within 3 a channel: the GPU",
             "   blend rounds otherwise). Translucent stops over a green background test the blend too. */",
             "static As3List *num_list(const double *v, int n)", "{",
             "\tAs3List *l = List_new();", "\tfor (int i = 0; i < n; i++) List_push(l, any_num(v[i]));", "\treturn l;", "}",
             "static void gradient_into(BitmapData *bd, int w, int h)", "{",
             "\tconst double pts[10] = {0, 0, w, 0, w, h, 0, h, 0, 0}, mm[6] = {1, 0, 0, 1, 0, 0}, ct[8] = {1, 1, 1, 1, 0, 0, 0, 0};",
             "\tconst double colors[3] = {0xFF0000, 0x00FF00, 0x0000FF}, alphas[3] = {0.4, 1, 0.7}, ratios[3] = {0, 100, 255};",
             "\tdouble r = 3.14159265358979323846 / 2; /* createGradientBox(w, h, 90 degrees) */",
             "\tconst double gm[6] = {cos(r) * w / 1638.4, sin(r) * h / 1638.4, -sin(r) * w / 1638.4, cos(r) * h / 1638.4, w / 2.0, h / 2.0};",
             "\tAs3List *fill = List_new();",
             "\tList_push(fill, any_str(\"linear\"));", "\tList_push(fill, any_obj(num_list(colors, 3)));",
             "\tList_push(fill, any_obj(num_list(alphas, 3)));", "\tList_push(fill, any_obj(num_list(ratios, 3)));",
             "\tList_push(fill, any_obj(num_list(gm, 6)));",
             "\tGraphicsRaster_fillPolygon(bd, num_list(pts, 10), fill, num_list(mm, 6), num_list(ct, 8));", "}", "",
             "/* @inflate <dir>: <dir>/<k>.z (raw deflate, tools/as2c/tests/run_tests.py inflate_cases) must give",
             "   <dir>/<k>.raw exactly; a cut stream and a wrong length must fail */",
             "static unsigned char *read_all(const char *path, size_t *n)", "{",
             "\tFILE *f = fopen(path, \"rb\");", "\tif (!f) return NULL;", "\tfseek(f, 0, SEEK_END);", "\tlong len = ftell(f);",
             "\tfseek(f, 0, SEEK_SET);", "\tunsigned char *b = malloc((size_t)len + 1);",
             "\t*n = fread(b, 1, (size_t)len, f);", "\tfclose(f);", "\treturn b;", "}",
             "static int inflate_check(const char *dir)", "{",
             "\tint bad = 0, k;", "\tfor (k = 0;; k++) {", "\t\tchar p[600];", "\t\tsize_t zn, rn;",
             "\t\tsnprintf(p, sizeof p, \"%s/%d.z\", dir, k);", "\t\tunsigned char *z = read_all(p, &zn);", "\t\tif (!z) break;",
             "\t\tsnprintf(p, sizeof p, \"%s/%d.raw\", dir, k);", "\t\tunsigned char *r = read_all(p, &rn);",
             "\t\tunsigned char *out = malloc(rn + 16);",
             "\t\tif (!as3_inflate_into(z, zn, out, rn) || memcmp(out, r, rn) != 0) { printf(\"case %d: wrong\\n\", k); bad++; }",
             "\t\tif (zn > 8 && as3_inflate_into(z, zn / 2, out, rn)) { printf(\"case %d: a cut stream passed\\n\", k); bad++; }",
             "\t\tif (as3_inflate_into(z, zn, out, rn + 1)) { printf(\"case %d: a wrong length passed\\n\", k); bad++; }",
             "\t\tfree(z); free(r); free(out);", "\t}",
             "\tprintf(\"%d cases, %d bad\\n\", k, bad);", "\tif (bad == 0 && k > 0) printf(\"ok\\n\");", "\treturn bad != 0 || k == 0;", "}", "",
             "/* @gc_paced: a chain kept alive, and lots of free memory (as in Kingdom on the 3DS: ~75 MB) */",
             "static void *pacedChain;", "static uint32_t paced_free_kb(void) { return 80u * 1024u; }", "",
             "static int test_reads; /* @gfx_canvas_back */",
             "static bool test_no_play(void) { return false; }",
             "static bool test_read_surface(BitmapData *bd)", "{", "\tuint32_t *p = BitmapData_pixelsNow(bd);",
             "\tfor (int i = 0; i < bd->width * bd->height; i++) p[i] = 0xFF123456u;", "\ttest_reads++;", "\treturn true;", "}",
             "int main(int argc, char **argv)", "{", "\tvolatile char stackBase = 0;", "\tif (argc < 2) return 2;",
             "\tif (argc > 2 && strcmp(argv[2], \"gc\") == 0) { /* collector stress: collect at EVERY allocation */",
             "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
             "\t\tas3_gc_enabled = true;", "\t\tas3_gc_stress = 1;", "\t}",
             "\tif (argc > 2 && strcmp(argv[2], \"inc\") == 0) { /* incremental collections (as3.h): a marking step at EVERY",
             "\t\t   allocation, each one checked against a full marking (a missing write barrier stops the test) */",
             "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
             "\t\tas3_gc_enabled = true;", "\t\tas3_gc_incremental = true;", "\t\tas3_gc_verify = true;", "\t\tas3_gc_stress = 1;", "\t}",
             "\tif (argc > 2 && strcmp(argv[2], \"nur\") == 0) { /* the nursery (as3gc.c): a minor collection at every 41st allocation (at every one,",
             "\t\t   only the block made last would be young, and the stack keeps it); each one checked against a full marking (a store not noted stops the test). One more after the test\n"
             "\t\t   (write_main): one that makes fewer than 41 objects (T_Numbers: 16) had none; before the split from flixel-3ds\n"
             "\t\t   (2026-11-27) the C Flixel's start-up made them. Every 7th: T_BlockSizes 214 s with the sanitizer */",
             "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
             "\t\tas3_gc_enabled = true;", "\t\tas3_gc_incremental = true;", "\t\tas3_gc_verify = true;",
             "\t\tas3_gc_nursery = as3_gc_remembering = true;", "\t\tas3_gc_minorStress = 41;", "\t}",
             "\tif (argc > 2 && strcmp(argv[2], \"nurm\") == 0) { /* the same with a step of a major (incremental) marking at every",
             "\t\t   97th allocation: minor collections while a marking goes on (its barrier marks what is stored, so a store",
             "\t\t   not noted shows in [nursery] only) */",
             "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);",
             "\t\thost_gc_roots();",
             "\t\tas3_gc_enabled = true;",
             "\t\tas3_gc_incremental = true;",
             "\t\tas3_gc_verify = true;",
             "\t\tas3_gc_nursery = as3_gc_remembering = true;",
             "\t\tas3_gc_minorStress = 41;",
             "\t\tas3_gc_stress = 97;",
             "\t}",
             "\tAs3_traceOn = true;",
             "\tBitmapData_lazyPixels = true; /* as in a translated game (platform/flash): pixels made when first used */",
             "\tBitmapData_packing = true; /* as in a translated game: palette images loaded packed (port.py) */",
             "\tEmbed_root = \"%s\"; /* embedded files: build/files (embed_files) */" % FILES.as_posix(),
             "\t{ extern const char *As3_dataRoot; As3_dataRoot = \"%s\"; } /* SharedObject files (data_dir) */" % data_dir().as_posix(),
             "	{ extern const char *TextField_fontRoot; TextField_fontRoot = \"%s/fonts\"; }" % FILES.as_posix(),
             "\t{ static const char *const screen[] = {\"SCREEN WAS\", \"SCREEN NOW\", NULL}; NativeText_setScreen(screen); } /* T_PortTexts */",
             "\tGame_static_init();",
             "\tFlxTestSetUp_static_init();", "\tFlxTestSetUp_setUp(); /* FlxG.init without a FlxGame (cases/FlxTestSetUp.as) */"]
    # runtime checks that are not AS3 tests (run_pool_checks: a build WITH the collector's pool)
    lines += ["\tif (strcmp(argv[1], \"@inflate\") == 0 && argc > 2) { /* as3_inflate_into against Python's zlib */",
              "\t\treturn inflate_check(argv[2]);", "\t}"]
    # LSCAN-07: an emptied list's block (scanned whole by the collector) must not keep its old items
    lines += ["\tif (strcmp(argv[1], \"@list_tail\") == 0) { /* pop / shift / splice / length = 0 empty the slots */",
              "\t\tint bad = 0;",
              "\t\tfor (int way = 0; way < 4; way++) {",
              "\t\t\tAs3List *l = List_new();",
              "\t\t\tfor (int i = 0; i < 8; i++) List_push(l, any_obj(List_new()));",
              "\t\t\tif (way == 0) while (l->length) List_pop(l);",
              "\t\t\tif (way == 1) while (l->length) List_shift(l);",
              "\t\t\tif (way == 2) List_splice(l, 0, 8, NULL);",
              "\t\t\tif (way == 3) List_setLength(l, 0, ANY_UNDEF);",
              "\t\t\tfor (uint32_t i = 0; i < l->capacity; i++)",
              "\t\t\t\tif (l->items[i].v != 0) { /* all zero bits: undefined */ printf(\"way %d: slot %u still holds a value\\n\", way, (unsigned)i); bad++; break; }",
              "\t\t}",
              "\t\tif (!bad) printf(\"ok\\n\");", "\t\treturn bad != 0;", "\t}"]
    lines += ["\tif (strcmp(argv[1], \"@pack_dead\") == 0) { /* dead bitmaps in the pack list (flash.c packIdle) */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;", "\t\tpack_dead_make(64);", "\t\tas3_gc_collect();",
              "\t\tfor (int i = 0; i < 200; i++) { BitmapData_packIdle(); as3_gc_safe_point(); }",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # Kingdom's horse (2026-11-25): its framePixels, idle while it stood, was packed; the next calcFrame made
    # it a view of another frame but kept the packed block, which every draw used: the first frame for ever
    lines += ["\tif (strcmp(argv[1], \"@pack_view\") == 0) { /* a packed bitmap made a view (flash.c copy_as_view) */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;",
              "\t\tBitmapData *sheet = BitmapData_new(128, 64, true, 0);",
              "\t\tBitmapData_fillRect(sheet, Rectangle_new(0, 0, 64, 64), 0xFFFF0000u);",
              "\t\tBitmapData_fillRect(sheet, Rectangle_new(64, 0, 64, 64), 0xFF0000FFu);",
              "\t\tBitmapData *frame = BitmapData_new(64, 64, true, 0);",
              "\t\tBitmapData_copyPixels(frame, sheet, Rectangle_new(0, 0, 64, 64), Point_new(0, 0), false);",
              "\t\tBitmapData_pixelsNow(frame); /* drawn: its pixels made */",
              "\t\tfor (int i = 0; i < 5000 && frame->packed == NULL; i++) BitmapData_packIdle();",
              "\t\tif (frame->packed == NULL) { printf(\"the frame was never packed\\n\"); return 1; }",
              "\t\tBitmapData_copyPixels(frame, sheet, Rectangle_new(64, 0, 64, 64), Point_new(0, 0), false);",
              "\t\tuint32_t seen = BitmapData_pixelsNow(frame)[0];",
              "\t\tif (seen != 0xFF0000FFu) { printf(\"the frame shows %08x, not the second frame (ff0000ff)\\n\", (unsigned)seen); return 1; }",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # audit 2026-11-26: packIdle goes over 64 listed bitmaps a frame; a bitmap listed in the middle of a round
    # got the frames of a whole round at its first visit and was packed at once. It must wait PACK_IDLE (30).
    lines += ["\tif (strcmp(argv[1], \"@pack_age\") == 0) { /* flash.c packIdle: a new bitmap's idle frames */",
              "\t\tfor (int i = 0; i < 1900; i++) { BitmapData *b = BitmapData_new(64, 64, true, 0xFF00FF00u); BitmapData_pixelsNow(b); }",
              "\t\tfor (int i = 0; i < 7; i++) BitmapData_packIdle(); /* in the middle of a round of 30 frames */",
              "\t\tBitmapData *fresh = BitmapData_new(64, 64, true, 0xFF0000FFu);",
              "\t\tBitmapData_pixelsNow(fresh);",
              "\t\tint frames = 0;",
              "\t\twhile (frames < 400 && fresh->packed == NULL) { BitmapData_packIdle(); frames++; }",
              "\t\tprintf(\"packed after %d frames\\n\", frames);",
              "\t\tif (fresh->packed == NULL || frames < 30) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # audit GFX-02: a recorded copy must show its source as it was when recorded, not as written after
    lines += ["\tif (strcmp(argv[1], \"@gfx02\") == 0) { /* flash/gpu.c Gpu_sourceWritten */",
              "\t\tBitmapData *screen = BitmapData_new(3, 1, true, 0);",
              "\t\tBitmapData *source = BitmapData_new(1, 1, true, 0xFFFF0000u);",
              "\t\tBitmapData_setPixel32(source, 0, 0, 0xFFFF0000u);",
              "\t\tRectangle one = Rectangle_new(0, 0, 1, 1);",
              "\t\tGpu_beginFrame(screen);",
              "\t\tGpu_autoSurfaces = true;",
              "\t\tGpu_recording = true;",
              "\t\tBitmapData_copyPixels(screen, source, one, Point_new(0, 0), false);",
              "\t\tBitmapData_setPixel32(source, 0, 0, 0xFF00FF00u);",
              "\t\tBitmapData_copyPixels(screen, source, one, Point_new(1, 0), false);",
              "\t\tGpu_recording = false;",
              "\t\tint commands = Gpu_list.count;",
              "\t\tGpu_playSoftware(&Gpu_list, screen, false);",
              "\t\tuint32_t a = BitmapData_getPixel32(screen, 0, 0), b = BitmapData_getPixel32(screen, 1, 0);",
              "\t\tprintf(\"%d commands: %08x %08x\\n\", commands, (unsigned)a, (unsigned)b);",
              "\t\tif (commands != 2 || a != 0xFFFF0000u || b != 0xFF00FF00u) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    lines += ["\tif (strcmp(argv[1], \"@save_old\") == 0) { /* as3rt.c NativeFile_writeData keeps the last good save (DS-01) */",
              "\t\tconst char *before = NativeFile_readData(\"as2c_ds01\");",
              "\t\tbool wrote = NativeFile_writeData(\"as2c_ds01\", \"new\");",
              "\t\tconst char *after = NativeFile_readData(\"as2c_ds01\");",
              "\t\tprintf(\"before %s, write %d, after %s\\n\", before ? before : \"(none)\", (int)wrote, after ? after : \"(none)\");",
              "\t\tif (before == NULL || strcmp(before, \"kept\") != 0 || wrote || after == NULL || strcmp(after, \"kept\") != 0) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # Saves written in the background (2026-12-03): one save of Snailiad writes its file three times, its "default
    # controls" 34 times in one frame (11.5 s in the emulator). The last text of a file is the one that must be there.
    lines += ["\tif (strcmp(argv[1], \"@save_queue\") == 0) { /* as3rt.c NativeFile_writeData, NativeFile_writeWaiting */",
              "\t\tint bad = 0, n = 0;", "\t\tAs3_dataRoot = \".\";",
              "\t\t#define SAVED(want) do { FILE *f = fopen(\"./as2c_queue.sol\", \"rb\"); char b[40] = \"\"; if (f) { b[fread(b, 1, 39, f)] = 0; fclose(f); } \\",
              "\t\t\tif (strcmp(b, want) != 0) { printf(\"%d: the file has '%s' instead of '%s'\\n\", __LINE__, b, want); bad++; } } while (0)",
              "\t\t#define OK(c) do { if (!(c)) { printf(\"%d: %s\\n\", __LINE__, #c); bad++; } } while (0)",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"a\")); SAVED(\"a\");",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"b\")); SAVED(\"b\"); /* no thread: at once */",
              "\t\tNativeFile_wake = save_wake;",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"c\")); SAVED(\"c\"); /* the first of a file at once: is the card there? */",
              "\t\tOK(saveWakes == 0 && !NativeFile_unsaved());",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"d\")); OK(NativeFile_writeData(\"as2c_queue\", \"e\")); OK(NativeFile_writeData(\"as2c_queue\", \"f\"));",
              "\t\tSAVED(\"c\"); OK(saveWakes == 3 && NativeFile_unsaved());",
              "\t\twhile (NativeFile_writeWaiting()) n++;",
              "\t\tOK(n == 1); SAVED(\"f\"); OK(!NativeFile_unsaved());",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"g\"));",
              "\t\tconst char *r = NativeFile_readData(\"as2c_queue\"); OK(r != NULL && strcmp(r, \"g\") == 0); /* read after write */",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"h\")); OK(NativeFile_deleteData(\"as2c_queue\"));",
              "\t\tOK(!NativeFile_writeWaiting()); OK(NativeFile_readData(\"as2c_queue\") == NULL);",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"i\")); while (NativeFile_writeWaiting()) {} SAVED(\"i\");",
              "\t\t/* a write in the background that failed: the next one is at once and tells it (Error #2130) */",
              "\t\tOK(system(\"mkdir as2c_queue.sol.new\") == 0);",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"j\")); while (NativeFile_writeWaiting()) {} SAVED(\"i\");",
              "\t\tOK(!NativeFile_writeData(\"as2c_queue\", \"k\")); OK(!NativeFile_writeData(\"as2c_queue\", \"l\"));",
              "\t\tOK(system(\"rmdir as2c_queue.sol.new\") == 0);",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"m\")); SAVED(\"m\");",
              "\t\tOK(NativeFile_writeData(\"as2c_queue\", \"n\")); SAVED(\"m\"); NativeFile_settle(); SAVED(\"n\");",
              "\t\t/* more files than places: those are written at once */",
              "\t\tfor (int k = 0; k < 40; k++) { char name[40], v[8]; snprintf(name, sizeof name, \"as2c_queue%d\", k); snprintf(v, sizeof v, \"v%d\", k);",
              "\t\t\tOK(NativeFile_writeData(name, \"x\")); OK(NativeFile_writeData(name, v)); }",
              "\t\tfor (int k = 0; k < 40; k++) { char name[40], v[8]; snprintf(name, sizeof name, \"as2c_queue%d\", k); snprintf(v, sizeof v, \"v%d\", k);",
              "\t\t\tr = NativeFile_readData(name); OK(r != NULL && strcmp(r, v) == 0); NativeFile_deleteData(name); }",
              "\t\tNativeFile_deleteData(\"as2c_queue\");",
              "\t\tif (bad) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # Kingdom's GC pauses (PF-07/PF-08, 2026-11-26): an incremental collection paced by the free memory only
    # (lots of it) reached the in-frame limit first, and the rest of its marking (1.2-1.8 M words) took 44-62 ms
    # in one frame. A big live chain, ~200 KB of garbage a frame: every collection must end paced.
    lines += ["\tif (strcmp(argv[1], \"@gc_paced\") == 0) { /* as3gc.c as3_gc_safe_point: ended before in_frame_limit() */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_add_root(&pacedChain, sizeof pacedChain);",
              "\t\tas3_gc_enabled = true;", "\t\tas3_gc_incremental = true;", "\t\tas3_gc_free_kb = paced_free_kb;",
              "\t\tfor (int i = 0; i < 120000; i++) { void **b = as3_gc_alloc(64, 0); b[0] = pacedChain; pacedChain = b; }",
              "\t\tuint32_t runs0 = as3_gc_runs, seen = as3_gc_runs; int atOnce = 0;",
              "\t\tfor (int frame = 0; frame < 800 && as3_gc_runs - runs0 < 4; frame++) {",
              "\t\t\tfor (int k = 0; k < 800; k++) as3_gc_alloc(256, 0);",
              "\t\t\tas3_gc_safe_point();",
              "\t\t\tif (as3_gc_runs != seen) {",
              "\t\t\t\tseen = as3_gc_runs;",
              "\t\t\t\tprintf(\"collection %u at frame %d: live %u KB, cause '%s'\\n\", (unsigned)(seen - runs0), frame, (unsigned)as3_gc_lastLiveKB, as3_gc_cause);",
              "\t\t\t\tif (as3_gc_cause[0] != 0) atOnce++;",
              "\t\t\t}",
              "\t\t}",
              "\t\tif (as3_gc_runs - runs0 < 4) { printf(\"only %u collections\\n\", (unsigned)(as3_gc_runs - runs0)); return 1; }",
              "\t\tif (atOnce) { printf(\"%d collections ended at once, not paced\\n\", atOnce); return 1; }",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    lines += ["\tif (strcmp(argv[1], \"@gc_young_marking\") == 0) { /* as3gc.c minor_collect: deadIndexed */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_add_root(staleRoot, sizeof staleRoot);", "\t\tas3_gc_add_root(&markingChain, sizeof markingChain);",
              "\t\tas3_gc_enabled = true;", "\t\tas3_gc_incremental = true;", "\t\tas3_gc_nursery = as3_gc_remembering = true;",
              "\t\tfor (int i = 0; i < 100000; i++) { void **b = as3_gc_alloc(64, 0); b[0] = markingChain; markingChain = b; }",
              "\t\tas3_gc_minor_at_safe_point(); /* the chain is old now */",
              "\t\tuintptr_t hidden[32];",
              "\t\tfor (int i = 0; i < 32; i++) hidden[i] = big_young_hidden(); /* young: made before the marking (nursery_note) */",
              "\t\tas3_gc_request(); /* an incremental marking begins: its index lists them */",
              "\t\tif (!as3_gc_marking) { printf(\"no marking began\\n\"); return 1; }",
              "\t\tas3_gc_minor_at_safe_point(); /* frees them: nothing points to them */",
              "\t\tint freed = 0, rounds = 0;",
              "\t\tfor (int i = 0; i < 32; i++) if (!as3_gc_is_live((void *)(hidden[i] ^ STALE_MASK))) freed++;",
              "\t\tfor (int i = 0; i < 3 && as3_gc_marking; i++) as3_gc_safe_point(); /* the dead back to malloc, steps of the marking */",
              "\t\tfor (int i = 0; i < 4; i++) staleRoot[i] = hidden[i * 8] ^ STALE_MASK; /* stale words: the next scans look them up (find) */",
              "\t\tif (!as3_gc_marking) { printf(\"the marking ended too soon\\n\"); return 1; }",
              "\t\twhile (as3_gc_marking && rounds < 400) {",
              "\t\t\tas3_gc_minor_at_safe_point();",
              "\t\t\tas3_gc_safe_point();",
              "\t\t\trounds++;",
              "\t\t}",
              "\t\tas3_gc_collect();", "\t\tas3_gc_minor_at_safe_point();", "\t\tas3_gc_safe_point();",
              "\t\tprintf(\"%d big young blocks freed while marking, in %d rounds\\n\", freed, rounds);",
              "\t\tif (freed < 16) return 1; /* the scene was not made: the test proves nothing */",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    lines += ["	if (strcmp(argv[1], \"@find_nopage\") == 0) { /* as3gc.c find() without the page index (code scan KS-01) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_add_root(&markingChain, sizeof markingChain);",
              "		as3_gc_enabled = true;",
              "		as3_gc_incremental = true;",
              "		as3_gc_noPageIndex = true;",
              "		for (int i = 0; i < 64; i++) { void **b = as3_gc_alloc(16384, 0); b[0] = markingChain; markingChain = b; }",
              "		as3_gc_request(); /* a marking begins: its index lists 64 blocks */",
              "		if (!as3_gc_marking) { printf(\"no marking began\\n\"); return 1; }",
              "		/* made while it marks: blockCount grows past the index (find searched up to blockCount) */",
              "		for (int i = 0; i < 64; i++) { void **b = as3_gc_alloc(16384, 0); b[0] = markingChain; markingChain = b; }",
              "		int rounds = 0;",
              "		while (as3_gc_marking && rounds < 4000) { as3_gc_safe_point(); rounds++; }",
              "		as3_gc_collect();",
              "		int kept = 0;",
              "		for (void **b = markingChain; b != NULL; b = b[0]) {",
              "			if (!as3_gc_is_live(b)) { printf(\"a reachable block was freed\\n\"); return 1; }",
              "			kept++;",
              "		}",
              "		printf(\"%d blocks kept, %d rounds\\n\", kept, rounds);",
              "		if (kept != 128) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@dstack\") == 0) { /* as3rt.c as3_dstack_push / pop: any depth (code scan KS-43) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_enabled = true;",
              "		for (int round = 0; round < 3; round++) {",
              "			for (int i = 0; i < 100; i++)",
              "				as3_dstack_push(any_str(AS3_CAT(\"v\", as3_num_str(i))));",
              "			as3_gc_collect(); /* the values are kept by the stack */",
              "			for (int i = 99; i >= 0; i--) {",
              "				Any v = as3_dstack_pop();",
              "				if (v.tag != ANY_T_STR || strcmp(v.u.s, AS3_CAT(\"v\", as3_num_str(i))) != 0) { printf(\"item %d lost\\n\", i); return 1; }",
              "			}",
              "			if (as3_dstack_pop().tag != ANY_T_UNDEF) { printf(\"the empty stack gave a value\\n\"); return 1; }",
              "		}",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@bytes_self\") == 0) { /* bytes.c As3Bytes_readBytes into itself (code scan KS-44) */",
              "		As3Bytes *b = As3Bytes_new();",
              "		As3Bytes_writeUTFBytes(b, \"abcd\");",
              "		b->position = 0;",
              "		As3Bytes_readBytes(b, b, 3, 4); /* overlapping ranges, and the block grows */",
              "		if (b->length != 7 || memcmp(b->data, \"abcabcd\", 7) != 0) { printf(\"got %.*s\\n\", (int)b->length, (const char *)b->data); return 1; }",
              "		As3Bytes *c = As3Bytes_new();",
              "		for (int i = 0; i < 1000; i++) As3Bytes_writeUTFBytes(c, i % 2 ? \"y\" : \"x\");",
              "		c->position = 0;",
              "		As3Bytes_readBytes(c, c, 200000, 1000); /* a growth that moves the block: the source read after it */",
              "		if (c->length != 201000 || c->data[200000] != 'x' || c->data[200999] != 'y') { printf(\"the moved copy is wrong\\n\"); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@list_source\") == 0) { /* as3rt.c List_setLength on a view of an engine array (code scan KS-37) */",
              "		As3Array a = {0};",
              "		As3Array_push(&a, List_new());",
              "		As3Array_push(&a, List_new());",
              "		As3List *l = List_fromArray(&a);",
              "		List_setLength(l, 1, ANY_UNDEF);",
              "		if (a.length != 1) { printf(\"shortened: the engine array has %u items\\n\", (unsigned)a.length); return 1; }",
              "		List_setLength(l, 0, ANY_UNDEF);",
              "		if (a.length != 0) { printf(\"emptied: the engine array has %u items\\n\", (unsigned)a.length); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@weak_full\") == 0) { /* as3gc.c weak_add when its list cannot grow (code scan KS-48) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_add_root(&markingChain, sizeof markingChain);",
              "		as3_gc_enabled = true;",
              "		as3_gc_failTables = true;",
              "		enum { N = 1000 };",
              "		void **cells = as3_gc_alloc(N * sizeof(void *), 0);",
              "		markingChain = (void *)cells;",
              "		for (int i = 0; i < N; i++) {",
              "			void **cell = as3_gc_alloc(sizeof(void *), AS3_GC_WEAK);",
              "			uint32_t *target = as3_gc_alloc(64, AS3_GC_ATOMIC); /* only the weak cell points to it */",
              "			target[0] = 7;",
              "			cell[0] = target;",
              "			cells[i] = cell;",
              "		}",
              "		as3_gc_collect();",
              "		as3_gc_collect();",
              "		int cleared = 0, kept = 0;",
              "		for (int i = 0; i < N; i++) {",
              "			void **cell = cells[i];",
              "			if (cell[0] == NULL) { cleared++; continue; }",
              "			if (!as3_gc_is_live(cell[0])) { printf(\"cell %d points to a freed block\\n\", i); return 1; }",
              "			kept++;",
              "		}",
              "		printf(\"%d cleared, %d kept\\n\", cleared, kept);",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@gc_huge\") == 0) { /* as3.h: the third place, for huge blocks (Level Up!'s song, 2026-12-04) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_enabled = true;",
              "		return huge_blocks();", "	}",
              "	if (strcmp(argv[1], \"@heap_region\") == 0) { /* as3gc.c the two-ended heap: superblocks from the top down, malloc's limit following (Snailiad's NEW GAME, 2026-12-03) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_add_root(&markingChain, sizeof markingChain);",
              "		as3_gc_enabled = true;",
              "		enum { MB = 1 << 20 };",
              "		char *heap = malloc(16 * MB);",
              "		regionMallocEnd = heap; /* malloc's memory ends at the bottom: the region may grow down to it */",
              "		char *top = heap + 16 * MB;",
              "		as3_gc_heap_region(top, &regionLimit, region_malloc_end);",
              "		char *regionTop = regionLimit; /* the top, rounded down to a superblock */",
              "		if (regionTop > top || regionTop < top - 256 * 1024) { printf(\"the region's top %p is not the heap's %p\\n\", (void *)regionTop, (void *)top); return 1; }",
              "		chain_blocks(60000); /* ~4 MB of 64-byte blocks: superblocks of their own */",
              "		size_t taken = as3_gc_region_bytes();",
              "		if (taken < 2 * MB) { printf(\"the region took %lu KB, not the pool's superblocks\\n\", (unsigned long)(taken / 1024)); return 1; }",
              "		if (regionLimit != regionTop - taken) { printf(\"malloc's limit %p is not the region's bottom %p\\n\", (void *)regionLimit, (void *)(regionTop - taken)); return 1; }",
              "		int inRegion = 0, n = 0;",
              "		for (void **b = markingChain; b != NULL; b = b[0], n++)",
              "			inRegion += (char *)b >= regionLimit && (char *)b < regionTop;",
              "		if (inRegion < n / 2) { printf(\"%d of %d blocks in the region\\n\", inRegion, n); return 1; }",
              "		markingChain = NULL; /* all dead: their superblocks go back, the bottom ones to malloc */",
              "		scrub_stack();",
              "		as3_gc_collect();",
              "		as3_gc_collect();",
              "		as3_gc_collect();",
              "		size_t after = as3_gc_region_bytes();",
              "		if (after >= taken) { printf(\"the region kept %lu KB of %lu KB after the blocks died\\n\", (unsigned long)(after / 1024), (unsigned long)(taken / 1024)); return 1; }",
              "		if (regionLimit != regionTop - after) { printf(\"malloc's limit did not follow the bottom up\\n\"); return 1; }",
              "		/* no room below the region (malloc's memory reaches it): the pool takes from malloc, as before */",
              "		regionMallocEnd = regionLimit;",
              "		chain_blocks(60000);",
              "		n = 0;",
              "		for (void **b = markingChain; b != NULL; b = b[0], n++)",
              "			if (!as3_gc_is_live(b)) { printf(\"block %d is not live\\n\", n); return 1; }",
              "		if (n != 60000) { printf(\"%d blocks, not 60000\\n\", n); return 1; }",
              "		/* malloc has no room for a large block: the region's free superblocks between the used ones (region_run) */",
              "		markingChain = NULL;",
              "		scrub_stack();",
              "		for (int i = 0; i < 3; i++) as3_gc_collect();",
              "		regionMallocEnd = heap;",
              "		chain_blocks(60000);",
              "		void **second = markingChain; /* lower superblocks: they stay, the ones above them die */",
              "		(void)second;",
              "		{",
              "			void **top_ = markingChain;",
              "			int kept = 0;",
              "			void **b = top_;",
              "			while (b != NULL && kept < 2000) b = b[0], kept++; /* the last 2000 made live on */",
              "			if (b != NULL) b[0] = NULL;",
              "		}",
              "		second = NULL;",
              "		scrub_stack();",
              "		for (int i = 0; i < 3; i++) as3_gc_collect();",
              "		size_t freeBytes = as3_gc_region_free_bytes();",
              "		if (freeBytes < 2 * MB) { printf(\"%lu KB free in the region, 2 MB or more expected\\n\", (unsigned long)(freeBytes / 1024)); return 1; }",
              "		if (region_big(freeBytes, regionTop) != 0) return 1;",
              "		regionBig = NULL;",
              "		scrub_stack();",
              "		for (int i = 0; i < 3; i++) as3_gc_collect();",
              "		markingChain = NULL;",
              "		scrub_stack();",
              "		for (int i = 0; i < 4; i++) as3_gc_collect();",
              "		as3_gc_safe_point();",
              "		if (as3_gc_region_bytes() - as3_gc_region_free_bytes() > MB) { char mt[400]; as3_gc_memory_text(mt, sizeof mt); puts(mt); printf(\"the region kept %lu KB at the end, %lu KB of them free\\n\", (unsigned long)(as3_gc_region_bytes() / 1024), (unsigned long)(as3_gc_region_free_bytes() / 1024)); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@gc_table_reserve\") == 0) { /* as3gc.c gc_table_grow: a collector table that cannot grow while the reserve is held (Snailiad's new game, Azahar, 2026-12-02) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_add_root(&markingChain, sizeof markingChain);",
              "		as3_gc_enabled = true;",
              "		for (int i = 0; i < 64; i++)",
              "			as3_gc_safe_point(); /* takes the reserve, a piece a frame */",
              "		enum { N = 20000 };",
              "		void **head = NULL;",
              "		for (int i = 0; i < N; i++) { /* a chain: the marking's list (todo) and the minor's survivors grow past their first size */",
              "			void **b = as3_gc_alloc(2 * sizeof(void *), 0);",
              "			b[0] = head, b[1] = (void *)(uintptr_t)i;",
              "			head = b;",
              "			markingChain = (void *)head;",
              "		}",
              "		as3_gc_tablesNeedReserve = true;",
              "		as3_gc_collect();",
              "		as3_gc_collect();",
              "		as3_gc_tablesNeedReserve = false;",
              "		int n = 0;",
              "		for (void **b = markingChain; b != NULL; b = b[0], n++)",
              "			if (!as3_gc_is_live(b) || (int)(uintptr_t)b[1] != N - 1 - n) { printf(\"block %d of the chain is wrong\\n\", n); return 1; }",
              "		if (n != N) { printf(\"the chain has %d blocks, not %d\\n\", n, (int)N); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@final_full\") == 0) { /* as3gc.c final_put when its table cannot grow (code scan KS-49) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		/* 800 blocks with a finalizer, made while the collector is off (a collection on the way would empty",
              "		   the table): the first table (1024) passes three quarters at 768 and would grow */",
              "		make_finals(0, 700); /* (in a function: no pointer to them stays on this stack) */",
              "		as3_gc_failTables = true;",
              "		make_finals(700, 800);",
              "		finalsRun = 0;",
              "		scrub_stack(); /* the pointers make_finals left on the stack */",
              "		as3_gc_enabled = true;",
              "		as3_gc_collect();",
              "		as3_gc_collect(); /* finishes the lazy sweep of the first one (mark_begin): the finalizers run there */",
              "		printf(\"%d finalizers ran\\n\", finalsRun);",
              "		if (finalsRun < 790) return 1; /* 800 made; one may still be on the stack (the scan is conservative). Dropped entries: about 33 */",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}",
              "	if (strcmp(argv[1], \"@gc_grow_twice\") == 0) { /* as3gc.c nursery_moved: a block twice in freshOld (code scan KS-50) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_add_root(&markingChain, sizeof markingChain);",
              "		as3_gc_enabled = true;",
              "		as3_gc_nursery = as3_gc_remembering = true;",
              "		void **b = as3_gc_alloc(16384, 0);",
              "		markingChain = (void *)b;",
              "		as3_gc_minor_at_safe_point(); /* b is old now */",
              "		as3_gc_remember_block(b);",
              "		as3_gc_remember_block(b); /* twice in the list */",
              "		b = as3_gc_grow(b, 65536); /* moves it (realloc) */",
              "		markingChain = (void *)b;",
              "		void **y = as3_gc_alloc(64, AS3_GC_NEW);",
              "		y[0] = NULL;",
              "		b[1] = y; /* written without the barrier: the block is remembered */",
              "		as3_gc_minor_at_safe_point(); /* read the freed old place through the second entry (ASan) */",
              "		if (!as3_gc_is_live(b[1])) { printf(\"the young block was freed\\n\"); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@gfx_tint_settle\") == 0) { /* flash.c BitmapData_settleNow during a recorded frame (code scan KS-52) */",
              "		BitmapData *screen = BitmapData_new(4, 4, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(screen);",
              "		BitmapData *src = BitmapData_new(2, 2, true, 0xFFFFFFFFu);",
              "		BitmapData_pixelsNow(src);",
              "		BitmapData_setPixel32(src, 0, 0, 0xFFFFFFFEu); /* not one colour (a fill) */",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		ColorTransform half = ColorTransform_new(0.5, 0.5, 0.5, 1, 0, 0, 0, 0);",
              "		BitmapData_colorTransform(src, Rectangle_new(0, 0, 2, 2), &half); /* kept as a tint (ctPending) */",
              "		bool pending = src->ctPending;",
              "		BitmapData_copyPixels(screen, src, Rectangle_new(0, 0, 2, 2), Point_new(0, 0), false); /* recorded, tinted */",
              "		int recorded = Gpu_list.count;",
              "		BitmapData_setPixel32(src, 1, 1, 0xFF00FF00u); /* a CPU write: the tint goes into the pixels */",
              "		Gpu_recording = false;",
              "		Gpu_playSoftware(&Gpu_list, screen, false);",
              "		uint32_t got = BitmapData_getPixel32(screen, 1, 0), later = BitmapData_getPixel32(screen, 1, 1);",
              "		printf(\"pending %d, %d commands; drawn %08x and %08x (about ff7f7f7f wanted: the draw before the write)\\n\",",
              "			(int)pending, recorded, (unsigned)got, (unsigned)later);",
              "		if (!pending || recorded < 1) { printf(\"the scene was not made: the test proves nothing\\n\"); return 1; }",
              "		unsigned r = (got >> 16) & 255, r2 = (later >> 16) & 255, g2 = (later >> 8) & 255;",
              "		if (r < 0x7E || r > 0x81 || r2 < 0x7E || r2 > 0x81 || g2 < 0x7E || g2 > 0x81) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@embed_damaged\") == 0) { /* flash.c embedded .argb with a damaged size (code scan KS-61) */",
              "		char path[600];",
              "		snprintf(path, sizeof path, \"%s/ks61_damaged.argb\", Embed_root);",
              "		FILE *f = fopen(path, \"wb\");",
              "		if (f == NULL) { printf(\"cannot write %s\\n\", path); return 1; }",
              "		uint32_t header[2] = {2u, 0x80000002u}; /* width 2, height with bit 31: width * height wraps in 32 bits */",
              "		uint32_t px[4] = {0xFFFF0000u, 0xFFFF0000u, 0xFFFF0000u, 0xFFFF0000u};",
              "		fwrite(header, sizeof header, 1, f);",
              "		fwrite(px, sizeof px, 1, f);",
              "		fclose(f);",
              "		BitmapData *bd = Embed_bitmapData(\"ks61_damaged\");",
              "		int w = bd != NULL ? (int)bd->width : -1, h = bd != NULL ? (int)bd->height : -1;",
              "		remove(path);",
              "		printf(\"damaged image: %s (%d x %d)\\n\", bd == NULL ? \"none\" : \"made\", w, h);",
              "		if (bd != NULL && (w <= 0 || h <= 0 || h > 16384)) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@view_tint\") == 0) { /* flash.c getPixel32 of a view with a pending tint (code scan KS-62) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_enabled = true; /* views need the collector (copy_as_view) */",
              "		BitmapData_lazyPixels = true;",
              "		BitmapData *sheet = BitmapData_new(4, 2, true, 0xFFFFFFFFu);",
              "		BitmapData_setPixel32(sheet, 3, 1, 0xFF123456u);",
              "		BitmapData *view = BitmapData_new(2, 2, true, 0);",
              "		BitmapData_copyPixels(view, sheet, Rectangle_new(0, 0, 2, 2), Point_new(0, 0), false);",
              "		bool isView = view->pixels == NULL && view->viewPixels != NULL;",
              "		BitmapData *screen = BitmapData_new(4, 4, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(screen);",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		ColorTransform half = ColorTransform_new(0.5, 0.5, 0.5, 1, 0, 0, 0, 0);",
              "		BitmapData_colorTransform(view, Rectangle_new(0, 0, 2, 2), &half);",
              "		bool pending = view->ctPending;",
              "		uint32_t got = BitmapData_getPixel32(view, 0, 0);",
              "		Gpu_recording = false;",
              "		printf(\"view %d, pending %d; read %08x (about ff7f7f7f wanted)\\n\", (int)isView, (int)pending, (unsigned)got);",
              "		if (!isView || !pending) { printf(\"the scene was not made: the test proves nothing\\n\"); return 1; }",
              "		unsigned r = (got >> 16) & 255;",
              "		if (r < 0x7E || r > 0x81) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@bake_idle\") == 0) { /* flash/gpu.c bakePool: a layer unused for 60 frames goes (code scan KS-59) */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_enabled = true;",
              "		uintptr_t layer = bake_one_hidden();",
              "		if (layer == 0) { printf(\"no layer was made: the test proves nothing\\n\"); return 1; }",
              "		bool liveSoon = as3_gc_is_live((void *)(layer ^ STALE_MASK));",
              "		BitmapData *screen = BitmapData_new(8, 8, true, 0xFF000000u);",
              "		for (int i = 0; i < 70; i++) Gpu_beginFrame(screen);",
              "		scrub_stack();",
              "		as3_gc_collect();",
              "		as3_gc_collect();",
              "		bool liveLater = as3_gc_is_live((void *)(layer ^ STALE_MASK));",
              "		printf(\"the layer: alive after its frame %d, after 70 frames without one %d (0 wanted)\\n\", (int)liveSoon, (int)liveLater);",
              "		if (!liveSoon || liveLater) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@ripple_five\") == 0) { /* flash/gpu.c ripple_of: places of surfaces no longer rippled (code scan KS-58) */",
              "		BitmapData *screen = BitmapData_new(8, 8, true, 0xFF000000u);",
              "		BitmapData *map = BitmapData_new(8, 8, false, 0xFF808080u);",
              "		BitmapData *s[5];",
              "		for (int i = 0; i < 5; i++) { s[i] = BitmapData_new(8, 8, true, 0); s[i]->gpuSurface = true; }",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		int first = 0;",
              "		for (int i = 0; i < 4; i++) first += Gpu_skipDisplacement(s[i], map, Point_new(0, 0), 1, 1, 8, 8);",
              "		Gpu_recording = false;",
              "		Gpu_beginFrame(screen); /* a frame without them */",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		bool fifth = Gpu_skipDisplacement(s[4], map, Point_new(0, 0), 1, 1, 8, 8);",
              "		Gpu_recording = false;",
              "		printf(\"%d of 4 surfaces rippled, then a fifth one: %d (1 wanted)\\n\", first, (int)fifth);",
              "		if (first != 4 || !fifth) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    # flash/gpu.c ripple_strips (2026-11-28): a rippled surface drawn in several parts a frame (KingdomGen's port/
    # draws its water in bands, one right-eye shift each). The strip cache held one call: every band missed it
    # every frame (5 bands, 4.5 ms a frame on the 3DS). Each part of the last frame is taken again; a part whose
    # right-eye shift changed is not (its strips carry the shift).
    lines += ["	if (strcmp(argv[1], \"@ripple_bands\") == 0) { /* flash/gpu.c ripple_strips: the strip cache, several parts a frame */",
              "		BitmapData *screen = BitmapData_new(32, 16, true, 0xFF000000u);",
              "		BitmapData *map = BitmapData_new(32, 16, false, 0xFF808080u);",
              "		BitmapData *s = BitmapData_new(32, 16, true, 0xFF00FF00u);",
              "		s->gpuSurface = true;",
              "		uint32_t made[4];",
              "		int16_t lastDx = 0;",
              "		for (int f = 0; f < 4; f++) {",
              "			Gpu_beginFrame(screen);",
              "			Gpu_recording = true;",
              "			Gpu_skipDisplacement(s, map, Point_new(0, 0), 1, 2, 8, 8);",
              "			uint32_t before = Gpu_stripsMade;",
              "			for (int b = 0; b < 4; b++) {",
              "				int32_t was = Stereo_dx;",
              "				Stereo_dx = (f == 3 && b == 2) ? -5 : -b; /* frame 3: one band's shift changes */",
              "				Gpu_copyPixels(screen, s, Rectangle_new(0, b * 4, 32, 4), Point_new(0, b * 4), true);",
              "				Stereo_dx = was;",
              "			}",
              "			Gpu_recording = false;",
              "			made[f] = Gpu_stripsMade - before;",
              "			const GpuCmd *c = &Gpu_list.cmds[Gpu_list.count - 2];",
              "			lastDx = c->segN > 0 ? Gpu_list.segs[c->seg0].dx : 99;",
              "		}",
              "		printf(\"strips made: %u %u %u %u (frame 1, 2: none; frame 3: one band's); band 2's shift %d (-5 wanted)\\n\",",
              "			(unsigned)made[0], (unsigned)made[1], (unsigned)made[2], (unsigned)made[3], (int)lastDx);",
              "		if (made[0] == 0 || made[1] != 0 || made[2] != 0 || made[3] == 0 || made[3] >= made[0] || lastDx != -5) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["	if (strcmp(argv[1], \"@gfx_copymask\") == 0) { /* flash.c copyPixels with an alpha bitmap while a GPU frame is recorded (code scan KS-57) */",
              "		BitmapData *screen = BitmapData_new(4, 4, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(screen);",
              "		BitmapData *src = BitmapData_new(2, 2, true, 0xFFFF0000u);",
              "		BitmapData_pixelsNow(src);",
              "		BitmapData *mask = BitmapData_new(2, 2, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(mask);",
              "		BitmapData_setPixel32(mask, 1, 0, 0x00000000u); /* this pixel is not copied */",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		BitmapData_copyPixelsMasked(screen, src, Rectangle_new(0, 0, 2, 2), Point_new(0, 0), mask, Point_new(0, 0), true);",
              "		int recorded = Gpu_list.count;",
              "		uint32_t cpuNow = BitmapData_getPixel32(screen, 0, 0); /* the screen's CPU pixels before the frame is played */",
              "		Gpu_recording = false;",
              "		Gpu_playSoftware(&Gpu_list, screen, false);",
              "		uint32_t on = BitmapData_getPixel32(screen, 0, 0), off = BitmapData_getPixel32(screen, 1, 0);",
              "		printf(\"%d commands, CPU pixel before playing %08x; drawn %08x (ffff0000 wanted), masked %08x (ff000000 wanted)\\n\",",
              "			recorded, (unsigned)cpuNow, (unsigned)on, (unsigned)off);",
              "		if (recorded < 1 || on != 0xFFFF0000u || off != 0xFF000000u) return 1;",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    # a sprite's frame (Flixel calcFrame: framePixels.copyPixels(sheet, frameRect)) drawn into a GPU-recorded
    # picture every frame: it is a view of the sheet and must be drawn from the sheet's texture, without
    # pixels of its own (made, they were copied on the CPU again at each frame and uploaded: Mode's 650 title
    # particles, 14-24 fps in Azahar, 2026-11-28)
    lines += ["	if (strcmp(argv[1], \"@gfx_frame_view\") == 0) { /* flash.c copyPixels of a view while a GPU frame is recorded */",
              "		as3_gc_set_stack_base((const char *)&stackBase + 256);",
              "		host_gc_roots();",
              "		as3_gc_enabled = true; /* views need the collector (copy_as_view) */",
              "		BitmapData_lazyPixels = true;",
              "		BitmapData *sheet = BitmapData_new(48, 16, true, 0);",
              "		BitmapData_fillRect(sheet, Rectangle_new(0, 0, 16, 16), 0xFFFF0000u);",
              "		BitmapData_fillRect(sheet, Rectangle_new(16, 0, 16, 16), 0xFF0000FFu);",
              "		BitmapData_fillRect(sheet, Rectangle_new(32, 0, 16, 16), 0xFF00FF00u);",
              "		BitmapData_pixelsNow(sheet);",
              "		BitmapData *frame = BitmapData_new(16, 16, true, 0);",
              "		BitmapData *screen = BitmapData_new(32, 32, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(screen);",
              "		const uint32_t want[3] = {0xFFFF0000u, 0xFF0000FFu, 0xFF00FF00u};",
              "		for (int k = 0; k < 6; k++) {",
              "			Gpu_beginFrame(screen);",
              "			Gpu_recording = true;",
              "			BitmapData_copyPixels(frame, sheet, Rectangle_new(16 * (k % 3), 0, 16, 16), Point_new(0, 0), false);",
              "			BitmapData_copyPixels(screen, frame, Rectangle_new(0, 0, 16, 16), Point_new(8, 8), true);",
              "			Gpu_recording = false;",
              "			const BitmapData *src = Gpu_list.count > 0 ? Gpu_list.cmds[Gpu_list.count - 1].src : NULL;",
              "			Gpu_playSoftware(&Gpu_list, screen, false);",
              "			uint32_t seen = BitmapData_getPixel32(screen, 10, 10);",
              "			if (seen != want[k % 3]) { printf(\"frame %d drew %08x, not %08x\\n\", k, (unsigned)seen, (unsigned)want[k % 3]); return 1; }",
              "			if (frame->pixels != NULL || src != sheet) {",
              "				printf(\"frame %d: the frame has pixels of its own (%d) or was drawn from %s, not from the sheet\\n\", k,",
              "					frame->pixels != NULL, src == frame ? \"itself\" : \"elsewhere\");",
              "				return 1;",
              "			}",
              "		}",
              "		/* the sheet written after the view was made: the view keeps the old pixels, and is drawn as itself */",
              "		BitmapData_copyPixels(frame, sheet, Rectangle_new(0, 0, 16, 16), Point_new(0, 0), false);",
              "		BitmapData_fillRect(sheet, Rectangle_new(0, 0, 16, 16), 0xFFFFFF00u);",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		BitmapData_copyPixels(screen, frame, Rectangle_new(0, 0, 16, 16), Point_new(8, 8), true);",
              "		Gpu_recording = false;",
              "		Gpu_playSoftware(&Gpu_list, screen, false);",
              "		uint32_t old = BitmapData_getPixel32(screen, 10, 10);",
              "		if (old != 0xFFFF0000u) { printf(\"after the sheet changed the frame drew %08x, not its own ffff0000\\n\", (unsigned)old); return 1; }",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    # a whole copy of a GPU surface into a bitmap of the CPU (Flixel's stamp: camera.screen.drawFrame copies the
    # camera buffer into framePixels, then draws that scaled): drawn from the surface itself, no second surface
    # (FlxBloom: a second 640x480 surface found no video memory and went between the CPU and the GPU every
    # frame, 1.2 MB uploaded a frame, 24 fps on the 3DS, 2026-11-28)
    lines += ["	if (strcmp(argv[1], \"@gfx_surface_alias\") == 0) { /* flash.c a whole copy of a GPU surface */",
              "		BitmapData *screen = BitmapData_new(16, 16, true, 0xFF000000u);",
              "		BitmapData_pixelsNow(screen);",
              "		Gpu_autoSurfaces = true; /* as in a translated game (platform/flash) */",
              "		BitmapData *canvas = BitmapData_new(64, 64, true, 0);",
              "		canvas->gpuSurface = true;",
              "		BitmapData *copy = BitmapData_new(64, 64, true, 0);",
              "		BitmapData *small = BitmapData_new(16, 16, true, 0);",
              "		small->gpuSurface = true;",
              "		Gpu_beginFrame(screen);",
              "		Gpu_recording = true;",
              "		BitmapData_fillRect(canvas, Rectangle_new(0, 0, 64, 64), 0xFFFF0000u);",
              "		BitmapData_copyPixels(copy, canvas, Rectangle_new(0, 0, 64, 64), Point_new(0, 0), false);",
              "		Matrix quarter = {0.25, 0, 0, 0.25, 0, 0};",
              "		BitmapData_draw(small, copy, &quarter, NULL, NULL, NULL, true);",
              "		BitmapData_copyPixels(screen, small, Rectangle_new(0, 0, 16, 16), Point_new(0, 0), false);",
              "		Gpu_recording = false;",
              "		bool fromCanvas = false;",
              "		for (int i = 0; i < Gpu_list.count; i++)",
              "			if (Gpu_list.cmds[i].target == small && Gpu_list.cmds[i].src == canvas) fromCanvas = true;",
              "		Gpu_playSoftwareView(&Gpu_list, screen, NULL, false, true);",
              "		uint32_t seen = BitmapData_getPixel32(screen, 8, 8);",
              "		printf(\"copy a GPU surface: %d, drawn from the canvas: %d, picture %08x (ffff0000 wanted)\\n\",",
              "			copy->gpuSurface, fromCanvas, (unsigned)seen);",
              "		if (copy->gpuSurface || !fromCanvas || seen != 0xFFFF0000u) {",
              "			for (int i = 0; i < Gpu_list.count; i++)",
              "				printf(\"  command %d: op %d target %s src %s color %08x\\n\", i, Gpu_list.cmds[i].op,",
              "					Gpu_list.cmds[i].target == canvas ? \"canvas\" : Gpu_list.cmds[i].target == small ? \"small\" : Gpu_list.cmds[i].target == NULL ? \"screen\" : \"?\",",
              "					Gpu_list.cmds[i].src == canvas ? \"canvas\" : Gpu_list.cmds[i].src == small ? \"small\" : Gpu_list.cmds[i].src == NULL ? \"none\" : \"?\", (unsigned)Gpu_list.cmds[i].color);",
              "			return 1;",
              "		}",
              "		printf(\"ok\\n\");",
              "		return 0;",
              "	}"]
    lines += ["\tif (strcmp(argv[1], \"@gfx_gradient\") == 0) { /* flash/raster.c gradient_rect + Gpu_gradientStrip */",
              "\t\tconst int w = 24, h = 40;",
              "\t\tBitmapData *cpu = BitmapData_new(w, h, true, 0xFF00FF00u), *gpu = BitmapData_new(w, h, true, 0xFF00FF00u);",
              "\t\tBitmapData_pixelsNow(cpu);", "\t\tBitmapData_pixelsNow(gpu);",
              "\t\tgradient_into(cpu, w, h); /* not recorded: the scan lines */",
              "\t\tGpu_beginFrame(gpu);", "\t\tGpu_recording = true;",
              "\t\tgradient_into(gpu, w, h);",
              "\t\tGpu_recording = false;",
              "\t\tint commands = Gpu_list.count;",
              "\t\tbool strip = commands == 1 && Gpu_list.cmds[0].op == GPUCMD_IMAGE && Gpu_list.cmds[0].src != NULL && Gpu_list.cmds[0].src->height == h;",
              "\t\tGpu_playSoftware(&Gpu_list, gpu, false);",
              "\t\tint worst = 0;",
              "\t\tfor (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {",
              "\t\t\tuint32_t a = BitmapData_getPixel32(cpu, x, y), b = BitmapData_getPixel32(gpu, x, y);",
              "\t\t\tfor (int k = 0; k < 32; k += 8) { int d = abs((int)((a >> k) & 255) - (int)((b >> k) & 255)); if (d > worst) worst = d; }",
              "\t\t}",
              "\t\tprintf(\"%d commands (one strip: %d), largest channel difference %d; top %08x bottom %08x\\n\", commands, (int)strip, worst,",
              "\t\t\t(unsigned)BitmapData_getPixel32(cpu, 3, 0), (unsigned)BitmapData_getPixel32(cpu, 3, h - 1));",
              "\t\tif (!strip || worst > 3) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c Gpu_gradientStrip (2026-11-27): the strip bitmaps of a frame are used again in the next one. The PC
    # player's copy of a strip (play_image) made a VIEW of it (flash.h, copy on write: pixelsShared). The next frame
    # took the strip's pixel pointer and THEN marked it written, which gave the strip a copy of its own: the new
    # colours went into the old block, the view's. Kingdom's sky was drawn with the haze colours of the frame before
    # (its sky blinked between two colours after the start, PC pictures)
    lines += ["\tif (strcmp(argv[1], \"@gfx_strip_shared\") == 0) { /* flash/gpu.c Gpu_gradientStrip: a shared strip */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;",
              "\t\tconst int h = 16;",
              "\t\tuint32_t red[16], blue[16];",
              "\t\tfor (int i = 0; i < h; i++) red[i] = 0xFFFF0000u, blue[i] = 0xFF0000FFu;",
              "\t\tBitmapData *screen = BitmapData_new(4, h, true, 0xFF000000u);",
              "\t\tBitmapData_pixelsNow(screen);",
              "\t\tGpu_beginFrame(screen);", "\t\tGpu_recording = true;",
              "\t\tbool rec1 = Gpu_gradientStrip(screen, 0, 0, 4, h, red, true);",
              "\t\tGpu_recording = false;",
              "\t\tBitmapData *strip = Gpu_list.count == 1 ? Gpu_list.cmds[0].src : NULL;",
              "\t\tGpu_playSoftware(&Gpu_list, screen, false);",
              "\t\tif (!rec1 || strip == NULL) { printf(\"no strip recorded\\n\"); return 1; }",
              "\t\t/* a view of the strip, as the PC player's copy of it makes one */",
              "\t\tBitmapData *view = BitmapData_new(1, h, true, 0);",
              "\t\tBitmapData_copyPixels(view, strip, Rectangle_new(0, 0, 1, h), Point_new(0, 0), false);",
              "\t\tbool shared = strip->pixelsShared;",
              "\t\tGpu_beginFrame(screen);", "\t\tGpu_recording = true;",
              "\t\tbool rec2 = Gpu_gradientStrip(screen, 0, 0, 4, h, blue, true);",
              "\t\tGpu_recording = false;",
              "\t\tbool same = Gpu_list.count == 1 && Gpu_list.cmds[0].src == strip;",
              "\t\tGpu_playSoftware(&Gpu_list, screen, false);",
              "\t\tuint32_t got = BitmapData_getPixel32(screen, 2, h / 2), old = BitmapData_getPixel32(view, 0, h / 2);",
              "\t\tprintf(\"strip shared by a view: %d, the same strip again: %d; drawn %08x (blue wanted), the view %08x (red wanted)\\n\",",
              "\t\t\t(int)shared, (int)same, (unsigned)got, (unsigned)old);",
              "\t\tif (!rec2 || got != 0xFF0000FFu || old != 0xFFFF0000u) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash.h BitmapData_rowsUniform (2026-12-03): what is said to have one colour a row must have it, after any mix of
    # fills, gradients, copies and single pixels, and the short ways taken for such bitmaps must give the pixels of the
    # long ones (the same calls on a bitmap whose rows are never known: rowsGen and solid taken away before each)
    lines += ["\tif (strcmp(argv[1], \"@rows_uniform\") == 0) { /* flash.h BitmapData_rowsUniform, flash/raster.c gradient_rows */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;",
              "\t\tconst int W = 40, H = 24;",
              "\t\tunsigned seed = 12345, known = 0, wrong = 0, differ = 0;",
              "\t\tfor (int opaque = 0; opaque < 2; opaque++) {",
              "\t\t\tBitmapData *a[2], *b[2];",
              "\t\t\tfor (int k = 0; k < 2; k++) {",
              "\t\t\t\ta[k] = BitmapData_new(W, H, !opaque, 0x80203040u); b[k] = BitmapData_new(W, H, !opaque, 0x80203040u);",
              "\t\t\t\tBitmapData_pixelsNow(a[k]); BitmapData_pixelsNow(b[k]);", "\t\t\t}",
              "\t\t\tfor (int step = 0; step < 4000; step++) {",
              "\t\t\t\tseed = seed * 1103515245u + 12345u;",
              "\t\t\t\tunsigned r = seed >> 8; int k = r & 1, op = (r >> 1) % 8, y = (r >> 5) % H, h = 1 + (r >> 11) % H;",
              "\t\t\t\tuint32_t c = (r & 0x10000) ? 0xFF000000u | r : r * 2654435761u;",
              "\t\t\t\tbool side = op >= 5 && ((r >> 17) & 3) != 0; /* the writes that end it: less often */",
              "\t\t\t\tfor (int who = 0; who < 2; who++) {",
              "\t\t\t\t\tBitmapData **v = who ? b : a;",
              "\t\t\t\t\tif (who) b[0]->rowsGen = b[1]->rowsGen = 0, b[0]->solid = b[1]->solid = false;",
              "\t\t\t\t\tif (op == 0) BitmapData_fillRect(v[k], Rectangle_new(0, 0, W, H), c);",
              "\t\t\t\t\telse if (op == 1 || (side && op == 5)) BitmapData_fillRect(v[k], Rectangle_new(-3, y, W + 9, h), c);",
              "\t\t\t\t\telse if (op == 2 || op == 3 || (side && op == 6)) gradient_into(v[k], W, op == 3 ? H : h);",
              "\t\t\t\t\telse if (op == 4 || side) BitmapData_copyPixels(v[k], v[1 - k], Rectangle_new(0, 0, W, H), Point_new(0, 0), false);",
              "\t\t\t\t\telse if (op == 5) BitmapData_setPixel32(v[k], (int)(r >> 3) % W, y, c);",
              "\t\t\t\t\telse if (op == 6) gradient_into(v[k], W - 1 - (int)((r >> 3) % 9), h);",
              "\t\t\t\t\telse BitmapData_fillRect(v[k], Rectangle_new(1 + (r >> 3) % 9, y, 20, h), c);",
              "\t\t\t\t}",
              "\t\t\t\tconst uint32_t *p = BitmapData_pixelsNow(a[k]), *q = BitmapData_pixelsNow(b[k]);",
              "\t\t\t\tdiffer += memcmp(p, q, sizeof(uint32_t) * W * H) != 0;",
              "\t\t\t\tif (BitmapData_rowsUniform(a[k])) {",
              "\t\t\t\t\tknown++;",
              "\t\t\t\t\tfor (int yy = 0; yy < H; yy++) for (int x = 1; x < W; x++) if (p[yy * W + x] != p[yy * W]) { wrong++; yy = H; break; }",
              "\t\t\t\t}", "\t\t\t}", "\t\t}",
              "\t\tprintf(\"rows known to be one colour %u times of 8000, wrongly %u; pixels differ from the long way %u times\\n\", known, wrong, differ);",
              "\t\tif (known < 2000 || wrong || differ) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/filters.c perlinNoise (2026-12-03): the terms of a column and of a row are worked out once. The sum is that of
    # the pixels the code before gave (every term for every pixel), for 24 mixes of octaves, offsets, sizes and kinds
    lines += ["\tif (strcmp(argv[1], \"@noise_same\") == 0) { /* flash/filters.c BitmapData_perlinNoise */",
              "\t\tuint32_t sum = 2166136261u;",
              "\t\tfor (int k = 0; k < 24; k++) {",
              "\t\t\tBitmapData *bd = BitmapData_new(37 + k, 21 + k % 5, k % 3 != 0, 0);",
              "\t\t\tPoint at[3] = {Point_new(k * 13.7 - 60, 4.2 * k), Point_new(-k * 3.0, 0.2), Point_new(7, -9.9 * k)};",
              "\t\t\tBitmapData_perlinNoise(bd, k % 7 == 6 ? 0 : 32 - k, 4 + k * 0.3, 1 + k % 5, 12312 - 700 * k, false, (k & 1) != 0, 1 + k % 15, (k & 2) != 0, at, k % 4);",
              "\t\t\tconst uint32_t *p = BitmapData_pixelsNow(bd);",
              "\t\t\tfor (int i = 0; i < bd->width * bd->height; i++) sum = (sum ^ p[i]) * 16777619u;",
              "\t\t}",
              "\t\tprintf(\"sum of the pixels %08x\\n\", (unsigned)sum);",
              "\t\tif (sum != 0x62e555fdu) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c canvas_early (2026-12-03): a new camera buffer of the size of an earlier one that was painted every frame
    # is a GPU surface from its first draw; not a bitmap no Bitmap shows, nor one that already has pixels of its own,
    # nor a size whose canvas was written pixel by pixel
    lines += ["\tif (strcmp(argv[1], \"@gfx_canvas_early\") == 0) { /* flash/gpu.c canvas_early */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120;",
              "\t\tBitmapData *screen = BitmapData_new(W, H, false, 0xFF000000u), *man = BitmapData_new(8, 8, true, 0xFF00FF00u), *c[5];",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_setPixel32(man, 1, 1, 0xFF0000FFu);",
              "\t\tGpu_autoSurfaces = true; Gpu_playNow = test_no_play;",
              "\t\tint first[5] = {0, 0, 0, 0, 0}, wrong = 0;",
              "\t\tfor (int k = 0; k < 5; k++) {",
              "\t\t\tc[k] = BitmapData_new(W, H, true, 0xFF000000u);",
              "\t\t\tif (k != 2) Gpu_stageBitmap(c[k]);",
              "\t\t\tif (k == 3) BitmapData_setPixel32(c[k], 5, 5, 0xFFFFFFFFu);",
              "\t\t\tfor (int f = 1; f <= 4; f++) {",
              "\t\t\t\tGpu_beginFrame(screen);", "\t\t\t\tGpu_recording = true;",
              "\t\t\t\tif (k != 3 || f > 1) BitmapData_fillRect(c[k], Rectangle_new(0, 0, W, H), 0xFF800000u + (uint32_t)f);",
              "\t\t\t\tBitmapData_copyPixels(c[k], man, Rectangle_new(0, 0, 8, 8), Point_new(10 * f, 20), true);",
              "\t\t\t\tif (c[k]->gpuSurface && first[k] == 0) first[k] = f;",
              "\t\t\t\tMatrix one = {1, 0, 0, 1, 0, 0};",
              "\t\t\t\tBitmapData_draw(screen, c[k], &one, NULL, NULL, NULL, false);",
              "\t\t\t\tGpu_recording = false;",
              "\t\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true);",
              "\t\t\t\tuint32_t a = BitmapData_getPixel32(screen, 10 * f, 20), b = BitmapData_getPixel32(screen, 10 * f + 1, 21), d = BitmapData_getPixel32(screen, 100, 100);",
              "\t\t\t\twrong += a != 0xFF00FF00u || b != 0xFF0000FFu || (d != 0xFF800000u + (uint32_t)f && !(k == 3 && f == 1));",
              "\t\t\t}",
              "\t\t\tif (k == 3) { /* the canvas written pixel by pixel while recording: back to the CPU, its size not early any more */",
              "\t\t\t\tGpu_beginFrame(screen); Gpu_recording = true;",
              "\t\t\t\tBitmapData_copyPixels(c[k], man, Rectangle_new(0, 0, 8, 8), Point_new(9, 9), true); /* (something the platform had to play first) */",
              "\t\t\t\tBitmapData_setPixel32(c[k], 3, 3, 0xFFFFFFFFu);",
              "\t\t\t\tGpu_recording = false;", "\t\t\t}", "\t\t}",
              "\t\tprintf(\"a surface from frame: the first canvas %d, the next one %d, not shown by a Bitmap %d, with a pixel of its own %d, after a canvas written by pixel %d; wrong pictures %d\\n\",",
              "\t\t\tfirst[0], first[1], first[2], first[3], first[4], wrong);",
              "\t\tif (first[0] < 2 || first[1] != 1 || first[2] == 1 || first[3] == 1 || first[4] == 1 || wrong) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/flash.c draw_over (2026-12-03): BitmapData.draw in normal mode without a colour transform has loops of its own.
    # The sum is that of the pixels the code before gave, for 64 mixes of scale, mirror, place, clip and transparency
    lines += ["\tif (strcmp(argv[1], \"@draw_same\") == 0) { /* flash/flash.c BitmapData_draw on the CPU */",
              "\t\tuint32_t sum = 2166136261u, seed = 99;",
              "\t\tfor (int k = 0; k < 64; k++) {",
              "\t\t\tBitmapData *s = BitmapData_new(23 + k % 9, 11 + k % 5, k % 4 != 1, 0), *d = BitmapData_new(31, 17, (k & 2) != 0, 0x60203040u);",
              "\t\t\tfor (int i = 0; i < s->width * s->height; i++) {",
              "\t\t\t\tseed = seed * 1103515245u + 12345u;",
              "\t\t\t\tBitmapData_setPixel32(s, i % s->width, i / s->width, (seed & 0x30000) == 0 ? seed : (seed & 0x10000) ? seed | 0xFF000000u : 0);",
              "\t\t\t}",
              "\t\t\tMatrix m = {k & 1 ? -1 : 1, 0, 0, k % 8 == 5 ? -1 : 1, k & 1 ? s->width : 0, k % 8 == 5 ? s->height : 0};",
              "\t\t\tif (k >= 24) m.a *= 1 + (k % 5) * 0.37, m.d *= 1 + (k % 3) * 0.5, m.tx += k % 13 - 6.3, m.ty += k % 7 - 3;",
              "\t\t\tif (k >= 48) m.a = m.d = 1, m.tx = k - 57, m.ty = 51 - k;",
              "\t\t\tRectangle clipTo = Rectangle_new(2, 1, 20, 12);",
              "\t\t\tBitmapData_draw(d, s, k == 0 ? NULL : &m, NULL, NULL, k % 6 == 4 ? &clipTo : NULL, false);",
              "\t\t\tconst uint32_t *p = BitmapData_pixelsNow(d);",
              "\t\t\tfor (int i = 0; i < d->width * d->height; i++) sum = (sum ^ p[i]) * 16777619u;",
              "\t\t}",
              "\t\tprintf(\"sum of the pixels %08x\\n\", (unsigned)sum);",
              "\t\tif (sum != 0x436c8feau) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # as3gc.c MINOR_WORK_MAX (2026-12-03): many old blocks made, few young bytes: the next safe point does a minor
    # collection before its work is long (Pathfinding: 20 000 blocks, 38 ms); a few blocks do not start one
    lines += ["\tif (strcmp(argv[1], \"@gc_minor_pace\") == 0) {",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;", "\t\tas3_gc_nursery = as3_gc_remembering = true;",
              "\t\tas3_gc_minor_at_safe_point();",
              "\t\tuint32_t before = as3_gc_minors;",
              "\t\tfor (int i = 0; i < 500; i++) as3_alloc(24);",
              "\t\tas3_gc_safe_point();",
              "\t\tuint32_t few = as3_gc_minors - before;",
              "\t\tfor (int i = 0; i < 9000; i++) as3_alloc(24);",
              "\t\tas3_gc_safe_point();",
              "\t\tprintf(\"minor collections: after 500 old blocks %u, after 9000 more %u\\n\", (unsigned)few, (unsigned)(as3_gc_minors - before));",
              "\t\tif (few != 0 || as3_gc_minors - before != 1) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c Gpu_copyOutside (2026-12-03): what it drops at once is what copy_record drops after its whole way
    lines += ["\tif (strcmp(argv[1], \"@gfx_copy_outside\") == 0) {",
              "\t\tBitmapData *screen = BitmapData_new(200, 100, false, 0xFF000000u), *tile = BitmapData_new(48, 16, true, 0);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_setPixel32(tile, 1, 1, 0xFF0000FFu);",
              "\t\tGpu_beginFrame(screen);", "\t\tGpu_recording = true;",
              "\t\tuint32_t seed = 7; int dropped = 0, wrong = 0, recorded = 0;",
              "\t\tfor (int k = 0; k < 40000; k++) {",
              "\t\t\tdouble v[6];",
              "\t\t\tfor (int i = 0; i < 6; i++) seed = seed * 1103515245u + 12345u, v[i] = (seed >> 8) % 10000 / 10000.0;",
              "\t\t\tRectangle r = Rectangle_new(v[0] * 60 - 10, v[1] * 24 - 6, v[2] * 50, v[3] * 20);",
              "\t\t\tPoint p = Point_new(v[4] * 500 - 200, v[5] * 200 - 60);",
              "\t\t\tif (k % 3 == 0) r.x = floor(r.x), r.y = floor(r.y), r.width = floor(r.width), r.height = floor(r.height), p.x = floor(p.x) - 0.0000001, p.y = floor(p.y) - 0.0000001;",
              "\t\t\tbool out = Gpu_copyOutside(screen, &r, &p);",
              "\t\t\tint before = Gpu_list.count;",
              "\t\t\tGpu_copyPixels(screen, tile, r, p, true); /* the long way */",
              "\t\t\tdropped += out; recorded += Gpu_list.count > before;",
              "\t\t\twrong += out && Gpu_list.count > before;",
              "\t\t}",
              "\t\tRectangle r = Rectangle_new(0, 0, 48, 16); Point p = Point_new(NAN, NAN);",
              "\t\twrong += Gpu_copyOutside(screen, &r, &p) || Gpu_copyOutside(tile, &r, &(Point){900, 900});",
              "\t\tprintf(\"of 40000 copies %d dropped at once, %d recorded, %d dropped that would be recorded\\n\", dropped, recorded, wrong);",
              "\t\tif (wrong || dropped < 10000 || recorded < 5000) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c play_image (2026-12-03): a turned picture that was recorded and is played by the CPU is the whole
    # picture, as drawn at once
    lines += ["\tif (strcmp(argv[1], \"@gfx_turned\") == 0) {",
              "\t\tBitmapData *src = BitmapData_new(10, 10, true, 0xFFFF0000u), *a = BitmapData_new(40, 40, true, 0xFF000000u), *b = BitmapData_new(40, 40, true, 0xFF000000u);",
              "\t\tBitmapData_pixelsNow(src); BitmapData_pixelsNow(a); BitmapData_pixelsNow(b);",
              "\t\tint bad = 0;",
              "\t\tfor (int k = 0; k < 24; k++) for (int smooth = 0; smooth < 2; smooth++) {",
              "\t\t\tNumber t = k * 0.2618 + 0.05;",
              "\t\t\tMatrix m = {1.5 * cos(t), 1.5 * sin(t), -1.5 * sin(t), 1.5 * cos(t), 20, 20};",
              "\t\t\tBitmapData_fillRect(a, Rectangle_new(0, 0, 40, 40), 0xFF000000u);",
              "\t\t\tBitmapData_draw(a, src, &m, NULL, NULL, NULL, smooth != 0);",
              "\t\t\tGpu_beginFrame(b); Gpu_recording = true;",
              "\t\t\tBitmapData_fillRect(b, Rectangle_new(0, 0, 40, 40), 0xFF000000u);",
              "\t\t\tBitmapData_draw(b, src, &m, NULL, NULL, NULL, smooth != 0);",
              "\t\t\tGpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, b, NULL, false, true);",
              "\t\t\tint lost = 0;",
              "\t\t\tfor (int y = 0; y < 40; y++) for (int x = 0; x < 40; x++) lost += BitmapData_getPixel32(a, x, y) >> 16 != BitmapData_getPixel32(b, x, y) >> 16;",
              "\t\t\tif (lost > 8) { if (bad++ < 4) printf(\"%d degrees, smooth %d: %d pixels differ\\n\", k * 15, smooth, lost); }",
              "\t\t}",
              "\t\tif (bad) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c draw_record (2026-12-03): a draw with a clip rectangle that only scales and moves is recorded as that part of
    # its source. It was drawn on the CPU and sent to the GPU in every frame: a map on the lower screen cost 2.7 ms. The same
    # picture as drawn at once; a turned one is still right (it goes the old way)
    lines += ["\tif (strcmp(argv[1], \"@gfx_clip\") == 0) {",
              "\t\tBitmapData *src = BitmapData_new(24, 20, true, 0), *a = BitmapData_new(64, 48, true, 0xFF000000u), *b = BitmapData_new(64, 48, true, 0xFF000000u);",
              "\t\tfor (int y = 0; y < 20; y++) for (int x = 0; x < 24; x++) BitmapData_setPixel32(src, x, y, (x + y) % 5 == 0 ? 0 : 0xFF000000u | (uint32_t)(x * 10) << 16 | (uint32_t)(y * 12) << 8 | 0x40);",
              "\t\tBitmapData_pixelsNow(a); BitmapData_pixelsNow(b);",
              "\t\tstatic const double scales[] = {1, 2, 3, 1.5, 0.5, 0.375}; /* (exact as float: 0.3 is not, a pixel between two texels may take the other one) */",
              "\t\tstatic const int clips[][4] = {{8, 6, 30, 20}, {0, 0, 64, 48}, {-5, -5, 20, 20}, {50, 40, 40, 40}, {20, 10, 1, 1}, {9, 7, 13, 11}};",
              "\t\tint bad = 0;",
              "\t\tfor (int k = 0; k < 6; k++) for (int c = 0; c < 6; c++) for (int at = -30; at <= 12; at += 7) for (int turned = 0; turned < 2; turned++) {",
              "\t\t\tMatrix m = {scales[k], turned ? 0.4 : 0, turned ? -0.4 : 0, scales[k], at, at / 2};",
              "\t\t\tRectangle clip = Rectangle_new(clips[c][0], clips[c][1], clips[c][2], clips[c][3]);",
              "\t\t\tColorTransform ct = ColorTransform_new(1, 0.5, 1, 1, 0, 0, 0, 0);",
              "\t\t\tBitmapData_fillRect(a, Rectangle_new(0, 0, 64, 48), 0xFF102030u);",
              "\t\t\tBitmapData_draw(a, src, &m, c & 1 ? &ct : NULL, NULL, &clip, false);",
              "\t\t\tGpu_beginFrame(b); Gpu_recording = true;",
              "\t\t\tBitmapData_fillRect(b, Rectangle_new(0, 0, 64, 48), 0xFF102030u);",
              "\t\t\tint before = Gpu_list.count;",
              "\t\t\tBitmapData_draw(b, src, &m, c & 1 ? &ct : NULL, NULL, &clip, false);",
              "\t\t\tGpu_recording = false;",
              "\t\t\tif (!turned && Gpu_list.count > before && Gpu_list.cmds[before].src != src) { if (bad++ < 4) printf(\"scale %g clip %d at %d: not drawn from its source\\n\", scales[k], c, at); }",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, b, NULL, false, true);",
              "\t\t\tint outside = 0, inside = 0;",
              "\t\t\tfor (int y = 0; y < 48; y++) for (int x = 0; x < 64; x++) if (BitmapData_getPixel32(a, x, y) != BitmapData_getPixel32(b, x, y)) {",
              "\t\t\t\tif (x >= clip.x && y >= clip.y && x < clip.x + clip.width && y < clip.y + clip.height) inside++; else outside++;",
              "\t\t\t}",
              "\t\t\tif (outside || inside) { if (bad++ < 12) printf(\"scale %g clip %d at %d turned %d: %d pixels differ in the clip, %d outside\\n\", scales[k], c, at, turned, inside, outside); }",
              "\t\t}",
              "\t\tif (bad) { printf(\"%d bad\\n\", bad); return 1; }",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c Gpu_copyJoins (2026-12-03): copies of one sheet into one picture, one after the other, are pieces of one command.
    # The same random copies with and without it, in both eyes: the same pictures. Between them the sheet is written, another
    # one is copied, the shift changes, copies cover the whole picture or lie outside, and a copy of the picture is taken
    lines += ["\tif (strcmp(argv[1], \"@gfx_pieces\") == 0) {",
              "\t\tBitmapData *sheet[3], *screen = BitmapData_new(96, 64, false, 0xFF000000u), *eye[2][2];",
              "\t\tuint32_t rnd = 12345;",
              "\t\t#define R(n) ((int)((rnd = rnd * 1103515245u + 12345u) >> 16 & 0x7FFF) % (n))",
              "\t\tfor (int i = 0; i < 3; i++) {",
              "\t\t\tsheet[i] = BitmapData_new(i == 2 ? 100 : 64, i == 2 ? 70 : 16, i != 1, 0);",
              "\t\t\tfor (int y = 0; y < sheet[i]->height; y++) for (int x = 0; x < sheet[i]->width; x++) BitmapData_setPixel32(sheet[i], x, y, R(4) == 0 ? 0 : (R(3) == 0 ? 0x80000000u : 0xFF000000u) | (uint32_t)(R(256) << 16 | R(256) << 8 | R(256)));",
              "\t\t}",
              "\t\tfor (int k = 0; k < 4; k++) eye[k / 2][k % 2] = BitmapData_new(96, 64, false, 0xFF000000u);",
              "\t\tint bad = 0, joined = 0, most = 0, least = 0;",
              "\t\tfor (int round = 0; round < 300; round++) {",
              "\t\t\tuint32_t seed = rnd;",
              "\t\t\tBitmapData *before = BitmapData_new(64, 16, true, 0);",
              "\t\t\tBitmapData_copyPixels(before, sheet[0], Rectangle_new(0, 0, 64, 16), Point_new(0, 0), false);",
              "\t\t\tfor (int way = 0; way < 2; way++) {",
              "\t\t\t\trnd = seed; Gpu_noPieces = way == 0;",
              "\t\t\t\tBitmapData_copyPixels(sheet[0], before, Rectangle_new(0, 0, 64, 16), Point_new(0, 0), false);",
              "\t\t\t\tBitmapData *canvas = BitmapData_new(96, 64, true, 0), *taken = BitmapData_new(96, 64, true, 0);",
              "\t\t\t\tcanvas->gpuSurface = true; canvas->gpuAuto = true; canvas->stageCanvas = true;",
              "\t\t\t\tGpu_autoSurfaces = true;",
              "\t\t\t\tGpu_beginFrame(screen); Gpu_recording = true;",
              "\t\t\t\tBitmapData_fillRect(canvas, Rectangle_new(0, 0, 96, 64), 0xFF204060u);",
              "\t\t\t\tint n = 20 + R(60), from = R(3); bool merge = R(2) != 0;",
              "\t\t\t\tfor (int i = 0; i < n; i++) {",
              "\t\t\t\t\tint what = R(40);",
              "\t\t\t\t\tif (what == 0) BitmapData_fillRect(sheet[0], Rectangle_new(R(50), R(10), 5, 5), 0xFF00FF00u);",
              "\t\t\t\t\tif (what == 1) BitmapData_copyPixels(taken, canvas, Rectangle_new(0, 0, 96, 64), Point_new(0, 0), false);",
              "\t\t\t\t\tif (what == 2) BitmapData_copyPixels(canvas, taken, Rectangle_new(0, 0, 40, 30), Point_new(R(60), R(40)), true);",
              "\t\t\t\t\tif (what == 3 || what == 4) Stereo_dx = R(9) - 4;",
              "\t\t\t\t\tif (what == 5) merge = !merge;",
              "\t\t\t\t\tif (what >= 6 && what <= 9) from = R(3);",
              "\t\t\t\t\tif (what == 10) BitmapData_copyPixels(canvas, sheet[2], Rectangle_new(0, 0, 100, 70), Point_new(0, 0), false);",
              "\t\t\t\t\tBitmapData_copyPixels(canvas, sheet[from], Rectangle_new(R(9) * 8 - 4 + R(2) * 0.5, R(3) * 8 - 4, 8 + R(9), 8), Point_new(R(120) - 16 + R(2) * 0.25, R(80) - 10), merge);",
              "\t\t\t\t}",
              "\t\t\t\tStereo_dx = 0;",
              "\t\t\t\tBitmapData_draw(screen, canvas, NULL, NULL, NULL, NULL, false);",
              "\t\t\t\tGpu_recording = false;",
              "\t\t\t\tif (way) least += Gpu_list.count, joined += Gpu_list.segCount; else most += Gpu_list.count;",
              "\t\t\t\tfor (int e = 0; e < 2; e++) { BitmapData_fillRect(eye[way][e], Rectangle_new(0, 0, 96, 64), 0xFF000000u); Gpu_playSoftware(&Gpu_list, eye[way][e], e != 0); }",
              "\t\t\t}",
              "\t\t\tfor (int e = 0; e < 2; e++) {",
              "\t\t\t\tint differ = 0;",
              "\t\t\t\tfor (int y = 0; y < 64; y++) for (int x = 0; x < 96; x++) differ += BitmapData_getPixel32(eye[0][e], x, y) != BitmapData_getPixel32(eye[1][e], x, y);",
              "\t\t\t\tif (differ && bad++ < 6) printf(\"round %d, %s eye: %d pixels differ\\n\", round, e ? \"right\" : \"left\", differ);",
              "\t\t\t}",
              "\t\t}",
              "\t\tGpu_noPieces = false;",
              "\t\tif (bad || least * 2 > most || joined < 3000) { printf(\"%d bad; %d commands instead of %d, %d pieces\\n\", bad, least, most, joined); return 1; }",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # platform/common/pen.c (2026-12-03): the stylus as a mouse, frame by frame: . = button up and the mouse elsewhere or
    # resting, o = over (a touch, the button up), D = down; the digit is where the mouse is
    lines += ["\tif (strcmp(argv[1], \"@pen\") == 0) {",
              "\t\tstatic const struct { const char *name, *touch; bool release; const char *want; } t[] = {",
              "\t\t\t{\"a touch\", \"-1123--\", false, \".0o1D1D2D3.3.3\"},",
              "\t\t\t{\"one frame long\", \"-4---\", false, \".0o4D4.4.4\"},",
              "\t\t\t{\"two touches\", \"1-22-\", false, \"o1D1.1o2D2\"},",
              "\t\t\t{\"on release\", \"-1123--\", true, \".0o1o1o2o3D3.3\"},",
              "\t\t\t{\"on release, one frame\", \"5---\", true, \"o5D5.5.5\"},",
              "\t\t\t{\"on release, again at once\", \"1-22--\", true, \"o1D1.1o2D2.2\"}};",
              "\t\tint bad = 0;",
              "\t\tfor (int k = 0; k < (int)(sizeof t / sizeof t[0]); k++) {",
              "\t\t\tPen pen = {0}; char got[64]; int n = 0;",
              "\t\t\tfor (const char *c = t[k].touch; *c; c++) {",
              "\t\t\t\tbool down = Pen_step(&pen, *c != '-', *c - '0', 7, pen.phase == PEN_UP && t[k].release);",
              "\t\t\t\tgot[n++] = down ? 'D' : pen.phase == PEN_OVER ? 'o' : '.';",
              "\t\t\t\tgot[n++] = (char)('0' + (int)pen.x);",
              "\t\t\t}",
              "\t\t\tgot[n] = 0;",
              "\t\t\tif (strcmp(got, t[k].want) != 0) { printf(\"%s: %s instead of %s\\n\", t[k].name, got, t[k].want); bad++; }",
              "\t\t}",
              "\t\tif (bad) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # platform/common/mapview.c (2026-12-03): a map of 100 x 50 in a window of 80 x 40 pixels: it follows the player, stops at the
    # edges, the stylus pulls it, it comes back when the player goes on, and a map smaller than the window is in the middle
    lines += ["\tif (strcmp(argv[1], \"@map_view\") == 0) {",
              "\t\tstatic const double zooms[3] = {1, 2, 4};",
              "\t\tMapView v = {2}; int l = 0, t = 0, bad = 0;",
              "#define AT(what, wantL, wantT) if (l != (wantL) || t != (wantT)) { printf(\"%s: %d, %d instead of %d, %d\\n\", what, l, t, wantL, wantT); bad++; }",
              "#define STEP(hx, hy, on, px, py) MapView_step(&v, 80, 40, 100, 50, hx, hy, on, px, py, &l, &t)",
              "\t\tSTEP(50, 25, false, 0, 0); AT(\"at the player\", -60, -30)",
              "\t\tfor (int i = 0; i < 60; i++) { STEP(2, 2, false, 0, 0); } AT(\"at the edge\", 0, 0)",
              "\t\tfor (int i = 0; i < 60; i++) { STEP(99, 49, false, 0, 0); } AT(\"at the other edge\", -120, -60)",
              "\t\tSTEP(99, 49, true, 10, 10); AT(\"touched\", -120, -60)",
              "\t\tSTEP(99, 49, true, 30, 15); AT(\"pulled\", -100, -55)",
              "\t\tfor (int i = 0; i < 60; i++) { STEP(99, 49, false, 0, 0); } AT(\"stays\", -100, -55)",
              "\t\tSTEP(99, 49, true, 70, 30); AT(\"touched elsewhere\", -100, -55)",
              "\t\tfor (int i = 0; i < 60; i++) { STEP(50, 25, false, 0, 0); } AT(\"back to the player\", -60, -30)",
              "\t\tif (MapView_zoom(&v, zooms, 3, 1) != true || v.zoom != 4 || MapView_zoom(&v, zooms, 3, 1) || v.zoom != 4) { printf(\"larger: %g\\n\", v.zoom); bad++; }",
              "\t\tSTEP(50, 25, false, 0, 0); AT(\"larger\", -160, -80)",
              "\t\tMapView_zoom(&v, zooms, 3, -1); MapView_zoom(&v, zooms, 3, -1);",
              "\t\tif (v.zoom != 1 || MapView_zoom(&v, zooms, 3, -1)) { printf(\"smaller: %g\\n\", v.zoom); bad++; }",
              "\t\tMapView_step(&v, 200, 100, 100, 50, 3, 3, false, 0, 0, &l, &t); AT(\"smaller than the window\", 50, 25)",
              "\t\tif (bad) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # platform/common/playlog.c -> script.c (2026-12-03): a recorded play comes back as it was: 5000 frames of clock,
    # buttons, stylus, focus and state, the clock once backwards and once far ahead, the file cut off in between
    lines += ["\tif (strcmp(argv[1], \"@play_log\") == 0) {",
              "\t\tenum { N = 5000 };",
              "\t\tstatic struct { uint32_t b; bool t, away; int x, y; int32_t clock; } in[N];",
              "\t\tuint32_t seed = 5; int32_t clock = 0; uint32_t b = 0; bool t = false; int x = 0, y = 0;",
              "\t\tFILE *f = fopen(\"play_log_test.txt\", \"w\");",
              "\t\tPlayLog_begin(f, 12345, 1796270000123LL, 0.5f);",
              "\t\tfor (int k = 0; k < N; k++) {",
              "\t\t\tseed = seed * 1103515245u + 12345u;",
              "\t\t\tuint32_t r = seed >> 8;",
              "\t\t\tif (r % 7 == 0) b ^= 1u << (r >> 4) % 4;",
              "\t\t\tif (r % 31 == 0) t = !t;",
              "\t\t\tif (t && r % 3 == 0) x = (int)(r >> 5) % 320, y = (int)(r >> 14) % 240;",
              "\t\t\tclock += k == 2000 ? -500 : k == 3000 ? 250000 : r % 2 ? 16 : 17;",
              "\t\t\tin[k].b = b, in[k].t = t, in[k].x = x, in[k].y = y, in[k].clock = clock, in[k].away = k == 1234;",
              "\t\t\tif (k == 1234) PlayLog_away((uint32_t)k, 1796270999000LL);",
              "\t\t\tif (k % 60 == 0) PlayLog_check((uint32_t)k, (uint32_t)k * 2654435761u);",
              "\t\t\tPlayLog_frame((uint32_t)k, b, t, x, y, clock);",
              "\t\t\tif (k == 2500) PlayLog_flush();",
              "\t\t}",
              "\t\tPlayLog_end(N);",
              "\t\tint events = Script_load(\"play_log_test.txt\"), wrong = 0;",
              "\t\tScriptState s = {0};",
              "\t\tScript_stateFn = play_log_state;",
              "\t\tfor (int k = 0; k < N; k++) {",
              "\t\t\tplayLogState = (uint32_t)k * 2654435761u;",
              "\t\t\tif (k == 4500) playLogState++; /* another state there: told */",
              "\t\t\tScript_apply((uint32_t)k, &s);",
              "\t\t\twrong += s.buttons != in[k].b || s.touching != in[k].t || (s.touching && (s.touchX != in[k].x || s.touchY != in[k].y)) ||",
              "\t\t\t\ts.clockMs != in[k].clock || !s.clockSet || s.away != in[k].away;",
              "\t\t\ts.away = false;",
              "\t\t}",
              "\t\tf = fopen(\"play_log_test.txt\", \"rb\"); fseek(f, 0, SEEK_END); long size = ftell(f); fclose(f); remove(\"play_log_test.txt\");",
              "\t\tprintf(\"%d events, %d frames not as they were, seed %d, date %d, checks %u, different %u at %u, %ld bytes\\n\", events, wrong,",
              "\t\t\tScript_random == 12345, Script_date == 1796270999000LL, (unsigned)Script_checks, (unsigned)Script_differs, (unsigned)Script_differsAt, size);",
              "\t\tif (wrong || Script_random != 12345 || Script_checks != 84 || Script_differs != 1 || Script_differsAt != 4500) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # as3rt.c xml_element (2026-12-03): names shared, the attributes' tables made once, blank text not copied. The sum is
    # that of the tree the code before made: odd spaces, entities, 40 attributes, the same attribute twice, CDATA
    lines += ["\tif (strcmp(argv[1], \"@xml_same\") == 0) {",
              "\t\tchar *text = malloc(200000), *q = text;",
              "\t\tq += sprintf(q, \"<?xml version='1.0'?><!-- c --><!DOCTYPE m>\\n<map w = \\\"12\\\" h='007' e=\\\"a&lt;b&amp;&bad;&quot;\\\" e=\\\"2\\\" flag >\\n\\t \");",
              "\t\tuint32_t seed = 3;",
              "\t\tfor (int i = 0; i < 900; i++) {",
              "\t\t\tseed = seed * 1103515245u + 12345u;",
              "\t\t\tuint32_t r = seed >> 9;",
              "\t\t\tq += sprintf(q, \"<%s%u x=\\\"%u\\\" y='%u.%u' n%u=\\\"-%u\\\" z=''\", i % 3 ? \"obj\" : \"t\", r % 130, r % 5000, r % 90, r % 10, r % 200, r % 77);",
              "\t\t\tif (i == 400) for (int k = 0; k < 40; k++) q += sprintf(q, \" a%d=\\\"%d\\\"\", k, k * k);",
              "\t\t\tif (r % 4 == 0) q += sprintf(q, \"/>%s\", r % 8 ? \"\\n  \" : \"\");",
              "\t\t\telse if (r % 4 == 1) q += sprintf(q, \"> some &gt; text %u <in k=\\\"1\\\"/> \\t tail &#x; </e>\", r % 100);",
              "\t\t\telse if (r % 4 == 2) q += sprintf(q, \"><![CDATA[ <raw> & %u ]]> \\n</e>\\n\", r % 100);",
              "\t\t\telse q += sprintf(q, \">  \\n <in/>&amp;<in2 a='b'>0042</in2></e>\");",
              "\t\t}",
              "\t\tq += sprintf(q, \"</map>\");",
              "\t\tAs3Xml *x = Xml_parse(text);",
              "\t\tuint32_t sum = xml_sum(x, 2166136261u);",
              "\t\tbool tail = Xml_parse(\"<a b='1' \") != NULL && Xml_parse(\"<\") != NULL && Xml_parse(\"\") != NULL && strcmp(Xml_attr(Xml_parse(\"<a b='1\"), \"b\"), \"1\") == 0;",
              "\t\tXml_setAttr(x, \"w\", \"99\"); Xml_setAttr(x, \"new\", \"1\"); /* the tables grow afterwards as before */",
              "\t\tsum = xml_sum(x, sum);",
              "\t\tprintf(\"sum of the tree %08x, cut off texts %d\\n\", (unsigned)sum, tail);",
              "\t\tif (sum != 0x0353948fu || !tail) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c (2026-12-03): a canvas made a surface at its first draw (canvas_early) and then written by pixel is a CPU
    # bitmap again, but not for good (Anodyne's camera buffer: each state writes one pixel by pixel while it is set up);
    # a second time it is. A big buffer repainted every 7th frame (a tile map's) is a surface after two repaints (shown);
    # a small one changed as often is not, nor a big one changed every 300th frame
    lines += ["\tif (strcmp(argv[1], \"@gfx_canvas_again\") == 0) {",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();", "\t\tas3_gc_enabled = true;",
              "\t\tBitmapData *screen = BitmapData_new(160, 120, false, 0xFF000000u), *man = BitmapData_new(8, 8, true, 0xFF00FF00u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_setPixel32(man, 1, 1, 0xFF0000FFu);",
              "\t\tGpu_autoSurfaces = true; Gpu_playNow = test_no_play;", "\t\tMatrix one = {1, 0, 0, 1, 0, 0};",
              "\t\tbool was[6] = {0}; int again = 0;",
              "\t\tfor (int k = 0; k < 2; k++) {",
              "\t\t\tBitmapData *c = BitmapData_new(160, 120, true, 0xFF000000u);", "\t\t\tGpu_stageBitmap(c);",
              "\t\t\tfor (int f = 1; f <= 12; f++) {",
              "\t\t\t\tGpu_beginFrame(screen);", "\t\t\t\tGpu_recording = true;",
              "\t\t\t\tBitmapData_fillRect(c, Rectangle_new(0, 0, 160, 120), 0xFF800000u + (uint32_t)f);",
              "\t\t\t\tBitmapData_copyPixels(c, man, Rectangle_new(0, 0, 8, 8), Point_new(10 * f, 20), true);",
              "\t\t\t\tif (k == 1 && f == 1) was[0] = c->gpuSurface;",
              "\t\t\t\tif (k == 1 && (f == 1 || f == 8)) { BitmapData_setPixel32(c, 3, 3, 0xFFFFFFFFu); was[f == 1 ? 1 : 4] = c->gpuSurface; }",
              "\t\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false);",
              "\t\t\t\tif (k == 1 && f == 7) was[2] = c->gpuSurface;", "\t\t\t\tif (k == 1 && f == 12) was[5] = c->gpuSurface;",
              "\t\t\t\tGpu_recording = false;", "\t\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true);", "\t\t\t}", "\t\t}",
              "\t\tagain = was[0] && !was[1] && was[2] && !was[4] && !was[5];",
              "\t\tint at[3] = {0, 0, 0};",
              "\t\tfor (int k = 0; k < 3; k++) {",
              "\t\t\tBitmapData *room = BitmapData_new(500, 400, false, 0), *map = k == 1 ? BitmapData_new(160, 120, true, 0) : BitmapData_new(416, 256, true, 0);",
              "\t\t\tint every = k == 2 ? 300 : 7;", "\t\t\tBitmapData *cam = BitmapData_new(500, 400, false, 0);", "\t\t\tcam->gpuSurface = true; /* the camera buffer the map is drawn into */",
              "\t\t\tfor (int f = 0; f < every * 3 + 2; f++) {",
              "\t\t\t\tGpu_beginFrame(room);", "\t\t\t\tGpu_recording = true;",
              "\t\t\t\tif (f % every == 0) {",
              "\t\t\t\t\tBitmapData_fillRect(map, Rectangle_new(0, 0, map->width, map->height), 0);",
              "\t\t\t\t\tBitmapData_copyPixels(map, man, Rectangle_new(0, 0, 8, 8), Point_new(f % 90, 20), true);", "\t\t\t\t}",
              "\t\t\t\tBitmapData_copyPixels(cam, map, Rectangle_new(0, 0, map->width, map->height), Point_new(0, 0), true);",
              "\t\t\t\tif (map->gpuSurface && at[k] == 0) at[k] = f + 1;",
              "\t\t\t\tGpu_recording = false;", "\t\t\t}", "\t\t}",
              "\t\tprintf(\"early %d, written %d, a surface again %d, written again %d, then %d; repainted every 7th frame: big at %d, small at %d; every 300th: at %d\\n\",",
              "\t\t\twas[0], was[1], was[2], was[4], was[5], at[0], at[1], at[2]);",
              "\t\tif (!again || at[0] == 0 || at[0] > 15 || at[1] != 0 || at[2] != 0) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # as3.h as3_floor (2026-12-03): the C library's floor, bit for bit
    lines += ["\tif (strcmp(argv[1], \"@floor_same\") == 0) {",
              "\t\tstatic const double at[] = {0.0, -0.0, 0.5, -0.5, 1, -1, 1e-300, -1e-300, 2147483646.5, 2147483647.0, 2147483647.5, 2147483648.0, -2147483647.5, -2147483648.0, -2147483648.5, 1e300, -1e300, INFINITY, -INFINITY, NAN};",
              "\t\tint bad = 0; uint32_t r = 1;",
              "\t\tfor (int i = 0; i < 2000000; i++) {", "\t\t\tdouble x;", "\t\t\tr = r * 1664525u + 1013904223u;",
              "\t\t\tif (i < (int)(sizeof at / sizeof at[0])) x = at[i]; else x = ((double)r - 2147483648.0) / (double)(1u << (i % 31));",
              "\t\t\tdouble a = floor(x), b = (floor)(x);", "\t\t\tif (memcmp(&a, &b, sizeof a) != 0 && !(a != a && b != b)) bad++;", "\t\t}",
              "\t\tprintf(\"%d different\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c stereo_extend, play_into (2026-12-03): the right eye of a game that draws into a canvas (every translated
    # one). A far layer of the canvas's size leaves no gap at the left edge, a near one none at the right; the next frame,
    # with as many commands, is not the last one's picture; a bitmap that is not painted again keeps its picture
    lines += ["\tif (strcmp(argv[1], \"@stereo_canvas\") == 0) {",
              "\t\tstatic BitmapData *b[7]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 8;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u);",
              "\t\tBitmapData *far = b[3] = BitmapData_new(W, H, true, 0xFF0000C0u), *near = b[4] = BitmapData_new(W, 20, true, 0xFF00C000u), *still = b[5] = BitmapData_new(W, H, true, 0xFF101010u), *dot = b[6] = BitmapData_new(4, 4, true, 0xFFFFFFFFu);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(dot); BitmapData_setPixel32(dot, 0, 0, 0xFFEEEEEEu); Gpu_stageBitmap(c);",
              "\t\tBitmapData_pixelsNow(far); BitmapData_pixelsNow(near); for (int y = 0; y < H; y++) BitmapData_setPixel32(far, 80, y, 0xFF0000FFu); BitmapData_setPixel32(near, 80, 3, 0xFF00FF00u);",
              "\t\tfor (int f = 1; f <= 12; f++) {",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0;",
              "\t\t\tif (f < 6) BitmapData_fillRect(still, Rectangle_new(0, 0, W, H), 0xFF202020u + (uint32_t)f), BitmapData_copyPixels(still, dot, Rectangle_new(0, 0, 4, 4), Point_new(10, 100), true);",
              "\t\t\tBitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u + (uint32_t)f);",
              "\t\t\tint32_t was = Stereo_enter(1); BitmapData_copyPixels(c, far, Rectangle_new(0, 0, W, 60), Point_new(0, 0), true); Stereo_leave(was);",
              "\t\t\twas = Stereo_enter(-1); BitmapData_copyPixels(c, near, Rectangle_new(0, 0, W, 20), Point_new(0, 60), true); Stereo_leave(was);",
              "\t\t\tBitmapData_copyPixels(c, still, Rectangle_new(0, 100, 20, 10), Point_new(0, 100), true);",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 8) continue; /* (the canvases are surfaces now) */",
              "\t\t\tuint32_t got[6] = {BitmapData_getPixel32(right, 0, 10), BitmapData_getPixel32(right, 7, 10), BitmapData_getPixel32(right, 88, 10), BitmapData_getPixel32(right, W - 1, 65), BitmapData_getPixel32(right, 30, 90), BitmapData_getPixel32(right, 11, 101)};",
              "\t\t\tuint32_t want[6] = {0xFF0000C0u, 0xFF0000C0u, 0xFF0000FFu, 0xFF00C000u, 0xFF800000u + (uint32_t)f, 0xFFFFFFFFu};",
              "\t\t\tfor (int k = 0; k < 6; k++) if (got[k] != want[k] && bad++ < 8) printf(\"frame %d, place %d: %08x, not %08x\\n\", f, k, (unsigned)got[k], (unsigned)want[k]);",
              "\t\t\tif (BitmapData_getPixel32(screen, 0, 10) != 0xFF0000C0u || BitmapData_getPixel32(screen, 80, 10) != 0xFF0000FFu) bad++, printf(\"the left eye changed\\n\");",
              "\t\t}", "\t\tprintf(\"a surface %d, %d wrong\\n\", c->gpuSurface, bad);", "\t\tif (bad || !c->gpuSurface) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c tile_extend (2026-12-04): a tile map with a shift: beside the tile at the edge comes the same tile again, not
    # the next one of the sheet; a sprite at the edge has nothing beside it
    lines += ["\tif (strcmp(argv[1], \"@stereo_tiles\") == 0) {",
              "\t\tstatic BitmapData *b[5]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 5;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u);",
              "\t\tBitmapData *sheet = b[3] = BitmapData_new(48, 16, true, 0xFFFFFF00u), *man = b[4] = BitmapData_new(64, 10, true, 0xFFFF00FFu); BitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(sheet); BitmapData_pixelsNow(man); Gpu_stageBitmap(c);",
              "\t\tBitmapData_fillRect(sheet, Rectangle_new(16, 0, 16, 16), 0xFF0000FFu); BitmapData_fillRect(man, Rectangle_new(20, 0, 20, 10), 0xFF00FF00u);",
              "\t\tfor (int way = 0; way < 4; way++) for (int f = 1; f <= 10; f++) { /* rows or columns first, behind or before the screen */",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u);",
              "\t\t\tint32_t was = Stereo_enter(way & 2 ? -1 : 1); int nx = 11, ny = 4;",
              "\t\t\tfor (int i = 0; i < nx * ny; i++) { int x = way & 1 ? i / ny : i % nx, y = way & 1 ? i % ny : i / nx; BitmapData_copyPixels(c, sheet, Rectangle_new(16, 0, 16, 16), Point_new(x * 16 - 3, y * 16), true); }",
              "\t\t\tBitmapData_copyPixels(c, man, Rectangle_new(20, 0, 20, 10), Point_new(way & 2 ? W - 12 : -4, 90), true); Stereo_leave(was);",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 6) continue;",
              "\t\t\tfor (int y = 0; y < 64; y++) for (int x = 0; x < W; x++) if (BitmapData_getPixel32(right, x, y) != 0xFF0000FFu && bad++ < 5) printf(\"way %d, %d %d: %08x\\n\", way, x, y, (unsigned)BitmapData_getPixel32(right, x, y));",
              "\t\t\tfor (int x = 0; x < W; x++) { uint32_t m = BitmapData_getPixel32(right, x, 92), want = (way & 2 ? x >= W - 17 : x < 21) ? 0xFF00FF00u : 0xFF800000u; if (way & 2 ? x >= W - 17 + 20 : x < 1) want = 0xFF800000u; if (m != want && bad++ < 9) printf(\"way %d, the man at %d: %08x, not %08x\\n\", way, x, (unsigned)m, (unsigned)want); }",
              "\t\t}", "\t\tprintf(\"a surface %d, %d wrong\\n\", c->gpuSurface, bad);", "\t\tif (bad || !c->gpuSurface) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c shift_of (2026-12-04): a tile map's buffer that is painted only now and then, drawn into the canvas with a
    # shift. Nothing is shifted inside the buffer: the right eye is off by the shift once, also in the frame that paints it
    lines += ["\tif (strcmp(argv[1], \"@stereo_helper\") == 0) {",
              "\t\tstatic BitmapData *b[5]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0, into = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 5;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u);",
              "\t\tBitmapData *buf = b[3] = BitmapData_new(W + 16, H + 16, true, 0), *tile = b[4] = BitmapData_new(16, 16, true, 0xFF0000FFu); BitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(tile); Gpu_stageBitmap(c);",
              "\t\tBitmapData_setPixel32(tile, 3, 3, 0xFF0000EEu);",
              "\t\tfor (int f = 1; f <= 24; f++) {",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u);",
              "\t\t\tint32_t was = Stereo_enter(1);",
              "\t\t\tif (f < 12 || f % 4 == 0) { BitmapData_fillRect(buf, Rectangle_new(0, 0, W + 16, H + 16), 0); BitmapData_copyPixels(buf, tile, Rectangle_new(0, 0, 16, 16), Point_new(64, 32), true); BitmapData_copyPixels(buf, tile, Rectangle_new(0, 0, 16, 16), Point_new(64, 48), true); }",
              "\t\t\tBitmapData_copyPixels(c, buf, Rectangle_new(0, 0, W + 16, H + 16), Point_new(-4, 0), true); Stereo_leave(was);",
              "\t\t\tfor (int i = 0; i < Gpu_list.count; i++) if (Gpu_list.cmds[i].target == buf) into++, bad += Gpu_list.cmds[i].dx != 0;",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 8 || (f >= 12 && f % 4 != 0)) continue; /* (on the PC the right eye is made of the frame's own commands) */",
              "\t\t\tfor (int x = 0; x < W; x++) { uint32_t l = BitmapData_getPixel32(screen, x, 40), r = BitmapData_getPixel32(right, x, 40);",
              "\t\t\t\tuint32_t lw = x >= 60 && x < 76 ? 0xFF0000FFu : 0xFF800000u, rw = x >= 65 && x < 81 ? 0xFF0000FFu : 0xFF800000u;",
              "\t\t\t\tif ((l != lw || r != rw) && bad++ < 6) printf(\"frame %d at %d: left %08x right %08x, not %08x %08x\\n\", f, x, (unsigned)l, (unsigned)r, (unsigned)lw, (unsigned)rw); }",
              "\t\t}", "\t\tprintf(\"%d draws into the buffer (a surface %d), %d wrong\\n\", into, buf->gpuSurface, bad);", "\t\tif (bad || into == 0) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/flash.c Stereo_stand (2026-12-04): a sprite seen from above stands upright. Its feet have the depth of the ground,
    # each row above them comes nearer, never more than `nearest`; who jumps is nearer as a whole. The left eye is the same
    lines += ["\tif (strcmp(argv[1], \"@stereo_stand\") == 0) {",
              "\t\tstatic BitmapData *b[4]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 8;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u), *man = b[3] = BitmapData_new(8, 40, true, 0xFF00FF00u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(man); BitmapData_setPixel32(man, 0, 0, 0xFF00FE00u); Gpu_stageBitmap(c);",
              "\t\tfor (int f = 1; f <= 16; f++) {",
              "\t\t\tint jump = f >= 12 ? 20 : 0, top = 60 - jump; /* the ground is at 100 */",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u);",
              "\t\t\tint32_t was = Stereo_enter(0.5f); Stereo_stand(100, 3.0 / 16, -0.25f); BitmapData_copyPixels(c, man, Rectangle_new(0, 0, 8, 40), Point_new(50, top), true); Stereo_lie(); Stereo_leave(was);",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 6) continue;",
              "\t\t\tfor (int y = 0; y < H; y++) for (int eye = 0; eye < 2; eye++) { int x = 0; while (x < W && BitmapData_getPixel32(eye ? right : screen, x, y) == 0xFF800000u) x++;",
              "\t\t\t\tint dx = 4 - (int)floor((100 - (y + 0.5)) * 3 / 16 + 0.5); dx = dx < -2 ? -2 : dx; int want = y < top || y >= top + 40 ? W : eye ? 50 + dx : 50;",
              "\t\t\t\tif (x != want && bad++ < 6) printf(\"frame %d, eye %d, row %d: at %d, not %d\\n\", f, eye, y, x, want); }",
              "\t\t}", "\t\tprintf(\"%d wrong\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/flash.c Stereo_picture, relief.c Relief_picture (2026-12-04): a picture with a depth for each pixel. The left eye is the
    # game's own draw; the right eye has every pixel at its shift, the nearer over the farther, and no hole: also while it fades,
    # with the slider half way, with another frame of the sheet, and at the side of the canvas, which it fills to the edge. And a slope in
    # the depth is a slope in the picture (2026-12-05): every pixel moved by its own part of a pixel, no steps
    lines += ["\tif (strcmp(argv[1], \"@stereo_picture\") == 0) {",
              "\t\tstatic BitmapData *b[7]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u), *small = b[3] = BitmapData_new(60, 20, true, 0xFF0000FFu), *wide = b[4] = BitmapData_new(W, 20, true, 0xFF0000FFu);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(small); BitmapData_pixelsNow(wide); Gpu_stageBitmap(c);",
              "\t\tBitmapData_fillRect(small, Rectangle_new(24, 0, 12, 20), 0xFF00FF00u); BitmapData_fillRect(wide, Rectangle_new(80, 0, 12, 20), 0xFF00FF00u);",
              "\t\t/* the depth maps: depth_files(). Near the side of the canvas something stands before the ground (2026-12-04): the ground goes on beyond the side, not the thing */",
              "\t\tBitmapData *side = b[5] = BitmapData_new(W, 6, true, 0xFF0000FFu); BitmapData_pixelsNow(side); BitmapData_fillRect(side, Rectangle_new(5, 0, 8, 6), 0xFF00FF00u);",
              "\t\tBitmapData *slope = b[6] = BitmapData_new(W, 20, true, 0xFF000000u); BitmapData_pixelsNow(slope); for (int i = 0; i < W * 20; i++) BitmapData_setPixel32(slope, i % W, i / W, 0xFF000000u + (uint32_t)(i % W)); /* (its blue is the place) */",
              "\t\tStereo_maxShift = 8; if (Relief_picture(\"no\", 0, 60, 20, 4, 0) || Relief_picture(\"small\", 2, 60, 20, 4, 0) || Relief_picture(\"small\", 0, 61, 20, 4, 0) || Stereo_hasPicture()) return 1;",
              "\t\tfor (int f = 1; f <= 48; f++) {",
              "\t\t\tint way = f / 12; /* 0 plain, 1 fading, 2 the slider half way, 3 the second frame */ int far = way == 2 ? 2 : 4; Stereo_maxShift = way == 2 ? 4 : 8;",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u);",
              "\t\t\tColorTransform fade = ColorTransform_new(1, 1, 1, way == 1 ? 0.25 + f % 12 * 0.05 : 1, 0, 0, 0, 0); Matrix to = {1, 0, 0, 1, 20, 30};",
              "\t\t\tRelief_picture(\"small\", way == 3, 60, 20, 4, 0); BitmapData_draw(c, small, &to, way == 1 ? &fade : NULL, NULL, NULL, false); Stereo_lie();",
              "\t\t\tRelief_picture(\"wide\", way == 3, W, 20, 4, 0); BitmapData_copyPixels(c, wide, Rectangle_new(0, 0, W, 20), Point_new(0, 60), true); Stereo_lie();",
              "\t\t\tRelief_picture(\"side\", 0, W, 6, 4, 0); BitmapData_copyPixels(c, side, Rectangle_new(0, 0, W, 6), Point_new(0, 112), true); Stereo_lie();",
              "\t\t\tRelief_picture(\"slope\", 0, W, 20, 4, 0); BitmapData_copyPixels(c, slope, Rectangle_new(0, 0, W, 20), Point_new(0, 0), true); Stereo_lie();",
              "\t\t\tBitmapData_copyPixels(c, small, Rectangle_new(0, 0, 60, 20), Point_new(20, 90), true); /* (after Stereo_lie: flat) */",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 6) continue;",
              "\t\t\tuint32_t blue = BitmapData_getPixel32(screen, 21, 35), green = BitmapData_getPixel32(screen, 45, 35); if (way != 1 && (blue != 0xFF0000FFu || green != 0xFF00FF00u)) bad++; if (way == 1 && (blue == 0xFF0000FFu || blue == 0xFF800000u)) bad++;",
              "\t\t\tfor (int i = 0; i < W * H; i++) for (int eye = 0; eye < 2; eye++) { int x = i % W, y = i / W, dx = eye ? far : 0; uint32_t want = 0xFF800000u, is = BitmapData_getPixel32(eye ? right : screen, x, y);",
              "\t\t\t\tif (y < 20) { double from = eye ? (x - far) / (1 - far / 159.0) : x; want = eye && from < 0 ? is : fabs((double)(is & 255) - from) <= (eye ? 1.1 : 0) ? is : 0xFF000000u + (uint32_t)(from + 0.5); }",
              "\t\t\t\tif (y >= 30 && y < 50) want = x >= 44 && x < 56 ? green : x >= 20 + dx && x < 80 + (way == 3 ? 0 : dx) ? blue : want; /* (the green block has the shift 0) */",
              "\t\t\t\tif (y >= 60 && y < 80) want = x >= 80 && x < 92 ? 0xFF00FF00u : 0xFF0000FFu; /* from side to side */",
              "\t\t\t\tif (y >= 90 && y < 110) want = x >= 44 && x < 56 ? 0xFF00FF00u : x >= 20 && x < 80 ? 0xFF0000FFu : want;",
              "\t\t\t\tif (y >= 112 && y < 118) want = x >= 5 && x < 13 ? 0xFF00FF00u : 0xFF0000FFu;",
              "\t\t\t\tif (is != want && bad++ < 8) printf(\"frame %d, eye %d, %d %d: %08x, not %08x\\n\", f, eye, x, y, (unsigned)is, (unsigned)want); }",
              "\t\t}", "\t\tprintf(\"%d wrong\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash.c relief_place, gpu.c use_right (2026-12-05, Anodyne's beach): more pictures in relief in one frame than are kept (its waves).
    # Those lay on the screen; now every one is at its depth, or at least at its level. One without a depth map too
    lines += ["\tif (strcmp(argv[1], \"@stereo_many\") == 0) {",
              "\t\tstatic BitmapData *b[4]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 320, H = 240; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 8;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u), *tile = b[3] = BitmapData_new(16, 16, true, 0xFF00FF00u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(tile); BitmapData_setPixel32(tile, 8, 8, 0xFF0000FFu); Gpu_stageBitmap(c);",
              "\t\tfor (int f = 1; f <= 30; f++) {",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u);",
              "\t\t\tfor (int i = 0; i < 88; i++) {",
              "\t\t\t\tStereo_picture(&(StereoDepth){.key = i == 87 ? 1001 : (uint32_t)(i + f / 4 * 7), .values = depth_mid, .w = 16, .h = 16, .farthest = 6, .nearest = -3, .level = 3});",
              "\t\t\t\tBitmapData_copyPixels(c, tile, Rectangle_new(0, 0, 16, 16), Point_new(10 + i % 11 * 28, 10 + i / 11 * 28), true); Stereo_lie(); }",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 6) continue;",
              "\t\t\tfor (int i = 0; i < 88; i++) for (int eye = 0; eye < 2; eye++) { int x = 10 + i % 11 * 28 + (eye ? 3 : 0), y = 10 + i / 11 * 28; BitmapData *at = eye ? right : screen;",
              "\t\t\t\tif ((BitmapData_getPixel32(at, x, y) != 0xFF00FF00u || BitmapData_getPixel32(at, x + 15, y) != 0xFF00FF00u || BitmapData_getPixel32(at, x - 1, y) != 0xFF800000u || BitmapData_getPixel32(at, x + 16, y) != 0xFF800000u || BitmapData_getPixel32(at, x + 8, y + 8) != 0xFF0000FFu) && bad++ < 6) printf(\"frame %d, eye %d, picture %d\\n\", f, eye, i); }",
              "\t\t}", "\t\tprintf(\"%d wrong\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # platform/common/relief.c (2026-12-04): a map whose rooms have a depth map. The left eye is the plain map, pixel for pixel,
    # wherever the camera is, also after a tile changed; the right eye has the high tile with its shift and ground everywhere, in a room without a depth map too
    lines += ["\tif (strcmp(argv[1], \"@relief\") == 0) {",
              "\t\tstatic BitmapData *b[5]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 8;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u), *sheet = b[3] = BitmapData_new(24, 16, true, 0), *plain = b[4] = BitmapData_new(W, H, false, 0xFF800000u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(sheet); BitmapData_pixelsNow(plain); Gpu_stageBitmap(c);",
              "\t\tfor (int i = 0; i < 64; i++) BitmapData_setPixel32(sheet, 8 + i % 8, i / 8, 0xFF0000F0u + (uint32_t)(i % 8)), BitmapData_setPixel32(sheet, 16 + i % 8, i / 8, 0xFF00FF00u); /* tile 1 the ground, tile 2 a block */",
              "\t\tfor (int i = 0; i < RELIEF_MAP * RELIEF_MAP; i++) relief_map[i] = i % 7 == 3 && i / RELIEF_MAP % 3 == 1 ? 2 : 1; /* (relief_block) */",
              "\t\tRelief r = {.map = relief_map, .sheet = sheet, .tileW = 8, .tileH = 8, .cols = RELIEF_MAP, .rows = RELIEF_MAP, .tile = relief_tile, .depth = \"rooms\", .first = 0, .across = 9, .farthest = 3, .nearest = 0, .floor = 3};",
              "\t\tif (Relief_at(&r, 4, 4) != 3 || Relief_at(&r, 3 * 8 + 4, 7 * 8 + 4) != (relief_map[7 * RELIEF_MAP + 3] == 2 ? 0 : 3) || Relief_at(&r, 170, 170) != 3 || Relief_at(&r, -5, 4) != 3) return 1;",
              "\t\tfor (int f = 1; f <= 40; f++) {",
              "\t\t\tint x = f < 14 ? 0 : f < 34 ? -(f * 11) % (RELIEF_MAP * 8 - W) : W - RELIEF_MAP * 8, y = -(f * 5) % (RELIEF_MAP * 8 - H); if (f == 20) for (int i = 0; i < RELIEF_MAP * RELIEF_MAP; i++) if (i % 5 == 0) relief_map[i] = 1; /* some blocks are gone, the depth map stays */",
              "\t\t\tGpu_recording = false; for (int i = 0; i < RELIEF_MAP * RELIEF_MAP; i++) BitmapData_copyPixels(plain, sheet, Rectangle_new(relief_map[i] * 8, 0, 8, 8), Point_new(x + i % RELIEF_MAP * 8, y + i / RELIEF_MAP * 8), true);",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0; BitmapData_fillRect(c, Rectangle_new(0, 0, W, H), 0xFF800000u); Relief_draw(c, &r, x, y);",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (f < 6) continue;",
              "\t\t\tfor (int i = 0; i < W * H; i++) { uint32_t p = BitmapData_getPixel32(plain, i % W, i / W), l = BitmapData_getPixel32(screen, i % W, i / W), e = BitmapData_getPixel32(right, i % W, i / W);",
              "\t\t\t\tbool block = p == 0xFF00FF00u; /* (a block's shift is 0, the ground's 3) */ int mx = i % W - x, my = i / W - y; if (mx >= 160 && mx < 200 && my >= 160 && my < 200) { if (l != p || (e & 0xFFFFFFF0u) != ((e & 0xFF00u) != 0 ? 0xFF00FF00u & 0xFFFFFFF0u : 0xFF0000F0u)) bad++; continue; } /* (the room without: all of it moves) */",
              "\t\t\t\tif ((l != p || (block ? e != p : (e & 0xFFFFFFF0u) != 0xFF0000F0u)) && bad++ < 6) printf(\"frame %d, %d %d: plain %08x, left %08x, right %08x\\n\", f, i % W, i / W, (unsigned)p, (unsigned)l, (unsigned)e); }",
              "\t\t}", "\t\tprintf(\"%d wrong\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c copy_record, Gpu_surfaceShifted (2026-12-03): a canvas cleared twice a frame through a helper bitmap of one
    # colour (FlxCamera.fill, two colours in Fear Less!). The helper is a fill, not a surface of its own; and the right eye
    # has its depth, also when the canvas is covered by a whole picture instead of a fill
    lines += ["\tif (strcmp(argv[1], \"@stereo_cleared\") == 0) {",
              "\t\tstatic BitmapData *b[6]; as3_gc_set_stack_base((const char *)&stackBase + 256); host_gc_roots(); as3_gc_add_root(b, sizeof b); as3_gc_enabled = true;",
              "\t\tconst int W = 160, H = 120; int bad = 0; Matrix one = {1, 0, 0, 1, 0, 0}; Gpu_autoSurfaces = true; Stereo_maxShift = 8;",
              "\t\tBitmapData *screen = b[0] = BitmapData_new(W, H, false, 0xFF000000u), *right = b[1] = BitmapData_new(W, H, false, 0xFF000000u), *c = b[2] = BitmapData_new(W, H, true, 0xFF000000u);",
              "\t\tBitmapData *helper = b[3] = BitmapData_new(W, H, true, 0), *man = b[4] = BitmapData_new(8, 8, true, 0xFF00FF00u), *back = b[5] = BitmapData_new(W, H, true, 0xFF404040u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_pixelsNow(right); BitmapData_pixelsNow(helper); BitmapData_pixelsNow(man); BitmapData_setPixel32(man, 1, 1, 0xFF00FFFFu); BitmapData_pixelsNow(back); BitmapData_setPixel32(back, 0, 0, 0xFF414141u); Gpu_stageBitmap(c);",
              "\t\tfor (int f = 1; f <= 20; f++) {",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; Stereo_dx = 0;",
              "\t\t\tif (f <= 12) {",
              "\t\t\t\tBitmapData_fillRect(helper, Rectangle_new(0, 0, W, H), 0xFF000000u); BitmapData_copyPixels(c, helper, Rectangle_new(0, 0, W, H), Point_new(0, 0), true);",
              "\t\t\t\tBitmapData_fillRect(helper, Rectangle_new(0, 0, W, H), 0xFFACACA6u); BitmapData_copyPixels(c, helper, Rectangle_new(0, 0, W, H), Point_new(0, 0), false);",
              "\t\t\t} else BitmapData_copyPixels(c, back, Rectangle_new(0, 0, W, H), Point_new(0, 0), false);",
              "\t\t\tint32_t was = Stereo_enter(1); BitmapData_copyPixels(c, man, Rectangle_new(0, 0, 8, 8), Point_new(50, 40), true); Stereo_leave(was);",
              "\t\t\tbool flash = f >= 5 && f < 10; uint32_t white = 0x00FFFFFFu | (uint32_t)(f * 20) << 24; /* a flash or fade: the helper is translucent */",
              "\t\t\tif (flash) BitmapData_fillRect(helper, Rectangle_new(0, 0, W, H), white), BitmapData_copyPixels(c, helper, Rectangle_new(0, 0, W, H), Point_new(0, 0), true);",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false); Gpu_recording = false;",
              "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true); BitmapData_fillRect(right, Rectangle_new(0, 0, W, H), 0xFF000000u); Gpu_playSoftware(&Gpu_list, right, true);",
              "\t\t\tif (helper->gpuSurface) bad++;", "\t\t\tif (f < 4) continue;",
              "\t\t\tif (flash) {",
              "\t\t\t\tuint32_t man1 = BitmapData_blendOver(white, 0xFF00FFFFu, false), back1 = BitmapData_blendOver(white, 0xFFACACA6u, false);",
              "\t\t\t\tuint32_t g[5] = {BitmapData_getPixel32(screen, 51, 41), BitmapData_getPixel32(right, 59, 41), BitmapData_getPixel32(right, 51, 41), BitmapData_getPixel32(screen, 0, 0), BitmapData_getPixel32(screen, W - 1, H - 1)};",
              "\t\t\t\tif ((g[0] != man1 || g[1] != man1 || g[2] != back1 || g[3] != back1 || g[4] != back1) && bad++ < 5) printf(\"flash, frame %d: %08x %08x %08x %08x %08x, wanted %08x and %08x\\n\", f, (unsigned)g[0], (unsigned)g[1], (unsigned)g[2], (unsigned)g[3], (unsigned)g[4], (unsigned)man1, (unsigned)back1);",
              "\t\t\t\tcontinue;", "\t\t\t}",
              "\t\t\tuint32_t behind = f <= 12 ? 0xFFACACA6u : 0xFF404040u, l = BitmapData_getPixel32(screen, 51, 41), r = BitmapData_getPixel32(right, 59, 41), e = BitmapData_getPixel32(right, 51, 41);",
              "\t\t\tif ((l != 0xFF00FFFFu || r != 0xFF00FFFFu || e != behind) && bad++ < 5) printf(\"frame %d: left %08x, right %08x, behind it %08x\\n\", f, (unsigned)l, (unsigned)r, (unsigned)e);",
              "\t\t}", "\t\tprintf(\"the canvas is a surface %d, the helper %d, %d wrong\\n\", c->gpuSurface, helper->gpuSurface, bad);", "\t\tif (bad || !c->gpuSurface) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c ripple_strips (2026-12-03): strips of a rippled surface just outside the picture that only the right eye's
    # shift brings in. They were left out (the shift was not counted)
    lines += ["\tif (strcmp(argv[1], \"@stereo_ripple\") == 0) {",
              "\t\tconst int W = 64, H = 24; int bad = 0; Stereo_maxShift = 8;",
              "\t\tBitmapData *surf = BitmapData_new(W, H, true, 0), *screen = BitmapData_new(W, H, false, 0xFF000000u), *map = BitmapData_new(W, H, true, 0xFF808080u);",
              "\t\tBitmapData_pixelsNow(surf); BitmapData_pixelsNow(screen); BitmapData_pixelsNow(map); Rectangle all = Rectangle_new(0, 0, W, H);",
              "\t\tNativeDisplacementMapFilter f = {map, {0, 0}, 1, 2, 32, 32, \"color\", 0, 0}; /* (a map that moves nothing) */",
              "\t\tfor (int side = 0; side < 2; side++) {",
              "\t\t\tGpu_beginFrame(screen); Gpu_recording = true; surf->gpuSurface = true; Stereo_dx = 0;",
              "\t\t\tBitmapData_fillRect(screen, all, 0xFF000000u);",
              "\t\t\tfor (int x = 0; x < W; x++) BitmapData_fillRect(surf, Rectangle_new(x, 0, 1, H), 0xFF0000FFu | (uint32_t)(x * 4) << 16);",
              "\t\t\tBitmapData_applyDisplacementFilter(surf, surf, all, Point_new(0, 0), &f);",
              "\t\t\tint32_t was = Stereo_enter(side ? 1.0f : -1.0f);",
              "\t\t\tBitmapData_copyPixels(screen, surf, Rectangle_new(16, 0, 8, H), Point_new(side ? -8 : W, 0), true);",
              "\t\t\tStereo_leave(was); Gpu_recording = false;",
              "\t\t\tfor (int eye = 0; eye < 2; eye++) {",
              "\t\t\t\tGpu_playSoftware(&Gpu_list, screen, eye == 1);",
              "\t\t\t\tfor (int x = 0; x < W; x++) {",
              "\t\t\t\t\tint at = side ? x : x - (W - 8); uint32_t want = eye == 1 && at >= 0 && at < 8 ? 0xFF0000FFu | (uint32_t)((16 + at) * 4) << 16 : 0xFF000000u, got = BitmapData_getPixel32(screen, x, 5);",
              "\t\t\t\t\tif (got != want && bad++ < 5) printf(\"side %d, eye %d, column %d: %08x, not %08x\\n\", side, eye, x, (unsigned)got, (unsigned)want);",
              "\t\t\t\t}", "\t\t\t}", "\t\t}", "\t\tprintf(\"%d wrong\\n\", bad);", "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c canvas_now (2026-12-03): a canvas that is a surface and is read and written pixel by pixel stays one, and
    # every frame's picture is that of the same calls on CPU bitmaps. The kinds of frame: read, squares written over the
    # picture, drawn over after that; written, shown, written again and shown again; a copy of it written; only read
    lines += ["\tif (strcmp(argv[1], \"@gfx_canvas_pixels\") == 0) {",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();", "\t\tas3_gc_enabled = true;",
              "\t\tBitmapData *man = BitmapData_new(8, 8, true, 0xFF00FF00u); BitmapData_pixelsNow(man); BitmapData_setPixel32(man, 1, 1, 0x800000FFu);",
              "\t\tstatic BitmapData *cv[2], *ot[2], *sc[2], *keep[1]; as3_gc_add_root(cv, sizeof cv); as3_gc_add_root(ot, sizeof ot); as3_gc_add_root(sc, sizeof sc); as3_gc_add_root(keep, sizeof keep); keep[0] = man; Matrix one = {1, 0, 0, 1, 0, 0}, beside = {1, 0, 0, 1, 80, 0};", "\t\tint bad = 0, backs = 0, was = 0; static uint32_t seen[2];",
              "\t\tfor (int k = 0; k < 2; k++) cv[k] = BitmapData_new(160, 120, true, 0xFF000000u), ot[k] = BitmapData_new(160, 120, true, 0xFF000000u), sc[k] = BitmapData_new(160, 120, false, 0xFF000000u), BitmapData_pixelsNow(sc[k]);",
              "\t\tfor (int f = 1; f <= 120; f++) {",
              "\t\t\tfor (int k = 0; k < 2; k++) { /* 0: CPU bitmaps, 1: surfaces */",
              "\t\t\t\tBitmapData *c = cv[k], *o = ot[k], *s = sc[k]; seen[k] = 0; Gpu_autoSurfaces = k == 1;",
              "\t\t\t\tif (k) Gpu_beginFrame(s); Gpu_recording = k == 1;",
              "\t\t\t\tBitmapData_fillRect(c, Rectangle_new(0, 0, 160, 120), 0xFF000000u + (uint32_t)(f * 70001));",
              "\t\t\t\tBitmapData_copyPixels(c, man, Rectangle_new(0, 0, 8, 8), Point_new(f % 90, 20), true);",
              "\t\t\t\tint kind = f < 10 ? 9 : f % 5;",
              "\t\t\t\tif (kind == 0 || kind == 1) {",
              "\t\t\t\t\tfor (int y = 0; y < 120; y += 4) for (int x = 0; x < 160; x += 4) { uint32_t p = BitmapData_getPixel32(c, x + 1, y + 1); seen[k] = seen[k] * 31 + p;",
              "\t\t\t\t\t\tfor (int i = 0; i < 8; i++) BitmapData_setPixel32(c, x + i % 4, y + i / 4, p); }",
              "\t\t\t\t\tif (kind == 1) BitmapData_copyPixels(c, man, Rectangle_new(0, 0, 8, 8), Point_new(40, f % 100), true), seen[k] = seen[k] * 31 + BitmapData_getPixel32(c, 42, f % 100 + 2), BitmapData_setPixel32(c, 50, 50, 0xFFFFFFFFu);",
              "\t\t\t\t}",
              "\t\t\t\tif (kind == 3) BitmapData_copyPixels(o, c, Rectangle_new(0, 0, 160, 120), Point_new(0, 0), false), BitmapData_copyPixels(o, man, Rectangle_new(0, 0, 8, 8), Point_new(9, 9), true), BitmapData_setPixel32(o, 3, 3, 0xFFABCDEFu), seen[k] = BitmapData_getPixel32(o, f % 90 + 2, 22);",
              "\t\t\t\tif (kind == 4) seen[k] = BitmapData_getPixel32(c, f % 90 + 1, 21);",
              "\t\t\t\tif (kind == 2) BitmapData_setPixel32(c, 7, 7, 0xFF112233u), BitmapData_copyPixels(o, c, Rectangle_new(0, 0, 80, 120), Point_new(0, 0), false), BitmapData_setPixel32(c, 7, 7, 0xFF445566u), BitmapData_setPixel32(c, 8, 7, 0xFF778899u);",
              "\t\t\t\tBitmapData_draw(s, c, &one, NULL, NULL, NULL, false);",
              "\t\t\t\tif (kind != 9) BitmapData_draw(s, o, &beside, NULL, NULL, NULL, false);",
              "\t\t\t\tGpu_recording = false;", "\t\t\t\tif (k) Gpu_playSoftwareView(&Gpu_list, s, NULL, false, true);", "\t\t\t}",
              "\t\t\tif (was && !cv[1]->gpuSurface) backs++;", "\t\t\twas = cv[1]->gpuSurface;",
              "\t\t\tint px = 0; for (int i = 0; i < 160 * 120; i++) px += sc[0]->pixels[i] != sc[1]->pixels[i];",
              "\t\t\tif ((px || seen[0] != seen[1]) && bad++ < 5) printf(\"frame %d: %d pixels different, read %08x and %08x\\n\", f, px, (unsigned)seen[0], (unsigned)seen[1]);",
              "\t\t}", "\t\tprintf(\"%d frames different, %d times back to the CPU, a surface at the end: %d\\n\", bad, backs, was);",
              "\t\tif (bad || backs || !was) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c back_to_cpu, quiet_again, follow_source (2026-12-03): a canvas that was a surface and is written pixel by
    # pixel: the platform reads its picture back first; it is a surface again after BACK_QUIET frames without a write, the
    # second time after twice as many. A surface copied into it meanwhile comes to the CPU too: it does not go to and fro.
    lines += ["\tif (strcmp(argv[1], \"@gfx_canvas_back\") == 0) {",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();", "\t\tas3_gc_enabled = true;",
              "\t\tBitmapData *screen = BitmapData_new(160, 120, false, 0xFF000000u), *man = BitmapData_new(8, 8, true, 0xFF00FF00u);",
              "\t\tBitmapData_pixelsNow(screen); BitmapData_setPixel32(man, 1, 1, 0xFF0000FFu);",
              "\t\tGpu_autoSurfaces = true; Gpu_readSurface = test_read_surface; Gpu_playNow = test_no_play;", "\t\tMatrix one = {1, 0, 0, 1, 0, 0};",
              "\t\tBitmapData *c = BitmapData_new(160, 120, true, 0xFF000000u), *o = BitmapData_new(160, 120, true, 0xFF000000u);",
              "\t\tint back[2] = {0, 0}, flips = 0, reads[2] = {0, 0}; uint32_t kept = 0; bool was = false;",
              "\t\tfor (int f = 1; f <= 300; f++) {",
              "\t\t\tGpu_beginFrame(screen);", "\t\t\tGpu_recording = true;",
              "\t\t\tbool fade = (f >= 10 && f < 30) || (f >= 110 && f < 130);",
              "\t\t\tBitmapData_fillRect(o, Rectangle_new(0, 0, 160, 120), 0xFF000080u + (uint32_t)(f & 63));",
              "\t\t\tBitmapData_copyPixels(o, man, Rectangle_new(0, 0, 8, 8), Point_new(f % 90, 20), true);",
              "\t\t\tif (f < 10 || fade) BitmapData_copyPixels(c, o, Rectangle_new(0, 0, 160, 120), Point_new(0, 0), false);",
              "\t\t\telse BitmapData_fillRect(c, Rectangle_new(0, 0, 160, 120), 0xFF800000u + (uint32_t)f);",
              "\t\t\tif (f < 10) BitmapData_draw(screen, o, &one, NULL, NULL, NULL, false);",
              "\t\t\tif (fade) BitmapData_setPixel32(c, 3, 3, 0xFFFFFFFFu);",
              "\t\t\tif (f == 10) kept = BitmapData_getPixel32(c, 5, 5), reads[0] = test_reads;",
              "\t\t\tBitmapData_draw(screen, c, &one, NULL, NULL, NULL, false);",
              "\t\t\tif (f > 10 && c->gpuSurface != was) flips++;", "\t\t\twas = c->gpuSurface;",
              "\t\t\tif (f > 30 && f < 110 && was && back[0] == 0) back[0] = f;", "\t\t\tif (f > 130 && was && back[1] == 0) back[1] = f;",
              "\t\t\tGpu_recording = false;", "\t\t\tGpu_playSoftwareView(&Gpu_list, screen, NULL, false, true);", "\t\t}",
              "\t\tprintf(\"read back %d, pixel %08x, a surface again at %d and %d, changes %d\\n\", reads[0], (unsigned)kept, back[0], back[1], flips);",
              "\t\tif (reads[0] < 1 || kept != 0xFF123456u || back[0] < 85 || back[0] > 95 || back[1] < 245 || back[1] > 255 || flips != 3) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash/gpu.c ripple_strips (2026-11-27): a DisplacementMapFilter applied to a GPU surface is drawn when the
    # surface is drawn, as strips of 8 pixels: ONE command (GpuCmd segN). Each strip reads the horizontal move at both
    # of its ends and stretches its piece of the source between them. A map whose move is the same along each row:
    # the CPU filter's picture (Flash's per-pixel definition) exactly. A map whose move changes along the row (a
    # ramp, 4 px of move per strip): every pixel's source column within 1 of the CPU filter's; one move a strip (the
    # steps before) was up to 3 off.
    lines += ["\tif (strcmp(argv[1], \"@gfx_ripple\") == 0) { /* flash/gpu.c ripple_strips: DisplacementMapFilter on a surface */",
              "\t\tconst int W = 64, H = 24;",
              "\t\tint fails = 0;",
              "\t\tfor (int mode = 0; mode < 2; mode++) {",
              "\t\tBitmapData *ref = BitmapData_new(W, H, true, 0), *surf = BitmapData_new(W, H, true, 0);",
              "\t\tBitmapData *screen = BitmapData_new(W, H, true, 0xFF000000u), *map = BitmapData_new(W, H, true, 0xFF808080u);",
              "\t\tBitmapData_pixelsNow(ref);", "\t\tBitmapData_pixelsNow(surf);", "\t\tBitmapData_pixelsNow(screen);", "\t\tBitmapData_pixelsNow(map);",
              "\t\tfor (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {",
              "\t\t\tint inner = y >= 2 && y < H - 2; /* the outer rows: no move (no clamp at the top and bottom) */",
              "\t\t\tint d = 0, e = 0; /* the moves: d * 2 px across, e * 2 px down (scale 32) */",
              "\t\t\tif (mode == 0 && inner) d = y % 5 - 2, e = y % 3 - 1; /* the same along the row */",
              "\t\t\tint red = mode == 0 ? 128 + d * 16 : 128 + ((x < 16 ? 16 : x > 48 ? 48 : x) - 32) * 4; /* mode 1: (x - 32) / 2 px */",
              "\t\t\tif (mode == 1 && !inner) red = 128;",
              "\t\t\tBitmapData_setPixel32(map, x, y, 0xFF000000u | (uint32_t)red << 16 | (uint32_t)(128 + e * 16) << 8 | 128u);",
              "\t\t\tBitmapData_setPixel32(ref, x, y, 0xFF000000u | (uint32_t)(x * 4) << 16 | (uint32_t)(y * 10) << 8 | (uint32_t)((x * 7 + y * 13) & 255));",
              "\t\t}",
              "\t\tNativeDisplacementMapFilter f = {map, {0, 0}, 1, 2, 32, 32, \"color\", 0, 0}; /* red moves x, green moves y; outside: transparent, as the GPU strips draw it (they do not wrap: ADAPTATION; the CPU filter wraps since code scan KS-56) */",
              "\t\tRectangle all = Rectangle_new(0, 0, W, H);",
              "\t\tGpu_beginFrame(screen);", "\t\tGpu_recording = true;",
              "\t\tsurf->gpuSurface = true;",
              "\t\tfor (int y = 0; y < H; y++) for (int x = 0; x < W; x++) /* the surface's picture: recorded fills */",
              "\t\t\tBitmapData_fillRect(surf, Rectangle_new(x, y, 1, 1), BitmapData_getPixel32(ref, x, y));",
              "\t\tBitmapData_applyDisplacementFilter(surf, surf, all, Point_new(0, 0), &f); /* captured for the GPU */",
              "\t\tBitmapData_copyPixels(screen, surf, all, Point_new(0, 0), false);",
              "\t\tGpu_recording = false;",
              "\t\tint withStrips = 0, strips = 0, others = 0;",
              "\t\tfor (int i = 0; i < Gpu_list.count; i++) {",
              "\t\t\tconst GpuCmd *c = &Gpu_list.cmds[i];",
              "\t\t\tif (c->target != NULL) continue; /* the fills into the surface */",
              "\t\t\tif (c->op == GPUCMD_IMAGE && c->segN > 0) withStrips++, strips += c->segN; else others++;",              "\t\t}",
              "\t\tGpu_playSoftware(&Gpu_list, screen, false);",
              "\t\tBitmapData_applyDisplacementFilter(ref, ref, all, Point_new(0, 0), &f); /* the CPU filter */",
              "\t\tint differ = 0, worst = 0;",
              "\t\tfor (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {",
              "\t\t\tuint32_t g = BitmapData_getPixel32(screen, x, y), c = BitmapData_getPixel32(ref, x, y);",
              "\t\t\tif ((c >> 24) == 0) c = 0xFF000000u; /* moved in from outside the surface: nothing, the black screen shows */",              "\t\t\tint off = abs((int)((g >> 16) & 255) / 4 - (int)((c >> 16) & 255) / 4); /* source columns (red = x * 4) */",
              "\t\t\tif (off > worst) worst = off;",
              "\t\t\tif (g != c && differ++ < 2 && mode == 0) printf(\"(%d, %d): gpu %08x cpu %08x\\n\", x, y, (unsigned)g, (unsigned)c);",              "\t\t}",
              "\t\tprintf(\"map %d: %d command with %d strips, %d other commands; %d pixels differ from the CPU filter, source column %d off at most\\n\",",
              "\t\t\tmode, withStrips, strips, others, differ, worst);",
              "\t\tif (withStrips != 1 || others != 0 || strips < 16 || (mode == 0 && differ != 0) || (mode == 1 && worst > 1)) fails++;",
              "\t\t}",
              "\t\tif (fails) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # Kingdom's light beams (2026-11-27): a frame copied whole from a PACKED source again, unchanged, was unpacked and
    # copied every time (the part is a new bitmap: the same-copy check never matched). It must be skipped, and a
    # change of the source must still come through.
    lines += ["\tif (strcmp(argv[1], \"@pack_same\") == 0) { /* flash.c copyPixels: a packed source's whole copy again */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;",
              "\t\tBitmapData *sheet = BitmapData_new(64, 64, true, 0);",
              "\t\tBitmapData_fillRect(sheet, Rectangle_new(0, 0, 32, 64), 0xFFFF0000u);",
              "\t\tBitmapData_fillRect(sheet, Rectangle_new(32, 0, 32, 64), 0xFF0000FFu);",
              "\t\tBitmapData_pixelsNow(sheet);",
              "\t\tfor (int i = 0; i < 5000 && sheet->packed == NULL; i++) BitmapData_packIdle();",
              "\t\tif (sheet->packed == NULL) { printf(\"the sheet was never packed\\n\"); return 1; }",
              "\t\tBitmapData *frame = BitmapData_new(64, 64, true, 0);",
              "\t\tBitmapData_pixelsNow(frame)[0] = 0xFF00FF00u; /* pixels of its own: a real copy, not a view */",
              "\t\tRectangle all = Rectangle_new(0, 0, 64, 64);",
              "\t\tBitmapData_copyPixels(frame, sheet, all, Point_new(0, 0), false);",
              "\t\tuint32_t g1 = frame->gen;",
              "\t\tBitmapData_copyPixels(frame, sheet, all, Point_new(0, 0), false);",
              "\t\tbool skipped = frame->gen == g1;",
              "\t\tbool oneColour = BitmapData_rowsUniform(frame); /* left half red, right half blue */",
              "\t\tuint32_t left = BitmapData_getPixel32(frame, 0, 0), right = BitmapData_getPixel32(frame, 40, 0);",
              "\t\tBitmapData_setPixel32(sheet, 5, 5, 0xFF123456u); /* the source changes */",
              "\t\tBitmapData_copyPixels(frame, sheet, all, Point_new(0, 0), false);",
              "\t\tuint32_t changed = BitmapData_getPixel32(frame, 5, 5);",
              "\t\tprintf(\"second copy skipped %d; pixels %08x %08x; after the change %08x; rows said to be one colour %d\\n\", (int)skipped, (unsigned)left, (unsigned)right, (unsigned)changed, (int)oneColour);",
              "\t\tif (!skipped || oneColour || left != 0xFFFF0000u || right != 0xFF0000FFu || changed != 0xFF123456u) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash.c BitmapData_colorTransform_impl (2026-11-27): fewer pixels than table entries are computed one by one;
    # they must match the table exactly
    lines += ["\tif (strcmp(argv[1], \"@ct_small\") == 0) { /* the small path of colorTransform against the table */",
              "\t\tint bad = 0;", "\t\tuint32_t seed = 12345;",
              "\t\tfor (int round = 0; round < 200 && bad < 5; round++) {",
              "\t\t\tseed = seed * 1103515245u + 12345u; uint32_t p = seed;",
              "\t\t\tseed = seed * 1103515245u + 12345u;",
              "\t\t\tNumber m1 = (seed % 300) / 100.0, m2 = ((seed >> 9) % 300) / 100.0, o1 = (Number)((int)((seed >> 18) % 300) - 150);",
              "\t\t\tColorTransform t = ColorTransform_new(m1, m2, 0.5, m2 / 3, o1, -o1 / 2, 7.5, o1 / 3);",
              "\t\t\tBitmapData *one = BitmapData_new(1, 1, true, 0), *big = BitmapData_new(16, 16, true, 0);",
              "\t\t\tBitmapData_setPixel32(one, 0, 0, p);",
              "\t\t\tBitmapData_fillRect(big, Rectangle_new(0, 0, 16, 16), p);",
              "\t\t\tBitmapData_setPixel32(big, 1, 1, p ^ 0x00FFFFFFu); /* pixels, not one colour */",
              "\t\t\tBitmapData_colorTransform(one, Rectangle_new(0, 0, 1, 1), &t);",
              "\t\t\tBitmapData_colorTransform(big, Rectangle_new(0, 0, 16, 16), &t);",
              "\t\t\tuint32_t a = BitmapData_getPixel32(one, 0, 0), b = BitmapData_getPixel32(big, 0, 0);",
              "\t\t\tif (a != b) { printf(\"pixel %08x: one pixel %08x, table %08x\\n\", (unsigned)p, (unsigned)a, (unsigned)b); bad++; }",
              "\t\t}",
              "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash.c div255, blend_row (2026-12-03): the CPU's blending against the plain formulas with divides, for every
    # source and target channel value, some alphas, an opaque and a transparent target
    lines += ["\tif (strcmp(argv[1], \"@blend_same\") == 0) {",
              "\t\tstatic const char *const names[] = {\"normal\", \"multiply\", \"screen\", \"add\", \"overlay\", \"hardlight\", \"lighten\", \"darken\", \"difference\"};",
              "\t\tstatic const uint32_t alphas[] = {0, 1, 2, 77, 127, 128, 200, 254, 255}; long bad = 0;",
              "\t\tMatrix at = {1, 0, 0, 1, -3, 2}; /* (cut at the left, one row of the target left out) */",
              "\t\tfor (int m = 0; m < 9; m++) for (int a = 0; a < 9; a++) for (int t = 0; t < 2; t++) for (int da = t ? 0 : 8; da < 9; da += 4) {",
              "\t\t\tBitmapData *s = BitmapData_new(256, 256, true, 0), *d = BitmapData_new(256, 258, t != 0, 0); BitmapData_pixelsNow(s); BitmapData_pixelsNow(d);",
              "\t\t\tfor (uint32_t y = 0; y < 256; y++) for (uint32_t x = 0; x < 256; x++) BitmapData_setPixel32(s, (int)x, (int)y, alphas[a] << 24 | x << 16 | (255 - x) << 8 | (x * 7 & 255));",
              "\t\t\tfor (uint32_t y = 0; y < 258; y++) for (uint32_t x = 0; x < 256; x++) BitmapData_setPixel32(d, (int)x, (int)y, alphas[da] << 24 | y % 256 << 16 | (y * 3 & 255) << 8 | (255 - y % 256));",
              "\t\t\tBitmapData *was = BitmapData_clone(d); BitmapData_pixelsNow(was);",
              "\t\t\tBitmapData_drawPixels(d, s, &at, NULL, names[m], NULL, false);",
              "\t\t\tfor (int y = 0; y < 258; y++) for (int x = 0; x < 256; x++) {",
              "\t\t\t\tuint32_t o = was->pixels[y * 256 + x], want = o;",
              "\t\t\t\tif (x + 3 < 256 && y >= 2 && alphas[a] != 0) {",
              "\t\t\t\t\tuint32_t p = s->pixels[(y - 2) * 256 + x + 3], sa = p >> 24, oa0 = o >> 24, oa = sa + oa0 * (255 - sa) / 255; want = oa << 24;",
              "\t\t\t\t\tfor (int k = 0; k < 24; k += 8) {",
              "\t\t\t\t\t\tuint32_t c = (p >> k) & 255, b = (o >> k) & 255, f = c;",
              "\t\t\t\t\t\tif (m == 1) f = c * b / 255; if (m == 2) f = 255 - (255 - c) * (255 - b) / 255; if (m == 3) f = c + b > 255 ? 255 : c + b;",
              "\t\t\t\t\t\tif (m == 4) f = b < 128 ? 2 * c * b / 255 : 255 - 2 * (255 - c) * (255 - b) / 255;",
              "\t\t\t\t\t\tif (m == 5) f = c < 128 ? 2 * c * b / 255 : 255 - 2 * (255 - c) * (255 - b) / 255;",
              "\t\t\t\t\t\tif (m == 6) f = c > b ? c : b; if (m == 7) f = c < b ? c : b; if (m == 8) f = c > b ? c - b : b - c;",
              "\t\t\t\t\t\tif (m != 0) f = (c * (255 - oa0) + f * oa0) / 255;",
              "\t\t\t\t\t\twant |= (f * sa + b * oa0 * (255 - sa) / 255) / oa << k;",
              "\t\t\t\t\t}", "\t\t\t\t}",
              "\t\t\t\tif (d->pixels[y * 256 + x] != want && bad++ < 5) printf(\"%s alpha %u on %08x: %08x, not %08x\\n\", names[m], (unsigned)alphas[a], (unsigned)o, (unsigned)d->pixels[y * 256 + x], (unsigned)want);",
              "\t\t\t}", "\t\t}",
              "\t\tif (bad) { printf(\"%ld different\\n\", bad); return 1; }", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # flash.c over() (2026-11-27): its divisions by oa are multiplications by a table; exact for every value
    lines += ["\tif (strcmp(argv[1], \"@blend_div\") == 0) { /* flash.c Flash_divSmall against the divide */",
              "\t\tlong bad = 0;",
              "\t\tfor (uint32_t d = 1; d < 256; d++) for (uint32_t x = 0; x < 131588u; x++)",
              "\t\t\tif (Flash_divSmall(x, d) != x / d) { if (bad++ < 3) printf(\"%u / %u: %u, not %u\\n\", (unsigned)x, (unsigned)d, (unsigned)Flash_divSmall(x, d), (unsigned)(x / d)); }",
              "\t\t/* flash.h Flash_ifloor against (int32_t)floor: whole numbers, halves, the doubles next to them, both signs */",
              "\t\tfor (int32_t n = -70000; n <= 70000; n++) {",
              "\t\t\tdouble vs[6] = {n, n + 0.5, n - 0.5, nextafter((double)n, -1e300), nextafter((double)n, 1e300), n * 0.37};",
              "\t\t\tfor (int k = 0; k < 6; k++)",
              "\t\t\t\tif (Flash_ifloor(vs[k]) != (int32_t)floor(vs[k])) { if (bad++ < 3) printf(\"floor(%.17g): %d, not %d\\n\", vs[k], (int)Flash_ifloor(vs[k]), (int)floor(vs[k])); }",
              "\t\t}",
              "\t\tif (Flash_ifloor(-0.0) != 0 || Flash_ifloor(2147483646.5) != 2147483646 || Flash_ifloor(-2147483647.5) != -2147483647 - 1) bad++;",
              "\t\tif (bad) return 1;", "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    lines += ["\tif (strcmp(argv[1], \"@gc_young_final\") == 0) { /* as3gc.c minor_collect: youngFinal */",
              "\t\tas3_gc_set_stack_base((const char *)&stackBase + 256);", "\t\thost_gc_roots();",
              "\t\tas3_gc_enabled = true;", "\t\tas3_gc_nursery = as3_gc_remembering = true;",
              "\t\tyoung_final_make(64);",
              "\t\tas3_gc_minor_at_safe_point(); /* they die */",
              "\t\tas3_gc_collect(); /* finishes the lazy sweeps first (mark_begin), before any dead block is given back */",
              "\t\tfor (int i = 0; i < 40; i++) as3_gc_safe_point();",
              "\t\tprintf(\"%d finalizers ran, %d found their pixels freed\\n\", youngFinalRan, youngFinalBad);",
              "\t\tif (youngFinalRan < 32 || youngFinalBad != 0) return 1;",
              "\t\tprintf(\"ok\\n\");", "\t\treturn 0;", "\t}"]
    # a class is set up at its first use, as in Flash (translated mode: Game_static_init runs none of them);
    # code of the program gets a guard (X_inited) where it reaches a class, this C caller calls it itself
    gen_h = (WORK / "game" / "gen" / "gen.h").read_text(encoding="utf-8")
    for t in tests:
        init = "%s_static_init(); " % t if ("void %s_static_init(void);" % t) in gen_h else ""
        lines.append('\tif (strcmp(argv[1], "%s") == 0) { %s%s_run(); fflush(stdout); '
                     'if (as3_gc_minorStress) as3_gc_minor_at_safe_point(); /* what the test left: checked too */ '
                     'if (as3_gc_stress || as3_gc_minorStress) fprintf(stderr, "collections: %%u\\n", (unsigned)(as3_gc_runs + as3_gc_minors)); return 0; }' % (t, init, t))
    lines += ["\treturn 3;", "}"]
    (WORK / "test_main.c").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build(asan=None, name="as2c_tests"):
    asan = ASAN if asan is None else asan
    files = []
    for d in ("as3", "flash", "game/gen"):
        files += sorted((WORK / d).glob("*.c"))
    files.append(WORK / "platform" / "host" / "media.c")  # the PC sound back end (flash/media.h)
    files += [WORK / "platform" / "common" / "script.c", WORK / "platform" / "common" / "playlog.c",  # @play_log
              WORK / "platform" / "common" / "pen.c", WORK / "platform" / "common" / "mapview.c", WORK / "platform" / "common" / "relief.c"]  # @pen, @map_view, @relief
    files.append(WORK / "platform" / "host" / "gcroots.c")  # the collector's roots (collector stress)
    files.append(WORK / "test_main.c")
    exe = WORK / (name + ".exe")
    if os.name == "nt" and vcvars() is not None:
        flags = '/nologo /std:c11 /Od /Zi /W0 /D_CRT_SECURE_NO_WARNINGS /I"%s" /I"%s"' % (WORK / "vendor", WORK)
        if asan:
            flags += " /fsanitize=address"
        bat = WORK / (name + "_build.bat")
        objs = WORK / ("obj" if name == "as2c_tests" else "obj_" + name)
        objs.mkdir()
        # the sanitizer's DLL next to the .exe, so the tests run without the Visual Studio environment
        copy_dll = ('for /f "delims=" %%%%i in (\'where clang_rt.asan_dynamic-x86_64.dll\') do copy /y "%%%%i" "%s" >nul\n' % WORK) if asan else ""
        # the file list in a response file: on one command line it passed cmd's 8191 characters when the
        # folder's path grew (as2c -> flashporter, 2026-11-27) and the rest of the line was cut off
        rsp = WORK / (name + "_files.rsp")
        rsp.write_text("\n".join('"%s"' % f for f in files), encoding="utf-8")
        bat.write_text("@echo off\ncall \"%s\" >nul\ncl %s /c @\"%s\" /Fo\"%s\\\\\" >\"%s\" 2>&1 || exit /b 1\n"
                       "link /nologo \"%s\\*.obj\" /OUT:\"%s\" >>\"%s\" 2>&1 || exit /b 1\n%s"
                       % (vcvars(), flags, rsp, objs, WORK / "build.log", objs, exe, WORK / "build.log", copy_dll),
                       encoding="utf-8")
        r = subprocess.run([str(bat)], cwd=WORK)
    else:
        cc = shutil.which("gcc") or shutil.which("clang")
        san = ["-fsanitize=address", "-fno-omit-frame-pointer"] if asan else []
        r = subprocess.run([cc, "-std=gnu11", "-fwrapv", "-g", "-w", *san, "-I", str(WORK / "vendor"), "-I", str(WORK), "-o", str(exe)]
                           + [str(f) for f in files] + ["-lm"], cwd=WORK)
    if r.returncode != 0:
        log = (WORK / "build.log").read_text(errors="replace") if (WORK / "build.log").exists() else ""
        errs = [l for l in log.splitlines() if "error" in l.lower()]
        print("\n".join(errs[:40]))
        sys.exit("BUILD FAILED: the generated C does not compile (see %s)" % (WORK / "build.log"))
    return exe


def inflate_cases():
    """raw deflate streams made by Python's zlib (stored, fixed and dynamic Huffman blocks, long codes,
    long matches, runs), each with what it must give: for @inflate (as3/bytes.c as3_inflate_into)"""
    import random
    import zlib
    d = WORK / "inflate_cases"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    rnd = random.Random(7)
    datas = [b"", b"a", b"abc" * 1000, bytes(range(256)) * 40, bytes(rnd.getrandbits(8) for _ in range(70000)),
             bytes(rnd.choice(b"aaaaaaaabbbbccd") for _ in range(100000)),  # skewed: long Huffman codes
             bytes(rnd.choice(range(200)) for _ in range(5000)) * 6,          # long distances
             bytes([0] * 200000 + [1, 2, 3] + [0] * 1000)]                     # runs (a palette picture)
    k = 0
    for data in datas:
        for level, strategy in ((0, zlib.Z_DEFAULT_STRATEGY), (1, zlib.Z_DEFAULT_STRATEGY), (6, zlib.Z_DEFAULT_STRATEGY),
                                (9, zlib.Z_DEFAULT_STRATEGY), (9, zlib.Z_FIXED), (9, zlib.Z_HUFFMAN_ONLY), (9, zlib.Z_RLE)):
            c = zlib.compressobj(level, zlib.DEFLATED, -15, 9, strategy)
            (d / ("%d.z" % k)).write_bytes(c.compress(data) + c.flush())
            (d / ("%d.raw" % k)).write_bytes(data)
            k += 1
    return d


def run_pool_checks():
    """runtime checks in a build WITHOUT the address sanitizer: under it the collector's small-block pool is
    off (as3gc.c GC_POOL), and so is its lazy sweep, so bugs of the pool's timing never show in the other
    runs. Returns a list of problems."""
    exe = build(asan=False, name="as2c_pool") if ASAN else WORK / "as2c_tests.exe"
    problems = []
    env = dict(os.environ, FLASH_PACK_CHECK="1")
    cases = inflate_cases()
    runs = [(exe, ["@pack_dead"]), (exe, ["@pack_view"]), (exe, ["@pack_age"]), (exe, ["@gfx02"]), (exe, ["@gc_paced"]), (exe, ["@save_old"]), (exe, ["@save_queue"]), (exe, ["@inflate", str(cases)]), (exe, ["@list_tail"]),
            (exe, ["@gc_young_marking"]), (exe, ["@gc_young_final"]), (exe, ["@gfx_gradient"]), (exe, ["@draw_same"]), (exe, ["@gc_minor_pace"]), (exe, ["@gfx_canvas_again"]), (exe, ["@gfx_canvas_back"]), (exe, ["@gfx_canvas_pixels"]), (exe, ["@stereo_canvas"]), (exe, ["@stereo_cleared"]), (exe, ["@stereo_tiles"]), (exe, ["@stereo_helper"]), (exe, ["@stereo_stand"]), (exe, ["@stereo_picture"]), (exe, ["@stereo_many"]), (exe, ["@relief"]), (exe, ["@stereo_ripple"]), (exe, ["@floor_same"]), (exe, ["@blend_same"]), (exe, ["@xml_same"]), (exe, ["@play_log"]), (exe, ["@pen"]), (exe, ["@map_view"]), (exe, ["@gfx_turned"]), (exe, ["@gfx_clip"]), (exe, ["@gfx_pieces"]), (exe, ["@gfx_copy_outside"]), (exe, ["@gfx_canvas_early"]), (exe, ["@noise_same"]), (exe, ["@rows_uniform"]), (exe, ["@gfx_strip_shared"]), (exe, ["@gfx_ripple"]), (exe, ["@blend_div"]), (exe, ["@pack_same"]),
            (exe, ["@ct_small"]), (exe, ["@find_nopage"]), (exe, ["@dstack"]), (exe, ["@bytes_self"]), (exe, ["@list_source"]), (exe, ["@weak_full"]), (exe, ["@final_full"]), (exe, ["@gc_table_reserve"]), (exe, ["@heap_region"]), (exe, ["@gc_huge"]), (exe, ["@gc_grow_twice"]), (exe, ["@gfx_tint_settle"]), (exe, ["@embed_damaged"]), (exe, ["@view_tint"]), (exe, ["@bake_idle"]), (exe, ["@ripple_five"]), (exe, ["@ripple_bands"]), (exe, ["@gfx_copymask"]), (exe, ["@gfx_frame_view"]), (exe, ["@gfx_surface_alias"])]
    if ASAN:  # the decoder under the address sanitizer too; and the read of a freed big block (only it sees that)
        runs.append((WORK / "as2c_tests.exe", ["@inflate", str(cases)]))
        runs.append((WORK / "as2c_tests.exe", ["@gc_young_marking"]))
        runs.append((WORK / "as2c_tests.exe", ["@find_nopage"]))  # find() reading past the index (KS-01)
        runs.append((WORK / "as2c_tests.exe", ["@bytes_self"]))  # memcpy of overlapping ranges (KS-44)
        runs.append((WORK / "as2c_tests.exe", ["@weak_full"]))  # a weak cell's freed target (KS-48)
        runs.append((WORK / "as2c_tests.exe", ["@gc_grow_twice"]))  # the freed old place of a moved block (KS-50)
        runs.append((WORK / "as2c_tests.exe", ["@embed_damaged"]))  # pixels past their block (KS-61)
    for exe_, argv in runs:
        check = " ".join(argv[:1]) + (" (asan)" if exe_ != exe else "")
        try:
            r = subprocess.run([str(exe_)] + argv, capture_output=True, timeout=120, env=env)
            out = r.stdout.decode("utf-8", errors="replace") + r.stderr.decode("utf-8", errors="replace")
            if r.returncode != 0 or "ok" not in out:
                problems.append("%s: exit %d %s" % (check, r.returncode, out.strip()[-400:]))
        except subprocess.TimeoutExpired:
            problems.append("%s: timeout" % check)
    return problems


def data_dir(base=None):
    """the SharedObject folder of the test runs. It holds a FOLDER where the save "as2c_flushfail" writes
    first (its file name escapes "_", SharedObject.fileName; the new text goes to <file>.sol.new): its
    flush must fail (T_SortSaveMask)"""
    d = (base or WORK) / "data"
    (d / "as2c_005fflushfail.sol.new").mkdir(parents=True, exist_ok=True)
    # @save_old (audit DS-01): the only save is <name>.sol.old, and the new one cannot take the name
    # (a FOLDER is there): the old one must stay
    (d / "as2c_ds01.sol").mkdir(parents=True, exist_ok=True)
    (d / "as2c_ds01.sol.old").write_text("kept", encoding="utf-8")
    return d


def run_host(tests):
    write_main(tests)
    exe = build()
    results = {}
    for t in tests:
        for mode, extra in (("", []), (" [collector stress]", ["gc"]), (" [incremental]", ["inc"]), (" [nursery]", ["nur"]), (" [nursery+marking]", ["nurm"])):
            try:
                # the stress runs collect very often: T_BlockSizes [collector stress] with the sanitizer took 59 s
                r = subprocess.run([str(exe), t] + extra, capture_output=True, timeout=120 if extra else 60)
                out = r.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n").splitlines()
                err = r.stderr.decode("utf-8", errors="replace").strip()
                code = r.returncode
                if "ERROR: AddressSanitizer" in err:  # keep the part that names the place
                    err = err[err.index("ERROR: AddressSanitizer"):][:1500]
                elif extra:
                    # the stress run must really have collected, or it proves nothing
                    m = re.search(r"collections: (\d+)", err)
                    if code == 0 and (m is None or int(m.group(1)) == 0):
                        err, code = "the collector never ran in the stress run", -1
                    elif m:
                        err = err.replace(m.group(0), "").strip()
                results[t + mode] = (out, err, code)
            except subprocess.TimeoutExpired:
                results[t + mode] = ([], "timeout", -1)
    return results


def devkitpro():
    for p in (os.environ.get("DEVKITPRO"), "C:/devkitPro", "/opt/devkitpro"):
        if p and pathlib.Path(p, "devkitARM").exists():
            return pathlib.Path(p)
    sys.exit("devkitPro not found (set DEVKITPRO)")


def build_3ds(tests):
    s = devkitpro()
    cc = s / "devkitARM" / "bin" / ("arm-none-eabi-gcc" + (".exe" if os.name == "nt" else ""))
    shutil.copy2(HERE / "main_3ds.c", WORK / "main_3ds.c")
    # each test's class set up first, as the PC main does (write_main)
    gen_h = (WORK / "game" / "gen" / "gen.h").read_text(encoding="utf-8")
    (WORK / "tests_3ds.h").write_text(
        "".join("static void run_%s(void) { %s%s_run(); }\n" % (t, ("%s_static_init(); " % t) if ("void %s_static_init(void);" % t) in gen_h else "", t)
                for t in tests) +
        "static const struct { const char *name; void (*run)(void); } TESTS[] = {\n" +
        "".join('\t{"%s", run_%s},\n' % (t, t) for t in tests) + "};\n", encoding="utf-8")
    files = []
    for d in ("as3", "flash", "game/gen"):
        files += sorted((WORK / d).glob("*.c"))
    files += [WORK / "platform" / "3ds" / "media.c", WORK / "main_3ds.c"]
    arch = ["-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", "-mtp=soft"]
    flags = arch + ["-O2", "-g", "-w", "-D__3DS__", "-std=gnu11", "-fwrapv", '-DPORT_DATA_ROOT="sdmc:/3ds/as2c_tests"',
                    "-I%s" % (WORK / "vendor"), "-I%s" % WORK, "-I%s" % (s / "libctru" / "include"),
                    "-I%s" % (s / "portlibs" / "3ds" / "include")] + os.environ.get("PORT_CFLAGS", "").split()
    objs = []
    with open(WORK / "build_3ds.log", "w") as log:
        for f in files:
            o = WORK / "obj3ds" / (f.stem + "_" + f.parent.name + ".o")
            o.parent.mkdir(exist_ok=True)
            if subprocess.run([str(cc), *flags, "-c", str(f), "-o", str(o)], stdout=log, stderr=log).returncode != 0:
                sys.exit("3DS BUILD FAILED: %s (see %s)" % (f.name, WORK / "build_3ds.log"))
            objs.append(o)
        elf = WORK / "as2c_tests.elf"
        # the object files in a file of their own: a Windows command line holds 32767 characters
        (WORK / "objs3ds.txt").write_text("".join('"%s"\n' % o.as_posix() for o in objs), encoding="utf-8")
        r = subprocess.run([str(cc), *arch, "-specs=3dsx.specs", "@%s" % (WORK / "objs3ds.txt").as_posix(), "-L%s" % (s / "portlibs" / "3ds" / "lib"),
                            "-L%s" % (s / "libctru" / "lib"), "-lcitro2d", "-lcitro3d", "-lctru", "-lm", "-o", str(elf)],
                           stdout=log, stderr=log)
    if r.returncode != 0:
        print("\n".join(l for l in (WORK / "build_3ds.log").read_text(errors="replace").splitlines() if "undefined" in l or "error" in l)[:3000])
        sys.exit("3DS LINK FAILED (see %s)" % (WORK / "build_3ds.log"))
    out = WORK / "as2c_tests.3dsx"
    # the embedded files go inside the .3dsx (main_3ds.c reads romfs:), so the .3dsx alone runs on a real 3DS
    romfs = WORK / "romfs3ds"
    if romfs.exists():
        shutil.rmtree(romfs)
    shutil.copytree(FILES / "pics", romfs / "pics")
    shutil.copytree(FILES / "fonts", romfs / "fonts")
    (romfs / "expected").mkdir()
    for n in tests:  # started by hand on a console the program compares by itself
        shutil.copy2(CASES / (n + ".expected"), romfs / "expected" / (n + ".txt"))
    # 3dsxtool embeds a romfs only together with an SMDH (title + icon for the Homebrew Launcher)
    from PIL import Image
    icon, smdh = WORK / "icon.png", WORK / "as2c_tests.smdh"
    Image.open(ENGINE / "tools" / "home" / "icon.png").convert("RGB").resize((48, 48), Image.NEAREST).save(icon)
    subprocess.run([str(s / "tools" / "bin" / "smdhtool"), "--create", "as2c tests", "as2c translator tests",
                    "as2c", str(icon), str(smdh)], check=True, capture_output=True)
    subprocess.run([str(s / "tools" / "bin" / "3dsxtool"), str(elf), str(out), "--smdh=%s" % smdh, "--romfs=%s" % romfs],
                   check=True, capture_output=True)
    return out


def gcc_check():
    """the engine and the generated code through the 3DS compiler (devkitARM GCC, syntax only): what MSVC
    lets pass, GCC may refuse (as3rt.h named `struct As3List` first in a parameter list: another type to
    GCC; every 3DS build failed, the PC tests passed, 2026-11-23). Returns the problems ([] = fine); None
    without devkitPro."""
    base = None
    for p in (os.environ.get("DEVKITPRO"), "C:/devkitPro", "/opt/devkitpro"):
        if p and pathlib.Path(p, "devkitARM").exists():
            base = pathlib.Path(p)
            break
    if base is None:
        return None
    cc = base / "devkitARM" / "bin" / ("arm-none-eabi-gcc" + (".exe" if os.name == "nt" else ""))
    files = []
    for d in ("as3", "flash", "game/gen"):
        files += sorted((WORK / d).glob("*.c"))
    flags = ["-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", "-mtp=soft", "-fsyntax-only", "-w", "-D__3DS__",
             "-std=gnu11", "-fwrapv", '-DPORT_DATA_ROOT="sdmc:/3ds/as2c_tests"', "-I%s" % (WORK / "vendor"), "-I%s" % WORK,
             "-I%s" % (base / "libctru" / "include"), "-I%s" % (base / "portlibs" / "3ds" / "include")]
    import concurrent.futures

    def one(f):
        r = subprocess.run([str(cc), *flags, str(f)], capture_output=True, text=True, errors="replace")
        return [l for l in (r.stdout + r.stderr).splitlines() if "error" in l][:5] if r.returncode != 0 else []
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get("PORT_JOBS") or os.cpu_count() or 4)) as pool:
        return [l for out in pool.map(one, files) for l in out]


AZAHAR_LOG = pathlib.Path(os.path.expandvars(r"%APPDATA%\Azahar\log\azahar_log.txt"))
UNMAPPED = re.compile(r"unmapped (\w+) (?:0x[0-9A-Fa-f]+ )?@ (0x[0-9A-Fa-f]+) at PC (0x[0-9A-Fa-f]+)")


def bad_accesses():
    """{test: [(kind, address, pc, function)]} from Azahar's log of the last run: what a real 3DS crashes on. The program
    writes the name of each test into that log (main_3ds.c), so one run tells whose they are"""
    if not AZAHAR_LOG.exists():
        return {}
    found, test = {}, ""
    for line in AZAHAR_LOG.read_text(errors="replace").splitlines():
        m = re.search(r"AS2C TEST (\w+);", line)
        if m:
            test = m.group(1)
        m = UNMAPPED.search(line)
        if m:
            found.setdefault((test, m.group(1), m.group(3)), m.group(2))
    tool = devkitpro() / "devkitARM" / "bin" / "arm-none-eabi-addr2line"
    out = {}
    for (test, kind, pc), addr in sorted(found.items()):
        r = subprocess.run([str(tool), "-f", "-e", str(WORK / "as2c_tests.elf"), pc], capture_output=True, text=True).stdout.split("\n")
        fn = "%s (%s)" % (r[0], r[1].replace("\\", "/").split("/")[-1]) if len(r) > 1 else "?"
        out.setdefault(test, []).append((kind, addr, pc, fn))
    return out


def azahar(data, start, count):
    if data.exists():
        shutil.rmtree(data)
    data.mkdir(parents=True)
    data_dir(data)  # main_3ds.c: As3_dataRoot = DIR "/data" (made after the folder is emptied: T_SortSaveMask)
    script = WORK / "autotest_in.txt"
    script.write_text("start %d\n%s" % (start, "count %d\n" % count if count else ""), encoding="ascii")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ENGINE / "tools" / "azahar" / "azahar_shot.ps1"),
                        "-Product", "as2c_tests", "-Wait", "1200", "-ScriptFile", str(script),
                        "-DoneText", "TESTS FINISHED", "-StallSeconds", "60", "-Unthrottled",
                        "-Out", str(WORK / ("azahar_%d.png" % start))], capture_output=True, text=True, errors="replace")
    # a test that crashed or hung: run_3ds sees it in the outputs and goes on with the next one
    if r.returncode != 0 and "never showed" not in "".join((r.stdout + r.stderr).split("\n")):
        sys.exit("Azahar run failed: " + (r.stdout + r.stderr).strip()[-600:])


def run_3ds(tests):
    exe = build_3ds(tests)
    sd = pathlib.Path(os.path.expandvars(r"%APPDATA%\Azahar\sdmc\3ds"))
    shutil.copy2(exe, sd / "as2c_tests.3dsx")
    data = sd / "as2c_tests"
    results = {}
    start = 0
    while start < len(tests):
        azahar(data, start, 0)
        bad = bad_accesses()
        nxt = len(tests)
        for i in range(start, len(tests)):
            t = tests[i]
            f = data / (t + ".out")
            if not f.exists():
                nxt = i  # never started: the previous one crashed or hung
                break
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            if lines and lines[-1] == "#END":
                results[t] = (lines[:-1], "", 0)
            else:
                results[t] = (lines, "crashed or hung on the 3DS (no #END)", -1)
                nxt = i + 1
                break
        if nxt == start:
            results[tests[start]] = ([], "did not start on the 3DS", -1)
            nxt = start + 1
        for t, mine in bad.items():
            t = t or tests[start]
            out, err, code = results.get(t, ([], "", 0))
            msg = "Azahar logged a bad memory access (a real 3DS crashes here):\n" + "\n".join("%s @ %s at PC %s in %s" % m for m in mine)
            results[t] = (out, (err + "\n" if err else "") + msg, -1)
        start = nxt
    return results


def roots_check():
    """as2c --roots (translated games: only what the document class reaches, as mxmlc links it) on
    tests/roots_case: a `dynamic class` used by name and a class named in a string literal stay; a
    class reached only by a name made at run time ("Lev" + "el1") is left out and its lookup is listed
    in the report; naming it as a root (port.json "translated": {"keep"}) keeps it. -> list of problems"""
    out = WORK / "roots_out"
    if out.exists():
        shutil.rmtree(out)
    problems = []
    for roots, want_level in ((["Main"], False), (["Main", "Level1"], True)):
        r = subprocess.run([sys.executable, str(HERE.parent / "as2c.py"), "--src", str(HERE / "roots_case"),
                            "--flixel", str(ENGINE / "tools/flixel_src/2.55/org/flixel"), "--out", str(out), "--roots"] + roots, capture_output=True, text=True)
        if r.returncode != 0:
            return ["as2c failed: " + (r.stderr or r.stdout)[-400:]]
        report = (out / "gen_report.txt").read_text(encoding="utf-8")
        for cls in ("DynBox", "Named", "Main"):
            if not (out / (cls + ".c")).exists():
                problems.append("--roots %s: %s was left out" % (" ".join(roots), cls))
        if (out / "Level1.c").exists() != want_level:
            problems.append("--roots %s: Level1 %s" % (" ".join(roots), "missing" if want_level else "kept"))
        if "Main.as:14:" not in report:
            problems.append("--roots %s: the computed getDefinitionByName (Main.as:14) is not in the report" % " ".join(roots))
        shutil.rmtree(out)
    return problems


def texts_check():
    """as2c --texts (port/texts.json, tools/as2c/texts.py) refuses a table that would do less than it says: a "was"
    that no string of the code is, the same "was" twice, an entry without "now". (What it changes: cases/T_PortTexts.)
    -> list of problems"""
    out = WORK / "texts_out"
    table = WORK / "texts_case.json"
    problems = []
    cases = (('{"code": [{"was": "no game has this text", "now": "x"}]}', "no string of the code is 'no game has this text'"),
             ('{"code": [{"was": "a", "now": "b"}, {"was": "a", "now": "c"}]}', "the same \"was\" twice"),
             ('{"code": [{"was": "a"}]}', '"was" (a text, not empty) and "now"'),
             ('{"code": [{"was": "a", "now": "b", "in": 3}]}', '"in" is a class name'),
             ('{"words": []}', 'an object with "code" and/or "screen"'))
    for text, want in cases:
        table.write_text(text, encoding="utf-8")
        r = subprocess.run([sys.executable, str(HERE.parent / "as2c.py"), "--src", str(HERE / "roots_case"),
                            "--flixel", str(ENGINE / "tools/flixel_src/2.55/org/flixel"), "--out", str(out), "--roots", "Main",
                            "--texts", str(table)], capture_output=True, text=True)
        if r.returncode == 0 or want not in r.stderr:
            problems.append("%s: exit %d, wanted an error with %r: %s" % (text, r.returncode, want, (r.stderr or r.stdout)[-300:]))
    shutil.rmtree(out, ignore_errors=True)
    table.unlink()
    return problems


OVERRIDE_GEN = """/* Menu.as (translated by as2c: do not edit, fix the tool) */
#include "../game.h"

const char Menu_title[] = "a{b}c;";
static int Menu_tbl[3] = {1, 2, 3};

static Any Menu_fn1(void *env)
{
	return ANY_UNDEF; /* } in a comment */
}

void Menu_update(Menu *self)
{
	if (self != NULL) { self->n++; }
}

int32_t Menu_score(Menu *self, int32_t k)
{
	return k * 2;
}
"""


def override_check():
    """tools/port_override.py (port.py's per-game C function overrides): a function of the generated file
    replaced by port/common or port/<platform> (the platform's first), helpers and includes added, every
    other function as as2c wrote it; and each refused case an error. -> list of problems"""
    sys.path.insert(0, str(ENGINE / "tools"))
    import importlib
    import port_override as po
    importlib.reload(po)
    problems = []
    root = WORK / "override_case"
    shutil.rmtree(root, ignore_errors=True)
    gen = root / "game" / "gen"
    gen.mkdir(parents=True)
    (root / "game" / "game.h").write_text("/* game.h */\n", encoding="utf-8")
    (gen / "Menu.c").write_text(OVERRIDE_GEN, encoding="utf-8")
    items, _ = po.scan(OVERRIDE_GEN)
    base = {it.name: it for it in items if it.kind == "func"}
    if sorted(base) != ["Menu_fn1", "Menu_score", "Menu_update"]:
        return ["the scanner found the functions %s" % sorted(base)]
    h = {n: po.base_hash(it) for n, it in base.items()}

    def port(files):
        d = root / "port"
        shutil.rmtree(d, ignore_errors=True)
        for rel, text in files.items():
            f = d / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        return d

    def merged(platform):
        out = root / "out" / platform
        shutil.rmtree(out, ignore_errors=True)
        mapping, _ = po.merge(gen, root / "port", platform, out)
        f = out / "Menu.c"
        return f.read_text(encoding="utf-8") if f.exists() else None

    common = ("#include <string.h>\n/* as2c-base: %s */\nint32_t Menu_score(Menu *self,int32_t k)\n{\n\treturn k * 3; /* COMMON */\n}\n"
              % h["Menu_score"])
    plat = ("static int Menu_helper(int v) { return v + 1; }\n\n/* as2c-base: %s */\nvoid Menu_update(Menu *self)\n{\n"
            "\tself->n = Menu_helper(self->n); /* 3DS */\n}\n" % h["Menu_update"])
    both = "/* as2c-base: %s */\nvoid Menu_update(Menu *self)\n{\n\tself->n = 0; /* COMMON UPDATE */\n}\n" % h["Menu_update"]
    port({"common/Menu.c": common + both, "3ds/Menu.c": plat})
    m3, mpc = merged("3ds"), merged("pc")
    for want, text, what in (("/* 3DS */", m3, "the 3DS override"), ("/* COMMON */", m3, "the common override in the 3DS build"),
                             ("static int Menu_helper", m3, "the static helper"), ("#include <string.h>", m3, "the include"),
                             ("/* COMMON */", mpc, "the common override in the PC build"), ("/* COMMON UPDATE */", mpc, "common's Menu_update on the PC"),
                             ("} in a comment", m3, "the untouched Menu_fn1"), ('"a{b}c;"', m3, "the untouched string"),
                             ("{1, 2, 3}", m3, "the untouched initializer"), ("#line", m3, "#line directives")):
        if text is None or want not in text:
            problems.append("merge: %s is missing" % what)
    if m3 is not None:
        if "/* COMMON UPDATE */" in m3:
            problems.append("merge: common's Menu_update was used where port/3ds has its own")
        if "return k * 2;" in m3:
            problems.append("merge: the generated Menu_score stayed beside its override")
        if m3.find("Menu_helper(int v)") > m3.find("void Menu_update"):
            problems.append("merge: the helper comes after the function that uses it")
        if "game/game.h" not in m3.replace("\\\\", "/"):
            problems.append("merge: #include \"../game.h\" was not made absolute")
    if (gen / "Menu.c").read_text(encoding="utf-8") != OVERRIDE_GEN:
        problems.append("merge: the generated file was changed")

    # a wrapper: the override calls <name>__base, the generated function kept under that name (static)
    port({"3ds/Menu.c": "/* as2c-base: %s */\nint32_t Menu_score(Menu *self, int32_t k)\n{\n"
                        "\treturn Menu_score__base(self, k) + 1; /* WRAP */\n}\n" % h["Menu_score"]})
    mw = merged("3ds")
    if mw is None or "/* WRAP */" not in mw:
        problems.append("__base: the wrapping override is missing")
    elif re.search(r"static\s+int32_t\s+Menu_score__base\s*\(\s*Menu \*self,\s*int32_t k\)\s*\{\s*return k \* 2;", mw) is None:
        problems.append("__base: the generated Menu_score is not kept as static Menu_score__base")
    elif mw.find("Menu_score__base(Menu") > mw.find("/* WRAP */"):
        problems.append("__base: Menu_score__base comes after the override that calls it")
    elif "Menu_update__base" in mw:
        problems.append("__base: a function that no override wraps was kept as __base")

    # variables shared between override files (one file defines it, another declares it extern): a name
    # of their own, kept as written, before the first function
    port({"3ds/Menu.c": "BitmapData *Port_sharedPicture;\nextern int Port_sharedCount, Port_sharedMore[4];\n\n"
                        "/* as2c-base: %s */\nvoid Menu_update(Menu *self)\n{\n\tself->n = Port_sharedCount; /* SHARED */\n}\n"
                        % h["Menu_update"]})
    try:
        ms = merged("3ds")
        if ms is None or "BitmapData *Port_sharedPicture;" not in ms or "extern int Port_sharedCount" not in ms:
            problems.append("shared: the shared variables are missing")
        elif ms.find("Port_sharedPicture;") > ms.find("/* SHARED */"):
            problems.append("shared: a shared variable comes after the function that uses it")
    except po.OverrideError as e:
        problems.append("shared: refused: %s" % str(e)[:200])

    bad = {
        "no generated file": ({"3ds/Nope.c": "static int x;\n"}, "there is no generated Nope.c"),
        "unknown folder": ({"wiiu/Menu.c": "static int x;\n"}, "unknown folder"),
        "not in the generated file": ({"3ds/Menu.c": "void Menu_other(Menu *self)\n{\n}\n"}, "is not a function of the generated"),
        "signature": ({"3ds/Menu.c": "/* as2c-base: %s */\nvoid Menu_update(Menu *self, int x)\n{\n}\n" % h["Menu_update"]}, "signature of Menu_update differs"),
        "twice": ({"3ds/Menu.c": ("/* as2c-base: %s */\nvoid Menu_update(Menu *self)\n{\n}\n" % h["Menu_update"]) * 2}, "defined twice"),
        "no hash": ({"3ds/Menu.c": "void Menu_update(Menu *self)\n{\n}\n"}, "as2c-base: %s" % h["Menu_update"]),
        "old hash": ({"3ds/Menu.c": "/* as2c-base: 000000000000 */\nvoid Menu_update(Menu *self)\n{\n}\n"}, "changed since this override"),
        "define": ({"3ds/Menu.c": "#define X 1\n"}, "only #include lines"),
        # a shared variable (not static) needs a name of its own: one of the generated program's (here a
        # function's) would be a second, different thing of that name
        "generated name": ({"3ds/Menu.c": "int Menu_fn1;\n"}, "name of the generated program"),
        "generated name, extern": ({"3ds/Menu.c": "extern Number Menu_title;\n"}, "name of the generated program"),
        "stale pc in a 3ds build": ({"pc/Menu.c": "void Menu_update(Menu *self)\n{\n}\n"}, "as2c-base"),
    }
    for what, (files, msg) in bad.items():
        port(files)
        try:
            po.merge(gen, root / "port", "3ds", root / "out" / "bad")
            problems.append("no error for %s" % what)
        except po.OverrideError as e:
            if msg not in str(e):
                problems.append("%s: the error does not say %r: %s" % (what, msg, str(e)[:200]))

    # override-accept writes the hash; then the merge goes through
    port({"3ds/Menu.c": "void Menu_update(Menu *self)\n{\n\tself->n = 7;\n}\n"})
    try:
        changed = po.accept(gen, root / "port")
        if len(changed) != 1 or merged("3ds") is None:
            problems.append("accept: %s" % changed)
    except po.OverrideError as e:
        problems.append("accept: %s" % e)
    # no port/ folder: nothing changes
    shutil.rmtree(root / "port")
    if po.merge(gen, root / "port", "3ds", root / "out" / "none")[0]:
        problems.append("without port/ a file was merged")

    # a real generated file of this build, its run() replaced: it must compile (devkitARM, as the 3DS build)
    real = WORK / "game" / "gen" / "T_ScanText.c"
    if real.exists():
        ritems, _ = po.scan(real.read_text(encoding="utf-8"), str(real))
        run_fn = next((it for it in ritems if it.kind == "func" and it.name == "T_ScanText_run"), None)
        if run_fn is None:
            problems.append("T_ScanText_run was not found in the generated T_ScanText.c")
        else:
            rgen = real.parent  # read only (the merge writes its copy under override_case)
            rport = root / "real" / "port" / "3ds"
            rport.mkdir(parents=True)
            (rport / "T_ScanText.c").write_text(
                '#include <stdio.h>\nstatic const char *T_ScanText_word(void) { return "overridden"; }\n\n'
                "/* as2c-base: %s */\nvoid T_ScanText_run(void)\n{\n\tas3_trace(T_ScanText_word());\n}\n" % po.base_hash(run_fn),
                encoding="utf-8")
            mapping, _ = po.merge(rgen, root / "real" / "port", "3ds", root / "real" / "out")
            out = root / "real" / "out" / "T_ScanText.c"
            s = devkitpro()
            cc = s / "devkitARM" / "bin" / ("arm-none-eabi-gcc" + (".exe" if os.name == "nt" else ""))
            flags = ["-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", "-mtp=soft", "-fsyntax-only", "-w", "-D__3DS__",
                     "-std=gnu11", "-fwrapv", "-I%s" % (WORK / "vendor"), "-I%s" % WORK,
                     "-I%s" % (s / "libctru" / "include"), "-I%s" % (s / "portlibs" / "3ds" / "include")]
            r = subprocess.run([str(cc), *flags, str(out)], capture_output=True, text=True, errors="replace")
            if r.returncode != 0:
                problems.append("the merged T_ScanText.c does not compile: " + (r.stdout + r.stderr)[-400:])
    sys.path.pop(0)
    return problems


def tools_check():
    """the tools must say failure in their exit code (audit F3DS-03/04/05, 2026-11-25): as2c --strict
    with a source that does not parse, translated_check.py with C that does not compile and with no C,
    all_games.py --only with a name that is no game. -> list of problems"""
    problems = []
    tmp = WORK / "tools_case"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(HERE / "roots_case", tmp / "src")
    (tmp / "src" / "Broken.as").write_text("package {\n  public class Broken {\n    public function f( {\n  }\n}\n", encoding="utf-8")
    base = [sys.executable, str(HERE.parent / "as2c.py"), "--src", str(tmp / "src"),
            "--flixel", str(ENGINE / "tools/flixel_src/2.55/org/flixel"), "--out", str(tmp / "out")]
    r = subprocess.run(base + ["--strict"], capture_output=True, text=True)
    if r.returncode == 0:
        problems.append("as2c --strict returned 0 with a source that does not parse (Broken.as)")
    r = subprocess.run(base, capture_output=True, text=True)
    if r.returncode != 0:
        problems.append("as2c without --strict (the survey) failed on a parse error: " + (r.stderr or r.stdout)[-300:])
    # an [Embed] without a source file: the emitter crashed on it and the class was missing from classes.c
    # (code scan KS-25). An error of the source: --strict fails and names it, the survey writes every class
    (tmp / "src" / "Broken.as").unlink()
    (tmp / "src" / "NoSource.as").write_text("package {\n  public class NoSource {\n    [Embed(mimeType=\"image/png\")]\n"
                                             "    public static var Pic:Class;\n  }\n}\n", encoding="utf-8")
    r = subprocess.run(base + ["--strict"], capture_output=True, text=True)
    if r.returncode == 0 or "[Embed] without a source file" not in r.stderr:
        problems.append("as2c --strict did not report an [Embed] without a source (exit %d): %s" % (r.returncode, (r.stderr or r.stdout)[-300:]))
    shutil.rmtree(tmp / "out", ignore_errors=True)
    r = subprocess.run(base, capture_output=True, text=True)
    if r.returncode != 0 or "crashed: 0" not in r.stdout or "NoSource" not in (tmp / "out" / "classes.c").read_text(encoding="utf-8", errors="replace"):
        problems.append("as2c without --strict crashed on an [Embed] without a source, or left its class out: " + (r.stderr or r.stdout)[-300:])
    check = HERE / "translated_check.py"
    for name, text, want in (("__tools_empty", None, 1), ("__tools_bad", "int f(void) { return undeclared_name; }\n", 1)):
        d = WORK / "translated" / name
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        if text is not None:
            if devkitpro() is None:
                continue
            (d / "Bad.c").write_text(text, encoding="utf-8")
        r = subprocess.run([sys.executable, str(check), name], capture_output=True, text=True)
        if r.returncode != want:
            problems.append("translated_check.py %s returned %d, not %d" % (name, r.returncode, want))
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(WORK / "translated" / ("build_" + name), ignore_errors=True)
    r = subprocess.run([sys.executable, str(ENGINE / "tools/all_games.py"), "--mode", "translated", "--only", "__no_such_game__", "check"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        problems.append("all_games.py --only __no_such_game__ returned 0 (no step ran)")
    # the program's name, SD folder and title: port.json's (no -tr since the hand ports left, 2026-12-05)
    game = tmp / "names"
    game.mkdir(parents=True, exist_ok=True)
    (game / "port.json").write_text('{"name": "names", "title": "Names"}', encoding="utf-8")
    show = ("import sys; sys.path.insert(0, %r); import port; port.set_game(%r); port.set_translated(); "
            "print(port.NAME, port.DATA_ROOT, port.TITLE, sep='|')" % (str(ENGINE / "tools"), str(game)))
    want = "names|sdmc:/3ds/names|Names"
    r = subprocess.run([sys.executable, "-c", show], capture_output=True, text=True)
    if r.stdout.strip() != want:
        problems.append("port.py's names: %r, not %r %s" % (r.stdout.strip(), want, r.stderr[-200:]))
    problems += own_assets_check(tmp / "own_assets")
    shutil.rmtree(tmp, ignore_errors=True)
    return problems + home_check() + sync_check()


def own_assets_check(game):
    """port/assets/<path> takes the place of the source file <path> in the game's assets (port.py own_asset: Anodyne's font
    with Turkish letters), and a file there that replaces nothing stops the build. -> list of problems"""
    from PIL import Image
    problems = []
    (game / "src/res").mkdir(parents=True, exist_ok=True)
    (game / "port/assets/res").mkdir(parents=True, exist_ok=True)
    (game / "port.json").write_text('{"name": "oa", "asset_root": "src"}', encoding="utf-8")
    Image.new("RGBA", (3, 2), (255, 0, 0, 255)).save(game / "src/res/a.png")
    Image.new("RGBA", (3, 2), (0, 0, 255, 255)).save(game / "port/assets/res/a.png")
    Image.new("RGBA", (3, 2), (0, 0, 255, 255)).save(game / "want.png")
    run = ("import sys; sys.path.insert(0, %r); import port; port.set_game(%r); port.set_translated(); port.assets_translated(); "
           "port.convert_png(port.ROOT / 'want.png', port.ROOT / 'want.argb', rle=True, palette=True, deflate=True)"
           % (str(ENGINE / "tools"), str(game)))
    r = subprocess.run([sys.executable, "-c", run], capture_output=True, text=True)
    made, want = game / "assets/res/a.png.argb", game / "want.argb"
    if r.returncode != 0 or not made.exists() or not want.exists():
        problems.append("port/assets: the build failed: %s" % (r.stdout + r.stderr)[-300:])
    elif made.read_bytes() != want.read_bytes():
        problems.append("port/assets/res/a.png did not take the place of src/res/a.png")
    Image.new("RGBA", (1, 1)).save(game / "port/assets/res/nothing.png")
    r = subprocess.run([sys.executable, "-c", run], capture_output=True, text=True)
    if r.returncode == 0 or "nothing.png" not in r.stdout + r.stderr:
        problems.append("port/assets/res/nothing.png replaces nothing, and the build went on")
    return problems


def home_check():
    """the HOME menu's side of a game: icon.png and banner.png from home/3ds/art.json (tools/home/home_art.py), and the .cia's
    numbers, texts and settings file (tools/home/cia.py). Needs neither makerom nor bannertool. -> list of problems"""
    import json
    from PIL import Image
    sys.path.insert(0, str(ENGINE / "tools"))
    import all_games
    from home import cia, home_art
    problems = []
    game = WORK / "home_case"
    shutil.rmtree(game, ignore_errors=True)
    (game / "home/3ds").mkdir(parents=True)
    if home_art.make(game):
        problems.append("home_art.make: pictures without home/3ds/art.json")
    Image.new("RGBA", (4, 2), (255, 255, 255, 255)).save(game / "home/dot.png")
    layers = [{"fill": ["#000000", "#0000ff"]}, {"pic": "home/dot.png", "at": [10, 11], "scale": 2, "color": "#ff0000"},
              {"rects": [[30, 30, 4, 4, "#00ff00"]]}, {"text": "A", "at": [24, 24], "color": "#ffff00", "outline": "#112233"},
              {"map": ["#."], "cell": 3, "at": [41, 4], "colors": {"#": "#abcdef"}}]
    art = {"icon": layers, "banner": layers, "frame": "#ff00ff"}
    (game / "home/3ds/art.json").write_text(json.dumps(art), encoding="utf-8")
    home_art.make(game)
    icon, banner = Image.open(game / "home/3ds/icon.png"), Image.open(game / "home/3ds/banner.png")
    if (icon.mode, icon.size, banner.mode, banner.size) != ("RGB", (48, 48), "RGBA", (256, 128)):
        problems.append("home_art: icon %s %s, banner %s %s" % (icon.mode, icon.size, banner.mode, banner.size))
    for at, want in (((0, 0), (0, 0, 0)), ((0, 47), (0, 0, 255)), ((6, 9), (255, 0, 0)), ((13, 12), (255, 0, 0)), ((31, 31), (0, 255, 0)),
                     ((39, 4), (171, 205, 239))):
        if icon.getpixel(at) != want:
            problems.append("home_art: icon pixel %s is %s, not %s" % (at, icon.getpixel(at), want))
    if not {(255, 255, 0), (17, 34, 51)} <= {c for _n, c in icon.getcolors(4096)}:
        problems.append("home_art: the text or its outline is not in the icon")
    if banner.getpixel((0, 0))[3] != 0 or banner.getpixel((128, 2)) != (255, 0, 255, 255) or banner.getpixel((31, 31)) != (0, 255, 0, 255):
        problems.append("home_art: the banner's corner, edge or inside is wrong")
    art["icon"] = layers[1:]
    (game / "home/3ds/art.json").write_text(json.dumps(art), encoding="utf-8")
    try:
        home_art.make(game)
        problems.append("home_art: an icon with holes was accepted")
    except ValueError:
        pass
    # two games with one number would replace each other on the console
    seen = {}
    for g in all_games.GAMES:
        cfg = json.loads((g / "port.json").read_text(encoding="utf-8"))
        name = cfg.get("name", "game")
        uid, _code = cia.title_id(name, cfg.get("3ds", {}).get("cia"))
        if uid in seen:
            problems.append("cia: %s and %s have the same title number 0x%X: set unique_id in port.json" % (seen[uid], name, uid))
        seen[uid] = name
    if cia.title_id("mode") != (0xFC7AB, "CTR-P-0E5N"):  # an update would not go over the installed game any more
        problems.append("cia: the number made from a name changed: %s" % (cia.title_id("mode"),))
    if cia.title_id("x", {"unique_id": "0xFB123", "product_code": "CTR-P-ABCD"}) != (0xFB123, "CTR-P-ABCD"):
        problems.append("cia: port.json's unique_id / product_code are not used")
    try:
        cia.title_id("x", {"unique_id": "0x00123"})
        problems.append("cia: a title number outside of homebrew's range was accepted")
    except cia.CiaError:
        pass
    text = cia.rsf(0xFB123, "CTR-P-ABCD", "Fear Less! 2: More", "a/romfs")
    body = [l for l in text.splitlines() if not l.startswith("#")]
    if any("@" in l for l in body) or '"Fear Les"' not in text or "0xFB123" not in text or '"a/romfs"' not in text:
        problems.append("cia.rsf is not filled in: %s" % [l for l in body if "@" in l or "Title  " in l])
    (game / "a.smdh").write_bytes(b"SMDH" + bytes(0x36C0 - 4))
    cia.home_smdh(game / "a.smdh", game / "b.smdh", "T" * 100, "Me")
    d = (game / "b.smdh").read_bytes()
    if len(d) != 0x36C0 or d[8:0x88].decode("utf-16-le") != "T" * 63 + "\0" or d[0x188:0x18E] != "Me\0".encode("utf-16-le") or d[0x2028] != 5:
        problems.append("cia.home_smdh: texts or flags are wrong")
    shutil.rmtree(game, ignore_errors=True)
    return problems


def publish_check(game, game_sync):
    """port.py publish (game_sync.publish) on a synced game with a remote of its own: it refuses while FlashPorter has
    uncommitted changes or the lock names another commit; it commits only what sync wrote (a file of the game's own, even
    one staged by hand, stays out), pushes, and a second run does nothing. -> list of problems"""
    import json
    import os
    problems = []
    remote = WORK / "sync_remote.git"
    shutil.rmtree(remote, ignore_errors=True)
    shutil.rmtree(game / ".git", ignore_errors=True)

    def git(*a, at=game):
        r = subprocess.run(["git", "-C", str(at), *a], capture_output=True, text=True, errors="replace")
        return r.stdout.strip()

    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    git("init", "-q", "-b", "main")
    git("config", "user.name", "test")
    git("config", "user.email", "test@example.invalid")
    git("commit", "-q", "--allow-empty", "-m", "start")
    git("remote", "add", "origin", str(remote))
    git("push", "-q", "-u", "origin", "main")
    own = game / "port/own.txt"
    own.parent.mkdir(exist_ok=True)
    own.write_text("mine")
    git("add", "port/own.txt")
    fake = "f" * 40
    lock_file = game / game_sync.LOCK
    lock = json.loads(lock_file.read_text(encoding="utf-8"))
    real = game_sync.version
    try:
        for state, lock_commit, why in (((fake, True), fake, "FlashPorter has uncommitted changes"),
                                        ((fake, False), "e" * 40, "the lock names another commit")):
            game_sync.version = lambda _eng, s=state: s
            lock_file.write_text(json.dumps({**lock, "flashporter": lock_commit, "uncommitted_changes": False}), encoding="utf-8")
            try:
                game_sync.publish(game, ENGINE)
                problems.append("publish: went on though %s" % why)
            except ValueError:
                pass
        game_sync.version = lambda _eng: (fake, False)
        lock_file.write_text(json.dumps({**lock, "flashporter": fake, "uncommitted_changes": False}), encoding="utf-8")
        said = game_sync.publish(game, ENGINE)
        files = git("show", "--name-only", "--format=%s", "HEAD").splitlines()
        if files[0] != "FlashPorter " + fake[:12] or "flashporter.lock" not in files or not any(f.startswith("engine/") for f in files):
            problems.append("publish: the commit is %s" % files[:4])
        if "port/own.txt" in files or "port/own.txt" not in git("diff", "--cached", "--name-only"):
            problems.append("publish: took the game's own file, or unstaged it")
        if git("rev-parse", "HEAD") != git("rev-parse", "main", at=remote) or "port/own.txt" not in said:
            problems.append("publish: not pushed, or did not name the game's own change: %s" % said)
        again = game_sync.publish(game, ENGINE)
        if "nothing to commit" not in again or "up to date" not in again:
            problems.append("publish: the second run said %s" % again)
    except ValueError as e:
        problems.append("publish: %s" % e)
    finally:
        game_sync.version = real
    for d in (remote, game / ".git"):  # git's objects are read-only on Windows
        shutil.rmtree(d, onexc=lambda _f, path, _e: (os.chmod(path, 0o666), os.remove(path)))
    return problems


def sync_check():
    """a game's folder as a repository (tools/game_sync.py): sync writes engine/, the workflows and flashporter.lock, a second
    sync writes nothing, verify finds a changed, an added and a lost file, a game's own copy of port.py knows its game and
    translates nothing; assets are made again by their source's content, not its time. -> list of problems"""
    import json
    import os
    from pathlib import Path
    from PIL import Image
    sys.path.insert(0, str(ENGINE / "tools"))
    import all_games
    import game_sync
    problems = []
    game = WORK / "sync_case"
    shutil.rmtree(game, ignore_errors=True)
    (game / "generated/game/gen").mkdir(parents=True)
    (game / "generated/game/gen/a.c").write_bytes(b'static const char *data = "used.xml";\n')
    (game / "port.json").write_text('{"name": "synced", "title": "Sync & Co: 2"}', encoding="utf-8")
    port = [sys.executable, str(ENGINE / "tools/port.py"), "--game", str(game)]

    def run(cmd):
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        return r.returncode, r.stdout + r.stderr

    def times():
        return {f.relative_to(game).as_posix(): (f.stat().st_mtime_ns, f.read_bytes()) for f in game.rglob("*") if f.is_file() and "__pycache__" not in f.parts}

    if run(port + ["sync"])[0] == 0:
        problems.append("sync: accepted a game without assets/")
    # assets by content: a data file only when the code names it
    src = game / "original/src"
    (src / "org/flixel").mkdir(parents=True)
    (src / "org/flixel/FlxG.as").write_text("package org.flixel { public class FlxG {} }", encoding="utf-8")
    (src / "Main.as").write_text('package { public class Main {} }', encoding="utf-8")
    Image.new("RGB", (4, 4), (1, 2, 3)).save(src / "p.png")
    (src / "used.xml").write_text("<a/>", encoding="utf-8")
    (src / "unused.bak").write_text("x", encoding="utf-8")
    (src / "LICENSE.txt").write_text("free", encoding="utf-8")
    (game / "original/license.txt").write_text("free", encoding="utf-8")
    (game / "assets").mkdir()  # as the assets of before 2026-12-05 were: no checksums, files the code does not name
    (game / "assets/LICENSE.txt").write_text("free", encoding="utf-8")
    (game / "assets/unused.bak").write_text("x", encoding="utf-8")
    (game / "assets/.sources_manifest").write_text("LICENSE.txt\nunused.bak\n", encoding="utf-8")
    code, text = run(port + ["assets"])
    if not (game / "assets/LICENSE.txt").exists():
        problems.append("assets: the license was removed with the files the game does not name")
    if code or not (game / "assets/used.xml").exists() or (game / "assets/unused.bak").exists() or not (game / "assets/p.png.argb").exists():
        problems.append("assets: %s" % text[-400:])
        return problems
    first = times()
    for f in src.rglob("*"):  # as after a git checkout: every source newer than what was made from it
        os.utime(f, (4e9, 4e9))
    run(port + ["assets"])
    again = times()
    for name in ("assets/p.png.argb", "assets/used.xml", "assets/fonts/system_8.font"):
        if again[name][0] != first[name][0]:
            problems.append("assets: %s was made again though its source is the same" % name)
    (src / "used.xml").write_text("<b/>", encoding="utf-8")
    (src / "p.png").unlink()
    run(port + ["assets"])
    if (game / "assets/used.xml").read_text(encoding="utf-8") != "<b/>" or (game / "assets/p.png.argb").exists():
        problems.append("assets: a changed source was not converted, or a lost one's picture stayed")
    # sync and verify
    code, text = run(port + ["sync"])
    if code:
        return problems + ["sync: %s" % text[-400:]]
    first = times()
    run(port + ["sync"])
    again = times()
    if first != again:
        problems.append("sync: the second run wrote %s" % [n for n in again if again[n] != first.get(n)])
    crlf = [n for n, (_t, d) in first.items() if n.startswith("engine/") and Path(n).suffix in game_sync.TEXT and b"\r\n" in d]
    if crlf:
        problems.append("sync: CRLF line ends in %s" % crlf[:3])
    for n, (_t, d) in first.items():
        if n.startswith(".") and (b"@NAME@" in d or b"@TITLE@" in d or b"\r" in d):
            problems.append("sync: %s is not filled in" % n)
    flow = first.get(".github/workflows/build-3dsx.yml", (0, b""))[1]
    for want in (b"synced.3dsx", b"synced.cia", b"synced-cia-qr.png", b"build/translated/3ds/synced.elf"):
        if want not in flow:
            problems.append("sync: the workflow does not name %s" % want.decode())
    if ".github/workflows/build-cia.yml" in first:
        problems.append("sync: wrote the old build-cia.yml")
    old = game / ".github/workflows/build-cia.yml"  # an older sync's file goes; one written by people stays
    old.write_bytes(game_sync.WRITTEN_BY + b" (tools/game_repo/workflows)\n")
    run(port + ["sync"])
    if old.exists():
        problems.append("sync: the old build-cia.yml was not removed")
    old.write_bytes(b"# my own\n")
    run(port + ["sync"])
    if not old.exists():
        problems.append("sync: removed a build-cia.yml that people wrote")
    old.unlink()
    try:
        import yaml
        for n in (".github/workflows/build-3dsx.yml",):
            if not yaml.safe_load(first[n][1].decode("utf-8")).get("jobs"):
                problems.append("sync: %s has no jobs" % n)
        yaml.safe_load((ENGINE / ".github/workflows/sync-games.yml").read_text(encoding="utf-8"))
    except ImportError:
        pass
    own = [sys.executable, str(game / "engine/tools/port.py")]
    if run(own + ["verify"])[0]:
        problems.append("verify: FAILED on what sync wrote: %s" % run(own + ["verify"])[1][-300:])
    code, text = run(own + ["gen"])
    if code == 0 or "only FlashPorter translates" not in text:
        problems.append("the game's own port.py: gen said %r" % text[-200:])
    target = game / "generated/game/gen/a.c"
    data = target.read_bytes()
    extra = game / "assets/extra.txt"
    for what, do, undo in (("a changed file", lambda: target.write_bytes(data + b"/* hand */"), lambda: target.write_bytes(data)),
                           ("an added file", lambda: extra.write_text("x"), extra.unlink),
                           ("a lost file", target.unlink, lambda: target.write_bytes(data))):
        do()
        if len(game_sync.verify(game)) != 1:
            problems.append("verify: did not find %s" % what)
        undo()
    if game_sync.verify(game):
        problems.append("verify: still FAILED after the files were put back")
    problems += publish_check(game, game_sync)
    # a module that port.py and its helpers import is in the copy too (beside FlashPorter a missing one is not noticed: each
    # script adds its own folder only)
    import ast
    for f in sorted((game / "engine/tools").rglob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            used = []  # paths under tools/: "cia.py" for `import cia`, "home/cia.py" for `from home import cia` (2026-12-05: subfolders)
            if isinstance(node, ast.Import):
                used = [a.name.replace(".", "/") + ".py" for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                base = node.module.replace(".", "/")
                used = [base + ".py"] + [base + "/" + a.name + ".py" for a in node.names]
            for m in used:
                if (ENGINE / "tools" / m).exists() and not (game / "engine/tools" / m).exists():
                    problems.append("sync: %s imports %s, which is not in engine/tools (game_sync.py ENGINE_TOOLS)" % (f.name, m))
    # the list the workflow reads; beside a lone checkout of FlashPorter there are no games
    names = [l for l in (ENGINE / "games.txt").read_text(encoding="utf-8").split("\n") if l and not l.startswith("#")]
    if all_games.GAMES and names != [g.name for g in all_games.GAMES]:
        problems.append("games.txt does not name the games beside flashporter: %s" % sorted(set(names) ^ {g.name for g in all_games.GAMES}))
    shutil.rmtree(game, ignore_errors=True)
    return problems


def depth_test():
    """tools/pictures/relief.py and port.py depth_file: a depth map is used as it is (2026-12-05: no steps), a thing has the range it was
    given though map and colours say the same for it and the wall behind it (2026-12-04, Fear Less!'s monster), and what stands in a
    room seen from above grows out of the floor"""
    try:
        import numpy as np
        import struct
        import zlib
        from PIL import Image
        sys.path.insert(0, str(ENGINE / "tools"))
        from pictures import relief
        from port import depth_file
    except ImportError:
        return None
    bad, frame = [], np.zeros((40, 60, 4), int)
    frame[...] = (48, 48, 60, 255)
    thing = np.zeros((40, 60), bool)
    thing[10:30, 20:40] = True
    slope = np.tile(np.arange(60.0), (40, 1))
    D = relief.things([frame], [([~thing], [slope], 1, 90), ([thing], [slope], 120, 250)], rim=0)[0]
    if D[thing].min() != 120 or D[thing].max() != 250 or D[~thing].min() != 1 or D[~thing].max() != 90:
        bad.append("the thing is at %s .. %s, the wall at %s .. %s" % (D[thing].min(), D[thing].max(), D[~thing].min(), D[~thing].max()))
    if len(np.unique(D[20, 20:40])) != 20 or np.diff(D[20, 20:40]).max() > 8:
        bad.append("things(): a slope has steps")
    picture = np.asarray(relief.alone(frame, thing, {0x30303C: 95}))
    if not (picture[thing] == 95).all() or not (picture[~thing] == 225).all():
        bad.append("alone() has the wrong colours")
    # a cut-out: beside it the depth of its edge goes on
    cut = frame.copy()
    cut[~thing] = 0
    D = relief.things([cut], [([thing], [slope], 1, 255)], rim=0)[0]
    if D[20, 5] != D[20, 20] or D[20, 55] != D[20, 39]:
        bad.append("things(): beside the picture its edge does not go on")
    # seen from above: a post (2 wide) with a crown (6 wide), 12 high, its foot in row 30; all of it 3.0 near for the model
    h, rise = np.zeros((40, 40)), 3 / 16
    h[19:31, 19:21] = 3
    h[15:22, 17:23] = 3
    g = relief.ground(h, rise)
    if abs(g[30, 19] - rise) > 1e-9 or abs(g[27, 19] - 4 * rise) > 1e-9 or g[16, 20] > 15 * rise + 1e-9 or g[15, 20] < 2 or (g > h + 1e-9).any():
        bad.append("ground(): the post does not stand on its foot")
    if np.diff(g[::-1], axis=0).max() > 2 * rise + 1e-9 and g[21, 17] > 11 * rise:
        bad.append("ground(): the crown jumps")
    # a wall over a floor: its foot on the floor, going up by `rise`, not over `most`, the same to its sides
    walk = np.zeros((40, 40), bool)
    walk[25:] = True
    u = relief.upright(walk, ~walk, rise, 2.0)
    if u[walk].max() > 0.2 or abs(u[20, 20] - 5 * rise) > 0.01 or u.max() > 2 or u[5, 20] != 2 or np.abs(np.diff(u, axis=0)).max() > rise + 1e-9:
        bad.append("upright(): the wall does not stand on the floor")
    # a room of tiles: floor (1), wall (2), black opening (3), water (4); the model saw waves and a hole in the wall
    tiles = np.zeros((5, 16, 16, 4), int)
    tiles[1:, ..., 3] = 255
    tiles[1, ..., :3], tiles[2, ..., :3], tiles[4, ..., :3] = 120, 160, 200
    layer = np.ones((10, 10), int)
    layer[:4] = 2
    layer[3, 5] = 3
    layer[7:9, 1:4] = 4
    see = np.sin(np.arange(160) / 9)[None] * 0.7 + np.zeros((160, 160))
    see[:64] -= 1
    R = relief.room_heights(see, tiles, [layer], np.array([True, True, False, False, False]), np.array([0, 0, 0, 0, 1]), doors=[(5, 3)])
    floor, wall, door, water = R[75:105, 100:155], R[4:14, 10:60], R[50:56, 85:91], R[120:136, 24:56]
    if np.abs(floor).max() > 0.05 or wall.min() < 1.5 or door.max() > 0 or water.max() > -0.9:
        bad.append("room_heights(): floor %.2f, wall %.2f, opening %.2f, water %.2f" % (np.abs(floor).max(), wall.min(), door.max(), water.max()))
    if abs(R[63, 20] - R[65, 20]) > 0.6:
        bad.append("room_heights(): an edge of %.2f at the foot of the wall" % abs(R[63, 20] - R[65, 20]))
    # a rock painted over the floor: two of them one above the other and a wall behind them are three things, each with its foot where
    # it ends (2026-12-05, Anodyne: the upper rock floated). The wall has the same dark as a floor tile, and is none
    rnd = np.random.default_rng(3)
    tiles = np.zeros((5, 16, 16, 4), int)
    tiles[1:, ..., 3] = 255
    tiles[1, ..., :3] = rnd.integers(90, 200, (16, 16, 3))
    tiles[2, ..., :3] = rnd.integers(90, 200, (16, 16, 3))
    tiles[2, :5, :, :3] = (15, 20, 42)
    tiles[4] = tiles[1]
    tiles[4, :5, :, :3] = (15, 20, 42)
    tiles[3] = tiles[1]
    yy, xx = np.mgrid[0:16, 0:16]
    rock = (xx - 7.5) ** 2 / 49 + (yy - 7.5) ** 2 / 72 < 1
    tiles[3][rock, :3] = (70, 60, 50)
    flat, below = np.array([False, True, False, False, True]), np.zeros(5, int)
    P = relief.painted_floor(tiles, flat, below)
    if P[2].any() or P[3][rock].any() or (P[3] == 1).sum() < 0.7 * (~rock).sum():
        bad.append("painted_floor(): wall %d, rock %d, around it %d of %d" % ((P[2] > 0).sum(), P[3][rock].sum(), (P[3] == 1).sum(), (~rock).sum()))
    layer = np.ones((10, 10), int)
    layer[:3] = 2
    layer[3, 4] = layer[4, 4] = 3
    see = np.zeros((160, 160))
    see[48:80, 64:80][np.concatenate([rock, rock])] = 4
    see[:48] = 4
    R = relief.room_heights(see, tiles, [layer], flat, below, painted=P)
    at = R[:, 71]
    if at[76] > 1 or at[60] > 1.2 or at[66] < 1.8 or at[50] < 1.8 or at[45] > 1 or at[20] < 1.9 or np.abs(R[90:, 100:]).max() > 0.01:
        bad.append("room_heights(): rocks %s, wall %s" % (at[[78, 66, 62, 50]].round(1), at[[46, 20]].round(1)))
    # a wall that goes up the picture is not higher for being long (2026-12-05)
    layer = np.ones((10, 10), int)
    layer[1:9, 5] = 2
    see = np.zeros((160, 160))
    see[16:144, 80:96] = 6
    walls = relief.repeated(5, [(see, [layer])], flat)
    if walls.tolist() != [False, False, True, False, False]:
        bad.append("repeated(): %s" % walls.tolist())
    R = relief.room_heights(see, tiles, [layer], flat, below, painted=P, walls=walls)
    if not 2.5 < R[30:110, 86:90].min() <= R[:, 60:120].max() < 3.1:
        bad.append("room_heights(): a long wall is %.1f .. %.1f high" % (R[30:110, 86:90].min(), R[:, 60:120].max()))
    # leaves that hang over everything are at one height, whatever was there (2026-12-05)
    layer = np.zeros((10, 10), int)
    layer[:3] = 2
    R = relief.roof(np.tile(np.linspace(-3, 6, 160), (160, 1)), tiles, layer, 4)
    if np.abs(R[:46] - 4).max() > 0.01 or not np.allclose(R[52:], np.linspace(-3, 6, 160)):
        bad.append("roof(): %.1f .. %.1f" % (R[:46].min(), R[:46].max()))
    # a column of three tiles (its head is wider, so is its foot) is one thing, two rocks are not
    P3 = np.ones((4, 16, 16), int)
    P3[1, :, 4:12] = P3[1, 2:10, 1:15] = P3[2, :, 4:12] = P3[2, 6:14, 1:15] = 0
    for y in range(16):
        r = int((64 - (y - 7.5) ** 2) ** 0.5) if abs(y - 7.5) < 8 else 0
        P3[3, y, 8 - r:8 + r] = 0
    layer = np.array([[1, 3], [2, 3]])
    cut = relief.feet(np.kron(layer, np.ones((16, 16), int)), P3)
    if cut[:, :16].any() or not cut[15, 16:].all():
        bad.append("feet(): a column is cut, or two rocks are not")
    # the file of a game's depth maps: every value as it was, a black frame is none
    work = WORK / "depth_test"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    # the sheets to look at
    relief.rooms_sheet(work / "rooms.png", [("a", Image.new("RGB", (160, 160), (9, 200, 9)), see, np.full((160, 160), v)) for v in (0, -3, 3, 6)], across=2, size=160)
    s = np.asarray(Image.open(work / "rooms.png"))
    if [tuple(s[y, x]) for y, x in ((90, 80), (90, 400), (90, 902), (266, 400))] != [(9, 200, 9), (110, 110, 110), (0, 0, 90), (255, 190, 0)]:
        bad.append("rooms_sheet(): %s" % [tuple(s[y, x]) for y, x in ((90, 80), (90, 400), (90, 902), (266, 400))])
    relief.tiles_sheet(work / "tiles.png", tiles, range(len(tiles)), flat, below, P, walls)
    s = np.asarray(Image.open(work / "tiles.png"))
    if not (s[12:46] == (255, 0, 255)).all(-1).any() or (s[12:46, :34] == (255, 0, 255)).all(-1).any():
        bad.append("tiles_sheet(): the painted floor is not shown beside its tile")
    rows = np.random.default_rng(5).integers(0, 256, (16, 24))
    rows[8:] = 0
    Image.fromarray(rows.astype(np.uint8)).save(work / "a@8.png")
    depth_file(work / "a@8.png", work / "out/a.depth")
    data = (work / "out/a.depth").read_bytes()
    w, high, n, at0, at1, at2 = struct.unpack("<HHIIII", data[4:24])
    got = np.frombuffer(zlib.decompress(data[at0:at1], -15), np.uint8).reshape(high, w).astype(int)
    for y in range(high):
        for x in range(w):
            up = got[y - 1, x] if y else None
            left = got[y, x - 1] if x else up if y else 0
            up = left if up is None else up
            c = got[y - 1, x - 1] if x and y else up
            got[y, x] = (got[y, x] + (min(left, up) if c >= max(left, up) else max(left, up) if c <= min(left, up) else left + up - c)) & 255
    if data[:4] != b"DPTH" or (w, high, n) != (24, 8, 2) or at1 != at2 or (got != rows[:8]).any():
        bad.append("depth_file(): the values are not the picture's")
    return bad


def braces_test():
    """tools/braces.py: what it finds, what it writes, and the engine's own files"""
    sys.path.insert(0, str(ENGINE / "tools"))
    from braces import check, check_text, fix_text
    cases = [
        ("void f(void)\n{\n\tif (a) {\n\t\tb();\n\t} else\n\t\tc = 0;\n\t\td();\n}\n",  # the fault of 2026-12-03
         "void f(void)\n{\n\tif (a) {\n\t\tb();\n\t} else {\n\t\tc = 0;\n\t}\n\t\td();\n}\n", 1),
        ("if (a) /* why */\n\tb(\"}\", ';'); /* so */\nelse if (c)\n\tfor (;;)\n\t\tif (d)\n\t\t\te = (T){1, 2};\n\t\telse\n\t\t\tbreak;\nelse\n\tdo x(); while (y);\nz();\n",
         "if (a) { /* why */\n\tb(\"}\", ';'); /* so */\n} else if (c) {\n\tfor (;;)\n\t\tif (d) {\n\t\t\te = (T){1, 2};\n\t\t} else {\n\t\t\tbreak;\n\t\t}\n} else {\n\tdo x(); while (y);\n}\nz();\n", 5),
        ("if (a)b();c();\nif (x) y(); /* t */\n", "if (a) { b(); }c();\nif (x) { y(); } /* t */\n", 2),
        ("#define M(a) if (a) b()\nswitch (k) {\ncase 1:\n\tif (q)\n\t\treturn;\n}\n",
         "#define M(a) if (a) b()\nswitch (k) {\ncase 1:\n\tif (q) {\n\t\treturn;\n\t}\n}\n", 1),
    ]
    bad = []
    for k, (text, want, found) in enumerate(cases):
        n, got = len(check_text(text, "x")), fix_text(text)
        if n != found:
            bad.append("case %d: %d found, not %d" % (k, n, found))
        if got != want:
            bad.append("case %d: wrote %r" % (k, got))
        if check_text(got, "x") or fix_text(got) != got:
            bad.append("case %d: not finished after one time" % k)
    return bad + check()


def main():
    args = sys.argv[1:]
    on_3ds = "--3ds" in args
    global ASAN
    ASAN = "--no-asan" not in args
    wanted = [a for a in args if not a.startswith("--")]
    tests = sorted(p.stem for p in CASES.glob("T_*.as") if not wanted or p.stem in wanted)
    # build/translated (translated_survey / translated_check) must outlive the test build (AUD-009)
    marker = WORK / "translated" / "run_tests_keeps_this"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("translate() must not delete build/translated\n", encoding="utf-8")
    report = translate()
    kept = marker.exists()
    todos = [l.strip() for l in report.splitlines() if l.startswith("      ")]
    results = run_3ds(tests) if on_3ds else run_host(tests)
    failed = 0
    keys = [k for t in tests for k in ([t] if on_3ds else [t, t + " [collector stress]", t + " [incremental]", t + " [nursery]", t + " [nursery+marking]"])]
    for t in keys:
        expected = (CASES / (t.split(" ")[0] + ".expected")).read_text(encoding="utf-8").splitlines()
        out, err, code = results.get(t, ([], "no result", -1))
        bad = [i for i in range(max(len(out), len(expected)))
               if i >= len(out) or i >= len(expected) or out[i] != expected[i]]
        if not bad and code == 0:
            print("ok    %s (%d lines)" % (t, len(expected)))
            continue
        failed += 1
        print("FAIL  %s%s" % (t, "" if code == 0 else "  (exit code %d: crashed?)" % code))
        for i in bad[:12]:
            print("      line %d: expected %-30r got %r" % (i + 1, expected[i] if i < len(expected) else "(nothing)",
                                                          out[i] if i < len(out) else "(nothing)"))
        if err:
            print("      stderr: " + err.replace("\n", "\n              ")[:600])
    keys.append("keeps translated")
    if kept:
        print("ok    keeps translated (the test build leaves build/translated alone)")
    else:
        failed += 1
        print("FAIL  keeps translated (the test build deleted build/translated)")
    if not on_3ds:
        keys.append("braces")
        bad = braces_test()
        if bad:
            failed += 1
            print("FAIL  braces (AGENTS.md rule 11)\n      " + "\n      ".join(bad[:12]))
        else:
            print("ok    braces (every if and else of the engine's C code has them; tools/braces.py)")
    if not on_3ds and (not wanted or "roots" in args):
        keys.append("roots")
        problems = roots_check()
        if problems:
            failed += 1
            print("FAIL  roots (as2c --roots, tests/roots_case)")
            for p in problems:
                print("      " + p)
        else:
            print("ok    roots (as2c --roots keeps what is reached, lists computed class lookups)")
        problems = texts_check()
        if problems:
            failed += 1
            print("FAIL  texts (as2c --texts refuses a table that does less than it says)")
            for p in problems:
                print("      " + p)
        else:
            print("ok    texts (as2c --texts refuses a table that does less than it says)")
    if not on_3ds and (not wanted or "tools" in args):
        keys.append("tools")
        problems = tools_check()
        if problems:
            failed += 1
            print("FAIL  tools (exit codes of as2c --strict, translated_check.py, all_games.py --only)")
            for p in problems:
                print("      " + p)
        else:
            print("ok    tools (as2c --strict, translated_check.py and all_games.py --only report failure)")
    if not on_3ds and (not wanted or "depth" in args):
        problems = depth_test()
        if problems is None:
            print("skip  depth (no numpy)")
        else:
            keys.append("depth")
            if problems:
                failed += 1
                print("FAIL  depth (tools/pictures/relief.py, port.py depth_file)\n      " + "\n      ".join(problems))
            else:
                print("ok    depth (tools/pictures/relief.py, port.py depth_file: no steps, things with a range of their own, what stands grows out of the floor)")
    if not on_3ds and (not wanted or "override" in args):
        keys.append("override")
        problems = override_check()
        if problems:
            failed += 1
            print("FAIL  override (port.py's per-game C function overrides, tools/port_override.py)")
            for p in problems:
                print("      " + p)
        else:
            print("ok    override (port/ functions replace generated ones; every refused case is an error)")
    if not on_3ds and (not wanted or "pool" in args):
        keys.append("pool")
        problems = run_pool_checks()
        if problems:
            failed += 1
            print("FAIL  pool (runtime checks with the collector's pool: no sanitizer)")
            for p in problems:
                print("      " + p)
        else:
            print("ok    pool (runtime checks with the collector's pool and its lazy sweep)")
    if not on_3ds and (not wanted or "dspadpcm" in args):
        keys.append("dspadpcm")
        r = subprocess.run([sys.executable, str(ENGINE / "tools/dspadpcm/test_dspenc.py")], capture_output=True, text=True)
        if r.returncode != 0:
            failed += 1
            print("FAIL  dspadpcm (the .dsp sound encoder, tools/dspadpcm/test_dspenc.py)")
            print("      " + "\n      ".join(l for l in (r.stdout + r.stderr).splitlines() if "vswhere" not in l and "batch file" not in l)[-1500:])
        else:
            print("ok    dspadpcm (the .dsp sound encoder: quality and saved decoder states)")
    if not on_3ds:
        problems = gcc_check()
        if problems is None:
            print("skip  3ds compile (no devkitPro)")
        else:
            keys.append("3ds compile")
            if problems:
                failed += 1
                print("FAIL  3ds compile (devkitARM GCC refuses what MSVC took)")
                for p in problems[:20]:
                    print("      " + p)
            else:
                print("ok    3ds compile (the engine and the generated code through devkitARM GCC)")
    if todos:
        print("untranslated places in the test sources (AS2C_TODO):")
        print("  " + "\n  ".join(todos[:20]))
    print("%d of %d test runs passed%s" % (len(keys) - failed, len(keys),
          " ON THE 3DS (Azahar, its log checked for bad memory accesses)" if on_3ds else
          " (PC: %s + collector stress + incremental + nursery (+ marking))" % ("address sanitizer" if ASAN else "no sanitizer")))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
