#!/usr/bin/env python3
"""FlashPorter: a Flash game translated with its own Flixel (any version) to the 3DS. Run it in the flashporter folder,
for a game folder next to it (its ActionScript, assets and port.json):

  python tools/port.py --game ../<name>-3ds --mode translated gen      as2c -> translated/game/gen
  python tools/port.py --game ../<name>-3ds --mode translated check    gen + rules + assets + PC build + run -> translated/out/*.png
  python tools/port.py --game ../<name>-3ds --mode translated build    3DS build -> release/<name>-tr.3dsx
  python tools/port.py --game ../<name>-3ds --mode translated deploy   copy it to the Azahar emulator's SD card (sdmc/3ds/)
  python tools/port.py --game ../<name>-3ds --mode translated azahar   run it in Azahar, picture and runtime.log
  (also: doctor, assets, host, run, debug, rules, icon, all, override-accept)

Per-game C function overrides (tools/port_override.py): port/common/X.c, port/3ds/X.c, port/pc/X.c replace
single functions of the generated translated/game/gen/X.c in the 3DS build (common + 3ds) and the PC build
host / run / debug (common + pc). `check` builds the plain generated C (and only checks the overrides).

Everything is written under the game's translated/, build/translated/ and release/<name>-tr.3dsx. Unless
port.json says "flixel_mode": "translated", the program is <name>-tr.3dsx with its own SD folder, so it can
sit beside a hand port of the game (flixel-3ds: never changed from here; its control table, top-screen
window and approved pictures are read when port.json has none). `--mode translated` is the only mode.

Every setting comes from port.json in the game folder (see docs/PORTING_GUIDE.md, section 10).
Exit code 0 = success, 1 = something failed (read the message, fix it, run again).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # the game folder (see --game)
ENG = ROOT  # the engine's code (as3, flash, platform, vendor, tools): the game's own copy, or with --game the engine
# compiler messages may contain characters the console code page cannot print: never crash on output
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass
CFG_PATH = ROOT / "port.json"
CFG = json.loads(CFG_PATH.read_text(encoding="utf-8")) if CFG_PATH.exists() else {}
NAME = CFG.get("name", "game")
ROMFS = ROOT / "romfs"
BUILD = ROOT / "build"
OUT = ROOT / "out"
DATA_ROOT = CFG.get("data_root", "sdmc:/3ds/" + NAME)
TITLE = CFG.get("title", NAME)
TR = ROOT / "translated"  # translated mode: game/game.h, game/flash_game.c, game/gen, romfs, out
TCFG = CFG.get("translated", {})


def set_game(folder):
    """--game <folder>: build that game with THIS engine (translated mode). Nothing of the game's own
    engine copy is read or written: only its sources and port.json are read, and only translated/,
    build/translated/ and release/<name>-tr.3dsx are written."""
    global ROOT, CFG_PATH, CFG, NAME, ROMFS, BUILD, OUT, DATA_ROOT, TITLE, TR, TCFG
    ROOT = Path(folder).resolve()
    CFG_PATH = ROOT / "port.json"
    if not CFG_PATH.exists():
        fail("%s has no port.json" % ROOT)
    CFG = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    NAME = CFG.get("name", "game")
    ROMFS, BUILD, OUT = ROOT / "romfs", ROOT / "build", ROOT / "out"
    DATA_ROOT = CFG.get("data_root", "sdmc:/3ds/" + NAME)
    TITLE = CFG.get("title", NAME)
    TR = ROOT / "translated"
    TCFG = CFG.get("translated", {})


def set_translated():
    """every path of the build under translated/ (see the docstring)"""
    global NAME, ROMFS, BUILD, OUT, DATA_ROOT, TITLE
    ROMFS = TR / "romfs"
    BUILD = ROOT / "build" / "translated"
    OUT = TR / "out"
    # FlashPorter has only the translated mode: every game is <name>-tr.3dsx with its own SD folder.
    NAME = NAME + "-tr"
    DATA_ROOT = "sdmc:/3ds/" + NAME
    TITLE = TITLE + " (translated)"
DEFAULT_FONT_SIZES = [8, 10, 12, 16, 20, 24, 32, 40, 48, 50, 64]


def fail(msg):
    print("FAILED:", msg)
    sys.exit(1)


def run(cmd, **kw):
    text = " ".join(str(c) for c in cmd)
    print("+", text if len(text) < 300 else text[:300] + " ...")
    r = subprocess.run([str(c) for c in cmd], cwd=kw.pop("cwd", ROOT), **kw)
    if r.returncode != 0:
        fail("command returned %d: %s" % (r.returncode, " ".join(str(c) for c in cmd[:3])))
    return r


def sdk():
    return Path(os.environ.get("DEVKITPRO") or CFG.get("devkitpro", "C:/devkitPro"))


def exe(p):
    return Path(str(p) + (".exe" if os.name == "nt" else ""))


BASE_ONLY = False  # --base: no port/ overrides in any build


def apply_overrides(platform):
    """the game's port/common + port/<platform> function overrides (tools/port_override.py) merged into
    copies of the generated files under build/translated/port/<platform>. -> {generated path: merged path}"""
    from port_override import OverrideError, merge
    try:
        mapping, report = merge(TR / "game/gen", ROOT / "port", platform, BUILD / "port" / platform)
    except OverrideError as e:
        fail("port/ overrides (%s build):\n  %s" % (platform, str(e).replace("\n", "\n  ")))
    for line in report:
        print("OVERRIDE (%s) %s" % (platform, line))
    return mapping


def sources(platform, overrides=False):
    """the C files of one build, in a fixed order. overrides: the generated files with the game's port/
    function overrides of that platform (3DS: common + 3ds; PC: common + pc). The translator tests and
    `check` build the plain generated C."""
    files = sorted((ENG / "as3").glob("*.c")) + sorted((ENG / "flash").glob("*.c"))
    gen = sorted((TR / "game/gen").glob("*.c"))
    if overrides and not BASE_ONLY:
        mapping = apply_overrides("3ds" if platform == "3ds" else "pc")
        gen = [mapping.get(f.resolve(), f) for f in gen]
    files += sorted((TR / "game").glob("*.c")) + gen
    files += [ENG / "platform/flash/flash_port.c", ENG / "platform/common/script.c", ENG / "platform/common/pen.c", ENG / "platform/common/mapview.c", ENG / "platform/common/relief.c"]
    if platform == "host":
        files += [ENG / "platform/flash/host_main.c", ENG / "platform/host/media.c", ENG / "platform/host/gcroots.c",
                  ENG / "platform/host/sampler.c"]
    else:
        files += [ENG / "platform/flash/main_3ds.c", ENG / "platform/3ds/media.c", ENG / "platform/3ds/gpu.c",
                  ENG / "platform/3ds/asynclog.c", ENG / "platform/3ds/plays.c", ENG / "platform/common/playlog.c"]
    return files


# ---------------------------------------------------------------------------- doctor

def cmd_doctor(_a):
    ok = True

    def line(name, good, hint=""):
        nonlocal ok
        print("  [%s] %s%s" % ("ok" if good else "MISSING", name, "" if good or not hint else "  -> " + hint))
        ok = ok and good

    line("port.json", CFG_PATH.exists(), "copy it from another game and edit it")
    try:
        import PIL  # noqa: F401
        line("Python Pillow", True)
    except ImportError:
        line("Python Pillow", False, "pip install pillow")
    line("ffmpeg (sound conversion)", shutil.which("ffmpeg") is not None, "install ffmpeg and put it on PATH")
    line("devkitARM compiler", exe(sdk() / "devkitARM/bin/arm-none-eabi-gcc").exists(), "install devkitPro (3ds-dev)")
    line("citro2d", (sdk() / "libctru/include/citro2d.h").exists(), "dkp-pacman -S 3ds-dev")
    line("3dsxtool", exe(sdk() / "tools/bin/3dsxtool").exists(), "dkp-pacman -S 3ds-dev")
    line("PC compiler (MSVC or gcc)", host_compiler() is not None, "install Visual Studio Build Tools or gcc")
    sd = azahar_sdmc()
    line("Azahar SD folder %s" % sd, sd.exists(), "start Azahar once, or set azahar_sdmc in port.json")
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------------------- assets

ARGB_RLE = 0x80000000  # set in the width word: the pixels are run-length coded (rle_pixels)


def rle_pixels(px):
    """pixels (ints) -> tokens: 0x80000000|n then one pixel = n copies; n then n pixels = literals.
    Fear Less!'s 8.8 MB sprite sheets read from romfs at a level start took 4 s on Azahar; coded they
    are 5-10x smaller and decode as fast as a fill (flash/flash.c embed_read)."""
    out = []
    lit = []
    i, n = 0, len(px)
    while i < n:
        j = i + 1
        p = px[i]
        while j < n and px[j] == p:
            j += 1
        if j - i >= 3:
            if lit:
                out.append(len(lit))
                out.extend(lit)
                lit = []
            out.append(ARGB_RLE | (j - i))
            out.append(p)
        else:
            lit.extend(px[i:j])
        i = j
    if lit:
        out.append(len(lit))
        out.extend(lit)
    return out


# PALETTE images (translated games): a picture of 256 colours or fewer is kept as its colours and one
# byte a pixel, the form flash.h calls PACKED; the game loads it so and never makes its 32-bit pixels
# unless it writes into it. Snailiad: 167 of 168 pictures, 15.4 MB of 32-bit pixels -> 3.9 MB; Anodyne
# 27.2 -> 6.8 MB (2026-11-23). File: width | ARGB_PALETTE | ARGB_CHECKED, height, the number of colours,
# the colours (ARGB), the index bytes (flash/flash.c embed_read).
ARGB_PALETTE = 0x40000000
ARGB_CHECKED = 0x20000000  # written by a converter that tries the palette: older files are made again
# DEFLATE (translated games): what follows the header and the palette (the index bytes, or the run-length
# codes) is [u32 deflated bytes][u32 bytes][raw deflate]. Palette files of the 23 games 23.7 -> 1.4 MB,
# 32-bit ones 5.8 -> 1.2 MB: less to read from a real SD card at a level start (2026-11-23).
ARGB_DEFLATE = 0x10000000


def deflated(data):
    import zlib
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    z = c.compress(data) + c.flush()
    return struct.pack("<II", len(z), len(data)) + z


def convert_png(src: Path, dst: Path, rle: bool = False, palette: bool = False, deflate: bool = False):
    from PIL import Image
    img = Image.open(src).convert("RGBA")
    w, h = img.size
    raw = img.tobytes()
    px = [(raw[i + 3] << 24) | (raw[i] << 16) | (raw[i + 1] << 8) | raw[i + 2] for i in range(0, len(raw), 4)]
    colours = {}
    if palette:
        for p in px:
            if p not in colours:
                if len(colours) == 256:
                    colours = None
                    break
                colours[p] = len(colours)
    checked = ARGB_CHECKED if palette else 0
    pack = deflated if deflate else (lambda b: b)
    flag = ARGB_DEFLATE if deflate else 0
    if palette and colours is not None:
        pal = list(colours)
        data = (struct.pack("<III", w | ARGB_PALETTE | ARGB_CHECKED | flag, h, len(pal)) + struct.pack("<%dI" % len(pal), *pal) +
                pack(bytes(colours[p] for p in px)))
    elif rle:
        tokens = rle_pixels(px)
        data = struct.pack("<II", w | ARGB_RLE | checked | flag, h) + pack(struct.pack("<%dI" % len(tokens), *tokens))
    else:
        data = struct.pack("<II", w | checked | flag, h) + pack(struct.pack("<%dI" % len(px), *px))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)


def is_current_argb(path: Path, deflate: bool = True):
    """written by this converter (palette tried; deflated when asked: flash.c reads both): else made again"""
    try:
        with open(path, "rb") as f:
            head = f.read(4)
        if len(head) != 4:
            return False
        word = struct.unpack("<I", head)[0]
        return (word & ARGB_CHECKED) != 0 and (not deflate or (word & ARGB_DEFLATE) != 0)
    except OSError:
        return False


def convert_font(ttf: Path, name: str, size: int, out_dir: Path):
    """<name>_<size>.font: ascent, descent, line height, then 95 glyphs (ASCII 32..126) as 8-bit alpha"""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(ttf), size)
    ascent, descent = font.getmetrics()
    out = bytearray(struct.pack("<iii", ascent, descent, ascent + descent))
    for code in range(32, 127):
        ch = chr(code)
        advance = int(round(font.getlength(ch)))
        canvas_w, canvas_h = max(1, advance + size), ascent + descent + size
        img = Image.new("L", (canvas_w, canvas_h), 0)
        draw = ImageDraw.Draw(img)
        draw.fontmode = "1"  # pixel fonts: no smoothing
        draw.text((0, 0), ch, font=font, fill=255)
        bbox = img.getbbox()
        if bbox is None:
            out += struct.pack("<BBBbb", min(advance, 255), 0, 0, 0, 0)
            continue
        x0, y0, x1, y1 = bbox
        glyph = img.crop(bbox)
        out += struct.pack("<BBBbb", min(advance, 255), x1 - x0, y1 - y0, x0, y0 - ascent)
        out += glyph.tobytes()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}_{size}.font").write_bytes(bytes(out))


def convert_audio(src: Path, dst: Path):
    """MP3/WAV -> raw signed 16-bit little-endian mono 22050 Hz (what platform/3ds/media.c plays)"""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        print("  ffmpeg not found: %s skipped (the game will be silent)" % src.name)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(src), "-f", "s16le", "-acodec", "pcm_s16le",
                    "-ac", "1", "-ar", "22050", str(dst)], check=True)


# The 3DS DSP mixes everything at ~32728 Hz: a sound of that rate is played 1:1 (no resampling on the
# console); a higher rate would only be resampled down there. A source of a lower rate keeps its rate.
DSP_RATE = 32728


def dspenc_tool():
    """tools/dspadpcm (gc-dspadpcm-encode, MIT, + dspenc.c) built for this PC once, into build/tools"""
    srcs = [ENG / "tools/dspadpcm/grok.c", ENG / "tools/dspadpcm/dspenc.c"]
    exe = ENG / "build" / "tools" / ("dspenc.exe" if os.name == "nt" else "dspenc")
    if exe.exists() and all(exe.stat().st_mtime >= s.stat().st_mtime for s in srcs):
        return exe
    exe.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt" and vcvars() is not None:
        bat = exe.parent / "dspenc_build.bat"
        bat.write_text('@echo off\ncall "%s" >nul\ncl /nologo /O2 /std:c11 /D_CRT_SECURE_NO_WARNINGS %s /Fe"%s" /Fo"%s\\\\" >"%s" 2>&1\n'
                       % (vcvars(), " ".join('"%s"' % s for s in srcs), exe, exe.parent, exe.parent / "dspenc_build.log"),
                       encoding="utf-8")
        r = subprocess.run([str(bat)], cwd=exe.parent)
    else:
        cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        r = subprocess.run([cc, "-O2", "-std=gnu11", "-o", str(exe)] + [str(s) for s in srcs] + ["-lm"])
    if r.returncode != 0 or not exe.exists():
        sys.exit("dspenc (the ADPCM encoder, tools/dspadpcm) did not build: see %s" % (exe.parent / "dspenc_build.log"))
    return exe


def convert_audio_dsp(src: Path, dst: Path):
    """MP3/WAV -> .dsp: DSP-ADPCM (tools/dspadpcm/dspenc.c: the format) at the best the console plays:
    the DSP's own rate (DSP_RATE) or the source's if lower, resampled with soxr at 28 bits; stereo when the
    source is stereo and its two channels differ (each channel is a DSP voice). platform/3ds/media.c plays
    it on the DSP. (convert_audio: the raw .pcm of the translator tests.)"""
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        print("  ffmpeg / ffprobe not found: %s skipped (the game will be silent)" % src.name)
        return
    probe = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=sample_rate,channels:format=duration", "-of", "default=nw=1", str(src)],
                           capture_output=True, text=True).stdout
    info = dict(line.split("=", 1) for line in probe.split() if "=" in line)
    try:
        rate = min(DSP_RATE, int(info.get("sample_rate", DSP_RATE)))
        channels = 2 if int(info.get("channels", 1)) >= 2 else 1
    except ValueError:
        rate, channels = DSP_RATE, 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    raw = dst.with_name(dst.name + ".raw")
    subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(src), "-af", "aresample=resampler=soxr:precision=28",
                    "-f", "s16le", "-acodec", "pcm_s16le", "-ac", str(channels), "-ar", str(rate), str(raw)], check=True)
    if channels == 2:
        import array
        a = array.array("h")
        a.frombytes(raw.read_bytes())
        if a[0::2] == a[1::2]:  # a stereo file with the same sound on both sides: one voice is enough
            channels = 1
            raw.write_bytes(a[0::2].tobytes())
    try:
        subprocess.run([str(dspenc_tool()), str(raw), str(channels), str(rate), str(dst)], check=True)
    finally:
        raw.unlink(missing_ok=True)


def newer(src: Path, dst: Path):
    return (not dst.exists()) or dst.stat().st_mtime < src.stat().st_mtime


def cmd_assets(_a):
    return assets_translated()


# ---------------------------------------------------------------------------- translated mode

def tr_sources():
    """the game's ActionScript (port.json "translated": {"src"}; default original_swf/scripts, the
    decompiled SWF, else asset_root) and its own Flixel folder ("flixel"; default: the folder of FlxG.as)"""
    src = TCFG.get("src")
    if src is None:
        src = "original_swf/scripts" if (ROOT / "original_swf/scripts").exists() else CFG.get("asset_root", "original/src")
    src = ROOT / src
    if not src.exists():
        fail("translated sources %s do not exist (port.json \"translated\": {\"src\": ...})" % src)
    flixel = TCFG.get("flixel")
    if flixel is None:
        found = sorted(src.rglob("FlxG.as"), key=lambda f: len(f.parts))
        # no Flixel of its own: written against the standard Flixel 2.55 (tools/flixel_src/README.md)
        flixel = found[0].parent if found else ENG / "tools/flixel_src/2.55/org/flixel"
    else:
        flixel = ROOT / flixel
    return src, flixel


def package_base(folder):
    """as tools/as2c/as2c.py package_base: the folder the package names start from (org/flixel -> above org)"""
    import re
    for f in sorted(folder.glob("*.as")):
        m = re.search(r"^\s*package\s+([\w.]+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            base = folder
            for _ in m.group(1).split("."):
                base = base.parent
            return base
    return folder


def swf_roots(src):
    """the classes the Flash compiler starts linking from: the [SWF] class and its [Frame] factoryClass"""
    import re
    roots = []
    for f in sorted(src.rglob("*.as")):
        text = f.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\[SWF\s*\(([^)]*)\)\]", text)
        if not m:
            continue
        roots.append(re.search(r"class\s+(\w+)", text[m.end():]).group(1))
        fr = re.search(r'\[Frame\s*\(\s*factoryClass\s*=\s*"([\w.]+)"', text)
        if fr:
            roots.append(fr.group(1).split(".")[-1])
    return roots


def swf_document(src):
    """(document class, width, height, colour, frame rate) from [SWF(...)] and its [Frame(factoryClass)]"""
    import re
    for f in sorted(src.rglob("*.as")):
        text = f.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"\[SWF\s*\(([^)]*)\)\]", text)
        if not m:
            continue
        args = dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"', m.group(1)))
        cls = re.search(r"class\s+(\w+)", text[m.end():]).group(1)
        fr = re.search(r'\[Frame\s*\(\s*factoryClass\s*=\s*"([\w.]+)"', text)
        doc = fr.group(1).split(".")[-1] if fr else cls
        color = args.get("backgroundColor", "#FFFFFF").replace("#", "").replace("0x", "")
        return doc, int(float(args.get("width", 550))), int(float(args.get("height", 400))), int(color, 16), float(args.get("frameRate", 24))
    return None


TR_GAME_H = """/* written by tools/port.py: a game translated with its own Flixel */
#ifndef GAME_H
#define GAME_H
#include "as3/as3rt.h"
#include "flash/flash.h"
#include "flash/text.h"
#include "flash/filters.h"
#include "flash/sound_backend.h"
#include "gen/gen.h"
#endif
"""

# translated/game/gen/PortHooks.c: the default per-game hooks (platform/flash/port_hooks.h); a game replaces
# them in port/ (port_override.py) like any generated function
PORT_HOOKS_C = """/* PortHooks.c (written by tools/port.py: the default per-game hooks, platform/flash/port_hooks.h;
   a game replaces them in port/common, port/3ds or port/pc) */
