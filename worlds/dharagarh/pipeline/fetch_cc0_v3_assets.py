#!/usr/bin/env python3
"""Fetch verified CC0 2K PBR textures, HDRIs & photogrammetry flora/rock models from Poly Haven API."""
import concurrent.futures
import json
import os
import sys
import urllib.request

UA = "CHHAYA-Dharagarh-V3/1.0"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/content/chhaya_work/cc0_v3"
for sub in ("textures", "hdris", "models"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

TEXTURES = [
    "mossy_stone_wall",
    "mossy_sandstone",
    "japanese_stone_wall",
    "cliff_side",
    "mossy_rock",
    "forest_floor",
    "leafy_grass",
    "ganges_river_pebbles",
    "roof_slates_03",
    "mossy_cobblestone",
]

HDRIS = [
    "drakensberg_solitary_mountain_puresky",
    "kloofendal_misty_morning_puresky",
]

MODELS = [
    "pine_tree_01",
    "fir_tree_01",
    "pine_sapling_medium",
    "fir_sapling_medium",
    "island_tree_01",
    "fern_02",
    "grass_medium_01",
    "shrub_02",
    "rock_moss_set_01",
    "boulder_01",
]


def _get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return json.loads(urllib.request.urlopen(req, timeout=25).read())


def _dl(url: str, dst: str):
    if os.path.exists(dst) and os.path.getsize(dst) > 100:
        return dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    return dst


def fetch_texture(aid: str):
    d = _get_json(f"https://api.polyhaven.com/files/{aid}")
    tdir = os.path.join(OUT, "textures", aid)
    got = []
    # Prefer 2k jpg/png maps: Diffuse, nor_gl, Rough (or arm), AO
    for slot, exts in [
        ("Diffuse", ("jpg", "png")),
        ("nor_gl", ("jpg", "png")),
        ("Rough", ("jpg", "png")),
        ("arm", ("jpg", "png")),
        ("AO", ("jpg", "png")),
    ]:
        if slot not in d:
            continue
        res_d = d[slot].get("2k") or d[slot].get("1k")
        if not res_d:
            continue
        for ext in exts:
            if ext in res_d:
                dst = os.path.join(tdir, f"{slot}.{ext}")
                _dl(res_d[ext]["url"], dst)
                got.append(slot)
                break
    return f"TEX OK: {aid} ({','.join(got)})"


def fetch_hdri(aid: str):
    d = _get_json(f"https://api.polyhaven.com/files/{aid}")
    res_d = d["hdri"].get("2k") or d["hdri"].get("1k")
    fmt = "hdr" if "hdr" in res_d else "exr"
    dst = os.path.join(OUT, "hdris", f"{aid}.{fmt}")
    _dl(res_d[fmt]["url"], dst)
    return f"HDRI OK: {aid} ({os.path.getsize(dst)/1048576:.2f} MB)"


def fetch_model(aid: str):
    d = _get_json(f"https://api.polyhaven.com/files/{aid}")
    mdir = os.path.join(OUT, "models", aid)
    g_root = d.get("gltf", {})
    res_d = g_root.get("1k") or g_root.get("2k")
    if not res_d or "gltf" not in res_d:
        return f"MODEL SKIP: {aid} (no gltf)"
    entry = res_d["gltf"]
    main_dst = os.path.join(mdir, f"{aid}.gltf")
    _dl(entry["url"], main_dst)
    inc = entry.get("include", {})
    for rel, info in inc.items():
        _dl(info["url"], os.path.join(mdir, rel))
    # Calculate total size
    tot = sum(os.path.getsize(os.path.join(r, fn)) for r, _, fns in os.walk(mdir) for fn in fns)
    return f"MODEL OK: {aid} ({len(inc)+1} files, {tot/1048576:.2f} MB)"


def main():
    tasks = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for aid in TEXTURES:
            tasks.append(ex.submit(fetch_texture, aid))
        for aid in HDRIS:
            tasks.append(ex.submit(fetch_hdri, aid))
        for aid in MODELS:
            tasks.append(ex.submit(fetch_model, aid))
        for fut in concurrent.futures.as_completed(tasks):
            try:
                print(fut.result(), flush=True)
            except Exception as e:
                print(f"FETCH ERR: {e}", flush=True)
    tot = sum(os.path.getsize(os.path.join(r, fn)) for r, _, fns in os.walk(OUT) for fn in fns)
    print(f"=== CC0 V3 FETCH COMPLETE: {tot/1048576:.1f} MB in {OUT} ===", flush=True)


if __name__ == "__main__":
    main()
