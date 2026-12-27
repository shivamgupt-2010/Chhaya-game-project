#!/usr/bin/env python3
"""Dharagarh architecture builders (part 1): hero gate, royal archive, false-Devan passage.
v2 "weathered sandstone" pass: ashlar block masonry with per-block tint, chhajja cornices,
corbelled arches, recessed niches, the repeated Dharagarh pendant motif, broken sections."""
import os, sys, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G
from propkit import *

MATS = std_materials()
RNG = random.Random(42)
PI = math.pi

def corner_noise(amp, seed=0.0):
    def fn(q):
        out = np.zeros_like(q)
        for k in range(len(q)):
            key = np.round(q[k] * 5.3) + seed * 13.1
            out[k] = [math.sin(key[0] * 12.9898 + key[1] * 78.233 + key[2] * 37.719) * amp,
                      math.sin(key[0] * 39.346 + key[1] * 11.135 + key[2] * 83.155) * amp,
                      math.sin(key[0] * 73.156 + key[1] * 52.235 + key[2] * 9.151) * amp]
        return out
    return fn

def glyph_strip(mesh, center, w, h, d, ry=0.0, mi=None, rx=0.0, rz=0.0):
    box(mesh, MI["glyph_glow"] if mi is None else mi, (w, h, d), center, ry=ry, rx=rx, rz=rz, uv=1.0)

def drape_root(mesh, mi, rng, x_top, x_bot, y_top, y_bot, z_face, r0, r1, n=30, wig=1.0, seg=8,
               z_top=4.2, z_lip=6.35, y_lip=14.05, uv=0.45):
    """Smooth thick root that comes over a cornice lip and drapes down a wall face."""
    ph = rng.uniform(0, 6.28); ph2 = rng.uniform(0, 6.28)
    ctl = [(x_top, y_top, z_top),
           (x_top + (x_bot - x_top) * 0.03, y_lip + 0.16, z_lip - 0.25),
           (x_top + (x_bot - x_top) * 0.07, y_lip - 0.22, z_lip + 0.02)]
    steps = 7
    for i in range(1, steps + 1):
        t = i / steps
        y = (y_lip - 0.3) - ((y_lip - 0.3) - y_bot) * t
        x = x_top + (x_bot - x_top) * (0.07 + 0.93 * t) + math.sin(t * PI * 1.7 + ph) * wig * (math.sin(t * PI) ** 0.7)
        z = z_face + 0.22 + 0.20 * abs(math.sin(t * PI * 2.3 + ph2)) + 0.5 * max(0.0, t - 0.84) / 0.16
        ctl.append((x, y, z))
    pts = catmull(ctl, n)
    t = np.linspace(0, 1, n)
    radii = r0 + (r1 - r0) * t ** 0.9
    radii = radii * (1.0 + 0.16 * np.sin(t * PI))
    tube(mesh, mi, pts, radii, seg=seg, uv=uv)
    return pts

def guardian_figure(mesh, mi, center, s=1.0, ry=0.0, col=None):
    """Stylised standing guardian statue (~2.1 m at s=1)."""
    tmp = G.Mesh("g")
    lathe(tmp, mi, [(0.36, 0.0), (0.32, 0.35), (0.24, 0.8), (0.20, 1.05)], center=(0, 0, 0), seg=10, uv=0.9, col=col)
    box(tmp, mi, (0.48, 0.62, 0.28), (0, 1.36, 0), uv=0.9, col=col)
    box(tmp, mi, (0.66, 0.14, 0.30), (0, 1.68, 0), uv=0.9, col=col)
    for sx in (-1, 1):
        box(tmp, mi, (0.13, 0.62, 0.15), (sx * 0.34, 1.34, 0.02), rz=sx * 0.10, uv=0.9, col=col)
    blob(tmp, mi, (0, 1.90, 0.0), 0.18, seed=11, squash=(0.95, 1.1, 0.9), rough=0.06, seg=10, rings=6, uv=0.9, col=col)
    lathe(tmp, mi, [(0.20, 0.0), (0.24, 0.10), (0.14, 0.22), (0.05, 0.34), (0.0, 0.40)], center=(0, 2.02, 0), seg=10, uv=0.9, col=col)
    mesh.add_mesh(tmp, xform=xf(center, ry, s=s))