#include "../game.h"
#include "platform/flash/port_hooks.h"

bool PortHooks_drawBottom(BitmapData *dst)
{
	(void)dst;
	return false; /* the lower screen shows the stage */
}

bool PortHooks_layer(void *object, float *depth)
{
	(void)object, (void)depth;
	return true; /* (asked only when the game's port/ has its own: port_hooks.h) */
}
"""

BUTTON_NAMES = ["A", "B", "X", "Y", "L", "R", "ZL", "ZR", "UP", "DOWN", "LEFT", "RIGHT", "SELECT", "START", "TOUCH"]


def flash_game_c(title, doc, w, h, color, fps, keys, focus=None, touch=None, screens=None):
    """translated/game/flash_game.c: Flash_game (platform/flash/flash_port.h)"""
    lines = ["/* written by tools/port.py --mode translated from the [SWF] metadata and port.json: do not edit */",
             '#include "platform/flash/flash_port.h"', ""]
    key_ref = "NULL"
    if keys:
        rows = []
        def cstr(s):
            return "NULL" if s is None else '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')
        for row in keys:
            button, code = row[0], row[1]
            state, label = (list(row[2:]) + [None, None])[:2]
            if button.upper() not in BUTTON_NAMES:
                fail("port.json translated.keys: unknown button %s (%s)" % (button, " ".join(BUTTON_NAMES)))
            rows.append("\n\t{PORT_BTN_%s, %d, %s, %s}" % (button.upper(), int(code), cstr(state), cstr(label)))
        lines.append("static const FlashKey keys[] = {%s,\n\t{0, 0, NULL, NULL}};" % ",".join(rows))
        key_ref = "keys"
    focus_c = "{NULL, NULL, 0}"
    if focus:
        focus_c = '{"%s", "%s", %d}' % (focus["state"], focus["object"], int(focus.get("dy", 0)))
    touch = touch or {}
    for k in touch:
        if k not in ("click_on_release", "cursor"):
            fail("port.json translated.touch: unknown setting %s (click_on_release, cursor)" % k)
    release = touch.get("click_on_release") or []
    if isinstance(release, str) or not all(isinstance(s, str) for s in release):
        fail('port.json translated.touch.click_on_release: a list of FlxState class names, or ["*"]')
    if release:
        lines.append("static const char *const clickOnRelease[] = {%s, NULL};" % ", ".join('"%s"' % s for s in release))
    if screens not in (None, "tall"):
        fail('port.json translated.screens: "tall" (a portrait stage over both screens) or nothing')
    if screens == "tall" and not (w <= 400 and 240 < h <= 480):
        fail('port.json translated.screens "tall": the stage is %dx%d; it must fit 400x480 and be higher than 240' % (w, h))
    lines.append('const FlashGame Flash_game = {"%s", "%s", %d, %d, 0x%06X, %r, %s, %s, %s, %s%s};' % (
        title.replace('"', "'"), doc, w, h, color, float(fps), key_ref, focus_c, "clickOnRelease" if release else "NULL",
        "false" if touch.get("cursor", True) else "true", ", true" if screens == "tall" else ""))
    return "\n".join(lines) + "\n"


# Flixel key names (FlxKeyboard) -> Flash key codes (flash.ui.Keyboard)
FLIXEL_KEY_CODES = dict(
    {chr(c): c for c in range(65, 91)},
    **{n: 48 + i for i, n in enumerate("ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE".split())},
    **{"F%d" % i: 111 + i for i in range(1, 13)},
    ESCAPE=27, MINUS=189, PLUS=187, DELETE=46, BACKSPACE=8, LBRACKET=219, RBRACKET=221, BACKSLASH=220,
    CAPSLOCK=20, SEMICOLON=186, QUOTE=222, ENTER=13, SHIFT=16, COMMA=188, PERIOD=190, SLASH=191,
    CONTROL=17, ALT=18, SPACE=32, UP=38, DOWN=40, LEFT=37, RIGHT=39, TAB=9, HOME=36, END=35,
    PAGEUP=33, PAGEDOWN=34, INSERT=45, NUMPADZERO=96)
FLASH_KEY_MOUSE = 0x10000  # platform/flash/flash_port.h: the button is the mouse button


def native_keys():
    """the controls of the game's native port (game/port.c: static const PortKey keys[]), as Flash key
    codes, so both ports of a game are played with the same buttons and one test script means the same
    in both. "MOUSE" -> the mouse button at the pointer; "BUTTON:<label>" -> the mouse button on the
    middle of the Flixel button with that label; a line for one FlxState (&X_class) only counts while
    FlxG.state is an X (platform/flash/flash_port.c). Rows: (button, code, state class or None, label
    or None). None when there is no native control table."""
    import re
    f = ROOT / "game/port.c"
    if not f.exists():
        return None
    text = f.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"PortKey\s+\w+\s*\[\s*\]\s*=\s*\{(.*?)\n\};", text, re.S)
    if m is None:
        return None
    body = re.sub(r"/\*.*?\*/|//[^\n]*", "", m.group(1), flags=re.S)
    lines = []
    for bm in re.finditer(r'\{\s*([A-Z0-9_|\s]+?)\s*,\s*"([^"]*)"\s*(?:,\s*&?\s*(\w+))?\s*\}', body):
        buttons = [b.strip()[len("PORT_BTN_"):] for b in bm.group(1).split("|") if b.strip().startswith("PORT_BTN_")]
        buttons = [b for b in buttons if b in BUTTON_NAMES]
        key, state = bm.group(2), bm.group(3)
        if state is not None and state.endswith("_class"):
            state = state[:-len("_class")]
        label = None
        if key.startswith("BUTTON:"):
            key, label = "MOUSE", key[len("BUTTON:"):]
        code = FLASH_KEY_MOUSE if key == "MOUSE" else FLIXEL_KEY_CODES.get(key.upper())
        if code is None:
            print("translated keys: %s line %r: unknown key, left out" % (f.name, key))
            continue
        lines.append((buttons, code, state, label))
    keys = []
    for buttons, code, state, label in lines:
        for b in buttons:
            if (b, code, state, label) not in keys:
                keys.append((b, code, state, label))
    return keys or None


def native_focus():
    """the top-screen window of the game's native port (game/port.c `static void focus`: a 1:1 400x240
    window of a stage larger than the top screen that keeps one object in view), as
    {"state", "object", "dy"}: the object is the field `object` of FlxG.state while it is a `state`.
    Recognised: `((PlayState *)FlxG.state)->player` ... `*y = ... + N`. None when there is none.
    A port.json "translated": {"focus": {...}} replaces it."""
    import re
    f = ROOT / "game/port.c"
    if not f.exists():
        return None
    text = f.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"static void focus\s*\([^)]*\)\s*\{(.*?)\n\}", text, re.S)
    if m is None:
        return None
    body = re.sub(r"/\*.*?\*/|//[^\n]*", "", m.group(1), flags=re.S)
    om = re.search(r"\(\s*\(\s*(\w+)\s*\*\s*\)\s*FlxG\.state\s*\)\s*->\s*(\w+)", body)
    if om is None:
        return None
    dm = re.search(r"\*y\s*=[^;]*height\s*/\s*2\s*([+-]\s*\d+)", body)
    return {"state": om.group(1), "object": om.group(2), "dy": int(dm.group(1).replace(" ", "")) if dm else 0}


def write_if_changed(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def cmd_gen(_a):
    """translated mode: the game and its own Flixel -> translated/game/gen (as2c)"""
    src, flixel = tr_sources()
    gen = TR / "game/gen"
    gen.mkdir(parents=True, exist_ok=True)
    tmp = BUILD / "gen_new"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    cmd = [sys.executable, ENG / "tools/as2c/as2c.py", "--src", src, "--flixel", flixel, "--out", tmp, "--strict"]
    if TCFG.get("skip"):
        cmd += ["--skip", *TCFG["skip"]]
    if TCFG.get("trace"):
        # C functions that log each top-level statement (Port_note: runtime.log), for a slow or hanging line
        cmd += ["--trace", *TCFG["trace"]]
    roots = swf_roots(src)
    if TCFG.get("document"):
        roots.append(TCFG["document"]["class"])
    if roots:
        # port.json "translated": {"keep": [class names]}: classes the original SWF had that the code
        # reaches only by a name made at run time (gen_report.txt lists such lookups)
        cmd += ["--roots", *roots, *TCFG.get("keep", [])]
    run(cmd)
    # the document before anything is put in place: a missing [SWF] failed AFTER the new C was copied
    # into game/gen, which then did not go with the old flash_game.c (audit F3DS-03, 2026-11-26)
    doc = swf_document(src)
    if TCFG.get("document"):
        d = TCFG["document"]
        doc = (d["class"], int(d["width"]), int(d["height"]), int(str(d.get("color", "000000")), 16), float(d.get("frameRate", 30)))
    if doc is None:
        shutil.rmtree(tmp, ignore_errors=True)
        fail("no [SWF] metadata in %s: set port.json \"translated\": {\"document\": {\"class\", \"width\", \"height\", \"color\", \"frameRate\"}}" % src)
    if (tmp / "PortHooks.c").exists():
        shutil.rmtree(tmp, ignore_errors=True)
        fail("the game has a class PortHooks: its C file would be the per-game hooks file (platform/flash/port_hooks.h)")
    (tmp / "PortHooks.c").write_text(PORT_HOOKS_C, encoding="utf-8", newline="\n")
    # only files whose text changed get a new time: the build compiles only those again
    new = {f.name for f in tmp.iterdir()}
    for f in gen.iterdir():
        if f.name not in new:
            f.unlink()
    for f in tmp.iterdir():
        dst = gen / f.name
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            shutil.copy2(f, dst)
            os.utime(dst, None)
    shutil.rmtree(tmp, ignore_errors=True)
    write_if_changed(TR / "game/game.h", TR_GAME_H)
    # the controls: port.json "translated": {"keys"}, else the native port's (game/port.c), else
    # Flash_keyMap's default
    keys = TCFG.get("keys") or native_keys()
    if keys and not any(str(k[0]).upper() == "START" for k in keys):
        # START does nothing in this game's map: it is Space and Enter, what a Flash game's title asks for
        # ("Press Space Bar To Start"). The Blocks Cometh had Space only on SELECT: a player pressing START
        # or A on the title screen never got into the game (2026-11-21).
        keys = list(keys) + [("START", 32, None, None), ("START", 13, None, None)]
    # the top-screen window: port.json "translated": {"focus"}, else the native port's (game/port.c)
    focus = TCFG.get("focus") or native_focus()
    write_if_changed(TR / "game/flash_game.c", flash_game_c(TITLE, *doc, keys, focus, TCFG.get("touch"), TCFG.get("screens")))
    report = gen / "gen_report.txt"
    todo = sum(f.read_text(encoding="utf-8", errors="replace").count("AS2C_TODO(\"") for f in gen.glob("*.c"))
    print("gen: %d files, document %s %dx%d, %d AS2C_TODO%s" % (len(new), doc[0], doc[1], doc[2], todo,
          "" if not report.exists() else " (see %s)" % report.relative_to(ROOT)))


def assets_translated():
    """translated mode: every picture, sound and data file under the sources and the Flixel folder,
    at its path relative to the sources (as [Embed(source=...)] names it); fonts (Flixel's nokiafc22 as
    "system" and every .ttf of the game) -> translated/romfs"""
    src, flixel = tr_sources()
    counts = {"images": 0, "sounds": 0, "text": 0}
    sound_jobs = []  # (source, romfs name): encoded together at the end, in parallel
    made_files = set()  # romfs files made from a source file this run (MANIFEST: the last run's)
    for root in (src, flixel):
        for f in sorted(root.rglob("*")):
            if not f.is_file() or f.suffix.lower() == ".as" or ".git" in f.parts:
                continue
            rel = f.relative_to(src) if src in f.parents else f.relative_to(package_base(root))
            suffix = f.suffix.lower()
            if suffix in (".png", ".jpg", ".jpeg", ".gif"):
                dst = ROMFS / (str(rel) + ".argb")
                made_files.add(dst)
                if newer(f, dst) or not is_current_argb(dst):
                    convert_png(f, dst, rle=True, palette=True, deflate=True)
                counts["images"] += 1
            elif suffix in (".mp3", ".wav"):
                sound_jobs.append((f, str(rel)))
                counts["sounds"] += 1
            else:
                dst = ROMFS / rel
                made_files.add(dst)
                if newer(f, dst):
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dst)
                counts["text"] += 1
    # files above the sources: as2c names them "_up/..." (one "_up" per ".."; emit.py embed_path). The
    # generated code lists every one it embeds.
    import re as _re
    ups = set()
    for c in sorted((TR / "game" / "gen").glob("*.c")):
        ups.update(_re.findall(r'"((?:_up/)+[^"]+)"', c.read_text(encoding="utf-8", errors="replace")))
    for name in sorted(ups):
        parts = name.split("/")
        k = 0
        while k < len(parts) and parts[k] == "_up":
            parts[k] = ".."
            k += 1
        f = Path(os.path.normpath(src / "/".join(parts)))
        if not f.is_file():
            print("  embedded file not found: %s (%s)" % (name, f))
            continue
        suffix = f.suffix.lower()
        if suffix in (".png", ".jpg", ".jpeg", ".gif"):
            dst = ROMFS / (name + ".argb")
            made_files.add(dst)
            if newer(f, dst) or not is_current_argb(dst):
                convert_png(f, dst, rle=True, palette=True, deflate=True)
            counts["images"] += 1
        elif suffix in (".mp3", ".wav"):
            sound_jobs.append((f, name))
            counts["sounds"] += 1
        else:
            dst = ROMFS / name
            made_files.add(dst)
            if newer(f, dst):
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
            counts["text"] += 1
    # sounds: DSP-ADPCM .dsp files (convert_audio_dsp); the old PCM file of the same sound goes
    todo = []
    for f, name in sound_jobs:
        dst = ROMFS / (name + ".dsp")
        made_files.add(dst)
        if newer(f, dst) or newer(ENG / "tools/dspadpcm/dspenc.c", dst):
            todo.append((f, dst))
    if todo:
        # without the converter the sounds are not made: a failure, not "N sounds encoded" with the old
        # PCM files deleted (audit EKT-04, 2026-11-25)
        if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
            fail("ffmpeg / ffprobe not found: %d sounds cannot be converted (install ffmpeg; the old sound "
                 "files are left as they are)" % len(todo))
        dspenc_tool()  # built once, before the parallel jobs
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=int(os.environ.get("PORT_JOBS") or os.cpu_count() or 4)) as pool:
            list(pool.map(lambda job: convert_audio_dsp(*job), todo))
        bad = [str(d.relative_to(ROMFS)) for s_, d in todo if not d.exists() or newer(s_, d)]
        if bad:
            fail("sounds not converted: %s" % ", ".join(bad[:10]))
        print("  %d sounds encoded (DSP-ADPCM)" % len(todo))
    # the old PCM file of a sound goes only once its .dsp is there
    for f, name in sound_jobs:
        if (ROMFS / (name + ".dsp")).exists():
            (ROMFS / (name + ".pcm")).unlink(missing_ok=True)
    songs = module_songs(src, made_files)
    # a source file that is gone leaves no file in romfs: what the last run made from a source and this
    # run did not is removed (audit EKT-05, 2026-11-25). Only files of the manifest: fonts and the
    # license are made otherwise.
    manifest = ROMFS / ".sources_manifest"
    now = sorted(str(p.relative_to(ROMFS)).replace("\\", "/") for p in made_files)
    if manifest.exists():
        for old in set(manifest.read_text(encoding="utf-8").splitlines()) - set(now):
            gone = ROMFS / old
            if old and gone.is_file():
                gone.unlink()
                print("  removed %s (its source is gone)" % old)
    ROMFS.mkdir(parents=True, exist_ok=True)
    manifest.write_text("\n".join(now) + "\n", encoding="utf-8")
    sizes = sorted(set(DEFAULT_FONT_SIZES + list(CFG.get("font_sizes", []))))
    made = set()
    # Flixel's font: the copy in tools/flixel_src
    for ttf in [ENG / "tools/flixel_src/2.55/org/flixel/data/nokiafc22.ttf"] + sorted(src.rglob("*.ttf")):
        stem = "system" if ttf.name == "nokiafc22.ttf" else ttf.stem
        names = [stem]
        # flash/text.c looks a font up by the fontName the game uses. A decompiled SWF's fonts are files
        # named "134_Fonts_normalFont_Snailplanes.ttf": the name inside the font ("Snailplanes") is the one
        # the game asks for. Without it Snailiad drew no text at all (menu, story; 2026-11-21).
        try:
            from PIL import ImageFont
            family = ImageFont.truetype(str(ttf), 10).getname()[0]
            if family and family not in names and family not in made and family != "system":
                names.append(family)
        except Exception:
            pass
        for name in names:
            made.add(name)
            for size in sizes:
                if newer(ttf, ROMFS / "fonts" / f"{name}_{size}.font"):
                    try:
                        convert_font(ttf, name, size, ROMFS / "fonts")
                    except Exception as e:  # a font file PIL cannot read
                        print("  font %s: %s" % (ttf.name, e))
                        break
    for lic in ("LICENSE", "LICENSE.txt", "original/license.txt"):
        if (ROOT / lic).exists():
            shutil.copy2(ROOT / lic, ROMFS / "LICENSE.txt")
            break
    make_songs(songs)
    sounds_index()
    print("assets: %(images)d images, %(sounds)d sounds, %(text)d other files -> translated/romfs/" % counts)


MODULE_MARK = re.compile(rb"M\.K\.|M!K!|FLT[48]|[2468]CHN|[1-3][0-9]C[HN]|CD81|OKTA")  # at byte 1080 of a ProTracker module


def module_songs(src, made_files):
    """The songs of a game that computes them from sound modules (tools/as2c/players.py: gen/players.txt names its
    player): romfs/_made/music/<CRC-32 of the module>.dsp, which SoundBackend_prepared plays.
    -> [(class, method, module file, .dsp)]: those not made yet"""
    import zlib
    players = TR / "game/gen/players.txt"
    if not players.exists():
        return []
    todo = []
    for line in players.read_text(encoding="utf-8").splitlines():
        cls, method, source = line.split(" ", 2)
        for f in sorted(src.rglob("*")):
            if not f.is_file() or f.suffix.lower() in (".as", ".png", ".jpg", ".jpeg", ".gif", ".mp3", ".wav") or f.stat().st_size < 1084:
                continue
            with open(f, "rb") as fh:
                head = fh.read(1084)
            if MODULE_MARK.fullmatch(head[1080:]) is None:
                continue
            dst = ROMFS / "_made/music" / ("%08x.dsp" % zlib.crc32(f.read_bytes()))
            made_files.add(dst)
            if newer(f, dst) or newer(src / source, dst) or newer(ENG / "tools/dspadpcm/dspenc.c", dst):
                todo.append((cls, method, f, dst))
    return todo


def sounds_index():
    """romfs/_made/sounds.idx: the header and the coefficients (32 + 2 x 32 bytes) and the name of every .dsp, so that a
    game that makes all its sounds at the start opens none of them (platform/3ds/media.c index_find)"""
    dst = ROMFS / "_made/sounds.idx"
    got = b""
    files = sorted(ROMFS.rglob("*.dsp"))
    for f in files:
        with open(f, "rb") as fh:
            head = fh.read(96)
        got += head.ljust(96, b"\0") + str(f.relative_to(ROMFS)).replace("\\", "/")[:-4].encode("utf-8") + b"\0"
    if not files:
        dst.unlink(missing_ok=True)
        return
    got = b"DSPX" + len(files).to_bytes(4, "little") + got
    if not dst.exists() or dst.read_bytes() != got:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(got)


def make_songs(todo):
    """module_songs' missing ones, computed by the game's own player in the PC program (host_main.c --songs). Without
    a PC compiler the game computes them itself, as slowly as the console does"""
    if not todo:
        return
    if host_compiler() is None or shutil.which("ffmpeg") is None:
        print("  %d songs are not made ready (no PC compiler or no ffmpeg): the game computes them on the console" % len(todo))
        return
    print("  %d songs to compute with the game's own player, in the PC program" % len(todo))
    cmd_host(None, False)
    work = BUILD / "songs"
    work.mkdir(parents=True, exist_ok=True)
    jobs = [(cls, method, f, dst, work / (dst.stem + ".wav")) for cls, method, f, dst in todo]
    for j in jobs:
        j[4].unlink(missing_ok=True)
    names = work / "songs.txt"
    names.write_text("".join("%s\t%s\t%s\t%s\n" % (cls, method, f, wav) for cls, method, f, _d, wav in jobs), encoding="utf-8")
    r = subprocess.run([str(host_exe()), "--assets", str(ROMFS), "--out", str(work), "--songs", str(names)], capture_output=True, text=True,
                       errors="replace")
    for _c, _m, f, dst, wav in jobs:
        if wav.exists():
            convert_audio_dsp(wav, dst)
            wav.unlink()
        else:
            print("  no song from %s: the game computes it on the console. %s" % (f.name, (r.stderr or "").strip()[-300:]))


# ---------------------------------------------------------------------------- host build

def vcvars():
    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if not vswhere.exists():
        return None
    out = subprocess.run([str(vswhere), "-all", "-products", "*", "-property", "installationPath"],
                         capture_output=True, text=True).stdout.split("\n")
    for line in out:
        p = Path(line.strip()) / "VC/Auxiliary/Build/vcvars64.bat"
        if line.strip() and p.is_file():
            return p
    return None


def host_compiler():
    if os.name == "nt" and vcvars() is not None:
        return "msvc"
    for cc in ("gcc", "clang", "cc"):
        if shutil.which(cc):
            return cc
    return None


def default_script(a):
    """--script, else tests/play_translated.txt or tests/play.txt when it exists"""
    if a.script:
        return a.script
    names = ["tests/play_translated.txt", "tests/play.txt"]
    return next((n for n in names if (ROOT / n).exists()), None)


def obj_name(f):
    """the object file's name for source f: its path in the game folder, or in the engine (--game)"""
    f = Path(f)
    try:
        return "_".join(f.relative_to(ROOT).with_suffix("").parts)
    except ValueError:
        return "_".join(f.relative_to(ENG).with_suffix("").parts)


