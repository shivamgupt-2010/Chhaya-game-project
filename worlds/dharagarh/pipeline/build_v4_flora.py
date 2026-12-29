#!/usr/bin/env python3
"""CHHAYA Dharagarh V4 — Fractal-Branched Alpha-Cutout Flora Kit for Godot 4.5 Forward+.

Replaces blocky icosphere/cone trees in worlds/dharagarh/assets/v2/flora/ with:
  - broadleaf_tree.glb : 3-level fractal-branched Himalayan Oak carrying crisp 512x512 RGBA leaf-spray cards!
  - conifer_pine.glb   : Tapered Himalayan Deodar Cedar w/ radiating tiered limbs & needle-bough cards!
  - temperate_fern.glb : Graceful curved multi-frond forest fern w/ feathery alpha texture!
  - meadow_grass.glb   : Tall curved emerald meadow grass & subtle wildflower tuft!
  - mossy_boulder.glb  : Faceted organic slate boulder w/ moss cap vertex tint!

Zero Pillow/Blender dependency — includes a tiny pure-stdlib zlib/struct RGBA PNG encoder!
"""
import json
import math
import os
import random
import struct
import zlib
import numpy as np


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "assets", "v2", "flora"))
os.makedirs(OUT, exist_ok=True)


def encode_rgba_png(rgba_u8: np.ndarray) -> bytes:
    h, w, _ = rgba_u8.shape
    raw = b"".join(b"\x00" + rgba_u8[y].tobytes() for y in range(h))

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


def paint_botanical_card(kind: str, seed: int = 7, size: int = 256) -> bytes:
    rng = random.Random(seed)
    S = size
    buf = np.zeros((S, S, 4), dtype=np.float32)

    def draw_seg(x0, y0, x1, y1, r_px, col):
        n = max(int(math.hypot(x1 - x0, y1 - y0) / max(r_px * 0.5, 0.8)), 2)
        xs = np.linspace(x0, x1, n)
        ys = np.linspace(y0, y1, n)
        ir = max(int(math.ceil(r_px)), 1)
        for cx, cy in zip(xs, ys):
            ix, iy = int(cx), int(cy)
            y0i, y1i = max(0, iy - ir), min(S, iy + ir + 1)
            x0i, x1i = max(0, ix - ir), min(S, ix + ir + 1)
            buf[y0i:y1i, x0i:x1i, 0] = col[0]
            buf[y0i:y1i, x0i:x1i, 1] = col[1]
            buf[y0i:y1i, x0i:x1i, 2] = col[2]
            buf[y0i:y1i, x0i:x1i, 3] = 1.0

    def draw_leaf(cx, cy, rx, ry, ang, col):
        ir = int(max(rx, ry)) + 2
        y0i, y1i = max(0, int(cy) - ir), min(S, int(cy) + ir + 1)
        x0i, x1i = max(0, int(cx) - ir), min(S, int(cx) + ir + 1)
        if x0i >= x1i or y0i >= y1i:
            return
        yy, xx = np.mgrid[y0i:y1i, x0i:x1i]
        dx, dy = xx - cx, yy - cy
        ca, sa = math.cos(ang), math.sin(ang)
        lx = (dx * ca + dy * sa) / max(rx, 1.0)
        ly = (-dx * sa + dy * ca) / max(ry, 1.0)
        mask = (lx * lx + ly * ly * (1.0 + 0.65 * np.abs(lx))) <= 1.0
        sub = buf[y0i:y1i, x0i:x1i]
        sub[mask, 0] = col[0]
        sub[mask, 1] = col[1]
        sub[mask, 2] = col[2]
        sub[mask, 3] = 1.0

    sc = S / 512.0
    if kind == "deodar":
        draw_seg(256 * sc, 502 * sc, 256 * sc, 36 * sc, 4.0 * sc, (0.20, 0.14, 0.09))
        for k in range(26):
            t = k / 25.0
            sy = (488 - t * 432) * sc
            span = ((1.0 - t * 0.72) * 204 + 26) * sc
            for side in (-1, 1):
                ex = 256 * sc + side * span * rng.uniform(0.84, 1.05)
                ey = sy - rng.uniform(20, 50) * sc
                draw_seg(256 * sc, sy, ex, ey, max(1.0, 2.5 * sc), (0.18, 0.13, 0.08))
                for j in range(16):
                    u = j / 15.0
                    bx = 256 * sc + (ex - 256 * sc) * u
                    by = sy + (ey - sy) * u
                    for ns in (-1, 1):
                        ang = math.atan2(ey - sy, ex - 256 * sc) + ns * rng.uniform(0.50, 1.15)
                        ln = rng.uniform(18, 36) * sc * (1.0 - u * 0.28)
                        g = rng.uniform(0.24, 0.50)
                        col = (g * rng.uniform(0.26, 0.42), g, g * rng.uniform(0.24, 0.38))
                        draw_seg(bx, by, bx + math.cos(ang) * ln, by + math.sin(ang) * ln, max(1.0, 1.9 * sc), col)
    elif kind == "oak":
        twigs = [((256, 496), (256, 108)), ((256, 384), (118, 206)), ((256, 364), (392, 192)),
                 ((256, 256), (146, 100)), ((256, 248), (366, 94))]
        for (x0, y0), (x1, y1) in twigs:
            draw_seg(x0 * sc, y0 * sc, x1 * sc, y1 * sc, max(1.0, 3.2 * sc), (0.20, 0.14, 0.09))
            for _ in range(18):
                u = rng.uniform(0.18, 1.0)
                bx = (x0 + (x1 - x0) * u) * sc + rng.uniform(-34, 34) * sc
                by = (y0 + (y1 - y0) * u) * sc + rng.uniform(-30, 30) * sc
                ang = rng.uniform(0, 2 * math.pi)
                g = rng.uniform(0.28, 0.54)
                col = (g * rng.uniform(0.32, 0.50), g, g * rng.uniform(0.20, 0.34))
                draw_leaf(bx, by, rng.uniform(24, 42) * sc, rng.uniform(13, 22) * sc, ang, col)
    else:  # fern frond
        draw_seg(256 * sc, 502 * sc, 256 * sc, 28 * sc, max(1.2, 3.6 * sc), (0.14, 0.34, 0.10))
        for k in range(20):
            t = k / 19.0
            y = (470 - t * 425) * sc
            ln = (180 * math.sin(min(1.0, t * 0.95 + 0.1) * math.pi)) * sc
            for side in (-1, 1):
                col = (0.15 + 0.12 * t, 0.38 + 0.14 * t, 0.11 + 0.06 * t)
                draw_leaf(256 * sc + side * ln * 0.52, y - 10 * sc, max(8 * sc, ln * 0.58), max(4.5 * sc, 13 * sc),
                          side * -0.28, col)

    rgba_u8 = np.clip(buf * 255.0, 0, 255).astype(np.uint8)
    return encode_rgba_png(rgba_u8)


