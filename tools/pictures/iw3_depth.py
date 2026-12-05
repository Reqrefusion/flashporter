# -*- coding: utf-8 -*-
"""iw3_depth.py <folder with .png> <folder for .npy>: the depth of every picture (near = large), as iw3's model sees it.

Run by tools/pictures/relief.py with iw3's own Python (it has torch), in iw3's nunif folder. Pixel art is enlarged four times without
smoothing first: at its own size the model sees noise, so large it sees trees, walls and stones."""
import os
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, os.getcwd())
from iw3.depth_model_factory import create_depth_model  # noqa: E402

SCALE = 4


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    model = create_depth_model(sys.argv[3] if len(sys.argv) > 3 else "Any_V2_L")
    model.load(gpu=0 if torch.cuda.is_available() else -1, resolution=518)
    files = sorted(src.glob("*.png"))
    for i, p in enumerate(files):
        im = Image.open(p).convert("RGB")
        d = model.infer(im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST), tta=True)
        d = torch.as_tensor(d).float().squeeze().cpu().numpy()
        np.save(out / (p.stem + ".npy"), np.asarray(Image.fromarray(d).resize(im.size, Image.BOX)).astype(np.float16))
        if i % 200 == 0:
            print("%d of %d" % (i, len(files)), flush=True)


main()
