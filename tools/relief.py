# -*- coding: utf-8 -*-
"""The heights of a game's tiles for the 3D slider, from depth maps made by iw3 (platform/common/relief.h shows them).

  python tools/relief.py depth <folder with .png> <folder for .npy>    depth maps of pictures (needs iw3, a GPU helps)

The rest is for a game's own script (anodyne-3ds/port/make_heights.py is the example), which knows the game's maps:

  1. a picture of every room, all layers as the player sees them          (the script)
  2. depth_maps(): the depth of every room                                 (iw3, Depth Anything V2 L)
  3. solve(): the height of every pixel of every tile                      (here)
     A model gives each picture its own zero, tilt and scale. But a tile is the same thing in every room, so
       depth of a room = plane(x, y) + scale * height(tile, pixel)
     has one answer: planes and scales belong to the rooms, the heights to the tiles. Hundreds of rooms vote; one room's
     mistake is lost, and a tile has the same height wherever it lies.
  4. levels(): whole steps 0 .. 7 (2 = the floor), with what the game itself knows: where one walks is the floor
  5. write_c(): the table for port/common/ (runs; Anodyne's 4600 tiles are 50 KB)

ONE PICTURE (a painted scene, an ending, the frames of an animation) has no rooms that vote: the model sees the scene as the
player does, with what lies behind and before it, and picture_levels() cuts the depth into 8 steps along the picture's own
lines (Relief_picture shows it; examples: snailiad-3ds/port/make_depth.py, fearless-3ds/port/make_depth.py). Look at the
steps (show_levels) before you believe them. A thing that sinks into what is behind it (a black monster in a dark room) is
cut out, shown to the model alone() and lit, and gets steps of its own: things_levels().

iw3 is looked for in the variable IW3, then in %LOCALAPPDATA%\\Programs\\iw3."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FLOOR, TOP = 2, 7


def iw3_home():
    for p in (os.environ.get("IW3"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "iw3")):
        if p and (Path(p) / "nunif/iw3").is_dir():
            return Path(p)
    sys.exit("iw3 was not found: set the variable IW3 to its folder (the one with nunif and python in it)")


def depth_maps(src, out, model="Any_V2_L"):
    home = iw3_home()
    env = dict(os.environ, TORCH_HOME=str(home / "cache/torch"), HF_HOME=str(home / "cache/huggingface"))
    subprocess.run([str(home / "python/python.exe"), str(Path(__file__).resolve().parent / "iw3_depth.py"), str(Path(src).resolve()),
                    str(Path(out).resolve()), model], cwd=home / "nunif", env=env, check=True)


def cut_tiles(sheet, tw, th):
    """an RGBA sheet as tiles[tile][y][x]"""
    a = np.asarray(sheet.convert("RGBA")).astype(int)
    cols = a.shape[1] // tw
    return np.stack([a[t // cols * th:t // cols * th + th, t % cols * tw:t % cols * tw + tw] for t in range(cols * (a.shape[0] // th))])


def solve(tiles, rooms, flat):
    """rooms: (depth [h][w], [layers of tile numbers, the lowest first]); flat[tile]: one walks there. Returns the heights
    (tile, y, x), 0 = the floor, and how many pixels of rooms said something about each tile"""
    n, th, tw = tiles.shape[:3]
    opaque = tiles[..., 3] > 127
    seen = opaque & (tiles[..., :3].sum(-1) >= 24)  # black has no depth
    data = []
    for depth, layers in rooms:
        h, w = depth.shape
        yy, xx = np.mgrid[0:h, 0:w]
        py, px = yy % th, xx % tw
        A = np.stack([np.ones(h * w), xx.ravel() / w - 0.5, yy.ravel() / h - 0.5], 1)
        top = np.zeros((h, w), int)
        for l in layers:
            t = np.kron(np.where((l >= 0) & (l < n), l, 0), np.ones((th, tw), int))
            top = np.where((t > 0) & opaque[t, py, px], t, top)
        use = ((top > 0) & seen[top, py, px]).ravel()
        floor = use & flat[top.ravel()]
        if floor.sum() < h * w * 0.06:
            continue
        d, f = depth.astype(float).ravel(), floor
        for _ in range(3):  # the floor's plane, without what stands out of it
            c = np.linalg.lstsq(A[f], d[f], rcond=None)[0]
            r = d - A @ c
            near = floor & (np.abs(r) < 1.5 * np.std(r[f]) + 1e-6)
            f = near if near.sum() >= h * w * 0.03 else floor
        data.append(((top * th * tw + py * tw + px).ravel()[use], r[use], np.percentile(np.abs(r[use]), 90) + 1e-3))
    H, count = np.zeros(n * th * tw), np.zeros(n * th * tw)
    if data:
        s = np.array([d[2] for d in data])
        for _ in range(30):
            s /= np.median(s)
            num, den = np.zeros_like(H), np.zeros_like(H)
            for k, (i, r, _s) in enumerate(data):
                np.add.at(num, i, s[k] * r)
                np.add.at(den, i, s[k] * s[k])
            H = num / np.maximum(den, 1e-9)
            for k, (i, r, _s) in enumerate(data):
                s[k] = max(0.15, (H[i] * r).sum() / max((H[i] ** 2).sum(), 1e-9))
        for i, r, _s in data:
            np.add.at(count, i, 1)
    return H.reshape(n, th, tw), count.reshape(n, -1).max(1)


def smooth(a, r=2):
    """the median of the (2r + 1)^2 pixels around each, the tile's edge going on"""
    p = np.pad(a, r, mode="edge")
    return np.median(np.stack([p[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]] for dy in range(-r, r + 1) for dx in range(-r, r + 1)]), 0)