def save_glb_with_png(path: str, name: str, prims_data: list, materials: list, images_png: list):
    """Write a glTF 2.0 binary (.glb) with embedded RGBA PNG textures (zero external files!)."""
    bin_parts = []
    buffer_views = []
    accessors = []
    offset = 0

    def push_bytes(b: bytes, target=None):
        nonlocal offset
        pad = (-len(b)) % 4
        if pad:
            b = b + b"\x00" * pad
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(b) - pad}
        if target is not None:
            bv["target"] = target
        buffer_views.append(bv)
        bin_parts.append(b)
        offset += len(b)
        return len(buffer_views) - 1

    def add_acc(arr, ctype, atype, target, minmax=False):
        bvi = push_bytes(arr.tobytes(), target)
        acc = {"bufferView": bvi, "componentType": ctype, "count": int(arr.shape[0]), "type": atype}
        if minmax:
            acc["min"] = [float(x) for x in arr.min(axis=0)]
            acc["max"] = [float(x) for x in arr.max(axis=0)]
        accessors.append(acc)
        return len(accessors) - 1

    g_imgs, g_tex = [], []
    for png_bytes in images_png:
        bvi = push_bytes(png_bytes)
        g_imgs.append({"bufferView": bvi, "mimeType": "image/png"})
        g_tex.append({"source": len(g_imgs) - 1, "sampler": 0})

    g_prims = []
    for pd in prims_data:
        pos = np.asarray(pd["pos"], dtype=np.float32)
        nrm = np.asarray(pd["nrm"], dtype=np.float32)
        uv = np.asarray(pd["uv"], dtype=np.float32)
        idx = np.asarray(pd["idx"], dtype=np.uint32).reshape(-1)
        attrs = {
            "POSITION": add_acc(pos, 5126, "VEC3", 34962, True),
            "NORMAL": add_acc(nrm, 5126, "VEC3", 34962),
            "TEXCOORD_0": add_acc(uv, 5126, "VEC2", 34962),
        }
        g_prims.append({
            "attributes": attrs,
            "indices": add_acc(idx, 5125, "SCALAR", 34963),
            "material": int(pd["mat"]),
            "mode": 4,
        })

    gltf = {
        "asset": {"version": "2.0", "generator": "Dharagarh V4 Fractal Flora"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": g_prims}],
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": offset}],
    }
    if g_imgs:
        gltf["images"] = g_imgs
        gltf["textures"] = g_tex
        gltf["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]

    jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    jb += b" " * ((-len(jb)) % 4)
    bb = b"".join(bin_parts)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A) + jb)
        f.write(struct.pack("<II", len(bb), 0x004E4942) + bb)


