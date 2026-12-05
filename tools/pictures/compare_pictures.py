#!/usr/bin/env python3
"""Pictures of the translated games against each other, to find drawing and translation bugs that
a run without crashes does not show (run in the engine folder):

    python tools/pictures/compare_pictures.py gpu      [--only a,b]   GPU path (recorded commands, as on the 3DS)
                                                             against the CPU path (--cpu 1), PC
    python tools/pictures/compare_pictures.py azahar   [--only a,b]   Azahar's top screen against the PC's top
                                                             screen at the same frame (freeze)
    python tools/pictures/compare_pictures.py eyes     [--only a,b]   the 3D slider: the LEFT eye must be the picture without 3D, pixel
                                                             for pixel (PC). The sheet is to be looked at: left eye | right eye |
                                                             both in red/cyan. It runs tests/play_3d.txt if the game has one: the way to the
                                                             scenes with a depth map. --script, --frames, --every: another place

Each game runs its own test script (tests/play_translated.txt, else tests/play.txt). Output:
out/compare/<mode>/<game>.png (pictures: left | right | difference in red) and
out/compare/<mode>.md (one row per game, the share of pixels that differ clearly).

Why each one (2026-11-20, Anodyne): the GPU path lost whole rooms (a fill instead of a merged copy)
and Flixel's path lines (vector shapes drawn into a recorded camera buffer); as2c made "null41" of
null + 41 (the first tile of every room); the 3DS overlay blend ignored alpha (black maps). The CPU
path and the PC each show what the other side should look like.
"""
import argparse
import pathlib
import shutil
import subprocess
import sys

ENG = pathlib.Path(__file__).resolve().parents[2]
GAMES = ENG.parent
OUT = ENG / "out" / "compare"
THRESHOLD = 16  # a channel difference above this counts (of 255)


def games(only, ends=("_host.exe",)):
    found = []
    for d in sorted(p.parent for p in GAMES.glob("*/port.json")):
        exe = [p for e in ends for p in (d / "build" / "translated").glob("*" + e)]
        if not exe or (only and d.name not in only):
            continue
        found.append((d, exe[0]))
    return found


def script_of(d):
    for name in ("tests/play_translated.txt", "tests/play.txt"):
        if (d / name).exists():
            return d / name
    return None


def run(exe, d, out, frames, every, extra=(), script=None):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [str(exe), "--assets", str(d / "assets"), "--out", str(out), "--frames", str(frames),
           "--png-every", str(every)] + list(extra)
    s = script or script_of(d)
    if s:
        cmd += ["--script", str(s)]
    r = subprocess.run(cmd, capture_output=True, timeout=1800, cwd=d)
    return r.returncode


def score(a, b):
    from PIL import ImageChops
    if a.size != b.size:
        b = b.resize(a.size)
    r, g, bl = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).split()
    d = ImageChops.lighter(ImageChops.lighter(r, g), bl)
    mask = d.point(lambda v: 255 if v > THRESHOLD else 0)
    return mask.histogram()[255] / float(a.width * a.height), mask


