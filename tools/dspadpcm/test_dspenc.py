"""Test of tools/dspadpcm (the .dsp sound files of translated games): encodes test signals with dspenc,
decodes them here with the DSP's own formula and checks the quality and the file's saved decoder states
(every wave buffer of platform/3ds/media.c starts from one of them).

    python tools/dspadpcm/test_dspenc.py      (also run by tools/as2c/tests/run_tests.py)
"""
import array
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import port  # noqa: E402  (dspenc_tool)


def clamp16(v):
    return 32767 if v > 32767 else -32768 if v < -32768 else v


def read_dsp(path):
    b = Path(path).read_bytes()
    assert b[:4] == b"DSPA", "magic"
    version, rate, samples, channels, step, ctx_count, data_bytes = struct.unpack_from("<7I", b, 4)
    off = 32
    coefs = []
    for _ in range(channels):
        coefs.append(struct.unpack_from("<16h", b, off))
        off += 32
    ctxs = []
    for _ in range(channels):
        ctxs.append([struct.unpack_from("<Hhhh", b, off + 8 * k) for k in range(ctx_count)])
        off += 8 * ctx_count
    data = []
    for _ in range(channels):
        data.append(b[off:off + data_bytes])
        off += data_bytes
    assert off == len(b), "file length"
    return dict(version=version, rate=rate, samples=samples, channels=channels, step=step, coefs=coefs, ctxs=ctxs,
                data=data)


def decode(coefs, data, samples, check_ctx=None, step=64):
    """the DSP's decoding; check_ctx: the saved states must equal the decoder's state at their frame"""
    out = []
    h1 = h2 = 0
    for f in range(len(data) // 8):
        ps = data[f * 8]
        if check_ctx is not None and f % step == 0:
            index, hist0, hist1, pad = check_ctx[f // step]
            assert (index, hist0, hist1, pad) == (ps, h1, h2, 0), "saved state of frame %d: %r, decoder %r" % (
                f, (index, hist0, hist1, pad), (ps, h1, h2, 0))
        c1, c2 = coefs[(ps >> 4) * 2], coefs[(ps >> 4) * 2 + 1]
        scale = 1 << (ps & 15)
        for k in range(14):
            byte = data[f * 8 + 1 + k // 2]
            n = (byte >> 4) if k % 2 == 0 else (byte & 15)
            if n >= 8:
                n -= 16
            v = clamp16((((n * scale) << 11) + 1024 + c1 * h1 + c2 * h2) >> 11)
            h2, h1 = h1, v
            out.append(v)
    return out[:samples]


def snr(ref, got):
    sig = sum(x * x for x in ref)
    err = sum((a - b) ** 2 for a, b in zip(ref, got))
    if err == 0:
        return float("inf")
    return 10 * math.log10(sig / err) if sig else -float("inf")


def encode(channels_pcm, rate, tmp):
    channels = len(channels_pcm)
    n = len(channels_pcm[0])
    inter = array.array("h", [0] * (n * channels))
    for c, pcm in enumerate(channels_pcm):
        inter[c::channels] = array.array("h", pcm)
    raw, out = os.path.join(tmp, "in.raw"), os.path.join(tmp, "out.dsp")
    Path(raw).write_bytes(inter.tobytes())
    subprocess.run([str(port.dspenc_tool()), raw, str(channels), str(rate), out], check=True)
    return read_dsp(out)


def main():
    rate = 32728
    random.seed(1)
    sine = [int(12000 * math.sin(2 * math.pi * 440 * i / rate)) for i in range(rate)]
    sine2 = [int(9000 * math.sin(2 * math.pi * 660 * i / rate + 1)) for i in range(rate)]
    sweep = [int(10000 * math.sin(2 * math.pi * (100 + 4000 * i / rate) * i / rate)) for i in range(rate)]
    noise = [random.randint(-8000, 8000) for _ in range(rate // 4)]
    square = [32767 if (i // 40) % 2 else -32768 for i in range(5000)]
    cases = [  # name, channels, minimum SNR in dB (None: must be exact)
        ("sine 440", [sine], 70),          # measured 2026-11-23: 76.6
        ("stereo 440 / 660", [sine, sine2], 55),  # 60.3
        ("sweep 100-4100 Hz", [sweep], 40),  # 45.6
        ("white noise", [noise], 20),        # 24.5
        ("full-scale square", [square], 20),  # 25.7
        ("silence", [[0] * 3000], None),
        ("5 samples", [[100, 2000, -3000, 50, 0]], 20),  # 28.1
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, pcm, least in cases:
            try:
                d = encode(pcm, rate, tmp)
                assert d["version"] == 1 and d["rate"] == rate and d["samples"] == len(pcm[0]) and d["channels"] == len(pcm)
                worst = float("inf")
                for c in range(d["channels"]):
                    got = decode(d["coefs"][c], d["data"][c], d["samples"], d["ctxs"][c], d["step"])
                    s = snr(pcm[c], got)
                    worst = min(worst, s)
                    if least is None:
                        assert got == pcm[c], "not exact"
                    else:
                        assert s >= least, "SNR %.1f dB < %d" % (s, least)
                print("ok    dspadpcm %-20s %s" % (name, "exact" if worst == float("inf") else "SNR %.1f dB" % worst))
            except AssertionError as e:
                failed += 1
                print("FAIL  dspadpcm %-20s %s" % (name, e))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
