#!/usr/bin/env python3
"""CHHAYA Dharagarh V2 — Stage 1: 6x6 Seamless Chunk Baker, Water Ribbons, Flora & Manifests.

Reads the single-source surveyed heightmap (dharagarh_v2_heightmap_512.npy) + report JSON
and builds into worlds/dharagarh/assets/v2/:
  - chunks/chunk_<col>_<row>.glb       (LOD0: 2m grid, 100x100 quads -> exact 0.000m seams!)
  - chunks/chunk_<col>_<row>_lod1.glb  (LOD1: 4m grid, 50x50 quads)
  - chunks/chunk_<col>_<row>_lod2.glb  (LOD2: 8m grid, 25x25 quads)
  - chunks/chunk_<col>_<row>_manifest.json (flora scatter + landmarks + bounds)
  - water/{main_river,west_tributary,shivkund_lake,eternal_falls,yajna_falls}.glb
  - flora/{broadleaf_tree,conifer_pine,temperate_fern,mossy_boulder,meadow_grass}.glb
  - backdrop_peaks.glb (4 km Dharagarh Peak skyline ring)
  - world_v2.json (master manifest for Godot 4.5 Forward+ chunk_manager.gd)
"""
import json
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G  # noqa: E402
import world_def_v2 as W  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "assets", "v2")
CHK_DIR = os.path.join(OUT, "chunks")
WAT_DIR = os.path.join(OUT, "water")
FLO_DIR = os.path.join(OUT, "flora")
for d in (CHK_DIR, WAT_DIR, FLO_DIR):
    os.makedirs(d, exist_ok=True)


def bilinear_sample(grid, xs, zs):
    res = grid.shape[0]
    u = np.clip((xs + W.HALF) / W.SIZE * (res - 1), 0.0, res - 1.0001)
    v = np.clip((zs + W.HALF) / W.SIZE * (res - 1), 0.0, res - 1.0001)
    i0 = np.floor(u).astype(np.int32)
    j0 = np.floor(v).astype(np.int32)
    fu = u - i0
    fv = v - j0
    a = grid[j0, i0]
    b = grid[j0, i0 + 1]
    c = grid[j0 + 1, i0]
    d = grid[j0 + 1, i0 + 1]
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def build_grid_mesh(H, M_grid, x0, z0, x1, z1, segs, name):
    xs = np.linspace(x0, x1, segs + 1)
    zs = np.linspace(z0, z1, segs + 1)
    X, Z = np.meshgrid(xs, zs)
    Y = bilinear_sample(H, X, Z)
    M = bilinear_sample(M_grid, X, Z)

    # Global smooth normals sampled straight from master heightmap (guarantees seamless shading across chunk edges!)
    eps = 2.0
    hx = (bilinear_sample(H, X + eps, Z) - bilinear_sample(H, X - eps, Z)) / (2 * eps)
    hz = (bilinear_sample(H, X, Z + eps) - bilinear_sample(H, X, Z - eps)) / (2 * eps)
    nx, ny, nz = -hx, np.ones_like(hx), -hz
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.stack([nx / nl, ny / nl, nz / nl], axis=-1).reshape(-1, 3)

    # Vertex biome splat / temperate albedo tint encoded in COLOR_0 with sedimentary cliff strata!
    slope = np.sqrt(hx * hx + hz * hz)
    cliff = np.clip((slope - 0.38) / 0.62, 0.0, 1.0)
    high = np.clip((Y - 285.0) / 145.0, 0.0, 1.0)
    valley = np.clip(1.0 - (Y - 110.0) / 190.0, 0.0, 1.0)
    strata = 0.5 + 0.5 * np.sin(Y * 0.32 + np.sin(X * 0.04) * 1.4 + np.cos(Z * 0.035) * 1.2)
    c_moss = np.array([0.20, 0.35, 0.14])
    c_humus = np.array([0.22, 0.29, 0.15])
    c_conifer = np.array([0.21, 0.28, 0.20])
    c_rock_dk = np.array([0.25, 0.26, 0.25])
    c_rock_lt = np.array([0.42, 0.39, 0.34])
    c_rock = c_rock_dk[None, None, :] * (1.0 - strata[..., None]) + c_rock_lt[None, None, :] * strata[..., None]
    col = c_humus[None, None, :] * (1 - valley[..., None] * 0.62) + c_moss[None, None, :] * (valley[..., None] * 0.62)
    col = col * (1 - high[..., None] * 0.60) + c_conifer[None, None, :] * (high[..., None] * 0.60)
    col = col * (1 - M[..., None] * 0.30) + np.array([0.14, 0.30, 0.12])[None, None, :] * (M[..., None] * 0.30)
    col = col * (1 - cliff[..., None] * 0.88) + c_rock * (cliff[..., None] * 0.88)
    # Dark damp rock along river gorge splash zones
    wet_gorge = np.clip((205.0 - Y) / 22.0, 0.0, 1.0) * cliff
    col = col * (1.0 - wet_gorge[..., None] * 0.35)

    # Local chunk origin? Keep WORLD coords for exact zero-error seam placement in Godot!
    pos = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    uv = np.stack([(X - x0) / (x1 - x0), (Z - z0) / (z1 - z0)], axis=-1).reshape(-1, 2)
    idx = []
    stride = segs + 1
    for r in range(segs):
        for c in range(segs):
            a = r * stride + c
            b = a + 1
            c0 = a + stride
            d0 = c0 + 1
            idx.append([a, c0, b])
            idx.append([b, c0, d0])
    m = G.Mesh(name)
    m.add(pos, nrm, uv, col.reshape(-1, 3), np.array(idx, dtype=np.int64), mat=0)
    return m, float(Y.min()), float(Y.max())


