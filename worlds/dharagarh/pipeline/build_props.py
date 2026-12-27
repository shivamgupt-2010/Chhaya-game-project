#!/usr/bin/env python3
"""Generate all Dharagarh prop GLBs (small props, vegetation, registry).
Architecture builders live in props_arch.py / props_arch2.py."""
import os, sys, math, random, json, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G
from propkit import *
import props_arch as A1
import props_arch2 as A2
from props_arch import corner_noise, glyph_strip, guardian_figure

MATS = std_materials()
RNG = random.Random(42)
PI = math.pi

# ====================================================================== SMALL PROPS
def build_well():
    m = G.Mesh("well")
    rng = random.Random(421)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]; WD = MI["wood"]; PV = MI["paving"]
    # base ring (paving slabs)
    for k in range(14):
        a = k * math.pi * 2 / 14
        box(m, PV, (0.64, 0.22, 0.54), (math.cos(a) * 1.14, 0.11, math.sin(a) * 1.14), ry=-a + PI / 2, uv=0.7, col=tint_col(rng, 0.06))
    # shaft ring: two courses of sandstone blocks
    for course, (y, rr, hh) in enumerate([(0.42, 1.0, 0.42), (0.84, 0.98, 0.42)]):
        for k in range(12):
            a = k * math.pi * 2 / 12 + course * 0.26
            mi = SR if (k + course) % 4 == 0 else SS
            box(m, mi, (0.58, hh - 0.02, 0.38), (math.cos(a) * rr, y, math.sin(a) * rr), ry=-a + PI / 2, uv=0.6, noise=corner_noise(0.025, k + course * 13), col=tint_col(rng, 0.08))
    # coping ring
    for k in range(12):
        a = k * math.pi * 2 / 12 + 0.13
        box(m, SC, (0.6, 0.12, 0.5), (math.cos(a) * 1.0, 1.11, math.sin(a) * 1.0), ry=-a + PI / 2, uv=0.6, col=tint_col(rng, 0.05))
    cyl(m, MI["water_dark"], 0.74, 0.74, 0.04, center=(0, 0.48, 0), seg=18, uv=0.5)
    # posts + beam + pendant + rope + bucket
    for sx in (-1.2, 1.2):
        box(m, SC, (0.36, 0.24, 0.36), (sx, 0.12, 0), uv=0.6)
        box(m, WD, (0.2, 2.5, 0.2), (sx, 1.25, 0), uv=0.8)
        box(m, WD, (0.34, 0.12, 0.34), (sx, 2.52, 0), uv=0.8)
    box(m, WD, (2.9, 0.2, 0.2), (0, 2.35, 0), uv=0.8)
    pendant(m, SC, (0, 2.28, 0.16), 0.36, col=(0.96, 0.94, 0.90))
    cyl(m, WD, 0.13, 0.13, 0.5, center=(0, 2.2, 0), rx=PI / 2, seg=10, uv=0.8)
    cyl(m, MI["iron"], 0.025, 0.025, 1.15, center=(0, 1.05, 0.1), seg=5, uv=1.0)
    lathe(m, WD, [(0.15, 0), (0.19, 0.02), (0.2, 0.3), (0.17, 0.3)], center=(0, 0.78, 0.1), seg=10)
    save("well", m, MATS)