def include_roots():
    """include folders after vendor/: translated/ first (platform/flash includes "game/game.h")"""
    return [TR, ENG]


def has_overrides():
    return not BASE_ONLY and any((ROOT / "port").glob("*/*.c"))


def host_exe(overrides=False):
    """the PC program: of the plain generated C (check), or with the game's port/ overrides (host, run, debug)"""
    tag = "_host_port" if overrides and has_overrides() else "_host"
    return BUILD / (NAME + tag + (".exe" if os.name == "nt" else ""))


def show_msvc(text):
    """cl prints every file name: only warnings and errors"""
    shown = [l for l in text.splitlines() if (" error " in l or " warning " in l or "LNK" in l or "fatal" in l or ": error" in l)]
    print("\n".join(shown[:80]))


_msvc_env = None


def msvc_env():
    """the environment vcvars64.bat makes (asked once)"""
    global _msvc_env
    if _msvc_env is None:
        out = subprocess.run('cmd /d /c call "%s" >nul && set' % vcvars(), capture_output=True, text=True, errors="replace").stdout
        _msvc_env = dict(l.split("=", 1) for l in out.splitlines() if "=" in l[1:])
        _msvc_env = {k.upper() if k.upper() == "PATH" else k: v for k, v in _msvc_env.items()}
        if "PATH" not in _msvc_env:
            fail("no environment from %s" % vcvars())
    return _msvc_env


