#!/usr/bin/env python3
"""Jalmandal architectural helpers shared by the landmark builders."""
import math, random
import numpy as np
import glb as G
import propkit as K
from propkit import (box, cyl, tube, quad, lathe, blob, card, cell_uv, tint_col, ashlar, arch_ring, cornice,
                     merlons, niche, pillar, dome, chhatri, shikhara, jharokha, wall_with_arches, lantern, xf)
PI = math.pi


def balustrade(mesh, mi, rng, x0, z0, x1, z1, y, h=0.92, thick=0.34, post_step=2.6, skip=None, cap=True, rail_mi=None, post_mi=None):
    """Stone balustrade along segment (x0,z0)->(x1,z1) at base height y. skip(t), t in 0..1, leaves a gap."""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.3:
        return mesh
    ang = math.atan2(-dz, dx)
    tmp = G.Mesh("bal")
    rm = rail_mi if rail_mi is not None else mi
    pm = post_mi if post_mi is not None else mi
    cuts = [0.0, 1.0]
    if skip is not None:
        n = 48
        for i in range(1, n):
            a, b = (i - 1) / n, i / n
            if bool(skip(a)) != bool(skip(b)):
                cuts.append((a + b) * 0.5)
        cuts = sorted(set(round(c, 3) for c in cuts))
    for i in range(len(cuts) - 1):
        ta, tb = cuts[i], cuts[i + 1]
        tm = (ta + tb) * 0.5
        if skip is not None and skip(tm):
            continue
        xa, xb = -L / 2 + ta * L, -L / 2 + tb * L
        ln = xb - xa
        if ln < 0.25:
            continue
        cx = (xa + xb) * 0.5
        box(tmp, mi, (ln, 0.26, thick + 0.10), (cx, 0.13, 0), uv=0.45, col=tint_col(rng, 0.07, cool=0.03), bevel=0.03)
        box(tmp, rm, (ln, h * 0.60, thick * 0.62), (cx, 0.26 + h * 0.30, 0), uv=0.45, col=tint_col(rng, 0.08, cool=0.03), bevel=0.025)
        if cap:
            box(tmp, pm, (ln, 0.14, thick + 0.06), (cx, 0.26 + h * 0.60 + 0.07, 0), uv=0.5, col=tint_col(rng, 0.06), bevel=0.03)
        # little pierced panels: darker inset blocks to read as jali screens
        np_ = max(1, int(round(ln / 1.15)))
        for k in range(np_):
            px = xa + (k + 0.5) * ln / np_
            box(tmp, pm, (ln / np_ * 0.42, h * 0.28, thick * 0.70), (px, 0.26 + h * 0.30, 0), uv=0.7, col=(0.22, 0.26, 0.27))
    # posts
    n = max(1, int(round(L / post_step)))
    for i in range(n + 1):
        t = i / n
        if skip is not None and skip(min(0.999, max(0.001, t))):
            continue
        px = -L / 2 + t * L
        c = tint_col(rng, 0.07, cool=0.03)
        box(tmp, pm, (0.46, h + 0.46, 0.46), (px, (h + 0.46) * 0.5, 0), uv=0.5, col=c, bevel=0.04)
        box(tmp, rm, (0.58, 0.12, 0.58), (px, h + 0.52, 0), uv=0.5, col=c, bevel=0.035)
        box(tmp, pm, (0.36, 0.22, 0.36), (px, h + 0.68, 0), uv=0.5, col=c, bevel=0.05, taper=0.6)
    mesh.add_mesh(tmp, xform=G.translate((x0 + x1) * 0.5, y, (z0 + z1) * 0.5) @ G.rot_y(ang))
    return mesh


