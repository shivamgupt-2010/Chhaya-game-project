#!/usr/bin/env python3
"""Dharagarh architecture builders (part 2): houses, courtyard walls, wayside shrine, ruined stair,
carved door frame, wall creeper (ivy)."""
import os, sys, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G
from propkit import *
from props_arch import corner_noise, glyph_strip, guardian_figure

MATS = std_materials()
RNG = random.Random(42)
PI = math.pi

# ====================================================================== NOTEBOOK HOUSE
def build_house_w():
    m = G.Mesh("house_w")
    rng = random.Random(252)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    WD = MI["wood"]; PV = MI["paving"]; CL = MI["clay"]; CD = MI["clay_dark"]; PP = MI["paper"]
    box(m, PV, (9.0, 0.2, 8.0), (0, 0.0, 0), uv=0.5)
    H = 3.4; T = 0.45
    # ---- walls: core + ashlar faces
    # south (z=+4.0, faces +Z)
    box(m, SD, (9.0, H, T), (0, H / 2, 4.0 - T / 2), uv=0.4)
    ashlar(m, SS, rng, 9.0, H, T, course_h=0.42, block_w=0.95, alt_mi=SR, alt_p=0.10, xform=G.translate(0, 0, 4.0))
    # north (z=-4.0, faces -Z)
    box(m, SD, (9.0, H, T), (0, H / 2, -4.0 + T / 2), uv=0.4)
    ashlar(m, SS, rng, 9.0, H, T, course_h=0.42, block_w=0.95, alt_mi=SR, alt_p=0.10, xform=G.translate(0, 0, -4.0) @ G.rot_y(PI))
    # west (x=-4.5, faces -X)
    box(m, SD, (T, H, 8.0 - 2 * T), (-4.5 + T / 2, H / 2, 0), uv=0.4)
    ashlar(m, SS, rng, 8.0 - 2 * T, H, T, course_h=0.42, block_w=0.95, alt_mi=SR, alt_p=0.10, xform=G.translate(-4.5, 0, 0) @ G.rot_y(-PI / 2))
    # east (x=+4.5, faces +X) with door opening (world z -0.66..0.66, h 2.35)
    box(m, SD, (T, H, 3.3), (4.5 - T / 2, H / 2, -2.28), uv=0.4)
    box(m, SD, (T, H, 3.3), (4.5 - T / 2, H / 2, 2.28), uv=0.4)
    box(m, SD, (T, H - 2.35, 1.3), (4.5 - T / 2, 2.35 + (H - 2.35) / 2, 0), uv=0.4)
    ashlar(m, SS, rng, 8.0, H, T, course_h=0.42, block_w=0.95, alt_mi=SR, alt_p=0.10,
           xform=G.translate(4.5, 0, 0) @ G.rot_y(PI / 2),
           skip_fn=lambda cx, cy: abs(cx) < 0.70 and cy < 2.35)
    # door frame + pendant keystone + small chhajja
    box(m, WD, (0.30, 2.45, 0.22), (4.5, 1.22, -0.74), uv=0.8)
    box(m, WD, (0.30, 2.45, 0.22), (4.5, 1.22, 0.74), uv=0.8)
    box(m, WD, (0.36, 0.26, 1.78), (4.5, 2.47, 0), uv=0.8)
    box(m, SC, (0.42, 0.34, 0.5), (4.56, 2.47, 0), uv=0.6)
    pendant(m, SC, (4.80, 2.78, 0), 0.40, ry=PI / 2, col=(0.96, 0.94, 0.90))
    cornice(m, SC, rng, 2.4, 3.02, depth=0.52, thick=0.16, bracket_step=0.75, xform=G.translate(4.5, 0, 0) @ G.rot_y(PI / 2), front=0.0)
    # windows (south wall + west wall): dark recess + wood frame + shutters + hood
    for wx in (-2.2, 2.0):
        box(m, SD, (1.1, 1.25, 0.12), (wx, 1.95, 4.02), uv=0.6, col=(0.55, 0.53, 0.50))
        box(m, WD, (1.38, 0.12, 0.2), (wx, 2.64, 4.04), uv=0.8)
        box(m, WD, (1.38, 0.12, 0.26), (wx, 1.28, 4.06), uv=0.8)
        box(m, WD, (0.12, 1.34, 0.2), (wx - 0.64, 1.95, 4.04), uv=0.8)
        box(m, WD, (0.12, 1.34, 0.2), (wx + 0.64, 1.95, 4.04), uv=0.8)
        box(m, WD, (0.5, 1.2, 0.08), (wx - 0.94, 1.95, 4.08), ry=0.35, uv=0.8)
        cornice(m, SC, rng, 1.75, 2.76, depth=0.34, thick=0.12, brackets=False, xform=G.translate(wx, 0, 4.0), front=0.0)
    box(m, SD, (0.12, 1.2, 1.0), (-4.52, 1.95, -1.2), uv=0.6, col=(0.55, 0.53, 0.50))
    box(m, WD, (0.2, 0.12, 1.32), (-4.54, 2.62, -1.2), uv=0.8)
    box(m, WD, (0.26, 0.12, 1.32), (-4.56, 1.3, -1.2), uv=0.8)
    box(m, WD, (0.2, 1.3, 0.12), (-4.54, 1.95, -1.78), uv=0.8)
    box(m, WD, (0.2, 1.3, 0.12), (-4.54, 1.95, -0.62), uv=0.8)
    # roof slab + parapet with merlons (SE corner collapsed)
    box(m, SS, (9.7, 0.35, 8.7), (0, H + 0.17, 0), uv=0.35, noise=corner_noise(0.05, 7), col=tint_col(rng, 0.05))
    box(m, SC, (9.8, 0.42, 0.3), (0, H + 0.56, -4.3), uv=0.5, col=tint_col(rng, 0.04))
    box(m, SC, (0.3, 0.42, 8.6), (-4.75, H + 0.56, 0), uv=0.5, col=tint_col(rng, 0.04))
    box(m, SC, (5.4, 0.42, 0.3), (-2.1, H + 0.56, 4.3), uv=0.5, col=tint_col(rng, 0.04))
    box(m, SC, (0.3, 0.42, 5.0), (4.75, H + 0.56, -1.8), uv=0.5, col=tint_col(rng, 0.04))
    merlons(m, SC, rng, 9.6, H + 0.77, step=0.95, w=0.5, h=0.42, d=0.34, xform=G.translate(0, 0, -4.3) @ G.rot_y(PI), front=0.0)
    merlons(m, SC, rng, 9.4, H + 0.77, step=0.95, w=0.5, h=0.42, d=0.34, xform=G.translate(-4.75, 0, 0) @ G.rot_y(-PI / 2), front=0.0)
    merlons(m, SC, rng, 5.2, H + 0.77, step=0.95, w=0.5, h=0.42, d=0.34, xform=G.translate(-2.1, 0, 4.3), front=0.0)
    merlons(m, SC, rng, 4.8, H + 0.77, step=0.95, w=0.5, h=0.42, d=0.34, xform=G.translate(4.75, 0, -1.8) @ G.rot_y(PI / 2), front=0.0)
    # roof beams
    for bx in (-3.6, -1.8, 0.0, 1.8, 3.6):
        box(m, WD, (0.22, 0.22, 9.0), (bx, H - 0.08, 0), uv=0.8)
    # awning over the door
    quad(m, MI["cloth_ochre"], [(4.55, 2.95, -1.5), (6.3, 2.35, -1.5), (6.3, 2.35, 1.5), (4.55, 2.95, 1.5)], double=True)
    box(m, WD, (0.1, 2.3, 0.1), (6.25, 1.2, -1.45), uv=0.8)
    box(m, WD, (0.1, 2.3, 0.1), (6.25, 1.2, 1.45), uv=0.8)
    # interior: table, notebook, shelf, cot
    box(m, WD, (1.7, 0.09, 0.9), (-1.4, 0.86, -1.4), uv=0.8)
    for lx in (-0.75, 0.75):
        for lz in (-0.36, 0.36):
            box(m, WD, (0.09, 0.82, 0.09), (-1.4 + lx, 0.41, -1.4 + lz), uv=0.8)
    box(m, PP, (0.46, 0.05, 0.34), (-1.4, 0.93, -1.4), ry=0.35, uv=1.0)
    box(m, PP, (0.2, 0.03, 0.3), (-1.05, 0.92, -1.25), ry=-0.2, uv=1.0)
    box(m, WD, (2.6, 0.08, 0.4), (-1.0, 1.9, -3.5), uv=0.8)
    box(m, WD, (2.6, 0.08, 0.4), (-1.0, 1.35, -3.5), uv=0.8)
    lathe(m, CL, [(0.12, 0), (0.2, 0.1), (0.22, 0.3), (0.14, 0.42), (0.17, 0.46)], center=(-1.8, 1.94, -3.5), seg=10)
    lathe(m, CD, [(0.1, 0), (0.18, 0.08), (0.2, 0.26), (0.13, 0.36), (0.15, 0.4)], center=(-1.2, 1.94, -3.5), seg=10)
    lathe(m, CL, [(0.14, 0), (0.24, 0.12), (0.25, 0.34), (0.16, 0.46)], center=(-0.5, 1.39, -3.5), seg=10)
    box(m, WD, (0.95, 0.12, 2.0), (2.3, 0.38, -2.5), uv=0.8)
    box(m, MI["cloth_cream"], (0.86, 0.1, 1.85), (2.3, 0.48, -2.5), uv=0.7)
    for lx in (-0.4, 0.4):
        for lz in (-0.9, 0.9):
            box(m, WD, (0.1, 0.36, 0.1), (2.3 + lx, 0.18, -2.5 + lz), uv=0.8)
    # pots outside the door
    lathe(m, CL, [(0.16, 0), (0.26, 0.12), (0.34, 0.38), (0.3, 0.62), (0.16, 0.8), (0.14, 0.92), (0.2, 1.0), (0.17, 1.02)], center=(5.3, 0.1, 1.7), seg=12)
    lathe(m, CD, [(0.14, 0), (0.24, 0.1), (0.28, 0.3), (0.2, 0.46), (0.22, 0.5)], center=(5.0, 0.1, -1.9), seg=12)
    # rubble from the collapsed corner
    for i in range(6):
        blob(m, SS, (3.6 + rng.uniform(-0.9, 0.9), 3.72 + rng.uniform(-0.1, 0.15), 3.5 + rng.uniform(-0.9, 0.9)), rng.uniform(0.25, 0.5), seed=80 + i, squash=(1.2, 0.65, 1), uv=0.5)
    save("house_w", m, MATS)