def compile_changed(pairs, command, how, book, env=None):
    """compiles the [(source, object)] whose source, headers or way of compiling (`how`: compiler and flags) are not the ones the
    object was made from, as many at a time as there are processors. -> (what the compiler said, [sources that failed])
    By their CONTENT, kept in the file `book`: file times let an old object pass for a new one when an older file was copied
    over the engine's (2026-12-04). Any header: everything again."""
    from concurrent.futures import ThreadPoolExecutor
    h = hashlib.sha1(how.encode())
    # every folder on the include path, and included .inc files: vendor/ was missing, a changed vendor
    # header left the old objects in the .3dsx (audit DER-01, 2026-11-25)
    headers = {f for d in ("as3", "flash", "platform", "vendor") for ext in ("*.h", "*.inc") for f in (ENG / d).rglob(ext)}
    headers |= {f for ext in ("*.h", "*.inc") for f in (TR / "game").rglob(ext)}
    for f in sorted(headers):
        h.update(str(f).encode() + b"\0" + hashlib.sha1(f.read_bytes()).digest())
    common = h.hexdigest()
    try:
        made = json.loads(book.read_text())
    except (OSError, ValueError):
        made = {}
    keys = {o.name: hashlib.sha1((common + str(f)).encode() + f.read_bytes()).hexdigest() for f, o in pairs}
    todo = [(f, o) for f, o in pairs if not o.exists() or made.get(o.name) != keys[o.name]]
    for _f, o in todo: # stopped in the middle: these are not made
        made.pop(o.name, None)
    book.write_text(json.dumps(made))

    def one(job):
        return subprocess.run(command(*job), cwd=ROOT, env=env, capture_output=True, text=True, errors="replace")

    said, bad = [], []
    with ThreadPoolExecutor(max_workers=int(os.environ.get("PORT_JOBS") or os.cpu_count() or 4)) as pool:
        for (f, o), r in zip(todo, pool.map(one, todo)):
            said.append((r.stdout or "") + (r.stderr or ""))
            if r.returncode == 0:
                made[o.name] = keys[o.name]
            else:
                bad.append(f)
    book.write_text(json.dumps(made))
    print("compiled %d of %d files" % (len(todo), len(pairs)))
    return "\n".join(s for s in said if s.strip()), bad


