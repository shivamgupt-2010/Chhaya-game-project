#!/usr/bin/env python3
"""CHHAYA Dharagarh V4 — 14 New Enterable Exterior + Interior Architectures & Wayside Props.

Builds high-craft, bridge-grade modular GLBs (smooth arches, radial voussoirs, octagonal pillars,
double-tier Himalayan slate eaves, battered retaining foundations, walkable hollow interiors):
  1. shivkund_ghat_pavilion.glb    (B2: stepped bathing ghat + octagonal chhatri + diyas)
  2. eternal_falls_monastery.glb   (E1: cantilevered cliff monastery overlooking 153 m falls)
  3. northern_pass_gate.glb        (C1: arched stone pilgrimage torana gate + watch pylons)
  4. ravine_suspension_bridge.glb  (E2: catenary plank-and-rope bridge + stone anchor pylons)
  5. village_watermill.glb         (E5: enterable riverside mill + wooden paddle wheel)
  6. village_bazaar_well.glb       (D5: 4 covered timber market stalls + stone community well)
  7. dharamshala_inn.glb           (D5: 2-story timber-and-stone inn w/ wrap-around balcony)
  8. confluence_aarti_ghat.glb     (E5/F5: stepped twin-river ceremonial ghat + twin dipmalas)
  9. cloud_ridge_beacon.glb        (F2: tiered stone signal beacon tower + hermit hut)
 10. khanda_crag_colonnade.glb     (F4: eastern colonnade vista arcade + bronze bell torana)
 11. logging_camp_sawmill.glb      (B3: split-timber cabin + sawmill shelter + cedar log stacks)
 12. southern_great_gate.glb       (D6: monumental valley entry arch + twin round bastions)
 13. sw_cliff_shrine.glb           (A5/B6: rock-cut alcove shrine w/ pillared verandah)
 14. yajna_ruined_aqueduct.glb     (C5/B5: multi-arch ruined stone aqueduct span)
 15. wayside_deepa_lantern.glb     (placed along all 10 trails!)

Also updates worlds/dharagarh/assets/v2/arch/placements.json cleanly (preserving all 28 V2 placements).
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
OUT = os.path.join(ROOT, "assets", "v2", "arch")
HM_PATH = os.path.join(ROOT, "assets", "maps", "dharagarh_v2_heightmap_512.npy")
os.makedirs(OUT, exist_ok=True)

MATS = [
    {"name": "stone_moss",    "baseColor": [0.43, 0.43, 0.37, 1.0], "roughness": 0.88},  # 0 weathered granite
    {"name": "stone_dark",    "baseColor": [0.24, 0.25, 0.22, 1.0], "roughness": 0.92},  # 1 damp foundation
    {"name": "stone_carved",  "baseColor": [0.59, 0.53, 0.42, 1.0], "roughness": 0.78},  # 2 warm sandstone trim
    {"name": "moss_cap",      "baseColor": [0.16, 0.33, 0.13, 1.0], "roughness": 0.95},  # 3 moss blanket
    {"name": "dark_timber",   "baseColor": [0.24, 0.15, 0.09, 1.0], "roughness": 0.84},  # 4 cedar timber
    {"name": "aged_bronze",   "baseColor": [0.58, 0.45, 0.24, 1.0], "metallic": 0.80, "roughness": 0.38},  # 5 bronze/brass
    {"name": "water_pool",    "baseColor": [0.08, 0.32, 0.38, 0.92], "roughness": 0.08}, # 6 pool
    {"name": "rune_amber",    "baseColor": [1.00, 0.68, 0.22, 1.0], "emissive": [1.0, 0.62, 0.16], "roughness": 0.32},  # 7 flame/diya
    {"name": "cloth_crimson", "baseColor": [0.54, 0.16, 0.13, 1.0], "roughness": 0.90},  # 8 banners/canopies
    {"name": "slate_roof",    "baseColor": [0.21, 0.26, 0.30, 1.0], "roughness": 0.72},  # 9 Himalayan slate
]


def box(m, mat, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, ry=0.0, rx=0.0, rz=0.0, bevel=0.0):
    b = G.make_box(sx, sy, sz, uv_scale=0.35, bevel=bevel)
    xf = G.compose((cx, cy, cz), ry=ry, rx=rx, rz=rz)
    m.add(b["pos"], b["nrm"], b["uv"], idx=b["idx"], mat=mat, xform=xf)


def cyl(m, mat, r0, r1, h, cx=0.0, cy0=0.0, cz=0.0, segs=12):
    pos, nrm, uv, idx = [], [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        pos.append([cx + ca * r0, cy0, cz + sa * r0])
        pos.append([cx + ca * r1, cy0 + h, cz + sa * r1])
        nrm.extend([[ca, 0.2, sa], [ca, 0.2, sa]])
        uv.extend([[k / segs, 0.0], [k / segs, 1.0]])
    for k in range(segs):
        a = k * 2
        b = ((k + 1) % segs) * 2
        # Outward CCW winding in right-handed Y-up (prevents dark inverted normals on bastions/pillars!)
        idx.append([a, a + 1, b])
        idx.append([b, a + 1, b + 1])
    if r1 > 0.01:
        tc = len(pos)
        pos.append([cx, cy0 + h, cz]); nrm.append([0, 1, 0]); uv.append([0.5, 0.5])
        for k in range(segs):
            idx.append([k * 2 + 1, tc, ((k + 1) % segs) * 2 + 1])
    if r0 > 0.01:
        bc = len(pos)
        pos.append([cx, cy0, cz]); nrm.append([0, -1, 0]); uv.append([0.5, 0.5])
        for k in range(segs):
            idx.append([((k + 1) % segs) * 2, bc, k * 2])
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=mat)


def hip_roof(m, mat, w, d, h, cx=0.0, y0=0.0, cz=0.0, ridge_frac=0.45):
    """True sloped overhanging Himalayan hipped slate roof (solid w/ soffit)."""
    hw, hd = w * 0.5, d * 0.5
    rw = hw * ridge_frac
    rd = hd * (0.08 if w >= d else ridge_frac)
    if w < d:
        rw = hw * 0.08
    # 4 eaves + 4 ridge points
    e0 = [cx - hw, y0, cz + hd]
    e1 = [cx + hw, y0, cz + hd]
    e2 = [cx + hw, y0, cz - hd]
    e3 = [cx - hw, y0, cz - hd]
    r0 = [cx - rw, y0 + h, cz + rd]
    r1 = [cx + rw, y0 + h, cz + rd]
    r2 = [cx + rw, y0 + h, cz - rd]
    r3 = [cx - rw, y0 + h, cz - rd]
    quads = [
        (e0, e1, r1, r0),
        (e1, e2, r2, r1),
        (e2, e3, r3, r2),
        (e3, e0, r0, r3),
        (r0, r1, r2, r3),
        (e3, e2, e1, e0),
    ]
    for p0, p1, p2, p3 in quads:
        a, b, c = np.array(p0), np.array(p1), np.array(p2)
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        n = (n / ln) if ln > 1e-8 else np.array([0.0, 1.0, 0.0])
        m.add(np.array([p0, p1, p2, p3]), np.tile(n, (4, 1)),
              np.array([[0, 0], [1, 0], [1, 1], [0, 1]]), None,
              np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int64), mat=mat)


def add_arch_span(m, mat_wall, mat_vous, cx, cy_spring, cz, radius, h_scale, top_y, depth, segs=16, n_vous=11):
    """Smooth curved arch spandrel + radial beveled voussoir stones + keystone."""
    hz = depth * 0.5
    for k in range(segs):
        a0 = math.pi * k / segs
        a1 = math.pi * (k + 1) / segs
        x0, y0 = cx - math.cos(a0) * radius, cy_spring + math.sin(a0) * (radius * h_scale)
        x1, y1 = cx - math.cos(a1) * radius, cy_spring + math.sin(a1) * (radius * h_scale)
        p = np.array([
            [x0, y0, cz + hz], [x1, y1, cz + hz], [x1, top_y, cz + hz], [x0, top_y, cz + hz],
            [x0, y0, cz - hz], [x1, y1, cz - hz], [x1, top_y, cz - hz], [x0, top_y, cz - hz],
        ], dtype=np.float64)
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
        idx = []
        for f in faces:
            idx.append([f[0], f[1], f[2]])
            idx.append([f[0], f[2], f[3]])
        nrm = G.compute_normals(p, idx)
        uv = np.stack([p[:, 0] * 0.3, p[:, 1] * 0.3], axis=-1)
        m.add(p, nrm, uv, idx=np.array(idx, dtype=np.int64), mat=mat_wall)
    # Radial beveled voussoirs
    for k in range(n_vous):
        a = math.pi * (k + 0.5) / n_vous
        is_key = (k == n_vous // 2)
        rr = radius + 0.45
        vx = cx - math.cos(a) * rr
        vy = cy_spring + math.sin(a) * (rr * h_scale)
        ang = math.atan2(math.cos(a) * h_scale, math.sin(a))
        vw = (1.15 if is_key else 0.85) * (radius / 5.5)
        vh = (1.45 if is_key else 1.05) * (radius / 5.5)
        vd = depth + (0.48 if is_key else 0.24)
        box(m, mat_vous, vw, vh, vd, vx, vy, cz, rz=-ang, bevel=0.05)


def add_pillar(m, mat_shaft, mat_trim, x, y0, z, h, r=0.42, segs=8):
    box(m, mat_trim, r * 2.7, 0.45, r * 2.7, x, y0 + 0.22, z, bevel=0.04)
    cyl(m, mat_shaft, r, r * 0.86, h - 0.85, x, y0 + 0.45, z, segs=segs)
    box(m, mat_trim, r * 2.9, 0.42, r * 2.9, x, y0 + h - 0.21, z, bevel=0.04)


def add_brazier(m, x, y, z, h=1.55):
    cyl(m, 1, 0.46, 0.28, h * 0.62, x, y, z, 8)
    cyl(m, 5, 0.34, 0.56, h * 0.34, x, y + h * 0.60, z, 8)
    cyl(m, 7, 0.30, 0.06, 0.62, x, y + h * 0.90, z, 8)


def add_diya(m, x, y, z, s=1.0):
    cyl(m, 5, 0.22 * s, 0.30 * s, 0.14 * s, x, y, z, 8)
    cyl(m, 7, 0.14 * s, 0.03 * s, 0.32 * s, x, y + 0.14 * s, z, 6)


# ---------------------------------------------------------------------------
# 1. Shivkund Ghat & Lake Chhatri Pavilion (B2)
# ---------------------------------------------------------------------------
def build_shivkund_ghat_pavilion():
    m = G.Mesh("shivkund_ghat_pavilion")
    # Deep stone retaining platform + 10 wide steps descending toward lake (-X/-Z)
    box(m, 1, 22.0, 6.0, 18.0, 0, -2.9, 0)
    box(m, 0, 20.0, 0.8, 16.0, 0, 0.4, 0, bevel=0.08)
    for i in range(9):
        step_y = -0.35 * i
        step_z = -8.5 - i * 1.15
        box(m, 0 if i % 2 == 0 else 2, 18.0, 0.72, 1.35, 0, step_y - 0.15, step_z, bevel=0.04)
        if i % 3 == 0:
            add_diya(m, -8.2, step_y + 0.22, step_z, 1.2)
            add_diya(m, 8.2, step_y + 0.22, step_z, 1.2)
    # Side parapet balustrades flanking the bathing steps
    for sx in (-1, 1):
        box(m, 2, 1.2, 2.2, 11.5, sx * 9.5, -1.2, -13.5, rx=0.28, bevel=0.06)
        add_brazier(m, sx * 9.5, 0.8, -7.8, 1.6)
    # Octagonal Chhatri Pavilion (enterable from all 8 sides!)
    cyl(m, 2, 6.4, 6.0, 0.75, 0, 0.8, 1.2, segs=8)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi / 8.0
        px, pz = math.cos(a) * 5.0, 1.2 + math.sin(a) * 5.0
        add_pillar(m, 2, 0, px, 1.55, pz, 5.4, r=0.38, segs=8)
    # Cornice ring + double-tier slate dome + bronze kalasha finial
    cyl(m, 2, 6.2, 6.5, 0.72, 0, 6.95, 1.2, segs=8)
    cyl(m, 9, 7.2, 4.2, 1.65, 0, 7.65, 1.2, segs=8)
    cyl(m, 9, 4.5, 0.45, 3.8, 0, 9.28, 1.2, segs=12)
    cyl(m, 5, 0.55, 0.12, 1.6, 0, 13.0, 1.2, segs=10)
    # Interior altar diya
    cyl(m, 2, 1.2, 0.9, 0.95, 0, 1.55, 1.2, segs=8)
    add_diya(m, 0, 2.5, 1.2, 1.8)
    return m


# ---------------------------------------------------------------------------
# 2. Eternal Falls Cliff Monastery (E1)
# ---------------------------------------------------------------------------
def build_eternal_falls_monastery():
    m = G.Mesh("eternal_falls_monastery")
    # Heavy rock-anchored stone corbels extending -14 m down the gorge cliff
    for sx in (-8.0, 0.0, 8.0):
        box(m, 1, 2.8, 15.0, 9.0, sx, -7.2, -3.5)
        box(m, 4, 1.2, 7.5, 8.0, sx, -3.8, 4.2, rx=0.58)
    # Main cantilevered timber-and-stone deck overhanging the 153 m waterfall gorge!
    box(m, 0, 24.0, 1.4, 16.0, 0, 0.4, 0, bevel=0.08)
    box(m, 4, 24.8, 0.55, 16.8, 0, 1.2, 0)
    # Hollow enterable monastery sanctuary hall (wide open front facing falls at +Z)
    box(m, 0, 16.0, 5.8, 1.1, 0, 4.2, -5.8, bevel=0.06)
    for sx in (-1, 1):
        box(m, 0, 1.1, 5.8, 10.6, sx * 7.6, 4.2, -1.0, bevel=0.06)
        box(m, 4, 3.6, 5.8, 0.95, sx * 5.4, 4.2, 4.0)
        # Balcony balustrade overlooking the gorge
        box(m, 4, 1.0, 1.15, 7.6, sx * 11.4, 2.0, 3.8)
    box(m, 4, 23.0, 1.15, 0.7, 0, 2.0, 7.9)
    # Front portico pillars supporting double-tier Himalayan slate roof
    for px in (-6.8, -2.6, 2.6, 6.8):
        add_pillar(m, 4, 2, px, 1.45, 5.2, 5.8, r=0.35, segs=8)
    hip_roof(m, 9, 25.5, 15.6, 4.2, 0, 7.1, -0.5, 0.52)
    box(m, 4, 12.0, 3.2, 7.5, 0, 10.8, -1.0)
    hip_roof(m, 9, 15.2, 10.8, 3.6, 0, 12.3, -1.0, 0.48)
    cyl(m, 5, 0.45, 0.08, 1.4, 0, 15.8, -1.0, 8)
    # Prayer flag masts + crimson hanging banners
    for sx in (-1, 1):
        cyl(m, 4, 0.24, 0.14, 11.5, sx * 10.8, 1.4, 6.8, 8)
        for k in range(3):
            box(m, 8, 1.1, 1.5, 0.08, sx * (9.8 - k * 1.4), 9.6 - k * 0.2, 6.8)
    # Interior shrine altar + glowing braziers
    box(m, 2, 4.2, 1.2, 2.2, 0, 2.05, -4.0, bevel=0.05)
    add_diya(m, 0, 2.65, -4.0, 1.7)
    add_brazier(m, -4.2, 1.45, 5.4, 1.5)
    add_brazier(m, 4.2, 1.45, 5.4, 1.5)
    return m


# ---------------------------------------------------------------------------
# 3. Northern Pass Torana Gate & Watchtower (C1/D1)
# ---------------------------------------------------------------------------
def build_northern_pass_gate():
    m = G.Mesh("northern_pass_gate")
    box(m, 1, 34.0, 8.0, 14.0, 0, -4.0, 0)
    box(m, 0, 32.0, 0.8, 12.0, 0, 0.4, 0)
    # Twin flanking stone watch pylons
    for sx in (-1, 1):
        box(m, 0, 8.2, 14.5, 9.6, sx * 11.0, 7.6, 0, bevel=0.10)
        box(m, 2, 9.0, 0.8, 10.4, sx * 11.0, 15.0, 0, bevel=0.06)
        hip_roof(m, 9, 10.6, 12.0, 3.8, sx * 11.0, 15.4, 0, 0.35)
        add_brazier(m, sx * 6.0, 0.8, 4.8, 1.7)
    # Arched stone gateway vault + radial voussoirs + Torana crossbeams
    add_arch_span(m, 0, 2, 0.0, 4.6, 0.0, 6.2, 0.88, 12.6, 6.8, segs=18, n_vous=13)
    box(m, 2, 19.0, 0.9, 8.2, 0, 12.8, 0, bevel=0.06)
    hip_roof(m, 9, 20.5, 9.6, 2.8, 0, 13.2, 0, 0.58)
    for k in range(3):
        box(m, 8, 1.2, 3.4, 0.10, -4.2 + k * 4.2, 10.6, 3.6)
    return m


# ---------------------------------------------------------------------------
# 4. Ravine Rope-and-Timber Suspension Bridge (E2)
# ---------------------------------------------------------------------------
def build_ravine_suspension_bridge():
    m = G.Mesh("ravine_suspension_bridge")
    span = 62.0
    hs = span * 0.5
    # Twin stone anchor pylons on both canyon rims (deep foundation!)
    for sx in (-1, 1):
        box(m, 1, 6.8, 16.0, 9.6, sx * (hs + 2.2), -7.5, 0)
        for sz in (-3.2, 3.2):
            box(m, 0, 3.4, 11.5, 2.8, sx * (hs + 1.8), 5.8, sz, bevel=0.08)
        box(m, 2, 4.2, 1.4, 10.2, sx * (hs + 1.8), 11.6, 0, bevel=0.06)
        hip_roof(m, 9, 5.2, 11.4, 2.4, sx * (hs + 1.8), 12.3, 0, 0.35)
        add_brazier(m, sx * (hs - 0.5), 0.5, 3.5, 1.45)
        add_brazier(m, sx * (hs - 0.5), 0.5, -3.5, 1.45)
    # Catenary plank walkway + swaying side hand-ropes + vertical hangers!
    planks = 38
    for i in range(planks):
        t = (i + 0.5) / planks
        x = -hs + t * span
        sag = -3.4 * math.sin(t * math.pi)
        slope_ang = math.atan2(-3.4 * math.pi / span * math.cos(t * math.pi), 1.0)
        box(m, 4, (span / planks) * 0.86, 0.28, 4.2, x, sag, 0, rz=slope_ang)
        if i % 3 == 0:
            for sz in (-2.05, 2.05):
                rope_y = sag + 1.45 + 6.4 * ((2.0 * t - 1.0) ** 2)
                box(m, 4, 0.14, rope_y - sag, 0.14, x, 0.5 * (rope_y + sag), sz)
    # Main suspension cables (segmented)
    segs = 22
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        x0, x1 = -hs + t0 * span, -hs + t1 * span
        for sz in (-2.05, 2.05):
            y0 = -3.4 * math.sin(t0 * math.pi) + 1.45 + 6.4 * ((2.0 * t0 - 1.0) ** 2)
            y1 = -3.4 * math.sin(t1 * math.pi) + 1.45 + 6.4 * ((2.0 * t1 - 1.0) ** 2)
            ang = math.atan2(y1 - y0, x1 - x0)
            ln = math.hypot(x1 - x0, y1 - y0)
            box(m, 4, ln + 0.1, 0.22, 0.22, 0.5 * (x0 + x1), 0.5 * (y0 + y1), sz, rz=ang)
    return m


# ---------------------------------------------------------------------------
# 5. Village Watermill (E5)
# ---------------------------------------------------------------------------
def build_village_watermill():
    m = G.Mesh("village_watermill")
    box(m, 1, 14.0, 6.0, 12.0, 0, -2.9, 0)
    box(m, 0, 12.8, 0.7, 10.8, 0, 0.35, 0, bevel=0.06)
    # Enterable hollow millhouse (wide open doorway on -Z)
    box(m, 0, 11.4, 5.4, 0.9, 0, 3.4, 4.6, bevel=0.05)
    box(m, 0, 0.9, 5.4, 9.8, -5.2, 3.4, 0, bevel=0.05)
    box(m, 0, 0.9, 5.4, 9.8, 5.2, 3.4, 0, bevel=0.05)
    for sx in (-1, 1):
        box(m, 0, 3.8, 5.4, 0.9, sx * 3.7, 3.4, -4.6, bevel=0.05)
    box(m, 0, 4.0, 1.8, 0.9, 0, 5.2, -4.6)
    hip_roof(m, 9, 14.2, 12.4, 4.2, 0, 6.0, 0, 0.52)
    # Giant rotating wooden paddle wheel on +X river side!
    wx = 6.9
    wy = 1.6
    cyl(m, 4, 0.5, 0.5, 3.0, wx - 1.5, wy, 0, segs=10)
    for r_ring in (wx - 0.55, wx + 0.55):
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            cy_r, cz_r = wy + math.cos(a) * 3.6, math.sin(a) * 3.6
            box(m, 4, 0.24, 0.32, 1.55, r_ring, cy_r, cz_r, rx=-a)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        cy_p, cz_p = wy + math.cos(a) * 3.6, math.sin(a) * 3.6
        box(m, 4, 1.35, 0.20, 0.95, wx, cy_p, cz_p, rx=-a)
        if k % 2 == 0:
            box(m, 4, 0.20, 3.6, 0.24, wx, wy + math.cos(a) * 1.8, math.sin(a) * 1.8, rx=-a)
    # Interior millstone + grain sacks
    cyl(m, 2, 1.5, 1.5, 0.65, -2.0, 0.7, 1.6, segs=14)
    cyl(m, 2, 0.85, 0.85, 0.45, -2.0, 1.35, 1.6, segs=12)
    add_diya(m, 2.2, 0.8, 3.2, 1.4)
    return m


# ---------------------------------------------------------------------------
# 6. Village Bazaar Market Stalls & Community Wellhead (D5)
# ---------------------------------------------------------------------------
def build_village_bazaar_well():
    m = G.Mesh("village_bazaar_well")
    box(m, 0, 26.0, 0.8, 20.0, 0, -0.35, 0)
    # Central mossy circular stone wellhead with hipped slate canopy
    cyl(m, 0, 2.4, 2.4, 1.35, 0, 0.0, 0, segs=14)
    cyl(m, 6, 1.9, 1.9, 0.15, 0, 0.35, 0, segs=14)
    for sx in (-2.0, 2.0):
        box(m, 4, 0.36, 4.2, 0.36, sx, 2.1, 0)
    box(m, 4, 4.4, 0.28, 0.28, 0, 3.5, 0)
    hip_roof(m, 9, 5.6, 4.4, 1.8, 0, 4.2, 0, 0.45)
    # 4 Covered timber market stalls framing the plaza
    for sx, sz, ry in [(-8.2, -5.2, 0.0), (8.2, -5.2, 0.0), (-8.2, 5.2, math.pi), (8.2, 5.2, math.pi)]:
        xf_s = G.compose((sx, 0, sz), ry=ry)
        for px in (-2.8, 2.8):
            for pz in (-1.6, 1.6):
                b = G.make_box(0.28, 3.6, 0.28)
                m.add(b["pos"], b["nrm"], b["uv"], idx=b["idx"], mat=4, xform=xf_s @ G.translate(px, 1.8, pz))
        # Sloped crimson cloth canopy + counter table
        b_c = G.make_box(6.4, 0.18, 4.2)
        m.add(b_c["pos"], b_c["nrm"], b_c["uv"], idx=b_c["idx"], mat=8, xform=xf_s @ G.translate(0, 3.55, 0) @ G.rot_x(0.18))
        b_t = G.make_box(5.6, 0.95, 1.35)
        m.add(b_t["pos"], b_t["nrm"], b_t["uv"], idx=b_t["idx"], mat=4, xform=xf_s @ G.translate(0, 0.52, -0.7))
        # Spice crates & bronze pots on counter
        for cx in (-1.6, 0.0, 1.6):
            b_cr = G.make_box(0.75, 0.65, 0.65)
            m.add(b_cr["pos"], b_cr["nrm"], b_cr["uv"], idx=b_cr["idx"], mat=2 if cx == 0 else 4, xform=xf_s @ G.translate(cx, 1.32, -0.7))
    add_brazier(m, -4.5, 0.05, 0.0, 1.55)
    add_brazier(m, 4.5, 0.05, 0.0, 1.55)
    return m


# ---------------------------------------------------------------------------
# 7. Dharamshala Pilgrim Inn (D5 — 2-Story Enterable!)
# ---------------------------------------------------------------------------
def build_dharamshala_inn():
    m = G.Mesh("dharamshala_inn")
    box(m, 1, 20.0, 6.0, 16.0, 0, -2.9, 0)
    box(m, 0, 18.4, 0.8, 14.4, 0, 0.4, 0, bevel=0.06)
    # Ground floor hollow hall (open front arch + windows)
    box(m, 0, 16.6, 4.8, 0.85, 0, 3.2, -5.8)
    for sx in (-1, 1):
        box(m, 0, 0.85, 4.8, 11.8, sx * 8.0, 3.2, -0.2)
        box(m, 0, 5.2, 4.8, 0.85, sx * 5.6, 3.2, 5.4)
    box(m, 0, 5.4, 1.6, 0.85, 0, 4.8, 5.4)
    # Second floor deck + timber wrap-around balcony + railings
    box(m, 4, 19.6, 0.55, 15.8, 0, 5.65, 0.4)
    box(m, 2, 15.2, 4.4, 10.6, 0, 8.1, -0.5, bevel=0.05)
    for px in (-8.8, -4.4, 0.0, 4.4, 8.8):
        add_pillar(m, 4, 2, px, 0.8, 6.8, 4.8, r=0.28, segs=6)
        add_pillar(m, 4, 2, px, 5.9, 6.8, 4.4, r=0.24, segs=6)
    box(m, 4, 19.0, 1.0, 0.25, 0, 6.45, 7.6)
    # Double-tier Himalayan overhanging slate roof
    hip_roof(m, 9, 21.8, 18.2, 4.6, 0, 10.3, 0.2, 0.52)
    # Warm glowing porch lanterns
    add_diya(m, -2.8, 0.9, 6.9, 1.6)
    add_diya(m, 2.8, 0.9, 6.9, 1.6)
    # Interior counter & benches
    box(m, 4, 7.0, 1.05, 1.3, 0, 1.3, -2.8)
    for bx in (-4.8, 4.8):
        box(m, 4, 3.2, 0.55, 0.85, bx, 1.08, 1.2)
    return m


# ---------------------------------------------------------------------------
# 8. Confluence Aarti Ghat & Twin Dipmalas (E5/F5)
# ---------------------------------------------------------------------------
def build_confluence_aarti_ghat():
    m = G.Mesh("confluence_aarti_ghat")
    box(m, 1, 28.0, 5.0, 22.0, 0, -2.4, 0)
    for i in range(8):
        y = -0.38 * i
        z = -4.0 - i * 1.45
        box(m, 0 if i % 2 == 0 else 2, 26.0, 0.65, 1.65, 0, y - 0.1, z, bevel=0.04)
        if i in (0, 3, 6):
            for dx in (-11.0, -5.5, 5.5, 11.0):
                add_diya(m, dx, y + 0.24, z, 1.15)
    # Twin tall carved Dipmala lamp pillars
    for sx in (-1, 1):
        px = sx * 9.8
        box(m, 1, 3.2, 1.4, 3.2, px, 0.6, 1.8, bevel=0.06)
        cyl(m, 2, 1.15, 0.52, 9.2, px, 1.3, 1.8, segs=8)
        for tier in range(5):
            ty = 2.4 + tier * 1.65
            tr = 1.35 - tier * 0.12
            for k in range(4):
                a = 2.0 * math.pi * k / 4.0 + tier * 0.4
                add_diya(m, px + math.cos(a) * tr, ty, 1.8 + math.sin(a) * tr, 0.85)
        cyl(m, 5, 0.55, 0.10, 1.2, px, 10.5, 1.8, segs=8)
    # Central ceremonial Aarti altar pavilion
    box(m, 2, 6.2, 1.1, 4.4, 0, 0.65, 3.8, bevel=0.05)
    add_brazier(m, 0, 1.2, 3.8, 1.75)
    return m


# ---------------------------------------------------------------------------
# 9. Deodar Cloud Ridge Signal Beacon & Hermit Hut (F2)
# ---------------------------------------------------------------------------
def build_cloud_ridge_beacon():
    m = G.Mesh("cloud_ridge_beacon")
    box(m, 1, 24.0, 9.0, 22.0, 0, -4.4, 0)
    # Tall tiered octagonal stone signal beacon tower (visible across the entire valley!)
    cyl(m, 0, 5.4, 4.6, 6.5, -2.5, 0.0, 0, segs=8)
    cyl(m, 2, 4.9, 4.9, 0.7, -2.5, 6.5, 0, segs=8)
    cyl(m, 0, 4.2, 3.4, 8.2, -2.5, 7.2, 0, segs=8)
    cyl(m, 2, 4.0, 4.2, 0.85, -2.5, 15.4, 0, segs=8)
    # Roaring bronze fire cauldron at summit
    cyl(m, 5, 1.8, 2.9, 1.9, -2.5, 16.2, 0, segs=10)
    cyl(m, 7, 2.1, 0.4, 3.2, -2.5, 18.0, 0, segs=8)
    # Mossy cedar hermit hut beside tower (enterable!)
    box(m, 0, 6.8, 3.2, 0.7, 6.8, 1.6, 3.2)
    box(m, 0, 0.7, 3.2, 6.4, 3.8, 1.6, 0.2)
    box(m, 0, 0.7, 3.2, 6.4, 9.8, 1.6, 0.2)
    hip_roof(m, 9, 8.4, 8.2, 2.8, 6.8, 3.2, 0.2, 0.45)
    add_diya(m, 6.8, 0.1, -2.8, 1.4)
    return m


# ---------------------------------------------------------------------------
# 10. Khanda Crag Colonnade & Wind-Bell Shrine (F4)
# ---------------------------------------------------------------------------
def build_khanda_crag_colonnade():
    m = G.Mesh("khanda_crag_colonnade")
    box(m, 1, 34.0, 9.0, 20.0, 0, -4.4, 0)
    box(m, 0, 32.0, 0.9, 18.0, 0, 0.45, 0, bevel=0.06)
    # Eastern cliffside ruined colonnade arcade (6 octagonal pillars + architrave)
    for i, px in enumerate((-12.5, -7.5, -2.5, 2.5, 7.5, 12.5)):
        h = 6.8 if i != 5 else 4.2  # subtly ruined end pillar for lived-in ancient character!
        add_pillar(m, 0, 2, px, 0.9, -4.8, h, r=0.52, segs=8)
        if i < 4:
            box(m, 2, 5.4, 0.9, 1.4, px + 2.5, 7.9, -4.8, bevel=0.05)
    # Bronze Wind-Bell Torana Frame overlooking valley!
    for sx in (-3.6, 3.6):
        box(m, 4, 0.55, 6.4, 0.55, sx, 4.1, 4.2)
    box(m, 4, 9.2, 0.65, 0.85, 0, 7.1, 4.2)
    box(m, 8, 8.2, 0.28, 0.95, 0, 7.6, 4.2)
    cyl(m, 5, 0.95, 0.42, 1.85, 0, 4.1, 4.2, segs=12)
    add_brazier(m, -7.5, 0.9, 4.2, 1.6)
    add_brazier(m, 7.5, 0.9, 4.2, 1.6)
    return m


# ---------------------------------------------------------------------------
# 11. Old Cedar Logging Camp & Sawmill (B3/A4)
# ---------------------------------------------------------------------------
def build_logging_camp_sawmill():
    m = G.Mesh("logging_camp_sawmill")
    box(m, 1, 32.0, 5.0, 24.0, 0, -2.4, 0)
    # Enterable split-timber logger cabin
    box(m, 4, 11.0, 4.4, 0.75, -7.0, 2.2, 4.8)
    box(m, 4, 0.75, 4.4, 8.8, -12.1, 2.2, 0.8)
    box(m, 4, 0.75, 4.4, 8.8, -1.9, 2.2, 0.8)
    box(m, 4, 3.4, 4.4, 0.75, -10.5, 2.2, -3.2)
    box(m, 4, 3.4, 4.4, 0.75, -3.5, 2.2, -3.2)
    hip_roof(m, 9, 13.4, 10.8, 3.6, -7.0, 4.4, 0.8, 0.55)
    # Open sawmill cutting shelter
    for px in (4.0, 12.0):
        for pz in (-3.6, 3.6):
            box(m, 4, 0.42, 5.2, 0.42, px, 2.6, pz)
    hip_roof(m, 9, 10.6, 9.6, 2.8, 8.0, 5.2, 0, 0.50)
    # Stacked cedar logs!
    for stack_x, stack_z in [(8.0, 0.0), (5.5, -7.5), (10.5, -7.5)]:
        for row in range(3):
            for col in range(3 - row):
                cy = 0.48 + row * 0.76
                cz = stack_z + (col - (2 - row) * 0.5) * 0.88
                box(m, 4, 5.2, 0.68, 0.68, stack_x, cy, cz, bevel=0.14)
    # Mossy camp hearth brazier
    add_brazier(m, -1.5, 0.1, -6.2, 1.35)
    return m


# ---------------------------------------------------------------------------
# 12. Southern Kingdom Great Gate (D6)
# ---------------------------------------------------------------------------
def build_southern_great_gate():
    m = G.Mesh("southern_great_gate")
    box(m, 1, 44.0, 9.0, 18.0, 0, -4.4, 0)
    box(m, 0, 42.0, 0.8, 16.0, 0, 0.4, 0)
    # Monumental vaulted entry arch
    add_arch_span(m, 0, 2, 0.0, 6.2, 0.0, 8.2, 0.90, 17.5, 10.2, segs=22, n_vous=15)
    box(m, 2, 22.0, 1.0, 11.4, 0, 17.8, 0, bevel=0.08)
    for mx in range(-8, 9, 4):
        box(m, 2, 2.0, 1.8, 1.4, mx, 19.0, 4.9, bevel=0.06)
        box(m, 2, 2.0, 1.8, 1.4, mx, 19.0, -4.9, bevel=0.06)
    # Twin round corbeled bastion towers w/ conical slate roofs
    for sx in (-1, 1):
        tx = sx * 16.2
        cyl(m, 0, 6.8, 5.8, 20.5, tx, 0.0, 0, segs=20)
        cyl(m, 2, 6.1, 6.6, 1.4, tx, 20.2, 0, segs=20)
        cyl(m, 9, 7.6, 0.32, 7.8, tx, 21.5, 0, segs=20)
        cyl(m, 5, 0.45, 0.08, 1.5, tx, 29.2, 0, segs=8)
        # Flanking crimson banner & glowing braziers
        box(m, 8, 1.8, 6.2, 0.12, sx * 10.2, 13.0, 5.4)
        add_brazier(m, sx * 9.8, 0.8, 7.4, 1.9)
    return m


# ---------------------------------------------------------------------------
# 13. SW Rock-Cut Cliffside Shrine (A5/B6)
# ---------------------------------------------------------------------------
def build_sw_cliff_shrine():
    m = G.Mesh("sw_cliff_shrine")
    box(m, 1, 20.0, 6.0, 16.0, 0, -2.9, 0)
    # Carved rock overhang framing recessed hollow sanctum alcove
    box(m, 0, 18.0, 10.5, 6.2, 0, 5.2, -3.6, bevel=0.22)
    box(m, 3, 18.8, 1.2, 7.0, 0, 10.6, -3.0, bevel=0.14)
    # Recessed sanctuary chamber flanked by 4 carved pillars
    for px in (-6.2, -2.2, 2.2, 6.2):
        add_pillar(m, 2, 0, px, 0.1, 2.6, 5.6, r=0.40, segs=8)
    box(m, 2, 14.8, 0.85, 6.8, 0, 6.1, 0.2, bevel=0.06)
    hip_roof(m, 9, 16.2, 8.2, 2.6, 0, 6.5, 0.5, 0.55)
    # Altar + glowing diya + stone wayside bench
    box(m, 2, 3.6, 1.15, 2.0, 0, 0.65, -0.2, bevel=0.05)
    add_diya(m, 0, 1.25, -0.2, 1.8)
    box(m, 0, 5.4, 0.65, 1.35, 0, 0.4, 5.8, bevel=0.05)
    return m


# ---------------------------------------------------------------------------
# 14. Yajna Ruined Stone Aqueduct (C5/B5)
# ---------------------------------------------------------------------------
def build_yajna_ruined_aqueduct():
    m = G.Mesh("yajna_ruined_aqueduct")
    # 3 dramatic stone arches spanning Yajna valley (one end gracefully ruined!)
    for idx_p, px in enumerate((-26.0, -10.0, 6.0, 22.0)):
        ph = 22.0 if idx_p < 3 else 13.5
        box(m, 1, 4.4, ph, 4.6, px, ph * 0.5 - 6.0, 0, bevel=0.10)
    for ax in (-18.0, -2.0):
        add_arch_span(m, 0, 2, ax, 8.5, 0.0, 6.2, 0.92, 16.0, 4.2, segs=16, n_vous=11)
    # Broken top stone water channel trough + lush moss blanket
    box(m, 2, 42.0, 0.85, 4.8, -10.0, 16.2, 0, bevel=0.05)
    box(m, 0, 42.0, 1.1, 0.75, -10.0, 17.1, 2.0)
    box(m, 0, 42.0, 1.1, 0.75, -10.0, 17.1, -2.0)
    box(m, 3, 28.0, 0.35, 4.4, -14.0, 17.5, 0)
    add_brazier(m, -26.0, 16.7, 0.0, 1.5)
    return m


# ---------------------------------------------------------------------------
# 15. Wayside Deepa Stone Lantern Shrine (placed along all trails!)
# ---------------------------------------------------------------------------
def build_wayside_deepa_lantern():
    m = G.Mesh("wayside_deepa_lantern")
    box(m, 1, 1.45, 0.55, 1.45, 0, 0.15, 0, bevel=0.05)
    cyl(m, 0, 0.34, 0.24, 1.65, 0, 0.42, 0, segs=6)
    box(m, 2, 1.1, 0.24, 1.1, 0, 2.08, 0, bevel=0.04)
    for sx in (-0.36, 0.36):
        for sz in (-0.36, 0.36):
            box(m, 2, 0.14, 0.72, 0.14, sx, 2.55, sz)
    cyl(m, 7, 0.22, 0.08, 0.48, 0, 2.24, 0, segs=6)
    hip_roof(m, 9, 1.55, 1.55, 0.65, 0, 2.92, 0, 0.18)
    return m


BUILDERS = {
    "shivkund_ghat_pavilion":   build_shivkund_ghat_pavilion,
    "eternal_falls_monastery":  build_eternal_falls_monastery,
    "northern_pass_gate":       build_northern_pass_gate,
    "ravine_suspension_bridge": build_ravine_suspension_bridge,
    "village_watermill":        build_village_watermill,
    "village_bazaar_well":      build_village_bazaar_well,
    "dharamshala_inn":          build_dharamshala_inn,
    "confluence_aarti_ghat":    build_confluence_aarti_ghat,
    "cloud_ridge_beacon":       build_cloud_ridge_beacon,
    "khanda_crag_colonnade":    build_khanda_crag_colonnade,
    "logging_camp_sawmill":     build_logging_camp_sawmill,
    "southern_great_gate":      build_southern_great_gate,
    "sw_cliff_shrine":          build_sw_cliff_shrine,
    "yajna_ruined_aqueduct":    build_yajna_ruined_aqueduct,
    "wayside_deepa_lantern":    build_wayside_deepa_lantern,
}


def main():
    H = np.load(HM_PATH)
    total_tris = 0
    for name, fn in BUILDERS.items():
        mesh = fn()
        p = os.path.join(OUT, f"{name}.glb")
        G.save_glb(p, mesh, MATS)
        tc = mesh.tri_count()
        total_tris += tc
        print(f"V4 ARCH OK: {name:28s} {tc:6d} tris  ({os.path.getsize(p)/1024:.1f} KB)")

    # Merge V4 placements into existing placements.json cleanly (idempotent!)
    pp = os.path.join(OUT, "placements.json")
    existing = json.load(open(pp)) if os.path.exists(pp) else []
    v4_names = set(BUILDERS.keys())
    kept = [it for it in existing if it.get("model") not in v4_names]

    def y_at(x, z):
        return round(float(W.sample_h(H, x, z)), 2)

    new_placements = [
        {"model": "shivkund_ghat_pavilion",   "pos": [-222.0, 340.0, -330.0], "ry": -0.55},
        {"model": "eternal_falls_monastery",  "pos": [205.0,  340.0, -452.0], "ry": 1.35},
        {"model": "northern_pass_gate",       "pos": [-42.0,  y_at(-42.0, -490.0), -490.0], "ry": 0.08},
        {"model": "ravine_suspension_bridge", "pos": [218.0,  228.0, -240.0], "ry": 0.0},
        {"model": "village_watermill",        "pos": [274.0,  y_at(274.0, 262.0), 262.0], "ry": 0.25},
        {"model": "village_bazaar_well",      "pos": [168.0,  y_at(168.0, 268.0), 268.0], "ry": 0.0},
        {"model": "dharamshala_inn",          "pos": [130.0,  y_at(130.0, 302.0), 302.0], "ry": 0.12},
        {"model": "confluence_aarti_ghat",    "pos": [334.0,  131.5, 374.0], "ry": -0.78},
        {"model": "cloud_ridge_beacon",       "pos": [445.0,  y_at(445.0, -355.0), -355.0], "ry": 0.45},
        {"model": "khanda_crag_colonnade",    "pos": [498.0,  y_at(498.0, 85.0), 85.0], "ry": -1.52},
        {"model": "logging_camp_sawmill",     "pos": [-315.0, y_at(-315.0, -145.0), -145.0], "ry": 0.35},
        {"model": "southern_great_gate",      "pos": [115.0,  y_at(115.0, 510.0), 510.0], "ry": 0.18},
        {"model": "sw_cliff_shrine",          "pos": [-265.0, y_at(-265.0, 430.0), 430.0], "ry": 0.60},
        {"model": "yajna_ruined_aqueduct",    "pos": [-125.0, y_at(-125.0, 290.0), 290.0], "ry": -0.22},
    ]
    # Wayside deepa lantern shrines spaced cleanly along key kingdom roads
    lantern_pts = [
        (30, 190), (0, 125), (158, -22), (252, -16), (325, 22),
        (35, -195), (56, -265), (-205, -60), (-150, -210), (-45, 170),
        (355, 320), (400, 375), (392, 185), (-295, -72),
    ]
    for lx, lz in lantern_pts:
        new_placements.append({"model": "wayside_deepa_lantern", "pos": [float(lx), y_at(lx, lz), float(lz)], "ry": 0.0})

    merged = kept + new_placements
    with open(pp, "w") as f:
        json.dump(merged, f, indent=2)
    print(f"V4 ARCH COMPLETE: {len(BUILDERS)} GLBs ({total_tris:,} tris) | total placements={len(merged)}")


if __name__ == "__main__":
    main()