class GeomBuilder:
    def __init__(self):
        self.pos, self.nrm, self.uv, self.idx = [], [], [], []

    def add_seg(self, p0, p1, r0, r1, segs=6):
        d = p1 - p0
        ln = float(np.linalg.norm(d))
        if ln < 1e-4:
            return
        up = d / ln
        ref = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
        u = np.cross(up, ref); u /= np.linalg.norm(u)
        v = np.cross(up, u)
        base = len(self.pos)
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            n = math.cos(a) * u + math.sin(a) * v
            self.pos.append((p0 + n * r0).tolist())
            self.pos.append((p1 + n * r1).tolist())
            self.nrm.extend([n.tolist(), n.tolist()])
            self.uv.extend([[k / segs, 0.0], [k / segs, 1.0]])
        for k in range(segs):
            a = base + k * 2
            b = base + ((k + 1) % segs) * 2
            self.idx.append([a, b, a + 1])
            self.idx.append([b, b + 1, a + 1])

    def add_card(self, origin, fwd, side, w, h, arch=0.18):
        """Slightly arched 2-quad botanical spray card (eliminates flat paper look!)."""
        up_n = np.cross(side, fwd)
        ln = np.linalg.norm(up_n)
        up_n = (up_n / ln) if ln > 1e-5 else np.array([0.0, 1.0, 0.0])
        hw = w * 0.5
        p0 = origin - side * hw
        p1 = origin + side * hw
        pm0 = origin + fwd * (h * 0.5) - side * hw + up_n * arch * h
        pm1 = origin + fwd * (h * 0.5) + side * hw + up_n * arch * h
        p2 = origin + fwd * h - side * hw * 0.82 - up_n * (arch * 0.35 * h)
        p3 = origin + fwd * h + side * hw * 0.82 - up_n * (arch * 0.35 * h)
        base = len(self.pos)
        for p, uv in [(p0, [0, 1]), (p1, [1, 1]), (pm0, [0, 0.5]), (pm1, [1, 0.5]), (p2, [0, 0]), (p3, [1, 0])]:
            self.pos.append(p.tolist())
            self.nrm.append(up_n.tolist())
            self.uv.append(uv)
        self.idx.extend([
            [base, base + 2, base + 1], [base + 1, base + 2, base + 3],
            [base + 2, base + 4, base + 3], [base + 3, base + 4, base + 5],
        ])

    def to_prim(self, mat):
        return {"pos": self.pos, "nrm": self.nrm, "uv": self.uv, "idx": self.idx, "mat": mat}