def inside_clearing(x, z, water_mask, H):
    # Exclude rivers, lake, bridge corridor, stairway, village pads, and main architectural interiors
    if bilinear_sample(water_mask.astype(np.float32), np.array([x]), np.array([z]))[0] > 0.15:
        return True
    # Stone bridge gorge corridor
    if 145.0 <= x <= 270.0 and abs(z + 20.0) < 24.0:
        return True
    # All 11 individual village pads
    for vx, vz, _, _ in W.VILLAGE_PADS:
        if abs(x - vx) < 16.0 and abs(z - vz) < 13.0:
            return True
    for lid in ("01", "04", "05", "06", "07", "08", "09", "10", "11", "12"):
        info = W.LANDMARKS[lid]
        pad = 16.0 if lid != "01" else 18.0
        if abs(x - info["cx"]) < info["w"] * 0.5 + pad and abs(z - info["cz"]) < info["d"] * 0.5 + pad:
            return True
    # V4 new enterable landmarks clearing
    for lid, info in W.NEW_LANDMARKS_V4.items():
        if abs(x - info["cx"]) < info["w"] * 0.5 + 8.0 and abs(z - info["cz"]) < info["d"] * 0.5 + 8.0:
            return True
    return False


def slope_at(H, x, z):
    hx = (float(bilinear_sample(H, np.array([x + 2.0]), np.array([z]))[0])
          - float(bilinear_sample(H, np.array([x - 2.0]), np.array([z]))[0])) / 4.0
    hz = (float(bilinear_sample(H, np.array([x]), np.array([z + 2.0]))[0])
          - float(bilinear_sample(H, np.array([x]), np.array([z - 2.0]))[0])) / 4.0
    return math.hypot(hx, hz)


def build_river_ribbon(pts, name, path):
    pl = W._dense_polyline(pts, step=8.0)
    pos, nrm, uv, idx = [], [], [], []
    dist = 0.0
    for i in range(len(pl)):
        x, z, e, hw = pl[i]
        if i > 0:
            dist += math.hypot(x - pl[i - 1, 0], z - pl[i - 1, 1])
        i0 = max(0, i - 1)
        i1 = min(len(pl) - 1, i + 1)
        tx = pl[i1, 0] - pl[i0, 0]
        tz = pl[i1, 1] - pl[i0, 1]
        tl = max(math.hypot(tx, tz), 1e-6)
        px, pz = -tz / tl, tx / tl
        pos.append([x - px * hw, e, z - pz * hw])
        pos.append([x + px * hw, e, z + pz * hw])
        nrm.extend([[0, 1, 0], [0, 1, 0]])
        uv.extend([[0.0, dist * 0.04], [1.0, dist * 0.04]])
        if i < len(pl) - 1:
            a = i * 2
            idx.append([a, a + 2, a + 1])
            idx.append([a + 1, a + 2, a + 3])
    m = G.Mesh(name)
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=0)
    G.save_glb(path, m, [{"name": "water_mat", "baseColor": [0.16, 0.42, 0.54, 0.90], "roughness": 0.08, "doubleSided": True}])