def cmd_host(_a, overrides=True):
    cc = host_compiler()
    if cc is None:
        fail("no PC compiler found (Visual Studio Build Tools or gcc)")
    files = sources("host", overrides)
    obj_dir = BUILD / "host"
    obj_dir.mkdir(parents=True, exist_ok=True)
    out = host_exe(overrides)
    vendor = ENG / "vendor"
    if cc == "msvc":
        flags = ["/nologo", "/std:c11", "/O2", "/Z7", "/W1", "/wd4244", "/wd4267", "/wd4996", "/wd4305", "/D_CRT_SECURE_NO_WARNINGS",
                 f'/I"{vendor}"'] + ['/I"%s"' % d for d in include_roots()] + os.environ.get("PORT_CFLAGS", "").split()  # e.g. -DAS3_ALLOC_STATS (not /D...: Git Bash turns that into a path)
        env = msvc_env()
        cl, link = (shutil.which(n, path=env["PATH"]) for n in ("cl", "link"))
        if cl is None or link is None:
            fail("cl / link not found in the environment of %s" % vcvars())
        pairs = [(f, obj_dir / (obj_name(f) + ".obj")) for f in files]
        objs = [o for _f, o in pairs]
        text, bad = compile_changed(pairs, lambda f, o: '"%s" %s /c "%s" /Fo"%s"' % (cl, " ".join(flags), f, o), " ".join([cl] + flags),
                                    obj_dir / "objects.json", env)
        show_msvc(text)
        if bad:
            fail("PC build failed (see the errors above): %s" % bad[0])
        rsp = obj_dir / ("link_port.rsp" if out != host_exe() else "link.rsp")
        rsp.write_text("\n".join('"%s"' % o for o in objs) + "\n")
        # a fresh program database each link: link /DEBUG reuses the old one, which grew with every rebuild
        # until LNK1140 (Snailiad's reached 336 MB; a fresh one is 36 MB, 2026-11-27)
        pdb = out.with_suffix(".pdb")
        pdb.unlink(missing_ok=True)
        r = subprocess.run('"%s" /nologo /DEBUG /INCREMENTAL:NO @"%s" /OUT:"%s"' % (link, rsp, out), cwd=ROOT, env=env, capture_output=True, text=True,
                           errors="replace")  # symbols: --profile (platform/host/sampler.c)
        show_msvc((r.stdout or "") + (r.stderr or ""))
        if r.returncode != 0:
            fail("PC build failed (see the errors above)")
    else:
        flags = ["-std=gnu11", "-fwrapv", "-D_DEFAULT_SOURCE", "-O2", "-g", "-Wall", "-Wno-unused-parameter", "-Werror=misleading-indentation",
                 "-Wno-override-init", f"-I{vendor}"] + ["-I%s" % d for d in include_roots()]
        run([cc, *flags, "-o", out, *files, "-lm"])
    print("BUILT", out)