def platform(mesh, cx, cz, hx, hz, y_top, down, mi_side, mi_top, rng, wall_t=0.8, course_h=0.58, block_w=1.5,
             top_slab=0.28, cool=0.05, rim_mi=None, sides="snwe", top=True, tint=0.08, uv_top=0.30, col_top=None,
             alt_mi=None):
    """Rectangular stone platform / quay: ashlar retaining walls + paving slab. y_top = walking surface."""
    L_z = 2 * hz - 2 * wall_t
    if "s" in sides:
        ashlar(mesh, mi_side, rng, 2 * hx, down, wall_t, course_h=course_h, block_w=block_w, base_y=-down,
               xform=G.translate(cx, y_top, cz + hz), cool=cool, tint=tint, alt_mi=alt_mi)
    if "n" in sides:
        ashlar(mesh, mi_side, rng, 2 * hx, down, wall_t, course_h=course_h, block_w=block_w, base_y=-down,
               xform=G.translate(cx, y_top, cz - hz) @ G.rot_y(PI), cool=cool, tint=tint, alt_mi=alt_mi)
    if "e" in sides:
        ashlar(mesh, mi_side, rng, L_z, down, wall_t, course_h=course_h, block_w=block_w, base_y=-down,
               xform=G.translate(cx + hx, y_top, cz) @ G.rot_y(PI / 2), cool=cool, tint=tint, alt_mi=alt_mi)
    if "w" in sides:
        ashlar(mesh, mi_side, rng, L_z, down, wall_t, course_h=course_h, block_w=block_w, base_y=-down,
               xform=G.translate(cx - hx, y_top, cz) @ G.rot_y(-PI / 2), cool=cool, tint=tint, alt_mi=alt_mi)
    if top:
        box(mesh, mi_top, (2 * hx - 0.02, top_slab, 2 * hz - 0.02), (cx, y_top - top_slab * 0.5, cz), uv=uv_top,
            col=col_top or (0.92, 0.95, 0.97), bevel=0.03)
        if rim_mi is not None:
            fw = 0.42
            for (sz, zz) in ((1, cz + hz - fw * 0.5), (-1, cz - hz + fw * 0.5)):
                box(mesh, rim_mi, (2 * hx, 0.16, fw), (cx, y_top + 0.06, zz), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.035)
            for (sx, xx) in ((1, cx + hx - fw * 0.5), (-1, cx - hx + fw * 0.5)):
                box(mesh, rim_mi, (fw, 0.16, 2 * hz - 2 * fw), (xx, y_top + 0.06, cz), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.035)
    return mesh


def pier(mesh, mi, rng, x, z, w, d, y_bot, y_top, course_h=0.55, block_w=1.0, cutwater=True, cool=0.05):
    """Square masonry pier (w along x, d along z) from y_bot to y_top with optional pointed cutwaters."""
    h = y_top - y_bot
    cx, cz = x, z
    ashlar(mesh, mi, rng, w, h, 0.5, course_h=course_h, block_w=block_w, base_y=-h, xform=G.translate(cx, y_top, cz + d / 2), cool=cool)
    ashlar(mesh, mi, rng, w, h, 0.5, course_h=course_h, block_w=block_w, base_y=-h, xform=G.translate(cx, y_top, cz - d / 2) @ G.rot_y(PI), cool=cool)
    ashlar(mesh, mi, rng, d - 0.9, h, 0.5, course_h=course_h, block_w=block_w, base_y=-h, xform=G.translate(cx + w / 2, y_top, cz) @ G.rot_y(PI / 2), cool=cool)
    ashlar(mesh, mi, rng, d - 0.9, h, 0.5, course_h=course_h, block_w=block_w, base_y=-h, xform=G.translate(cx - w / 2, y_top, cz) @ G.rot_y(-PI / 2), cool=cool)
    if cutwater:
        for sx in (-1, 1):
            box(mesh, mi, (w * 0.72, h, d * 0.72), (cx + sx * w * 0.40, (y_bot + y_top) * 0.5, cz), ry=PI / 4, uv=0.45,
                col=tint_col(rng, 0.07, cool=cool), bevel=0.05)
        # cap slab
        box(mesh, mi, (w + 0.3, 0.26, d + 0.3), (cx, y_top - 0.05, cz), uv=0.45, col=tint_col(rng, 0.05, cool=0.03), bevel=0.04)
    return mesh


def arch_curve_ring(mesh, mi, rng, cx, y0, z, half, rise, depth, thick, n=11, exp=1.8, pw=0.62, col=None, xform=None):
    """Voussoir ring following the pointed curve y = rise * (1 - |x/half|^exp)^pw. Built in local XY at z, depth toward -Z."""
    tmp = G.Mesh("ac")
    for i in range(n + 1):
        t = i / n
        x = half * (2 * t - 1)
        ax = min(1.0, abs(x) / half)
        axc = min(0.992, ax)
        y = rise * (1 - ax ** exp) ** pw
        dx = 1.0
        dy = rise * pw * (1 - axc ** exp) ** (pw - 1) * (-exp * axc ** (exp - 1)) * (1 if x > 0 else -1) / half
        ang = math.atan2(dy, dx)
        seg_len = (math.hypot(half * 2.0, rise * 2.0) / n) * 1.16
        c = col or tint_col(rng, 0.07, cool=0.02)
        b = G.make_box(seg_len, thick, depth, 0.6, bevel=min(0.035, thick * 0.12), taper_top=0.94)
        tmp.add(b["pos"], b["nrm"], b["uv"], col=c, idx=b["idx"], mat=mi,
                xform=G.translate(cx + x, y0 + y + thick * 0.42, z - depth * 0.5) @ G.rot_z(ang))
    b = G.make_box(thick * 0.62, thick * 1.30, depth * 1.06, 0.6, bevel=0.03, taper_top=0.8)
    tmp.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=mi, xform=G.translate(cx, y0 + rise + thick * 0.52, z - depth * 0.5))
    mesh.add_mesh(tmp, xform=xform)
    return mesh