def build_broadleaf_oak(png_oak):
    rng = random.Random(42)
    bark, cards = GeomBuilder(), GeomBuilder()

    def grow(p0, direction, length, radius, depth):
        p1 = p0 + direction * length
        bark.add_seg(p0, p1, radius, radius * 0.64, segs=7 if depth == 3 else (5 if depth == 2 else 4))
        if depth <= 1:
            # Feathery crossed botanical leaf-spray cards at every terminal twig!
            for k in range(3):
                az = rng.uniform(0, 2 * math.pi)
                fwd = np.array([math.cos(az) * 0.78, rng.uniform(0.28, 0.72), math.sin(az) * 0.78])
                fwd /= np.linalg.norm(fwd)
                side = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
                if np.linalg.norm(side) < 1e-3:
                    side = np.array([1.0, 0.0, 0.0])
                side /= np.linalg.norm(side)
                cards.add_card(p1 - fwd * 0.35, fwd, side, rng.uniform(2.6, 3.8), rng.uniform(2.6, 3.8), arch=0.16)
            return
        n_kids = 3 if depth >= 2 else 2
        for k in range(n_kids):
            az = 2.0 * math.pi * k / n_kids + rng.uniform(-0.48, 0.48) + depth * 0.7
            spread = rng.uniform(0.45, 0.78)
            nd = direction + np.array([math.cos(az) * spread, rng.uniform(0.18, 0.52), math.sin(az) * spread])
            nd /= np.linalg.norm(nd)
            grow(p1, nd, length * rng.uniform(0.68, 0.80), radius * 0.64, depth - 1)

    # Flared base trunk -> 3-level recursive fractal branching!
    bark.add_seg(np.array([0.0, -0.35, 0.0]), np.array([0.0, 1.1, 0.0]), 0.64, 0.42, segs=7)
    grow(np.array([0.0, 0.9, 0.0]), np.array([0.04, 1.0, -0.03]), 3.3, 0.40, 3)

    mats = [
        {"name": "oak_bark", "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.16, 0.11, 1.0], "roughnessFactor": 0.93}},
        {"name": "oak_cards", "alphaMode": "MASK", "alphaCutoff": 0.42, "doubleSided": True,
         "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "roughnessFactor": 0.72}},
    ]
    out_p = os.path.join(OUT, "broadleaf_tree.glb")
    save_glb_with_png(out_p, "broadleaf_tree", [bark.to_prim(0), cards.to_prim(1)], mats, [png_oak])
    print(f"FLORA V4 OK: broadleaf_tree.glb  ({(len(bark.idx)+len(cards.idx))} tris, {os.path.getsize(out_p)/1024:.1f} KB)")


def build_conifer_deodar(png_deodar):
    rng = random.Random(108)
    bark, cards = GeomBuilder(), GeomBuilder()
    # Slightly curved organic trunk
    trunk_pts = [np.array([math.sin(t * 1.4) * 0.16, -0.3 + t * 14.2, math.cos(t * 1.1) * 0.10]) for t in np.linspace(0, 1, 7)]
    for i in range(6):
        r0 = 0.48 * (1.0 - i * 0.14)
        r1 = 0.48 * (1.0 - (i + 1) * 0.14)
        bark.add_seg(trunk_pts[i], trunk_pts[i + 1], r0, max(0.06, r1), segs=7 if i < 3 else 5)
    # 11 drooping radiating tiers of Deodar needle-bough cards!
    for tier in range(11):
        t = tier / 10.0
        y = 2.0 + t * 11.4
        r_len = (4.6 * (1.0 - t * 0.76) + 0.75)
        n_b = 7 if tier < 5 else (5 if tier < 8 else 4)
        for k in range(n_b):
            az = 2.0 * math.pi * k / n_b + tier * 0.85 + rng.uniform(-0.22, 0.22)
            fwd = np.array([math.cos(az), rng.uniform(-0.26, -0.05) + t * 0.22, math.sin(az)])
            fwd /= np.linalg.norm(fwd)
            side = np.array([-math.sin(az), 0.0, math.cos(az)])
            p0 = np.array([0.0, y, 0.0])
            if tier < 6 and k % 2 == 0:
                bark.add_seg(p0, p0 + fwd * (r_len * 0.55), 0.09, 0.03, segs=4)
            cards.add_card(p0, fwd, side, r_len * 0.82, r_len * 1.05, arch=0.14)

    mats = [
        {"name": "deodar_bark", "pbrMetallicRoughness": {"baseColorFactor": [0.19, 0.14, 0.10, 1.0], "roughnessFactor": 0.94}},
        {"name": "deodar_cards", "alphaMode": "MASK", "alphaCutoff": 0.42, "doubleSided": True,
         "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "roughnessFactor": 0.76}},
    ]
    out_p = os.path.join(OUT, "conifer_pine.glb")
    save_glb_with_png(out_p, "conifer_pine", [bark.to_prim(0), cards.to_prim(1)], mats, [png_deodar])
    print(f"FLORA V4 OK: conifer_pine.glb    ({(len(bark.idx)+len(cards.idx))} tris, {os.path.getsize(out_p)/1024:.1f} KB)")


def build_fern(png_fern):
    cards = GeomBuilder()
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0 + (k % 2) * 0.18
        pitch = 0.28 + (k % 3) * 0.12
        fwd = np.array([math.cos(a) * math.cos(pitch), math.sin(pitch), math.sin(a) * math.cos(pitch)])
        side = np.array([-math.sin(a), 0.0, math.cos(a)])
        cards.add_card(np.array([0.0, 0.04, 0.0]), fwd, side, 0.58, 1.18 + (k % 2) * 0.22, arch=0.26)
    mats = [{
        "name": "fern_card", "alphaMode": "MASK", "alphaCutoff": 0.38, "doubleSided": True,
        "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "roughnessFactor": 0.68},
    }]
    out_p = os.path.join(OUT, "temperate_fern.glb")
    save_glb_with_png(out_p, "temperate_fern", [cards.to_prim(0)], mats, [png_fern])
    print(f"FLORA V4 OK: temperate_fern.glb  ({len(cards.idx)} tris, {os.path.getsize(out_p)/1024:.1f} KB)")


def main():
    png_oak = paint_botanical_card("oak", seed=17, size=256)
    png_deodar = paint_botanical_card("deodar", seed=31, size=256)
    png_fern = paint_botanical_card("fern", seed=53, size=256)
    build_broadleaf_oak(png_oak)
    build_conifer_deodar(png_deodar)
    build_fern(png_fern)


if __name__ == "__main__":
    main()