def levels(tiles, H, count, flat, below):
    """whole steps. flat[tile]: the floor; below[tile]: 1 water, 2 a hole, 0 neither. One step is a third of what most
    things of this map are high, or a fifth where some are very high (a forest)"""
    n = len(H)
    seen = (tiles[..., 3] > 127) & (tiles[..., :3].sum(-1) >= 24)
    mean = np.array([np.median(H[t][seen[t]]) if seen[t].sum() > 20 else 0 for t in range(n)])
    up = mean[(count > 0) & ~flat & (below == 0) & (mean > 3)]
    tall = np.percentile(up, 85) if len(up) else 0
    unit = max(4.0, tall / (TOP - FLOOR) if tall > 75 else tall / 3)
    L = np.full(H.shape, FLOOR, np.uint8)
    for t in range(n):
        if below[t]:
            L[t] = FLOOR - below[t]
        elif not flat[t] and count[t] > 0:
            L[t] = np.clip(np.round(FLOOR + smooth(np.where(seen[t], H[t], mean[t])) / unit), 0, TOP)
    return L


def around(a, r):
    """the pixels around each one, edge pixels going on: yields (dy, dx, the array moved)"""
    p = np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            yield dy, dx, p[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]]


def whole(L, least=3):
    """no row has a part narrower than `least` that is farther than what is beside it: what comes free behind the nearer thing
    is filled with that part, and a line of one pixel would be smeared over the hole. It goes with the nearer side, or, where
    it lies between two nearer ones, with the farther of them. (A narrow part in front, the stalk of an eye, stays.)"""
    L = L.copy()
    for row in L:
        for _ in range(2):
            cuts = [0, *(np.flatnonzero(np.diff(row)) + 1), len(row)]
            for a, b in zip(cuts, cuts[1:]):
                if b - a >= max(least, 3) or a == 0 or b == len(row):
                    continue
                l, r = row[a - 1], row[b]
                if b - a >= 3 and row[a] >= min(l, r):  # (a wider `least` is for gaps, not for the steps of a slope)
                    continue
                if row[a] < max(l, r):
                    row[a:b] = min(l, r) if row[a] < min(l, r) else max(l, r)
    return L


