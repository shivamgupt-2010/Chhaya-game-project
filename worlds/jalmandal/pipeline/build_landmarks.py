#!/usr/bin/env python3
"""JALMANDAL landmark builders — part 2: causeway, arrival gate, sunken temple, bazaar, mill/aqueduct, outlook."""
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
from jhelpers import balustrade, platform, pier, petal, orb_sphere, ring_of_blocks, arch_bridge, rail_line, arch_curve_ring
from build_palace import hang_lamp
import world_def as W
PI = math.pi
MATS = std_materials()


def brazier_stand(m, rng, x, y, z, h=1.5, bowl_r=0.62):
    """Iron fire bowl on a stone/iron tripod."""
    IR, COAL = MI["iron"], MI["coal"]
    box(m, MI["wet_stone"], (0.72, 0.22, 0.72), (x, y + 0.11, z), uv=0.5, col=tint_col(rng, 0.06, cool=0.03), bevel=0.04)
    box(m, MI["wet_stone"], (0.52, 0.20, 0.52), (x, y + 0.32, z), uv=0.5, col=tint_col(rng, 0.06, cool=0.03), bevel=0.04)
    cyl(m, IR, 0.14, 0.11, h * 0.62, center=(x, y + 0.42, z), seg=8, uv=0.6)
    lathe(m, IR, [(0.16, 0.0), (0.30, 0.10), (bowl_r * 0.82, 0.26), (bowl_r, 0.42), (bowl_r * 0.94, 0.48), (bowl_r * 0.80, 0.40)],
          center=(x, y + 0.42 + h * 0.62, z), seg=14, uv=0.7)
    by = y + 0.42 + h * 0.62 + 0.44
    # glowing coals & ember mound (animated flames are rendered as particles in runtime)
    for k in range(9):
        a = k * 2.1 + rng.uniform(-0.3, 0.3)
        rr = rng.uniform(0.0, bowl_r * 0.56)
        blob(m, COAL, (x + math.cos(a) * rr, by + 0.04, z + math.sin(a) * rr), rng.uniform(0.13, 0.22), seed=k + 3, squash=(1, 0.65, 1), rough=0.25, seg=7, rings=5, uv=0.8)
    for k in range(4):
        a = k * 1.57 + 0.4
        rr = bowl_r * rng.uniform(0.08, 0.28)
        blob(m, MI["lantern_glow"], (x + math.cos(a) * rr, by + 0.06, z + math.sin(a) * rr), rng.uniform(0.07, 0.11), seed=k + 21, squash=(1.0, 0.42, 1.0), rough=0.2, seg=6, rings=4, uv=0.8)
    return (x, by + 0.9, z)


# ====================================================================== causeway bridge
def build_causeway():
    rng = random.Random(1301)
    z0, z1 = W.CAUSEWAY_Z0, W.CAUSEWAY_Z1
    y0, y1 = W.CAUSEWAY_Y0, W.CAUSEWAY_Y1
    piers_z = [62.0, 74.0, 86.0, 98.0, 110.0]
    m, lamps = arch_bridge("causeway", z0, z1, y0, y1, 9.2, piers_z, -8.6, rng, lamp_every=1, lamp_sides=True, lamp_h=2.7,
                           deck_mi=MI["paving"], side_mi=MI["wet_stone"], para_mi=MI["temple_stone_dark"],
                           rail_h=1.0, arch_thick=0.58, span_exp=1.7, span_pw=0.62, end_lamps=True, pier_d=2.3)
    # heavy abutments at both ends
    for (zz, yy, dd) in ((z0 + 0.6, y0, 2.4), (z1 - 0.6, y1, 2.4)):
        box(m, MI["wet_stone"], (10.6, 3.0, dd), (0, yy - 1.65, zz), uv=0.32, col=(0.86, 0.90, 0.93), bevel=0.07)
    # mid-bridge shrine kiosks (chhatris) on piers 2 and 4
    for pc in (62.0, 98.0):
        yy = y0 + (y1 - y0) * (pc - z0) / (z1 - z0)
        for sx in (-1, 1):
            chhatri(m, MI["temple_stone"], MI["temple_stone_dark"], MI["bronze"], (sx * 5.0, yy - 2.9, pc), size=2.1, height=3.4,
                    rng=rng, mi_glow=MI["lantern_glow"], ribs=6, finial=True, base_pad=True)
        # arched struts from kiosk to deck edge
        for sx in (-1, 1):
            box(m, MI["wet_stone"], (0.9, 0.5, 1.2), (sx * 4.35, yy - 0.3, pc), uv=0.5, col=tint_col(rng, 0.05, cool=0.03), bevel=0.04)
    # glowing rune medallions on each pier face (south faces)
    for i, pc in enumerate(piers_z):
        yy = y0 + (y1 - y0) * (pc - z0) / (z1 - z0)
        cyl(m, MI["temple_stone_dark"], 0.92, 0.92, 0.22, center=(0, yy - 1.45, pc + 1.16), rx=PI / 2, seg=16, uv=0.5)
        cyl(m, MI["rune_cyan"], 0.50, 0.50, 0.06, center=(0, yy - 1.45, pc + 1.56), rx=PI / 2, seg=14, uv=1.0)
        for k in range(8):
            a = k * PI / 4
            box(m, MI["temple_stone_dark"], (0.14, 0.34, 0.12), (math.cos(a) * 0.74, yy - 1.45 + math.sin(a) * 0.74, pc + 1.52), rz=a + PI / 2, uv=0.6)
    save("causeway", m, MATS)
    print("   lamps:", len(lamps))