# ====================================================================== DEVAN'S SHELTER
def build_shelter_e():
    m = G.Mesh("shelter_e")
    rng = random.Random(262)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]
    WD = MI["wood"]; CB = MI["cobble"]; CL = MI["clay"]; CD = MI["clay_dark"]
    box(m, CB, (8.0, 0.16, 7.0), (0, 0.0, 0), uv=0.5)
    # back wall (east, +X)
    box(m, SD, (0.45, 2.8, 7.0), (3.78, 1.4, 0), uv=0.4)
    ashlar(m, SS, rng, 7.0, 2.8, 0.45, course_h=0.40, block_w=0.9, alt_mi=SR, alt_p=0.10, xform=G.translate(3.78, 0, 0) @ G.rot_y(PI / 2))
    box(m, SC, (0.62, 0.14, 7.1), (3.78, 2.86, 0), uv=0.5, col=tint_col(rng, 0.04))
    # north/south walls
    box(m, SD, (3.7, 2.3, 0.45), (2.0, 1.15, -3.28), uv=0.4)
    ashlar(m, SS, rng, 3.7, 2.3, 0.45, course_h=0.40, block_w=0.9, alt_mi=SR, alt_p=0.10, xform=G.translate(2.0, 0, -3.28) @ G.rot_y(PI))
    box(m, SD, (3.7, 2.3, 0.45), (2.0, 1.15, 3.28), uv=0.4)
    ashlar(m, SS, rng, 3.7, 2.3, 0.45, course_h=0.40, block_w=0.9, alt_mi=SR, alt_p=0.10, xform=G.translate(2.0, 0, 3.28))
    box(m, SC, (3.8, 0.14, 0.62), (2.0, 2.36, 3.28), uv=0.5, col=tint_col(rng, 0.04))
    box(m, SC, (3.8, 0.14, 0.62), (2.0, 2.36, -3.28), uv=0.5, col=tint_col(rng, 0.04))
    # posts
    for px, pz in ((-3.8, -3.2), (-3.8, 3.2), (-0.2, -3.2), (-0.2, 3.2)):
        box(m, WD, (0.2, 3.0, 0.2), (px, 1.5, pz), uv=0.8)
        box(m, WD, (0.34, 0.12, 0.34), (px, 2.95, pz), uv=0.8)
        box(m, SC, (0.42, 0.22, 0.42), (px, 0.11, pz), uv=0.6)
    # awning: sagging cloth grid (3 x 2 quads)
    xs = [-4.25, -1.6, 1.2, 4.0]
    zs = [-3.6, 0.0, 3.6]
    def ay(x, z):
        return 3.05 - 0.22 * (1 - ((x + 0.1) / 4.2) ** 2) - 0.12 * (1 - (z / 3.6) ** 2)
    for i in range(3):
        for j in range(2):
            c = [(xs[i], ay(xs[i], zs[j]), zs[j]), (xs[i + 1], ay(xs[i + 1], zs[j]), zs[j]),
                 (xs[i + 1], ay(xs[i + 1], zs[j + 1]), zs[j + 1]), (xs[i], ay(xs[i], zs[j + 1]), zs[j + 1])]
            quad(m, MI["cloth_cream"] if (i + j) % 2 == 0 else MI["cloth_red"], [c[0], c[3], c[2], c[1]], double=True)
    for k, z in enumerate((-2.8, -1.7, -0.5, 0.7, 1.9, 2.9)):
        quad(m, MI["cloth_indigo"] if k % 2 else MI["cloth_ochre"], [(-4.25, 2.75, z - 0.22), (-4.25, 2.75, z + 0.22), (-4.3, 1.55, z + 0.22), (-4.3, 1.55, z - 0.22)], double=True)
    # cot
    box(m, WD, (0.95, 0.12, 2.0), (2.6, 0.38, -1.9), uv=0.8)
    box(m, MI["cloth_ochre"], (0.86, 0.1, 1.85), (2.6, 0.48, -1.9), uv=0.7)
    for lx in (-0.4, 0.4):
        for lz in (-0.9, 0.9):
            box(m, WD, (0.1, 0.36, 0.1), (2.6 + lx, 0.18, -1.9 + lz), uv=0.8)
    # fire pit
    for k in range(9):
        a = k * math.pi * 2 / 9
        blob(m, SD, (-1.3 + math.cos(a) * 0.62, 0.12, 0.6 + math.sin(a) * 0.62), 0.17, seed=90 + k, squash=(1, 0.7, 1), uv=0.8)
    for k in range(5):
        blob(m, MI["coal"], (-1.3 + rng.uniform(-0.25, 0.25), 0.1, 0.6 + rng.uniform(-0.25, 0.25)), 0.11, seed=95 + k, uv=1.0)
    for k in range(3):
        a = k * math.pi * 2 / 3 + 0.4
        tube(m, MI["iron"], [(-1.3 + math.cos(a) * 0.55, 0.1, 0.6 + math.sin(a) * 0.55), (-1.3 + math.cos(a) * 0.08, 1.55, 0.6 + math.sin(a) * 0.08)], [0.035, 0.03], seg=5)
    lathe(m, CD, [(0.1, 0), (0.22, 0.08), (0.26, 0.24), (0.2, 0.36), (0.22, 0.4)], center=(-1.3, 0.72, 0.6), seg=12)
    # pots by the back wall
    lathe(m, CL, [(0.16, 0), (0.26, 0.12), (0.34, 0.38), (0.3, 0.62), (0.16, 0.8), (0.14, 0.92), (0.2, 1.0), (0.17, 1.02)], center=(3.2, 0.08, 2.3), seg=12)
    lathe(m, CD, [(0.14, 0), (0.24, 0.1), (0.28, 0.3), (0.2, 0.46), (0.22, 0.5)], center=(3.25, 0.08, 1.5), seg=12)
    lathe(m, CL, [(0.12, 0), (0.3, 0.1), (0.36, 0.26), (0.33, 0.28)], center=(3.1, 0.08, 0.85), seg=12)
    # shelf + scrolls
    box(m, WD, (0.35, 0.07, 2.2), (3.45, 1.7, -1.4), uv=0.8)
    for k in range(3):
        box(m, MI["paper"], (0.14, 0.14, 0.5), (3.45, 1.81, -2.1 + k * 0.55), ry=rng.uniform(-0.2, 0.2), uv=1.0)
    save("shelter_e", m, MATS)