def cmd_debug(a):
    """the game crashes on the PC? build it with AddressSanitizer and run it: the report names the
    file and line of the bad memory access (read the FIRST stack lines that are in translated/game/gen)"""
    files = sources("host", True)
    obj_dir = BUILD / "host_debug"
    obj_dir.mkdir(parents=True, exist_ok=True)
    out = BUILD / (NAME + "_debug" + (".exe" if os.name == "nt" else ""))
    vendor = ENG / "vendor"
    args = ["--assets", str(ROMFS), "--out", str(OUT), "--frames", str(a.frames), "--png-every", "0"]
    script = default_script(a)
    if script:
        args += ["--script", str(ROOT / script)]
    if host_compiler() == "msvc":
        flags = ["/nologo", "/std:c11", "/O2" if getattr(a, "opt", False) else "/Od", "/Zi", "/fsanitize=address", "/W0", "/D_CRT_SECURE_NO_WARNINGS",
                 f'/I"{vendor}"'] + ['/I"%s"' % d for d in include_roots()] + [f'/Fd"{obj_dir / "debug.pdb"}"']
        lines = ["@echo off", f'call "{vcvars()}" >nul 2>nul']
        objs = []
        for f in files:
            o = obj_dir / (obj_name(f) + ".obj")
            objs.append(o)
            lines.append(f'cl {" ".join(flags)} /c "{f}" /Fo"{o}" >nul || exit /b 1')
        rsp = obj_dir / "link.rsp"
        rsp.write_text("\n".join('"%s"' % o for o in objs) + "\n")
        lines.append(f'link /nologo /DEBUG @"{rsp}" /OUT:"{out}" >nul || exit /b 1')
        lines.append('"%s" %s' % (out, " ".join('"%s"' % x for x in args)))
        bat = obj_dir / "debug.bat"
        bat.write_text("\n".join(lines) + "\n")
        r = subprocess.run([str(bat)], cwd=ROOT, capture_output=True, text=True, errors="replace")
    else:
        cc = host_compiler()
        run([cc, "-std=gnu11", "-fwrapv", "-D_DEFAULT_SOURCE", "-O2" if getattr(a, "opt", False) else "-O0", "-g", "-fsanitize=address", f"-I{vendor}", *["-I%s" % d for d in include_roots()], "-o", out,
             *files, "-lm"])
        r = subprocess.run([str(out), *args], cwd=ROOT, capture_output=True, text=True, errors="replace")
    text = (r.stdout or "") + (r.stderr or "")
    keep = [l for l in text.splitlines() if l.strip()]
    print("\n".join(keep[:60]))
    print("debug run exit code", r.returncode)
    sys.exit(0 if r.returncode == 0 else 1)


def cmd_run(a, overrides=True):
    if overrides and has_overrides():
        cmd_host(a, True)  # the overrides may have changed since the last build
    elif not host_exe().exists():
        cmd_host(a, False)
    out = ROOT / a.out if a.out else OUT
    out.mkdir(parents=True, exist_ok=True)
    a.run_started = time.time() - 2  # pictures older than this are not this run's (file times are coarse)
    cmd = [host_exe(overrides), "--assets", ROMFS, "--out", out, "--frames", a.frames, "--png-every", a.png_every]
    script = default_script(a)
    if script:
        cmd += ["--script", ROOT / script]
    # stderr is kept (and shown) so that check can look at it
    r = run(cmd, stderr=subprocess.PIPE, text=True, errors="replace")
    if r.stderr:
        sys.stderr.write(r.stderr)
    return r.stderr or ""


# ---------------------------------------------------------------------------- rules check

def cmd_rules(_a):
    """everything in translated/game is written by the tools: nothing by hand, no compat code"""
    made = {"game.h", "flash_game.c"}
    bad = [f.name for f in (TR / "game").glob("*.[ch]") if f.name not in made]
    if bad:
        fail("files that the tools did not write in translated/game: %s" % ", ".join(bad))
    print("rules: ok (translated/game holds only generated files)")


def gc_stress_check(a):
    """translated mode: the same run again with the memory collector running every 500 allocations.
    The last picture must be the same: a translated program that reads memory it does not own (or
    that the collector freed) draws differently depending on where things lie in memory, i.e. it works
    on the PC and not on the 3DS (tilemapdemo's ALT map, 2026-11-20)."""
    from PIL import Image, ImageChops
    out = BUILD / "gc_stress"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [host_exe(), "--assets", ROMFS, "--out", out, "--frames", a.frames, "--png-every", "0", "--gc-stress", "500"]
    script = default_script(a)
    if script:
        cmd += ["--script", ROOT / script]
    # the same inputs as the normal run (cmd_run), and its picture from its own --out folder: an old
    # picture in out/ passed the check (audit DER-02, 2026-11-25)
    run(cmd)
    normal = ROOT / a.out if a.out else OUT
    last = "frame_%05d_top.png" % (int(a.frames) - 1)
    if not (normal / last).exists() or not (out / last).exists():
        fail("gc stress check: %s missing" % last)
    if (normal / last).stat().st_mtime < a.run_started:
        fail("gc stress check: %s is older than this run (the normal run did not write it)" % (normal / last))
    diff = ImageChops.difference(Image.open(normal / last).convert("RGB"), Image.open(out / last).convert("RGB")).getbbox()
    if diff is not None:
        fail("gc stress check: the last picture differs under collector stress (%s vs %s, region %s): memory read "
             "that depends on where things lie; build with `port.py debug` (ASan) and run it with --gc-stress 200" % (normal / last, out / last, diff))
    print("gc stress check: the same picture with the collector running every 500 allocations")


