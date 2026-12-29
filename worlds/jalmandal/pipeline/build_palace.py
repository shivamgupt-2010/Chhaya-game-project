#!/usr/bin/env python3
"""Jalmandal landmark builders: Jal Mahal (water palace), Great Ghats, Lotus Sanctum."""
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
from jhelpers import balustrade, platform, pier, petal, orb_sphere, ring_of_blocks, floating_stairs_down
import world_def as W
PI = math.pi
MATS = std_materials()


def glow_row(m, mi_glow, xform, length, y, z, n, w, h, ry=0.0):
    """Row of glowing window panels (boxes) on a wall face in local wall space."""
    for i in range(n):
        x = -length * 0.5 + (i + 0.5) * length / n
        box(m, mi_glow, (w, h, 0.06), (x, y, z), ry=ry, uv=1.0, bevel=0.0, xform=xform)


def hang_lamp(m, mi_glow, mi_iron, mi_acc, x, y, z, s=1.0, chain=0.62):
    """Ceiling-hung lantern: iron rod, cap, glowing glass box and finial. (x,y,z) = bottom of glowing box."""
    cyl(m, mi_iron, 0.022 * s, 0.022 * s, chain, center=(x, y + 0.34 * s + chain * 0.5, z), seg=5, uv=0.8)
    box(m, mi_acc, (0.32 * s, 0.07 * s, 0.32 * s), (x, y + 0.39 * s, z), uv=0.6, bevel=0.02)
    lathe(m, mi_acc, [(0.24 * s, 0.0), (0.12 * s, 0.10 * s), (0.04 * s, 0.20 * s), (0.0, 0.24 * s)], center=(x, y + 0.36 * s, z), seg=6, uv=0.7)
    box(m, mi_glow, (0.25 * s, 0.36 * s, 0.25 * s), (x, y + 0.18 * s, z), uv=1.0, bevel=0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, mi_acc, (0.04 * s, 0.38 * s, 0.04 * s), (x + sx * 0.14 * s, y + 0.18 * s, z + sz * 0.14 * s), uv=0.6)
    lathe(m, mi_acc, [(0.05 * s, 0.0), (0.10 * s, 0.06 * s), (0.04 * s, 0.16 * s), (0.0, 0.22 * s)], center=(x, y - 0.02 * s, z), seg=6, uv=0.7)


def bay_facade(m, rng, xform, length, bays, y_floor, H, grand_idx=None, door_every=2, wall_mi=None, acc_mi=None, glow_mi=None):
    """Lit haveli facade built in local space (X along facade, +Z outward): alternate carved doorways and jali windows
    glowing warm, with wooden frames, stone plinth, thresholds and lamp boxes above each opening."""
    ST, STD, PAV, WD, WR, IR, LG, WG = (MI["temple_stone"], MI["temple_stone_dark"], MI["paving"], MI["wood"], MI["wood_red"],
                                         MI["iron"], MI["lantern_glow"], MI["window_glow"])
    wall_mi = wall_mi if wall_mi is not None else STD
    acc_mi = acc_mi if acc_mi is not None else ST
    glow_mi = glow_mi if glow_mi is not None else WG
    tmp = G.Mesh("bays")
    sp = length / bays
    for i in range(bays):
        x = -length * 0.5 + (i + 0.5) * sp
        grand = (grand_idx is not None and i == grand_idx)
        is_door = grand or (i % door_every == 0) or (bays <= 3)
        # stone plinth + drip band behind each bay
        if is_door:
            w = 1.55 if grand else 1.05
            h = min(2.55, H - 1.25) if grand else min(2.05, H - 1.35)
            yb = y_floor + 0.10
        else:
            w = 0.92; h = min(1.28, H * 0.30); yb = y_floor + min(1.05, H * 0.26 + 0.32)
            w = min(w, sp * 0.58)
        h = max(h, 0.9); w = min(w, sp * (0.78 if grand else 0.62))
        # dark recess surround (so glow reads as an opening inside thick masonry)
        box(tmp, STD, (w + 0.34, h + 0.34, 0.10), (x, yb + h * 0.5, 0.02), uv=0.45, bevel=0.0)
        # threshold / sill
        box(tmp, acc_mi, (w + 0.52 if not grand else w + 0.9, 0.14, 0.42 if not grand else 0.72), (x, y_floor + 0.07, 0.20 if not grand else 0.34),
            uv=0.5, col=tint_col(rng, 0.05), bevel=0.03)
        # jambs
        jw = 0.26 if grand else 0.15
        for sx in (-1, 1):
            box(tmp, acc_mi if grand else WD, (jw, h + 0.24, 0.30), (x + sx * (w * 0.5 + jw * 0.5 + 0.02), yb + h * 0.5 + 0.06, 0.12),
                uv=0.55, col=tint_col(rng, 0.06), bevel=0.03)
        # lintel + cap
        box(tmp, acc_mi, (w + 2 * jw + 0.44, 0.24 if grand else 0.17, 0.40 if grand else 0.30), (x, yb + h + 0.20, 0.15),
            uv=0.5, col=tint_col(rng, 0.05), bevel=0.035)
        if grand:
            box(tmp, acc_mi, (w + 1.2, 0.12, 0.56), (x, yb + h + 0.38, 0.20), uv=0.5, col=tint_col(rng, 0.05), bevel=0.03)
            for sx in (-1, 1):
                # projecting bracket / mini corbel
                box(tmp, acc_mi, (0.20, 0.30, 0.52), (x + sx * (w * 0.5 + 0.42), yb + h + 0.02, 0.30), uv=0.5, col=tint_col(rng, 0.06), bevel=0.03, taper=0.7)
        # warm glowing opening (set slightly inside the surround)
        box(tmp, glow_mi, (w, h, 0.06), (x, yb + h * 0.5, 0.065), uv=1.0, bevel=0.0)
        if is_door:
            # wooden door leaves framing: centre mullion + top/bottom rails + ring pulls
            box(tmp, WR, (0.07, h, 0.05), (x, yb + h * 0.5, 0.10), uv=0.6)
            for yy in (0.24, 0.52, 0.82):
                box(tmp, WR, (w, 0.055, 0.05), (x, yb + h * yy, 0.10), uv=0.6)
            for sx in (-1, 1):
                cyl(tmp, IR, 0.06 if not grand else 0.09, 0.06 if not grand else 0.09, 0.05, center=(x + sx * w * 0.16, yb + h * 0.48, 0.13), rx=PI / 2, seg=8, uv=0.8)
            # lamp box above
            box(tmp, IR, (0.08, 0.30, 0.08), (x, yb + h + 0.62, 0.34), uv=0.6)
            box(tmp, LG, (0.20 if not grand else 0.26, 0.28 if not grand else 0.34, 0.20 if not grand else 0.26), (x, yb + h + 0.48, 0.40), uv=1.0, bevel=0.02)
            box(tmp, IR, (0.28 if not grand else 0.36, 0.05, 0.28 if not grand else 0.36), (x, yb + h + 0.66, 0.40), uv=0.6)
        else:
            # jali lattice: vertical + horizontal wooden bars over the glow
            for k in (-1, 1):
                box(tmp, WR, (0.05, h, 0.06), (x + k * w / 6.0, yb + h * 0.5, 0.11), uv=0.6)
                box(tmp, WR, (w, 0.05, 0.06), (x, yb + h * (0.5 + k * 0.22), 0.11), uv=0.6)
            # little sill brackets
            for sx in (-1, 1):
                box(tmp, acc_mi, (0.12, 0.24, 0.30), (x + sx * (w * 0.5 + 0.10), y_floor + 0.14, 0.25), uv=0.55, bevel=0.02, taper=0.7)
    m.add_mesh(tmp, xform=xform)