# ====================================================================== COURTYARD WALLS
def build_court_wall():
    m = G.Mesh("court_wall")
    rng = random.Random(404)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]; PV = MI["paving"]
    hx, hz = 8.5, 6.5
    T = 0.52
    H = 2.6
    def broken(seed):
        def fn(x):
            h = H
            for k in range(3):
                c = math.sin(seed * 12.9 + k * 7.3) * (hx - 2.0)
                w = 0.9 + 0.5 * abs(math.sin(seed * 3.1 + k))
                h -= (0.55 + 0.45 * abs(math.sin(seed * 5.7 + k * 2.1))) * max(0.0, 1.0 - abs(x - c) / w)
            return h
        return fn
    def wall(length, xform, seed, skip_fn=None):
        tf = broken(seed)
        ashlar(m, SS, rng, length, H, T, course_h=0.45, block_w=1.1, alt_mi=SR, alt_p=0.12, xform=xform, top_fn=tf, skip_fn=skip_fn)
        # coping stones following the broken top
        n = int(length / 1.25)
        tmp = G.Mesh("c")
        for i in range(n):
            cx = -length / 2 + (i + 0.5) * length / n
            if skip_fn is not None and skip_fn(cx, 1.0):
                continue
            th = tf(cx)
            box(tmp, SC, (length / n - 0.03, 0.16, T + 0.16), (cx, th + 0.06, -T / 2), uv=0.5, col=tint_col(rng, 0.06))
        m.add_mesh(tmp, xform=xform)
    wall(2 * hx, G.translate(0, 0, hz), 1.0)
    wall(2 * hx, G.translate(0, 0, -hz) @ G.rot_y(PI), 2.0)
    wall(2 * hz, G.translate(-hx, 0, 0) @ G.rot_y(-PI / 2), 3.0)
    wall(2 * hz, G.translate(hx, 0, 0) @ G.rot_y(PI / 2), 4.0, skip_fn=lambda cx, cy: abs(cx) < 1.95 and cy < 3.0)
    # gate posts + lintel + pendants
    for sz in (-1.95, 1.95):
        box(m, SC, (0.86, 3.1, 0.86), (hx, 1.55, sz), uv=0.45, noise=corner_noise(0.04, sz), col=tint_col(rng, 0.05))
        box(m, SC, (1.08, 0.28, 1.08), (hx, 3.22, sz), uv=0.5)
        pendant(m, SC, (hx + 0.46, 3.30, sz), 0.42, ry=PI / 2, col=(0.96, 0.94, 0.90))
    box(m, SC, (0.72, 0.55, 4.9), (hx, 3.05, 0), uv=0.45, noise=corner_noise(0.04, 7))
    box(m, SC, (0.98, 0.22, 5.4), (hx, 3.42, 0), uv=0.5)
    pendant(m, SC, (hx + 0.40, 3.22, 0), 0.52, ry=PI / 2, col=(0.96, 0.94, 0.90))
    # corner posts
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(m, SC, (0.88, 3.0, 0.88), (sx * hx, 1.5, sz * hz), uv=0.45, col=tint_col(rng, 0.05))
            box(m, SC, (1.06, 0.24, 1.06), (sx * hx, 3.1, sz * hz), uv=0.5)
    # interior paving patch + low platform
    box(m, PV, (4.2, 0.22, 4.2), (0, 0.05, 0), uv=0.5)
    # rubble
    for i in range(8):
        blob(m, SS, (rng.uniform(-hx + 1, hx - 1), 0.15, rng.choice([-1, 1]) * rng.uniform(hz - 0.9, hz - 0.2)), rng.uniform(0.18, 0.4), seed=110 + i, squash=(1, 0.6, 1), uv=0.6)
    save("court_wall", m, MATS)