def build_stall(name="stall_red", cloth="cloth_red"):
    m = G.Mesh(name)
    rng = random.Random(hash(name) % 1000)
    WD = MI["wood"]; CL = MI["clay"]; CD = MI["clay_dark"]; SA = MI["sand"]; SC = MI["sandstone_carved"]
    for px in (-1.25, 1.25):
        for pz in (-1.0, 1.0):
            box(m, WD, (0.11, 2.55, 0.11), (px, 1.27, pz), uv=0.9)
            box(m, SC, (0.3, 0.14, 0.3), (px, 0.07, pz), uv=0.6)
    box(m, WD, (2.7, 0.12, 0.12), (0, 2.5, -1.0), uv=0.9)
    box(m, WD, (2.7, 0.12, 0.12), (0, 2.2, 1.0), uv=0.9)
    box(m, WD, (2.5, 0.1, 0.8), (0, 0.92, 0.55), uv=0.8)
    box(m, WD, (2.3, 0.8, 0.06), (0, 0.5, 0.92), uv=0.8)
    for px in (-1.1, 1.1):
        box(m, WD, (0.1, 0.9, 0.1), (px, 0.45, 0.55), uv=0.9)
    c0 = (-1.55, 2.62, -1.25); c1 = (1.55, 2.62, -1.25); c2 = (1.55, 2.18, 1.55); c3 = (-1.55, 2.18, 1.55)
    cm0 = (0, 2.3, 0.15)
    quad(m, MI[cloth], [c0, cm0, c2, c1], double=True)
    quad(m, MI[cloth], [c0, c3, c2, cm0], double=True)
    quad(m, MI[cloth], [(-1.55, 2.18, 1.55), (1.55, 2.18, 1.55), (1.55, 1.82, 1.6), (-1.55, 1.82, 1.6)], double=True)
    lathe(m, CL, [(0.1, 0), (0.17, 0.08), (0.2, 0.24), (0.12, 0.36), (0.14, 0.4)], center=(-0.75, 0.97, 0.5), seg=10)
    lathe(m, CD, [(0.09, 0), (0.16, 0.07), (0.18, 0.2), (0.11, 0.3), (0.13, 0.34)], center=(-0.3, 0.97, 0.62), seg=10)
    lathe(m, SA, [(0.16, 0), (0.27, 0.1), (0.3, 0.22), (0.27, 0.24)], center=(0.55, 0.97, 0.5), seg=12)
    lathe(m, SA, [(0.16, 0), (0.27, 0.1), (0.3, 0.22), (0.27, 0.24)], center=(1.0, 0.97, 0.62), seg=12)
    for k in range(5):
        blob(m, MI["clay"] if k % 2 else MI["cloth_ochre"], (0.55 + rng.uniform(-0.12, 0.12), 1.24, 0.5 + rng.uniform(-0.12, 0.12)), 0.075, seed=130 + k, uv=1.0)
    for k, px in enumerate((-0.9, -0.3, 0.3, 0.9)):
        quad(m, MI["cloth_ochre"] if k % 2 else MI[cloth], [(px - 0.12, 2.42, 0.9), (px + 0.12, 2.42, 0.9), (px + 0.12, 1.95, 0.92), (px - 0.12, 1.95, 0.92)], double=True)
    save(name, m, MATS)

def build_brazier():
    m = G.Mesh("brazier")
    IR = MI["iron"]
    for k in range(3):
        a = k * math.pi * 2 / 3 + 0.5
        tube(m, IR, [(math.cos(a) * 0.42, 0.0, math.sin(a) * 0.42), (math.cos(a) * 0.3, 0.55, math.sin(a) * 0.3), (math.cos(a) * 0.12, 0.86, math.sin(a) * 0.12)], [0.045, 0.04, 0.035], seg=5)
    lathe(m, IR, [(0.1, 0.8), (0.36, 0.9), (0.5, 1.02), (0.52, 1.12), (0.46, 1.12), (0.4, 1.0), (0.12, 0.92)], seg=14)
    for k in range(7):
        a = k * math.pi * 2 / 7
        blob(m, MI["coal"], (math.cos(a) * 0.22, 1.04, math.sin(a) * 0.22), 0.11, seed=140 + k, uv=1.0)
    blob(m, MI["coal"], (0, 1.08, 0), 0.17, seed=149, uv=1.0)
    save("brazier", m, MATS)

def build_stele():
    m = G.Mesh("stele")
    rng = random.Random(431)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    box(m, SC, (1.6, 0.34, 0.9), (0, 0.17, 0), uv=0.6, noise=corner_noise(0.03, 1), col=tint_col(rng, 0.05))
    box(m, SS, (1.15, 1.9, 0.34), (0, 1.29, 0), uv=0.55, noise=corner_noise(0.03, 3), col=tint_col(rng, 0.05))
    box(m, SC, (1.34, 0.18, 0.5), (0, 2.30, 0), uv=0.6)
    box(m, SC, (1.0, 0.16, 0.44), (0, 2.46, 0), uv=0.6)
    box(m, SD, (0.86, 1.55, 0.06), (0, 1.32, 0.18), uv=0.6, col=(0.72, 0.70, 0.66))
    pendant(m, SC, (0, 2.02, 0.24), 0.34, col=(0.98, 0.95, 0.90))
    for k in range(4):
        glyph_strip(m, (0, 0.62 + k * 0.24, 0.22), 0.62 + (0.12 if k % 2 else 0.0), 0.05, 0.04)
    save("stele", m, MATS)