def tier_storey(m, rng, cx, cz, hx, hz, y0, H, nf, ns, nb, arch_w, arch_h, wall_mi, acc_mi, glow_mi=None, wall_t=0.85,
                pier_w=0.0, cornice_depth=0.5):
    """One palace storey: four arcaded walls + REAL interior (paved floor, inner lit haveli core with glowing doors &
    jali windows, verandah columns, wooden ceiling beams, hanging brass lanterns) + top slab. Returns top y."""
    ST, STD, PAV, WD, WR, IR, LG, WG, MOSS = (MI["temple_stone"], MI["temple_stone_dark"], MI["paving"], MI["wood"], MI["wood_red"],
                                              MI["iron"], MI["lantern_glow"], MI["window_glow"], MI["moss"])
    G_MI = glow_mi if glow_mi is not None else LG
    xf_f = G.translate(cx, y0, cz + hz)
    wall_with_arches(m, wall_mi, rng, 2 * hx, H, wall_t, n_arch=nf, arch_w=arch_w, arch_h=arch_h, base_y=0.0, xform=xf_f,
                     mi_frame=acc_mi, course_h=0.52, block_w=1.25, cornice_mi=acc_mi)
    wall_with_arches(m, wall_mi, rng, 2 * hx, H, wall_t, n_arch=nf, arch_w=arch_w, arch_h=arch_h, base_y=0.0,
                     xform=G.translate(cx, y0, cz - hz) @ G.rot_y(PI), mi_frame=acc_mi, course_h=0.52, block_w=1.25, cornice_mi=acc_mi)
    wall_with_arches(m, wall_mi, rng, 2 * hz - 2 * wall_t, H, wall_t, n_arch=ns, arch_w=arch_w, arch_h=arch_h, base_y=0.0,
                     xform=G.translate(cx + hx, y0, cz) @ G.rot_y(PI / 2), mi_frame=acc_mi, course_h=0.52, block_w=1.25, cornice_mi=acc_mi)
    wall_with_arches(m, wall_mi, rng, 2 * hz - 2 * wall_t, H, wall_t, n_arch=ns, arch_w=arch_w, arch_h=arch_h, base_y=0.0,
                     xform=G.translate(cx - hx, y0, cz) @ G.rot_y(-PI / 2), mi_frame=acc_mi, course_h=0.52, block_w=1.25, cornice_mi=acc_mi)

    # ------------------------------------------------------------ interior
    ix, iz = hx - wall_t - 0.02, hz - wall_t - 0.02
    fy = y0 + 0.17                                   # finished floor level
    # paved interior floor (stone slab covering the whole storey footprint)
    box(m, PAV, (2 * ix + 0.04, 0.36, 2 * iz + 0.04), (cx, y0 + 0.0, cz), uv=0.30, col=(0.84, 0.88, 0.92), bevel=0.03)
    # inlaid border strips along the verandah
    for s in (-1, 1):
        box(m, acc_mi, (2 * ix - 0.5, 0.035, 0.36), (cx, fy + 0.004, cz + s * (iz - 0.30)), uv=0.5, col=(0.60, 0.63, 0.66), bevel=0.0)
        box(m, acc_mi, (0.36, 0.035, 2 * iz - 0.5), (cx + s * (ix - 0.30), fy + 0.004, cz), uv=0.5, col=(0.60, 0.63, 0.66), bevel=0.0)
    # ---- inner core (inset ci from the arcade) : the lit haveli block you see through the arches
    ci = max(1.55 + 0.62, min(3.1, ix - 3.3, iz - 2.55))
    chx, chz = ix - ci, iz - ci
    core_h = H - 0.26
    box(m, STD, (2 * chx, core_h, 2 * chz), (cx, fy + core_h * 0.5, cz), uv=0.30, col=(0.70, 0.74, 0.77), bevel=0.04)
    # stone base course around the core + upper frieze
    box(m, acc_mi, (2 * chx + 0.16, 0.46, 2 * chz + 0.16), (cx, fy + 0.23, cz), uv=0.42, col=(0.74, 0.77, 0.80), bevel=0.03)
    box(m, acc_mi, (2 * chx + 0.24, 0.24, 2 * chz + 0.24), (cx, y0 + H - 0.26, cz), uv=0.42, col=(0.80, 0.83, 0.86), bevel=0.04)
    # corner pilasters
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, acc_mi, (0.42, core_h, 0.42), (cx + sx * (chx - 0.02), fy + core_h * 0.5, cz + sz * (chz - 0.02)), uv=0.45, col=tint_col(rng, 0.05), bevel=0.045)
    # lit facades on the four core faces (south / north / east / west)
    bay_facade(m, rng, G.translate(cx, 0, cz + chz), 2 * chx, nf, fy, H, grand_idx=(nf // 2 if nf % 2 == 1 else None),
               door_every=2, glow_mi=G_MI)
    bay_facade(m, rng, G.translate(cx, 0, cz - chz) @ G.rot_y(PI), 2 * chx, nf, fy, H, grand_idx=(nf // 2 if nf % 2 == 1 else None),
               door_every=2, glow_mi=G_MI)
    bay_facade(m, rng, G.translate(cx + chx, 0, cz) @ G.rot_y(PI / 2), 2 * chz, ns, fy, H, door_every=2, glow_mi=G_MI)
    bay_facade(m, rng, G.translate(cx - chx, 0, cz) @ G.rot_y(-PI / 2), 2 * chz, ns, fy, H, door_every=2, glow_mi=G_MI)
    # ---- verandah colonnade just inside the outer arcade piers
    dxc, col_r, col_h = 1.5, 0.29, H - 0.40
    ax_, az_ = ix - dxc, iz - dxc
    nx = max(2, int(round(2 * ax_ / 3.4)))
    nz = max(2, int(round(2 * az_ / 3.4)))
    for i in range(nx + 1):
        x = cx - ax_ + i * 2 * ax_ / nx
        for s in (-1, 1):
            pillar(m, ST, STD, x, cz + s * az_, col_h, r=col_r, seg=8, y0=fy, rng=rng)
    for i in range(1, nz):
        z = cz - az_ + i * 2 * az_ / nz
        for s in (-1, 1):
            pillar(m, ST, STD, cx + s * ax_, z, col_h, r=col_r, seg=8, y0=fy, rng=rng)
    # ---- ceiling beams (dark teak) under the roof slab
    nbm = max(4, int(round(2 * iz / 2.3)))
    for i in range(nbm + 1):
        z = cz - iz + 0.55 + i * (2 * iz - 1.1) / nbm
        box(m, WR, (2 * ix - 0.1, 0.20, 0.22), (cx, y0 + H - 0.12, z), uv=0.55, col=tint_col(rng, 0.08), bevel=0.03)
    # ---- hanging lanterns along the verandah (one per arch bay, both sides)
    for i in range(nf):
        x = cx - ix + (i + 0.5) * 2 * ix / nf
        for s in (-1, 1):
            hang_lamp(m, LG, IR, MI["bronze"], x, y0 + H - 1.12, cz + s * (iz - 0.78), s=rng.uniform(0.82, 1.02), chain=0.48)
    for i in range(ns):
        z = cz - iz + wall_t + 0.35 + (i + 0.5) * (2 * iz - 2 * wall_t - 0.7) / ns
        for s in (-1, 1):
            hang_lamp(m, LG, IR, MI["bronze"], cx + s * (ix - 0.78), y0 + H - 1.12, z, s=rng.uniform(0.82, 1.02), chain=0.48)
    # ---- verandah dressing: brass lamp stands + potted plants beside selected doorways, low seat benches
    for s in (-1, 1):
        for xo in ((-ix * 0.45, ix * 0.45) if s > 0 else (-ix * 0.55, ix * 0.35)):
            box(m, WR, (1.5, 0.12, 0.5), (cx + xo, fy + 0.44, cz + s * (chz + 0.42)), uv=0.55, col=tint_col(rng, 0.08), bevel=0.03)
            for sx in (-1, 1):
                box(m, WR, (0.14, 0.40, 0.46), (cx + xo + sx * 0.58, fy + 0.20, cz + s * (chz + 0.42)), uv=0.6, col=tint_col(rng, 0.08), bevel=0.02)
            box(m, MI["cloth_red" if s > 0 else "cloth_teal"], (1.42, 0.05, 0.46), (cx + xo, fy + 0.52, cz + s * (chz + 0.42)), uv=0.8, bevel=0.0)
    for i in range(nf + 2):
        sx_ = cx + (chx + 0.55) * (-1 if i % 2 == 0 else 1)
        sz_ = cz - chz + 0.9 + (i // 2) * (2 * chz - 1.8) / max(1, (nf + 2) // 2 - 0.01)
        sz_ = min(sz_, cz + chz - 0.9)
        # terracotta pot with fern/moss blob
        lathe(m, MI["temple_stone_red"], [(0.14, 0.0), (0.20, 0.10), (0.22, 0.30), (0.17, 0.42), (0.19, 0.46)], center=(sx_, fy, sz_), seg=8, uv=0.7, col=tint_col(rng, 0.08))
        blob(m, MOSS, (sx_, fy + 0.62, sz_), 0.26, seed=7 + i, squash=(1.0, 0.85, 1.0), rough=0.34, seg=8, rings=5, uv=0.7, col=(0.52, 0.72, 0.42))

    top = y0 + H + 0.30
    # top slab / terrace floor
    box(m, acc_mi, (2 * hx + 0.55, 0.30, 2 * hz + 0.55), (cx, y0 + H + 0.15, cz), uv=0.32, col=(0.88, 0.92, 0.94), bevel=0.05)
    return top


def build_jal_mahal():
    m = G.Mesh("jal_mahal"); rng = random.Random(1201)
    ST, STD, STR = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"]
    WS, WSD, PAV = MI["wet_stone"], MI["wet_stone_dark"], MI["paving"]
    BR, BG, WDR, WD, IR = MI["bronze"], MI["bronze_gold"], MI["wood_red"], MI["wood"], MI["iron"]
    LG, WG, RU = MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"]
    PHX, PHZ, PDOWN = 26.0, 28.0, 4.9

    # ============================================================ plinth (quay island)
    platform(m, 0, 0, PHX, PHZ, 0.0, PDOWN, WSD, PAV, rng, wall_t=0.9, course_h=0.66, block_w=1.65, top_slab=0.30, cool=0.06, rim_mi=WS)
    for x in (-22.5, -16.2, -9.5, 9.5, 16.2, 22.5):
        for sz in (1, -1):
            box(m, WS, (1.6, 5.7, 1.25), (x, -2.45, sz * (PHZ + 0.38)), uv=0.42, taper=0.84, col=tint_col(rng, 0.07, cool=0.05), bevel=0.05)
    for z in (-21.5, -13.5, -5.5, 2.5, 10.5, 18.5):
        for sx in (1, -1):
            box(m, WS, (1.25, 5.7, 1.6), (sx * (PHX + 0.38), -2.45, z), uv=0.42, taper=0.84, col=tint_col(rng, 0.07, cool=0.05), bevel=0.05)
    # water-level arched outlets on the south & side faces (just above the waterline)
    for ax in (-21.0, -16.0, -11.0, 11.0, 16.0, 21.0):
        arch_ring(m, WS, rng, ax, -2.05, PHZ + 0.04, 2.2, 1.05, depth=0.34, thick=0.24, n=7)
        box(m, WSD, (2.05, 2.55, 0.12), (ax, -1.28, PHZ - 0.30), uv=0.5, col=(0.13, 0.16, 0.17))
        # bronze spout ring
        lathe(m, BG, [(0.30, 0.0), (0.34, 0.06), (0.26, 0.12), (0.18, 0.10)], center=(ax, -1.92, PHZ - 0.05), seg=10, uv=0.8, xform=None)
    for sz in (-1, 1):
        for az in (-18.0, -8.0, 8.0, 18.0):
            xform = G.translate(sz * PHX, 0, az) @ G.rot_y(sz * PI / 2)
            tmp = G.Mesh("t")
            arch_ring(tmp, WS, rng, 0, -2.05, 0.04, 2.0, 0.95, depth=0.30, thick=0.22, n=7)
            box(tmp, WSD, (1.85, 2.35, 0.10), (0, -1.3, -0.30), uv=0.5, col=(0.13, 0.16, 0.17))
            m.add_mesh(tmp, xform=xform)

    # plinth balustrades
    def sk_s(t):
        return abs(t - 0.5) < 0.105 or t < 0.055 or t > 0.945

    balustrade(m, WS, rng, -PHX + 0.55, PHZ - 0.30, PHX - 0.55, PHZ - 0.30, 0.0, skip=sk_s, post_step=2.2)
    balustrade(m, WS, rng, -PHX + 0.55, -PHZ + 0.30, PHX - 0.55, -PHZ + 0.30, 0.0, skip=sk_s, post_step=2.2)
    balustrade(m, WS, rng, -PHX + 0.30, -PHZ + 1.2, -PHX + 0.30, PHZ - 1.2, 0.0, post_step=2.2)
    balustrade(m, WS, rng, PHX - 0.30, -PHZ + 1.2, PHX - 0.30, PHZ - 1.2, 0.0, post_step=2.2)

    # ============================================================ wing shrines on the plinth (east & west)
    for sx in (-1, 1):
        cxw, czw = sx * 21.2, -6.0
        # stepped jagati
        platform(m, cxw, czw, 3.3, 3.3, 0.55, 0.0, ST, PAV, rng, wall_t=0.0, top_slab=0.0, sides="", top=False) if False else None
        box(m, STD, (6.4, 0.55, 6.4), (cxw, 0.275, czw), uv=0.4, col=tint_col(rng, 0.05))
        box(m, ST, (5.6, 0.45, 5.6), (cxw, 0.775, czw), uv=0.4, col=tint_col(rng, 0.05))
        box(m, STD, (4.6, 0.40, 4.6), (cxw, 1.20, czw), uv=0.4, col=tint_col(rng, 0.05))
        yb = 1.40
        # garbhagriha
        gh = 3.0; ghw = 3.7
        for (ax, az, ry) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
            wall_with_arches(m, ST, rng, ghw, gh, 0.6, n_arch=1, arch_w=1.35, arch_h=2.25, base_y=0.0,
                             xform=G.translate(cxw + ax * ghw * 0.5, yb, czw + az * ghw * 0.5) @ G.rot_y(ry),
                             mi_frame=STD, course_h=0.45, block_w=0.95, cornice_mi=STD, top_cornice=True)
        # ---- hollow garhagriha interior: paved floor, lit altar, inner glow niche, hanging lamp (open on all four arches)
        box(m, PAV, (ghw - 1.16, 0.30, ghw - 1.16), (cxw, yb + 0.03, czw), uv=0.36, col=(0.86, 0.89, 0.92), bevel=0.03)
        ib = 1.25                                   # inner half-size (wall 0.6)
        # inner north glow niche + rune frame
        box(m, STD, (1.15, 1.75, 0.10), (cxw, yb + 1.10, czw - ib + 0.03), uv=0.45)
        box(m, WG, (0.80, 1.40, 0.05), (cxw, yb + 1.10, czw - ib + 0.10), uv=1.0)
        box(m, RU, (0.16, 1.10, 0.04), (cxw - 0.52, yb + 1.10, czw - ib + 0.10), uv=1.0)
        box(m, RU, (0.16, 1.10, 0.04), (cxw + 0.52, yb + 1.10, czw - ib + 0.10), uv=1.0)
        # lotus pedestal + glowing sanctum gem
        lathe(m, STD, [(0.42, 0.0), (0.48, 0.10), (0.30, 0.22), (0.20, 0.42), (0.34, 0.58), (0.30, 0.66)], center=(cxw, yb + 0.18, czw + 0.10), seg=12, uv=0.5)
        blob(m, LG, (cxw, yb + 1.04, czw + 0.10), 0.24, seed=13 + sx, squash=(1.0, 1.25, 1.0), rough=0.12, seg=10, rings=7, uv=1.0)
        blob(m, BG, (cxw, yb + 1.34, czw + 0.10), 0.08, seed=3, squash=(1, 1.6, 1), rough=0.1, seg=8, rings=5, uv=0.8)
        # hanging brass lamps inside + flanking diyas outside the south arch
        hang_lamp(m, LG, IR, BG, cxw, yb + 1.95, czw - 0.35, s=0.62, chain=0.42)
        for q in (-1, 1):
            box(m, STD, (0.20, 0.62, 0.20), (cxw + q * 0.95, yb + 0.31, czw + ib + 0.42), uv=0.5, bevel=0.03)
            box(m, LG, (0.20, 0.30, 0.20), (cxw + q * 0.95, yb + 0.78, czw + ib + 0.42), uv=1.0)
            lathe(m, STD, [(0.22, 0.0), (0.14, 0.08), (0.04, 0.18), (0.0, 0.24)], center=(cxw + q * 0.95, yb + 0.94, czw + ib + 0.42), seg=7, uv=0.7)
        # open teak door leaves swung outward from the south arch
        for q in (-1, 1):
            box(m, WDR, (0.50, 1.95, 0.08), (cxw + q * 0.98, yb + 0.98, czw + ghw * 0.5 + 0.42), ry=q * -0.9, uv=0.6, col=tint_col(rng, 0.08), bevel=0.03)
        box(m, STD, (1.05, 0.22, 0.14), (cxw, yb + 2.25, czw + ghw * 0.5 + 0.05), uv=0.5)
        box(m, STD, (ghw * 2 + 0.5, 0.30, ghw * 2 + 0.5), (cxw, yb + gh + 0.15, czw), uv=0.35)
        # shikhara tower
        shikhara(m, ST, STD, (cxw, yb + gh + 0.30, czw), base=4.1, height=9.8, tiers=9, mi_finial=BG, rng=rng, curve=1.32)
        # corner mini-turrets
        for (ux, uz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            box(m, STD, (0.62, 1.7, 0.62), (cxw + ux * 2.05, yb + gh + 0.85, czw + uz * 2.05), uv=0.5)
            dome(m, BR, (cxw + ux * 2.05, yb + gh + 1.70, czw + uz * 2.05), 0.42, height=0.95, seg=10, finial=True, finial_mi=BG)

    # ============================================================ plinth corner chhatris (front & back)
    for sx in (-1, 1):
        for (czc, sz) in ((23.6, 1), (-23.8, -1)):
            chhatri(m, ST, STD, BR, (sx * 21.2, 0.0, czc), size=3.1, height=4.5, rng=rng, mi_glow=WG, ribs=8, finial=True)
            # low seat wall around it
            for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                box(m, STD, (2.4 if dz == 0 else 0.34, 0.42, 0.34 if dz == 0 else 2.4),
                    (sx * 21.2 + dx * 2.15, 0.21, czc + dz * 2.15), uv=0.45, col=tint_col(rng, 0.06), bevel=0.03)

    # ============================================================ TIER 1
    T1HX, T1HZ = 19.0, 15.5
    T1CZ = -4.5                     # z from -20 to 11
    T1H = 4.85
    T1_TOP = tier_storey(m, rng, 0.0, T1CZ, T1HX, T1HZ, 0.0, T1H, 7, 5, 7, 3.0, 3.65, ST, STD, glow_mi=WG, wall_t=0.95)
    # front verandah columns + deep eave slab + brackets
    for xc in (-17.0, -12.3, -7.6, -2.95, 2.95, 7.6, 12.3, 17.0):
        pillar(m, ST, STD, xc, T1CZ + T1HZ + 1.9, 4.8, r=0.37, seg=10, y0=0.0, rng=rng)
    box(m, STD, (2 * T1HX + 1.4, 0.30, 3.1), (0, 4.82, T1CZ + T1HZ + 1.25), uv=0.36, col=(0.9, 0.93, 0.95), bevel=0.05)
    # chhajja drip lip + brackets
    box(m, ST, (2 * T1HX + 1.8, 0.16, 0.22), (0, 4.70, T1CZ + T1HZ + 2.80), uv=0.5, bevel=0.05)
    for xc in (-17.8, -15.0, -10.6, -5.2, 0.0, 5.2, 10.6, 15.0, 17.8):
        box(m, STD, (0.22, 0.46, 0.95), (xc, 4.48, T1CZ + T1HZ + 2.25), uv=0.55, col=tint_col(rng, 0.05), bevel=0.04)
    # central portico projecting further south with torana arch and small bangla dome
    PZ = T1CZ + T1HZ + 3.5              # 14.5
    for xc in (-4.6, 4.6):
        for zc in (PZ - 1.2, PZ):
            pillar(m, ST, STD, xc, zc, 4.8, r=0.40, seg=10, y0=0.0, rng=rng)
    box(m, STD, (10.8, 0.34, 3.0), (0, 4.86, PZ - 0.3), uv=0.36, col=(0.9, 0.93, 0.95), bevel=0.05)
    box(m, ST, (11.4, 0.18, 0.26), (0, 4.70, PZ + 1.12), uv=0.5, bevel=0.05)
    # torana arch between the portico columns (span along X at z=PZ)
    arch_ring(m, ST, rng, 0.0, 3.35, PZ + 0.05, 8.6, 2.15, depth=0.55, thick=0.42, n=13, pointed=0.55)
    # pediment: stepped merlons + bangla barrel roof on portico
    lathe(m, BR, [(0.0, 0.0), (1.25, 0.06), (1.75, 0.30), (1.55, 0.62), (0.95, 0.86), (0.30, 0.98), (0.0, 1.0)], center=(0, 5.05, PZ - 0.3), seg=18, uv=0.5, sx=1.9, sz=0.62)
    # gold finials on the portico corners
    for xc in (-5.1, 5.1):
        lathe(m, BG, [(0.14, 0.0), (0.22, 0.16), (0.10, 0.36), (0.0, 0.62)], center=(xc, 5.05, PZ + 0.95), seg=8, uv=0.8)
    # glowing lamp niches flanking the door (sconces)
    for xc in (-1.9, 1.9):
        box(m, LG, (0.30, 0.5, 0.3), (xc, 2.75, T1CZ + T1HZ + 0.28), uv=1.0)
        box(m, STD, (0.44, 0.10, 0.40), (xc, 3.06, T1CZ + T1HZ + 0.28), uv=0.6)

    # ============================================================ TIER 2
    T2HX, T2HZ = 14.6, 10.0
    T2CZ = -5.0                     # z from -15 to 5
    T2_TOP = tier_storey(m, rng, 0.0, T2CZ, T2HX, T2HZ, T1_TOP, 4.55, 5, 3, 5, 2.55, 3.35, ST, STD, glow_mi=WG)
    # rear portico / jharokha bay on the south front (tier 2)
    for xc in (-9.6, -3.3, 3.3, 9.6):
        jharokha(m, ST, STD, (xc, T1_TOP + 0.95, T2CZ + T2HZ + 0.02), w=1.95, h=2.35, depth=0.90, rng=rng, mi_glow=WG, mi_dome=BR)
    for sz in (-1, 1):
        for zc in (T2CZ - 5.4, T2CZ, T2CZ + 5.4):
            tmp = G.Mesh("j")
            jharokha(tmp, ST, STD, (0, 0, 0), w=1.85, h=2.25, depth=0.85, rng=rng, mi_glow=WG if (zc + T2CZ) % 2 == 0 else None, mi_dome=BR)
            m.add_mesh(tmp, xform=G.translate(sz * (T2HX + 0.02), T1_TOP + 0.95, zc) @ G.rot_y(sz * PI / 2))
    for xc in (-8.0, 0.0, 8.0):
        tmp = G.Mesh("j")
        jharokha(tmp, ST, STD, (0, 0, 0), w=2.0, h=2.4, depth=0.88, rng=rng, mi_glow=WG, mi_dome=BR)
        m.add_mesh(tmp, xform=G.translate(xc, T1_TOP + 0.95, T2CZ - T2HZ - 0.02) @ G.rot_y(PI))
    # chhatris on the tier-1 terrace at the four corners around tier 2
    for sx in (-1, 1):
        for (czc, sz) in ((-17.4, -1), (7.4, 1)):
            chhatri(m, ST, STD, BR, (sx * 16.75, T1_TOP, czc), size=2.9, height=4.25, rng=rng, mi_glow=WG, ribs=8)

    # ============================================================ TIER 3
    T3HX, T3HZ = 9.6, 5.6
    T3CZ = -5.5                     # z from -11.1 to 0.1
    T3_TOP = tier_storey(m, rng, 0.0, T3CZ, T3HX, T3HZ, T2_TOP, 3.75, 3, 2, 3, 2.25, 2.85, ST, STD, glow_mi=WG)
    for xc in (-6.2, 0.0, 6.2):
        jharokha(m, ST, STD, (xc, T2_TOP + 0.78, T3CZ + T3HZ + 0.02), w=1.75, h=2.1, depth=0.82, rng=rng, mi_glow=WG, mi_dome=BR)
    for sx in (-1, 1):
        tmp = G.Mesh("j")
        jharokha(tmp, ST, STD, (0, 0, 0), w=1.7, h=2.05, depth=0.8, rng=rng, mi_glow=None, mi_dome=BR)
        m.add_mesh(tmp, xform=G.translate(sx * (T3HX + 0.02), T2_TOP + 0.78, T3CZ) @ G.rot_y(sx * PI / 2))
    for xc in (-7.4, 0.0, 7.4):
        chhatri(m, ST, STD, BR, (xc, T2_TOP, T3CZ - 7.9 if xc != 0 else T3CZ - 7.9), size=2.35, height=3.75, rng=rng, mi_glow=LG if xc == 0 else None, ribs=8)
    for sx in (-1, 1):
        for czc in (T3CZ + 1.4, T3CZ - 1.4):
            pass
    # corner chhatris on tier-2 terrace flanking tier 3 front
    for sx in (-1, 1):
        for (czc, sz) in ((-12.2, -1), (1.9, 1)):
            chhatri(m, ST, STD, BR, (sx * 12.15, T2_TOP, czc), size=2.3, height=3.6, rng=rng, mi_glow=WG, ribs=8)

    # ============================================================ TIER 4 — open pillared pavilion + grand dome
    T4HX, T4HZ = 6.9, 3.7
    T4CZ = -5.6
    y4 = T3_TOP
    box(m, STD, (2 * T4HX + 0.5, 0.30, 2 * T4HZ + 0.5), (0, y4 + 0.15, T4CZ), uv=0.36, col=(0.9, 0.93, 0.95), bevel=0.05)
    y4b = y4 + 0.30
    col_xs = [-6.3, -3.15, 0.0, 3.15, 6.3]
    for xc in col_xs:
        for zc in (T4CZ - 3.1, T4CZ + 3.1):
            pillar(m, ST, STD, xc, zc, 3.45, r=0.33, seg=10, y0=y4b, rng=rng)
    for zc in (T4CZ - 1.05, T4CZ + 1.05):
        for xc in (-6.3, 6.3):
            pillar(m, ST, STD, xc, zc, 3.45, r=0.33, seg=10, y0=y4b, rng=rng)
    # inner shrine cell (hollow garbhagriha chamber glowing through the open pavilion)
    SC = 4.4; sh2 = SC * 0.5; SCH = 3.0
    box(m, PAV, (SC - 0.5, 0.16, SC - 0.5), (0, y4b + 0.09, T4CZ), uv=0.34, col=(0.86, 0.90, 0.93), bevel=0.03)
    for (ax, az, ry_) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
        wall_with_arches(m, ST, rng, SC, SCH, 0.36, n_arch=1, arch_w=1.25, arch_h=2.25, base_y=0.14,
                         xform=G.translate(ax * sh2, y4b, T4CZ + az * sh2) @ G.rot_y(ry_), mi_frame=STD, course_h=0.46, block_w=0.95,
                         cornice_mi=STD, top_cornice=True, depth_arch=0.4)
    box(m, STD, (SC + 0.3, 0.26, SC + 0.3), (0, y4b + 0.14 + SCH + 0.13, T4CZ), uv=0.4, col=(0.84, 0.88, 0.90), bevel=0.04)
    # inner lit back panel, altar, orb and hanging lamps
    box(m, STD, (2.1, 2.0, 0.10), (0, y4b + 1.30, T4CZ - sh2 + 0.24), uv=0.45)
    box(m, WG, (1.4, 1.55, 0.05), (0, y4b + 1.30, T4CZ - sh2 + 0.30), uv=1.0)
    box(m, RU, (0.22, 1.2, 0.05), (0, y4b + 1.30, T4CZ - sh2 + 0.34), uv=1.0)
    lathe(m, STD, [(0.62, 0.0), (0.70, 0.14), (0.44, 0.30), (0.30, 0.56), (0.48, 0.78), (0.42, 0.90)], center=(0, y4b + 0.24, T4CZ + 0.10), seg=14, uv=0.5)
    blob(m, RU, (0, y4b + 1.52, T4CZ + 0.10), 0.36, seed=41, squash=(1.0, 1.2, 1.0), rough=0.10, seg=12, rings=8, uv=1.0)
    for lx_ in (-1.25, 1.25):
        hang_lamp(m, LG, IR, BG, lx_, y4b + 1.95, T4CZ + 0.5, s=0.7, chain=0.6)
    y_ent = y4b + 3.40
    # entablature + cornice + parapet
    box(m, STD, (2 * T4HX + 1.3, 0.42, 2 * T4HZ + 1.3), (0, y_ent + 0.21, T4CZ), uv=0.4, col=(0.9, 0.93, 0.95), bevel=0.05)
    box(m, ST, (2 * T4HX + 1.9, 0.22, 2 * T4HZ + 1.9), (0, y_ent + 0.52, T4CZ), uv=0.45, col=tint_col(rng, 0.05), bevel=0.05)
    y_roof = y_ent + 0.63
    for (x0, z0, x1, z1) in ((-T4HX - 0.55, T4CZ + T4HZ + 0.55, T4HX + 0.55, T4CZ + T4HZ + 0.55),
                             (-T4HX - 0.55, T4CZ - T4HZ - 0.55, T4HX + 0.55, T4CZ - T4HZ - 0.55),
                             (-T4HX - 0.55, T4CZ - T4HZ, -T4HX - 0.55, T4CZ + T4HZ),
                             (T4HX + 0.55, T4CZ - T4HZ, T4HX + 0.55, T4CZ + T4HZ)):
        balustrade(m, ST, rng, x0, z0, x1, z1, y_roof, h=0.56, thick=0.26, post_step=2.2)
    # corner kiosks on the pavilion roof
    for sx in (-1, 1):
        for sz in (-1, 1):
            kx = sx * (T4HX + 0.15); kz = T4CZ + sz * (T4HZ + 0.15)
            for (ux, uz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                cyl(m, ST, 0.10, 0.085, 1.55, center=(kx + ux * 0.52, y_roof, kz + uz * 0.52), seg=6, uv=0.6)
            box(m, STD, (1.45, 0.14, 1.45), (kx, y_roof + 1.62, kz), uv=0.5)
            dome(m, BR, (kx, y_roof + 1.70, kz), 0.62, height=1.2, seg=12, finial=True, finial_mi=BG)
    # grand lotus dome on a tall drum
    DC = (0.0, y_roof, T4CZ)
    cyl(m, STD, 6.85, 6.55, 0.85, center=(DC[0], DC[1], DC[2]), seg=28, uv=0.35)
    # drum band of blind arches
    for i in range(16):
        a = 2 * PI * i / 16
        px = DC[0] + math.cos(a) * 6.70; pz = DC[2] + math.sin(a) * 6.70
        ry = -a + PI / 2
        tmp = G.Mesh("band")
        box(tmp, ST, (0.95, 0.62, 0.16), (0, 0, 0), uv=0.6)
        m.add_mesh(tmp, xform=G.translate(px, DC[1] + 0.42, pz) @ G.rot_y(ry))
    cyl(m, ST, 6.95, 6.85, 0.24, center=(DC[0], DC[1] + 0.85, DC[2]), seg=28, uv=0.4)
    y_dome = DC[1] + 1.09
    dome(m, BR, (DC[0], y_dome, DC[2]), 6.35, height=9.5, seg=32, ribs=16, rib_mi=BG, finial=True, finial_mi=BG)
    # bronze makara spouts around the dome base
    for i in range(8):
        a = 2 * PI * i / 8 + PI / 8
        px = DC[0] + math.cos(a) * 6.75; pz = DC[2] + math.sin(a) * 6.75
        ry = -a + PI / 2
        tmp = G.Mesh("mk")
        blob(tmp, BR, (0, 0.0, 0.30), 0.34, seed=5 + i, squash=(0.8, 0.8, 1.5), rough=0.12, seg=10, rings=6, uv=0.8)
        tube(tmp, BR, [(0, 0.02, 0.45), (0, 0.14, 0.85), (0, 0.26, 1.15)], [0.16, 0.12, 0.07], seg=7, uv=0.6)
        m.add_mesh(tmp, xform=G.translate(px, y_dome + 0.20, pz) @ G.rot_y(ry))
    # small ornate chhatris flanking the dome on tier 3 roof (front & back)
    for (xc, zc) in ((-7.8, T3CZ + 2.2), (7.8, T3CZ + 2.2), (-7.8, T3CZ - 2.2), (7.8, T3CZ - 2.2)):
        chhatri(m, ST, STD, BR, (xc, T3_TOP + 0.0, zc), size=1.9, height=3.2, rng=rng, ribs=6, mi_glow=None)
    # flag poles on dome drum corners
    for sx in (-1, 1):
        for sz in (-1, 1):
            px = sx * 6.7; pz = T4CZ + sz * 4.6
            cyl(m, BG, 0.055, 0.035, 4.2, center=(px, y_roof + 0.2, pz), seg=6, uv=0.8)
            box(m, MI["cloth_ochre"], (0.06, 1.15, 1.7), (px, y_roof + 3.85, pz + sz * 0.86), uv=0.8, bevel=0.0)
    # sconces on tier 2 & 3 corners (warm points)
    for sx in (-1, 1):
        box(m, LG, (0.34, 0.55, 0.34), (sx * 11.0, T1_TOP + 2.6, T2CZ + T2HZ + 0.55), uv=1.0)
        box(m, LG, (0.30, 0.50, 0.30), (sx * 7.4, T2_TOP + 2.1, T3CZ + T3HZ + 0.55), uv=1.0)
    save("jal_mahal", m, MATS)
    return m


def build_ghats():
    m = G.Mesh("ghats"); rng = random.Random(1211)
    ST, STD, WS, WSD, PAV, LG, WG, BR, BD = MI["temple_stone"], MI["temple_stone_dark"], MI["wet_stone"], MI["wet_stone_dark"], MI["paving"], MI["lantern_glow"], MI["window_glow"], MI["bronze"], MI["bronze_gold"]
    # main flight: 14 steps down from y=2.4 (local z=0) to y=0.30 (z=7.0)
    stair_flight(m, ST, WS, rng, 23.0, 14, 0.15, 0.50, top_y=2.40, z0=0.0, x=0.0, cheek=True, cheek_h=0.48, cheek_w=0.62,
                 block_w=1.9, tread_mi=PAV, riser_mi=WS, cheek_mi=WS)
    # landing (y=0.30) z 7.0 .. 30.0 (reaches the causeway abutment at world z=50)
    platform(m, 0.0, 18.5, 12.1, 11.5, 0.30, 3.7, WSD, PAV, rng, wall_t=0.85, course_h=0.6, block_w=1.7, top_slab=0.26, cool=0.06, rim_mi=WS)
    # last two steps into the water at the south edge (z 30..30.9)
    stair_flight(m, ST, WS, rng, 23.0, 2, 0.15, 0.45, top_y=0.30, z0=30.0, x=0.0, cheek=False, block_w=1.9, tread_mi=PAV, riser_mi=WS)
    # balustrades along the landing east & west edges
    for sx in (-1, 1):
        balustrade(m, WS, rng, sx * 12.0, 7.4, sx * 12.0, 29.6, 0.30, h=0.88, post_step=2.3)
        # landing lamp posts midway along the causeway approach
        for lz in (18.5, 27.0):
            box(m, WS, (0.85, 1.3, 0.85), (sx * 11.2, 0.30 + 0.45, lz), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
            box(m, ST, (1.0, 0.16, 1.0), (sx * 11.2, 0.30 + 1.18, lz), uv=0.45, bevel=0.04)
            lantern(m, WS, LG, STD, (sx * 11.2, 0.30 + 1.26, lz), h=1.6, rng=rng, style="stone")
    # newel posts at the top of the stair cheek walls with lamps
    for sx in (-1, 1):
        box(m, WS, (0.95, 1.55, 0.95), (sx * 12.42, 2.40 + 0.55, 0.2), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
        box(m, ST, (1.1, 0.18, 1.1), (sx * 12.42, 2.40 + 1.40, 0.2), uv=0.45, bevel=0.04)
        lantern(m, WS, LG, STD, (sx * 12.42, 2.40 + 1.49, 0.2), h=1.7, rng=rng, style="stone")
        # lamp at the foot of the stairs
        box(m, WS, (0.85, 1.3, 0.85), (sx * 12.42, 0.30 + 0.45, 6.6), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
        box(m, ST, (1.0, 0.16, 1.0), (sx * 12.42, 0.30 + 1.18, 6.6), uv=0.45, bevel=0.04)
        lantern(m, WS, LG, STD, (sx * 12.42, 0.30 + 1.26, 6.6), h=1.6, rng=rng, style="stone")
    # two chhatri pavilions on the landing (flanking the processional way)
    for sx in (-1, 1):
        chhatri(m, ST, STD, BR, (sx * 8.9, 0.30, 12.3), size=2.9, height=4.35, rng=rng, mi_glow=LG, ribs=8)
    # row of small votive lamp niches (diya ledges) along the stair cheek walls
    for sx in (-1, 1):
        for i in range(4, 14, 2):
            zz = i * 0.50; yy = 2.40 - (i + 1) * 0.15 + 0.48 + 0.15
            box(m, LG, (0.22, 0.24, 0.30), (sx * 12.45, yy + 0.15, zz), uv=1.0)
            box(m, STD, (0.34, 0.08, 0.40), (sx * 12.45, yy + 0.0, zz), uv=0.6)
    # iron mooring rings and bollards along the landing front
    for sx in (-1, 1):
        for xx in (4.5, 8.5):
            for zz_ in (29.55,):
                cyl(m, MI["iron"], 0.17, 0.14, 0.55, center=(sx * xx, 0.30, zz_), seg=8, uv=0.7)
                lathe(m, MI["iron"], [(0.20, 0.0), (0.24, 0.07), (0.16, 0.14), (0.0, 0.16)], center=(sx * xx, 0.84, zz_), seg=8, uv=0.7)
    save("ghats", m, MATS)
    return m


def build_sanctum():
    m = G.Mesh("sanctum"); rng = random.Random(1221)
    ST, STD, STR, WS, WSD, PAV, BR, BG, LG, WG, RU, ORB = (MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["wet_stone_dark"],
                                                          MI["paving"], MI["bronze"], MI["bronze_gold"], MI["lantern_glow"], MI["window_glow"], MI["rune_cyan"], MI["orb_glow"])
    R = 19.0
    # circular quay drum from y=-5.2 to 0
    cyl(m, WSD, R + 0.5, R + 0.25, 5.2, center=(0, -5.2, 0), seg=44, uv=0.16, col=(0.88, 0.92, 0.94))
    cyl(m, PAV, R + 0.28, R + 0.28, 0.30, center=(0, -0.30, 0), seg=44, uv=0.14, col=(0.90, 0.94, 0.96))
    ring_of_blocks(m, WS, rng, 0, 0, R + 0.10, 0.0, w=1.9, h=0.30, d=0.70, n=34)
    # radial paving seams (thin dark strips) to read the circular plaza
    for i in range(16):
        a = 2 * PI * i / 16
        box(m, STD, (1.6, 0.035, 0.10), (math.cos(a) * 15.6, 0.02, math.sin(a) * 15.6), ry=-a, uv=0.6, col=(0.42, 0.46, 0.47), bevel=0.0)
    # stepped rings rising to the lotus dais
    for (r, y0, h) in ((15.2, 0.0, 0.24), (12.2, 0.0, 0.48), (9.2, 0.0, 0.74), (6.2, 0.0, 1.00)):
        cyl(m, ST if r > 10 else STD, r, r - 0.12, h + 0.4, center=(0, y0 - 0.4, 0), seg=40, uv=0.22, col=tint_col(rng, 0.04, cool=0.02))
        # trim ring
        cyl(m, STD, r + 0.10, r + 0.10, 0.10, center=(0, y0 + h - 0.08, 0), seg=40, uv=0.4)
    # central dais
    cyl(m, STD, 4.3, 4.15, 1.50, center=(0, -0.40, 0), seg=28, uv=0.3, col=tint_col(rng, 0.04, cool=0.02))
    cyl(m, ST, 4.5, 4.4, 0.20, center=(0, 1.02, 0), seg=28, uv=0.35)
    # glowing rune ring on the dais top
    for i in range(24):
        a = 2 * PI * i / 24
        box(m, RU, (0.52, 0.035, 0.16), (math.cos(a) * 3.35, 1.13, math.sin(a) * 3.35), ry=-a, uv=1.0, bevel=0.0)
    # lotus pedestal (bronze stem with seed pod)
    lathe(m, BR, [(1.15, 0.0), (1.25, 0.16), (0.72, 0.36), (0.52, 0.90), (0.80, 1.30), (1.05, 1.62), (0.98, 1.86), (0.62, 2.0)], center=(0, 1.12, 0), seg=20, uv=0.5)
    # giant lotus — three rings of cupped petals
    yb = 2.30
    for i in range(12):
        ry = 2 * PI * i / 12 + 0.13
        b = (math.sin(ry) * 0.0, yb, 0.0)
        petal(m, MI["lotus_petal_outer"], (0.0, yb, 0.0), ry, 0.30, 6.7, 2.75, curve_up=0.42, cup=0.34, ns=9, nc=4)
    for i in range(10):
        ry = 2 * PI * i / 10 + 0.32
        petal(m, MI["lotus_petal_outer"], (0.0, yb + 0.10, 0.0), ry, 0.72, 6.2, 2.6, curve_up=0.55, cup=0.38, ns=9, nc=4)
    for i in range(8):
        ry = 2 * PI * i / 8 + 0.55
        petal(m, MI["lotus_petal"], (0.0, yb + 0.20, 0.0), ry, 1.08, 5.5, 2.45, curve_up=0.62, cup=0.42, ns=8, nc=4)
    for i in range(6):
        ry = 2 * PI * i / 6 + 0.9
        petal(m, MI["lotus_petal"], (0.0, yb + 0.30, 0.0), ry, 1.38, 4.5, 2.15, curve_up=0.55, cup=0.44, ns=8, nc=4)
    # stamens
    for i in range(20):
        a = 2 * PI * i / 20
        tube(m, MI["orb_glow"], [(0.55 * math.cos(a), yb + 0.4, 0.55 * math.sin(a)), (0.95 * math.cos(a), yb + 3.55, 0.95 * math.sin(a))], [0.045, 0.03], seg=5, uv=0.8)
    # floating Jal-Astra orb + its stone cradle ring
    orb_sphere(m, ORB, (0.0, 6.9, 0.0), 0.95, seg=22, rings=16)
    for i in range(3):
        a = i * PI / 3
        pts = [(math.cos(a) * 1.55, 6.9 + 0.34 * math.sin(2 * t * PI), math.sin(a) * 1.55) for t in np.linspace(0, 1, 25)]
        pts = [(p[0], 6.9 + 0.34 * math.sin(2 * t * PI) * 0, p[2]) for t, p in enumerate(pts)]
    # rune monoliths ring
    for i in range(8):
        a = 2 * PI * i / 8 + PI / 16
        rr = 14.1
        px = math.cos(a) * rr; pz = math.sin(a) * rr
        ry = -a - PI / 2 + PI                     # face centre
        tmp = G.Mesh("mon")
        box(tmp, WS, (1.25, 0.42, 0.95), (0, 0.21, 0), uv=0.45, col=tint_col(rng, 0.06, cool=0.04), bevel=0.05)
        box(tmp, STD, (0.96, 2.7, 0.52), (0, 0.42 + 1.35, 0), uv=0.42, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05, taper=0.94)
        # pointed cap
        box(tmp, ST, (0.80, 0.42, 0.46), (0, 0.42 + 2.70 + 0.21, 0), uv=0.5, bevel=0.06, taper=0.62)
        # glowing rune strip on the outward face (+Z local)
        box(tmp, RU, (0.30, 1.85, 0.05), (0, 0.42 + 1.42, 0.28), uv=1.0, bevel=0.0)
        for k in range(4):
            box(tmp, RU, (0.62, 0.07, 0.04), (0, 0.42 + 0.72 + k * 0.46, 0.285), uv=1.0, bevel=0.0)
        # brass finial
        lathe(tmp, BG, [(0.12, 0.0), (0.19, 0.10), (0.08, 0.28), (0.0, 0.48)], center=(0, 1.90 + 2.70 + 0.25, 0), seg=8, uv=0.8)
        m.add_mesh(tmp, xform=G.translate(px, 0.0, pz) @ G.rot_y(ry))
    # four chhatris at diagonals
    for i in range(4):
        a = PI / 4 + i * PI / 2
        px = math.cos(a) * 16.3; pz = math.sin(a) * 16.3
        chhatri(m, ST, STD, BR, (px, 0.0, pz), size=2.9, height=4.4, rng=rng, mi_glow=LG, ribs=8)
    # lamp posts around rim (cardinal + intermediate)
    for i in range(8):
        a = PI / 8 + i * PI / 4
        if abs(math.cos(a)) < 0.25 or abs(math.sin(a)) < 0.25:
            continue
        lantern(m, WS, LG, STD, (math.cos(a) * 17.5, 0.0, math.sin(a) * 17.5), h=2.3, rng=rng, style="stone")
    # balustrade arcs between chhatris along rim (skip south / north entrances)
    for i in range(8):
        a0 = PI / 8 + i * PI / 4 + 0.14; a1 = PI / 8 + (i + 1) * PI / 4 - 0.14
        if i in (2, 5):
            continue
        x0, z0 = math.cos(a0) * 18.2, math.sin(a0) * 18.2
        x1, z1 = math.cos(a1) * 18.2, math.sin(a1) * 18.2
        balustrade(m, WS, rng, x0, z0, x1, z1, 0.0, h=0.85, post_step=2.0)
    save("sanctum", m, MATS)
    return m


if __name__ == "__main__":
    which = sys.argv[1:] or ["jal_mahal", "ghats", "sanctum"]
    for n in which:
        {"jal_mahal": build_jal_mahal, "ghats": build_ghats, "sanctum": build_sanctum}[n]()