# ====================================================================== WAYSIDE SHRINE (new)
def build_shrine():
    m = G.Mesh("shrine")
    rng = random.Random(515)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]; MS = MI["rock_moss"]
    box(m, SC, (3.7, 0.30, 3.7), (0, 0.15, 0), uv=0.45, noise=corner_noise(0.04, 1), col=tint_col(rng, 0.05))
    box(m, SS, (3.2, 0.30, 3.2), (0, 0.45, 0), uv=0.45, noise=corner_noise(0.04, 2), col=tint_col(rng, 0.05))
    box(m, SC, (2.9, 0.24, 2.9), (0, 0.72, 0), uv=0.45, col=tint_col(rng, 0.05))
    # back wall + niche + figure
    box(m, SD, (2.0, 2.3, 0.26), (0, 1.95, -0.98), uv=0.45, noise=corner_noise(0.04, 3))
    ashlar(m, SS, rng, 2.0, 2.3, 0.26, course_h=0.4, block_w=0.8, alt_mi=SR, alt_p=0.1, xform=G.translate(0, 0, -0.85))
    niche(m, SC, SD, (0, 1.15, -0.85), 1.05, 1.5, depth=0.22, arch=True)
    guardian_figure(m, SC, (0, 1.2, -1.02), s=0.52, col=(0.92, 0.90, 0.86))
    pendant(m, SC, (0, 2.55, -0.80), 0.46, col=(0.96, 0.94, 0.90))
    # pillars (front-right broken)
    for sx in (-1, 1):
        for sz in (-1, 1):
            broken = (sx == 1 and sz == 1)
            pillar(m, SS, SC, sx * 1.0, sz * 1.0, 2.35, r=0.19, seg=8, broken=broken, rng=rng, y0=0.84, uv=0.7)
    # beams + dome + finial
    for sz in (-1, 1):
        box(m, SC, (2.5, 0.24, 0.28), (0, 3.30, sz * 1.0), uv=0.6, col=tint_col(rng, 0.04))
    for sx in (-1, 1):
        box(m, SC, (0.28, 0.24, 2.2), (sx * 1.0, 3.30, 0), uv=0.6, col=tint_col(rng, 0.04))
    lathe(m, SC, [(2.05, 0.0), (2.05, 0.18), (1.82, 0.36), (1.48, 0.72), (1.0, 1.08), (0.52, 1.34), (0.17, 1.48), (0.0, 1.54)],
          center=(0, 3.44, 0), seg=16, uv=0.55)
    cyl(m, SC, 0.08, 0.05, 0.42, center=(0, 4.98, 0), seg=8, uv=0.8)
    blob(m, SC, (0, 5.46, 0), 0.14, seed=51, rough=0.05, seg=8, rings=5, uv=0.8)
    # hanging pendant at the front
    pendant(m, SC, (0, 2.86, 1.06), 0.52, col=(0.98, 0.95, 0.90))
    glyph_strip(m, (0, 2.42, 1.04), 0.6, 0.04, 0.04)
    # moss + rubble
    for i in range(4):
        blob(m, MS, (rng.uniform(-1.2, 1.2), 3.50 + rng.uniform(0.0, 0.25), rng.uniform(-1.0, 1.0)), rng.uniform(0.35, 0.7), seed=520 + i, squash=(1.2, 0.2, 1.0), rough=0.3, seg=9, rings=6, uv=0.4)
    for i in range(5):
        blob(m, SS, (rng.uniform(-1.8, 1.8), 0.12, rng.uniform(1.2, 2.2)), rng.uniform(0.14, 0.3), seed=530 + i, squash=(1.2, 0.6, 1.0), uv=0.6)
    save("shrine", m, MATS)

