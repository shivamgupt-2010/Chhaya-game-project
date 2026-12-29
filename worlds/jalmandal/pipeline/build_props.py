#!/usr/bin/env python3
"""JALMANDAL props: waterwheel, village houses, watchtower, shrine, boats, pots, statues, lanterns, braziers."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import glb as G
import propkit as K
from propkit import (box, cyl, tube, quad, lathe, blob, card, cell_uv, save, catmull, root, tint_col, ashlar,
                     arch_ring, cornice, merlons, niche, pillar, dome, chhatri, shikhara, jharokha,
                     wall_with_arches, stair_flight, lantern, waterwheel, xf, MI, std_materials)
import jhelpers as JH
from jhelpers import balustrade, platform
from build_town import awning, boat_hull, stilt_stall, strung_lights
from build_palace import hang_lamp
from build_landmarks import brazier_stand
import world_def as W
PI = math.pi
MATS = std_materials()


# ------------------------------------------------------------------ roof helpers
def gable_roof(m, rng, cx, cz, w, d, y, rise, ry=0.0, tile=None, wood=None, overhang=0.65, ridge_finial=True):
    """Pitched tiled roof, ridge along local X, eaves at height y, width w (X) x depth d (Z)."""
    tile = tile if tile is not None else MI["roof_tile"]
    wood = wood if wood is not None else MI["wood_red"]
    tmp = G.Mesh("roof")
    hd = d * 0.5
    a = math.atan2(rise, hd)
    sl = math.hypot(hd, rise) + overhang
    for sz in (-1, 1):
        box(tmp, tile, (w + overhang * 1.6, 0.20, sl), (0, y + rise - (rise + overhang * math.sin(a)) * 0.5, sz * (hd + overhang * math.cos(a)) * 0.5),
            rx=sz * a, uv=0.62, col=tint_col(rng, 0.05), bevel=0.04)
        # wooden fascia board along the eave
        ez = sz * (hd + overhang * math.cos(a)); ey = y - overhang * math.sin(a) + 0.02
        box(tmp, wood, (w + overhang * 1.7, 0.18, 0.14), (0, ey, ez), uv=0.6, col=tint_col(rng, 0.08), bevel=0.03)
        # visible rafter ends under the eave
        nr = max(3, int((w + overhang) / 0.7))
        for k in range(nr):
            rx_ = -(w + overhang * 1.3) * 0.5 + (k + 0.5) * (w + overhang * 1.3) / nr
            box(tmp, wood, (0.12, 0.14, 0.75), (rx_, ey - 0.15, ez - sz * 0.32), rx=sz * a * 0.7, uv=0.6, col=tint_col(rng, 0.08))
    # ridge beam + ridge tiles
    box(tmp, tile, (w + overhang * 1.7, 0.26, 0.42), (0, y + rise + 0.08, 0), uv=0.65, col=tint_col(rng, 0.05), bevel=0.05)
    box(tmp, wood, (w + overhang * 1.5, 0.16, 0.16), (0, y + rise - 0.08, 0), uv=0.6, col=tint_col(rng, 0.08), bevel=0.03)
    if ridge_finial:
        for sx in (-1, 1):
            lathe(tmp, wood, [(0.08, 0.0), (0.16, 0.22), (0.10, 0.46), (0.0, 0.72)], center=(sx * (w * 0.5 + overhang * 0.8), y + rise + 0.1, 0), seg=7, uv=0.7)
    m.add_mesh(tmp, xform=G.translate(cx, 0.0, cz) @ G.rot_y(ry))


def window(m, rng, x, y, z, ry=0.0, w=0.85, h=1.25, glow=True, shutters=True, arched=False, grille=True, mi_frame=None):
    """Window on a wall face at (x,y,z) bottom-centre; faces +Z rotated by ry."""
    FR = mi_frame if mi_frame is not None else MI["wood_red"]
    tmp = G.Mesh("win")
    # frame
    for sx in (-1, 1):
        box(tmp, FR, (0.14, h + 0.3, 0.16), (sx * (w * 0.5 + 0.05), h * 0.5, 0.05), uv=0.6, col=tint_col(rng, 0.08), bevel=0.025)
    box(tmp, FR, (w + 0.5, 0.16, 0.20), (0, h + 0.10, 0.06), uv=0.6, col=tint_col(rng, 0.08), bevel=0.03)
    box(tmp, MI["wet_stone"], (w + 0.56, 0.12, 0.30), (0, -0.10, 0.10), uv=0.55, col=tint_col(rng, 0.06), bevel=0.03)
    # glass (glowing or dark)
    if glow:
        box(tmp, MI["window_glow"], (w, h, 0.05), (0, h * 0.5, -0.02), uv=1.0, bevel=0.0)
    else:
        box(tmp, MI["water_dark"], (w, h, 0.05), (0, h * 0.5, -0.02), uv=0.6, bevel=0.0, col=(0.16, 0.2, 0.22))
    if grille:
        box(tmp, FR, (0.06, h, 0.07), (0, h * 0.5, 0.04), uv=0.6)
        box(tmp, FR, (w, 0.06, 0.07), (0, h * 0.52, 0.04), uv=0.6)
    if arched:
        for k in range(2):
            box(tmp, FR, (w * (0.8 - k * 0.34), 0.14, 0.18), (0, h + 0.26 + k * 0.15, 0.05), uv=0.6, col=tint_col(rng, 0.07), bevel=0.03)
    if shutters:
        for sx in (-1, 1):
            box(tmp, FR if rng.random() < 0.5 else MI["cloth_teal"], (w * 0.46, h + 0.06, 0.07), (sx * (w * 0.5 + 0.30), h * 0.5, 0.10), ry=sx * 0.5, uv=0.6, col=tint_col(rng, 0.1), bevel=0.02)
    m.add_mesh(tmp, xform=G.translate(x, y, z) @ G.rot_y(ry))


def timber_frame(m, rng, cx, cz, hw, hd, ys, beams_v=True, ry=0.0, mi=None, th=0.2):
    """Horizontal timber bands around a rectangular house footprint at heights ys (local), plus vertical posts."""
    WR = mi if mi is not None else MI["wood_red"]
    tmp = G.Mesh("tf")
    for yy in ys:
        for sz in (-1, 1):
            box(tmp, WR, (hw * 2 + 0.26, th, th + 0.04), (0, yy, sz * (hd + 0.02)), uv=0.6, col=tint_col(rng, 0.1), bevel=0.035)
        for sx in (-1, 1):
            box(tmp, WR, (th + 0.04, th, hd * 2), (sx * (hw + 0.02), yy, 0), uv=0.6, col=tint_col(rng, 0.1), bevel=0.035)
    if beams_v:
        for sx in (-1, 1):
            for sz in (-1, 1):
                box(tmp, WR, (th + 0.06, (ys[-1] - ys[0]) + 0.3, th + 0.06), (sx * (hw - 0.03), (ys[0] + ys[-1]) * 0.5, sz * (hd - 0.03)), uv=0.6, col=tint_col(rng, 0.1), bevel=0.035)
        for sz in (-1, 1):
            for t in (-0.34, 0.34):
                box(tmp, WR, (th, (ys[-1] - ys[0]) + 0.3, th + 0.03), (t * hw * 2, (ys[0] + ys[-1]) * 0.5, sz * (hd + 0.04)), uv=0.6, col=tint_col(rng, 0.1), bevel=0.035)
        for sx in (-1, 1):
            for t in (-0.34, 0.34):
                box(tmp, WR, (th + 0.03, (ys[-1] - ys[0]) + 0.3, th), (sx * (hw + 0.04), (ys[0] + ys[-1]) * 0.5, t * hd * 2), uv=0.6, col=tint_col(rng, 0.1), bevel=0.035)
    m.add_mesh(tmp, xform=G.translate(cx, 0.0, cz) @ G.rot_y(ry))


def door(m, rng, x, z, ry=0.0, w=1.15, h=2.15, glow=False, mi_frame=None, mi_wood=None, ajar=False):
    FR = mi_frame if mi_frame is not None else MI["wet_stone"]
    WD = mi_wood if mi_wood is not None else MI["wood_red"]
    tmp = G.Mesh("door")
    for sx in (-1, 1):
        box(tmp, FR, (0.26, h + 0.25, 0.32), (sx * (w * 0.5 + 0.12), (h + 0.25) * 0.5, 0.06), uv=0.55, col=tint_col(rng, 0.07), bevel=0.04)
    box(tmp, FR, (w + 0.8, 0.30, 0.46), (0, h + 0.26, 0.10), uv=0.5, col=tint_col(rng, 0.07), bevel=0.05)
    # threshold slab
    box(tmp, MI["paving"], (w + 0.34, 0.12, 0.52), (0, 0.0, 0.10), uv=0.5, col=tint_col(rng, 0.05), bevel=0.03)
    if ajar:
        # one leaf swung outward (hinged on the right jamb), a second leaf folded flat against the wall
        hx_ = w * 0.5 + 0.02
        box(tmp, WD, (w * 0.50, h - 0.04, 0.09), (-w * 0.25, (h - 0.04) * 0.5 + 0.06, 0.0), uv=0.6, col=tint_col(rng, 0.1), bevel=0.025,
            xform=G.translate(hx_, 0.0, 0.10) @ G.rot_y(-1.12))
        for yy_ in (0.42, 1.12, 1.82):
            box(tmp, MI["iron"], (w * 0.44, 0.055, 0.035), (-w * 0.25, yy_, 0.065), uv=0.7, xform=G.translate(hx_, 0.0, 0.10) @ G.rot_y(-1.12))
        box(tmp, MI["iron"], (0.06, 0.20, 0.06), (-w * 0.40, 1.05, 0.085), uv=0.7, xform=G.translate(hx_, 0.0, 0.10) @ G.rot_y(-1.12))
        # warm inner light spilling from the room beyond
        box(tmp, MI["window_glow"], (w * 0.86, h * 0.92, 0.05), (0, h * 0.47, -0.42), uv=1.0, bevel=0.0)
    else:
        for sx in (-1, 1):
            box(tmp, WD, (w * 0.5, h, 0.10), (sx * w * 0.25, h * 0.5, 0.0), uv=0.6, col=tint_col(rng, 0.1), bevel=0.025)
    box(tmp, MI["iron"], (0.07, 0.22, 0.07), (-0.18, 1.05, 0.08), uv=0.7)
    box(tmp, MI["iron"], (0.07, 0.22, 0.07), (0.18, 1.05, 0.08), uv=0.7)
    if glow:
        box(tmp, MI["window_glow"], (w * 0.78, 0.10, 0.06), (0, h - 0.06, 0.07), uv=1.0)
    m.add_mesh(tmp, xform=G.translate(x, 0.0, z) @ G.rot_y(ry))


# ====================================================================== village houses
def house_base(m, rng, cx, cz, w, d, h, ry=0.0, door_x=None, door_w=1.15, door_h=2.15, interior=True):
    """Stone plinth + hollow plaster shell (real ground-floor interior behind the door & glowing windows)."""
    tmp = G.Mesh("hb")
    ST, STD, WS, PAV, WR, IR, BG, LG, WG = (MI["temple_stone"], MI["temple_stone_dark"], MI["wet_stone"], MI["paving"], MI["wood_red"],
                                            MI["iron"], MI["bronze_gold"], MI["lantern_glow"], MI["window_glow"])
    hw, hd = w * 0.5, d * 0.5
    # stone plinth
    ashlar(tmp, WS, rng, w + 0.5, 0.9, 0.5, course_h=0.45, block_w=1.0, base_y=-0.6, xform=G.translate(0, 0, hd + 0.25), cool=0.05, tint=0.08)
    ashlar(tmp, WS, rng, w + 0.5, 0.9, 0.5, course_h=0.45, block_w=1.0, base_y=-0.6, xform=G.translate(0, 0, -hd - 0.25) @ G.rot_y(PI), cool=0.05, tint=0.08)
    ashlar(tmp, WS, rng, d + 0.3, 0.9, 0.5, course_h=0.45, block_w=1.0, base_y=-0.6, xform=G.translate(hw + 0.25, 0, 0) @ G.rot_y(PI / 2), cool=0.05, tint=0.08)
    ashlar(tmp, WS, rng, d + 0.3, 0.9, 0.5, course_h=0.45, block_w=1.0, base_y=-0.6, xform=G.translate(-hw - 0.25, 0, 0) @ G.rot_y(-PI / 2), cool=0.05, tint=0.08)
    # ---- walls (t = 0.36) forming a hollow shell
    t = 0.36
    PL = MI["plaster"]
    yb, yt = -0.42, h
    Hw = yt - yb; yc = (yb + yt) * 0.5
    colp = tint_col(rng, 0.05, warm=0.02)
    # back + side walls
    box(tmp, PL, (w, Hw, t), (0, yc, -hd + t * 0.5), uv=0.32, col=colp, bevel=0.045)
    box(tmp, PL, (t, Hw, d - 2 * t + 0.02), (-hw + t * 0.5, yc, 0), uv=0.32, col=colp, bevel=0.045)
    box(tmp, PL, (t, Hw, d - 2 * t + 0.02), (hw - t * 0.5, yc, 0), uv=0.32, col=colp, bevel=0.045)
    # front (+Z) wall with doorway opening
    if door_x is None:
        box(tmp, PL, (w, Hw, t), (0, yc, hd - t * 0.5), uv=0.32, col=colp, bevel=0.045)
    else:
        ox0, ox1 = door_x - door_w * 0.5 - 0.035, door_x + door_w * 0.5 + 0.035
        wl = ox0 - (-hw); wr_ = hw - ox1
        if wl > 0.05:
            box(tmp, PL, (wl, Hw, t), (-hw + wl * 0.5, yc, hd - t * 0.5), uv=0.32, col=colp, bevel=0.045)
        if wr_ > 0.05:
            box(tmp, PL, (wr_, Hw, t), (hw - wr_ * 0.5, yc, hd - t * 0.5), uv=0.32, col=colp, bevel=0.045)
        lh = yt - door_h
        box(tmp, PL, (ox1 - ox0, lh, t), (door_x, door_h + lh * 0.5, hd - t * 0.5), uv=0.32, col=colp, bevel=0.045)
    if interior:
        ixw, izd = hw - t - 0.02, hd - t - 0.02
        fy = 0.10
        # paved floor + timber-joisted ceiling
        box(tmp, PAV, (2 * ixw + 0.08, 0.18, 2 * izd + 0.08), (0, 0.01, 0), uv=0.32, col=(0.82, 0.86, 0.90), bevel=0.03)
        box(tmp, WR, (w - 0.30, 0.16, d - 0.30), (0, yt - 0.12, 0), uv=0.5, col=tint_col(rng, 0.08), bevel=0.03)
        for k in range(3):
            zz = -izd + 0.7 + k * (2 * izd - 1.4) / 2.0
            box(tmp, WR, (2 * ixw - 0.1, 0.14, 0.16), (0, yt - 0.27, zz), uv=0.55, col=tint_col(rng, 0.09), bevel=0.025)
        # lit hearth / back alcove (stone surround + warm glowing interior panel) on the back wall
        ax = (door_x * 0.35 if door_x is not None else 0.0)
        box(tmp, STD, (1.45, 1.55, 0.12), (ax, fy + 1.02, -izd + 0.02), uv=0.45, bevel=0.03)
        box(tmp, WG, (0.95, 1.12, 0.05), (ax, fy + 1.00, -izd + 0.10), uv=1.0)
        box(tmp, STD, (1.25, 0.14, 0.42), (ax, fy + 0.22, -izd + 0.24), uv=0.5, col=tint_col(rng, 0.05), bevel=0.03)
        # a copper pot and two jars on the hearth ledge
        hx_p = ax + rng.uniform(-0.30, 0.30)
        lathe(tmp, MI["temple_stone_red"], [(0.10, 0.0), (0.17, 0.10), (0.19, 0.26), (0.13, 0.36)], center=(ax - 0.32, fy + 0.29, -izd + 0.26), seg=9, uv=0.7, col=tint_col(rng, 0.1))
        lathe(tmp, BG, [(0.07, 0.0), (0.12, 0.06), (0.13, 0.16), (0.09, 0.22)], center=(ax + 0.34, fy + 0.29, -izd + 0.26), seg=8, uv=0.7)
        # hanging brass lamp from the joists with glowing glass box
        hang_lamp(tmp, LG, IR, BG, 0.0 if door_x is None else max(-ixw + 0.5, min(ixw - 0.5, door_x * 0.55)), yt - 1.42, 0.10, s=0.74, chain=0.62)
        # low dining table + two stools (right of door) and storage shelf with pots (left)
        tx_ = max(-ixw + 0.85, min(ixw - 0.85, (door_x if door_x is not None else 0.0) * 0.55 + 0.95))
        tz_ = 0.20
        box(tmp, WR, (1.15, 0.09, 0.62), (tx_, fy + 0.68, tz_), uv=0.55, col=tint_col(rng, 0.09), bevel=0.03)
        for sx_ in (-1, 1):
            for sz_ in (-1, 1):
                box(tmp, WR, (0.10, 0.64, 0.10), (tx_ + sx_ * 0.46, fy + 0.32, tz_ + sz_ * 0.22), uv=0.6, col=tint_col(rng, 0.09), bevel=0.02)
        for sx_ in (-1, 1):
            cyl(tmp, WR, 0.19, 0.21, 0.42, center=(tx_ + sx_ * 0.92, fy, tz_ + rng.uniform(-0.25, 0.25)), seg=9, uv=0.55, col=tint_col(rng, 0.1))
        lathe(tmp, BG, [(0.06, 0.0), (0.12, 0.05), (0.13, 0.12), (0.09, 0.16)], center=(tx_ - 0.2, fy + 0.73, tz_), seg=8, uv=0.7)
        cyl(tmp, BG, 0.035, 0.05, 0.16, center=(tx_ + 0.26, fy + 0.73, tz_ + 0.08), seg=8, uv=0.7)
        # side shelf with bowls + a floor basket of grain
        sxw = -ixw + 0.24
        for sy_ in (0.85, 1.35):
            box(tmp, WR, (0.36, 0.07, 1.25), (sxw, fy + sy_, -0.35), uv=0.55, col=tint_col(rng, 0.09), bevel=0.025)
            for k in range(3):
                lathe(tmp, MI["temple_stone_red"] if k % 2 else BG, [(0.08, 0.0), (0.13, 0.06), (0.14, 0.15), (0.09, 0.20)],
                      center=(sxw + rng.uniform(-0.04, 0.04), fy + sy_ + 0.035, -0.8 + k * 0.42 + rng.uniform(-0.05, 0.05)), seg=8, uv=0.7, col=tint_col(rng, 0.1))
        blob(tmp, MI["fabric"], (ixw - 0.45, fy + 0.30, -izd + 0.50), 0.36, seed=int(abs(cx) * 3 + cz) + 3, squash=(1.0, 0.85, 0.95), rough=0.18, seg=9, rings=6, uv=0.5, col=(0.74, 0.66, 0.52))
    m.add_mesh(tmp, xform=G.translate(cx, 0.0, cz) @ G.rot_y(ry))


def build_village_house_a():
    """Two-storey half-timbered cottage with side chimney, gable toward +Z."""
    rng = random.Random(1501)
    m = G.Mesh("village_house_a")
    W_, D_, H1_, H2_ = 5.6, 6.4, 2.7, 2.5
    hw, hd = W_ * 0.5, D_ * 0.5
    house_base(m, rng, 0, 0, W_, D_, H1_ + H2_, door_x=-1.15)
    y2 = H1_ + H2_
    # timber framing (ground + upper)
    timber_frame(m, rng, 0, 0, hw, hd, [H1_, y2 - 0.12])
    # jettied upper floor (slightly wider) - overlap box
    box(m, MI["plaster"], (W_ + 0.5, H2_ - 0.1, D_ + 0.5), (0, H1_ + H2_ * 0.5, 0), uv=0.32, col=tint_col(rng, 0.06, warm=0.02), bevel=0.06)
    timber_frame(m, rng, 0, 0, hw + 0.25, hd + 0.25, [H1_ + 0.12, y2 - 0.04])
    # floor sill beam lines
    for sz in (-1, 1):
        box(m, MI["wood_red"], (W_ + 0.8, 0.18, 0.26), (0, H1_ + 0.1, sz * (hd + 0.27)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.04)
        # carved corbel brackets under jetty
        for k in range(5):
            box(m, MI["wood_red"], (0.16, 0.34, 0.44), (-hw + 0.3 + k * (W_ - 0.6) / 4, H1_ - 0.16, sz * (hd + 0.20)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03, taper=0.6)
    # door + windows front (south +Z)
    door(m, rng, -1.15, hd + 0.01, ry=0.0, ajar=True)
    window(m, rng, 1.45, 1.05, hd + 0.01, ry=0.0, w=0.85, h=1.2, glow=True, arched=True)
    window(m, rng, -1.4, H1_ + 0.85, hd + 0.26, ry=0.0, w=0.95, h=1.25, glow=True, shutters=True)
    window(m, rng, 1.35, H1_ + 0.85, hd + 0.26, ry=0.0, w=0.95, h=1.25, glow=False, shutters=True)
    # side windows
    window(m, rng, hw + 0.01, 1.1, 0.6, ry=PI / 2, w=0.8, h=1.1, glow=False)
    window(m, rng, -hw - 0.01, 1.1, -0.5, ry=-PI / 2, w=0.8, h=1.1, glow=True)
    window(m, rng, hw + 0.26, H1_ + 0.9, -0.6, ry=PI / 2, w=0.85, h=1.15, glow=True)
    window(m, rng, -hw - 0.26, H1_ + 0.9, 0.8, ry=-PI / 2, w=0.85, h=1.15, glow=False)
    # back windows
    window(m, rng, 0.6, 1.1, -hd - 0.01, ry=PI, w=0.8, h=1.1, glow=True)
    window(m, rng, -0.8, H1_ + 0.9, -hd - 0.26, ry=PI, w=0.9, h=1.2, glow=False)
    # small wooden balcony under upper front window
    box(m, MI["wood_red"], (2.2, 0.14, 0.85), (-1.0, H1_ + 0.30, hd + 0.62), uv=0.55, col=tint_col(rng, 0.09), bevel=0.035)
    for k in range(6):
        box(m, MI["wood_red"], (0.09, 0.72, 0.09), (-2.0 + k * 0.4, H1_ + 0.72, hd + 1.0), uv=0.6, col=tint_col(rng, 0.1), bevel=0.02)
    box(m, MI["wood_red"], (2.2, 0.10, 0.13), (-1.0, H1_ + 1.10, hd + 1.0), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
    for sx in (-1, 1):
        box(m, MI["wood_red"], (0.13, 0.10, 0.85), (-1.0 + sx * 1.05, H1_ + 1.10, hd + 0.66), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
    # roof: ridge along X, gables on E/W sides, front eave over window row... we want gable facing +Z? use ridge along Z.
    gable_roof(m, rng, 0, 0, D_ + 0.5, W_ + 0.5, y2, 2.5, ry=PI / 2, overhang=0.7, ridge_finial=True)
    # gable infill triangles (front & back) : stepped plaster slabs
    for sz in (-1, 1):
        for k in range(4):
            ww = (W_ + 0.4) * (1 - (k + 0.5) / 4.0)
            box(m, MI["plaster"], (ww, 0.62, 0.28), (0, y2 + 0.32 + k * 0.60, sz * (hd + 0.10)), uv=0.4, col=tint_col(rng, 0.05), bevel=0.04)
        # timber king post + struts in the gable
        box(m, MI["wood_red"], (0.20, 2.3, 0.22), (0, y2 + 1.15, sz * (hd + 0.26)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.035)
        for k in range(2):
            box(m, MI["wood_red"], (0.16, 1.6, 0.2), (0, y2 + 0.90, sz * (hd + 0.24)), rz=0.62 - k * 1.24, uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
        # small round gable window
        cyl(m, MI["wood_red"], 0.36, 0.36, 0.14, center=(0, y2 + 1.0, sz * (hd + 0.28)), rx=PI / 2, seg=10, uv=0.6)
        cyl(m, MI["window_glow"] if sz > 0 else MI["water_dark"], 0.25, 0.25, 0.06, center=(0, y2 + 1.0, sz * (hd + 0.37)), rx=PI / 2, seg=10, uv=1.0)
    # chimney on the east side
    box(m, MI["wet_stone"], (0.95, 3.6, 0.95), (hw - 0.2, y2 + 1.0, -hd + 1.4), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    box(m, MI["temple_stone"], (1.2, 0.22, 1.2), (hw - 0.2, y2 + 2.85, -hd + 1.4), uv=0.45, bevel=0.05)
    box(m, MI["wet_stone_dark"], (0.62, 0.7, 0.62), (hw - 0.2, y2 + 3.25, -hd + 1.4), uv=0.5, col=tint_col(rng, 0.06), bevel=0.05)
    # stack of firewood under the side eave
    for k in range(7):
        cyl(m, MI["wood"], 0.11, 0.11, 1.5, center=(hw + 0.55, 0.16 + (k % 3) * 0.22, -1.2 + (k // 3) * 0.25 + (k % 3) * 0.12), rx=PI / 2, seg=6, uv=0.6, col=tint_col(rng, 0.14))
    save("village_house_a", m, MATS)


def build_village_house_b():
    """Long single-storey cottage, big steep roof, lean-to shed, dormer."""
    rng = random.Random(1502)
    m = G.Mesh("village_house_b")
    W_, D_, H_ = 8.2, 5.2, 2.9
    hw, hd = W_ * 0.5, D_ * 0.5
    house_base(m, rng, 0, 0, W_, D_, H_, door_x=2.3)
    timber_frame(m, rng, 0, 0, hw, hd, [0.15, H_ - 0.14], beams_v=True)
    door(m, rng, 2.3, hd + 0.01, ajar=True)
    window(m, rng, -0.5, 1.05, hd + 0.01, w=0.9, h=1.2, glow=True, arched=True)
    window(m, rng, -2.4, 1.05, hd + 0.01, w=0.9, h=1.2, glow=True)
    window(m, rng, hw + 0.01, 1.2, 0.0, ry=PI / 2, w=0.85, h=1.15, glow=True)
    window(m, rng, -hw - 0.01, 1.2, 0.4, ry=-PI / 2, w=0.85, h=1.15, glow=False)
    window(m, rng, -1.5, 1.1, -hd - 0.01, ry=PI, w=0.85, h=1.1, glow=True)
    window(m, rng, 1.8, 1.1, -hd - 0.01, ry=PI, w=0.85, h=1.1, glow=False)
    # steep roof
    rise = 3.5
    gable_roof(m, rng, 0, 0, W_, D_, H_, rise, overhang=0.8, ridge_finial=True)
    for sx in (-1, 1):
        for k in range(5):
            ww = D_ * (1 - (k + 0.5) / 5.0)
            box(m, MI["plaster"], (0.28, 0.66, ww), (sx * (hw + 0.10), H_ + 0.34 + k * 0.66, 0), uv=0.4, col=tint_col(rng, 0.05), bevel=0.04)
        box(m, MI["wood_red"], (0.22, 3.1, 0.2), (sx * (hw + 0.26), H_ + 1.6, 0), uv=0.6, col=tint_col(rng, 0.09), bevel=0.035)
    # dormer window on the south slope
    dx_, dz_ = -1.6, hd * 0.52
    box(m, MI["plaster"], (1.5, 1.25, 1.2), (dx_, H_ + 0.95, dz_), uv=0.4, col=tint_col(rng, 0.05), bevel=0.05)
    window(m, rng, dx_, H_ + 0.48, dz_ + 0.61, w=0.72, h=0.95, glow=True, shutters=False, grille=False, arched=True)
    # little pitched dormer roof
    for sx in (-1, 1):
        box(m, MI["roof_tile"], (1.15, 0.14, 1.55), (dx_ + sx * 0.42, H_ + 1.86, dz_ + 0.02), rz=sx * 0.72, rx=0.0, uv=0.65, col=tint_col(rng, 0.05), bevel=0.03)
    # lean-to shed on the west end
    box(m, MI["wet_stone"], (2.2, 2.0, 4.2), (-hw - 1.05, 1.0, -0.2), uv=0.38, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    for k in range(4):
        xx = -hw - 2.05 + k * 0.03
    for sz in (-1, 1):
        box(m, MI["wood_red"], (0.16, 2.1, 0.16), (-hw - 2.0, 1.05, -0.2 + sz * 1.95), uv=0.6, col=tint_col(rng, 0.1), bevel=0.03)
    box(m, MI["wood_red"], (2.1, 0.14, 4.3), (-hw - 1.05, 2.08, -0.2), rx=0.18, uv=0.55, col=tint_col(rng, 0.09), bevel=0.03) if False else None
    gable_roof(m, rng, -hw - 1.08, -0.2, 4.3, 2.2, 1.95, 0.75, ry=PI / 2, overhang=0.35, ridge_finial=False)
    # barrels by the door
    for k in range(3):
        cyl(m, MI["wood_red"], 0.36, 0.32, 0.95, center=(3.6 + (k % 2) * 0.8, 0.0, hd + 0.62 + (k // 2) * 0.78), seg=10, uv=0.6, col=tint_col(rng, 0.1))
        for yy_ in (0.2, 0.72):
            cyl(m, MI["iron"], 0.375, 0.37, 0.07, center=(3.6 + (k % 2) * 0.8, yy_, hd + 0.62 + (k // 2) * 0.78), seg=10, uv=0.7)
    # chimney
    box(m, MI["wet_stone"], (1.0, 4.6, 1.0), (-hw + 1.2, H_ + 1.8, -hd + 1.3), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    box(m, MI["temple_stone"], (1.25, 0.22, 1.25), (-hw + 1.2, H_ + 4.15, -hd + 1.3), uv=0.45, bevel=0.05)
    save("village_house_b", m, MATS)


def build_village_house_c():
    """Narrow tall three-storey house with jharokha balcony, ridge along Z."""
    rng = random.Random(1503)
    m = G.Mesh("village_house_c")
    W_, D_ = 4.8, 5.6
    hs = [2.8, 2.5, 2.3]
    H_ = sum(hs)
    hw, hd = W_ * 0.5, D_ * 0.5
    house_base(m, rng, 0, 0, W_, D_, H_, door_x=0.6)
    for i, h in enumerate(hs):
        yy = sum(hs[:i + 1])
        if i > 0:
            # jettied upper floors
            box(m, MI["plaster"], (W_ + 0.2 * i + 0.35, h - 0.06, D_ + 0.2 * i + 0.35), (0, yy - h * 0.5, 0), uv=0.32, col=tint_col(rng, 0.055, warm=0.02), bevel=0.06)
        timber_frame(m, rng, 0, 0, hw + 0.1 * i, hd + 0.1 * i, [yy - 0.12], beams_v=(i == 0))
    # vertical posts on all levels
    for i in range(len(hs)):
        y0_ = sum(hs[:i]); y1_ = y0_ + hs[i]
        for sx in (-1, 1):
            for sz in (-1, 1):
                box(m, MI["wood_red"], (0.18, hs[i], 0.18), (sx * (hw + 0.1 * i - 0.06), (y0_ + y1_) * 0.5, sz * (hd + 0.1 * i - 0.06)), uv=0.6, col=tint_col(rng, 0.1), bevel=0.03)
    # door + ground windows
    door(m, rng, 0.6, hd + 0.01, ajar=True)
    window(m, rng, -1.15, 1.05, hd + 0.01, w=0.75, h=1.15, glow=True, arched=True)
    window(m, rng, hw + 0.01, 1.15, 0.8, ry=PI / 2, w=0.8, h=1.1, glow=False)
    # second floor: jharokha on south, window on east
    jharokha(m, MI["temple_stone"], MI["temple_stone_dark"], (0.0, hs[0] + 0.85, hd + 0.16), w=1.9, h=2.0, depth=0.75, rng=rng, mi_glow=MI["window_glow"], mi_dome=MI["bronze"])
    window(m, rng, hw + 0.16, hs[0] + 0.9, -0.4, ry=PI / 2, w=0.8, h=1.1, glow=True)
    window(m, rng, -hw - 0.16, hs[0] + 0.9, 0.3, ry=-PI / 2, w=0.8, h=1.1, glow=False)
    # third floor: corner windows
    y3 = hs[0] + hs[1]
    window(m, rng, -0.95, y3 + 0.85, hd + 0.26, w=0.75, h=1.1, glow=True)
    window(m, rng, 1.0, y3 + 0.85, hd + 0.26, w=0.75, h=1.1, glow=True)
    window(m, rng, hw + 0.26, y3 + 0.9, 0.2, ry=PI / 2, w=0.75, h=1.05, glow=False)
    window(m, rng, 0.0, hs[0] + 0.95, -hd - 0.22, ry=PI, w=0.8, h=1.1, glow=True)
    # roof: ridge along Z so the gable (stepped) faces south
    gable_roof(m, rng, 0, 0, D_ + 0.65, W_ + 0.65, H_, 2.3, ry=PI / 2, overhang=0.7, ridge_finial=True)
    for sz in (-1, 1):
        for k in range(4):
            ww = (W_ + 0.5) * (1 - (k + 0.5) / 4.0)
            box(m, MI["plaster"], (ww, 0.60, 0.30), (0, H_ + 0.30 + k * 0.58, sz * (hd + 0.22)), uv=0.4, col=tint_col(rng, 0.05), bevel=0.04)
        box(m, MI["wood_red"], (0.2, 2.1, 0.22), (0, H_ + 1.05, sz * (hd + 0.38)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.035)
        # carved barge boards along the gable edges (sloped)
        for sx in (-1, 1):
            box(m, MI["wood_red"], (0.16, 0.24, 3.7), (sx * (W_ * 0.25 + 0.16), H_ + 1.25, sz * (hd + 0.42)), rz=sx * -math.atan2(2.3, W_ * 0.5 + 0.3), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
    # chimney
    box(m, MI["wet_stone"], (0.8, 3.2, 0.8), (-hw + 0.7, H_ + 1.3, -hd + 1.0), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    # flower box on jharokha
    box(m, MI["wood_red"], (1.5, 0.22, 0.28), (0.0, hs[0] + 0.75, hd + 0.98), uv=0.6, col=tint_col(rng, 0.09), bevel=0.03)
    for k in range(5):
        blob(m, MI["grass_blade"], (-0.55 + k * 0.28, hs[0] + 0.95, hd + 0.98), 0.2, seed=k + 13, squash=(1.1, 0.8, 0.9), rough=0.3, seg=7, rings=5, uv=0.8, col=(0.24, 0.42, 0.26) if k % 2 else (0.72, 0.30, 0.34))
    save("village_house_c", m, MATS)


def build_watchtower():
    rng = random.Random(1504)
    m = G.Mesh("watchtower")
    ST, STD, WS, WSD, PL, WR, RT, LG = MI["temple_stone"], MI["temple_stone_dark"], MI["wet_stone"], MI["wet_stone_dark"], MI["plaster"], MI["wood_red"], MI["roof_tile"], MI["lantern_glow"]
    W_ = 3.8; H1 = 6.2
    hw = W_ * 0.5
    # battered stone shaft
    ashlar(m, WSD, rng, W_, H1, 0.55, course_h=0.55, block_w=1.05, base_y=-1.0, xform=G.translate(0, 0, hw), front=0.0, cool=0.05, tint=0.08)
    ashlar(m, WSD, rng, W_, H1, 0.55, course_h=0.55, block_w=1.05, base_y=-1.0, xform=G.translate(0, 0, -hw) @ G.rot_y(PI), front=0.0, cool=0.05, tint=0.08)
    ashlar(m, WSD, rng, W_ - 1.1, H1, 0.55, course_h=0.55, block_w=1.05, base_y=-1.0, xform=G.translate(hw, 0, 0) @ G.rot_y(PI / 2), front=0.0, cool=0.05, tint=0.08)
    ashlar(m, WSD, rng, W_ - 1.1, H1, 0.55, course_h=0.55, block_w=1.05, base_y=-1.0, xform=G.translate(-hw, 0, 0) @ G.rot_y(-PI / 2), front=0.0, cool=0.05, tint=0.08)
    box(m, WSD, (W_ - 1.0, H1, W_ - 1.0), (0, H1 * 0.5 - 0.5, 0), uv=0.4, col=(0.80, 0.85, 0.88), bevel=0.05)
    # corbelled crown
    box(m, ST, (W_ + 0.7, 0.5, W_ + 0.7), (0, H1 + 0.05, 0), uv=0.45, col=tint_col(rng, 0.06), bevel=0.06)
    for k in range(4):
        box(m, STD, (W_ * 0.28, 0.34, W_ * 0.28), (-hw + 0.4 + k * (W_ - 0.8) / 3, H1 - 0.38, hw + 0.12), uv=0.55, col=tint_col(rng, 0.07), bevel=0.04, taper=0.7)
        box(m, STD, (W_ * 0.28, 0.34, W_ * 0.28), (-hw + 0.4 + k * (W_ - 0.8) / 3, H1 - 0.38, -hw - 0.12), uv=0.55, col=tint_col(rng, 0.07), bevel=0.04, taper=0.7)
    # upper timber gallery: 4 posts + walls + windows
    y0 = H1 + 0.30; GH = 2.9
    box(m, PL, (W_ - 0.5, GH, W_ - 0.5), (0, y0 + GH * 0.5, 0), uv=0.36, col=tint_col(rng, 0.05), bevel=0.05)
    timber_frame(m, rng, 0, 0, (W_ - 0.5) * 0.5, (W_ - 0.5) * 0.5, [y0 + 0.12, y0 + GH - 0.1], beams_v=True)
    for ry_, (ax, az) in ((0.0, (0, 1)), (PI, (0, -1)), (PI / 2, (1, 0)), (-PI / 2, (-1, 0))):
        window(m, rng, ax * (hw - 0.24), y0 + 0.95, az * (hw - 0.24), ry=ry_, w=0.78, h=1.05, glow=(az >= 0 or ax > 0), shutters=False, arched=True)
    # roof: pyramid-like square umbrella roof (4 sloping slabs) with finial
    yR = y0 + GH
    box(m, ST, (W_ + 0.9, 0.22, W_ + 0.9), (0, yR + 0.1, 0), uv=0.45, bevel=0.05)
    rise = 2.4; half = (W_ + 1.5) * 0.5
    a = math.atan2(rise, half)
    sl = math.hypot(half, rise) + 0.15
    for i in range(4):
        ang = i * PI / 2
        # slab tilted upward toward centre
        xf_ = G.translate(0, yR + 0.22, 0) @ G.rot_y(ang) @ G.translate(0, 0, half * 0.5) @ G.rot_x(a)
        box(m, RT, (half * 2 + 0.3, 0.16, sl), (0, 0, 0), uv=0.65, col=tint_col(rng, 0.05), bevel=0.035, xform=xf_)
    # finial
    lathe(m, MI["bronze"], [(0.26, 0.0), (0.34, 0.18), (0.16, 0.52), (0.08, 0.95), (0.0, 1.3)], center=(0, yR + 0.22 + rise - 0.05, 0), seg=10, uv=0.7)
    # hanging lantern under the roof corner + banner
    for sx in (-1, 1):
        box(m, LG, (0.26, 0.38, 0.26), (sx * (hw + 0.34), yR - 0.42, hw + 0.34), uv=1.0)
    cyl(m, WR, 0.07, 0.055, 4.6, center=(hw + 0.45, 0.0, -hw - 0.45), seg=6, uv=0.6)
    box(m, MI["cloth_red"], (0.05, 1.3, 0.9), (hw + 0.45, 3.7, -hw - 0.92), uv=0.7, bevel=0.0)
    # door at base
    door(m, rng, 0.0, hw + 0.01, w=1.0, h=2.0)
    save("watchtower", m, MATS)


def build_shrine_small():
    rng = random.Random(1505)
    m = G.Mesh("shrine_small"); ST, STD, STR, WS, BR, BG, LG = MI["temple_stone"], MI["temple_stone_dark"], MI["temple_stone_red"], MI["wet_stone"], MI["bronze"], MI["bronze_gold"], MI["lantern_glow"]
    box(m, STD, (3.2, 0.45, 3.2), (0, 0.225, 0), uv=0.42, col=tint_col(rng, 0.05), bevel=0.05)
    box(m, ST, (2.6, 0.40, 2.6), (0, 0.65, 0), uv=0.42, col=tint_col(rng, 0.05), bevel=0.05)
    yb = 0.85
    for (ax, az, ry_) in ((0, 1, 0.0), (0, -1, PI), (1, 0, PI / 2), (-1, 0, -PI / 2)):
        wall_with_arches(m, ST, rng, 2.3, 2.3, 0.42, n_arch=1, arch_w=1.05, arch_h=1.75, base_y=0.0,
                         xform=G.translate(ax * 1.15, yb, az * 1.15) @ G.rot_y(ry_), mi_frame=STD, course_h=0.42, block_w=0.8, cornice_mi=STD, top_cornice=True, depth_arch=0.3)
    box(m, LG, (0.6, 1.3, 0.08), (0, yb + 0.85, 1.14), uv=1.0)
    box(m, WG_SAFE if False else LG, (0.5, 1.0, 0.08), (0, yb + 0.75, 0.55), uv=1.0)
    box(m, STD, (3.0, 0.34, 3.0), (0, yb + 2.46, 0), uv=0.36, col=(0.88, 0.92, 0.94), bevel=0.06)
    shikhara(m, ST, STR, (0, yb + 2.64, 0), base=2.5, height=5.6, tiers=7, mi_finial=BG, rng=rng, curve=1.3)
    for (ux, uz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        box(m, STD, (0.42, 0.9, 0.42), (ux * 1.32, yb + 2.64 + 0.45, uz * 1.32), uv=0.5, col=tint_col(rng, 0.06), bevel=0.04)
        dome(m, BR, (ux * 1.32, yb + 2.64 + 0.90, uz * 1.32), 0.26, height=0.55, seg=9, finial=False)
    # offering lamps at the door
    for sx in (-1, 1):
        box(m, WS, (0.34, 0.6, 0.34), (sx * 1.0, 0.3, 1.75), uv=0.45, col=tint_col(rng, 0.06), bevel=0.04)
        box(m, LG, (0.22, 0.26, 0.22), (sx * 1.0, 0.72, 1.75), uv=1.0)
    save("shrine_small", m, MATS)


def build_waterwheel():
    rng = random.Random(1506)
    m = waterwheel(G.Mesh("waterwheel"), rng, radius=3.2, width=1.5)
    save("waterwheel", m, MATS)


def build_boats():
    rng = random.Random(1507)
    m = G.Mesh("boat")
    boat_hull(m, rng, 0, 0, 0, ry=0.0, ln=5.6, wd=1.65, col=(0.42, 0.29, 0.18), canopy=True, glow=True)
    save("boat", m, MATS)
    m = G.Mesh("boat_small")
    boat_hull(m, rng, 0, 0, 0, ry=0.0, ln=4.4, wd=1.35, col=(0.36, 0.30, 0.24), canopy=False, glow=False)
    save("boat_small", m, MATS)


def build_pots():
    rng = random.Random(1508)
    m = G.Mesh("pots")
    cols = [(0.72, 0.42, 0.28), (0.80, 0.55, 0.36), (0.55, 0.34, 0.24), (0.70, 0.50, 0.38), (0.62, 0.40, 0.30)]
    items = [(-0.55, 0.0, 0.30, 0.78, 0), (0.05, 0.15, 0.38, 0.95, 1), (0.62, -0.08, 0.26, 0.62, 2), (0.30, 0.52, 0.22, 0.5, 3), (-0.28, -0.52, 0.24, 0.56, 4), (-0.95, 0.45, 0.17, 0.42, 1)]
    for (x, z, r, h, ci) in items:
        prof = [(r * 0.55, 0.0), (r * 0.82, h * 0.20), (r * 1.0, h * 0.46), (r * 0.86, h * 0.72), (r * 0.56, h * 0.90), (r * 0.64, h * 0.98), (r * 0.60, h)]
        lathe(m, MI["temple_stone_red"], prof, center=(x, 0.0, z), seg=12, uv=0.9, col=cols[ci])
        # water/wine glint inside rim
        cyl(m, MI["water_dark"], r * 0.54, r * 0.54, 0.02, center=(x, h - 0.03, z), seg=12, uv=0.6)
    # tipped pot lying on its side
    lathe(m, MI["temple_stone_red"], [(0.11, 0.0), (0.17, 0.10), (0.21, 0.26), (0.18, 0.42), (0.12, 0.50), (0.14, 0.55)], center=(0.95, 0.2, 0.55), seg=10, uv=0.9, col=cols[0], xform=G.translate(0.95, 0.2, 0.55) @ G.rot_z(1.45) @ G.translate(-0.95, -0.2, -0.55))
    save("pots", m, MATS)


def build_crate():
    rng = random.Random(1509)
    m = G.Mesh("crate")
    WD, WR = MI["wood"], MI["wood_red"]
    def crate(cx, cy, cz, s, ry=0.0):
        tmp = G.Mesh("c")
        box(tmp, WD, (s * 0.94, s * 0.94, s * 0.94), (0, s * 0.5, 0), uv=0.55, col=tint_col(rng, 0.10), bevel=0.035)
        e = s * 0.075
        for sx in (-1, 1):
            for sz in (-1, 1):
                box(tmp, WR, (e, s, e), (sx * (s * 0.5 - e * 0.5 + 0.01), s * 0.5, sz * (s * 0.5 - e * 0.5 + 0.01)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.02)
        for yy in (e * 0.5 + 0.01, s - e * 0.5 - 0.01):
            for sz in (-1, 1):
                box(tmp, WR, (s + 0.03, e, e), (0, yy, sz * (s * 0.5 - e * 0.5 + 0.01)), uv=0.6, col=tint_col(rng, 0.09), bevel=0.02)
            for sx in (-1, 1):
                box(tmp, WR, (e, e, s + 0.03), (sx * (s * 0.5 - e * 0.5 + 0.01), yy, 0), uv=0.6, col=tint_col(rng, 0.09), bevel=0.02)
        # diagonal brace on front
        box(tmp, WR, (s * 1.15, e * 0.8, e * 0.7), (0, s * 0.5, s * 0.5 + 0.01), rz=0.78, uv=0.6, col=tint_col(rng, 0.09), bevel=0.015)
        m.add_mesh(tmp, xform=G.translate(cx, cy, cz) @ G.rot_y(ry))
    crate(0.0, 0.0, 0.0, 0.95, 0.05)
    crate(1.05, 0.0, 0.18, 0.82, -0.22)
    crate(0.42, 0.95, 0.06, 0.78, 0.35)
    crate(-0.85, 0.0, 0.42, 0.66, 0.55)
    # rope coil on top
    for k in range(3):
        cyl(m, MI["fabric"], 0.21 - k * 0.02, 0.21 - k * 0.02, 0.06, center=(0.42, 1.74 + k * 0.055, 0.06), seg=12, uv=0.9, col=(0.64, 0.56, 0.40))
    save("crate", m, MATS)


def build_lantern_post():
    rng = random.Random(1510)
    m = G.Mesh("lantern_post")
    lantern(m, MI["wet_stone"], MI["lantern_glow"], MI["temple_stone_dark"], (0, 0, 0), h=2.3, rng=rng, style="stone")
    save("lantern_post", m, MATS)
    m = G.Mesh("lantern_iron")
    lantern(m, MI["wet_stone"], MI["lantern_glow"], MI["iron"], (0, 0, 0), h=3.0, rng=rng, style="iron")
    save("lantern_iron", m, MATS)


def build_brazier():
    rng = random.Random(1511)
    m = G.Mesh("brazier")
    brazier_stand(m, rng, 0.0, 0.0, 0.0)
    save("brazier", m, MATS)


def build_pillar_ruin():
    rng = random.Random(1512)
    m = G.Mesh("pillar_ruin")
    pillar(m, MI["temple_stone"], MI["temple_stone_dark"], 0.0, 0.0, 5.6, r=0.42, seg=10, broken=False, rng=rng, y0=-0.6)
    box(m, MI["temple_stone_dark"], (1.8, 0.42, 1.8), (0, 5.42, 0), uv=0.45, col=tint_col(rng, 0.06), bevel=0.05)
    save("pillar_ruin", m, MATS)
    m = G.Mesh("pillar_broken")
    pillar(m, MI["temple_stone"], MI["temple_stone_dark"], 0.0, 0.0, 3.6, r=0.42, seg=10, broken=True, rng=rng, y0=-0.8)
    save("pillar_broken", m, MATS)


def build_broken_arch():
    rng = random.Random(1513)
    m = G.Mesh("broken_arch")
    ST, STD = MI["temple_stone"], MI["temple_stone_dark"]
    for sx in (-1, 1):
        pillar(m, ST, STD, sx * 3.1, 0.0, 5.4 if sx < 0 else 4.2, r=0.44, seg=10, broken=(sx > 0), rng=rng, y0=-0.8)
    arch_ring(m, ST, rng, 0.0, 3.4, 0.36, 6.2, 1.9, depth=0.62, thick=0.44, n=11, pointed=0.62)
    box(m, STD, (1.2, 1.0, 0.9), (2.4, 0.1, 0.9), ry=0.4, rx=0.2, uv=0.45, col=tint_col(rng, 0.07, cool=0.04), bevel=0.06)
    save("broken_arch", m, MATS)


def build_statue_guardian():
    """Colossal stone guardian deity (dvarapala) ~4.6m: pedestal, robed legs, torso, four arms, crown, trident & orb."""
    rng = random.Random(1514)
    m = G.Mesh("statue_guardian")
    ST, STD, WS, WSD, BR, BG, RU, ORB = MI["temple_stone"], MI["temple_stone_dark"], MI["wet_stone"], MI["wet_stone_dark"], MI["bronze"], MI["bronze_gold"], MI["rune_cyan"], MI["orb_glow"]
    # pedestal
    box(m, WSD, (2.9, 0.6, 2.9), (0, 0.3, 0), uv=0.42, col=tint_col(rng, 0.06, cool=0.04), bevel=0.07)
    box(m, ST, (2.5, 0.45, 2.5), (0, 0.82, 0), uv=0.42, col=tint_col(rng, 0.05), bevel=0.07)
    box(m, STD, (2.15, 0.4, 2.15), (0, 1.24, 0), uv=0.42, col=tint_col(rng, 0.05), bevel=0.07)
    y0 = 1.44
    # lotus seat / cushion
    lathe(m, ST, [(1.05, 0.0), (1.16, 0.14), (1.0, 0.34), (0.8, 0.44)], center=(0, y0, 0), seg=18, uv=0.6)
    y0 += 0.30
    # legs (stylised dhoti: two tapered columns + hip block)
    for sx in (-1, 1):
        lathe(m, ST, [(0.44, 0.0), (0.50, 0.25), (0.46, 0.9), (0.52, 1.45), (0.48, 1.7)], center=(sx * 0.44, y0, 0.06), seg=12, uv=0.55, col=tint_col(rng, 0.04, cool=0.02))
        # knee guard & anklet
        cyl(m, STD, 0.50, 0.50, 0.12, center=(sx * 0.44, y0 + 0.86, 0.06), seg=12, uv=0.5)
        # foot
        blob(m, ST, (sx * 0.44, y0 + 0.06, 0.42), 0.32, seed=sx + 4, squash=(1.0, 0.55, 1.7), rough=0.08, seg=10, rings=6, uv=0.6)
    # hip / sash
    lathe(m, ST, [(0.82, 0.0), (0.96, 0.22), (0.94, 0.5), (0.80, 0.72)], center=(0, y0 + 1.45, 0.0), seg=16, uv=0.5)
    # pleated sash front (fan of blocks)
    for k in range(5):
        a = (k - 2) * 0.22
        box(m, STD, (0.22, 1.0, 0.14), (math.sin(a) * 0.36, y0 + 0.92, 0.62 + math.cos(a) * 0.16), rz=-a, rx=0.12, uv=0.55, col=tint_col(rng, 0.05), bevel=0.035, taper=0.75)
    # torso
    ty = y0 + 2.12
    lathe(m, ST, [(0.66, 0.0), (0.80, 0.35), (0.92, 0.85), (1.0, 1.30), (0.88, 1.62), (0.52, 1.82)], center=(0, ty, 0.0), seg=16, uv=0.5, sz=0.72, col=tint_col(rng, 0.04, cool=0.02))
    # sacred thread (diagonal tube) + belt
    tube(m, BG, [(0.50, ty + 1.66, 0.42), (0.18, ty + 1.15, 0.66), (-0.35, ty + 0.55, 0.58), (-0.62, ty + 0.10, 0.42)], [0.055, 0.055, 0.055, 0.055], seg=6, uv=0.7)
    cyl(m, STD, 0.86, 0.86, 0.22, center=(0, ty + 0.16, 0.0), seg=16, uv=0.5, col=tint_col(rng, 0.05))
    # belt clasp medallion
    lathe(m, BG, [(0.00, 0.20), (0.12, 0.18), (0.22, 0.10), (0.26, 0.0)], center=(0, ty + 0.27, 0.62), seg=12, uv=0.7, xform=G.translate(0, ty + 0.27, 0.62) @ G.rot_x(PI / 2) @ G.translate(0, -(ty + 0.27), -0.62))
    # shoulders
    for sx in (-1, 1):
        blob(m, ST, (sx * 0.92, ty + 1.55, 0.0), 0.42, seed=sx + 20, squash=(1.0, 0.85, 0.9), rough=0.06, seg=10, rings=6, uv=0.55)
        # armlet
        cyl(m, STD, 0.36, 0.34, 0.16, center=(sx * 1.10, ty + 1.18, 0.02), seg=10, uv=0.5, rz=sx * 0.25)
    # four arms: upper pair raised (holding trident & orb), lower pair forward/down (blessing & mace)
    # left upper arm (x<0) holds trident
    tube(m, ST, [(-1.08, ty + 1.42, 0.0), (-1.42, ty + 1.0, 0.12), (-1.46, ty + 0.45, 0.34), (-1.30, ty + 0.15, 0.52)], [0.27, 0.24, 0.20, 0.17], seg=9, uv=0.55)
    blob(m, ST, (-1.28, ty + 0.12, 0.54), 0.21, seed=31, rough=0.06, seg=8, rings=5, uv=0.6)
    # trident (trishul)
    tx, tz = -1.32, 0.62
    cyl(m, BG, 0.055, 0.05, 3.8, center=(tx, ty - 0.4, tz), seg=7, uv=0.7)
    for (dx, rz_) in ((-0.24, 0.26), (0.0, 0.0), (0.24, -0.26)):
        tube(m, BG, [(tx + dx * 0.15, ty + 3.25, tz), (tx + dx * 0.55, ty + 3.65, tz), (tx + dx * 1.25, ty + 4.05, tz), (tx + dx * 1.45, ty + 4.45, tz)], [0.075, 0.07, 0.055, 0.02], seg=6, uv=0.7)
    lathe(m, BG, [(0.09, 0.0), (0.16, 0.10), (0.10, 0.26), (0.0, 0.42)], center=(tx, ty + 3.30, tz), seg=8, uv=0.7) if False else None
    # right upper arm (x>0) raised holding orb
    tube(m, ST, [(1.08, ty + 1.42, 0.0), (1.42, ty + 1.05, 0.12), (1.50, ty + 0.55, 0.34), (1.36, ty + 0.30, 0.56)], [0.27, 0.24, 0.20, 0.17], seg=9, uv=0.55)
    blob(m, ST, (1.35, ty + 0.28, 0.58), 0.21, seed=33, rough=0.06, seg=8, rings=5, uv=0.6)
    blob(m, ORB, (1.36, ty + 0.72, 0.62), 0.26, seed=5, rough=0.02, seg=16, rings=12, uv=1.0)
    # lower arms (x sides, forward): one open palm, one resting on mace
    tube(m, ST, [(0.95, ty + 1.25, 0.2), (1.15, ty + 0.85, 0.42), (1.05, ty + 0.42, 0.72), (0.86, ty + 0.25, 0.88)], [0.21, 0.19, 0.16, 0.14], seg=9, uv=0.55)
    blob(m, ST, (0.83, ty + 0.20, 0.9), 0.18, seed=35, squash=(1.0, 0.7, 1.1), rough=0.06, seg=8, rings=5, uv=0.6)
    tube(m, ST, [(-0.95, ty + 1.25, 0.2), (-1.15, ty + 0.85, 0.42), (-1.05, ty + 0.42, 0.72), (-0.86, ty + 0.22, 0.88)], [0.21, 0.19, 0.16, 0.14], seg=9, uv=0.55)
    blob(m, ST, (-0.83, ty + 0.18, 0.9), 0.18, seed=37, squash=(1.0, 0.7, 1.1), rough=0.06, seg=8, rings=5, uv=0.6)
    # gada (mace) standing at the right side, head up
    cyl(m, BG, 0.05, 0.055, 1.3, center=(1.58, ty - 1.15, 0.62), seg=7, uv=0.7)
    lathe(m, BG, [(0.10, 0.0), (0.24, 0.14), (0.34, 0.42), (0.30, 0.74), (0.16, 0.92), (0.04, 1.06), (0.0, 1.2)], center=(1.58, ty + 0.10, 0.62), seg=12, uv=0.7)
    # neck + head
    ny = ty + 1.82
    cyl(m, ST, 0.26, 0.24, 0.30, center=(0, ny - 0.05, 0.0), seg=10, uv=0.55)
    hy = ny + 0.22
    blob(m, ST, (0, hy + 0.36, 0.02), 0.42, seed=41, squash=(0.94, 1.12, 0.98), rough=0.05, seg=14, rings=10, uv=0.55, col=tint_col(rng, 0.03, cool=0.02))
    # face features: brow ridge, nose, lips, eyes (glowing rune slits), moustache, ears
    box(m, STD, (0.52, 0.075, 0.14), (0, hy + 0.50, 0.34), uv=0.6, bevel=0.03, col=(0.70, 0.66, 0.58))
    box(m, ST, (0.09, 0.22, 0.14), (0, hy + 0.37, 0.42), uv=0.6, bevel=0.03)
    box(m, ST, (0.26, 0.07, 0.12), (0, hy + 0.20, 0.37), uv=0.6, bevel=0.03)
    for sx in (-1, 1):
        box(m, RU, (0.14, 0.045, 0.05), (sx * 0.17, hy + 0.42, 0.385), uv=1.0, bevel=0.0)
        # moustache curl
        tube(m, STD, [(sx * 0.03, hy + 0.27, 0.39), (sx * 0.20, hy + 0.24, 0.36), (sx * 0.32, hy + 0.30, 0.28)], [0.045, 0.04, 0.02], seg=6, uv=0.6, col=(0.52, 0.5, 0.46))
        # ear + earring
        blob(m, ST, (sx * 0.42, hy + 0.36, 0.0), 0.12, seed=sx + 50, squash=(0.6, 1.3, 0.8), rough=0.06, seg=8, rings=5, uv=0.6)
        cyl(m, BG, 0.06, 0.06, 0.035, center=(sx * 0.44, hy + 0.12, 0.04), rz=PI / 2, seg=8, uv=0.7)
    # crown (mukut): tiered conical kirita-mukuta with diadem band + side flanges
    cy = hy + 0.72
    cyl(m, STD, 0.40, 0.42, 0.16, center=(0, cy, 0), seg=14, uv=0.55, col=tint_col(rng, 0.05))
    lathe(m, BG, [(0.44, 0.0), (0.46, 0.10), (0.40, 0.18), (0.40, 0.24)], center=(0, cy + 0.14, 0), seg=16, uv=0.8)
    lathe(m, ST, [(0.38, 0.0), (0.34, 0.22), (0.26, 0.46), (0.17, 0.70), (0.08, 0.90), (0.03, 1.02)], center=(0, cy + 0.30, 0), seg=14, uv=0.6, col=tint_col(rng, 0.04, cool=0.02))
    for k in range(4):
        cyl(m, BG, 0.415 - k * 0.075, 0.415 - k * 0.075, 0.05, center=(0, cy + 0.50 + k * 0.2, 0), seg=14, uv=0.8)
    lathe(m, BG, [(0.07, 0.0), (0.13, 0.12), (0.06, 0.34), (0.0, 0.56)], center=(0, cy + 1.28, 0), seg=9, uv=0.8)
    # crown side wings (makara flanges)
    for sx in (-1, 1):
        box(m, BG, (0.10, 0.46, 0.34), (sx * 0.42, cy + 0.42, 0.0), rz=sx * -0.25, uv=0.65, bevel=0.04, taper=0.55)
    # halo disc behind head (carved stone with bronze rim)
    cyl(m, STD, 0.86, 0.86, 0.12, center=(0, hy + 0.5, -0.44), rx=PI / 2, seg=24, uv=0.45, col=tint_col(rng, 0.05, cool=0.03))
    cyl(m, BG, 0.92, 0.92, 0.06, center=(0, hy + 0.5, -0.39), rx=PI / 2, seg=24, uv=0.7)
    for k in range(16):
        a = k * PI / 8
        box(m, BG, (0.16, 0.34, 0.05), (math.cos(a) * 1.10, hy + 0.5 + math.sin(a) * 1.10, -0.40), rz=a - PI / 2, uv=0.7, bevel=0.02, taper=0.5)
    # back support slab (stele) from pedestal up the back, so the statue reads from behind
    box(m, WSD, (1.7, 4.4, 0.5), (0, y0 + 2.3, -0.62), uv=0.4, col=tint_col(rng, 0.06, cool=0.04), bevel=0.06, taper=0.9)
    box(m, STD, (1.3, 0.3, 0.34), (0, y0 + 4.62, -0.62), uv=0.45, bevel=0.05, taper=0.7)
    save("statue_guardian", m, MATS)


def build_banners_and_diya():
    rng = random.Random(1515)
    # tall banner pole
    m = G.Mesh("banner")
    ST, BG = MI["wet_stone"], MI["bronze_gold"]
    box(m, ST, (0.8, 0.4, 0.8), (0, 0.2, 0), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    box(m, ST, (0.6, 0.3, 0.6), (0, 0.55, 0), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
    cyl(m, BG, 0.07, 0.045, 8.6, center=(0, 0.6, 0), seg=7, uv=0.8)
    lathe(m, BG, [(0.10, 0.0), (0.17, 0.14), (0.08, 0.40), (0.0, 0.66)], center=(0, 9.2, 0), seg=8, uv=0.8)
    box(m, BG, (1.5, 0.06, 0.06), (0.75, 8.6, 0), uv=0.7)
    # main pennant (teal with ochre band and gold trim, tapering)
    P = [(0.12, 8.56, 0.005), (1.48, 8.56, 0.005), (1.48, 6.6, 0.02), (0.95, 5.3, 0.03), (0.12, 6.4, 0.02)]
    G.add_quad(m, P, uv=[(0, 0.75), (0.7, 0.75), (0.7, 0.35), (0.45, 0.12), (0, 0.2)], mat=MI["cloth_teal"], double=True)
    P2 = [(0.12, 6.4, 0.022), (0.95, 5.3, 0.032), (1.48, 6.6, 0.022), (1.48, 6.25, 0.022), (0.95, 4.95, 0.034), (0.12, 6.05, 0.022)]
    G.add_quad(m, P2, uv=[(0, 0.2), (0.45, 0.0), (0.7, 0.12), (0.7, 0.08), (0.45, -0.04), (0, 0.12)], mat=MI["cloth_ochre"], double=True)
    save("banner", m, MATS)

    # floating diya
    m = G.Mesh("diya")
    lathe(m, MI["temple_stone_red"], [(0.10, 0.0), (0.17, 0.05), (0.19, 0.11), (0.15, 0.12), (0.10, 0.08)], center=(0, 0.0, 0), seg=10, uv=1.0, col=(0.70, 0.42, 0.28))
    lathe(m, MI["lantern_glow"], [(0.07, 0.0), (0.10, 0.08), (0.05, 0.22), (0.0, 0.34)], center=(0, 0.10, 0), seg=7, uv=1.0)
    save("diya", m, MATS)

    # cloth market awning prop (sunshade over water) - small
    m = G.Mesh("market_umbrella")
    WD, WR = MI["wood"], MI["wood_red"]
    cyl(m, WR, 0.07, 0.055, 3.4, center=(0, -1.2, 0), seg=7, uv=0.6, col=tint_col(rng, 0.1))
    for k in range(8):
        a = k * PI / 4
        pts = [(0, 2.30, 0), (math.cos(a) * 2.0, 1.86, math.sin(a) * 2.0)]
        tube(m, WR, [pts[0], pts[1]], [0.035, 0.03], seg=5, uv=0.7)
        # cloth panel per sector
        a0, a1 = a, a + PI / 4
        P = [(0, 2.33, 0), (math.cos(a0) * 2.05, 1.86, math.sin(a0) * 2.05), (math.cos(a1) * 2.05, 1.86, math.sin(a1) * 2.05), (0, 2.33, 0)]
        cl = [MI["cloth_ochre"], MI["cloth_red"], MI["cloth_cream"], MI["cloth_teal"]][k % 4]
        G.add_quad(m, P, uv=[(0.5, 0.9), (0.2, 0.3), (0.8, 0.3), (0.5, 0.9)], mat=cl, double=True)
        Pv = [(math.cos(a0) * 2.05, 1.86, math.sin(a0) * 2.05), (math.cos(a1) * 2.05, 1.86, math.sin(a1) * 2.05),
              (math.cos(a1) * 2.05, 1.62, math.sin(a1) * 2.05), (math.cos(a0) * 2.05, 1.62, math.sin(a0) * 2.05)]
        G.add_quad(m, Pv, uv=[(0.2, 0.3), (0.8, 0.3), (0.8, 0.1), (0.2, 0.1)], mat=cl, double=True)
    # little table & pots underneath
    box(m, WD, (1.3, 0.10, 1.3), (0.5, 1.25, 0.4), uv=0.55, col=tint_col(rng, 0.1), bevel=0.03)
    for (px, pz, r, h) in ((0.3, 0.3, 0.2, 0.5), (0.85, 0.55, 0.16, 0.38)):
        lathe(m, MI["temple_stone_red"], [(r * 0.6, 0.0), (r, h * 0.45), (r * 0.6, h * 0.9), (r * 0.68, h)], center=(px, 1.30, pz), seg=10, uv=0.9, col=(0.72, 0.44, 0.30))
    save("market_umbrella", m, MATS)


if __name__ == "__main__":
    which = sys.argv[1:] or ["waterwheel", "boats", "pots", "crate", "lantern", "brazier", "pillars", "barch", "statue",
                             "village_house_a", "village_house_b", "village_house_c", "watchtower", "shrine_small", "misc"]
    T = {
        "waterwheel": build_waterwheel, "boats": build_boats, "pots": build_pots, "crate": build_crate,
        "lantern": build_lantern_post, "brazier": build_brazier, "pillars": build_pillar_ruin, "barch": build_broken_arch,
        "statue": build_statue_guardian, "village_house_a": build_village_house_a, "village_house_b": build_village_house_b,
        "village_house_c": build_village_house_c, "watchtower": build_watchtower, "shrine_small": build_shrine_small,
        "misc": build_banners_and_diya,
    }
    for n in which:
        T[n]()
