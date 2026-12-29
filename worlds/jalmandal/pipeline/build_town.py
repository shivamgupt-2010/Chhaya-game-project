#!/usr/bin/env python3
"""JALMANDAL landmark builders — part 3: drowned bazaar, aqueduct mill, NW outlook."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import glb as G
import propkit as K
from propkit import (box, cyl, tube, quad, lathe, blob, card, cell_uv, save, catmull, root, tint_col, ashlar,
                     arch_ring, cornice, merlons, niche, pillar, dome, chhatri, shikhara, jharokha,
                     wall_with_arches, stair_flight, lantern, xf, MI, std_materials)
import jhelpers as JH
from jhelpers import balustrade, platform, pier, petal, orb_sphere, ring_of_blocks, rail_line, arch_curve_ring
from build_palace import hang_lamp
import world_def as W
PI = math.pi
MATS = std_materials()


def strung_lights(m, rng, p0, p1, n=5, sag=0.5, glow=None):
    """Catenary rope with hanging lantern bulbs between two points."""
    glow = MI["lantern_glow"] if glow is None else glow
    pts = []
    for i in range(17):
        t = i / 16
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t - sag * math.sin(t * PI), p0[2] + (p1[2] - p0[2]) * t))
    tube(m, MI["iron"], pts, [0.022] * len(pts), seg=4, uv=0.8)
    for k in range(n):
        t = (k + 0.5) / n
        idx = int(round(t * 16))
        p = pts[idx]
        cyl(m, MI["iron"], 0.02, 0.02, 0.22, center=(p[0], p[1] - 0.22, p[2]), seg=4, uv=0.8)
        box(m, glow, (0.20, 0.28, 0.20), (p[0], p[1] - 0.36, p[2]), uv=1.0, bevel=0.03)
        lathe(m, MI["iron"], [(0.16, 0.0), (0.10, 0.07), (0.03, 0.12), (0.0, 0.15)], center=(p[0], p[1] - 0.22, p[2]), seg=6, uv=0.7)


def awning(m, rng, x, y, z, w, d, drop=0.75, ry=0.0, cloth=None):
    """Sloped cloth awning from back (attached at y) to front (z + d) dropping by drop, on two poles."""
    cl = cloth if cloth is not None else MI["cloth_ochre"]
    tmp = G.Mesh("aw")
    P = [(-w / 2, 0.0, 0.0), (w / 2, 0.0, 0.0), (w / 2, -drop, d), (-w / 2, -drop, d)]
    G.add_quad(tmp, P, uv=[(0, 0.6), (w * 0.35, 0.6), (w * 0.35, 0.0), (0, 0.0)], mat=cl, double=True)
    G.add_quad(tmp, [(-w / 2, -drop - 0.02, d), (w / 2, -drop - 0.02, d), (w / 2, -drop - 0.30, d), (-w / 2, -drop - 0.30, d)],
               uv=[(0, 0.5), (w * 0.35, 0.5), (w * 0.35, 0.42), (0, 0.42)], mat=cl, double=True)
    # scalloped valance stripes
    for sx in (-1, 1):
        box(tmp, MI["wood"], (0.10, y + drop + 0.1, 0.10), (sx * w * 0.46, (-drop) * 0.5 - (y + drop) * 0.5 + (-drop) * 0.0, d * 0.98), uv=0.6, bevel=0.02)
    # bamboo ridge pole
    box(tmp, MI["wood_red"], (w + 0.3, 0.09, 0.09), (0, 0.01, 0.0), uv=0.6)
    box(tmp, MI["wood_red"], (w + 0.3, 0.08, 0.08), (0, -drop, d), uv=0.6)
    m.add_mesh(tmp, xform=G.translate(x, y, z) @ G.rot_y(ry))


def shop_stall(m, rng, cx, cz, ry=0.0, w=5.0, d=4.0, wall_h=3.2, glow=True, awning_cloth=None, roof=True, collapsed=False):
    """Ruined stone shop cell with arched front, timber roof beams, cloth awning; facing +Z, bottom at y=0."""
    ST, STD, STR, WS, PAV = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["paving"]
    tmp = G.Mesh("shop")
    th = 0.5
    # floor slab
    box(tmp, PAV, (w + 0.36, 0.16, d + 0.36), (0, 0.08, 0), uv=0.36, col=tint_col(rng, 0.06, cool=0.03), bevel=0.035)
    # front wall with arch
    hf = wall_h if not collapsed else wall_h * 0.55
    wall_with_arches(tmp, ST, rng, w, hf, th, n_arch=1, arch_w=w * 0.46, arch_h=hf * 0.74, base_y=0.16,
                     xform=G.translate(0, 0, d * 0.5 - th * 0.5), mi_frame=STD, course_h=0.48, block_w=0.95, cornice_mi=STD, depth_arch=0.62)
    # side walls (ruined stepped profile)
    for sx in (-1, 1):
        side_h = wall_h * rng.uniform(0.62, 0.96) if not collapsed else wall_h * 0.4
        pol = [(side_h + 0.2, 0.0), (side_h, 0.2), (side_h * 0.86, 0.52), (side_h * 0.9, 0.86), (side_h * 0.74, 1.0)]
        def tf(x, pol=pol, w=w):
            t = (x / w + 0.5)
            for i in range(len(pol) - 1):
                if pol[i][1] <= t <= pol[i + 1][1]:
                    a = (t - pol[i][1]) / (pol[i + 1][1] - pol[i][1])
                    return pol[i][0] + (pol[i + 1][0] - pol[i][0]) * a
            return pol[-1][0]
        ashlar(tmp, ST, rng, d - th, side_h + 0.3, th, course_h=0.46, block_w=0.9, base_y=0.16, xform=G.translate(sx * (w * 0.5 - th * 0.5), 0, 0) @ G.rot_y(sx * PI / 2),
               top_fn=tf, alt_mi=STR, alt_p=0.08, tint=0.09, cool=0.04, front=(d - th) * 0.5)
    # back wall
    bh = wall_h * rng.uniform(0.8, 1.0) if not collapsed else wall_h * 0.62
    wall_with_arches(tmp, STD, rng, w, bh, th, n_arch=1, arch_w=w * 0.30, arch_h=bh * 0.45, base_y=0.16,
                     xform=G.translate(0, 0, -d * 0.5 + th * 0.5) @ G.rot_y(PI), mi_frame=ST, course_h=0.46, block_w=0.9, top_cornice=False, depth_arch=0.3)
    # ---- interior: warm lit back wall, shelves of jars & cloth bolts, counter with wares, bench, hanging lamps
    if glow:
        WD, WR, IR, BG = MI["wood"], MI["wood_red"], MI["iron"], MI["bronze_gold"]
        fy = 0.16
        iw, idp = w - 2 * th - 0.10, d - 2 * th - 0.10
        zback = -d * 0.5 + th
        # warm inner back wash behind the shelving (arch shows through above)
        box(tmp, MI["window_glow"], (iw * 0.74, min(hf * 0.60, 2.85), 0.05), (0.0, fy + min(hf * 0.60, 2.85) * 0.5 + 0.05, zback + 0.05), uv=1.0, bevel=0.0)
        # soft plaster surround so the glow reads as a lit alcove, not a flat panel
        box(tmp, STD, (iw * 0.86, 0.16, 0.30), (0.0, fy + 0.10, zback + 0.15), uv=0.5, bevel=0.03)
        # shelf boards with jars, bowls & folded cloth
        for sy_ in (0.82, 1.36, 1.90):
            box(tmp, WR, (iw * 0.78, 0.09, 0.42), (0.0, fy + sy_, zback + 0.28), uv=0.55, col=tint_col(rng, 0.09), bevel=0.025)
            for k in range(7):
                px_ = -iw * 0.35 + k * iw * 0.70 / 6 + rng.uniform(-0.08, 0.08)
                if rng.random() < 0.58:
                    hh_ = rng.uniform(0.22, 0.42); rr_ = rng.uniform(0.08, 0.14)
                    pil = (MI["temple_stone_red"], MI["bronze_gold"], MI["temple_stone"], MI["lotus_petal"])[rng.randint(0, 3)]
                    lathe(tmp, pil, [(rr_ * 0.7, 0.0), (rr_, 0.06), (rr_ * 1.05, 0.14), (rr_ * 0.6, hh_ * 0.72), (rr_ * 0.7, hh_ * 0.86), (rr_ * 0.45, hh_)],
                          center=(px_, fy + sy_ + 0.045, zback + 0.30), seg=8, uv=0.7, col=tint_col(rng, 0.10))
                else:
                    cw_, ch_ = rng.uniform(0.26, 0.4), rng.uniform(0.18, 0.28)
                    box(tmp, MI[rng.choice(["cloth_red", "cloth_teal", "cloth_ochre", "fabric"])], (cw_, ch_, 0.26),
                        (px_, fy + sy_ + 0.045 + ch_ * 0.5, zback + 0.30), ry=rng.uniform(-0.15, 0.15), uv=0.8, bevel=0.05)
        # shopkeeper's counter (right of centre) with wares
        cx0 = iw * 0.15
        box(tmp, WR, (iw * 0.46, 0.86, 0.60), (cx0, fy + 0.43, -0.30), uv=0.55, col=tint_col(rng, 0.08), bevel=0.035)
        box(tmp, MI["paving"], (iw * 0.50, 0.09, 0.68), (cx0, fy + 0.90, -0.30), uv=0.45, col=tint_col(rng, 0.05), bevel=0.03)
        for k in range(4):
            px_ = cx0 - iw * 0.18 + k * iw * 0.12 + rng.uniform(-0.04, 0.04)
            lathe(tmp, MI["temple_stone_red" if k % 2 else "bronze_gold"], [(0.11, 0.0), (0.17, 0.10), (0.15, 0.26), (0.08, 0.30)],
                  center=(px_, fy + 0.945, -0.30 + rng.uniform(-0.14, 0.14)), seg=9, uv=0.7, col=tint_col(rng, 0.1))
        # low bench with a big storage jar (left)
        bx_ = -iw * 0.25
        box(tmp, WR, (iw * 0.30, 0.12, 0.46), (bx_, fy + 0.42, 0.50), uv=0.55, col=tint_col(rng, 0.09), bevel=0.03)
        for sx_ in (-1, 1):
            box(tmp, WR, (0.13, 0.36, 0.42), (bx_ + sx_ * iw * 0.11, fy + 0.18, 0.50), uv=0.6, col=tint_col(rng, 0.09), bevel=0.025)
        lathe(tmp, MI["temple_stone_red"], [(0.19, 0.0), (0.27, 0.14), (0.29, 0.40), (0.21, 0.52)], center=(bx_ + 0.05, fy + 0.48, 0.50), seg=10, uv=0.7, col=tint_col(rng, 0.1))
        # two brass lamps hanging from the beams
        hang_lamp(tmp, MI["lantern_glow"], IR, BG, -iw * 0.20, max(1.55, hf - 0.86), 0.22, s=0.62, chain=0.42)
        hang_lamp(tmp, MI["lantern_glow"], IR, BG, cx0, max(1.55, hf - 0.86), 0.22, s=0.56, chain=0.42)
    # timber beams
    nb = 4
    for k in range(nb):
        xx = -w * 0.5 + 0.35 + k * (w - 0.7) / (nb - 1)
        if collapsed and k in (1, 2):
            # fallen / slanted beams
            box(tmp, MI["wood_red"], (0.18, 0.20, d * 1.02), (xx + 0.2, wall_h * 0.62, 0.1), rz=0.06, rx=0.55, uv=0.55, col=tint_col(rng, 0.08), bevel=0.03)
            continue
        box(tmp, MI["wood_red"], (0.18, 0.20, d * 1.12), (xx, wall_h + 0.16, 0.05), uv=0.55, col=tint_col(rng, 0.08), bevel=0.03)
    if roof and not collapsed:
        # partial roof tiles on the back half
        box(tmp, MI["roof_tile"], (w * 0.96, 0.14, d * 0.50), (0.0, wall_h + 0.34, -d * 0.22), uv=0.7, col=tint_col(rng, 0.05), bevel=0.03)
    # awning
    awning(tmp, rng, 0.0, hf * 0.82, d * 0.5 + 0.1, w * 0.96, 2.4 if not collapsed else 1.2, drop=0.55, cloth=awning_cloth)
    m.add_mesh(tmp, xform=G.translate(cx, 0.0, cz) @ G.rot_y(ry))


def stilt_stall(m, rng, cx, cz, ry=0.0, w=4.6, d=3.4, deck_y=0.35, water_bed=-3.6, glow=True, cloth=None):
    """Wooden market stall on stilts over water; top deck at deck_y."""
    tmp = G.Mesh("stall")
    WD, WR, IR, ST = MI["wood"], MI["wood_red"], MI["iron"], MI["wet_stone"]
    # stilts
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = sx * (w * 0.5 - 0.22), sz * (d * 0.5 - 0.22)
            cyl(tmp, WD, 0.20, 0.16, deck_y - water_bed, center=(px, water_bed, pz), seg=7, uv=0.55, col=tint_col(rng, 0.10))
            # diagonal braces
            tube(tmp, WR, [(px, water_bed + 0.8, pz), (px * 0.62, deck_y - 0.1, pz)], [0.07, 0.07], seg=5, uv=0.6)
    # cross beams + deck planks
    for sz in (-1, 1):
        box(tmp, WR, (w + 0.5, 0.20, 0.20), (0, deck_y - 0.20, sz * (d * 0.5 - 0.1)), uv=0.55, col=tint_col(rng, 0.08), bevel=0.03)
    for k in range(7):
        px = -w * 0.5 + (k + 0.5) * w / 7
        box(tmp, WD, (w / 7 - 0.045, 0.12, d + 0.36), (px, deck_y - 0.03, 0), ry=rng.uniform(-0.012, 0.012), uv=0.5,
            col=tint_col(rng, 0.12), bevel=0.025)
    # corner posts + canopy
    ch = 2.9
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(tmp, WR, (0.15, ch, 0.15), (sx * (w * 0.5 - 0.14), deck_y + ch * 0.5, sz * (d * 0.5 - 0.14)), uv=0.55, col=tint_col(rng, 0.1), bevel=0.025)
    # back cloth wall
    G.add_quad(tmp, [(-w * 0.5 + 0.2, deck_y + 0.9, -d * 0.5 + 0.14), (w * 0.5 - 0.2, deck_y + 0.9, -d * 0.5 + 0.14),
                     (w * 0.5 - 0.2, deck_y + ch, -d * 0.5 + 0.14), (-w * 0.5 + 0.2, deck_y + ch, -d * 0.5 + 0.14)],
               uv=[(0, 0), (2, 0), (2, 1.4), (0, 1.4)], mat=cloth if cloth is not None else MI["cloth_teal"], double=True)
    # sloped canopy (double sided cloth)
    P = [(-w * 0.5 - 0.3, deck_y + ch, -d * 0.5 - 0.35), (w * 0.5 + 0.3, deck_y + ch, -d * 0.5 - 0.35),
         (w * 0.5 + 0.35, deck_y + ch - 0.55, d * 0.5 + 0.55), (-w * 0.5 - 0.35, deck_y + ch - 0.55, d * 0.5 + 0.55)]
    G.add_quad(tmp, P, uv=[(0, 0), (2.4, 0), (2.4, 1.8), (0, 1.8)], mat=cloth if cloth is not None else MI["cloth_ochre"], double=True)
    # valance
    G.add_quad(tmp, [(-w * 0.5 - 0.35, deck_y + ch - 0.85, d * 0.5 + 0.55), (w * 0.5 + 0.35, deck_y + ch - 0.85, d * 0.5 + 0.55),
                     (w * 0.5 + 0.35, deck_y + ch - 0.55, d * 0.5 + 0.55), (-w * 0.5 - 0.35, deck_y + ch - 0.55, d * 0.5 + 0.55)],
               uv=[(0, 0), (2.4, 0), (2.4, 0.2), (0, 0.2)], mat=cloth if cloth is not None else MI["cloth_red"], double=True)
    # counter table + baskets + pots
    box(tmp, WD, (w * 0.74, 0.12, 1.1), (0, deck_y + 0.82, d * 0.5 - 0.75), uv=0.5, col=tint_col(rng, 0.08), bevel=0.025)
    for sx in (-1, 1):
        box(tmp, WR, (0.12, 0.82, 1.0), (sx * w * 0.30, deck_y + 0.41, d * 0.5 - 0.75), uv=0.55, col=tint_col(rng, 0.08))
    # produce heaps (blobs) on the counter
    for k in range(5):
        px = -w * 0.28 + k * w * 0.14
        colr = [(0.85, 0.45, 0.20), (0.65, 0.72, 0.30), (0.80, 0.68, 0.35), (0.72, 0.30, 0.22), (0.85, 0.75, 0.45)][k % 5]
        blob(tmp, MI["moss"] if False else MI["grass_blade"], (px + rng.uniform(-0.05, 0.05), deck_y + 0.97, d * 0.5 - 0.75 + rng.uniform(-0.12, 0.12)),
             0.20, seed=k + int(cx * 3), squash=(1.1, 0.7, 1.0), rough=0.25, seg=8, rings=5, uv=0.8, col=colr)
    if glow:
        box(tmp, MI["lantern_glow"], (0.24, 0.34, 0.24), (0, deck_y + ch - 0.80, 0.1), uv=1.0)
        cyl(tmp, IR, 0.025, 0.025, 0.36, center=(0, deck_y + ch - 0.46, 0.1), seg=4, uv=0.7)
    m.add_mesh(tmp, xform=G.translate(cx, 0.0, cz) @ G.rot_y(ry))


def boat_hull(mesh, rng, cx, cy, cz, ry=0.0, ln=5.4, wd=1.6, col=(0.42, 0.30, 0.20), canopy=True, glow=False):
    """Small wooden river boat; centre at waterline (cy), bow along +Z before ry rotation."""
    WD, WR = MI["wood"], MI["wood_red"]
    tmp = G.Mesh("boat")
    n = 9
    # hull: bottom keel + two flaring sides, built as lofted quads
    half = wd * 0.5
    sections = []
    for i in range(n + 1):
        t = i / n
        z = (t - 0.5) * ln
        # profile: pointed at bow & stern (raised), wide in the middle
        wfac = math.sin(PI * min(1.0, max(0.02, t))) ** 0.55 * (1.0 - 0.18 * abs(t - 0.5) * 2)
        yb = 0.30 * (2 * abs(t - 0.5)) ** 2.2 - 0.18          # sheer curve (bow/stern lift up)
        sections.append((z, half * wfac, yb))
    for i in range(n):
        z0, w0, y0 = sections[i]; z1, w1, y1 = sections[i + 1]
        # outer sides
        for sx in (-1, 1):
            P = [(sx * w0, y0 + 0.55, z0), (sx * w1, y1 + 0.55, z1), (sx * w1 * 0.72, y1 - 0.18, z1), (sx * w0 * 0.72, y0 - 0.18, z0)]
            G.add_quad(tmp, P if sx > 0 else P[::-1], uv=[(z0 * 0.3, 0.4), (z1 * 0.3, 0.4), (z1 * 0.3, 0.1), (z0 * 0.3, 0.1)], mat=WD, double=True, col=col)
            # gunwale rail
            tube(tmp, WR, [(sx * w0, y0 + 0.58, z0), (sx * w1, y1 + 0.58, z1)], [0.075, 0.075], seg=5, uv=0.6)
        # bottom
        P = [(-w0 * 0.72, y0 - 0.18, z0), (w0 * 0.72, y0 - 0.18, z0), (w1 * 0.72, y1 - 0.18, z1), (-w1 * 0.72, y1 - 0.18, z1)]
        G.add_quad(tmp, P, uv=[(0, 0), (0.5, 0), (0.5, 1), (0, 1)], mat=WD, double=True, col=tuple(c * 0.7 for c in col))
        # thwarts (cross benches)
        if i in (3, 5):
            box(tmp, WR, (w0 * 1.5, 0.07, 0.34), (0, y0 + 0.30, z0), uv=0.6, col=tint_col(rng, 0.1), bevel=0.02)
    # bow & stern posts
    for t in (0.0, 1.0):
        zz = (t - 0.5) * ln * 1.10
        box(tmp, WR, (0.16, 0.9, 0.20), (0, 0.62, zz), rx=-0.35 * (1 if t > 0.5 else -1) * -1, uv=0.6, col=tint_col(rng, 0.08), bevel=0.03)
    if canopy:
        # arched reed canopy on 4 hoops
        for k in range(4):
            zz = -ln * 0.22 + k * ln * 0.14
            pts = [(math.cos(a) * half * 0.86, 0.42 + math.sin(a) * 1.05, zz) for a in np.linspace(0, PI, 9)]
            tube(tmp, WR, pts, [0.045] * len(pts), seg=5, uv=0.6)
        # canopy cloth (strips between hoops)
        for k in range(3):
            z0 = -ln * 0.22 + k * ln * 0.14; z1 = z0 + ln * 0.14
            for j in range(4):
                a0 = j * PI / 4; a1 = (j + 1) * PI / 4
                P = [(math.cos(a0) * half * 0.88, 0.44 + math.sin(a0) * 1.07, z0), (math.cos(a1) * half * 0.88, 0.44 + math.sin(a1) * 1.07, z0),
                     (math.cos(a1) * half * 0.88, 0.44 + math.sin(a1) * 1.07, z1), (math.cos(a0) * half * 0.88, 0.44 + math.sin(a0) * 1.07, z1)]
                cl = MI["cloth_ochre"] if (k + j) % 3 else MI["cloth_cream"]
                G.add_quad(tmp, P, uv=[(0, 0), (0.5, 0), (0.5, 0.5), (0, 0.5)], mat=cl, double=True)
    if glow:
        box(tmp, MI["lantern_glow"], (0.18, 0.24, 0.18), (0, 0.95, ln * 0.36), uv=1.0)
        cyl(tmp, WR, 0.025, 0.025, 0.7, center=(0, 0.55, ln * 0.36), seg=4, uv=0.7)
    # oar
    box(tmp, WR, (0.06, 0.06, 2.6), (half * 0.55, 0.85, -ln * 0.1), rx=0.25, rz=0.35, uv=0.6, bevel=0.02)
    mesh.add_mesh(tmp, xform=G.translate(cx, cy, cz) @ G.rot_y(ry))


# ====================================================================== drowned bazaar
def build_bazaar():
    rng = random.Random(1401)
    m = G.Mesh("bazaar"); ST, STD, STR, WS, WSD, PAV, COB = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"], MI["cobble"]
    BR, BG, LG, WG, RU, WD, WR = MI["bronze"], MI["bronze_gold"], MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"], MI["wood"], MI["wood_red"]
    # main quay: local top y=0 (world 0.75), spans x -21..21, z -14..13
    platform(m, 0, -0.5, 21.5, 13.5, 0.0, 4.6, WSD, COB, rng, wall_t=0.9, course_h=0.62, block_w=1.6, top_slab=0.28, cool=0.06, rim_mi=WS)
    # sunken south terrace (submerged ~0.5m): y_top local -1.25 -> world -0.5; spans z 13..18.5
    platform(m, 0, 15.7, 22.5, 2.9, -1.25, 3.2, WSD, PAV, rng, wall_t=0.8, course_h=0.6, block_w=1.5, top_slab=0.24, cool=0.06, rim_mi=WS)
    # west sunken extension strip
    platform(m, -23.0, 4.0, 2.2, 9.6, -0.85, 3.4, WSD, PAV, rng, wall_t=0.8, course_h=0.6, block_w=1.4, top_slab=0.22, cool=0.06, rim_mi=WS)
    # flooded steps from quay down into the water (south centre)
    stair_flight(m, ST, WS, rng, 8.0, 6, 0.23, 0.52, top_y=0.0, z0=13.0, x=0.0, cheek=True, cheek_h=0.42, cheek_w=0.55, block_w=1.6, tread_mi=PAV, riser_mi=WS, cheek_mi=WS)
    # gap in the quay rim for the steps: (rim is a low curb, steps overlay is fine visually)
    # ---- leaning temple spire on the NW corner
    box(m, STD, (7.6, 0.6, 7.6), (-10.5, 0.30, -7.2), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
    box(m, ST, (6.8, 0.5, 6.8), (-10.5, 0.85, -7.2), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
    box(m, STD, (5.8, 0.45, 5.8), (-10.5, 1.325, -7.2), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
    yb = 1.55; ghw = 4.6; ghh = 4.0
    for (ax, az, ry) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
        wall_with_arches(m, ST, rng, ghw, ghh, 0.65, n_arch=1, arch_w=1.7, arch_h=2.9, base_y=0.0,
                         xform=G.translate(-10.5 + ax * ghw * 0.5, yb, -7.2 + az * ghw * 0.5) @ G.rot_y(ry),
                         mi_frame=STD, course_h=0.48, block_w=1.0, cornice_mi=STD, top_cornice=True, alt_mi=STR)
    box(m, WG, (0.9, 2.6, 0.10), (-10.5, yb + 1.35, -7.2 + ghw * 0.5 - 0.36), uv=1.0)
    box(m, STD, (ghw + 0.8, 0.40, ghw + 0.8), (-10.5, yb + ghh + 0.20, -7.2), uv=0.34, col=(0.88, 0.92, 0.94), bevel=0.06)
    sh = G.Mesh("shk")
    shikhara(sh, ST, STR, (0, 0, 0), base=4.4, height=13.5, tiers=10, mi_finial=BG, rng=rng, curve=1.38)
    m.add_mesh(sh, xform=G.translate(-10.5, yb + ghh + 0.40, -7.2) @ G.rot_z(0.13) @ G.rot_y(0.1))
    # ---- broken colonnade / arcade along the north edge (4 bays, one collapsed)
    AZ = -12.2
    for i in range(4):
        bx = -4.0 + i * 5.6
        if i == 2:
            # collapsed bay: two stub pillars + fallen arch fragments
            for sx in (-1, 1):
                pillar(m, ST, STD, bx + sx * 2.4, AZ, 2.2, r=0.36, seg=8, broken=True, rng=rng)
            box(m, STD, (2.6, 0.5, 0.8), (bx + 0.4, 0.42, AZ + 0.9), ry=0.5, rz=0.05, uv=0.45, col=tint_col(rng, 0.07, cool=0.04), bevel=0.06)
            continue
        # two pillars + arches spanning bays (front & back layer)
        for sx in (-1, 1):
            pillar(m, ST, STD, bx + sx * 2.4, AZ, 4.6, r=0.36, seg=8, rng=rng)
        arch_ring(m, ST, rng, bx, 3.5, AZ + 0.34, 4.3, 1.45, depth=0.55, thick=0.36, n=9, pointed=0.66)
        box(m, STD, (5.6, 0.45, 0.9), (bx, 5.12, AZ), uv=0.42, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
        # merlon over each pier
        box(m, STR, (0.8, 0.5, 0.8), (bx - 2.4, 5.55, AZ), uv=0.5, col=tint_col(rng, 0.06), bevel=0.05, taper=0.7)
        box(m, STR, (0.8, 0.5, 0.8), (bx + 2.4, 5.55, AZ), uv=0.5, col=tint_col(rng, 0.06), bevel=0.05, taper=0.7)
        if i == 1:
            # glowing rune plaque above the arch
            box(m, RU, (1.1, 0.5, 0.06), (bx, 5.14, AZ + 0.48), uv=1.0, bevel=0.0)
    # ---- shops: north row (facing south, ry=0 at z=-8.6), west row facing east, east row facing west
    shop_stall(m, rng, -16.0, 4.4, ry=PI * 0.0, w=6.2, d=4.6, wall_h=3.7, glow=False, awning_cloth=MI["cloth_teal"], collapsed=False)     # faces +Z; put along west side vertically instead
    # Actually rotate west-row shops by -PI/2 (facing +X)
    # (remove the above mis-placement by overwriting: that stall sits at (-16, 4.4) facing +Z = towards water: a harbour shop, good!)
    shop_stall(m, rng, -6.0, 7.6, ry=0.0, w=5.6, d=4.2, wall_h=3.4, glow=True, awning_cloth=MI["cloth_ochre"])
    shop_stall(m, rng, 1.8, 7.9, ry=0.0, w=5.0, d=4.0, wall_h=3.0, glow=True, awning_cloth=MI["cloth_red"], collapsed=False)
    shop_stall(m, rng, 8.8, 7.2, ry=-0.10, w=5.8, d=4.4, wall_h=3.8, glow=False, awning_cloth=MI["cloth_cream"], collapsed=True)
    # east row facing west (-X): ry=-PI/2
    shop_stall(m, rng, 16.8, -6.2, ry=-PI / 2, w=5.6, d=4.4, wall_h=3.6, glow=True, awning_cloth=MI["cloth_teal"])
    shop_stall(m, rng, 16.8, -0.2, ry=-PI / 2, w=5.6, d=4.4, wall_h=3.2, glow=False, awning_cloth=MI["cloth_ochre"], collapsed=True)
    shop_stall(m, rng, 16.8, 5.2, ry=-PI / 2, w=4.8, d=4.2, wall_h=3.5, glow=True, awning_cloth=MI["cloth_red"])
    # west row facing east (+X): ry=+PI/2
    shop_stall(m, rng, -18.6, -0.8, ry=PI / 2, w=5.0, d=4.2, wall_h=3.3, glow=True, awning_cloth=MI["cloth_ochre"])
    # ---- stilted wooden stalls over the water (south side)
    stilt_stall(m, rng, -12.5, 18.4, ry=0.12, glow=True, cloth=MI["cloth_ochre"])
    stilt_stall(m, rng, 12.0, 19.0, ry=-0.10, glow=True, cloth=MI["cloth_teal"])
    stilt_stall(m, rng, 20.6, 15.8, ry=-PI / 2 + 0.08, deck_y=0.15, glow=False, cloth=MI["cloth_red"])
    # wooden walkways linking quay steps to the stalls
    for (x0, z0, x1, z1, yy) in ((-8.2, 13.2, -10.8, 16.8, 0.06), (8.0, 13.2, 10.4, 17.3, 0.06)):
        ln = math.hypot(x1 - x0, z1 - z0)
        ang = math.atan2(-(z1 - z0), x1 - x0)
        box(m, WD, (ln, 0.14, 1.6), ((x0 + x1) / 2, yy, (z0 + z1) / 2), ry=ang, uv=0.5, col=tint_col(rng, 0.1), bevel=0.03)
        for sx in (-0.7, 0.7):
            cx_ = (x0 + x1) / 2 + math.cos(ang) * 0 - math.sin(ang) * sx
            cz_ = (z0 + z1) / 2 + math.cos(ang) * sx
            cyl(m, WD, 0.11, 0.09, 3.6, center=(cx_, -3.5, cz_), seg=6, uv=0.55, col=tint_col(rng, 0.1))
    # ---- stone jetty on the east side: from x=21.5 at z=2.0 extending east 11m
    platform(m, 27.2, 1.0, 6.2, 2.4, -0.15, 3.8, WSD, COB, rng, wall_t=0.7, course_h=0.55, block_w=1.4, top_slab=0.24, cool=0.06, rim_mi=WS)
    for zz in (-0.6, 2.6):
        for xx in (23.2, 27.4, 31.6):
            cyl(m, WS, 0.24, 0.20, 1.1, center=(xx, -0.15, zz), seg=8, uv=0.6, col=tint_col(rng, 0.07, cool=0.04))
            lathe(m, WS, [(0.26, 0.0), (0.30, 0.08), (0.18, 0.2), (0.0, 0.3)], center=(xx, 0.95, zz), seg=8, uv=0.6)
    # ---- crane / hoist gantry on the west quay edge
    GX, GZ = -19.0, 10.2
    for (dx, dz) in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)):
        cyl(m, WR, 0.12, 0.10, 6.2, center=(GX + dx * 0.9, 0.0, GZ + dz * 0.9), seg=6, uv=0.55, col=tint_col(rng, 0.1))
    for yy in (1.4, 3.0, 4.6):
        for (a, b) in (((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1))):
            tube(m, WR, [(GX + a[0] * 0.8, yy, GZ + a[1] * 0.8), (GX + b[0] * 0.8, yy + 1.5, GZ + b[1] * 0.8)], [0.05, 0.05], seg=5, uv=0.6)
    box(m, WR, (2.2, 0.14, 2.2), (GX, 6.25, GZ), uv=0.5, col=tint_col(rng, 0.08), bevel=0.03)
    box(m, WR, (6.8, 0.20, 0.22), (GX + 2.6, 6.6, GZ), rz=-0.20, uv=0.55, col=tint_col(rng, 0.08), bevel=0.04)
    # rope + hook + hanging cargo net with pots
    cyl(m, MI["fabric"], 0.035, 0.035, 4.2, center=(GX + 5.3, 2.2, GZ), seg=5, uv=0.8, col=(0.72, 0.64, 0.48))
    box(m, WR, (1.5, 0.12, 0.9), (GX + 5.3, 2.1, GZ), uv=0.5, col=tint_col(rng, 0.1), bevel=0.03)
    for k in range(3):
        lathe(m, MI["temple_stone_red"], [(0.16, 0.0), (0.30, 0.22), (0.34, 0.5), (0.22, 0.78), (0.14, 0.86)], center=(GX + 4.9 + k * 0.42, 2.16, GZ + rng.uniform(-0.12, 0.12)), seg=9, uv=0.8, col=tint_col(rng, 0.08))
    # ---- strung lanterns across the quay between timber poles
    pole_pts = [(-7.0, 12.2), (6.4, 12.0), (15.2, 10.6), (-16.4, 12.4)]
    for (px, pz) in pole_pts:
        cyl(m, WR, 0.13, 0.10, 4.4, center=(px, 0.0, pz), seg=7, uv=0.55, col=tint_col(rng, 0.1))
        box(m, WR, (0.2, 0.14, 1.2), (px, 4.05, pz), uv=0.55, col=tint_col(rng, 0.1), bevel=0.03)
    strung_lights(m, rng, (-7.0, 4.15, 12.2), (6.4, 4.15, 12.0), n=5, sag=0.7)
    strung_lights(m, rng, (6.4, 4.15, 12.0), (15.2, 4.15, 10.6), n=4, sag=0.55)
    strung_lights(m, rng, (-16.4, 4.15, 12.4), (-7.0, 4.15, 12.2), n=4, sag=0.6)
    strung_lights(m, rng, (-16.4, 4.15, 12.4), (-19.0, 4.6, 10.2), n=2, sag=0.3)
    # ---- rubble & sunken masonry on the south terrace (local y ~ -1.25 top, submerged)
    for k in range(16):
        px = rng.uniform(-20, 20); pz = rng.uniform(13.6, 18.0)
        if abs(px) < 5.0:
            continue
        s = rng.uniform(0.7, 1.7)
        box(m, ST if k % 3 else WS, (s * rng.uniform(0.7, 1.3), s * 0.55, s * rng.uniform(0.6, 1.1)),
            (px, -1.25 + 0.30 + rng.uniform(-0.1, 0.35), pz), ry=rng.uniform(0, PI), rx=rng.uniform(-0.3, 0.3), rz=rng.uniform(-0.3, 0.3),
            uv=0.45, col=tint_col(rng, 0.09, cool=0.05), bevel=0.05)
    # half-drowned pillar stumps in the water south-west & south-east
    for (px, pz, top) in ((-17.5, 20.2, 0.5), (-19.8, 17.6, -0.2), (18.0, 21.0, 0.2), (24.0, 18.6, 0.9), (-25.0, 13.5, 1.3), (16.0, 23.0, -0.6)):
        pillar(m, WS, WSD, px, pz, top + 4.6, r=0.40, seg=8, broken=True, rng=rng, y0=-4.6)
    # ---- boats moored at jetty & steps (local coords, waterline local y = -0.75)
    boat_hull(m, rng, 30.6, -0.75, 6.4, ry=0.25, canopy=True, glow=True)
    boat_hull(m, rng, 25.4, -0.75, 7.4, ry=-0.35, canopy=False, glow=False, ln=4.6, wd=1.4)
    boat_hull(m, rng, -4.8, -0.75, 19.6, ry=1.15, canopy=True, glow=False, ln=5.0, wd=1.5)
    save("bazaar", m, MATS)


# ====================================================================== mill & aqueduct (east shore)
def build_mill():
    rng = random.Random(1411)
    m = G.Mesh("mill"); ST, STD, STR, WS, WSD, PAV, COB = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"], MI["cobble"]
    BR, BG, LG, WG, RU, WD, WR, RT, PL = MI["bronze"], MI["bronze_gold"], MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"], MI["wood"], MI["wood_red"], MI["roof_tile"], MI["plaster"]
    # terrace: local top y=0 (world 2.3). spans x -14..24, z -5..15 approx
    platform(m, 5.0, 5.0, 19.0, 10.0, 0.0, 4.4, WSD, COB, rng, wall_t=0.9, course_h=0.62, block_w=1.6, top_slab=0.28, cool=0.06, rim_mi=WS)
    # lower working apron in front of the dam (z -5..-1), 0.7m higher than terrace? keep same; instead add channel walls for the race
    # ================================================= dam / sluice wall along X at z=-5.2 (north face), top y=9.6
    DZ = -5.2; DT = 2.6; DH = 9.6
    sluices = [-6.5, 1.5, 9.5]
    span = 4.6; spring = 0.6; rise = 3.2
    # wall built from ashlar pieces with 3 arch openings cut out in the lower part, plus solid upper band
    def skip_sluice(x, y):
        for sx_ in sluices:
            if abs(x - sx_) < span * 0.5:
                if y < spring:
                    return True
                if y < spring + rise:
                    u = (y - spring) / rise
                    hw = span * 0.5 * (1 - u * u) ** 0.5 * 0.98
                    if abs(x - sx_) < hw:
                        return True
        return False
    tmp = G.Mesh("dam")
    ashlar(tmp, ST, rng, 42.0, DH, DT, course_h=0.62, block_w=1.55, base_y=-0.2, xform=G.translate(9.0, 0.0, DZ), skip_fn=skip_sluice,
           front=DT * 0.5, tint=0.08, cool=0.05, alt_mi=STD, alt_p=0.30)
    for sx_ in sluices:
        # arch ring on the south face and north face
        arch_ring(tmp, STD, rng, sx_, spring, DZ + DT * 0.5 + 0.05, span, rise, depth=0.5, thick=0.42, n=11, pointed=0.55)
        arch_ring(tmp, STD, rng, sx_, spring, DZ - DT * 0.5 - 0.05, span, rise, depth=0.5, thick=0.42, n=11, pointed=0.55,
                  xform=G.translate(0, 0, 0) @ G.rot_y(PI))
        # raised keystone medallion
        box(tmp, STR, (0.75, 0.7, 0.3), (sx_, spring + rise + 0.42, DZ + DT * 0.5 + 0.20), uv=0.5, bevel=0.06, taper=0.8)
        # massive buttress piers between sluices
    for px in (-11.4, -2.5, 5.5, 13.4, 21.2):
        box(tmp, STD, (2.1, DH + 0.6, 1.3), (px, (DH + 0.6) * 0.5 - 0.1, DZ + DT * 0.5 + 0.55), uv=0.40, col=tint_col(rng, 0.06, cool=0.04), bevel=0.07, taper=0.93)
        box(tmp, ST, (2.5, 0.5, 1.6), (px, DH + 0.75, DZ + DT * 0.5 + 0.55), uv=0.42, col=tint_col(rng, 0.05, cool=0.03), bevel=0.07)
        box(tmp, STD, (1.7, 4.8, 0.9), (px, 2.0, DZ + DT * 0.5 + 0.55), uv=0.42, col=tint_col(rng, 0.06, cool=0.05), bevel=0.07, taper=0.86)
    # parapet + coping along the top of the dam
    for zz, ry_ in ((DZ + DT * 0.5 - 0.35, 0.0), (DZ - DT * 0.5 + 0.35, PI)):
        box(tmp, ST, (42.0, 0.75, 0.55), (9.0, DH + 0.35, zz), ry=ry_, uv=0.42, col=tint_col(rng, 0.05, cool=0.03), bevel=0.06)
        # merlons
        for k in range(28):
            mx = -12.0 + k * 1.56
            box(tmp, STD, (0.62, 0.50, 0.60), (mx, DH + 0.98, zz), ry=ry_, uv=0.5, col=tint_col(rng, 0.07, cool=0.03), bevel=0.05, taper=0.72)
    # crest tower on the east end of the dam (gatehouse)
    box(tmp, STD, (4.6, 2.2, 4.2), (19.6, DH + 1.6, DZ), uv=0.4, col=tint_col(rng, 0.05), bevel=0.07)
    chhatri(tmp, ST, STD, BR, (19.6, DH + 2.7, DZ), size=3.7, height=5.4, rng=rng, mi_glow=WG, ribs=8, base_pad=False)
    # glowing rune band on dam south face
    for k in range(7):
        box(tmp, RU, (0.34, 2.4, 0.06), (-10.2 + k * 2.0, 7.2, DZ + DT * 0.5 + 0.02), uv=1.0, bevel=0.0)
    for k in range(7):
        box(tmp, RU, (0.34, 2.4, 0.06), (14.2 + k * 1.0, 7.2, DZ + DT * 0.5 + 0.02), uv=1.0, bevel=0.0) if False else None
    m.add_mesh(tmp)
    # wooden sluice gates (partly raised) inside each arch: vertical planks + chains
    for i, sx_ in enumerate(sluices):
        gh = 1.15 if i != 1 else 2.2
        for k in range(5):
            box(m, WR, (0.46, gh, 0.16), (sx_ - 0.92 + k * 0.46, spring + 0.02 + gh * 0.5, DZ + 0.2), uv=0.55, col=tint_col(rng, 0.12), bevel=0.03)
        box(m, MI["iron"], (2.4, 0.16, 0.2), (sx_, spring + gh - 0.08, DZ + 0.2), uv=0.6)
        cyl(m, MI["iron"], 0.03, 0.03, 2.6, center=(sx_ - 0.9, spring + gh, DZ + 0.2), seg=5, uv=0.7)
        cyl(m, MI["iron"], 0.03, 0.03, 2.6, center=(sx_ + 0.9, spring + gh, DZ + 0.2), seg=5, uv=0.7)
    # ================================================= aqueduct running west from the dam at x=-12 to x=-36
    AQ_Z, AQ_Y, AQ_W = DZ, 6.9, 2.4        # channel floor at AQ_Y, centre z
    AX0, AX1 = -36.0, -12.0
    # arcade: 4 piers at x = -15.5, -22.0, -28.5, -35.0 from lakebed -4.5 to AQ_Y-0.5
    for px in (-15.5, -22.0, -28.5, -34.8):
        pier(m, ST, rng, px, AQ_Z, 2.2, 2.4, -4.8, AQ_Y - 0.35, course_h=0.6, block_w=1.1, cutwater=True, cool=0.06)
        # pointed arch between piers
    spans = [(-34.8, -28.5), (-28.5, -22.0), (-22.0, -15.5), (-15.5, -10.0)]
    for (xa, xb) in spans:
        xc = (xa + xb) * 0.5; spn = abs(xb - xa) - 2.2
        spring_a = AQ_Y - 3.0
        # spandrel block
        box(m, ST, (abs(xb - xa), 0.9, AQ_W * 0.92), (xc, AQ_Y - 0.50, AQ_Z), uv=0.42, col=tint_col(rng, 0.06, cool=0.04), bevel=0.06)
        xfm = G.translate(xc, spring_a, AQ_Z) @ G.rot_y(PI / 2)
        arch_ring(m, ST, rng, 0, 0, 0, spn, 1.9, depth=AQ_W * 0.86, thick=0.5, n=11, pointed=0.6, xform=xfm)
    # channel trough: floor slab + two side walls (west section only from -36 to -10)
    box(m, STD, (AX1 - AX0 + 1.0, 0.45, AQ_W + 0.5), ((AX0 + AX1) / 2, AQ_Y - 0.22, AQ_Z), uv=0.38, col=(0.86, 0.90, 0.93), bevel=0.06)
    for sz in (-1, 1):
        wall_x = AQ_Z + sz * (AQ_W * 0.5 - 0.16)
        ashlar(m, ST, rng, AX1 - AX0 + 1.0, 1.55, 0.34, course_h=0.5, block_w=1.25, base_y=0.0,
               xform=G.translate((AX0 + AX1) / 2, AQ_Y, wall_x) @ (G.rot_y(0) if sz > 0 else G.rot_y(PI)), front=0.17, cool=0.04, tint=0.07)
        box(m, STD, (AX1 - AX0 + 1.2, 0.16, 0.55), ((AX0 + AX1) / 2, AQ_Y + 1.62, wall_x), uv=0.45, col=tint_col(rng, 0.05, cool=0.03), bevel=0.05)
    # west terminal spout + bronze makara head
    box(m, STD, (1.3, 2.3, AQ_W + 0.8), (AX0 - 0.2, AQ_Y + 0.25, AQ_Z), uv=0.42, col=tint_col(rng, 0.06, cool=0.04), bevel=0.07)
    blob(m, BR, (AX0 - 0.95, AQ_Y + 0.10, AQ_Z), 0.62, seed=12, squash=(1.3, 0.9, 0.9), rough=0.16, seg=12, rings=7, uv=0.8)
    # wooden trestle frame holding the big wheel (wheel centre local (-31.6, 1.9, AQ_Z), radius 4.35)
    WC = (-31.6, 1.9, AQ_Z)
    for sz in (-1, 1):
        zz = AQ_Z + sz * 1.25
        for sx in (-1.9, 1.9):
            tube(m, WR, [(WC[0] + sx, -4.4, zz), (WC[0], WC[1], zz)], [0.17, 0.15], seg=7, uv=0.55, col=tint_col(rng, 0.1))
        box(m, WR, (4.4, 0.2, 0.2), (WC[0], WC[1] - 0.1, zz + sz * 0.0), uv=0.55, col=tint_col(rng, 0.1), bevel=0.04)
    cyl(m, MI["iron"], 0.14, 0.14, 3.4, center=(WC[0], WC[1], AQ_Z - 1.7), rx=PI / 2, seg=8, uv=0.6)
    # small wooden flume / chute feeding the wheel top from the trough
    box(m, WD, (1.8, 0.12, 1.3), (AX0 + 0.2, AQ_Y + 0.22, AQ_Z), rz=-0.25, uv=0.6, col=tint_col(rng, 0.1), bevel=0.03)
    # ================================================= sluice race on the apron: cheek walls guiding water to the second wheel (axis along X at x=1.5)
    RY = 0.85
    for sx in (-1, 1):
        wallx = 1.5 + sx * 1.65
        ashlar(m, STD, rng, 6.6, 2.1, 0.55, course_h=0.52, block_w=1.05, base_y=-0.05, xform=G.translate(wallx, 0.0, DZ + DT * 0.5 + 3.2) @ G.rot_y(PI / 2),
               front=0.0, cool=0.05, tint=0.08)
        box(m, ST, (0.75, 0.16, 6.6), (wallx, 2.14, DZ + DT * 0.5 + 3.2), uv=0.45, bevel=0.05)
        # axle bearing blocks
        box(m, STD, (0.5, 1.0, 0.7), (wallx + sx * 0.2, 1.55, DZ + DT * 0.5 + 0.5), uv=0.5, bevel=0.05)
    # ================================================= mill house (south-east of terrace)
    HX, HZ = 14.8, 6.6; HW, HD, HH = 8.4, 6.4, 5.0
    hx_, hz_ = HW * 0.5, HD * 0.5
    for (ax, az, ry_) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
        wall_with_arches(m, PL, rng, HW if az != 0 else HD, HH, 0.55, n_arch=1, arch_w=(2.0 if az != 0 else 1.6), arch_h=3.0, base_y=0.0,
                         xform=G.translate(HX + ax * hx_, 0.0, HZ + az * hz_) @ G.rot_y(ry_), mi_frame=STD, course_h=0.5, block_w=1.05, cornice_mi=STD, top_cornice=False, depth_arch=0.4)
        # (north interior wall gets a dressed lit niche below)
    # gable ends: triangular plastered gables (simple stepped blocks)
    for sx in (-1, 1):
        for k in range(5):
            ww = HW * 0.5 * (1 - k / 5.0) + 0.4
            box(m, PL, (ww, 0.66, HD - 0.5), (HX + sx * 0.0, HH + 0.33 + k * 0.62, HZ), ry=PI / 2, uv=0.45) if False else None
    # roof: two pitched tiled slabs along X (ridge along X at y = HH + 2.3)
    ridge_y = HH + 2.4
    slope = math.atan2(2.4, hz_ + 0.6)
    sl_len = math.hypot(hz_ + 0.7, 2.4)
    for sz in (-1, 1):
        box(m, RT, (HW + 1.1, 0.22, sl_len + 0.2), (HX, ridge_y - 1.2, HZ + sz * (hz_ + 0.7) * 0.5), rx=sz * slope, uv=0.65, col=tint_col(rng, 0.05), bevel=0.04)
    # gable infill triangles using thin stepped slabs
    for sx in (-1, 1):
        for k in range(4):
            ww = (1 - k / 4.0) * 2.6
            box(m, PL, (ww * 2.0, 0.6, 0.4), (HX + sx * (hx_ - 0.05), HH + 0.3 + k * 0.6, HZ), ry=PI / 2, uv=0.45, col=tint_col(rng, 0.05))
    # timber framing beams on walls
    for yy in (2.7, HH - 0.1):
        box(m, WR, (HW + 1.0, 0.22, 0.26), (HX, yy, HZ + hz_ + 0.10), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
        box(m, WR, (HW + 1.0, 0.22, 0.26), (HX, yy, HZ - hz_ - 0.10), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
        box(m, WR, (0.26, 0.22, HD + 0.9), (HX + hx_ + 0.10, yy, HZ), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
        box(m, WR, (0.26, 0.22, HD + 0.9), (HX - hx_ - 0.10, yy, HZ), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    # chimney
    box(m, STD, (1.0, 2.6, 1.0), (HX + 2.8, HH + 2.6, HZ - 1.6), uv=0.45, col=tint_col(rng, 0.06), bevel=0.05)
    box(m, ST, (1.3, 0.24, 1.3), (HX + 2.8, HH + 3.95, HZ - 1.6), uv=0.45, bevel=0.05)
    # ================================================= mill house INTERIOR: paved floor, ceiling, hurst frame, millstones, cog wheel, sacks, lamps
    fy_ = 0.14
    box(m, PAV, (HW - 1.0, 0.28, HD - 1.0), (HX, 0.0, HZ), uv=0.30, col=(0.84, 0.88, 0.92), bevel=0.03)
    box(m, WR, (HW - 0.9, 0.22, HD - 0.9), (HX, HH - 0.16, HZ), uv=0.55, col=tint_col(rng, 0.08), bevel=0.04)
    for k in range(4):
        zz = HZ - hz_ + 1.0 + k * (HD - 2.0) / 3.0
        box(m, WR, (HW - 1.0, 0.26, 0.24), (HX, HH - 0.44, zz), uv=0.55, col=tint_col(rng, 0.09), bevel=0.035)
    # lit niche on the north inner wall (seen through the open door)
    box(m, STD, (2.1, 2.75, 0.16), (HX, fy_ + 1.50, HZ - hz_ + 0.56), uv=0.45, bevel=0.03)
    box(m, WG, (1.35, 2.10, 0.06), (HX, fy_ + 1.48, HZ - hz_ + 0.66), uv=1.0)
    box(m, STD, (1.85, 0.18, 0.42), (HX, fy_ + 0.24, HZ - hz_ + 0.72), uv=0.5, col=tint_col(rng, 0.05), bevel=0.035)
    for qx in (-0.55, 0.0, 0.55):
        lathe(m, MI["temple_stone_red" if qx else "bronze_gold"], [(0.11, 0.0), (0.17, 0.10), (0.15, 0.30), (0.09, 0.36)], center=(HX + qx, fy_ + 0.33, HZ - hz_ + 0.74), seg=9, uv=0.7, col=tint_col(rng, 0.1))
    # interior timber posts (either side of the door bay)
    for sx_ in (-1, 1):
        box(m, WR, (0.34, HH - 0.5, 0.34), (HX + sx_ * 1.55, fy_ + (HH - 0.5) * 0.5, HZ + hz_ - 1.15), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    # millstone pair + timber hurst frame (left bay)
    MX_, MZ_ = HX - 2.0, HZ - 0.3
    box(m, WR, (2.0, 0.34, 2.0), (MX_, fy_ + 0.17, MZ_), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    cyl(m, ST, 0.86, 0.80, 0.34, center=(MX_, fy_ + 0.51, MZ_), seg=14, uv=0.45, col=(0.86, 0.89, 0.92))
    cyl(m, ST, 0.78, 0.74, 0.30, center=(MX_, fy_ + 0.83, MZ_), seg=14, uv=0.45, col=(0.90, 0.93, 0.95))
    cyl(m, MI["iron"], 0.10, 0.10, 0.40, center=(MX_, fy_ + 0.86, MZ_), seg=8, uv=0.8)
    for sx_ in (-1, 1):
        box(m, WR, (0.28, 2.85, 0.28), (MX_ + sx_ * 1.12, fy_ + 1.42, MZ_), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    box(m, WR, (2.55, 0.26, 0.30), (MX_, fy_ + 2.86, MZ_), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    box(m, WR, (0.30, 0.30, 1.9), (MX_ - 1.12, fy_ + 2.86, MZ_), uv=0.55, col=tint_col(rng, 0.09), bevel=0.04)
    # big wooden cog wheel against the north wall (in XY plane) with teeth + hub
    GWX_, GWY_, GWZ_, GWR_ = HX - 2.0, fy_ + 2.15, HZ - hz_ + 1.02, 0.92
    xf_w = G.translate(GWX_, GWY_, GWZ_) @ G.rot_x(PI / 2)
    lathe(m, WR, [(0.16, -0.10), (GWR_ * 0.86, -0.10), (GWR_ * 0.86, 0.10), (GWR_ * 0.70, 0.10), (GWR_ * 0.70, 0.0), (0.16, 0.0)], center=(0, 0, 0), seg=18, uv=0.55, col=tint_col(rng, 0.1), xform=xf_w)
    cyl(m, WR, 0.20, 0.20, 0.34, center=(GWX_, GWY_, GWZ_), rx=PI / 2, seg=10, uv=0.55)
    for k in range(4):
        a_ = k * PI / 4
        box(m, WR, (GWR_ * 0.72, 0.16, 0.12), (GWX_, GWY_, GWZ_), rz=a_, uv=0.55, col=tint_col(rng, 0.1), bevel=0.02)
    for k in range(16):
        a_ = 2 * PI * k / 16
        box(m, WR, (0.17, 0.26, 0.18), (GWX_ + math.sin(a_) * (GWR_ + 0.10), GWY_ + math.cos(a_) * (GWR_ + 0.10), GWZ_), rz=-a_, uv=0.55, col=tint_col(rng, 0.1), bevel=0.02)
    # flour sacks, barrel row, crates & ladles (right bay)
    for k in range(5):
        blob(m, MI["fabric"], (HX + 1.35 + (k % 3) * 0.72, fy_ + 0.38 + (k // 3) * 0.62, HZ - 0.75 + (k // 3) * 0.42 + rng.uniform(-0.08, 0.08)), 0.42,
             seed=k + 21, squash=(1.0, 0.82, 0.9), rough=0.16, seg=9, rings=6, uv=0.5, col=(0.80, 0.74, 0.62) if k % 2 else (0.72, 0.64, 0.50))
    for k in range(3):
        cyl(m, WR, 0.34, 0.30, 0.95, center=(HX + 0.65 + (k % 2) * 0.78, fy_, HZ - 1.85 + (k // 2) * 0.72), seg=10, uv=0.6, col=tint_col(rng, 0.1))
        for yy_ in (0.20, 0.72):
            cyl(m, MI["iron"], 0.355, 0.35, 0.07, center=(HX + 0.65 + (k % 2) * 0.78, fy_ + yy_, HZ - 1.85 + (k // 2) * 0.72), seg=10, uv=0.7)
    box(m, WR, (1.9, 0.12, 0.8), (HX + 2.55, fy_ + 0.78, HZ - 0.9), uv=0.55, col=tint_col(rng, 0.09), bevel=0.03)
    for sx_ in (-1, 1):
        box(m, WR, (0.16, 0.72, 0.70), (HX + 2.55 + sx_ * 0.78, fy_ + 0.36, HZ - 0.9), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
    # hanging brass lamps (4) + roof lantern glow at the door bay
    for (lx_, lz_) in ((HX - 0.9, HZ + 0.9), (HX + 1.1, HZ + 0.8), (HX - 2.2, HZ + 1.2), (HX + 2.4, HZ - 0.1)):
        hang_lamp(m, LG, MI["iron"], BG, lx_, HH - 1.42, lz_, s=0.78, chain=0.62)
    # ---- south doorway: open arch with swung-out teak leaves + threshold + hanging lamps (interior glows through)
    for q in (-1, 1):
        box(m, WR, (0.78, 2.28, 0.09), (HX + q * 1.32, 1.16, HZ + hz_ + 0.52), ry=q * -1.05, uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
        for yy_ in (0.5, 1.5):
            box(m, MI["iron"], (0.66, 0.07, 0.03), (HX + q * 1.30, yy_, HZ + hz_ + 0.55), ry=q * -1.05, uv=0.7) if False else None
    box(m, PAV, (2.3, 0.18, 0.62), (HX, 0.09, HZ + hz_ + 0.28), uv=0.42, col=tint_col(rng, 0.05), bevel=0.04)
    # window on the south face (warm) with timber sill & jali bars
    box(m, WG, (1.1, 1.15, 0.08), (HX + 2.9, 2.05, HZ + hz_ + 0.04), uv=1.0)
    box(m, STD, (1.5, 0.15, 0.28), (HX + 2.9, 1.40, HZ + hz_ + 0.08), uv=0.5, bevel=0.03)
    box(m, WR, (0.07, 1.15, 0.07), (HX + 2.9, 2.05, HZ + hz_ + 0.10), uv=0.6)
    box(m, WR, (1.1, 0.07, 0.07), (HX + 2.9, 2.05, HZ + hz_ + 0.10), uv=0.6)
    for sx in (-1, 1):
        box(m, LG, (0.28, 0.42, 0.28), (HX + sx * 1.25, 2.65, HZ + hz_ + 0.30), uv=1.0)
        box(m, MI["iron"], (0.40, 0.08, 0.40), (HX + sx * 1.25, 2.90, HZ + hz_ + 0.30), uv=0.6)
    # sacks & barrels by the door, wooden crate stack
    for k in range(4):
        blob(m, MI["fabric"], (HX - 2.4 + k * 0.7, 0.42, HZ + hz_ + 0.6 + rng.uniform(-0.1, 0.25)), 0.42, seed=k + 5, squash=(1.0, 0.8, 0.9), rough=0.18, seg=9, rings=6, uv=0.5, col=(0.72, 0.64, 0.50))
    for k in range(3):
        cyl(m, WR, 0.34, 0.30, 0.95, center=(HX + 3.4 + (k % 2) * 0.75, 0.0, HZ + hz_ + 0.7 + (k // 2) * 0.8), seg=10, uv=0.6, col=tint_col(rng, 0.1))
        # iron hoops
        for yy_ in (0.2, 0.72):
            cyl(m, MI["iron"], 0.355, 0.35, 0.07, center=(HX + 3.4 + (k % 2) * 0.75, yy_, HZ + hz_ + 0.7 + (k // 2) * 0.8), seg=10, uv=0.7)
    # stone steps from terrace down to the water (east side, south face at x=20)
    stair_flight(m, ST, WS, rng, 4.0, 11, 0.21, 0.5, top_y=0.0, z0=15.0, x=18.4, cheek=True, cheek_h=0.45, cheek_w=0.5, block_w=1.4, tread_mi=PAV, riser_mi=WS, cheek_mi=WS)
    # lamp posts along terrace edge & dam crest
    for (lx, lz, yy) in ((-12.5, 13.8, 0.0), (-4.0, 14.0, 0.0), (4.5, 14.0, 0.0), (11.8, 14.0, 0.0), (24.0, 12.0, 0.0), (24.0, 3.0, 0.0), (-11.0, DZ + 1.0, DH + 0.3), (0.0, DZ + 1.0, DH + 0.3), (10.0, DZ + 1.0, DH + 0.3), (-34.5, AQ_Z + 0.75, AQ_Y + 1.3)):
        lantern(m, WS, LG, STD, (lx, yy, lz), h=2.5, rng=rng, style="iron")
        base_box_y = yy
        box(m, WS, (0.5, 0.7, 0.5), (lx, yy + 0.35, lz), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.04)
    # signal mast + banner on the dam gatehouse
    cyl(m, BG, 0.06, 0.045, 4.8, center=(19.6, DH + 8.2, DZ), seg=6, uv=0.8)
    box(m, MI["cloth_teal"], (0.06, 2.0, 1.3), (19.6 + 0.68, DH + 11.6, DZ), uv=0.7, bevel=0.0)
    save("mill", m, MATS)


# ====================================================================== NW outlook shrine
def build_outlook():
    rng = random.Random(1421)
    m = G.Mesh("outlook"); ST, STD, STR, WS, WSD, PAV, BR, BG, LG = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"], MI["bronze"], MI["bronze_gold"], MI["lantern_glow"]
    platform(m, 0, 0, 8.0, 5.6, 0.0, 2.6, WSD, PAV, rng, wall_t=0.8, course_h=0.56, block_w=1.4, top_slab=0.26, cool=0.06, rim_mi=WS)
    # chhatri with one broken pillar
    chhatri(m, ST, STD, BR, (-1.6, 0.0, -0.4), size=3.5, height=5.0, rng=rng, mi_glow=LG, ribs=8)
    # low bench walls + balustrade facing the lake (east & south-east)
    balustrade(m, WS, rng, 7.5, -4.8, 7.5, 4.8, 0.0, h=0.95, post_step=2.2)
    balustrade(m, WS, rng, 3.2, 5.2, 7.5, 5.2, 0.0, h=0.95, post_step=2.2)
    # stone bench
    box(m, ST, (3.4, 0.22, 0.7), (4.4, 0.52, 2.6), uv=0.45, col=tint_col(rng, 0.06), bevel=0.05)
    for sx in (-1, 1):
        box(m, STD, (0.45, 0.42, 0.6), (4.4 + sx * 1.3, 0.21, 2.6), uv=0.45, bevel=0.04)
    # lantern posts at corners
    for (lx, lz) in ((7.0, -4.2), (7.0, 4.4), (3.0, 5.0)):
        lantern(m, WS, LG, STD, (lx, 0.0, lz), h=2.4, rng=rng, style="stone")
    # telescope-like brass sighting ring on a post (viewpoint marker)
    cyl(m, STD, 0.16, 0.12, 1.3, center=(6.4, 0.0, 1.2), seg=8, uv=0.5)
    lathe(m, BG, [(0.06, 0.0), (0.10, 0.08), (0.30, 0.34), (0.36, 0.46), (0.30, 0.48), (0.22, 0.38)], center=(6.4, 1.3, 1.2), seg=14, uv=0.6, xform=G.translate(6.4, 1.3, 1.2) @ G.rot_z(-0.9) @ G.translate(-6.4, -1.3, -1.2))
    # prayer flags / banner pole
    cyl(m, BG, 0.055, 0.04, 5.6, center=(-4.6, 0.0, 3.8), seg=6, uv=0.8)
    box(m, MI["cloth_red"], (0.06, 1.4, 1.1), (-4.6, 4.6, 4.35), uv=0.7, bevel=0.0)
    box(m, MI["cloth_ochre"], (0.06, 1.0, 1.05), (-4.6, 3.5, 4.33), uv=0.7, bevel=0.0)
    save("outlook", m, MATS)


if __name__ == "__main__":
    which = sys.argv[1:] or ["bazaar", "mill", "outlook"]
    table = {"bazaar": build_bazaar, "mill": build_mill, "outlook": build_outlook}
    for n in which:
        table[n]()