# ====================================================================== RUINED STAIRCASE (new)
def build_stair_ruin():
    m = G.Mesh("stair_ruin")
    rng = random.Random(606)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SR = MI["sandstone_red"]; SC = MI["sandstone_carved"]; PV = MI["paving"]
    n = 7
    for k in range(n):
        h = 0.32 * (k + 1)
        box(m, PV if k % 2 else SC, (2.5, h, 0.54), (0, h / 2, 1.55 - k * 0.52), uv=0.5, noise=corner_noise(0.025, k), col=tint_col(rng, 0.06))
    box(m, PV, (2.6, 2.24, 1.3), (0, 1.12, -2.25), uv=0.45, noise=corner_noise(0.03, 9), col=tint_col(rng, 0.05))
    # side walls with broken tops
    for side in (-1, 1):
        def tf(x, side=side):
            return 2.9 - 0.9 * max(0.0, 1.0 - abs(x - side * 0.6) / 1.3) - 0.5 * max(0.0, 1.0 - abs(x + side * 1.2) / 0.8)
        ashlar(m, SS, rng, 4.6, 2.9, 0.55, course_h=0.45, block_w=1.0, alt_mi=SR, alt_p=0.12,
               xform=G.translate(side * 1.55, 0, -0.1) @ G.rot_y(side * PI / 2), top_fn=tf)
        box(m, SD, (0.5, 2.6, 4.4), (side * 1.55, 1.3, -0.1), uv=0.4)
        # newel post
        box(m, SC, (0.72, 1.5, 0.72), (side * 1.55, 0.75, 2.05), uv=0.5, col=tint_col(rng, 0.05))
        box(m, SC, (0.86, 0.2, 0.86), (side * 1.55, 1.58, 2.05), uv=0.5)
        pendant(m, SC, (side * 1.55, 1.98, 2.42), 0.38, col=(0.96, 0.94, 0.90))
    for i in range(7):
        blob(m, SS, (rng.uniform(-2.2, 2.2), 0.16, rng.uniform(-2.6, 2.4)), rng.uniform(0.16, 0.36), seed=610 + i, squash=(1.2, 0.65, 1.0), uv=0.5)
    save("stair_ruin", m, MATS)