# ====================================================================== arrival gate (south terrace)
def build_arrival():
    rng = random.Random(1311)
    m = G.Mesh("arrival"); ST, STD, STR, WS, WSD, PAV = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"]
    BR, BG, WDR, IR, LG, WG, RU = MI["bronze"], MI["bronze_gold"], MI["wood_red"], MI["iron"], MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"]
    # terrace platform: local top y=0, world y=8.6 at z=128 -> spans world z 119..137
    platform(m, 0, 0, 14.0, 8.6, 0.0, 4.2, WSD, PAV, rng, wall_t=0.95, course_h=0.62, block_w=1.6, top_slab=0.30, cool=0.06, rim_mi=WS)
    # buttress piers along the south cliff face / retaining wall
    for x in (-12.6, -8.4, -4.2, 4.2, 8.4, 12.6):
        box(m, WS, (1.5, 4.6, 1.2), (x, -2.3, 8.95), uv=0.42, taper=0.82, col=tint_col(rng, 0.07, cool=0.05), bevel=0.05)
    # balustrades on terrace edges (gaps: north centre for bridge, south centre for stair)
    def gap_n(t):
        return abs(t - 0.5) < 0.19 or t < 0.035 or t > 0.965

    def gap_s(t):
        return abs(t - 0.5) < 0.21 or t < 0.035 or t > 0.965

    balustrade(m, WS, rng, -13.5, -8.0, 13.5, -8.0, 0.0, h=0.95, skip=gap_n, post_step=2.2)
    balustrade(m, WS, rng, -13.5, 8.2, 13.5, 8.2, 0.0, h=0.95, skip=gap_s, post_step=2.2)
    balustrade(m, WS, rng, -13.7, -7.4, -13.7, 7.6, 0.0, h=0.95, post_step=2.6)
    balustrade(m, WS, rng, 13.7, -7.4, 13.7, 7.6, 0.0, h=0.95, post_step=2.6)
    # ---- grand torana gateway (facing north, z=-1.4)
    GZ = -1.6
    for sx in (-1, 1):
        gx = sx * 5.4
        # stepped pedestal
        box(m, STD, (3.3, 0.55, 3.3), (gx, 0.275, GZ), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
        box(m, ST, (2.8, 0.50, 2.8), (gx, 0.80, GZ), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
        box(m, STD, (2.35, 0.45, 2.35), (gx, 1.275, GZ), uv=0.4, col=tint_col(rng, 0.05), bevel=0.06)
        yb = 1.5
        # square carved shaft in 5 bands with inset panel faces
        hs = [2.6, 2.5, 2.4, 2.3, 2.2]
        ws = [1.55, 1.45, 1.36, 1.28, 1.2]
        y = yb
        for i, (hh, ww) in enumerate(zip(hs, ws)):
            box(m, ST if i % 2 == 0 else STD, (ww, hh - 0.14, ww), (gx, y + hh * 0.5, GZ), uv=0.42, col=tint_col(rng, 0.05, cool=0.02), bevel=0.055)
            # raised band
            box(m, STR, (ww + 0.16, 0.16, ww + 0.16), (gx, y + hh - 0.06, GZ), uv=0.45, bevel=0.04)
            # incised panel on the 4 faces
            for (ax, az, ry_) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
                tmp = G.Mesh("pan")
                box(tmp, STD, (ww * 0.52, hh * 0.58, 0.05), (0, 0, ww * 0.5 + 0.008), uv=0.6, col=(0.55, 0.50, 0.42), bevel=0.0)
                if i in (1, 3):
                    box(tmp, RU, (ww * 0.14, hh * 0.40, 0.05), (0, 0, ww * 0.5 + 0.03), uv=1.0, bevel=0.0)
                m.add_mesh(tmp, xform=G.translate(gx, y + hh * 0.5, GZ) @ G.rot_y(ry_))
            y += hh
        # flared capital + abacus
        lathe(m, STR, [(1.22 * 0.62, 0.0), (1.22 * 0.78, 0.28), (1.22 * 1.05, 0.62), (1.22 * 1.12, 0.78)], center=(gx, y, GZ), seg=4, uv=0.5, ry=PI / 4)
        box(m, STD, (2.6, 0.30, 2.6), (gx, y + 0.93, GZ), uv=0.45, col=tint_col(rng, 0.05), bevel=0.05)
        yc = y + 1.08
        # top chhatri shrine
        chhatri(m, ST, STD, BR, (gx, yc, GZ), size=2.5, height=4.1, rng=rng, mi_glow=LG, ribs=8, base_pad=False, finial=True)
        # flanking brass lamp brackets on the shaft
        for sz in (1, -1):
            box(m, IR, (0.08, 0.08, 0.9), (gx, 5.6, GZ + sz * 1.15), uv=0.6)
            box(m, LG, (0.30, 0.44, 0.30), (gx, 5.35, GZ + sz * 1.55), uv=1.0)
            box(m, IR, (0.42, 0.07, 0.42), (gx, 5.60, GZ + sz * 1.55), uv=0.6)
    # torana beams spanning between the columns
    TY1, TY2 = 11.2, 13.3
    G.glb_placeholder = None
    box(m, STD, (13.8, 0.55, 1.15), (0, TY1, GZ), uv=0.42, col=tint_col(rng, 0.05), bevel=0.06)
    box(m, ST, (13.0, 0.42, 0.92), (0, TY1 + 0.48, GZ), uv=0.42, col=tint_col(rng, 0.05), bevel=0.06)
    # dentil brackets under TY1
    for k in range(15):
        xx = -6.3 + k * 0.9
        box(m, STR, (0.34, 0.42, 0.95), (xx, TY1 - 0.46, GZ + 0.06), uv=0.55, col=tint_col(rng, 0.06), bevel=0.04, taper=0.6)
    # cusped arch openings (three small arches) between columns: front and back
    for sz in (1, -1):
        tmp = G.Mesh("ar")
        arch_ring(tmp, ST, rng, 0, 6.4, 0.0, 7.4, 2.9, depth=0.5, thick=0.44, n=15, pointed=0.72)
        arch_ring(tmp, STR, rng, 0, 6.4, 0.0, 3.5, 2.2, depth=0.34, thick=0.26, n=11, pointed=0.65, xform=G.translate(3.78, 0, 0))
        arch_ring(tmp, STR, rng, 0, 6.4, 0.0, 3.5, 2.2, depth=0.34, thick=0.26, n=11, pointed=0.65, xform=G.translate(-3.78, 0, 0))
        m.add_mesh(tmp, xform=G.translate(0, 0, GZ + sz * 0.30) @ (G.rot_y(0) if sz > 0 else G.rot_y(PI)))
    # hanging brass bells under the central arch
    for xx in (-1.9, 0.0, 1.9):
        cyl(m, BG, 0.03, 0.03, 0.9, center=(xx, 9.0, GZ), seg=5, uv=0.6)
        lathe(m, BG, [(0.30, 0.0), (0.24, 0.16), (0.12, 0.34), (0.06, 0.46), (0.0, 0.50)], center=(xx, 8.55, GZ), seg=10, uv=0.7)
    # central lotus medallion + sun disc on the entablature (gold)
    for sz in (1, -1):
        lathe(m, BG, [(0.0, 0.72), (0.34, 0.66), (0.52, 0.50), (0.64, 0.30), (0.72, 0.08), (0.74, 0.0)],
              center=(0, 0, GZ + sz * 0.60), seg=20, uv=0.6, xform=G.translate(0, TY1 + 0.25, 0) @ (G.rot_x(sz * PI / 2)))
        # ring of petals (flat discs)
        for k in range(10):
            a = k * PI / 5
            tmp = G.Mesh("pt")
            box(tmp, STR, (0.9, 0.34, 0.10), (0, 0.88, 0.0), uv=0.6, bevel=0.04)
            m.add_mesh(tmp, xform=G.translate(0, TY1 + 0.25, GZ + sz * 0.66) @ G.rot_x(sz * PI / 2) @ G.rot_z(a))
    # crest: three stepped merlons / small kiosks over the centre
    box(m, STD, (6.4, 0.5, 0.9), (0, TY2 + 0.25, GZ), uv=0.42, bevel=0.06)
    chhatri(m, ST, STD, BR, (0, TY2 + 0.5, GZ), size=3.3, height=5.0, rng=rng, mi_glow=WG, ribs=8, base_pad=False)
    for sx in (-1, 1):
        box(m, STR, (1.5, 1.3, 0.8), (sx * 2.6, TY2 + 0.95, GZ), uv=0.5, col=tint_col(rng, 0.05), bevel=0.06, taper=0.72)
        dome(m, BR, (sx * 2.6, TY2 + 1.65, GZ), 0.55, height=0.85, seg=12, finial=True, finial_mi=BG)
    # banners flanking
    for sx in (-1, 1):
        cyl(m, BG, 0.06, 0.045, 6.5, center=(sx * 6.0, 6.0, GZ - 1.0), seg=6, uv=0.8)
        box(m, MI["cloth_teal"], (0.06, 3.4, 1.05), (sx * 6.0, 11.6, GZ - 1.55), uv=0.7, bevel=0.0)
        box(m, MI["cloth_ochre"], (0.07, 0.5, 1.0), (sx * 6.0, 10.15, GZ - 1.55), uv=0.7, bevel=0.0)
    # ---- flanking chhatris on the terrace
    for sx in (-1, 1):
        chhatri(m, ST, STD, BR, (sx * 10.9, 0.0, 1.6), size=3.0, height=4.6, rng=rng, mi_glow=LG, ribs=8)
        box(m, STD, (0.42, 1.25, 0.42), (sx * 9.2, 0.62, 1.6), uv=0.45, col=tint_col(rng, 0.06), bevel=0.05)
        box(m, LG, (0.32, 0.44, 0.32), (sx * 9.2, 1.44, 1.6), uv=1.0)
        lathe(m, STD, [(0.36, 0.0), (0.24, 0.12), (0.06, 0.26), (0.0, 0.36)], center=(sx * 9.2, 1.66, 1.6), seg=8, uv=0.7)
    # ---- braziers framing the passage
    for sx in (-1, 1):
        for zz in (-5.4, 4.6):
            brazier_stand(m, rng, sx * 3.6, 0.0, zz)
    # ---- stair flight behind terrace (south, climbing toward +Z, world z 136 -> ~148)
    st = G.Mesh("st")
    n_st, sh, sd = 16, 0.30, 0.60
    stair_flight(st, ST, WS, rng, 9.0, n_st, sh, sd, top_y=0.0, z0=0.0, x=0.0, cheek=True, cheek_h=0.52, cheek_w=0.6,
                 block_w=1.8, tread_mi=PAV, riser_mi=WS, cheek_mi=WS)
    # built descending toward +Z -> rotate PI so it ascends toward +Z from the terrace edge
    m.add_mesh(st, xform=G.translate(0, 0.30, 10.4) @ G.rot_y(PI) @ G.translate(0, 0, -n_st * sd))
    # newel posts with lanterns at stair foot
    for sx in (-1, 1):
        box(m, WS, (0.95, 1.6, 0.95), (sx * 5.1, 0.80, 8.7), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
        box(m, ST, (1.1, 0.2, 1.1), (sx * 5.1, 1.70, 8.7), uv=0.45, bevel=0.04)
        lantern(m, WS, LG, STD, (sx * 5.1, 1.8, 8.7), h=1.9, rng=rng, style="stone")
    save("arrival", m, MATS)


# ====================================================================== sunken shikhara temple
def build_sunken():
    rng = random.Random(1321)
    m = G.Mesh("sunken"); ST, STD, STR, WS, WSD, PAV = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"]
    BR, BG, LG, WG, RU, MO, IR = MI["bronze"], MI["bronze_gold"], MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"], MI["moss"], MI["iron"]
    # jagati platform 18 x 12, top local y=0 (world 1.0)
    platform(m, 0, 0.5, 9.5, 7.0, 0.0, 4.6, WSD, PAV, rng, wall_t=0.85, course_h=0.62, block_w=1.5, top_slab=0.28, cool=0.06, rim_mi=WS)
    # front steps (south) descending into the water: 6 steps
    stair_flight(m, ST, WS, rng, 6.4, 8, 0.24, 0.55, top_y=0.0, z0=7.5, x=0.0, cheek=True, cheek_h=0.50, cheek_w=0.55,
                 block_w=1.6, tread_mi=PAV, riser_mi=WS, cheek_mi=WS)
    # sub-shrine base offset and main garbhagriha (5.2 sq) at z=-2.0
    CZ = -2.2
    box(m, STD, (6.6, 0.45, 6.6), (0, 0.225, CZ), uv=0.4, col=tint_col(rng, 0.05), bevel=0.05)
    yb = 0.45
    GHS = 5.3; GHH = 4.6
    for (ax, az, ry) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
        wall_with_arches(m, ST, rng, GHS, GHH, 0.72, n_arch=1, arch_w=1.9, arch_h=3.3, base_y=0.0,
                         xform=G.translate(ax * GHS * 0.5, yb, CZ + az * GHS * 0.5) @ G.rot_y(ry),
                         mi_frame=STD, course_h=0.5, block_w=1.05, cornice_mi=STD, top_cornice=True, alt_mi=STR)
    # south doorway: open portal (interior visible) + lintel with glowing runes + open teak leaves
    ib = GHS * 0.5 - 0.72                      # inner half-size of the garbhagriha (wall 0.72)
    box(m, PAV, (2 * ib, 0.30, 2 * ib), (0, yb + 0.02, CZ), uv=0.34, col=(0.82, 0.86, 0.89), bevel=0.03)
    fy = yb + 0.17
    # inner shrine: lingam on yoni pedestal with bronze serpent ring, lit back niche, hanging lamps, corner pillars
    box(m, STD, (1.5, 2.1, 0.10), (0, fy + 1.30, CZ - ib + 0.05), uv=0.45)
    box(m, WG, (0.95, 1.65, 0.05), (0, fy + 1.30, CZ - ib + 0.12), uv=1.0)
    box(m, RU, (0.20, 1.3, 0.04), (0, fy + 1.30, CZ - ib + 0.16), uv=1.0)
    box(m, RU, (0.98, 0.10, 0.04), (0, fy + 2.42, CZ - ib + 0.16), uv=1.0)
    box(m, STD, (1.9, 0.42, 1.3), (0, fy + 0.21, CZ - 0.25), uv=0.42, col=tint_col(rng, 0.05), bevel=0.05)
    lathe(m, WS, [(0.62, 0.0), (0.72, 0.16), (0.50, 0.34), (0.36, 0.62), (0.30, 0.96), (0.0, 1.12)], center=(0, fy + 0.42, CZ - 0.25), seg=14, uv=0.5, col=(0.92, 0.95, 0.97))
    lathe(m, BR, [(0.44, 0.0), (0.52, 0.10), (0.40, 0.22), (0.26, 0.26)], center=(0, fy + 1.42, CZ - 0.25), seg=12, uv=0.6)
    blob(m, LG, (0, fy + 1.62, CZ - 0.25), 0.14, seed=31, squash=(1.0, 1.3, 1.0), rough=0.12, seg=8, rings=6, uv=1.0)
    for k in range(8):
        a = k * PI / 4
        cyl(m, LG, 0.10, 0.08, 0.10, center=(math.cos(a) * 1.35, fy + 0.06, CZ - 0.25 + math.sin(a) * 1.35), seg=8, uv=1.0)
    for (qx, qz) in ((-1.45, -1.45), (1.45, -1.45), (1.45, 0.95), (-1.45, 0.95)):
        pillar(m, ST, STD, qx, CZ + qz, GHH - 0.75, r=0.22, seg=8, rng=rng, y0=fy)
    hang_lamp(m, LG, IR, BR, 0.0, fy + 2.55, CZ - 0.25, s=0.85, chain=0.55)
    for qx in (-1.3, 1.3):
        hang_lamp(m, LG, IR, BR, qx, fy + 2.35, CZ + 0.5, s=0.7, chain=0.5)
    for q in (-1, 1):
        box(m, MI["wood_red"], (0.62, 2.35, 0.10), (q * 1.18, yb + 1.18, CZ + GHS * 0.5 + 0.45), ry=q * -1.05, uv=0.6, col=tint_col(rng, 0.08), bevel=0.035)
    box(m, STR, (2.7, 0.32, 0.5), (0, yb + 3.28, CZ + GHS * 0.5 + 0.10), uv=0.5, col=tint_col(rng, 0.05), bevel=0.05)
    # roof slab + leaning shikhara with broken top
    box(m, STD, (GHS + 0.9, 0.42, GHS + 0.9), (0, yb + GHH + 0.21, CZ), uv=0.34, col=(0.87, 0.91, 0.93), bevel=0.06)
    sh = G.Mesh("shk")
    shikhara(sh, ST, STR, (0, 0, 0), base=4.6, height=13.2, tiers=9, mi_finial=BG, rng=rng, curve=1.34)
    # ^ built with finial; we instead build our own tiers and break the top: simpler = use shikhara and add a broken cap on top
    tilt = 0.055
    m.add_mesh(sh, xform=G.translate(0, yb + GHH + 0.42, CZ) @ G.rot_z(-tilt))
    # corner mini turrets (3 intact, 1 broken)
    for k, (ux, uz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        px, pz = CZ * 0 + ux * 2.62, CZ + uz * 2.62
        if k == 2:
            box(m, STD, (1.1, 2.2, 1.1), (px, yb + GHH + 0.42 + 1.1, pz), uv=0.5, col=tint_col(rng, 0.06), bevel=0.05)
            blob(m, ST, (px, yb + GHH + 0.42 + 2.3, pz), 0.72, seed=91, squash=(1, 0.42, 1), rough=0.3, seg=10, rings=6, uv=0.5)
        else:
            box(m, STD, (1.25, 2.9, 1.25), (px, yb + GHH + 0.42 + 1.45, pz), uv=0.5, col=tint_col(rng, 0.06), bevel=0.05)
            box(m, STR, (1.45, 0.18, 1.45), (px, yb + GHH + 0.42 + 2.95, pz), uv=0.5, bevel=0.04)
            dome(m, BR, (px, yb + GHH + 0.42 + 3.04, pz), 0.62, height=1.6, seg=12, finial=True, finial_mi=BG)
    # mandapa (pillared hall) in front of the shrine: 5.6 x 4.6, flat roof with corner chhatris (one collapsed)
    MY0 = 0.0; MH = 3.9
    MX, MZ0, MZ1 = 3.1, CZ + GHS * 0.5 + 0.15, CZ + GHS * 0.5 + 0.15 + 4.9
    col_pos = []
    for xx in (-MX, -MX / 3, MX / 3, MX):
        col_pos.append((xx, MZ0 + 0.6))
        col_pos.append((xx, MZ1 - 0.4))
    for i, (px, pz) in enumerate(col_pos):
        broken = (i in (2, 11))
        pillar(m, ST, STD, px, pz, MH, r=0.34, seg=8, broken=broken, rng=rng, y0=MY0)
    # roof slabs over mandapa: old flat stone slabs with gaps (collapsed section)
    for i, xx in enumerate((-2.55, -0.85, 0.85, 2.55)):
        if i == 2:
            # collapsed bay: one tilted slab fallen onto the pillars
            box(m, STD, (1.5, 0.34, 4.2), (xx - 0.4, MY0 + MH + 1.25, (MZ0 + MZ1) * 0.5 + 0.2), rz=0.86, rx=0.05, uv=0.4, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
        else:
            box(m, STD, (1.72, 0.36, (MZ1 - MZ0) + 0.9), (xx, MY0 + MH + 0.62, (MZ0 + MZ1) * 0.5), uv=0.36, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    cornice(m, STD, rng, (MZ1 - MZ0) + 1.1, MY0 + MH + 0.80, depth=0.42, thick=0.18, xform=G.translate(-MX - 0.5, 0, (MZ0 + MZ1) * 0.5) @ G.rot_y(PI / 2), front=0.0)
    # roof-top chhatri (intact north-west corner) + remnants
    chhatri(m, ST, STD, BR, (-2.1, MY0 + MH + 0.84, MZ1 - 1.3), size=1.8, height=2.9, rng=rng, ribs=6, finial=True, base_pad=False)
    box(m, STD, (1.5, 0.3, 1.5), (2.1, MY0 + MH + 0.96, MZ1 - 1.3), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    blob(m, ST, (2.25, MY0 + MH + 1.25, MZ1 - 1.2), 0.55, seed=77, squash=(1.1, 0.5, 1), rough=0.3, seg=9, rings=5, uv=0.5)
    # mandapa dressing: hanging brass lanterns, low offering table with diyas, pots
    for (lx_, lz_) in ((-1.9, MZ0 + 1.5), (1.9, MZ0 + 1.5), (-1.9, MZ1 - 1.3), (1.9, MZ1 - 1.3)):
        hang_lamp(m, LG, IR, BR, lx_, MY0 + MH - 0.55, lz_, s=0.8, chain=0.7)
    box(m, STD, (1.6, 0.14, 0.8), (0, MY0 + 0.80, (MZ0 + MZ1) * 0.5 + 0.2), uv=0.5, col=tint_col(rng, 0.05), bevel=0.04)
    for sx_ in (-1, 1):
        box(m, STD, (0.22, 0.72, 0.66), (sx_ * 0.6, MY0 + 0.36, (MZ0 + MZ1) * 0.5 + 0.2), uv=0.5, col=tint_col(rng, 0.05), bevel=0.03)
    for k in range(3):
        px_, pz_ = -0.5 + k * 0.5, (MZ0 + MZ1) * 0.5 + 0.2 + rng.uniform(-0.12, 0.12)
        lathe(m, BG, [(0.10, 0.0), (0.14, 0.03), (0.12, 0.06), (0.02, 0.08)], center=(px_, MY0 + 0.87, pz_), seg=8, uv=0.7)
        blob(m, LG, (px_, MY0 + 0.96, pz_), 0.055, seed=k + 5, squash=(1, 1.5, 1), rough=0.15, seg=7, rings=5, uv=1.0)
    for (px_, pz_, hs_) in ((-2.55, MZ1 - 0.45, 0.62), (2.4, MZ0 + 0.95, 0.5), (0.6, MZ0 + 0.62, 0.42)):
        lathe(m, MI["temple_stone_red"], [(0.16, 0.0), (0.24, 0.12), (0.26, 0.12 + hs_), (0.19, 0.12 + hs_ + 0.08)], center=(px_, MY0 + 0.0, pz_), seg=9, uv=0.7, col=tint_col(rng, 0.08))
        blob(m, MO, (px_, MY0 + 0.12 + hs_ + 0.2, pz_), 0.24, seed=int(px_ * 5) + 9, squash=(1.0, 0.8, 1.0), rough=0.34, seg=8, rings=5, uv=0.7, col=(0.54, 0.72, 0.42))
    # hanging bell + chain in the surviving bay
    cyl(m, BG, 0.025, 0.025, 1.1, center=(-1.6, MY0 + MH - 0.35, (MZ0 + MZ1) * 0.5 - 0.6), seg=5, uv=0.6)
    lathe(m, BG, [(0.26, 0.0), (0.20, 0.14), (0.10, 0.30), (0.0, 0.38)], center=(-1.6, MY0 + MH - 0.72, (MZ0 + MZ1) * 0.5 - 0.6), seg=10, uv=0.7)
    # Nandi pavilion / small altar in front (south-east)
    box(m, STD, (2.2, 0.5, 2.2), (5.6, 0.25, 4.6), uv=0.42, col=tint_col(rng, 0.06), bevel=0.05)
    for (ux, uz) in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)):
        cyl(m, ST, 0.13, 0.11, 2.4, center=(5.6 + ux, 0.5, 4.6 + uz), seg=6, uv=0.6)
    box(m, STD, (2.5, 0.26, 2.5), (5.6, 3.02, 4.6), uv=0.45, col=tint_col(rng, 0.06), bevel=0.05)
    dome(m, BR, (5.6, 3.15, 4.6), 1.0, height=1.5, seg=14, finial=True, finial_mi=BG)
    # altar / lingam-like rounded stone in the pavilion
    lathe(m, WS, [(0.42, 0.0), (0.46, 0.24), (0.36, 0.62), (0.26, 0.95), (0.0, 1.08)], center=(5.6, 0.5, 4.6), seg=10, uv=0.7)
    # ---- drowned ruins around the platform (in the lake, local y below 0)
    ruin_pillars = [(-11.5, 2.0, 1.0), (-10.3, 5.4, -0.4), (-12.4, -3.0, 2.2), (10.8, 5.2, 0.4), (12.2, 1.2, -0.6),
                    (11.4, -4.2, 1.6), (-3.5, 10.8, -0.4), (3.8, 11.4, 0.5), (8.6, 9.8, 2.3), (-8.8, 9.2, 1.9), (-6.2, -10.2, 1.1),
                    (5.4, -10.6, -0.5), (-12.0, -8.4, 0.3), (13.0, -8.0, 2.0), (0.8, 11.6, 1.4)]
    for i, (px, pz, top) in enumerate(ruin_pillars):
        h = top + 3.6
        pillar(m, ST if i % 3 else WS, STD, px, pz, max(1.5, h - 0.1), r=0.42, seg=8, broken=(i % 4 == 0), rng=rng, y0=-3.7)
        if i % 4 != 0:
            # capital + fallen beam fragment across some pairs
            pass
    # fallen architrave beams in the water
    for (px, pz, ry_, ln) in ((-10.9, 3.6, 0.35, 4.4), (11.6, 3.0, -0.28, 3.8), (6.8, 10.6, 1.15, 4.2)):
        box(m, STD, (ln, 0.5, 0.62), (px, 0.28, pz), ry=ry_, rz=0.04, uv=0.42, col=tint_col(rng, 0.07, cool=0.04), bevel=0.06)
    # a drowned stone torana at the front of the steps
    for sx in (-1, 1):
        pillar(m, WS, STD, sx * 5.6, 12.6, 3.4, r=0.45, seg=8, rng=rng, y0=-3.8)
    arch_ring(m, ST, rng, 0.0, 0.0, 12.9, 11.0, 1.6, depth=0.55, thick=0.42, n=11, pointed=0.6)
    # drifting diyas / glowing water runes around the steps
    for i, (px, pz) in enumerate(((-3.8, 10.0), (3.4, 10.4), (-1.2, 12.8), (1.8, 13.4), (5.6, 8.4), (-6.2, 12.0))):
        cyl(m, LG, 0.14, 0.11, 0.10, center=(px, -0.98, pz), seg=8, uv=1.0)
        lathe(m, LG, [(0.05, 0.0), (0.08, 0.12), (0.02, 0.30), (0.0, 0.38)], center=(px, -0.88, pz), seg=6, uv=1.0)
    # rune strips on the platform retaining wall (south face)
    for xx in (-7.6, -5.6, 5.6, 7.6):
        box(m, RU, (0.22, 1.5, 0.05), (xx, -0.5, 7.58), uv=1.0, bevel=0.0)
    save("sunken", m, MATS)


if __name__ == "__main__":
    which = sys.argv[1:] or ["causeway", "arrival", "sunken"]
    table = {"causeway": build_causeway, "arrival": build_arrival, "sunken": build_sunken}
    for n in which:
        table[n]()