def cmd_check(a):
    cmd_gen(a)
    cmd_rules(a)
    cmd_assets(a)
    # the plain generated C: the port/ overrides are checked here but not built (a target build applies them)
    if has_overrides():
        from port_override import OverrideError, merge
        for plat in ("3ds", "pc"):
            try:
                _m, report = merge(TR / "game/gen", ROOT / "port", plat)
            except OverrideError as e:
                fail("port/ overrides (%s):\n  %s" % (plat, str(e).replace("\n", "\n  ")))
            for line in report:
                print("OVERRIDE (%s, not in check) %s" % (plat, line))
    cmd_host(a, False)
    err = cmd_run(a, False)
    # platform/host/media.c has the 3DS's 24 voices: running out means sounds that ended were not given
    # back (every game's effects stopped after a while on the 3DS, 2026-11-21)
    if "voices kept after their sound ended" in err:
        fail("all 24 sound voices are busy in the PC run: a sound that ended keeps its voice "
             "(flash.media SoundChannel.poll / the backend's stop); on the 3DS sounds stop playing")
    # an error no listener caught: Flash Player goes on, but the rest of that frame's listener is skipped,
    # every frame (Fear Less!'s results screen: Core.MCscore null in Core.closeScores, no button worked;
    # the cause was a method value bound to the wrong class, 2026-11-23)
    if "uncaught error in an event listener" in err:
        lines = sorted({l for l in err.splitlines() if "uncaught error" in l})
        fail("an error was not caught in an event listener (the rest of that listener did not run):\n  " +
             "\n  ".join(lines[:5]) + "\n  find where: AS3_TRACE_THROWS=2 with port.py debug (--opt for the optimized code)")
    gc_stress_check(a)
    scenario_check(a)
    import plays
    plays.use(sys.modules[__name__])
    plays.check_tests()
    print("CHECK OK. Now LOOK at the pictures in out/ : a run that does not crash can still draw nothing.")


# share of a picture's pixels that may differ from the native port's approved picture: the button
# highlight and the text of a translated FlxText differ a little; a scaled or shifted map differs
# everywhere (TileMapDemo's ALT corner tiles at 0.8 scale, 2026-11-22, the second time after the
# native port's 1 px shift)
SCENARIO_MAX_DIFF = 0.06


def scenario_check(a):
    """translated mode: each tests/scenarios/<name>.txt that has an approved native picture
    tests/golden/<name>_top.png runs to its `# freeze N` frame; the top picture must match the
    native port's (the same game drawn by the hand-checked port). Writes out/scenario_<name>_top.png."""
    import re
    from PIL import Image, ImageChops
    sdir, gdir = ROOT / "tests/scenarios", ROOT / "tests/golden"
    if not sdir.is_dir() or not gdir.is_dir():
        return
    exe = host_exe()
    checked, bad = 0, []
    for script in sorted(sdir.glob("*.txt")):
        golden = gdir / (script.stem + "_top.png")
        m = re.search(r"#\s*freeze\s+(\d+)", script.read_text(errors="replace"))
        if not golden.exists() or m is None:
            # said, not skipped in silence (audit DER-03, 2026-11-25)
            print("scenario %s: not checked (%s)" % (script.stem, "no tests/golden/%s" % golden.name if not golden.exists()
                                                       else "no `# freeze N` line"))
            continue
        frame = int(m.group(1))
        out = BUILD / "scenarios" / script.stem
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        r = run([exe, "--assets", ROMFS, "--out", out, "--frames", str(frame + 1), "--png-every", str(frame),
                 "--script", script], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace")
        # a failure in every game, as in check's own run (not only like_native). An error the original game
        # throws in Flash too is named in the scenario: `# expect-uncaught <text>` (Pathfinding: Move To
        # Goal with no path, followPath(null) is TypeError #1009 in Flixel 2.55 itself)
        expected = re.findall(r"#\s*expect-uncaught\s+(.+)", script.read_text(errors="replace"))
        bad_errors = [l for l in (r.stderr or "").splitlines() if "uncaught error in an event listener" in l
                      and not any(x.strip() in l for x in expected)]
        if bad_errors:
            fail("scenario %s: an error was not caught in an event listener: %s" % (script.stem, bad_errors[0]))
        got = out / ("frame_%05d_top.png" % frame)
        if not got.exists():
            bad.append("%s: no picture of frame %d" % (script.stem, frame))
            continue
        shutil.copy(got, OUT / ("scenario_%s_top.png" % script.stem))
        g, w = Image.open(golden).convert("RGB"), Image.open(got).convert("RGB")
        checked += 1
        if g.size != w.size:
            bad.append("%s: picture %dx%d, the native port's %dx%d" % (script.stem, w.size[0], w.size[1], g.size[0], g.size[1]))
            continue
        # the largest of the three channels, not the grey value: blue +128 is grey +14 and passed (DER-03)
        r_, g_, b_ = ImageChops.difference(g, w).split()
        diff = ImageChops.lighter(ImageChops.lighter(r_, g_), b_).point(lambda v: 255 if v > 24 else 0)
        share = sum(diff.histogram()[255:]) / float(g.size[0] * g.size[1])
        print("scenario %s: %.1f%% of the top picture differs from the native port's (tests/golden)" % (script.stem, share * 100))
        if share > SCENARIO_MAX_DIFF:
            bad.append("%s: %.1f%% differs (region %s)" % (script.stem, share * 100, diff.getbbox()))
    if bad:
        text = ("the translated port does not look like the native port (tests/golden, approved):\n  " + "\n  ".join(bad) +
                "\n  look at out/scenario_*_top.png next to tests/golden/")
        # a failure only for a game whose port.json says both ports show the same picture
        # ("translated": {"like_native": true}); a native port may frame its screen differently on
        # purpose (KingdomGen) or be the one that is wrong (Pathfinding's StartingIndex, 2026-11-22)
        if TCFG.get("like_native"):
            fail(text)
        print("WARNING: " + text)
        return
    if checked:
        print("scenario check: %d pictures like the native port's" % checked)


# ---------------------------------------------------------------------------- 3DS build

def make_icon():
    """icon.png (48x48) from the most colourful picture that "check" wrote into out/.
    Returns False when there is no picture yet (run "python tools/port.py check" first)."""
    from PIL import Image, ImageStat
    shots = sorted(OUT.glob("frame_*_top.png"))
    best, best_score, best_box = None, -1.0, None
    for shot in shots:
        im = Image.open(shot).convert("RGB")
        side = min(im.size)
        # slide a square window over the picture and keep the one with the most going on
        for x in range(0, im.width - side + 1, 8):
            for y in range(0, im.height - side + 1, 8):
                box = (x, y, x + side, y + side)
                score = sum(ImageStat.Stat(im.crop(box)).stddev)
                if score > best_score:
                    best, best_score, best_box = im, score, box
    if best is None:
        return False
    icon = best.crop(best_box).resize((46, 46), Image.BOX)
    framed = Image.new("RGB", (48, 48), (255, 255, 255))
    framed.paste(icon, (1, 1))
    framed.save(ROOT / "icon.png")
    print("icon.png made from a picture of the game (delete it and run 'port.py icon' to make it again)")
    return True


def cmd_icon(_a):
    if not make_icon():
        fail("no pictures in out/: run  python tools/port.py check  first")


def cmd_build(_a):
    s = sdk()
    cc = exe(s / "devkitARM/bin/arm-none-eabi-gcc")
    if not cc.exists():
        fail("devkitARM not found at %s (set DEVKITPRO or devkitpro in port.json)" % s)
    if not ROMFS.exists():
        fail("romfs/ is missing: run  python tools/port.py assets")
    work = BUILD / "3ds"
    work.mkdir(parents=True, exist_ok=True)
    arch = ["-march=armv6k", "-mtune=mpcore", "-mfloat-abi=hard", "-mtp=soft"]
    data_root = DATA_ROOT
    flags = arch + ["-O2", "-g", "-Wall", "-Wno-unused-parameter", "-Werror=misleading-indentation", "-Wno-override-init",
                    "-ffunction-sections", "-fdata-sections", "-D__3DS__", "-std=gnu11", "-fwrapv",
                    f'-DPORT_DATA_ROOT="{data_root}"',
                    f"-I{ENG / 'vendor'}", *["-I%s" % d for d in include_roots()], f"-I{s / 'libctru/include'}", f"-I{s / 'portlibs/3ds/include'}"]
    flags += os.environ.get("PORT_CFLAGS", "").split()  # e.g. -DAS3_GC_CHECK (memory checks, see as3/as3gc.c)
    pairs = [(src, work / (obj_name(src) + ".o")) for src in sources("3ds", True)]
    objects = [o for _f, o in pairs]
    text, bad = compile_changed(pairs, lambda f, o: [str(cc), *flags, "-c", str(f), "-o", str(o)], " ".join([str(cc)] + flags), work / "objects.json")
    if text:
        print(text)
    if bad:
        fail("3DS compile failed: %s" % bad[0])
    elf = work / f"{NAME}.elf"
    # a 500-object command line exceeds the Windows limit (WinError 206); use a response file
    rsp = work / "objects.rsp"
    rsp.write_text("\n".join('"%s"' % o for o in objects) + "\n")
    run([cc, *arch, "-specs=3dsx.specs", "-Wl,--gc-sections", "-Wl,--wrap=__system_allocateHeaps", f"@{rsp}", f"-L{s / 'portlibs/3ds/lib'}", f"-L{s / 'libctru/lib'}",
         "-lcitro2d", "-lcitro3d", "-lctru", "-lm", "-o", elf])
    from PIL import Image
    # the icon in the Homebrew Launcher: the game's own icon.png (made from a picture of the game by
    # "port.py icon"; you may also draw your own 48x48 icon.png). tools/icon.png is only a fallback.
    if not (ROOT / "icon.png").exists():
        make_icon()
    icon_src = ROOT / "icon.png" if (ROOT / "icon.png").exists() else ENG / "tools/icon.png"
    icon = work / "icon.png"
    Image.open(icon_src).convert("RGB").resize((48, 48), Image.NEAREST).save(icon)
    smdh = work / f"{NAME}.smdh"
    run([exe(s / "tools/bin/smdhtool"), "--create", TITLE, CFG.get("description", "Flixel game for Nintendo 3DS"),
         CFG.get("author", "as2c"), icon, smdh])
    out = ROOT / "release" / f"{NAME}.3dsx"
    out.parent.mkdir(exist_ok=True)
    run([exe(s / "tools/bin/3dsxtool"), elf, out, f"--smdh={smdh}", f"--romfs={ROMFS}"])
    print("BUILT %s (%.1f KB)" % (out, out.stat().st_size / 1024))


# ---------------------------------------------------------------------------- deploy

def azahar_sdmc():
    p = CFG.get("azahar_sdmc", "%APPDATA%/Azahar/sdmc")
    return Path(os.path.expandvars(p))


def cmd_deploy(a):
    src = ROOT / "release" / f"{NAME}.3dsx"
    if not src.exists():
        fail("%s is missing: run  python tools/port.py build" % src)
    sd = Path(a.sd_root) if a.sd_root else azahar_sdmc()
    dest = sd / "3ds"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest / src.name)
    print("deployed", dest / src.name)
    dsp = dest / "dspfirm.cdc"
    if not dsp.exists():
        if any(k in str(sd).lower() for k in ("azahar", "citra")):
            dsp.write_bytes(bytes(0x8000))  # emulators accept any file (HLE audio)
            print("created placeholder", dsp)
        else:
            print("NOTE: %s is missing: no sound until you copy your console's DSP firmware dump there" % dsp)