def arch_bridge(name, z0, z1, y0, y1, width, pier_zs, wall_bot, rng, lamp_every=1, lamp_sides=True, lamp_h=2.6,
                deck_mi=None, side_mi=None, para_mi=None, rail_h=0.95, lamp_iron=True, arch_thick=0.55,
                deck_col=None, span_exp=1.8, span_pw=0.62, rise_k=0.56, pier_d=2.0, pier_w=None, cutwater=True,
                lamps_at_ends=False, end_lamps=True):
    """Procedural stone arch bridge along world Z from z0 (deck y0) to z1 (deck y1). Piers at pier_zs.
    Returns (mesh, lamp_positions[(x,y,z)])."""
    m = G.Mesh(name)
    DECK = deck_mi if deck_mi is not None else K.MI["paving"]
    SIDE = side_mi if side_mi is not None else K.MI["wet_stone"]
    PARA = para_mi if para_mi is not None else K.MI["wet_stone"]
    L = z1 - z0
    slope = (y1 - y0) / L
    tilt = -math.atan(slope)

    def yd(z):
        return y0 + slope * (z - z0)

    pcs = sorted(pier_zs)
    pw = pier_w if pier_w is not None else width * 0.94
    for pc in pcs:
        top = yd(pc) - 0.55
        pier(m, SIDE, rng, 0.0, pc, pw, pier_d, wall_bot, top, cool=0.06, cutwater=cutwater)
    zb = [z0 + 0.1] + pcs + [z1 - 0.1]
    lamps = []
    for i in range(len(zb) - 1):
        a = zb[i] + (0.0 if i == 0 else pier_d * 0.5 - 0.15)
        b = zb[i + 1] - (0.0 if i == len(zb) - 2 else pier_d * 0.5 - 0.15)
        if b - a < 1.2:
            continue
        mid = (a + b) * 0.5
        span = b - a
        run = span + (0.0 if i == 0 else 0.5) + (0.0 if i == len(zb) - 2 else 0.5)
        # local bridge frame: origin at deck mid, X along bridge (world -Z), Y up perpendicular to deck, Z toward +X
        span_xf = G.translate(0.0, yd(mid), mid) @ G.rot_x(tilt) @ G.rot_y(PI / 2)
        half = span * 0.5
        under_mid = -(0.5 + 1.45)            # deck underside at mid span in local frame (crown clearance ~1.95 m)
        rise = 0.56 * span * 1.0 + 0.6
        if rise > abs(under_mid) - 0.35:
            rise = abs(under_mid) - 0.35
        # deck slab (with soffit)
        box(m, DECK, (width, 0.50, run + 0.2), (0, -0.25, 0), uv=0.30, col=deck_col or (0.90, 0.94, 0.96), bevel=0.05, xform=span_xf)
        box(m, SIDE, (width * 0.992, 0.14, run + 0.2), (0, -0.55, 0), uv=0.4, col=(0.80, 0.85, 0.88), bevel=0.03, xform=span_xf)
        # spandrel walls on both outer faces with the arch opening cut out
        wtop = -(0.55 + 0.08)
        wh = rise + 2.6

        def skip_arch(x, y, half=half, rise=rise, wtop=wtop):
            if y > wtop:
                return False
            yy = y - (wtop - rise)            # 0 at spring, rise at crown
            if yy < 0:
                return abs(x) < half * 0.985
            if abs(x) >= half * 0.985:
                return False
            curve = rise * (1 - (abs(x) / (half * 0.985)) ** span_exp) ** span_pw
            return yy < curve

        for sx in (1, -1):
            tmp = G.Mesh("sp")
            ashlar(tmp, SIDE, rng, 2 * half + (0.0 if sx > 0 else 0.0) + 0.4, wh, 0.5, course_h=0.5, block_w=1.05, base_y=wtop - wh,
                   skip_fn=skip_arch, alt_mi=None, front=0.0, tint=0.08, cool=0.05)
            # pilaster strips at the springings
            for s2 in (-1, 1):
                box(tmp, SIDE, (0.55, wh + 0.2, 0.24), (s2 * (half + 0.05), wtop - wh * 0.5, 0.10), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.04)
            if sx > 0:
                xf_side = span_xf @ G.translate(0, 0, width * 0.5)
            else:
                xf_side = span_xf @ G.translate(0, 0, -width * 0.5) @ G.rot_y(PI)
            m.add_mesh(tmp, xform=xf_side)
        # voussoir ring (barrel vault face) along the curve
        arch_curve_ring(m, SIDE if True else SIDE, rng, 0, wtop - rise, 0, half * 0.985, rise, depth=width * 0.95, thick=arch_thick, n=13,
                        exp=span_exp, pw=span_pw, xform=span_xf @ G.translate(0, 0, width * 0.475), col=None)
        # inner dark soffit (barrel vault cylinder) so you never see through the bridge
        pts = [(half * 0.985 * s, rise * (1 - abs(s) ** span_exp) ** span_pw, 0.0) for s in np.linspace(-1, 1, 17)]
        for zz in (-width * 0.40, width * 0.40):
            tube(m, SIDE, [(p[0], wtop - rise + p[1] - 0.25, zz) for p in pts], [0.22] * len(pts), seg=4, uv=0.5, col=(0.42, 0.46, 0.48), xform=span_xf)
        # cross ribs under vault
        for zz in (-width * 0.25, 0.0, width * 0.25):
            tube(m, SIDE, [(p[0], wtop - rise + p[1] - 0.30, zz) for p in pts], [0.14] * len(pts), seg=4, uv=0.5, col=(0.55, 0.60, 0.62), xform=span_xf)
        # parapets (two sloped walls + coping + merlons)
        for sx in (-1, 1):
            xo = sx * (width * 0.5 - 0.25)
            box(m, PARA, (0.44, rail_h, run), (xo, rail_h * 0.5 + 0.02, 0), uv=0.42, col=tint_col(rng, 0.06, cool=0.03), bevel=0.04, xform=span_xf)
            box(m, SIDE, (0.60, 0.15, run), (xo, rail_h + 0.10, 0), uv=0.45, col=tint_col(rng, 0.05), bevel=0.045, xform=span_xf)
            nm = max(1, int(run / 1.55))
            for k in range(nm):
                xloc = -run * 0.5 + (k + 0.5) * run / nm
                box(m, PARA, (0.52, 0.24, 0.80), (xloc, rail_h + 0.30, xo), uv=0.5, col=tint_col(rng, 0.07, cool=0.03), bevel=0.04, xform=span_xf)
                box(m, PARA, (0.38, 0.20, 0.46), (xloc, rail_h + 0.50, xo), uv=0.5, col=tint_col(rng, 0.07, cool=0.03), bevel=0.04, xform=span_xf)
    # lamps on piers
    if lamp_sides:
        allpos = list(pcs)
        if end_lamps:
            allpos = [z0 + 0.9] + allpos + [z1 - 0.9]
        for j, pc in enumerate(allpos):
            for sx in (-1, 1):
                lx = sx * (width * 0.5 - 0.25)
                ly = yd(pc) - 0.05
                box(m, SIDE, (0.64, 1.45, 0.64), (lx, ly + 0.72, pc), uv=0.45, col=tint_col(rng, 0.06, cool=0.03), bevel=0.05)
                box(m, SIDE, (0.80, 0.16, 0.80), (lx, ly + 1.50, pc), uv=0.45, bevel=0.04)
                lit = (lamp_every <= 1) or ((j % lamp_every == 0) and not (end_lamps and j in (0, len(allpos) - 1)))
                if lit:
                    K.lantern(m, K.MI["iron"], K.MI["lantern_glow"], K.MI["iron"], (lx, ly + 1.56, pc), h=lamp_h, rng=rng, style="iron")
                    lamps.append((lx, ly + 1.56 + lamp_h + 0.02, pc))
                else:
                    box(m, SIDE, (0.44, 0.20, 0.44), (lx, ly + 1.68, pc), uv=0.5, bevel=0.03)
                    lathe(m, SIDE, [(0.20, 0.0), (0.26, 0.10), (0.12, 0.26), (0.0, 0.44)], center=(lx, ly + 1.74, pc), seg=8, uv=0.6)
    return m, lamps