# ====================================================================== GATE (hero landmark)
def build_gate():
    """Root-crowned Torana of Dharagarh: battered ashlar pylons, corbelled arch, chhatri crown,
    pendant friezes, niches with guardians, banyan roots draped over the front."""
    m = G.Mesh("gate")
    rng = random.Random(101)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    BK = MI["bark"]; MS = MI["rock_moss"]; PV = MI["paving"]; GS = MI["glyph_stone"]; GL = MI["glyph_glow"]

    # ---------------- pylons
    for side in (-1, 1):
        cx = side * 10.0
        # stepped plinth
        box(m, SC, (11.9, 0.85, 11.9), (cx, 0.425, 0), uv=0.35, noise=corner_noise(0.05, side + 1), col=tint_col(rng, 0.05))
        box(m, SS, (11.4, 0.65, 11.4), (cx, 1.175, 0), uv=0.35, noise=corner_noise(0.04, side + 2), col=tint_col(rng, 0.05))
        box(m, SC, (10.95, 0.50, 10.95), (cx, 1.75, 0), uv=0.35, noise=corner_noise(0.04, side + 3), col=tint_col(rng, 0.05))
        # shaft core + ashlar cladding on front / inner / outer faces
        box(m, SD, (10.2, 11.4, 10.0), (cx, 7.7, 0), uv=0.3)
        ashlar(m, SS, rng, 10.2, 11.4, 1.0, course_h=0.60, block_w=1.45, base_y=2.0, alt_mi=SR, alt_p=0.10,
               xform=G.translate(cx, 0, 5.0))
        ashlar(m, SS, rng, 10.0, 11.4, 1.0, course_h=0.60, block_w=1.45, base_y=2.0, alt_mi=SR, alt_p=0.10,
               xform=G.translate(side * 4.9, 0, 0) @ G.rot_y(-side * PI / 2))
        ashlar(m, SS, rng, 10.0, 11.4, 1.0, course_h=0.60, block_w=1.45, base_y=2.0, alt_mi=SR, alt_p=0.10,
               xform=G.translate(side * 15.1, 0, 0) @ G.rot_y(side * PI / 2))
        # carved horizontal bands
        for by in (4.95, 8.35, 11.75):
            box(m, SC, (10.55, 0.30, 10.35), (cx, by, 0), uv=0.5, col=tint_col(rng, 0.04))
            box(m, SD, (10.62, 0.09, 10.42), (cx, by - 0.20, 0), uv=0.5)
        # inner corner pilaster strip
        box(m, SC, (0.55, 11.4, 0.42), (side * 5.25, 7.7, 5.12), uv=0.5, col=tint_col(rng, 0.04))
        # --- front face: big guardian niche + pendant
        nx = cx
        niche(m, SC, SD, (nx, 2.85, 5.0), 2.05, 3.25, depth=0.36, arch=True)
        guardian_figure(m, SC, (nx, 2.95, 4.70), s=1.0, col=(0.92, 0.90, 0.86))
        for k in range(3):
            glyph_strip(m, (nx, 3.25 + k * 0.52, 4.72), 1.15, 0.045, 0.04)
        pendant(m, SC, (nx, 6.95, 5.14), 0.66, col=(0.96, 0.94, 0.90))
        # small upper niches with pendants
        for ox in (-2.75, 2.75):
            niche(m, SC, SD, (nx + ox, 9.05, 5.0), 1.15, 1.65, depth=0.30, arch=True)
            pendant(m, SC, (nx + ox, 9.72, 5.10), 0.42, simple=True, col=(0.95, 0.93, 0.88))
        # pendant frieze row
        for k in range(5):
            pendant(m, SC, (nx - 3.6 + k * 1.8, 12.42, 5.14), 0.50, simple=True, col=(0.95, 0.93, 0.88))
        # --- inner face niches (facing the opening)
        for nz in (-2.3, 2.3):
            niche(m, SC, SD, (side * 4.9, 3.3, nz), 1.3, 2.3, depth=0.30, ry=-side * PI / 2)
            pendant(m, SC, (side * 4.86, 4.02, nz), 0.44, simple=True, ry=-side * PI / 2, col=(0.95, 0.93, 0.88))
        # --- pylon cornice + parapet + merlons
        cornice(m, SC, rng, 11.3, 13.4, depth=0.85, thick=0.26, xform=G.translate(cx, 0, 5.0), front=0.0)
        cornice(m, SC, rng, 10.6, 13.4, depth=0.70, thick=0.26, xform=G.translate(side * 15.1, 0, 0) @ G.rot_y(side * PI / 2), front=0.0)
        cornice(m, SC, rng, 10.6, 13.4, depth=0.55, thick=0.26, xform=G.translate(side * 4.9, 0, 0) @ G.rot_y(-side * PI / 2), front=0.0)
        box(m, SC, (10.4, 0.62, 0.5), (cx, 13.98, 4.72), uv=0.5, col=tint_col(rng, 0.05))
        if side < 0:
            merlons(m, SC, rng, 10.2, 14.29, step=1.02, w=0.58, h=0.52, d=0.44, xform=G.translate(cx, 0, 5.0), front=0.0)
        else:
            merlons(m, SC, rng, 10.2, 14.29, step=1.02, w=0.58, h=0.52, d=0.44, xform=G.translate(cx, 0, 5.0), front=0.0,
                    skip_fn=lambda bx: bx > 1.2)
            # broken parapet section + rubble
            box(m, SC, (3.6, 0.34, 0.5), (cx + 3.2, 13.84, 4.72), uv=0.5, col=tint_col(rng, 0.06))
            for i in range(4):
                blob(m, SS, (cx + 2.0 + i * 0.85 + rng.uniform(-0.2, 0.2), 14.05 + rng.uniform(-0.05, 0.1), 4.7 + rng.uniform(-0.25, 0.25)),
                     rng.uniform(0.22, 0.38), seed=300 + i, squash=(1.2, 0.7, 1.0), rough=0.3, seg=9, rings=6, uv=0.5)
        # --- corner kiosk (chhatri) on pylon top
        kx, kz = cx, -0.9
        box(m, SC, (2.9, 0.30, 2.9), (kx, 14.05, kz), uv=0.5, col=tint_col(rng, 0.05))
        box(m, SC, (2.5, 0.16, 2.5), (kx, 14.28, kz), uv=0.5, col=tint_col(rng, 0.05))
        if side < 0:
            for sx in (-1, 1):
                for sz in (-1, 1):
                    cyl(m, SC, 0.17, 0.15, 1.85, center=(kx + sx * 0.95, 14.36, kz + sz * 0.95), seg=8, uv=0.7)
            box(m, SC, (2.3, 0.22, 0.26), (kx, 16.32, kz + 0.95), uv=0.6)
            box(m, SC, (2.3, 0.22, 0.26), (kx, 16.32, kz - 0.95), uv=0.6)
            box(m, SC, (0.26, 0.22, 2.1), (kx + 0.95, 16.32, kz), uv=0.6)
            box(m, SC, (0.26, 0.22, 2.1), (kx - 0.95, 16.32, kz), uv=0.6)
            lathe(m, SC, [(1.68, 0.0), (1.68, 0.16), (1.46, 0.32), (1.16, 0.62), (0.76, 0.92), (0.36, 1.12), (0.10, 1.24), (0.0, 1.28)],
                  center=(kx, 16.44, kz), seg=14, uv=0.6)
            cyl(m, SC, 0.06, 0.04, 0.42, center=(kx, 17.70, kz), seg=6, uv=0.8)
            blob(m, SC, (kx, 18.16, kz), 0.11, seed=31, rough=0.05, seg=8, rings=5, uv=0.8)
        else:
            # half-collapsed kiosk: two standing pillars, one stump, no dome
            cyl(m, SC, 0.17, 0.15, 1.85, center=(kx - 0.95, 14.36, kz + 0.95), seg=8, uv=0.7)
            cyl(m, SC, 0.17, 0.15, 1.85, center=(kx - 0.95, 14.36, kz - 0.95), seg=8, uv=0.7)
            cyl(m, SC, 0.17, 0.16, 0.7, center=(kx + 0.95, 14.36, kz + 0.95), seg=8, uv=0.7)
            blob(m, SC, (kx + 0.95, 15.1, kz + 0.95), 0.2, seed=33, squash=(1, 0.5, 1), rough=0.3, seg=8, rings=5, uv=0.7)
            box(m, SC, (2.3, 0.22, 0.26), (kx, 16.32, kz - 0.95), uv=0.6, rz=0.06)
            for i in range(3):
                blob(m, SS, (kx + 0.4 + i * 0.5, 14.42, kz + rng.uniform(-0.6, 0.6)), rng.uniform(0.2, 0.34), seed=340 + i, squash=(1.2, 0.65, 1.0), rough=0.3, seg=8, rings=5, uv=0.5)

    # ---------------- corbelled arch (torana) over the opening
    for k in range(7):
        y = 8.4 + 0.42 * k + 0.21
        inner = 4.6 - 0.62 * (k + 1)
        for side in (-1, 1):
            x0 = inner; x1 = 4.9
            mi = SR if k % 2 else SS
            box(m, mi, (x1 - x0, 0.42, 9.8), (side * (x0 + x1) / 2, y, 0), uv=0.4, col=tint_col(rng, 0.07))
    # ---------------- lintel
    box(m, SD, (10.6, 1.36, 9.8), (0, 12.02, 0), uv=0.3)
    ashlar(m, SS, rng, 10.6, 1.36, 1.0, course_h=0.45, block_w=1.3, base_y=11.34, alt_mi=SR, alt_p=0.12,
           xform=G.translate(0, 0, 5.0))
    # central pendant emblem in a recessed panel
    box(m, SD, (3.0, 1.24, 0.10), (0, 12.02, 5.02), uv=0.5, col=(0.72, 0.70, 0.66))
    pendant(m, SC, (0, 12.08, 5.20), 1.12, col=(1.0, 0.97, 0.92))
    glyph_strip(m, (0, 11.50, 5.12), 1.7, 0.05, 0.05)
    # ---------------- frieze with pendant row
    box(m, SD, (31.8, 1.0, 10.6), (0, 13.2, 0), uv=0.3)
    ashlar(m, SS, rng, 31.8, 1.0, 0.9, course_h=0.5, block_w=1.3, base_y=12.7, alt_mi=SR, alt_p=0.10,
           xform=G.translate(0, 0, 5.3))
    ashlar(m, SS, rng, 31.8, 1.0, 0.9, course_h=0.5, block_w=1.3, base_y=12.7, alt_mi=SR, alt_p=0.10,
           xform=G.translate(0, 0, -5.3) @ G.rot_y(PI))
    for k in range(15):
        pendant(m, SC, (-14.0 + k * 2.0, 13.22, 5.44), 0.50, simple=True, col=(0.96, 0.94, 0.90))
    # ---------------- main chhajja cornice
    cornice(m, SC, rng, 32.6, 13.7, depth=1.30, thick=0.30, xform=G.translate(0, 0, 5.3), front=0.0)
    cornice(m, SC, rng, 32.6, 13.7, depth=1.30, thick=0.30, xform=G.translate(0, 0, -5.3) @ G.rot_y(PI), front=0.0)
    for side in (-1, 1):
        cornice(m, SC, rng, 10.6, 13.7, depth=1.0, thick=0.30, xform=G.translate(side * 15.9, 0, 0) @ G.rot_y(side * PI / 2), front=0.0)
    # parapet + merlons (broken on the right)
    box(m, SC, (32.2, 0.62, 0.5), (0, 14.31, 5.05), uv=0.5, col=tint_col(rng, 0.04))
    box(m, SC, (32.2, 0.62, 0.5), (0, 14.31, -5.05), uv=0.5, col=tint_col(rng, 0.04))
    merlons(m, SC, rng, 32.0, 14.62, step=1.05, w=0.58, h=0.52, d=0.44, xform=G.translate(0, 0, 5.3), front=0.0,
            skip_fn=lambda bx: abs(bx) < 3.7 or bx > 9.8 or bx < -15.0)
    merlons(m, SC, rng, 32.0, 14.62, step=1.05, w=0.58, h=0.52, d=0.44, xform=G.translate(0, 0, -5.3) @ G.rot_y(PI), front=0.0,
            skip_fn=lambda bx: abs(bx) < 3.7)
    # ---------------- chhatri crown
    box(m, SC, (7.2, 0.55, 5.8), (0, 14.28, 0), uv=0.4, noise=corner_noise(0.04, 21), col=tint_col(rng, 0.04))
    box(m, SC, (6.6, 0.20, 5.2), (0, 14.66, 0), uv=0.4, col=tint_col(rng, 0.04))
    for sx in (-1, 1):
        for sz in (-1, 1):
            pillar(m, SS, SC, sx * 2.7, sz * 2.0, 2.45, r=0.27, seg=8, y0=14.76, rng=rng, uv=0.7)
    for sz in (-1, 1):
        box(m, SC, (6.3, 0.32, 0.36), (0, 17.36, sz * 2.0), uv=0.6, col=tint_col(rng, 0.04))
    for sx in (-1, 1):
        box(m, SC, (0.36, 0.32, 4.7), (sx * 2.7, 17.36, 0), uv=0.6, col=tint_col(rng, 0.04))
    lathe(m, SC, [(3.3, 0.0), (3.3, 0.20), (3.0, 0.38), (2.6, 0.75), (2.0, 1.18), (1.25, 1.56), (0.6, 1.80), (0.22, 1.92), (0.0, 1.98)],
          center=(0, 17.52, 0), seg=18, uv=0.5)
    cyl(m, SC, 0.11, 0.07, 0.5, center=(0, 19.46, 0), seg=8, uv=0.8)
    blob(m, SC, (0, 20.02, 0), 0.19, seed=41, rough=0.05, seg=10, rings=6, uv=0.8)
    cyl(m, SC, 0.035, 0.02, 0.5, center=(0, 20.16, 0), seg=6, uv=0.8)
    # hanging pendant in the chhatri opening
    pendant(m, SC, (0, 16.62, 2.22), 0.86, col=(1.0, 0.97, 0.92))
    glyph_strip(m, (0, 16.05, 2.20), 0.9, 0.04, 0.04)
    # corner spires on the chhatri platform
    for sx in (-1, 1):
        for sz in (-1, 1):
            lathe(m, SC, [(0.24, 0.0), (0.24, 0.10), (0.16, 0.22), (0.10, 0.42), (0.03, 0.62), (0.0, 0.70)], center=(sx * 3.25, 14.76, sz * 2.55), seg=8, uv=0.8)
    # ---------------- threshold steps
    box(m, PV, (13.8, 0.20, 1.35), (0, 0.10, 5.60), uv=0.5, noise=corner_noise(0.03, 51))
    box(m, PV, (15.2, 0.14, 1.05), (0, 0.07, 6.65), uv=0.5, noise=corner_noise(0.03, 52))
    box(m, PV, (16.6, 0.10, 1.05), (0, 0.05, 7.62), uv=0.5, noise=corner_noise(0.03, 53))

    # ---------------- banyan roots draped over the front
    roots = [(-11.6, -13.2, 0.62), (-2.0, -0.2, 0.70), (7.4, 9.4, 0.66)]
    for i, (xt, xb, r0) in enumerate(roots):
        pts = drape_root(m, BK, rng, xt, xb, 14.9, 0.05, 5.06, r0, 0.24, n=34, wig=1.15, seg=9)
        # side branches
        for b in range(2):
            k0 = rng.randint(9, 24)
            p0 = pts[k0]
            ex = p0[0] + rng.choice([-1, 1]) * rng.uniform(1.8, 3.0)
            ey = max(0.1, p0[1] - rng.uniform(2.6, 4.6))
            bp = root_path(rng, p0, (ex, ey, 5.42), n=16, wig=0.35)
            bp[:, 2] = 5.30 + 0.16 * np.abs(np.sin(np.linspace(0, 5, 16) + b))
            tube(m, BK, bp, np.linspace(r0 * 0.48, 0.07, 16), seg=7, uv=0.45)
    # horizontal roots across frieze / lintel
    for i, (y0, y1, r0) in enumerate([(13.25, 13.05, 0.34), (12.55, 12.75, 0.26), (11.95, 11.75, 0.30), (13.5, 13.35, 0.22)]):
        ctl = [(-15.4, y0, 5.55), (-8.0, y0 - 0.35 + rng.uniform(-0.2, 0.2), 5.62), (0.0, (y0 + y1) / 2 - 0.25, 5.66),
               (8.0, y1 - 0.3 + rng.uniform(-0.2, 0.2), 5.62), (15.4, y1, 5.55)]
        pts = catmull(ctl, 34)
        tube(m, BK, pts, np.linspace(r0, r0 * 0.55, 34), seg=8, uv=0.45)
    # aerial roots hanging from the cornice
    for i in range(16):
        x = rng.uniform(-4.3, 4.3) if i < 11 else rng.uniform(-14.5, 14.5)
        y0 = 13.68 if i < 11 else 13.68
        ln = rng.uniform(1.4, 4.6) if i < 11 else rng.uniform(0.8, 2.2)
        z = rng.uniform(5.75, 6.35) if i < 11 else rng.uniform(5.6, 6.4)
        ctl = [(x, y0, z), (x + rng.uniform(-0.25, 0.25), y0 - ln * 0.5, z + rng.uniform(-0.12, 0.12)), (x + rng.uniform(-0.3, 0.3), y0 - ln, z + rng.uniform(-0.15, 0.15))]
        pts = catmull(ctl, 10)
        tube(m, BK, pts, np.linspace(0.065, 0.028, 10), seg=5, uv=0.5)
    # moss caps on the cornice and root bases
    for i in range(9):
        blob(m, MS, (rng.uniform(-14, 14), 14.04, rng.uniform(5.55, 6.45)), rng.uniform(0.7, 1.5), seed=20 + i, squash=(1.3, 0.16, 0.9), rough=0.3, seg=10, rings=6, uv=0.35)
    for (xt, xb, r0) in roots:
        blob(m, MS, (xb, 0.16, 5.55), 0.75, seed=60 + int(abs(xb)), squash=(1.2, 0.22, 1.0), rough=0.3, seg=10, rings=6, uv=0.35)
    save("gate", m, MATS)