def cmd_azahar(a):
    """run the deployed .3dsx in the Azahar emulator for a few seconds and save a picture of its window"""
    if os.name != "nt":
        fail("the Azahar screenshot helper is Windows-only")
    out = ROOT / a.out if a.out else OUT / "azahar.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ENG / "tools/azahar_shot.ps1",
           "-Product", NAME, "-DataDir", DATA_ROOT.split("/")[-1],
           "-Wait", a.wait, "-Out", out, "-SdRoot", azahar_sdmc()]  # where deploy put it (audit DER-10)
    if CFG.get("azahar_exe"):
        cmd += ["-Azahar", os.path.expandvars(CFG["azahar_exe"])]
    script = default_script(a)
    if script:
        cmd += ["-ScriptFile", ROOT / script]
    else:
        cmd += ["-Script", "seed 0.5"]
    if a.freeze:
        cmd += ["-Freeze", a.freeze, "-DoneText", "FROZEN at frame"]  # stop as soon as the screens are written
    if a.stall:
        cmd += ["-StallSeconds", a.stall]
    if a.stereo:
        cmd += ["-Stereo"]
    sd = azahar_sdmc() / "3ds" / DATA_ROOT.split("/")[-1]
    for old in ("screen_top.bmp", "screen_top_right.bmp", "screen_bottom.bmp", "stderr.txt"):
        (sd / old).unlink(missing_ok=True)
    # last run's pictures too: a run that writes none must not leave an old one to compare (audit DER-06)
    for old in ("azahar_screen_top.png", "azahar_screen_top_right.png", "azahar_screen_bottom.png"):
        (OUT / old).unlink(missing_ok=True)
    # The saves on the SD card are put aside for the run and back afterwards, as they were: the game starts
    # clean, as the PC runner does, and a player's save is never written over by a test. Before, Anodyne's
    # Azahar picture was 210 frames ahead of the PC's (a save there skips its first-start screen) and the
    # run rewrote that save (2026-11-23). --keep-saves runs with them.
    kept = ROOT / "build" / "azahar_saves_kept"
    moved = []
    if not getattr(a, "keep_saves", False) and sd.exists():
        if kept.exists() and any(kept.iterdir()):
            fail("%s holds saves from an earlier run that did not finish: put them back into %s first" % (kept, sd))
        kept.mkdir(parents=True, exist_ok=True)
    before = {f.name for f in sd.glob("*.sol*")} if sd.exists() else set()
    ran = False
    try:
        # inside the try: when the second move fails, the first save goes back too (audit DER-09)
        if not getattr(a, "keep_saves", False) and sd.exists():
            for f in sorted(sd.glob("*.sol*")):
                shutil.move(str(f), str(kept / f.name))
                moved.append(f.name)
        ran = True
        run(cmd)
    finally:
        if not getattr(a, "keep_saves", False) and sd.exists():
            for f in sd.glob("*.sol*"):
                # written by this run; a save that was never moved (the moves stopped) stays as it is
                if ran or f.name not in before or f.name in moved:
                    f.unlink()
            for name in moved:
                shutil.move(str(kept / name), str(sd / name))
            if moved:
                print("saves put back: %s" % ", ".join(moved))
    # what the console's screens showed at the frozen frame, next to the PC pictures (out/ or translated/out/)
    from PIL import Image
    for name in ("screen_top", "screen_top_right", "screen_bottom"):  # top_right: the right eye (3D on)
        if (sd / (name + ".bmp")).exists():
            Image.open(sd / (name + ".bmp")).save(OUT / ("azahar_%s.png" % name))
            print("saved", OUT / ("azahar_%s.png" % name))
    log = sd / "runtime.log"
    if log.exists():
        speed = [l for l in log.read_text(errors="replace").splitlines() if l.startswith(("frames ", "FROZEN", "CRASH", "could not"))]
        print("\n".join(speed[-4:]))
    err = sd / "stderr.txt"
    if err.exists() and err.stat().st_size:
        print("stderr:", err.read_text(errors="replace")[-600:])


def cmd_override_accept(_a):
    """after the overrides were looked at again: the current as2c-base hash above each replaced function
    (tools/port_override.py)"""
    from port_override import OverrideError, accept
    try:
        changed = accept(TR / "game/gen", ROOT / "port")
    except OverrideError as e:
        fail("port/ overrides:\n  %s" % str(e).replace("\n", "\n  "))
    for c in changed:
        print("ACCEPTED", c)
    print("%d override(s) accepted" % len(changed))


def cmd_all(a):
    cmd_check(a)
    cmd_build(a)
    cmd_deploy(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, help="the game folder (../<name>-3ds): its own engine copy is neither read nor changed")
    ap.add_argument("--mode", choices=("translated",), default="translated", help="the only mode (kept for the commands' habit)")
    ap.add_argument("--base", action="store_true",
                    help="build the plain generated C without the game's port/ overrides (to compare the two)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("doctor", "assets", "host", "rules", "build", "icon", "gen", "override-accept"):
        sub.add_parser(name)
    for name in ("run", "check", "all", "debug"):
        p = sub.add_parser(name)
        p.add_argument("--frames", default="600")
        p.add_argument("--png-every", default="120")
        p.add_argument("--script")
        p.add_argument("--out")
        if name == "all":
            p.add_argument("--sd-root")
        if name == "debug":
            p.add_argument("--opt", action="store_true",
                           help="optimize like the normal build (/O2, -O2): a bug that only the optimized code shows")
    p = sub.add_parser("deploy")
    p.add_argument("--sd-root", help="SD card root (default: the Azahar emulator's sdmc folder)")
    p = sub.add_parser("azahar")
    p.add_argument("--wait", default="20", help="seconds to let the game run before the picture is taken")
    p.add_argument("--script", help="autotest script (default tests/play.txt)")
    p.add_argument("--freeze", help="stop the game at this frame (the picture shows exactly that frame)")
    p.add_argument("--stereo", action="store_true", help="side-by-side 3D picture")
    p.add_argument("--stall", help="stop when runtime.log has not grown for this many seconds (a hang or a crash)")
    p.add_argument("--out", help="picture file (default out/azahar.png)")
    p.add_argument("--keep-saves", action="store_true",
                   help="run with the saves on the SD card (default: put aside for the run and back afterwards)")
    a = ap.parse_args()
    global BASE_ONLY
    BASE_ONLY = a.base
    set_game(a.game)
    set_translated()
    {"gen": cmd_gen, "doctor": cmd_doctor, "assets": cmd_assets, "host": cmd_host, "run": cmd_run, "rules": cmd_rules, "check": cmd_check,
     "build": cmd_build, "debug": cmd_debug, "deploy": cmd_deploy, "all": cmd_all, "azahar": cmd_azahar,
     "icon": cmd_icon, "override-accept": cmd_override_accept}[a.cmd](a)


if __name__ == "__main__":
    main()