def petal(mesh, mi, base, ry, tilt, length, width, curve_up=0.55, cup=0.42, ns=7, nc=4, col=None, thicken=0.0):
    """Lotus petal: cupped, pointed sheet from `base` pointing outward (rotated ry around Y) tilted up by `tilt` rad."""
    P, N, U, I = [], [], [], []
    ca, sa = math.cos(ry), math.sin(ry)
    ct, st = math.cos(tilt), math.sin(tilt)
    row = nc + 1
    for i in range(ns + 1):
        s = i / ns
        r = length * s
        yl = length * curve_up * (s ** 2.1)
        halfw = width * 0.5 * (math.sin(PI * (0.04 + 0.92 * s) ** 0.86) ** 0.80) + 0.025
        for j in range(nc + 1):
            c = -1.0 + 2.0 * j / nc
            lat = c * halfw
            hcup = cup * width * (c * c - 0.25) * math.sin(PI * (0.10 + 0.82 * s))
            radial = r * ct - yl * st + hcup * st * 0.55
            up = r * st + yl * ct + hcup * ct * 0.35
            P.append((base[0] + (radial * ca + lat * sa), base[1] + up, base[2] + (radial * sa - lat * ca)))
            nr = -st + 0.25 * c * c
            N.append((nr * ca + (c * 0.35) * sa, ct, nr * sa - (c * 0.35) * ca))
            U.append((0.5 + 0.5 * c, s))
    for j in range(ns):
        for k in range(nc):
            a0 = j * row + k; b = a0 + 1; c2 = a0 + row; d = c2 + 1
            I.extend([(a0, c2, b), (b, c2, d)])
    P = np.array(P); N = np.array(N, dtype=np.float64)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    mesh.add(P, N, np.array(U), col=col, idx=np.array(I), mat=mi)
    return mesh