# ====================================================================== ARCHIVE
def build_archive():
    m = G.Mesh("archive")
    rng = random.Random(202)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    WD = MI["wood"]; PV = MI["paving"]; GL = MI["glyph_glow"]
    # floor + front steps
    box(m, PV, (40.0, 0.3, 36.0), (0, -0.03, 0), uv=0.35)
    box(m, PV, (24.0, 0.16, 1.2), (0, 0.02, 18.6), uv=0.35)
    box(m, PV, (28.0, 0.16, 1.2), (0, -0.06, 19.8), uv=0.35)
    box(m, PV, (32.0, 0.16, 1.2), (0, -0.14, 21.0), uv=0.35)
    # ---------------- back wall
    box(m, SD, (40.0, 11.0, 1.4), (0, 5.5, -17.0), uv=0.3)
    ashlar(m, SS, rng, 40.0, 11.0, 1.0, course_h=0.62, block_w=1.55, alt_mi=SR, alt_p=0.10, xform=G.translate(0, 0, -16.3))
    cornice(m, SC, rng, 41.2, 11.0, depth=0.85, thick=0.28, xform=G.translate(0, 0, -16.3), front=0.0)
    box(m, SC, (40.6, 0.6, 0.5), (0, 11.62, -16.55), uv=0.5, col=tint_col(rng, 0.04))
    merlons(m, SC, rng, 40.2, 11.92, step=1.1, w=0.6, h=0.55, d=0.46, xform=G.translate(0, 0, -16.3), front=0.0,
            skip_fn=lambda bx: 8.5 < bx < 14.5)
    for i in range(4):
        blob(m, SS, (9.2 + i * 1.2, 11.75 + rng.uniform(-0.05, 0.1), -16.6 + rng.uniform(-0.2, 0.2)), rng.uniform(0.24, 0.4), seed=400 + i, squash=(1.2, 0.7, 1.0), rough=0.3, seg=9, rings=6, uv=0.5)
    # ---------------- side walls
    for side in (-1, 1):
        box(m, SD, (1.4, 9.4, 15.0), (side * 19.3, 4.7, -9.5), uv=0.3)
        xf_side = G.translate(side * 18.6, 0, -9.5) @ G.rot_y(-side * PI / 2)
        ashlar(m, SS, rng, 15.0, 9.4, 1.0, course_h=0.58, block_w=1.4, alt_mi=SR, alt_p=0.10, xform=xf_side)
        cornice(m, SC, rng, 15.3, 9.4, depth=0.7, thick=0.26, xform=xf_side, front=0.0)
        box(m, SC, (0.5, 0.55, 15.1), (side * 18.85, 9.95, -9.5), uv=0.5, col=tint_col(rng, 0.04))
        merlons(m, SC, rng, 15.0, 10.22, step=1.05, w=0.58, h=0.5, d=0.44, xform=xf_side, front=0.0)
        for nz in (-14.0, -10.0, -6.0, -2.0):
            niche(m, SC, SD, (side * 18.6, 4.3, nz), 1.75, 2.9, depth=0.32, ry=-side * PI / 2)
            for g in range(2):
                glyph_strip(m, (side * 18.30, 5.05 + g * 0.55, nz), 1.15, 0.05, 0.04, ry=-side * PI / 2)
    # ---------------- pillars
    for side in (-1, 1):
        for pz in (-14.0, -10.0, -6.0, -2.0, 2.0):
            pillar(m, SS, SC, side * 12.0, pz, 7.65, r=0.42, seg=8, broken=(side == -1 and pz == -10.0), rng=rng)
    for px in (-16.5, -5.5, 5.5, 16.5):
        pillar(m, SS, SC, px, 5.5, 7.65, r=0.42, seg=8, broken=(px == 5.5), rng=rng)
    # beams
    for pz in (-14.0, -10.0, -6.0, -2.0, 2.0, 5.5):
        box(m, WD, (27.0, 0.5, 0.45), (0, 8.0, pz), uv=0.6)
    for side in (-1, 1):
        box(m, WD, (0.45, 0.5, 21.5), (side * 12.0, 8.0, -4.25), uv=0.6)
    # roof slabs over the back half (some missing / tilted)
    for ri, rz in enumerate((-14.2, -10.2, -6.2)):
        for ci in range(8):
            if rng.random() < (0.12 + 0.16 * ri):
                continue
            cx = -16.8 + ci * 4.8 + 2.4
            tilt = rng.uniform(-0.05, 0.05)
            box(m, SS, (4.45, 0.42, 3.85), (cx, 8.62 + rng.uniform(-0.04, 0.04), rz), uv=0.35, rx=tilt, col=tint_col(rng, 0.08))
    # ---------------- back relief
    box(m, SC, (18.0, 9.0, 0.4), (0, 5.6, -16.0), uv=0.35, noise=corner_noise(0.05, 61))
    box(m, SD, (14.0, 7.0, 0.3), (0, 5.4, -15.84), uv=0.4, col=(0.78, 0.76, 0.72))
    for k in range(12):
        a = k * PI * 2 / 12
        r = 4.15
        glyph_strip(m, (math.sin(a) * r, 5.6 + math.cos(a) * r, -15.66), 0.10, 1.3, 0.08, rz=-a)
    for k in range(16):
        a = k * PI * 2 / 16
        box(m, SC, (0.55, 0.36, 0.42), (math.sin(a) * 2.85, 5.6 + math.cos(a) * 2.85, -15.64), rz=-a, uv=0.6, col=tint_col(rng, 0.06))
    pendant(m, SC, (0, 5.6, -15.56), 1.5, col=(1.0, 0.97, 0.92))
    for side in (-1, 1):
        for g in range(7):
            glyph_strip(m, (side * 6.6, 2.5 + g * 0.85, -15.66), 1.3, 0.06, 0.06)
            glyph_strip(m, (side * 8.0, 2.5 + g * 0.85, -15.66), 0.45, 0.06, 0.06)
    # ---------------- dais + pedestal + orb
    box(m, PV, (15.0, 0.7, 6.4), (0, 0.47, -13.6), uv=0.4)
    box(m, PV, (9.0, 0.35, 0.9), (0, 0.29, -10.0), uv=0.4)
    box(m, PV, (11.0, 0.35, 0.9), (0, 0.12, -9.2), uv=0.4)
    box(m, SC, (3.0, 1.0, 3.0), (0, 1.32, -13.8), uv=0.45, noise=corner_noise(0.03, 62))
    box(m, SC, (3.4, 0.3, 3.4), (0, 1.95, -13.8), uv=0.45)
    for k in range(4):
        a = k * PI / 2
        pendant(m, SC, (math.sin(a) * 1.55, 1.34, -13.8 + math.cos(a) * 1.55), 0.56, ry=a, col=(0.96, 0.94, 0.90))
        glyph_strip(m, (math.sin(a) * 1.53, 0.92, -13.8 + math.cos(a) * 1.53), 1.2, 0.045, 0.05, ry=a)
    blob(m, MI["orb_glow"], (0, 4.5, -13.8), 1.05, seed=5, rough=0.12, uv=1.0)
    for k in range(20):
        a = k * PI * 2 / 20
        box(m, SC, (0.42, 0.22, 0.26), (math.sin(a) * 1.85, 4.5 + math.cos(a) * 0.55, -13.8 + math.cos(a) * 1.75), ry=a, rz=-a * 0.6, uv=0.7, col=tint_col(rng, 0.06))
    # rubble
    for i in range(10):
        blob(m, SS, (rng.uniform(-17, 17), 0.25, rng.uniform(-15, 8)), rng.uniform(0.25, 0.6), seed=50 + i, squash=(1, 0.6, 1), uv=0.5)
    save("archive", m, MATS)