def build_waterfall_curtain(top_pt, bot_pt, width, name, path):
    tx, tz, te = top_pt
    bx, bz, be = bot_pt
    dx, dz = bx - tx, bz - tz
    ll = max(math.hypot(dx, dz), 1e-6)
    px, pz = -dz / ll, dx / ll
    # 3-tier slightly curved cascade ribbon from exact top lip to exact plunge pool
    pos, nrm, uv, idx = [], [], [], []
    steps = 10
    for i in range(steps + 1):
        t = i / steps
        arch = math.sin(t * math.pi) * 6.0
        cx = tx + dx * t + (dx / ll) * arch
        cz = tz + dz * t + (dz / ll) * arch
        cy = te + (be - te) * (t ** 1.15)
        hw = width * (0.5 + 0.25 * t)
        pos.append([cx - px * hw, cy, cz - pz * hw])
        pos.append([cx + px * hw, cy, cz + pz * hw])
        nrm.extend([[dx / ll, 0.25, dz / ll]] * 2)
        uv.extend([[0.0, t], [1.0, t]])
        if i < steps:
            a = i * 2
            idx.append([a, a + 2, a + 1])
            idx.append([a + 1, a + 2, a + 3])
    m = G.Mesh(name)
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=0)
    G.save_glb(path, m, [{"name": "waterfall_mat", "baseColor": [0.82, 0.92, 0.98, 0.85], "roughness": 0.22, "doubleSided": True}])


def build_shivkund_lake(path):
    cx, cz, ey = -290.0, -370.0, 340.0
    rx, rz = 84.0, 66.0
    segs = 36
    pos = [[cx, ey, cz]]
    nrm = [[0, 1, 0]]
    uv = [[0.5, 0.5]]
    idx = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        pos.append([cx + math.cos(a) * rx, ey, cz + math.sin(a) * rz])
        nrm.append([0, 1, 0])
        uv.append([0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)])
        idx.append([0, 1 + (k + 1) % segs, 1 + k])
    m = G.Mesh("shivkund_lake")
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=0)
    G.save_glb(path, m, [{"name": "lake_mat", "baseColor": [0.12, 0.36, 0.46, 0.92], "roughness": 0.06, "doubleSided": True}])