def build_pots():
    m = G.Mesh("pots")
    CL = MI["clay"]; CD = MI["clay_dark"]
    lathe(m, CL, [(0.16, 0), (0.26, 0.12), (0.34, 0.38), (0.3, 0.62), (0.16, 0.8), (0.14, 0.92), (0.2, 1.0), (0.17, 1.02)], center=(0, 0, 0), seg=14)
    lathe(m, CD, [(0.14, 0), (0.24, 0.1), (0.28, 0.3), (0.2, 0.46), (0.22, 0.5)], center=(0.62, 0, 0.18), seg=12)
    lathe(m, CL, [(0.12, 0), (0.3, 0.1), (0.36, 0.26), (0.33, 0.28)], center=(-0.5, 0, 0.3), seg=12)
    lathe(m, CD, [(0.1, 0), (0.2, 0.08), (0.24, 0.22), (0.15, 0.34), (0.17, 0.38)], center=(0.15, 0, 0.72), seg=12)
    save("pots", m, MATS)

def build_boulders():
    for i, (r, sq) in enumerate([(1.5, (1.2, 0.75, 1.0)), (1.1, (0.9, 0.85, 1.25)), (0.8, (1.3, 0.7, 0.9))]):
        m = G.Mesh(f"boulder_{'abc'[i]}")
        blob(m, MI["rock"] if i != 1 else MI["rock_red"], (0, r * sq[1] * 0.45, 0), r, seed=200 + i * 7, squash=sq, rough=0.34, seg=16, rings=10, uv=0.3, flat_bottom=-r * sq[1] * 0.55)
        save(f"boulder_{'abc'[i]}", m, MATS)

def build_pebbles():
    m = G.Mesh("pebbles")
    rng = random.Random(441)
    for i in range(9):
        r = rng.uniform(0.07, 0.2)
        blob(m, MI["rock"] if i % 3 else MI["rock_red"], (rng.uniform(-0.7, 0.7), r * 0.35, rng.uniform(-0.7, 0.7)), r, seed=450 + i, squash=(1.2, 0.6, 1.0), rough=0.3, seg=8, rings=5, uv=0.9)
    save("pebbles", m, MATS)

def build_ruin_arch():
    m = G.Mesh("ruin_arch")
    rng = random.Random(451)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    for side in (-1, 1):
        box(m, SD, (1.2, 4.2, 1.2), (side * 2.7, 2.1, 0), uv=0.35)
        ashlar(m, SS, rng, 1.2, 4.2, 1.2, course_h=0.5, block_w=0.6, alt_mi=SR, alt_p=0.12, xform=G.translate(side * 2.7, 0, 0.6))
        ashlar(m, SS, rng, 1.2, 4.2, 1.2, course_h=0.5, block_w=0.6, alt_mi=SR, alt_p=0.12, xform=G.translate(side * 2.7, 0, -0.6) @ G.rot_y(PI))
        box(m, SC, (1.55, 0.32, 1.55), (side * 2.7, 4.32, 0), uv=0.45)
        box(m, SC, (1.35, 0.22, 1.35), (side * 2.7, 4.58, 0), uv=0.45)
    # broken arch stubs: rest directly on both column capitals (no floating keystone gap or floating pendant)
    for k in (0, 1, 9, 10):
        a = PI * k / 10
        cx = -math.cos(a) * 2.7; cy = 4.68 + math.sin(a) * 2.7
        box(m, SR if k % 2 else SS, (0.72, 0.58, 1.2), (cx, cy, 0), rz=a - PI / 2, uv=0.45, col=tint_col(rng, 0.08))
    # ground the fallen keystone/voussoirs as rubble on the left floor instead of floating mid-air
    pendant(m, SC, (-2.7, 3.25, 0.68), 0.42, col=(0.96, 0.94, 0.90))
    pendant(m, SC, (2.7, 3.25, 0.68), 0.42, col=(0.96, 0.94, 0.90))
    for i in range(6):
        blob(m, SS, (rng.uniform(-3.5, 3.5), 0.25, rng.uniform(-1.2, 1.2)), rng.uniform(0.25, 0.5), seed=210 + i, squash=(1, 0.6, 1), uv=0.5)
    save("ruin_arch", m, MATS)