def orb_sphere(mesh, mi, center, radius, seg=20, rings=14, col=None):
    blob(mesh, mi, center, radius, seed=3, squash=(1, 1, 1), rough=0.02, seg=seg, rings=rings, uv=1.0, col=col)
    return mesh


def ring_of_blocks(mesh, mi, rng, cx, cz, radius, y, w=0.9, h=0.42, d=0.6, n=28, col=None, scale_j=0.08):
    """Ring of chamfered coping stones around a circular platform rim."""
    for i in range(n):
        a = 2 * PI * i / n
        px = cx + math.cos(a) * radius; pz = cz + math.sin(a) * radius
        ry = -a + PI / 2
        box(mesh, mi, (w * (1 + rng.uniform(-scale_j, scale_j)), h, d), (px, y + h * 0.5, pz), ry=ry, uv=0.45,
            col=tint_col(rng, 0.07, cool=0.03), bevel=0.045)
    return mesh


def floating_stairs_down(mesh, mi, rng, width, n_steps, step_h, step_d, top_y, z0, x=0.0, tread_mi=None, riser_mi=None, cheek=True, cheek_w=0.42, cheek_h=0.46, block_w=1.6):
    m = K.stair_flight(G.Mesh("tmp"), mi, mi, rng, width, n_steps, step_h, step_d, top_y=top_y, z0=z0, x=x, cheek=cheek,
                       cheek_h=cheek_h, cheek_w=cheek_w, block_w=block_w, tread_mi=tread_mi, riser_mi=riser_mi, cheek_mi=mi)
    mesh.add_mesh(m)
    return mesh


def rail_line(mesh, mi, mi_acc, rng, pts, h=0.95, post_step=2.4, base=0.0):
    """Wooden post-and-rail fence along a polyline [(x,z),...]."""
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / post_step)))
        for k in range(n + 1):
            t = k / n
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            box(mesh, mi, (0.13, h + 0.25, 0.13), (px, base + (h + 0.25) * 0.5, pz), ry=rng.uniform(-0.1, 0.1), uv=0.6,
                col=tint_col(rng, 0.10), bevel=0.02)
        for ry_ in (h * 0.42, h * 0.82):
            ang = math.atan2(-(z1 - z0), x1 - x0)
            box(mesh, mi_acc, (L, 0.09, 0.07), ((x0 + x1) * 0.5, base + ry_, (z0 + z1) * 0.5), ry=ang, uv=0.6,
                col=tint_col(rng, 0.10), bevel=0.015)
    return mesh
