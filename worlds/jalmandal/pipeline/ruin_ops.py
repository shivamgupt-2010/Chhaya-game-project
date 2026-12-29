#!/usr/bin/env python3
"""Procedural ruin, decay & weathering helpers for Jalmandal's abandoned Hindu sacred kingdom."""
import math
import numpy as np
import glb as G
from propkit import MI, box, cyl, tube, tint_col, blob

PI = math.pi


def broken_wall(m, mi, rng, x0, z0, x1, z1, y0, h, thick=0.9, decay=0.45, uv=0.45):
    """Ashlar wall with noise-stepped broken top courses, missing cap stones & rubble base."""
    dx, dz = x1 - x0, z1 - z0
    ln = math.hypot(dx, dz)
    if ln < 0.4:
        return
    ry = -math.atan2(dz, dx)
    nx = max(2, int(round(ln / 1.4)))
    ch = 0.68
    ny = max(1, int(round(h / ch)))
    for i in range(nx):
        u = (i + 0.5) / nx
        # erode height toward ends and random breaches
        edge = math.sin(u * PI)
        drop = decay * rng.uniform(0.0, 1.0) * (1.35 - 0.55 * edge)
        local_ny = max(1, int(round(ny * max(0.22, 1.0 - drop))))
        if rng.random() < decay * 0.22 and 0 < i < nx - 1:
            local_ny = max(0, local_ny - 2)
        bw = ln / nx
        bx = x0 + dx * u
        bz = z0 + dz * u
        for j in range(local_ny):
            if j == local_ny - 1 and rng.random() < decay * 0.4:
                continue
            by = y0 + (j + 0.5) * ch
            tlt = rng.uniform(-0.05, 0.05) * decay
            box(
                m, mi,
                (bw * rng.uniform(0.92, 1.03), ch * rng.uniform(0.92, 1.0), thick * rng.uniform(0.95, 1.06)),
                (bx + rng.uniform(-0.05, 0.05), by, bz + rng.uniform(-0.05, 0.05)),
                ry=ry + tlt, uv=uv, col=tint_col(rng, 0.08, cool=0.05), bevel=0.04,
            )


def fallen_rubble(m, mi, rng, cx, y0, cz, radius=4.0, count=14, scale=1.0, mi_moss=None):
    """Natural apron of fallen ashlar chunks, broken stones & mossy slabs blending walls into ground."""
    for k in range(count):
        a = rng.uniform(0, 2 * PI)
        rr = rng.uniform(0.25, radius)
        sx = rng.uniform(0.45, 1.35) * scale
        sy = rng.uniform(0.28, 0.72) * scale
        sz = rng.uniform(0.40, 1.15) * scale
        px = cx + math.cos(a) * rr
        pz = cz + math.sin(a) * rr
        mat = mi_moss if (mi_moss is not None and k % 3 == 0) else mi
        if k % 4 == 0:
            blob(m, mat, (px, y0 + sy * 0.25, pz), max(sx, sz) * 0.48, seed=rng.randint(1, 999),
                 squash=(1.0, 0.55, rng.uniform(0.7, 1.2)), rough=0.22, seg=7, rings=5, uv=0.55)
        else:
            box(m, mat, (sx, sy, sz), (px, y0 + sy * 0.30, pz),
                ry=rng.uniform(0, PI), rx=rng.uniform(-0.22, 0.22), rz=rng.uniform(-0.22, 0.22),
                uv=0.5, col=tint_col(rng, 0.09, cool=0.06), bevel=0.05)


def cracked_pillar(m, mi, mi_dark, rng, cx, y0, cz, r=0.55, h=5.5, broken=True, tilt=(0.0, 0.0)):
    """Carved Indian temple pillar with optional broken jagged top, base plinth & subsidence tilt."""
    tmp = G.Mesh("cp")
    box(tmp, mi_dark, (r * 2.8, 0.52, r * 2.8), (0, 0.26, 0), uv=0.45, bevel=0.05)
    box(tmp, mi, (r * 2.25, 0.34, r * 2.25), (0, 0.69, 0), uv=0.45, bevel=0.04)
    shaft_h = h * (rng.uniform(0.42, 0.82) if broken else 0.88)
    cyl(tmp, mi, r * 1.05, r * 0.88, shaft_h, center=(0, 0.85, 0), seg=10, uv=0.5, col=tint_col(rng, 0.08, cool=0.05))
    # decorative collar band
    if shaft_h > 1.8:
        cyl(tmp, mi_dark, r * 1.12, r * 1.12, 0.28, center=(0, 0.85 + shaft_h * 0.55, 0), seg=10, uv=0.5)
    if not broken:
        box(tmp, mi_dark, (r * 2.7, 0.42, r * 2.7), (0, 0.85 + shaft_h + 0.21, 0), uv=0.45, bevel=0.05)
        box(tmp, mi, (r * 3.1, 0.24, r * 3.1), (0, 0.85 + shaft_h + 0.54, 0), uv=0.45, bevel=0.04)
    else:
        # jagged broken crown stone
        box(tmp, mi_dark, (r * 1.4, 0.38, r * 1.2), (rng.uniform(-0.1, 0.1), 0.85 + shaft_h + 0.1, rng.uniform(-0.1, 0.1)),
            ry=rng.uniform(0, PI), rx=rng.uniform(-0.2, 0.2), uv=0.55, bevel=0.04)
    xf = G.translate(cx, y0, cz) @ G.rot_x(tilt[0]) @ G.rot_z(tilt[1])
    m.add_mesh(tmp, xform=xf)