# ====================================================================== PASSAGE
def build_passage():
    m = G.Mesh("passage")
    rng = random.Random(303)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    PV = MI["paving"]; RT = MI["rune_teal"]; GL = MI["glyph_glow"]
    box(m, PV, (24.0, 0.2, 6.6), (0, -0.1, 0), uv=0.45)
    for side in (-1, 1):
        # outer wall core + inner ashlar face
        box(m, SD, (23.0, 4.9, 1.2), (0, 2.45, side * 3.25), uv=0.3)
        ashlar(m, SS, rng, 23.0, 4.9, 0.9, course_h=0.55, block_w=1.35, alt_mi=SR, alt_p=0.10,
               xform=G.translate(0, 0, side * 2.65) @ (G.rot_y(0) if side < 0 else G.rot_y(PI)))
        # top coping
        box(m, SC, (23.2, 0.3, 1.5), (0, 4.95, side * 3.25), uv=0.45, col=tint_col(rng, 0.04))
        # inner pillars
        for px in (-8.0, -4.0, 0.0, 4.0, 8.0):
            pillar(m, SS, SC, px, side * 2.35, 4.35, r=0.30, seg=8, rng=rng, uv=0.6)
        # rune strips on the inner wall
        for k in range(8):
            rx = -10.0 + k * 2.85
            box(m, RT, (1.05, 0.07, 0.05), (rx, 2.55, side * 2.60), uv=1.0)
            box(m, RT, (0.07, 0.8, 0.05), (rx + 0.45, 2.15, side * 2.60), uv=1.0)
    # ceiling slabs (one gap for a light shaft)
    for k in range(4):
        if k == 2:
            continue
        cx = -8.6 + k * 5.75
        box(m, SS, (5.7, 0.55, 7.8), (cx, 5.1, 0), uv=0.3, noise=corner_noise(0.06, 40 + k), col=tint_col(rng, 0.06))
    # entrance portal (east, +X)
    for side in (-1, 1):
        box(m, SC, (1.5, 5.6, 1.5), (11.6, 2.8, side * 3.3), uv=0.4, noise=corner_noise(0.05, side + 60), col=tint_col(rng, 0.05))
        box(m, SC, (1.9, 0.4, 1.9), (11.6, 5.75, side * 3.3), uv=0.45)
    box(m, SC, (1.7, 1.1, 8.6), (11.6, 6.0, 0), uv=0.4, noise=corner_noise(0.05, 61))
    box(m, SC, (2.1, 0.35, 9.2), (11.6, 6.72, 0), uv=0.45)
    pendant(m, SC, (12.5, 6.0, 0), 0.62, ry=PI / 2, col=(0.96, 0.94, 0.90))
    for k in range(5):
        glyph_strip(m, (12.48, 5.85, -2.4 + k * 1.2), 0.05, 0.5, 0.6)
    # false door (west, -X)
    box(m, SD, (0.5, 4.4, 3.6), (-11.3, 2.2, 0), uv=0.4)
    box(m, SC, (0.7, 4.6, 0.7), (-11.25, 2.3, -1.65), uv=0.45, col=tint_col(rng, 0.05))
    box(m, SC, (0.7, 4.6, 0.7), (-11.25, 2.3, 1.65), uv=0.45, col=tint_col(rng, 0.05))
    box(m, SC, (0.8, 0.8, 4.2), (-11.25, 4.75, 0), uv=0.45)
    box(m, SD, (0.2, 3.7, 2.3), (-11.02, 1.95, 0), uv=0.5, col=(0.72, 0.70, 0.66))
    pendant(m, SC, (-10.92, 4.72, 0), 0.52, ry=-PI / 2, col=(0.96, 0.94, 0.90))
    for k in range(5):
        box(m, RT, (0.06, 0.08, 1.5), (-10.9, 0.75 + k * 0.62, 0), uv=1.0)
    for k in range(8):
        a = k * PI / 4
        box(m, RT, (0.06, 0.42, 0.10), (-10.9, 2.35 + math.sin(a) * 0.55, math.cos(a) * 0.55), rx=a, uv=1.0)
    for i in range(6):
        blob(m, SS, (rng.uniform(-10, 10), 0.2, rng.choice([-1, 1]) * rng.uniform(2.0, 2.5)), rng.uniform(0.2, 0.4), seed=70 + i, squash=(1, 0.6, 1), uv=0.5)
    save("passage", m, MATS)
