#!/usr/bin/env python3
"""Build 2x2 foliage atlases for Jalmandal from the Shapespark low-poly plants kit .blend (packed PNG cards).
The .blend is read-only; PNG blocks are extracted in memory and composed into 1024x1024 atlases in assets/foliage/."""
import os, sys, numpy as np
from PIL import Image

ROOT = "/storage/emulated/0/JALMANDAL"
SRC = "/storage/emulated/0/Download/shapespark-low-poly-plants-kit-double-sided-for-baking.blend"
OUT = os.path.join(ROOT, "assets/foliage")
PREV = os.path.join(ROOT, "preview/shots/_sp_atlases.jpg")


def extract_pngs(path):
    d = open(path, "rb").read()
    out, i = [], 0
    while True:
        i = d.find(b"\x89PNG\r\n\x1a\n", i)
        if i < 0: break
        j = d.find(b"IEND\xaeB`\x82", i)
        if j < 0: break
        out.append(d[i:j + 8]); i = j + 8
    return out


def cell(im, size=512):
    """Resize an RGBA card to a square cell with premultiplied-alpha filtering (clean dark edges)."""
    im = im.convert("RGBA")
    a = np.asarray(im, dtype=np.float32) / 255.0
    rgb, al = a[..., :3] * a[..., 3:4], a[..., 3:4]
    def rs(x, mode):
        ch = [np.asarray(Image.fromarray(x[..., k], mode="F").resize((size, size), Image.LANCZOS)) for k in range(x.shape[-1])]
        return np.stack(ch, -1)
    rgb2, al2 = rs(rgb, "RGB"), rs(al, "L")
    al2 = np.clip(al2, 0, 1)
    rgb2 = np.clip(rgb2 / np.maximum(al2, 1e-4), 0, 1)
    o = np.concatenate([rgb2, al2], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), "RGBA")


def submit(im, bi, bc):
    """Boost saturation/value slightly so cards hold up under the cool blue-hour grade."""
    a = np.asarray(im, dtype=np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3]
    lum = rgb.mean(-1, keepdims=True)
    rgb = np.clip(lum + (rgb - lum) * 1.18, 0, 1) * bc
    rgb = np.clip(rgb ** 0.92, 0, 1)
    o = np.concatenate([rgb, al[..., None]], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), "RGBA")


def main():
    pngs = extract_pngs(SRC)
    imgs = [Image.open(__import__("io").BytesIO(b)) for b in pngs]
    assert len(imgs) == 21, len(imgs)
    sets = {
        "sp_branch": ([0, 1, 2, 3], 1.10),          # tree branch sprays with twigs
        "sp_canopy": ([4, 5, 6, 7], 1.24),          # dense leaf clusters / sprays
        "sp_shrub": ([15, 16, 17, 18], 1.16),       # whole flowering shrubs
        "sp_herb": ([19, 20, 11, 12], 1.20),        # tall herbs + daisy clusters
        "sp_grass": ([13, 14, 13, 14], 1.22),       # tall grass / reed blades
    }
    prev = []
    for name, (idx, bc) in sets.items():
        atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        for k, i in enumerate(idx):
            c = submit(cell(imgs[i]), 1.08, bc)
            atlas.alpha_composite(c, ((k % 2) * 512, (k // 2) * 512))
        p = os.path.join(OUT, name + ".png")
        atlas.save(p, optimize=True)
        print("  %s.png  cells=%s  size=%d KB" % (name, idx, os.path.getsize(p) // 1024))
        prev.append(atlas.convert("RGB").resize((384, 384), Image.LANCZOS))
    if os.path.isdir(os.path.dirname(PREV)):
        sheet = Image.new("RGB", (384 * len(prev), 384), (44, 52, 60))
        for k, im in enumerate(prev):
            sheet.paste(im, (k * 384, 0))
        sheet.save(PREV, quality=88)


if __name__ == "__main__":
    main()