def sharp(L, colour, steps=8, least=3):
    """the model's edges are soft and a few pixels off, pixel art's are not: every pixel takes the step most of the pixels of
    its own colour around it have; a thin dark line between two things belongs to the nearer one"""
    for _ in range(2):
        votes = np.zeros((steps,) + L.shape)
        for (_y, _x, l), (_y2, _x2, c) in zip(around(L, 3), around(colour, 3)):
            same = np.where((c == colour).all(-1), 6.0, 0.25)
            for k in range(steps):
                votes[k] += same * (l == k)
        L = votes.argmax(0)
    own, near = np.zeros(L.shape, int), L.copy()
    for (_y, _x, l), (_y2, _x2, c) in zip(around(L, 2), around(colour, 2)):
        own += ((c == colour).all(-1) & (l <= L))
        near = np.maximum(near, l)
    line = (own <= 10) & (colour[..., :3].astype(int).sum(-1) < 120)
    return whole(np.where(line, near, L), least)


def alone(frame, mask, tones=None):
    """the picture for the model of one thing cut out of its frame (mask), before a light ground. A dark thing in a dark room has
    no depth for the model; by itself and lit it has: tones {0xRRGGBB: grey 0 .. 255} repaints its colours"""
    f = np.asarray(frame).astype(int)
    c, out = f[..., 0] << 16 | f[..., 1] << 8 | f[..., 2], np.where(mask[..., None], f[..., :3], 225)
    for k, grey in (tones or {}).items():
        out[mask & (c == k)] = grey
    return Image.fromarray(out.astype(np.uint8))


def picture_levels(frames, depths, even=0.5, least=3, rim=0):
    """the steps of a picture (or of the frames of an animation, all of them one scale): frames RGBA [h][w][4], depths [h][w].
    even: 0 the model's own distances, 1 every step as large an area as the others"""
    frames = [np.asarray(f).astype(int) for f in frames]
    return things_levels(frames, [([f[..., 3] > 127 for f in frames], depths, 0, 7)], even, least, rim)


def things_levels(frames, things, even=0.5, least=3, rim=0):
    """the same for a picture of several things, each with its own depth maps and its own steps, so that one never sinks into
    another: things = [(a mask for each frame, a depth map for each frame, the farthest step, the nearest step)]. The masks of
    a frame do not overlap. A thing's depth maps may come from a picture of it alone(). least: as wide must a gap between two
    near things be (see whole). Make it the largest shift between two neighbours: a narrower gap closes in the right eye, and
    the edge of a thing is smeared over the place where it was. rim: for drawings with smooth edges (not pixel art): a thing takes
    so many pixels around it with it, or the pale half of its outline stays behind as a row of dots"""
    frames = [np.asarray(f).astype(int) for f in frames]
    whose, level = [np.zeros(f.shape[:2], int) for f in frames], [np.zeros(f.shape[:2], int) for f in frames]
    for number, (masks, depths, far, near) in enumerate(things):
        own = [np.where(m[..., None], f, 0) for f, m in zip(frames, masks)]
        for L, l, who, m in zip(level, steps_of(own, depths, even, near - far + 1), whose, masks):
            at = m | (number == 0)  # what is empty has the first thing's
            L[at], who[at] = l[at] + far, number
    out = []
    for L, f, who in zip(level, frames, whose):
        solid = f[..., 3] > 127
        for _ in range(12):  # beside the picture its edge goes on (what is empty moves with it)
            for _y, _x, (l, s) in ((y, x, (q[..., 0], q[..., 1])) for y, x, q in around(np.stack([L, solid], -1), 1)):
                take = ~solid & (s > 0)
                L, solid = np.where(take, l, L), solid | take
        L = sharp(L, np.concatenate([f, who[..., None]], -1), least=least)
        for _ in range(rim):
            near = np.max([l for _y, _x, l in around(L, 1)], 0)
            L = np.where(near >= L + 2, near, L)
        out.append(whole(L, least) if rim else L)
    return np.stack(out)