def build_pillar_ruin():
    m = G.Mesh("pillar_ruin")
    rng = random.Random(461)
    pillar(m, MI["sandstone"], MI["sandstone_carved"], 0, 0, 4.9, r=0.44, seg=8, broken=True, rng=rng)
    save("pillar_ruin", m, MATS)

def build_pedestal():
    m = G.Mesh("pedestal")
    rng = random.Random(471)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    box(m, SC, (4.6, 0.35, 4.6), (0, 0.175, 0), uv=0.45, noise=corner_noise(0.03, 1), col=tint_col(rng, 0.05))
    box(m, SS, (3.9, 0.35, 3.9), (0, 0.525, 0), uv=0.45, noise=corner_noise(0.03, 2), col=tint_col(rng, 0.05))
    box(m, SC, (3.2, 0.75, 3.2), (0, 1.075, 0), uv=0.45, noise=corner_noise(0.03, 5), col=tint_col(rng, 0.05))
    box(m, SC, (3.5, 0.22, 3.5), (0, 1.56, 0), uv=0.45)
    for k in range(4):
        a = k * PI / 2
        pendant(m, SC, (math.sin(a) * 1.66, 1.08, math.cos(a) * 1.66), 0.56, ry=a, col=(0.96, 0.94, 0.90))
        glyph_strip(m, (math.sin(a) * 1.63, 0.72, math.cos(a) * 1.63), 1.5, 0.045, 0.05, ry=a)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, SC, (0.5, 1.3, 0.5), (sx * 1.75, 0.65, sz * 1.75), uv=0.5, col=tint_col(rng, 0.05))
            box(m, SC, (0.62, 0.16, 0.62), (sx * 1.75, 1.38, sz * 1.75), uv=0.5)
    save("pedestal", m, MATS)