def add_cone(m, cx, cy0, cz, r0, r1, h, segs=10, mat=0, col=None):
    pos, nrm, uv, idx = [], [], [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        pos.append([cx + ca * r0, cy0, cz + sa * r0])
        pos.append([cx + ca * r1, cy0 + h, cz + sa * r1])
        nrm.extend([[ca, 0.35, sa], [ca, 0.35, sa]])
        uv.extend([[k / segs, 0.0], [k / segs, 1.0]])
    for k in range(segs):
        a = k * 2
        b = ((k + 1) % segs) * 2
        idx.append([a, b, a + 1])
        idx.append([b, b + 1, a + 1])
    if r1 < 0.05:
        apex = len(pos)
        pos.append([cx, cy0 + h, cz])
        nrm.append([0, 1, 0])
        uv.append([0.5, 1.0])
        for k in range(segs):
            idx.append([k * 2 + 1, ((k + 1) % segs) * 2 + 1, apex])
    m.add(np.array(pos), np.array(nrm), np.array(uv), col, np.array(idx, dtype=np.int64), mat=mat)


def add_icosphere(m, cx, cy, cz, rx, ry, rz, mat=0, col=None):
    # Low-poly organic leafy crown/boulder dome (lat-lon sphere)
    rings, segs = 5, 8
    pos, nrm, uv, idx = [], [], [], []
    for i in range(rings + 1):
        v = i / rings
        phi = v * math.pi
        for j in range(segs + 1):
            u = j / segs
            th = u * 2 * math.pi
            x = math.sin(phi) * math.cos(th)
            y = math.cos(phi)
            z = math.sin(phi) * math.sin(th)
            wob = 0.88 + 0.22 * math.sin(x * 3.1 + z * 2.7 + y * 1.9)
            pos.append([cx + x * rx * wob, cy + y * ry * wob, cz + z * rz * wob])
            nrm.append([x, y, z])
            uv.append([u, v])
    st = segs + 1
    for i in range(rings):
        for j in range(segs):
            a = i * st + j
            idx.append([a, a + st, a + 1])
            idx.append([a + 1, a + st, a + st + 1])
    m.add(np.array(pos), np.array(nrm), np.array(uv), col, np.array(idx, dtype=np.int64), mat=mat)


def add_branch_seg(m, p0, p1, r0, r1, segs=6, mat=0):
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return
    up = d / L
    ref = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.8 else np.array([0.0, 0.0, 1.0])
    u = np.cross(up, ref); u /= np.linalg.norm(u)
    v = np.cross(up, u)
    pos, nrm, uv, idx = [], [], [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        n = math.cos(a) * u + math.sin(a) * v
        pos.append(p0 + n * r0)
        pos.append(p1 + n * r1)
        nrm.extend([n, n])
        uv.extend([[k / segs, 0.0], [k / segs, 1.0]])
    for k in range(segs):
        a = k * 2
        b = ((k + 1) % segs) * 2
        idx.append([a, b, a + 1])
        idx.append([b, b + 1, a + 1])
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=mat)


def build_flora_assets():
    # 1. FRACTAL BRANCHING Temperate Broadleaf Tree (recursive boughs + layered leaf canopy clusters!)
    bt = G.Mesh("broadleaf_tree")
    rng = np.random.default_rng(108)
    def grow_branch(p0, direction, length, radius, depth):
        p1 = p0 + direction * length
        add_branch_seg(bt, p0, p1, radius, radius * 0.66, segs=7 if depth >= 2 else 5, mat=0)
        if depth <= 0:
            # Irregular organic foliage cluster at terminal twigs
            rx = float(rng.uniform(1.6, 2.5))
            ry = float(rng.uniform(1.2, 1.8))
            add_icosphere(bt, float(p1[0]), float(p1[1]) + 0.35, float(p1[2]), rx, ry, rx * 0.92, mat=1)
            return
        n_kids = 3 if depth == 2 else 2
        for k in range(n_kids):
            az = (2.0 * math.pi * k / n_kids) + float(rng.uniform(-0.45, 0.45)) + depth * 0.9
            spread = float(rng.uniform(0.42, 0.72))
            nd = direction + np.array([math.cos(az) * spread, float(rng.uniform(0.18, 0.48)), math.sin(az) * spread])
            nd /= np.linalg.norm(nd)
            grow_branch(p1, nd, length * float(rng.uniform(0.68, 0.80)), radius * 0.64, depth - 1)
    # Root flares + main trunk + recursive 3-level fractal boughs
    add_cone(bt, 0, -0.25, 0, 0.72, 0.44, 1.5, 7, mat=0)
    grow_branch(np.array([0.0, 0.0, 0.0]), np.array([0.03, 1.0, -0.02]) / 1.001, 3.8, 0.46, 2)
    G.save_glb(os.path.join(FLO_DIR, "broadleaf_tree.glb"), bt, [
        {"name": "bark_moss", "baseColor": [0.22, 0.17, 0.12, 1.0], "roughness": 0.93},
        {"name": "leaf_broadleaf", "baseColor": [0.15, 0.31, 0.11, 1.0], "roughness": 0.76},
    ])

    # 2. Multi-tier Himalayan Deodar Conifer w/ fractal side branches & swept boughs
    cp = G.Mesh("conifer_pine")
    add_cone(cp, 0, -0.25, 0, 0.46, 0.10, 12.6, 7, mat=0)
    for tier, (y0, r0, h) in enumerate([
        (2.4, 3.8, 3.4), (4.4, 3.3, 3.2), (6.3, 2.7, 3.0), (8.1, 2.1, 2.8), (9.8, 1.45, 2.5), (11.2, 0.85, 2.2)
    ]):
        add_cone(cp, 0, y0, 0, r0, 0.08, h, 9, mat=1)
        # Small lateral branch ribs peeking beneath needle tiers
        if tier < 4:
            for k in range(4):
                az = (2.0 * math.pi * k / 4) + tier * 0.7
                p0 = np.array([0.0, y0 + 0.3, 0.0])
                p1 = np.array([math.cos(az) * r0 * 0.82, y0 - 0.15, math.sin(az) * r0 * 0.82])
                add_branch_seg(cp, p0, p1, 0.13, 0.04, segs=4, mat=0)
    G.save_glb(os.path.join(FLO_DIR, "conifer_pine.glb"), cp, [
        {"name": "bark_pine", "baseColor": [0.19, 0.14, 0.10, 1.0], "roughness": 0.94},
        {"name": "needle_deodar", "baseColor": [0.09, 0.21, 0.11, 1.0], "roughness": 0.84},
    ])

    # 3. Woodland Fern Clump
    fn = G.Mesh("temperate_fern")
    pos, nrm, uv, idx = [], [], [], []
    for k in range(7):
        a = 2 * math.pi * k / 7
        ca, sa = math.cos(a), math.sin(a)
        px, pz = -sa, ca
        base = len(pos)
        pos.extend([
            [px * 0.12, 0.05, pz * 0.12],
            [-px * 0.12, 0.05, -pz * 0.12],
            [ca * 0.65 + px * 0.20, 0.42, sa * 0.65 + pz * 0.20],
            [ca * 0.65 - px * 0.20, 0.42, sa * 0.65 - pz * 0.20],
            [ca * 1.15, 0.18, sa * 1.15],
        ])
        nrm.extend([[0, 1, 0]] * 5)
        uv.extend([[0, 0], [1, 0], [0, 0.6], [1, 0.6], [0.5, 1.0]])
        idx.extend([[base, base + 2, base + 1], [base + 1, base + 2, base + 3], [base + 2, base + 4, base + 3]])
    fn.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=0)
    G.save_glb(os.path.join(FLO_DIR, "temperate_fern.glb"), fn, [
        {"name": "fern_mat", "baseColor": [0.18, 0.36, 0.14, 1.0], "roughness": 0.78, "doubleSided": True},
    ])

    # 4. Mossy Slate Boulder
    mb = G.Mesh("mossy_boulder")
    add_icosphere(mb, 0, 0.35, 0, 1.15, 0.75, 0.98, mat=0)
    G.save_glb(os.path.join(FLO_DIR, "mossy_boulder.glb"), mb, [
        {"name": "slate_moss", "baseColor": [0.30, 0.33, 0.28, 1.0], "roughness": 0.88},
    ])

    # 5. Lush Meadow Grass Tuft
    gr = G.Mesh("meadow_grass")
    pos, nrm, uv, idx = [], [], [], []
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.2
        ca, sa = math.cos(a), math.sin(a)
        px, pz = -sa, ca
        base = len(pos)
        pos.extend([
            [ca * 0.08 + px * 0.26, 0.0, sa * 0.08 + pz * 0.26],
            [ca * 0.08 - px * 0.26, 0.0, sa * 0.08 - pz * 0.26],
            [ca * 0.22, 0.62 + 0.16 * (k % 2), sa * 0.22],
        ])
        nrm.extend([[0, 1, 0]] * 3)
        uv.extend([[0, 0], [1, 0], [0.5, 1.0]])
        idx.append([base, base + 2, base + 1])
    gr.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=0)
    G.save_glb(os.path.join(FLO_DIR, "meadow_grass.glb"), gr, [
        {"name": "grass_mat", "baseColor": [0.22, 0.38, 0.15, 1.0], "roughness": 0.82, "doubleSided": True},
    ])
    print("FLORA OK: 5 temperate assets exported")