# ====================================================================== CARVED DOOR FRAME (new)
def build_door_frame():
    m = G.Mesh("door_frame")
    rng = random.Random(707)
    SS = MI["sandstone"]; SD = MI["sandstone_dark"]; SC = MI["sandstone_carved"]; WD = MI["wood"]
    for sx in (-1, 1):
        box(m, SC, (0.62, 0.30, 0.72), (sx * 1.15, 0.15, 0), uv=0.5, col=tint_col(rng, 0.05))
        box(m, SC, (0.44, 2.95, 0.52), (sx * 1.15, 1.75, 0), uv=0.5, noise=corner_noise(0.03, sx + 1), col=tint_col(rng, 0.05))
        box(m, SC, (0.56, 0.16, 0.62), (sx * 1.15, 2.25, 0), uv=0.5)
        box(m, SC, (0.56, 0.16, 0.62), (sx * 1.15, 3.05, 0), uv=0.5)
    box(m, SC, (3.2, 0.52, 0.64), (0, 3.42, 0), uv=0.5, noise=corner_noise(0.03, 5), col=tint_col(rng, 0.05))
    cornice(m, SC, rng, 3.6, 3.68, depth=0.42, thick=0.16, bracket_step=0.8, xform=G.translate(0, 0, 0.32), front=0.0)
    pendant(m, SC, (0, 3.44, 0.38), 0.56, col=(0.98, 0.95, 0.90))
    box(m, WD, (2.1, 2.9, 0.10), (0, 1.6, -0.12), uv=0.8)   # dark timber door leaf behind
    box(m, MI["paving"], (2.4, 0.16, 0.8), (0, 0.08, 0.1), uv=0.5)
    for i in range(4):
        blob(m, SS, (rng.uniform(-1.6, 1.6), 3.86 + rng.uniform(0, 0.1), rng.uniform(-0.2, 0.2)), rng.uniform(0.14, 0.26), seed=710 + i, squash=(1.2, 0.7, 1.0), uv=0.5)
    save("door_frame", m, MATS)