def steps_of(frames, depths, even, steps):
    """the depth maps of one thing as steps 0 .. steps - 1 (what is empty in its frames means nothing)"""
    D = [np.asarray(d).astype(float) for d in depths]
    for i in range(1, len(D)):  # a model gives each picture its own zero and scale: those of the first, where nothing changed
        same = (frames[i] == frames[0]).all(-1) & (frames[0][..., 3] > 127)
        if same.sum() > same.size * 0.05:
            x, y = D[i][same], D[0][same]
            k = np.clip((x * y).mean() - x.mean() * y.mean(), 1e-6, None) / max(x.var(), 1e-6)
            D[i] = D[i] * k + y.mean() - k * x.mean()
    if len(D) > 1:  # what stands still has one depth, or it would flicker
        F, A = np.stack(frames), np.stack(D)
        D = [np.where(F[i, ..., 3] > 127, ((F == F[i]).all(-1) * A).sum(0) / (F == F[i]).all(-1).sum(0), A[i]) for i in range(len(A))]
    v = np.concatenate([d[f[..., 3] > 127] for d, f in zip(D, frames)])
    lo, hi = np.percentile(v, 1), np.percentile(v, 99)
    ranks = np.percentile(v, np.linspace(0, 100, 201))
    out = []
    for d, f in zip(D, frames):
        t = (1 - even) * np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1) + even * np.interp(d, ranks + np.arange(201) * 1e-9, np.linspace(0, 1, 201))
        out.append(np.clip((t * steps).astype(int), 0, steps - 1))
    return out


def picture_table(work, pictures, path, name, comment, flat=None, **how):
    """all of it for pictures that need nothing special: pictures = {name: RGBA picture, or (picture, the scene as the player sees
    it)}. The depth maps stay in the folder work (delete it to make them again), and the steps to look at. flat: {name: [masks]}, what
    is flat in itself (a sign, the letters of a name) has one depth, or its letters would bend. how: for picture_levels"""
    work, scenes = Path(work), {}
    (work / "pictures").mkdir(parents=True, exist_ok=True)
    for k, v in pictures.items():
        pictures[k], scenes[k] = v if isinstance(v, tuple) else (v, v)
        scenes[k].convert("RGB").save(work / "pictures" / (k + ".png"))
    if not (work / "maps").exists():
        depth_maps(work / "pictures", work / "maps")
    out = []
    for k, im in pictures.items():
        depth = np.load(work / "maps" / (k + ".npy"))
        for mask in (flat or {}).get(k, ()):
            depth[mask] = np.median(depth[mask])
        L = picture_levels([im], [depth], **how)
        show_levels(work / (k + "_steps.png"), [im], L)
        out.append((k, L))
    write_c(path, name, out, comment + "\n   GENERATED by port/make_depth.py from iw3's depth maps: do not edit. */")


def show_levels(path, frames, L):
    """the pictures over their steps, to look at"""
    h, w = L.shape[1:]
    im = Image.new("RGB", (w * len(L), h * 2), (90, 0, 90))
    for i, (f, l) in enumerate(zip(frames, L)):
        f = Image.fromarray(np.asarray(f).astype(np.uint8), "RGBA")
        im.paste(f, (i * w, 0), f)
        im.paste(Image.fromarray((l * 36).astype(np.uint8)), (i * w, h))
    im.save(path)


def runs(L):
    L = L.reshape(-1)
    out = []
    cuts = np.flatnonzero(np.diff(L)) + 1
    for a, b in zip([0, *cuts], [*cuts, len(L)]):
        while a < b:
            k = min(b - a, 32)
            out.append((k - 1) << 3 | int(L[a]))
            a += k
    return out


def write_c(path, name, sheets, comment):
    """sheets: (name of the map or sheet, levels). The variable `name` is what Relief_heights reads"""
    out, table, total = [comment, '#include "platform/flash/port_hooks.h"', ""], [], 0
    for i, (key, L) in enumerate(sheets):
        r = runs(L)
        total += len(r)
        out.append("static const uint8_t %s_%d[] = { /* %s */" % (name, i, key))
        out += ["\t" + ",".join(map(str, r[j:j + 40])) + "," for j in range(0, len(r), 40)] + ["};"]
        table.append('\t{"%s", %d, %s_%d},' % (key, len(L), name, i))
    out += ["const ReliefRuns %s[] = {" % name, *table, "\t{NULL, 0, NULL},", "};", ""]
    Path(path).write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("%s: %d sheets, %d bytes" % (path, len(sheets), total))


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "depth":
        sys.exit(__doc__)
    depth_maps(sys.argv[2], sys.argv[3])