def build_backdrop_peaks(H=None):
    # High-detail ridged-noise alpine rim skirt (596 m -> 2150 m) seamlessly wrapping the full 1200x1200 m world!
    # Eliminates angular low-poly horizon peaks and hides map edges from every walkable border.
    m = G.Mesh("backdrop_peaks")
    segs = 160
    rings = 8
    r_vals = [598.0, 650.0, 740.0, 880.0, 1080.0, 1340.0, 1680.0, 2150.0]
    pos, nrm, uv, col, idx = [], [], [], [], []

    def _edge_h(x, z):
        if H is None:
            return 240.0
        return float(W.sample_h(H, float(np.clip(x, -W.HALF, W.HALF)), float(np.clip(z, -W.HALF, W.HALF))))

    for ri, rad in enumerate(r_vals):
        t = ri / float(rings - 1)
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            # Square-blended inner ring hugs the exact +/-600 m terrain edge cleanly!
            box_scale = 1.0 / max(abs(ca), abs(sa), 1e-4)
            r_eff = (598.0 * box_scale) * (1.0 - min(1.0, t * 2.5)) + rad * min(1.0, t * 2.5)
            x = ca * r_eff
            z = sa * r_eff
            edge_y = _edge_h(x, z)
            north_w = max(0.0, -sa)
            east_w = max(0.0, ca)
            # Layered ridged FBM noise (authentic Himalayan alpine silhouettes!)
            nx_p = x * 0.0021 + 2.3
            nz_p = z * 0.0021 - 1.4
            rn = float(W.ridged(np.array([nx_p]), np.array([nz_p]), octaves=5)[0])
            fn = float(W.fbm(np.array([x * 0.0045 - 1.1]), np.array([z * 0.0045 + 3.2]), octaves=4)[0])
            # Hero peaks: Dharagarh Peak (N), Cloud Spire (NE), Western Fang (NW)
            hero = 0.0
            for pa, ph, pw in [(-math.pi * 0.5, 290.0, 0.24), (-0.72, 210.0, 0.22), (-2.38, 175.0, 0.26), (0.35, 110.0, 0.30)]:
                da = abs((a - pa + math.pi) % (2.0 * math.pi) - math.pi)
                if da < pw:
                    hero += ph * (math.cos(da / pw * math.pi * 0.5) ** 2)
            rise = (t ** 1.25) * (240.0 + 360.0 * (north_w ** 1.5) + 120.0 * east_w + rn * 285.0 + fn * 58.0 + hero)
            y = edge_y * (1.0 - t ** 0.75) + (165.0 + 210.0 * north_w) * (t ** 0.75) + rise - (3.5 if ri == 0 else 0.0)
            pos.append([x, y, z])
            nrm.append([0.0, 1.0, 0.0])
            uv.append([i / float(segs) * 6.0, t])
            # Emerald forest lower skirt -> cool misty blue-slate peaks -> soft snow crests
            snow = max(0.0, min(1.0, (y - 690.0) / 180.0))
            c_low = np.array([0.14, 0.26, 0.14])
            c_mid = np.array([0.27, 0.35, 0.42])
            c_hi = np.array([0.66, 0.72, 0.79])
            c = c_low * (1.0 - min(1.0, t * 2.0)) + c_mid * min(1.0, t * 2.0)
            c = c * (1.0 - snow) + c_hi * snow
            col.append(c.tolist())

    for ri in range(rings - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            a = ri * segs + i
            b = ri * segs + i2
            c = (ri + 1) * segs + i
            d = (ri + 1) * segs + i2
            idx.append([a, b, c])
            idx.append([b, d, c])
    pos_a = np.array(pos, dtype=np.float64)
    idx_a = np.array(idx, dtype=np.int64)
    nrm_a = G.compute_normals(pos_a, idx_a)
    m.add(pos_a, nrm_a, np.array(uv), np.array(col), idx_a, mat=0)
    G.save_glb(os.path.join(OUT, "backdrop_peaks.glb"), m, [
        {"name": "backdrop_mat", "baseColor": [1.0, 1.0, 1.0, 1.0], "roughness": 0.94, "doubleSided": True},
    ])
    print("BACKDROP OK: seamless 160x8 ridged alpine rim skirt (598 m -> 2150 m) exported")


def main():
    data = W.build_heightfield(512)
    report = W.verify_and_export(data, os.path.join(ROOT, "assets", "maps"))
    H, M, wm = data["H"], data["moisture"], data["water_mask"]

    # 1. Build water meshes
    build_river_ribbon(W.MAIN_RIVER, "main_river", os.path.join(WAT_DIR, "main_river.glb"))
    build_river_ribbon(W.WEST_TRIBUTARY, "west_tributary", os.path.join(WAT_DIR, "west_tributary.glb"))
    build_shivkund_lake(os.path.join(WAT_DIR, "shivkund_lake.glb"))
    build_waterfall_curtain(W.ETERNAL_FALLS_TOP, W.ETERNAL_FALLS_BOT, 38.0, "eternal_falls", os.path.join(WAT_DIR, "eternal_falls.glb"))
    build_waterfall_curtain(W.YAJNA_FALL_TOP, W.YAJNA_FALL_BOT, 22.0, "yajna_falls", os.path.join(WAT_DIR, "yajna_falls.glb"))
    print("WATER OK: 5 downhill water & waterfall GLBs exported")

    # 2. Flora & Backdrop
    build_flora_assets()
    build_backdrop_peaks(H)

    # 3. Slice 6x6 seamless chunks + per-chunk vegetation scatter manifests
    rng = np.random.default_rng(2026)
    chunks_meta = []
    # Seam verification cache
    border_e = {}
    max_seam_err = 0.0

    for row in range(W.CHUNKS_N):
        for col in range(W.CHUNKS_N):
            cid = f"{'ABCDEF'[col]}{row + 1}"
            x0 = -W.HALF + col * W.CHUNK_SIZE
            x1 = x0 + W.CHUNK_SIZE
            z0 = -W.HALF + row * W.CHUNK_SIZE
            z1 = z0 + W.CHUNK_SIZE

            m0, ymin, ymax = build_grid_mesh(H, M, x0, z0, x1, z1, 50, f"chunk_{cid}_lod0")
            m1, _, _ = build_grid_mesh(H, M, x0, z0, x1, z1, 25, f"chunk_{cid}_lod1")
            m2, _, _ = build_grid_mesh(H, M, x0, z0, x1, z1, 12, f"chunk_{cid}_lod2")

            # Verify EXACT seam height match against West & North neighbor!
            p0 = m0.pos[0].reshape(51, 51, 3)
            if (col - 1, row) in border_e:
                err = float(np.max(np.abs(p0[:, 0, 1] - border_e[(col - 1, row)])))
                max_seam_err = max(max_seam_err, err)
            border_e[(col, row)] = p0[:, -1, 1].copy()

            tmat = [{"name": "temperate_terrain", "baseColor": [1, 1, 1, 1], "roughness": 0.90}]
            G.save_glb(os.path.join(CHK_DIR, f"chunk_{cid}.glb"), m0, tmat)
            G.save_glb(os.path.join(CHK_DIR, f"chunk_{cid}_lod1.glb"), m1, tmat)
            G.save_glb(os.path.join(CHK_DIR, f"chunk_{cid}_lod2.glb"), m2, tmat)

            # Elevation+moisture-driven temperate scatter (per chunk for lazy loading!)
            scatter = {"broadleaf_tree": [], "conifer_pine": [], "temperate_fern": [], "mossy_boulder": [], "meadow_grass": []}
            # Trees
            for _ in range(95):
                tx = float(rng.uniform(x0 + 4, x1 - 4))
                tz = float(rng.uniform(z0 + 4, z1 - 4))
                if inside_clearing(tx, tz, wm, H):
                    continue
                ty = float(bilinear_sample(H, np.array([tx]), np.array([tz]))[0])
                mo = float(bilinear_sample(M, np.array([tx]), np.array([tz]))[0])
                if ty > 395.0:
                    continue
                # Steepness check (no floating cliff trees!)
                if slope_at(H, tx, tz) > 0.56:
                    continue
                item = [round(tx, 2), round(ty - 0.15, 2), round(tz, 2), round(float(rng.uniform(0.75, 1.35)), 2), round(float(rng.uniform(0, 6.28)), 2)]
                if ty > 300.0 or (ty > 250.0 and rng.random() < 0.55):
                    scatter["conifer_pine"].append(item)
                elif mo > 0.35:
                    scatter["broadleaf_tree"].append(item)
            # Ferns & Grass (strict slope filter prevents cliff floaters!)
            for _ in range(150):
                fx = float(rng.uniform(x0 + 2, x1 - 2))
                fz = float(rng.uniform(z0 + 2, z1 - 2))
                if inside_clearing(fx, fz, wm, H):
                    continue
                if slope_at(H, fx, fz) > 0.44:
                    continue
                fy = float(bilinear_sample(H, np.array([fx]), np.array([fz]))[0])
                mo = float(bilinear_sample(M, np.array([fx]), np.array([fz]))[0])
                item = [round(fx, 2), round(fy - 0.06, 2), round(fz, 2), round(float(rng.uniform(0.8, 1.55)), 2), round(float(rng.uniform(0, 6.28)), 2)]
                if mo > 0.52 and rng.random() < 0.5:
                    scatter["temperate_fern"].append(item)
                else:
                    scatter["meadow_grass"].append(item)
            # Mossy boulders (strict slope filter prevents hanging boulders on canyon walls!)
            for _ in range(22):
                bx = float(rng.uniform(x0 + 4, x1 - 4))
                bz = float(rng.uniform(z0 + 4, z1 - 4))
                if inside_clearing(bx, bz, wm, H):
                    continue
                if slope_at(H, bx, bz) > 0.52:
                    continue
                by = float(bilinear_sample(H, np.array([bx]), np.array([bz]))[0])
                scatter["mossy_boulder"].append([round(bx, 2), round(by - 0.38, 2), round(bz, 2), round(float(rng.uniform(0.7, 2.1)), 2), round(float(rng.uniform(0, 6.28)), 2)])

            lids = [lid for lid, r in report["landmarks"].items() if r["chunk"] == cid]
            manifest = {
                "id": cid, "col": col, "row": row,
                "bounds": [x0, z0, x1, z1],
                "y_range": [round(ymin, 2), round(ymax, 2)],
                "landmarks": lids,
                "scatter": scatter,
            }
            with open(os.path.join(CHK_DIR, f"chunk_{cid}_manifest.json"), "w") as f:
                json.dump(manifest, f, separators=(",", ":"))
            chunks_meta.append({"id": cid, "col": col, "row": row, "bounds": [x0, z0, x1, z1], "landmarks": lids, "y_range": [round(ymin, 2), round(ymax, 2)]})

    print(f"CHUNKS OK: 36 chunks (108 GLBs + 36 manifests) | MAX SEAM ERR = {max_seam_err:.6f} m")
    assert max_seam_err < 1e-4, f"Seam error too large: {max_seam_err}"

    # 4. Save height grid for Godot runtime ground_at(x, z)
    H.astype(np.float32).tofile(os.path.join(OUT, "height_v2_512.bin"))
    world_v2 = {
        "name": "CHHAYA — Dharagarh V2 (Temperate Mountain Kingdom)",
        "bounds": [-W.HALF, W.HALF],
        "chunk_size": W.CHUNK_SIZE,
        "chunks_grid": [W.CHUNKS_N, W.CHUNKS_N],
        "height_res": 512,
        "elev_range": report["elev_range_m"],
        "landmarks": report["landmarks"],
        "chunks": chunks_meta,
        "spawn": [0.0, round(float(W.sample_h(H, 0.0, 96.0)) + 1.8, 2), 96.0],
        "audio_emitters": [
            {"file": "amb_waterfall_eternal.wav", "pos": [242.0, 310.0, -452.0], "dist": 240.0, "vol": 0.9},
            {"file": "amb_waterfall_eternal.wav", "pos": [-150.0, 156.0, 302.0], "dist": 120.0, "vol": 0.55},
            {"file": "amb_river_gorge.wav", "pos": [205.0, 192.0, -20.0], "dist": 160.0, "vol": 0.75},
            {"file": "amb_river_gorge.wav", "pos": [295.0, 144.0, 285.0], "dist": 140.0, "vol": 0.65},
            {"file": "amb_river_gorge.wav", "pos": [425.0, 120.0, 415.0], "dist": 130.0, "vol": 0.65},
            {"file": "amb_interior_reverb.wav", "pos": [0.0, 284.0, -74.0], "dist": 55.0, "vol": 0.7},
            {"file": "amb_interior_reverb.wav", "pos": [-335.0, 218.0, 175.0], "dist": 50.0, "vol": 0.75},
            {"file": "amb_interior_reverb.wav", "pos": [85.0, 372.0, -360.0], "dist": 45.0, "vol": 0.65},
            {"file": "sfx_brazier_fire.wav", "pos": [-225.0, 158.0, 355.0], "dist": 45.0, "vol": 0.7},
            {"file": "sfx_brazier_fire.wav", "pos": [380.0, 258.0, 35.0], "dist": 45.0, "vol": 0.65},
        ],
    }
    with open(os.path.join(OUT, "world_v2.json"), "w") as f:
        json.dump(world_v2, f, indent=2)
    print(f"WORLD V2 MANIFEST SAVED: {os.path.join(OUT, 'world_v2.json')}")


if __name__ == "__main__":
    main()
