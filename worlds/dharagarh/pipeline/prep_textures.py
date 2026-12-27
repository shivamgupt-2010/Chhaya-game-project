#!/usr/bin/env python3
"""Unpack ambientCG CC0 PBR zips into normalised Dharagarh layer folders.
Output: assets/textures/<layer>/{albedo,normal,rough,ao,height}.jpg
"""
import os, zipfile, shutil, io
from PIL import Image

ROOT = "/storage/emulated/0/DHARAGARH"
SRC = os.path.join(ROOT, "assets/textures/_zips")
DST = os.path.join(ROOT, "assets/textures")

# layer folder -> ambientCG asset id
LAYERS = {
    "sand": "Ground093C",
    "dry_earth": "Ground097",
    "rock_cliff": "Rock061",
    "gravel": "Ground054",
    "paving": "PavingStones149",
    "mossy_ground": "Ground037",
    "dirt_moss": "Ground068",
    "moss": "Moss002",
    "mossy_rock": "Rock064",
    "cobble": "PavingStones070",
    "wood": "Wood035",
    "bark": "Bark015",
    "fabric": "Fabric085",
}
MAPS = {
    "_Color.jpg": "albedo.jpg",
    "_NormalGL.jpg": "normal.jpg",
    "_Roughness.jpg": "rough.jpg",
    "_AmbientOcclusion.jpg": "ao.jpg",
    "_Displacement.jpg": "height.jpg",
    "_Opacity.jpg": "opacity.jpg",
}

def main():
    for layer, aid in LAYERS.items():
        out = os.path.join(DST, layer)
        os.makedirs(out, exist_ok=True)
        zips = [f for f in os.listdir(SRC) if f.startswith(aid + "_") and f.endswith(".zip")]
        if not zips:
            print("MISSING zip for", layer, aid)
            continue
        zp = os.path.join(SRC, zips[0])
        got = {}
        with zipfile.ZipFile(zp) as z:
            for n in z.namelist():
                for suf, target in MAPS.items():
                    if n.endswith(suf):
                        data = z.read(n)
                        im = Image.open(io.BytesIO(data))
                        # normalise size: hero 2K stays 2048, 1K stays 1024
                        im = im.convert("RGB")
                        if max(im.size) > 2048:
                            im.thumbnail((2048, 2048), Image.LANCZOS)
                        path = os.path.join(out, target)
                        im.save(path, quality=92, subsampling=0)
                        got[target] = im.size[0]
        print(f"{layer:14s} <- {aid:18s} {got}")

if __name__ == "__main__":
    main()