def ruined_arch(m, mi, mi_dark, rng, cx, y0, cz, span=5.4, h=5.8, thick=1.1, ry=0.0, collapsed_side=0, moss_mi=None):
    """Corbelled Hindu arch; collapsed_side in (-1, 0, 1) leaves one haunch shattered."""
    tmp = G.Mesh("ra")
    hw = span * 0.5
    for side in (-1, 1):
        ph = h * 0.62 if side != collapsed_side else h * rng.uniform(0.32, 0.56)
        box(tmp, mi_dark, (thick * 1.45, 0.65, thick * 1.45), (side * hw, 0.32, 0), uv=0.45, bevel=0.05)
        box(tmp, mi, (thick * 1.15, ph, thick * 1.15), (side * hw, 0.65 + ph * 0.5, 0), uv=0.45,
            col=tint_col(rng, 0.08, cool=0.05), bevel=0.04)
    n_seg = 12
    for i in range(n_seg):
        u = i / (n_seg - 1)
        if collapsed_side < 0 and u < 0.42:
            continue
        if collapsed_side > 0 and u > 0.58:
            continue
        if collapsed_side == 0 and abs(u - 0.5) < 0.08 and rng.random() < 0.35:
            continue
        ang = PI * u
        ax = math.cos(ang) * hw
        ay = h * 0.62 + 0.55 + math.sin(ang) * (h * 0.42)
        box(tmp, moss_mi if (moss_mi and i % 4 == 0) else mi,
            (thick * 0.92, thick * 0.62, thick * 1.18),
            (ax, ay, 0), rz=ang - PI * 0.5 + rng.uniform(-0.04, 0.04), uv=0.5, bevel=0.04)
    m.add_mesh(tmp, xform=G.translate(cx, y0, cz) @ G.rot_y(ry))


def rotting_plank_bridge(m, mi_wood, mi_rope, rng, x0, y0, z0, x1, y1, z1, width=2.8):
    """Weathered crooked timber plank bridge spanning collapsed stone causeway bays."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    ln = math.hypot(dx, dz)
    ry = -math.atan2(dz, dx)
    n = max(4, int(ln / 0.68))
    for i in range(n):
        u = (i + 0.5) / n
        if rng.random() < 0.09:
            continue  # missing plank gap for natural decay
        px = x0 + dx * u
        pz = z0 + dz * u
        py = y0 + dy * u - 0.18 * math.sin(u * PI)  # slight sag
        box(m, mi_wood, (0.48, 0.11, width * rng.uniform(0.92, 1.08)),
            (px, py + rng.uniform(-0.03, 0.03), pz),
            ry=ry + rng.uniform(-0.08, 0.08), rx=rng.uniform(-0.04, 0.04),
            uv=0.6, col=tint_col(rng, 0.10, cool=0.04), bevel=0.02)
    # sagging rope handrails
    for side in (-1, 1):
        ox = -math.sin(-ry) * (width * 0.46) * side
        oz = math.cos(-ry) * (width * 0.46) * side
        pts = []
        for k in range(7):
            u = k / 6.0
            pts.append((x0 + dx * u + ox, y0 + dy * u + 1.05 - 0.34 * math.sin(u * PI), z0 + dz * u + oz))
        tube(m, mi_rope, pts, [0.055] * len(pts), seg=6, uv=0.8)
        for u in (0.04, 0.5, 0.96):
            px, pz, py = x0 + dx * u + ox, z0 + dz * u + oz, y0 + dy * u
            cyl(m, mi_wood, 0.09, 0.075, 1.35, center=(px, py - 0.25, pz), seg=6, uv=0.7)


def hanging_roots(m, mi_bark, rng, cx, y_top, cz, width=3.2, drop=5.5, count=7):
    """Draped aerial banyan roots gripping broken stone arches & cliff statues."""
    for i in range(count):
        rx = cx + rng.uniform(-width * 0.5, width * 0.5)
        rz = cz + rng.uniform(-0.6, 0.6)
        len_ = drop * rng.uniform(0.45, 1.05)
        pts = []
        rads = []
        for k in range(5):
            u = k / 4.0
            pts.append((rx + math.sin(u * 3.8 + i) * 0.24, y_top - len_ * u, rz + math.cos(u * 2.9 + i * 2) * 0.18))
            rads.append(rng.uniform(0.08, 0.17) * (1.0 - 0.68 * u))
        tube(m, mi_bark, pts, rads, seg=6, uv=0.8)