def build_statue():
    """Convert legacy dharagarh_statue_base.glb -> assets/models/statue.glb with extracted texture."""
    src = "/data/user/0/ai.antigem/files/home/Chhaya-game-project/assets/legacy_game_models/dharagarh_statue_base.glb"
    d = open(src, "rb").read()
    clen, _ = struct.unpack("<II", d[12:20]); j = json.loads(d[20:20 + clen])
    boff = 20 + clen + 8; binb = d[boff:]
    img = j["images"][0]; bv = j["bufferViews"][img["bufferView"]]
    png = binb[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
    tex_out = os.path.join(ROOT, "assets/textures/props/statue_albedo.png")
    open(tex_out, "wb").write(png)
    mesh, _ = G.load_glb_minimal(src)
    lo, hi = mesh.bounds()
    h = hi[1] - lo[1]
    s = 2.9 / h
    cx = (lo[0] + hi[0]) / 2; cz = (lo[2] + hi[2]) / 2
    xf_m = G.translate(-cx * s, -lo[1] * s, -cz * s) @ G.scale(s)
    mesh.transform(xf_m)
    mat = M("statue", rough=0.86, albedo=TEXREL + "statue_albedo.png", normal=False)
    save("statue", mesh, [mat])

# ====================================================================== VEGETATION
def build_banyan():
    m = G.Mesh("banyan")
    rng = random.Random(505)
    BK = MI["bark"]; LF = MI["leaf_banyan"]
    # trunk with flared base
    tp = np.array([(0, 0, 0), (0.1, 0.8, 0.05), (0.05, 1.8, 0.0), (-0.1, 3.0, -0.1), (0.0, 4.3, 0.0), (0.1, 5.4, 0.05)])
    tr = np.array([1.85, 1.3, 1.08, 0.98, 0.92, 0.86])
    tube(m, BK, tp, tr, seg=12, uv=0.35)
    # buttress roots (smooth)
    for k in range(8):
        a = k * math.pi * 2 / 8 + rng.uniform(-0.2, 0.2)
        pts = root_path(rng, (math.cos(a) * 0.7, 1.7, math.sin(a) * 0.7), (math.cos(a) * rng.uniform(2.4, 3.6), -0.35, math.sin(a) * rng.uniform(2.4, 3.6)), n=12, wig=0.22)
        tube(m, BK, pts, np.linspace(0.52, 0.22, 12), seg=7, uv=0.4)
    # main branches
    ends = []
    nb = 8
    for k in range(nb):
        a = k * math.pi * 2 / nb + rng.uniform(-0.25, 0.25)
        r = rng.uniform(6.0, 9.0)
        y0 = rng.uniform(4.4, 5.6)
        mid = (math.cos(a) * r * 0.5, y0 + rng.uniform(2.2, 3.2), math.sin(a) * r * 0.5)
        end = (math.cos(a) * r, y0 + rng.uniform(3.6, 5.2), math.sin(a) * r)
        pp = catmull([(0, y0, 0), mid, end], 11)
        pp[:, 1] += np.sin(np.linspace(0, PI, 11)) * 0.25
        tube(m, BK, pp, np.linspace(0.62, 0.2, 11), seg=8, uv=0.4)
        ends.append(pp)
        for s in range(3):
            t0 = rng.uniform(0.35, 0.8)
            p0 = pp[int(t0 * 10)]
            a2 = a + rng.uniform(-1.0, 1.0)
            r2 = rng.uniform(2.2, 4.0)
            p1 = p0 + np.array([math.cos(a2) * r2, rng.uniform(0.6, 1.8), math.sin(a2) * r2])
            sp = catmull([p0, (p0 + p1) / 2 + np.array([0, 0.35, 0]), p1], 7)
            tube(m, BK, sp, np.linspace(0.26, 0.1, 7), seg=6, uv=0.4)
            ends.append(sp)
        # prop roots hanging from the main branch
        for s in range(3):
            t0 = rng.uniform(0.3, 0.85)
            p0 = pp[int(t0 * 10)]
            gx = p0[0] * rng.uniform(0.95, 1.15); gz = p0[2] * rng.uniform(0.95, 1.15)
            rp = root_path(rng, p0, (gx, -0.3, gz), n=12, wig=0.16)
            tube(m, BK, rp, np.linspace(0.2, 0.3, 12), seg=6, uv=0.45)
    # canopy: many overlapping leaf-cluster sprigs (smaller cards -> finer, broken-up foliage silhouette)
    for pp in ends:
        for k in range(17):
            p = pp[rng.randint(2, len(pp) - 1)]
            c = (p[0] + rng.uniform(-1.5, 1.5), p[1] + rng.uniform(-0.7, 1.5), p[2] + rng.uniform(-1.5, 1.5))
            w = rng.uniform(1.45, 2.35)
            card(m, LF, (c[0], c[1] - w * 0.42, c[2]), w, w, yaw=rng.uniform(0, 6.28), tilt=rng.uniform(-1.0, 1.0), uv=cell_uv(rng.randint(0, 3)), bend=rng.uniform(-0.55, 0.55))
    # hanging aerial roots from canopy
    for k in range(22):
        a = rng.uniform(0, 6.28); r = rng.uniform(2.5, 8.5)
        y0 = rng.uniform(8.0, 10.5); ln = rng.uniform(2.0, 6.5)
        x = math.cos(a) * r; z = math.sin(a) * r
        rp = root_path(rng, (x, y0, z), (x + rng.uniform(-0.3, 0.3), y0 - ln, z + rng.uniform(-0.3, 0.3)), n=8, wig=0.1)
        tube(m, BK, rp, np.linspace(0.07, 0.03, 8), seg=5, uv=0.5)
    save("banyan", m, MATS)

def build_khejri(name="khejri", seed=606, height=6.0, spread=4.4, cards=130, trunk_r=0.42, card_w=(0.95, 1.45)):
    m = G.Mesh(name)
    rng = random.Random(seed)
    BK = MI["bark"]; LF = MI["leaf_acacia"]
    th = height * 0.42
    tp = np.array([(0, 0, 0), (0.08, th * 0.4, 0.05), (-0.05, th * 0.75, 0.0), (0.0, th, 0.0)])
    tube(m, BK, tp, np.array([trunk_r * 1.35, trunk_r, trunk_r * 0.9, trunk_r * 0.82]), seg=9, uv=0.5)
    ends = []
    nb = 5
    for k in range(nb):
        a = k * math.pi * 2 / nb + rng.uniform(-0.3, 0.3)
        r = spread * rng.uniform(0.65, 1.0)
        p0 = np.array([0, th - 0.1, 0])
        p1 = np.array([math.cos(a) * r * 0.5, th + (height - th) * 0.55, math.sin(a) * r * 0.5])
        p2 = np.array([math.cos(a) * r, th + (height - th) * 0.85 + rng.uniform(-0.2, 0.3), math.sin(a) * r])
        pp = catmull([p0, p1, p2], 8)
        tube(m, BK, pp, np.linspace(trunk_r * 0.62, 0.07, 8), seg=7, uv=0.5)
        ends.append(pp)
        for s in range(2):
            q0 = pp[rng.randint(2, 6)]
            a2 = a + rng.uniform(-1.1, 1.1)
            q1 = q0 + np.array([math.cos(a2) * rng.uniform(1.0, 2.0), rng.uniform(0.3, 0.9), math.sin(a2) * rng.uniform(1.0, 2.0)])
            tube(m, BK, np.linspace(q0, q1, 4), np.linspace(0.1, 0.04, 4), seg=5, uv=0.5)
            ends.append(np.linspace(q0, q1, 4))
    for k in range(cards):
        pp = ends[rng.randint(0, len(ends) - 1)]
        p = pp[rng.randint(1, len(pp) - 1)]
        c = (p[0] + rng.uniform(-1.0, 1.0), p[1] + rng.uniform(-0.30, 0.70), p[2] + rng.uniform(-1.0, 1.0))
        w = rng.uniform(card_w[0], card_w[1])
        card(m, LF, (c[0], c[1] - w * 0.34, c[2]), w, w, yaw=rng.uniform(0, 6.28), tilt=rng.uniform(-1.15, 1.15), uv=cell_uv(rng.randint(0, 3)), bend=rng.uniform(-0.45, 0.45))
    save(name, m, MATS)

def build_snag():
    m = G.Mesh("snag")
    rng = random.Random(707)
    BK = MI["bark"]
    pp = []
    for i in range(9):
        t = i / 8
        pp.append((math.sin(t * 3.1) * 0.35, t * 4.6, math.cos(t * 2.2) * 0.25 - 0.25))
    pp = np.array(pp)
    tube(m, BK, pp, np.linspace(0.42, 0.12, 9), seg=8, uv=0.5)
    for k in range(6):
        i0 = rng.randint(3, 7)
        p0 = pp[i0]
        a = rng.uniform(0, 6.28)
        p1 = p0 + np.array([math.cos(a) * rng.uniform(1.2, 2.4), rng.uniform(0.8, 2.0), math.sin(a) * rng.uniform(1.2, 2.4)])
        mid = (p0 + p1) / 2 + np.array([rng.uniform(-0.3, 0.3), 0.3, rng.uniform(-0.3, 0.3)])
        bp = catmull([p0, mid, p1], 6)
        tube(m, BK, bp, np.linspace(0.14, 0.03, 6), seg=5, uv=0.5)
        if rng.random() < 0.6:
            p2 = p1 + np.array([rng.uniform(-0.9, 0.9), rng.uniform(0.3, 0.9), rng.uniform(-0.9, 0.9)])
            tube(m, BK, catmull([p1, (p1 + p2) / 2 + np.array([0, 0.15, 0]), p2], 4), np.linspace(0.06, 0.02, 4), seg=4, uv=0.5)
    save("snag", m, MATS)

def build_shrub():
    m = G.Mesh("shrub")
    for k in range(3):
        yaw = k * PI / 3
        card(m, MI["shrub_card"], (0, 0, 0), 1.3, 1.1, yaw=yaw, tilt=0.0, uv=cell_uv(k), double=True)
    save("shrub", m, MATS)

def build_grass():
    """Low, wide dry tussock: three crossed cards with a slight outward lean so it reads as a rounded clump."""
    m = G.Mesh("grass")
    rng = random.Random(31)
    for k in range(3):
        yaw = k * PI / 3 + rng.uniform(-0.2, 0.2)
        ox = rng.uniform(-0.10, 0.10); oz = rng.uniform(-0.10, 0.10)
        card(m, MI["grass_card"], (ox, 0, oz), 1.20, 0.80, yaw=yaw, tilt=rng.uniform(-0.10, 0.10), uv=cell_uv(k), double=True)
    save("grass", m, MATS)

def build_grass_blades():
    """Real geometry tussock: 12 arching tapered blades (2 segments each), vertex-colour gradient root -> bleached tip.
    Reads as an actual tuft up close (instanced, wind-patched through uv.y)."""
    m = G.Mesh("grass_blades")
    rng = random.Random(88)
    GB = MI["grass_blade"]
    nb = 12
    for b in range(nb):
        ang = rng.uniform(0, 6.283)
        r0 = rng.uniform(0.01, 0.14)
        bx, bz = math.cos(ang) * r0, math.sin(ang) * r0
        lean_dir = ang + rng.uniform(-0.9, 0.9)
        lean = rng.uniform(0.18, 0.62)
        h = rng.uniform(0.36, 0.78) * (1.0 - 0.22 * abs(lean))
        w0 = rng.uniform(0.032, 0.054)
        ca, sa = math.cos(lean_dir), math.sin(lean_dir)
        # blade plane faces perpendicular to lean dir
        px, pz = -sa, ca
        segs = 2
        P, N, U, C, I = [], [], [], [], []
        g = rng.random()
        base_c = (0.40 + 0.10 * g, 0.34 + 0.08 * g, 0.17 + 0.04 * g)
        tip_c = (0.94 + 0.04 * g, 0.82 + 0.04 * g, 0.50 + 0.06 * g)
        for s in range(segs + 1):
            t = s / segs
            off = lean * h * (t ** 1.8)
            cx = bx + ca * off; cz = bz + sa * off
            cy = h * t * (1.0 - 0.12 * lean * t)
            w = w0 * ((1.0 - t) ** 0.75 + 0.06)
            for side in (-1, 1):
                P.append((cx + px * w * side, cy, cz + pz * w * side))
                N.append((px, 0.35, pz))
                U.append((0.5 + 0.5 * side, t))
                col = tuple(base_c[k] * (1 - t) + tip_c[k] * t for k in range(3))
                C.append(col)
        for s in range(segs):
            a0 = s * 2; a1 = a0 + 1; b0 = a0 + 2; b1 = a0 + 3
            I.extend([(a0, a1, b0), (a1, b1, b0)])
        P = np.array(P); N = np.array(N); C = np.array(C)
        P[:, :] += np.array([rng.uniform(-0.04, 0.04), 0, rng.uniform(-0.04, 0.04)])
        m.add(P, N, np.array(U), col=C, idx=np.array(I), mat=GB, xform=G.translate(rng.uniform(-0.08, 0.08), 0, rng.uniform(-0.08, 0.08)))
    save("grass_blades", m, MATS)

def build_bush_big():
    m = G.Mesh("bush_big")
    for k in range(4):
        yaw = k * PI / 4
        card(m, MI["shrub_card"], (0, 0, 0), 1.9, 1.6, yaw=yaw, tilt=0.0, uv=cell_uv(k % 4), double=True)
    save("bush_big", m, MATS)

def build_sand_drift():
    """Wind-piled sand apron that banks up against walls and boulders. Local +X = long axis,
    crest sits at z ~ -0.32 (tuck against the wall), toe feathers out towards +Z (open ground)."""
    m = G.Mesh("sand_drift")
    rng = random.Random(777)
    nx, nz = 20, 8
    xs = np.linspace(-1.55, 1.55, nx + 1)
    zs = np.linspace(-0.55, 1.05, nz + 1)
    HMAX = 0.50
    P, U, I = [], [], []
    for j in range(nz + 1):
        z = zs[j]
        for i in range(nx + 1):
            x = xs[i]
            ex = max(0.0, 1.0 - (abs(x) / 1.55) ** 2.2) ** 1.25
            if z < -0.30:
                pz = (z + 0.55) / 0.25
            else:
                pz = max(0.0, 1.0 - (z + 0.30) / 1.35) ** 1.55
            wob = 0.88 + 0.12 * math.sin(x * 2.3 + z * 1.7) + 0.06 * math.sin(x * 5.1 - z * 3.3 + 1.0)
            y = HMAX * ex * pz * wob - 0.045
            P.append((x, y, z))
            U.append((x * 0.42, z * 0.42))
    row = nx + 1
    for j in range(nz):
        for i in range(nx):
            a, b, c, d = j * row + i, j * row + i + 1, (j + 1) * row + i, (j + 1) * row + i + 1
            I.extend([(a, b, c), (b, d, c)])
    P = np.array(P); I = np.array(I)
    N = G.compute_normals(P, I)
    m.add(P, N, np.array(U), col=(0.96, 0.92, 0.84), idx=I, mat=MI["sand"])
    save("sand_drift", m, MATS)

def build_altar_path():
    """Worn flagstone processional path leading from the banyan square up to the statue dais:
    uneven sunken slabs with gaps and broken halves, three low threshold steps, a carved pendant
    emblem in the top riser, and fallen rubble along both edges. Guides the eye to the statue."""
    m = G.Mesh("altar_path")
    rng = random.Random(4242)
    PV = MI["paving"]; CB = MI["cobble"]; SC = MI["sandstone_carved"]; SS = MI["sandstone"]
    z = 0.0
    while z > -13.0:
        depth = rng.uniform(0.60, 0.92)
        n = rng.choice([2, 3, 3, 4])
        cuts = sorted(rng.uniform(-1.15, 1.15) for _ in range(n - 1))
        edges = [-1.62] + cuts + [1.62]
        for i in range(n):
            w = (edges[i + 1] - edges[i]) - 0.045
            if w < 0.32:
                continue
            cx = (edges[i + 1] + edges[i]) / 2
            if rng.random() < 0.09:
                continue                                    # missing slab -> sand shows through
            c = [0.92 + rng.uniform(-0.10, 0.07), 0.90 + rng.uniform(-0.10, 0.06), 0.86 + rng.uniform(-0.08, 0.05)]
            if rng.random() < 0.28:                         # broken half slab
                w *= rng.uniform(0.45, 0.72)
                cx = edges[i] + w / 2 + 0.03
            mi_ = PV if rng.random() < 0.82 else CB
            box(m, mi_, (w, 0.07, depth - 0.055), (cx, 0.012 + rng.uniform(-0.012, 0.012), z - depth / 2),
                ry=rng.uniform(-0.03, 0.03), uv=0.5, col=c)
        z -= depth
    # sunken steps rising to the dais
    for (zz, ww, hh) in [(-13.20, 4.0, 0.10), (-13.72, 3.6, 0.19), (-14.24, 3.2, 0.28)]:
        box(m, SC, (ww, hh, 0.54), (0, hh / 2 - 0.02, zz), uv=0.5, col=(0.97, 0.95, 0.91))
        box(m, SS, (ww - 0.5, 0.05, 0.42), (0, hh + 0.005, zz), uv=0.6, col=(0.98, 0.96, 0.92))
    pendant(m, SC, (0, 0.12, -12.90), 0.30, ry=0.0, col=(0.98, 0.96, 0.93))
    # rubble + toppled kerb stones along the verges
    for k in range(34):
        side = rng.choice([-1, 1])
        x = side * rng.uniform(1.82, 3.1); zz = rng.uniform(-13.4, -0.2)
        s = rng.uniform(0.10, 0.34)
        box(m, CB if rng.random() < 0.55 else SS, (s * rng.uniform(1.0, 1.9), s * rng.uniform(0.45, 0.75), s),
            (x, s * 0.16, zz), ry=rng.uniform(0, 3.14), uv=0.5, col=(0.93, 0.90, 0.86))
    save("altar_path", m, MATS)

BUILDERS = {
    "altar_path": build_altar_path, "sand_drift": build_sand_drift,
    "gate": A1.build_gate, "archive": A1.build_archive, "passage": A1.build_passage,
    "house_w": A2.build_house_w, "shelter_e": A2.build_shelter_e, "court_wall": A2.build_court_wall,
    "shrine": A2.build_shrine, "stair_ruin": A2.build_stair_ruin, "door_frame": A2.build_door_frame, "ivy": A2.build_ivy,
    "well": build_well,
    "stall_red": lambda: build_stall("stall_red", "cloth_red"), "stall_ochre": lambda: build_stall("stall_ochre", "cloth_ochre"),
    "stall_indigo": lambda: build_stall("stall_indigo", "cloth_indigo"),
    "brazier": build_brazier, "stele": build_stele, "pots": build_pots, "boulders": build_boulders, "pebbles": build_pebbles,
    "ruin_arch": build_ruin_arch, "pillar_ruin": build_pillar_ruin, "pedestal": build_pedestal, "statue": build_statue,
    "banyan": build_banyan, "khejri": build_khejri,
    "acacia_b": lambda: build_khejri("acacia_b", seed=808, height=7.4, spread=5.2, cards=170, trunk_r=0.36, card_w=(0.82, 1.28)),
    "snag": build_snag, "shrub": build_shrub, "grass": build_grass, "grass_blades": build_grass_blades, "bush_big": build_bush_big,
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(BUILDERS.keys())
    for n in names:
        print("building", n)
        BUILDERS[n]()