# ====================================================================== WALL CREEPER / IVY (new)
def build_ivy():
    m = G.Mesh("ivy")
    rng = random.Random(808)
    BK = MI["bark"]; LF = MI["leaf_banyan"]
    # woody climbers clinging to masonry: thin green-brown stems with dense small leaves, 2-3.5 m tall
    for i in range(8):
        x0 = -1.55 + i * 0.44 + rng.uniform(-0.12, 0.12)
        top = rng.uniform(2.1, 3.6)
        lean = rng.uniform(-0.55, 0.55)
        ctl = [(x0, 0.02, 0.07), (x0 + lean * 0.3 + rng.uniform(-0.2, 0.2), top * 0.33, 0.10),
               (x0 + lean * 0.7 + rng.uniform(-0.25, 0.25), top * 0.68, 0.09), (x0 + lean, top, 0.06)]
        pts = catmull(ctl, 16)
        tube(m, BK, pts, np.linspace(0.042, 0.010, 16), seg=5, uv=0.5, col=(0.40, 0.44, 0.26))
        for k in range(7):
            p = pts[rng.randint(2, 15)]
            w = rng.uniform(0.55, 0.95)
            card(m, LF, (p[0] + rng.uniform(-0.48, 0.48), p[1] - w * 0.3 + rng.uniform(-0.1, 0.22), p[2] + 0.10 + rng.uniform(-0.03, 0.03)),
                 w, w, yaw=rng.uniform(-0.9, 0.9), tilt=rng.uniform(-0.9, 0.9), uv=cell_uv(rng.randint(0, 3)), bend=rng.uniform(-0.25, 0.25))
    save("ivy", m, MATS)