def pair(a, b, mask, label):
    from PIL import Image, ImageDraw
    a, b = a.convert("RGB"), b.convert("RGB").resize(a.size)
    w, h = a.size
    img = Image.new("RGB", (3 * w + 8, h + 14), (40, 0, 40))
    img.paste(a, (0, 14))
    img.paste(b, (w + 4, 14))
    base = b.convert("L").convert("RGB").point(lambda v: v // 3)
    base.paste(Image.new("RGB", (w, h), (255, 0, 0)), (0, 0), mask)
    img.paste(base, (2 * w + 8, 14))
    ImageDraw.Draw(img).text((2, 1), label, fill=(255, 255, 0))
    return img


def sheet(rows, path):
    from PIL import Image
    if not rows:
        return
    w = max(r.width for r in rows)
    img = Image.new("RGB", (w, sum(r.height + 4 for r in rows)), (20, 20, 20))
    y = 0
    for r in rows:
        img.paste(r, (0, y))
        y += r.height + 4
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def cmd_gpu(found, md):
    from PIL import Image
    tmp = OUT / "tmp"
    md += ["| game | frames compared | worst frame | worst share |", "|---|---|---|---|"]
    for d, exe in found:
        g, c = tmp / "gpu", tmp / "cpu"
        codes = run(exe, d, g, 601, 60), run(exe, d, c, 601, 60, ["--cpu", "1"])
        # a run that failed, or frames one side lacks, are not "0 % different" (audit DER-05, 2026-11-25)
        if codes != (0, 0):
            md.append("| %s | - | run failed (gpu %d, cpu %d) | - |" % (d.name, codes[0], codes[1]))
            print("%-22s FAILED: gpu run %d, cpu run %d" % (d.name, codes[0], codes[1]), flush=True)
            continue
        rows, worst, n, missing = [], (0.0, None), 0, []
        for p in sorted(g.glob("frame_*_stage.png")):
            q = c / p.name
            if not q.exists():
                missing.append(p.name)
                continue
            n += 1
            a, b = Image.open(p), Image.open(q)
            s, mask = score(a, b)
            if s > worst[0]:
                worst = (s, p.name)
            if s > 0.002:
                rows.append(pair(a, b, mask, "%s %s gpu|cpu %.2f%%" % (d.name, p.stem, 100 * s)))
        missing += [q.name for q in c.glob("frame_*_stage.png") if not (g / q.name).exists()]
        sheet(rows[:6], OUT / "gpu" / (d.name + ".png"))
        if n == 0 or missing:
            md.append("| %s | %d | %s | not compared: %s |" % (d.name, n, worst[1] or "-",
                                                             "no frame on both sides" if n == 0 else "%d frames on one side only" % len(missing)))
            print("%-22s FAILED: %d frames compared, %d on one side only" % (d.name, n, len(missing)), flush=True)
            continue
        md.append("| %s | %d | %s | %.2f %% |" % (d.name, n, worst[1] or "-", 100 * worst[0]))
        print("%-22s gpu/cpu worst %.2f%% %s" % (d.name, 100 * worst[0], worst[1] or ""), flush=True)


def eyes(exe, d, out, frames, every, script=None):
    """a run with 3D and one without it: (what went wrong or "", [(frame, left eye, right eye, how many pixels of the left eye are not those
    of the run without 3D)])"""
    from PIL import ImageChops, Image
    on, off = out / "3d", out / "flat"
    codes = run(exe, d, on, frames, every, ["--stereo", "8"], script), run(exe, d, off, frames, every, (), script)
    if codes != (0, 0):
        return "run failed (3D %d, without %d)" % codes, []
    rows = []
    for p in sorted(on.glob("frame_*_top.png")):
        name = p.name[:-len("_top.png")]
        if not (off / (name + "_top.png")).exists():
            return "%s: only in the run with 3D" % name, rows
        second = on / (name + "_right.png")  # (not there when nothing in the frame has a depth)
        left, right, flat = (Image.open(q).convert("RGB") for q in (p, second if second.exists() else p, off / (name + "_top.png")))
        r, g, b = ImageChops.difference(left, flat).split()
        rows.append((name, left, right, left.width * left.height - ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()[0]))
    return "" if rows else "no pictures", rows


def eyes_row(left, right, label):
    """left eye | right eye | red/cyan (glasses, or just to see the shifts)"""
    from PIL import Image, ImageDraw
    w, h = left.size
    img = Image.new("RGB", (3 * w + 8, h + 14), (40, 0, 40))
    grey = right.convert("L")
    for k, p in enumerate((left, right, Image.merge("RGB", (left.convert("L"), grey, grey)))):
        img.paste(p, (k * (w + 4), 14))
    ImageDraw.Draw(img).text((2, 1), label, fill=(255, 255, 0))
    return img


def cmd_eyes(found, md, frames, every, script):
    md += ["| game | frames | left eye | right eye |", "|---|---|---|---|"]
    bad = 0
    for d, exe in found:
        own = d / "tests/play_3d.txt"
        play = script or (own if own.exists() else None)
        last = max([int(l.split()[0]) for l in play.read_text(encoding="utf-8").splitlines() if l[:1].isdigit()] or [0]) if play else 0
        wrong, rows = eyes(exe, d, OUT / "tmp" / "eyes" / d.name, frames or max(601, last + 401), every, play)
        differ = [r for r in rows if r[3]]
        deep = sum(left.tobytes() != right.tobytes() for _n, left, right, _k in rows)
        say = wrong or ("DIFFERS in %d of %d frames, first %s" % (len(differ), len(rows), differ[0][0]) if differ else "the same")
        bad += bool(wrong or differ)
        sheet([eyes_row(left, right, "%s %s%s" % (d.name, n, "  LEFT EYE: %d pixels differ" % k if k else "")) for n, left, right, k in (differ or rows)[:24]],
              OUT / "eyes" / (d.name + ".png"))
        md.append("| %s | %d | %s | %s |" % (d.name, len(rows), say, "3D in %d frames" % deep if deep else "no 3D seen"))
        print("%-22s left eye: %s; 3D in %d of %d frames" % (d.name, say, deep, len(rows)), flush=True)
    return bad


def cmd_azahar(found, md, frame):
    from PIL import Image
    md += ["| game | frame | share that differs | sheet |", "|---|---|---|---|"]
    for d, exe in found:
        pc = OUT / "tmp" / "pc"
        pcode = run(exe, d, pc, frame + 1, frame)
        az = d / "build" / "translated" / "out" / "azahar_screen_top.png"
        # an old Azahar picture is not this run's: removed first, so a run that made none has none
        # (audit DER-06, 2026-11-25)
        az.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, str(ENG / "tools" / "port.py"), "--game", str(d), "--mode", "translated", "azahar",
                            "--freeze", str(frame), "--wait", "120"], capture_output=True, text=True, errors="replace")
        p = pc / ("frame_%05d_top.png" % frame)
        if r.returncode != 0 or pcode != 0 or not az.exists() or not p.exists():
            md.append("| %s | %d | no picture (%s) | - |" % (d.name, frame, "azahar failed" if r.returncode else
                                                         "pc run failed" if pcode else "missing"))
            print("%-22s no picture" % d.name, flush=True)
            continue
        a, b = Image.open(p).convert("RGB"), Image.open(az).convert("RGB")
        s, mask = score(a, b)
        sheet([pair(a, b, mask, "%s frame %d  pc | azahar  %.1f%%" % (d.name, frame, 100 * s))], OUT / "azahar" / (d.name + ".png"))
        md.append("| %s | %d | %.1f %% | out/compare/azahar/%s.png |" % (d.name, frame, 100 * s, d.name))
        print("%-22s pc/azahar %.1f%%" % (d.name, 100 * s), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["gpu", "azahar", "eyes"])
    ap.add_argument("--only", default="")
    ap.add_argument("--frame", type=int, default=300, help="azahar: the frame both are stopped at")
    ap.add_argument("--script", help="eyes: a play script instead of the game's own")
    ap.add_argument("--frames", type=int, default=0, help="eyes: how long (0: 400 more than the script)")
    ap.add_argument("--every", type=int, default=100, help="eyes: a picture each so many frames")
    a = ap.parse_args()
    only = [x for x in a.only.split(",") if x]
    if a.mode == "eyes":  # (the depth is in the game's port/ files, so it is the build with them)
        md = ["# Both eyes of the 3D slider", ""]
        bad = cmd_eyes(games(only, ("_host_port.exe", "_host.exe")), md, a.frames, a.every, pathlib.Path(a.script).resolve() if a.script else None)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "eyes.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("report:", OUT / "eyes.md")
        sys.exit(1 if bad else 0)
    found = games(only)
    md = ["# Picture comparison: %s" % a.mode, ""]
    {"gpu": lambda: cmd_gpu(found, md), "azahar": lambda: cmd_azahar(found, md, a.frame)}[a.mode]()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (a.mode + ".md")).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("report:", OUT / (a.mode + ".md"))


if __name__ == "__main__":
    main()
