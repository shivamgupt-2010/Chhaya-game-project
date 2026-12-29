#!/usr/bin/env python3
"""JALMANDAL flora & rocks: layered-card mangroves, cypresses, willows, reeds, ferns, lotus, grass, bushes, boulders, spires."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import glb as G
import propkit as K
from propkit import (box, cyl, tube, quad, lathe, blob, card, cell_uv, save, catmull, root, root_path, tint_col, xf, MI, std_materials)
import jhelpers as JH
from jhelpers import petal
import world_def as W
PI = math.pi
MATS = std_materials()
rng = random.Random(1601)


def _col(sh, warm=0.0):
    return (sh * (1.0 + warm), sh * (1.0 + warm * 0.3), sh * (1.0 - warm * 0.5))


def canopy_cluster(m, mi, center, r, n, size=(1.2, 1.75), dark=1.0, spread=1.0, flat=0.6, bias=0.0, cells=(0, 1, 2, 3), jitter=0.55):
    """Layered multi-angle leaf-card cluster around `center`. `bias` lifts/leans cards upward (0 = full sphere)."""
    cx, cy, cz = center
    for i in range(n):
        a = 2 * PI * i / n + rng.uniform(-jitter, jitter)
        el = rng.uniform(-0.9, 0.9) * (1.0 - 0.55 * bias)
        rr = r * spread * rng.uniform(0.15, 1.0)
        ww = rng.uniform(*size)
        hh = ww * rng.uniform(0.82, 1.12)
        cc = (cx + math.cos(a) * math.cos(el) * rr, cy + (math.sin(el) * rr + bias * r * 0.45) * flat - hh * 0.34,
              cz + math.sin(a) * math.cos(el) * rr)
        face = rng.random()
        if face < 0.62:
            yaw = PI / 2 - a + rng.uniform(-0.55, 0.55)     # faces radially outward
            tilt = rng.uniform(-0.25, 0.55) + 0.25 * bias
        elif face < 0.88:
            yaw = -a + rng.uniform(-0.7, 0.7)               # cross card facing tangentially
            tilt = rng.uniform(-0.45, 0.45)
        else:
            yaw = rng.uniform(0, 2 * PI)                     # near-horizontal filler card
            tilt = rng.choice((-1.0, 1.0)) * rng.uniform(0.75, 1.2)
        uv = cell_uv(rng.choice(cells), 2, 2)
        sh = rng.uniform(0.80, 1.0) * dark
        col = _col(sh, rng.uniform(-0.03, 0.04))
        card(m, mi, cc, ww, hh, yaw=yaw, tilt=tilt, uv=uv, double=True, col=col, bend=rng.uniform(-0.14, 0.14))


def card_cluster(m, mi, center, n, w, h, r0=0.3, tilt_j=0.45, yaw_j=0.5, y_j=0.25, bend=0.12, size_j=0.22, upright=True, dark=1.0, cells=(0, 1, 2, 3)):
    cx, cy, cz = center
    for i in range(n):
        a = 2 * PI * i / n + r.uniform(-yaw_j, yaw_j)
        tilt = r.uniform(-tilt_j, tilt_j) if upright else r.uniform(-0.2, 0.2)
        rr = r0 * r.uniform(0.5, 1.0)
        c = (cx + math.cos(a) * rr, cy + rng.uniform(-y_j, y_j) * h * 0.35 - h * 0.3, cz + math.sin(a) * rr)
        ww = w * rng.uniform(1 - size_j, 1 + size_j)
        hh = h * rng.uniform(1 - size_j, 1 + size_j)
        uv = cell_uv(rng.choice(cells), 2, 2)
        card(m, mi, c, ww, hh, yaw=PI / 2 - a, tilt=tilt, uv=uv, double=True, col=_col(rng.uniform(0.82, 1.0) * dark, rng.uniform(-0.03, 0.04)), bend=bend * rng.uniform(-1, 1))


def leaf_card_tangent(m, mi, center, w, h, a, tilt=0.0, cell=None, col=None, bend=0.08, flip=False):
    yaw = PI / 2 - a + (PI if flip else 0.0)
    if cell is None:
        cell = rng.randint(0, 3)
    uv = cell_uv(cell, 2, 2)
    card(m, mi, center, w, h, yaw=yaw, tilt=tilt, uv=uv, double=True, col=col or _col(rng.uniform(0.80, 1.0), rng.uniform(-0.03, 0.04)), bend=bend)


# ====================================================================== mangroves
def build_mangrove(name, stems=1, seed=1, height=4.6):
    r = random.Random(seed)
    m = G.Mesh(name)
    BK, BA, LF, MS = MI["bark"], MI["bark_pale"], MI["leaf_mangrove"], MI["moss"]
    CP = MI["sp_canopy"]
    for si in range(stems):
        ang0 = si * 2.1 + r.uniform(-0.4, 0.4)
        off = 0.0 if stems == 1 else 1.25
        bx, bz = math.cos(ang0) * off, math.sin(ang0) * off
        lean = (math.cos(ang0) * 0.9 * (0.6 + 0.5 * r.random()), math.sin(ang0) * 0.9 * (0.6 + 0.5 * r.random()))
        h = height * r.uniform(0.86, 1.1)
        top = (bx + lean[0], h, bz + lean[1])
        # trunk: curved, buttressed tube
        mid = (bx + lean[0] * 0.25 + r.uniform(-0.3, 0.3), h * 0.55, bz + lean[1] * 0.25 + r.uniform(-0.3, 0.3))
        pts = catmull([(bx, -0.8, bz), (bx + 0.05, 0.4, bz + 0.05), mid, top], 14)
        rad = np.linspace(0.46, 0.20, len(pts)) * (1.0 + 0.25 * np.exp(-np.linspace(0, 6, len(pts))))
        tube(m, BK, pts, rad, seg=9, uv=0.45, col=(0.92, 0.95, 0.92))
        # stilt roots
        nroots = r.randint(5, 7)
        for k in range(nroots):
            a = 2 * PI * k / nroots + r.uniform(-0.3, 0.3)
            reach = r.uniform(1.5, 2.4)
            y0 = r.uniform(0.7, 1.5)
            s = (bx + math.cos(a) * 0.25, y0, bz + math.sin(a) * 0.25)
            e = (bx + math.cos(a) * reach, -0.7, bz + math.sin(a) * reach)
            ctl = (bx + math.cos(a) * reach * 0.62, y0 * 0.55, bz + math.sin(a) * reach * 0.62)
            rp = catmull([s, (bx + math.cos(a) * reach * 0.38, y0 * 0.95, bz + math.sin(a) * reach * 0.38), ctl, e], 9)
            rr = np.linspace(0.15, 0.085, len(rp))
            tube(m, BA, rp, rr, seg=7, uv=0.5, col=(0.86, 0.9, 0.86))
            if r.random() < 0.55:
                a2 = a + r.choice((-0.35, 0.35))
                rp2 = catmull([(bx + math.cos(a) * 0.7, y0 * 0.8, bz + math.sin(a) * 0.7),
                               (bx + math.cos(a2) * reach * 1.1, y0 * 0.4, bz + math.sin(a2) * reach * 1.1),
                               (bx + math.cos(a2) * reach * 1.5, -0.7, bz + math.sin(a2) * reach * 1.5)], 7)
                tube(m, BA, rp2, np.linspace(0.09, 0.05, len(rp2)), seg=6, uv=0.5)
        blob(m, BA, (bx, 0.15, bz), 0.52, seed=seed * 7 + si, squash=(1.15, 0.6, 1.15), rough=0.28, seg=10, rings=6, uv=0.5, flat_bottom=-0.1)
        # main branches with secondary twigs
        nb = r.randint(5, 6)
        for b in range(nb):
            a = 2 * PI * b / nb + r.uniform(-0.35, 0.35)
            bl = r.uniform(1.5, 2.6)
            base_pt = (bx + lean[0] * 0.82, h * r.uniform(0.68, 0.90), bz + lean[1] * 0.82)
            tip = (base_pt[0] + math.cos(a) * bl, base_pt[1] + r.uniform(0.5, 1.4), base_pt[2] + math.sin(a) * bl)
            mp = ((base_pt[0] + tip[0]) * 0.5 + r.uniform(-0.15, 0.15), (base_pt[1] + tip[1]) * 0.5 + 0.30, (base_pt[2] + tip[2]) * 0.5 + r.uniform(-0.15, 0.15))
            bp = catmull([base_pt, mp, tip], 10)
            tube(m, BK, bp, np.linspace(0.17, 0.05, len(bp)), seg=6, uv=0.5, col=(0.88, 0.92, 0.9))
            for t in (0.46, 0.66, 0.84, 1.0):
                idx = min(len(bp) - 1, int(t * (len(bp) - 1)))
                cp = bp[idx]
                rad_c = 0.78 if t < 0.9 else 0.95
                # dark inner core cards first (depth), then brighter outer layer
                canopy_cluster(m, LF, (cp[0], cp[1] + 0.18, cp[2]), rad_c * 0.62, 2, size=(1.0, 1.35), dark=r.uniform(0.46, 0.60), flat=0.5)
                canopy_cluster(m, LF, (cp[0], cp[1] + 0.22, cp[2]), rad_c, 4, size=(1.15, 1.65), dark=r.uniform(0.84, 1.0), bias=0.25, flat=0.55)
                canopy_cluster(m, CP, (cp[0] + math.cos(a) * 0.35, cp[1] + 0.38, cp[2] + math.sin(a) * 0.35), rad_c * 1.05, 2, size=(1.75, 2.35),
                               dark=r.uniform(0.86, 1.0), bias=0.42, flat=0.6, cells=(0, 1, 2, 3))
            # two side twigs with their own clusters
            for tt in (0.58, 0.80):
                idx = min(len(bp) - 1, int(tt * (len(bp) - 1)))
                tp = bp[idx]
                a2 = a + r.choice((-1, 1)) * r.uniform(0.6, 1.1)
                tl = r.uniform(0.8, 1.25)
                t2 = (tp[0] + math.cos(a2) * tl, tp[1] + r.uniform(0.1, 0.55), tp[2] + math.sin(a2) * tl)
                tw = catmull([tp, ((tp[0] + t2[0]) * 0.5, (tp[1] + t2[1]) * 0.5 + 0.12, (tp[2] + t2[2]) * 0.5), t2], 5)
                tube(m, BK, tw, np.linspace(0.07, 0.03, len(tw)), seg=5, uv=0.5)
                canopy_cluster(m, LF, (t2[0], t2[1] + 0.12, t2[2]), 0.62, 2, size=(0.95, 1.3), dark=r.uniform(0.48, 0.62), flat=0.5)
                canopy_cluster(m, LF, (t2[0], t2[1] + 0.18, t2[2]), 0.8, 3, size=(1.05, 1.5), dark=r.uniform(0.86, 1.0), bias=0.3, flat=0.55)
        # crown: dark under-layer + bright top dome
        canopy_cluster(m, LF, (top[0], top[1] - 0.15, top[2]), 1.05, 4, size=(1.2, 1.6), dark=r.uniform(0.48, 0.60), flat=0.55)
        canopy_cluster(m, LF, (top[0], top[1] + 0.15, top[2]), 1.5, 6, size=(1.25, 1.75), dark=r.uniform(0.88, 1.0), bias=0.5, flat=0.5)
        canopy_cluster(m, CP, (top[0], top[1] + 0.55, top[2]), 1.7, 5, size=(1.9, 2.5), dark=r.uniform(0.9, 1.0), bias=0.55, flat=0.5)
        canopy_cluster(m, CP, (top[0], top[1] + 0.35, top[2]), 1.6, 3, size=(1.7, 2.2), dark=r.uniform(0.48, 0.6), bias=0.3, flat=0.55)
        # hanging aerial roots / moss strands
        for k in range(3):
            a2 = r.uniform(0, 2 * PI)
            s = (bx + lean[0] * 0.6 + math.cos(a2) * 0.9, h * 0.62, bz + lean[1] * 0.6 + math.sin(a2) * 0.9)
            e = (s[0] + r.uniform(-0.15, 0.15), r.uniform(1.2, 2.6), s[2] + r.uniform(-0.15, 0.15))
            rp = catmull([s, ((s[0] + e[0]) * 0.5 + r.uniform(-0.1, 0.1), (s[1] + e[1]) * 0.5, (s[2] + e[2]) * 0.5), e], 7)
            tube(m, BA, rp, np.linspace(0.035, 0.02, len(rp)), seg=5, uv=0.6)
    save(name, m, MATS)


# ====================================================================== cypress
def build_cypress():
    r = random.Random(1610)
    m = G.Mesh("cypress")
    BK, LF = MI["bark"], MI["leaf_cypress"]
    H = 10.8
    pts = catmull([(0, -0.8, 0), (0.05, 2.0, 0.04), (-0.08, 5.0, 0.08), (0.04, 8.0, 0.0), (0, H - 1.0, 0)], 12)
    tube(m, BK, pts, np.linspace(0.34, 0.07, len(pts)), seg=8, uv=0.45, col=(0.86, 0.9, 0.86))
    nwhorl = 12
    for w in range(nwhorl):
        t = w / (nwhorl - 1)
        y = 1.3 + t * (H - 2.2)
        rad = (1.05 * (1 - t) ** 0.70 + 0.22) * r.uniform(0.9, 1.1)
        # inner dark core whorl
        for k in range(3):
            a = 2 * PI * k / 3 + w * 1.1 + r.uniform(-0.3, 0.3)
            hh = (2.9 * (1 - t * 0.5)) * r.uniform(0.9, 1.1)
            ww = (1.15 * (1 - t * 0.4)) * r.uniform(0.85, 1.05)
            leaf_card_tangent(m, LF, (math.cos(a) * rad * 0.28, y - hh * 0.42, math.sin(a) * rad * 0.28), ww, hh, a + r.uniform(-0.4, 0.4),
                              tilt=r.uniform(-0.05, 0.2), col=_col(r.uniform(0.44, 0.58)))
        # outer arching feathery sprays, 5 per whorl, tilted outward and drooping
        nc = 5 if t < 0.85 else 4
        for k in range(nc):
            a = 2 * PI * k / nc + w * 0.9 + r.uniform(-0.25, 0.25)
            hh = (2.9 * (1 - t * 0.5)) * r.uniform(0.86, 1.12)
            ww = (1.6 * (1 - t * 0.42)) * r.uniform(0.85, 1.1)
            el = r.uniform(0.55, 0.92)       # tips droop outward from the whorl
            cc = (math.cos(a) * rad * 0.52, y - hh * 0.46, math.sin(a) * rad * 0.52)
            leaf_card_tangent(m, LF, cc, ww, hh, a + r.uniform(-0.35, 0.35), tilt=el, cell=r.randint(0, 3),
                              col=_col(r.uniform(0.78, 1.0), r.uniform(-0.02, 0.04)), bend=r.uniform(-0.10, 0.10))
    # slender leader tip + a few upright spires
    for k in range(4):
        a = k * PI / 2 + 0.3
        leaf_card_tangent(m, LF, (0, H - 2.0, 0), 1.15, 2.3, a, tilt=r.uniform(0.05, 0.22))
        leaf_card_tangent(m, LF, (0, H - 1.2, 0), 0.75, 1.6, a + 0.7, tilt=r.uniform(0.0, 0.15), col=_col(0.86))
    save("cypress", m, MATS)


# ====================================================================== willow
def build_willow():
    r = random.Random(1620)
    m = G.Mesh("willow")
    BK, LF = MI["bark"], MI["leaf_willow"]
    CP = MI["sp_canopy"]
    H = 6.4
    pts = catmull([(0, -0.8, 0), (0.3, 1.2, 0.1), (-0.1, 3.0, 0.25), (0.35, 4.6, 0.0), (0.1, H, -0.1)], 14)
    rad = np.linspace(0.52, 0.22, len(pts)) * (1.0 + 0.35 * np.exp(-np.linspace(0, 5, len(pts))))
    tube(m, BK, pts, rad, seg=9, uv=0.45, col=(0.9, 0.94, 0.9))
    blob(m, BK, (0.05, 0.25, 0.05), 0.62, seed=5, squash=(1.15, 0.65, 1.15), rough=0.3, seg=11, rings=7, uv=0.45, flat_bottom=-0.15)
    n = 6
    for i in range(n):
        a = 2 * PI * i / n + r.uniform(-0.3, 0.3)
        reach = r.uniform(2.8, 4.0)
        lift = r.uniform(1.7, 2.8)
        s = (0.25, H - r.uniform(0.3, 1.0), 0.0)
        p1 = (s[0] + math.cos(a) * reach * 0.45, s[1] + lift * 0.8, s[2] + math.sin(a) * reach * 0.45)
        p2 = (s[0] + math.cos(a) * reach * 0.90, s[1] + lift * 1.05, s[2] + math.sin(a) * reach * 0.90)
        p3 = (s[0] + math.cos(a) * reach * 1.18, s[1] + lift * 0.55, s[2] + math.sin(a) * reach * 1.18)
        bp = catmull([s, p1, p2, p3], 12)
        tube(m, BK, bp, np.linspace(0.21, 0.06, len(bp)), seg=7, uv=0.5, col=(0.88, 0.92, 0.9))
        for k in range(5):
            t = 0.42 + k * 0.14
            idx = min(len(bp) - 1, int(t * (len(bp) - 1)))
            tp = bp[idx]
            a2 = a + r.uniform(-0.9, 0.9)
            tl = r.uniform(0.7, 1.35)
            tip = (tp[0] + math.cos(a2) * tl, tp[1] + r.uniform(0.1, 0.5), tp[2] + math.sin(a2) * tl)
            tube(m, BK, [tp, ((tp[0] + tip[0]) * 0.5, (tp[1] + tip[1]) * 0.5 + 0.15, (tp[2] + tip[2]) * 0.5), tip],
                 [0.08, 0.06, 0.03], seg=5, uv=0.5)
            # dark back curtain, then 3 brighter hanging curtains with varied length & sway
            for q, (dark, ln_k) in enumerate(((0.50, 0.85), (0.72, 0.95), (0.86, 1.0), (1.0, 0.9))):
                ah = a2 + (q - 1.3) * 0.72 + r.uniform(-0.3, 0.3)
                hh = r.uniform(3.2, 4.9) * ln_k
                rr = r.uniform(0.25, 0.95)
                c = (tip[0] + math.cos(ah) * rr, tip[1] - hh * 0.40 + r.uniform(-0.25, 0.25), tip[2] + math.sin(ah) * rr)
                leaf_card_tangent(m, LF, c, r.uniform(1.35, 1.85), hh, ah, tilt=r.uniform(-0.14, 0.14),
                                  cell=r.randint(0, 3), col=_col(dark * r.uniform(0.93, 1.03), r.uniform(-0.02, 0.05)),
                                  bend=r.uniform(0.08, 0.18) * r.choice((-1, 1)), flip=(q % 2 == 1))
        # upper canopy clusters
        canopy_cluster(m, LF, (p2[0], p2[1] + 0.1, p2[2]), 1.35, 5, size=(1.35, 1.85), dark=r.uniform(0.86, 1.0), bias=0.35, flat=0.6)
        canopy_cluster(m, CP, (p2[0], p2[1] + 0.35, p2[2]), 1.5, 3, size=(1.8, 2.3), dark=r.uniform(0.88, 1.0), bias=0.4, flat=0.55)
    canopy_cluster(m, LF, (0.2, H + 0.15, 0.0), 1.4, 5, size=(1.4, 1.9), dark=0.95, bias=0.5, flat=0.45)
    canopy_cluster(m, CP, (0.2, H + 0.5, 0.0), 1.7, 5, size=(2.0, 2.6), dark=0.95, bias=0.5, flat=0.45)
    save("willow", m, MATS)


# ====================================================================== reeds
def build_reeds():
    r = random.Random(1630)
    m = G.Mesh("reed_tuft")
    LF, GB = MI["reed_card"], MI["grass_blade"]
    ncards = 8
    for k in range(ncards):
        a = 2 * PI * k / ncards + r.uniform(-0.25, 0.25)
        w = r.uniform(1.75, 2.3); h = r.uniform(1.9, 2.8)
        ox, oz = math.cos(a + PI / 2) * r.uniform(-0.55, 0.55), math.sin(a + PI / 2) * r.uniform(-0.55, 0.55)
        c = (ox, -0.15, oz)
        sh = r.uniform(0.72, 1.0)
        card(m, LF, c, w, h, yaw=a + r.uniform(-0.5, 0.5), tilt=r.uniform(-0.14, 0.14), uv=cell_uv(k % 4, 2, 2), double=True,
             col=_col(sh, r.uniform(-0.03, 0.04)), bend=r.uniform(-0.12, 0.12))
    SG = MI["sp_grass"]
    for k in range(5):
        a = 2 * PI * k / 5 + r.uniform(-0.25, 0.25)
        w = r.uniform(1.55, 2.15); h = r.uniform(1.75, 2.55)
        ox, oz = math.cos(a + PI / 2) * r.uniform(-0.35, 0.35), math.sin(a + PI / 2) * r.uniform(-0.35, 0.35)
        card(m, SG, (ox, -0.12, oz), w, h, yaw=PI * k / 5 + r.uniform(-0.35, 0.35), tilt=r.uniform(-0.16, 0.14), uv=cell_uv(k % 2, 2, 2), double=True,
             col=_col(r.uniform(0.76, 0.98), r.uniform(-0.05, 0.02)), bend=r.uniform(-0.12, 0.12))
    for k in range(46):
        a = r.uniform(0, 2 * PI); rr = r.uniform(0.0, 0.85)
        bx, bz = math.cos(a) * rr, math.sin(a) * rr
        h = r.uniform(0.9, 2.2); lean = r.uniform(0.2, 0.9); la = r.uniform(0, 2 * PI)
        w0 = r.uniform(0.035, 0.065)
        ya = r.uniform(0, PI)
        wx, wz = math.cos(ya), math.sin(ya)
        dx, dz = math.cos(la), math.sin(la)
        segs = 5
        P, C, U, I = [], [], [], []
        base_c = (r.uniform(0.09, 0.15), r.uniform(0.21, 0.30), r.uniform(0.11, 0.15))
        tip_c = (r.uniform(0.40, 0.56), r.uniform(0.54, 0.68), r.uniform(0.24, 0.34))
        for s in range(segs + 1):
            t = s / segs
            cx_ = bx + dx * lean * (t ** 1.6) * h * 0.55
            cz_ = bz + dz * lean * (t ** 1.6) * h * 0.55
            cy_ = -0.1 + h * (t - 0.22 * lean * t * t)
            ww = w0 * (1 - t) ** 0.65 + 0.004
            P.append((cx_ - wx * ww, cy_, cz_ - wz * ww)); P.append((cx_ + wx * ww, cy_, cz_ + wz * ww))
            c = tuple(base_c[i] * (1 - t) + tip_c[i] * t for i in range(3))
            C.append(c); C.append(c)
            U.append((0, t)); U.append((1, t))
        for s in range(segs):
            a0 = s * 2; b0 = a0 + 1; c0 = a0 + 2; d0 = a0 + 3
            I.extend([(a0, b0, c0), (b0, d0, c0)])
        P = np.array(P); I = np.array(I)
        nrm = G.compute_normals(P, I)
        m.add(P, nrm, np.array(U), col=np.array(C), idx=I, mat=GB)
    save("reed_tuft", m, MATS)


# ====================================================================== fern / grass / lotus / bushes / vines
def build_fern():
    r = random.Random(1640)
    m = G.Mesh("fern")
    LF = MI["fern_card"]
    for k in range(10):
        a = 2 * PI * k / 10 + r.uniform(-0.25, 0.25)
        w = r.uniform(0.92, 1.32)
        h = r.uniform(0.68, 1.02)
        c = (math.cos(a) * 0.07, -0.08, math.sin(a) * 0.07)
        sh = r.uniform(0.52, 0.6) if k < 3 else r.uniform(0.82, 1.0)
        card(m, LF, c, w, h, yaw=PI / 2 - a + r.uniform(-0.3, 0.3), tilt=r.uniform(0.55, 1.02), uv=cell_uv(k % 4, 2, 2), double=True,
             col=_col(sh, r.uniform(-0.03, 0.04)), bend=r.uniform(-0.1, 0.1))
    for k in range(3):
        a = k * 2.1 + 0.4
        card(m, LF, (0, -0.05, 0), r.uniform(0.7, 0.9), r.uniform(0.6, 0.78), yaw=a, tilt=r.uniform(0.12, 0.35), uv=cell_uv(k, 2, 2), double=True, col=_col(0.55))
    save("fern", m, MATS)


def build_grass_tuft():
    r = random.Random(1641)
    m = G.Mesh("grass_tuft")
    GB = MI["grass_blade"]
    for k in range(28):
        a = r.uniform(0, 2 * PI); rr = r.uniform(0.0, 0.36)
        bx, bz = math.cos(a) * rr, math.sin(a) * rr
        h = r.uniform(0.30, 0.68); lean = r.uniform(0.2, 0.9); la = r.uniform(0, 2 * PI)
        w0 = r.uniform(0.022, 0.04)
        ya = r.uniform(0, PI)
        wx, wz = math.cos(ya), math.sin(ya)
        dx, dz = math.cos(la), math.sin(la)
        segs = 4
        P, C, U, I = [], [], [], []
        t0 = r.uniform(0.15, 0.22)
        tip_c = (r.uniform(0.34, 0.46), r.uniform(0.50, 0.62), r.uniform(0.22, 0.30))
        base_c = (r.uniform(0.08, 0.13), t0, r.uniform(0.09, 0.13))
        for s in range(segs + 1):
            t = s / segs
            cx_ = bx + dx * lean * (t ** 1.6) * h * 0.5
            cz_ = bz + dz * lean * (t ** 1.6) * h * 0.5
            cy_ = -0.04 + h * (t - 0.25 * lean * t * t)
            ww = w0 * (1 - t) ** 0.65 + 0.004
            P.append((cx_ - wx * ww, cy_, cz_ - wz * ww)); P.append((cx_ + wx * ww, cy_, cz_ + wz * ww))
            c = tuple(base_c[i] * (1 - t) + tip_c[i] * t for i in range(3))
            C.append(c); C.append(c)
            U.append((0, t)); U.append((1, t))
        for s in range(segs):
            a0 = s * 2; b0 = a0 + 1; c0 = a0 + 2; d0 = a0 + 3
            I.extend([(a0, b0, c0), (b0, d0, c0)])
        P = np.array(P); I = np.array(I)
        nrm = G.compute_normals(P, I)
        m.add(P, nrm, np.array(U), col=np.array(C), idx=I, mat=GB)
    save("grass_tuft", m, MATS)


def pad_card(m, mi, x, y, z, size, yaw=0.0, cell=None, tilt_edge=0.06, col=(1, 1, 1)):
    if cell is None:
        cell = rng.randint(0, 3)
    uv = cell_uv(cell, 2, 2)
    c = (x - math.sin(yaw) * size * 0.5, y, z - math.cos(yaw) * size * 0.5)
    card(m, mi, c, size, size, yaw=yaw, tilt=PI / 2 - tilt_edge, uv=uv, double=True, col=col, bend=0.0)


def build_lotus_pad():
    r = random.Random(1650)
    m = G.Mesh("lotus_pad")
    LP = MI["lotus_pad"]
    items = [(0.0, 0.0, 1.25), (1.15, 0.35, 0.95), (-0.85, 0.55, 0.82), (0.35, -1.05, 0.9), (-0.75, -0.7, 0.7), (0.8, -0.75, 0.62)]
    for i, (x, z, s) in enumerate(items):
        pad_card(m, LP, x, 0.02 + (i % 3) * 0.012, z, s, yaw=r.uniform(0, 2 * PI), cell=i % 4, col=(0.92, 0.98, 0.92))
    save("lotus_pad", m, MATS)


def build_lotus_flower():
    r = random.Random(1651)
    m = G.Mesh("lotus_flower")
    PE, PO, GL, ST, LP = MI["lotus_petal"], MI["lotus_petal_outer"], MI["orb_glow"], MI["moss"], MI["lotus_pad"]

    def bloom(cx, cy, cz, scale=1.0, openness=1.0, stem_h=1.1):
        pts = catmull([(cx, -0.15, cz), (cx + r.uniform(-0.08, 0.08), stem_h * 0.5, cz + r.uniform(-0.06, 0.06)), (cx, cy, cz)], 8)
        tube(m, ST, pts, [0.045 * scale] * len(pts), seg=6, uv=0.7, col=(0.32, 0.46, 0.28))
        base = (cx, cy, cz)
        n1 = 10
        for i in range(n1):
            ry = 2 * PI * i / n1 + 0.2
            petal(m, PO, base, ry, 0.30 + 0.45 * openness, 0.95 * scale, 0.50 * scale, curve_up=0.34, cup=0.42, ns=6, nc=3)
        n2 = 8
        for i in range(n2):
            ry = 2 * PI * i / n2 + 0.55
            petal(m, PO, (base[0], base[1] + 0.03 * scale, base[2]), ry, 0.72 + 0.45 * openness, 0.80 * scale, 0.44 * scale, curve_up=0.36, cup=0.46, ns=6, nc=3)
        n3 = 6
        for i in range(n3):
            ry = 2 * PI * i / n3 + 0.9
            petal(m, PE, (base[0], base[1] + 0.06 * scale, base[2]), ry, 1.08 + 0.35 * openness, 0.64 * scale, 0.38 * scale, curve_up=0.36, cup=0.5, ns=5, nc=3)
        lathe(m, GL, [(0.10 * scale, 0.0), (0.15 * scale, 0.10 * scale), (0.13 * scale, 0.20 * scale), (0.06 * scale, 0.24 * scale), (0.0, 0.25 * scale)],
              center=(cx, cy + 0.05 * scale, cz), seg=9, uv=1.0, col=(1.0, 0.86, 0.42))

    bloom(0.0, 1.15, 0.0, scale=1.0, openness=0.75, stem_h=1.2)
    bloom(0.55, 0.78, 0.42, scale=0.8, openness=1.0, stem_h=0.85)
    bloom(-0.48, 0.92, 0.36, scale=0.85, openness=0.45, stem_h=0.95)
    tube(m, ST, catmull([(-0.5, -0.15, -0.55), (-0.56, 0.45, -0.62), (-0.48, 0.86, -0.52)], 7), [0.04] * 7, seg=6, uv=0.7, col=(0.32, 0.46, 0.28))
    for i in range(5):
        ry = 2 * PI * i / 5
        petal(m, PO, (-0.48, 0.86, -0.52), ry, 1.20, 0.42, 0.24, curve_up=0.3, cup=0.55, ns=5, nc=3)
    pad_card(m, LP, 0.0, 0.025, 0.0, 1.15, yaw=0.3, cell=1)
    pad_card(m, LP, 0.7, 0.03, 0.55, 0.85, yaw=1.2, cell=2)
    pad_card(m, LP, -0.65, 0.022, 0.5, 0.8, yaw=2.3, cell=0)
    save("lotus_flower", m, MATS)


def build_shrub(name="shrub", mi_name="sp_shrub", cells=(0, 1, 2, 3), seed=1700, w=(1.7, 2.3), h=(1.5, 2.0), n=5, inner=2, height_k=1.0):
    """Whole flowering shrub built from crossed whole-plant cards (stems at the base) + dark inner leaf cards."""
    r = random.Random(seed)
    m = G.Mesh(name)
    SH, BL = MI[mi_name], MI["leaf_broadleaf"]
    for k in range(inner):
        yaw = PI * k / max(1, inner) + r.uniform(-0.2, 0.2)
        ww = r.uniform(*w) * 0.82; hh = r.uniform(*h) * 0.88 * height_k
        card(m, BL, (r.uniform(-0.10, 0.10), -0.08, r.uniform(-0.10, 0.10)), ww, hh, yaw=yaw, tilt=r.uniform(-0.08, 0.08),
             uv=cell_uv(r.randint(0, 3), 2, 2), double=True, col=_col(r.uniform(0.40, 0.54), r.uniform(-0.03, 0.03)))
    for k in range(n):
        yaw = PI * k / n + r.uniform(-0.24, 0.24)
        ww = r.uniform(*w); hh = r.uniform(*h) * height_k
        ox, oz = r.uniform(-0.18, 0.18), r.uniform(-0.18, 0.18)
        card(m, SH, (ox, -0.10, oz), ww, hh, yaw=yaw, tilt=r.uniform(-0.10, 0.14), uv=cell_uv(cells[k % len(cells)], 2, 2), double=True,
             col=_col(r.uniform(0.86, 1.0), r.uniform(-0.03, 0.03)), bend=r.uniform(-0.10, 0.10))
    save(name, m, MATS)


def build_tall_grass():
    """Crossed tall golden-green grass card clump for land verges and meadow edges."""
    r = random.Random(1711)
    m = G.Mesh("tall_grass")
    SG = MI["sp_grass"]
    for k in range(6):
        a = 2 * PI * k / 6 + r.uniform(-0.3, 0.3)
        w = r.uniform(1.15, 1.7); h = r.uniform(0.95, 1.5)
        c = (math.cos(a + 1.57) * r.uniform(0.0, 0.42), -0.06, math.sin(a + 1.57) * r.uniform(0.0, 0.42))
        card(m, SG, c, w, h, yaw=PI * k / 6 + r.uniform(-0.3, 0.3), tilt=r.uniform(-0.14, 0.12), uv=cell_uv(k % 2, 2, 2), double=True,
             col=_col(r.uniform(0.76, 0.96), r.uniform(-0.05, 0.02)), bend=r.uniform(-0.10, 0.10))
    save("tall_grass", m, MATS)


def build_daisy_patch():
    """Low meadow patch of white daisies + soft grass sprites."""
    r = random.Random(1710)
    m = G.Mesh("daisy_patch")
    HB, SG = MI["sp_herb"], MI["sp_grass"]
    for k in range(3):
        yaw = PI * k / 3 + r.uniform(-0.2, 0.2)
        card(m, HB, (r.uniform(-0.15, 0.15), -0.05, r.uniform(-0.15, 0.15)), r.uniform(1.25, 1.6), r.uniform(0.85, 1.05), yaw=yaw, tilt=r.uniform(-0.08, 0.08),
             uv=cell_uv(r.choice((2, 3)), 2, 2), double=True, col=_col(r.uniform(0.95, 1.05), r.uniform(-0.04, 0.0)), bend=r.uniform(-0.08, 0.08))
    for k in range(3):
        yaw = PI * k / 3 + 0.5 + r.uniform(-0.2, 0.2)
        card(m, SG, (r.uniform(-0.2, 0.2), -0.08, r.uniform(-0.2, 0.2)), r.uniform(1.0, 1.35), r.uniform(0.85, 1.15), yaw=yaw, tilt=r.uniform(-0.12, 0.12),
             uv=cell_uv(r.randint(0, 1), 2, 2), double=True, col=_col(r.uniform(0.78, 0.92), r.uniform(-0.05, 0.0)))
    save("daisy_patch", m, MATS)


def build_broadleaf():
    """Tall shore broadleaf: curved trunk, 6 main limbs + secondary twigs, crowns of Shapespark branch sprays & dense clusters."""
    r = random.Random(1690)
    m = G.Mesh("broadleaf")
    BK, BR = MI["bark"], MI["sp_branch"]
    CP, BL = MI["sp_canopy"], MI["leaf_broadleaf"]
    H = 7.4
    pts = catmull([(0, -0.9, 0), (0.15, 1.0, 0.05), (-0.12, 2.8, 0.18), (0.12, 4.7, 0.02), (0.02, H - 0.8, -0.05)], 13)
    rad = np.linspace(0.46, 0.16, len(pts)) * (1.0 + 0.42 * np.exp(-np.linspace(0, 5, len(pts))))
    tube(m, BK, pts, rad, seg=9, uv=0.45, col=(0.92, 0.95, 0.92))
    for k in range(5):
        a = 2 * PI * k / 5 + r.uniform(-0.25, 0.25)
        rp = catmull([(math.cos(a) * 0.22, 0.9, math.sin(a) * 0.22), (math.cos(a) * 0.62, 0.25, math.sin(a) * 0.62), (math.cos(a) * 0.95, -0.55, math.sin(a) * 0.95)], 6)
        tube(m, BK, rp, np.linspace(0.16, 0.09, len(rp)), seg=6, uv=0.5, col=(0.86, 0.90, 0.86))
    nb = 6
    for b in range(nb):
        a = 2 * PI * b / nb + r.uniform(-0.3, 0.3)
        y0_ = H * r.uniform(0.56, 0.86)
        bl = r.uniform(2.6, 3.7)
        s = (0.08 * math.cos(a), y0_, 0.05 + 0.08 * math.sin(a))
        p1 = (s[0] + math.cos(a) * bl * 0.5, y0_ + r.uniform(0.9, 1.4), s[2] + math.sin(a) * bl * 0.5)
        p2 = (s[0] + math.cos(a) * bl, y0_ + r.uniform(1.3, 2.0), s[2] + math.sin(a) * bl)
        bp = catmull([s, p1, p2], 10)
        tube(m, BK, bp, np.linspace(0.19, 0.05, len(bp)), seg=6, uv=0.5, col=(0.88, 0.92, 0.90))
        for tt in (0.55, 0.78, 1.0):
            idx = min(len(bp) - 1, int(tt * (len(bp) - 1)))
            tp = bp[idx]
            for q in range(2):
                aq = a + (q - 0.5) * r.uniform(0.8, 1.4)
                ww = r.uniform(2.2, 3.1) * (0.85 + 0.25 * tt)
                hh = ww * r.uniform(1.0, 1.25)
                cc = (tp[0] + math.cos(aq) * 0.45, tp[1] - hh * 0.42, tp[2] + math.sin(aq) * 0.45)
                leaf_card_tangent(m, BR, cc, ww, hh, aq, tilt=r.uniform(0.15, 0.55), cell=r.randint(0, 3),
                                  col=_col(r.uniform(0.80, 1.0), r.uniform(-0.03, 0.05)), bend=r.uniform(-0.12, 0.12), flip=(q == 1))
        tp = bp[int(0.86 * (len(bp) - 1))]
        canopy_cluster(m, CP, (tp[0] + math.cos(a) * 0.5, tp[1] + 0.35, tp[2] + math.sin(a) * 0.5), 1.35, 4, size=(1.9, 2.6),
                       dark=r.uniform(0.84, 1.0), bias=0.35, flat=0.62, cells=(0, 1, 2, 3))
        canopy_cluster(m, BL, (tp[0] + math.cos(a) * 0.3, tp[1] + 0.15, tp[2] + math.sin(a) * 0.3), 0.95, 2, size=(1.1, 1.5),
                       dark=r.uniform(0.46, 0.58), flat=0.55)
        a2 = a + r.choice((-1, 1)) * r.uniform(0.5, 0.9)
        mid = bp[int(0.6 * (len(bp) - 1))]
        tl = r.uniform(1.3, 2.0)
        t2 = (mid[0] + math.cos(a2) * tl, mid[1] + r.uniform(0.7, 1.3), mid[2] + math.sin(a2) * tl)
        tw = catmull([mid, ((mid[0] + t2[0]) * 0.5, (mid[1] + t2[1]) * 0.5 + 0.2, (mid[2] + t2[2]) * 0.5), t2], 6)
        tube(m, BK, tw, np.linspace(0.075, 0.03, len(tw)), seg=5, uv=0.5)
        leaf_card_tangent(m, BR, (t2[0], t2[1] - 0.9, t2[2]), r.uniform(1.9, 2.6), r.uniform(2.1, 2.8), a2 + r.uniform(-0.5, 0.5),
                          tilt=r.uniform(0.1, 0.45), cell=r.randint(0, 3), col=_col(r.uniform(0.86, 1.0), r.uniform(-0.02, 0.05)))
        canopy_cluster(m, CP, (t2[0], t2[1] + 0.2, t2[2]), 1.0, 2, size=(1.7, 2.3), dark=r.uniform(0.88, 1.0), bias=0.45, flat=0.6)
    canopy_cluster(m, BL, (0, H + 0.25, 0), 1.65, 5, size=(1.3, 1.8), dark=r.uniform(0.46, 0.60), flat=0.5)
    canopy_cluster(m, CP, (0, H + 0.75, 0), 1.9, 6, size=(2.2, 3.0), dark=r.uniform(0.88, 1.0), bias=0.55, flat=0.5)
    for k in range(4):
        a = k * PI / 2 + 0.35
        leaf_card_tangent(m, BR, (math.cos(a) * 0.35, H - 0.4, math.sin(a) * 0.35), r.uniform(2.3, 2.9), r.uniform(2.7, 3.3), a,
                          tilt=r.uniform(0.1, 0.3), cell=k, col=_col(0.96, 0.02), flip=(k % 2 == 1))
    save("broadleaf", m, MATS)


def build_vine():
    """Hanging creeper curtain for walls, balustrades and ruin faces (~2.6 m wide, hangs down from local y=0)."""
    r = random.Random(1680)
    m = G.Mesh("vine")
    VC = MI["vine_card"]
    for k in range(7):
        x = -1.15 + k * 0.38 + r.uniform(-0.1, 0.1)
        w = r.uniform(1.0, 1.45)
        h = r.uniform(1.7, 3.0) * (1.0 - 0.25 * abs(x) / 1.2)
        z = r.uniform(-0.08, 0.10)
        sh = r.uniform(0.62, 1.0) if k % 3 else r.uniform(0.45, 0.58)
        # tilt = PI -> card hangs downward from its base point
        card(m, VC, (x, 0.05, z), w, h, yaw=PI / 2 + r.uniform(-0.35, 0.35), tilt=PI + r.uniform(-0.14, 0.10),
             uv=cell_uv(k % 4, 2, 2), double=True, col=_col(sh, r.uniform(-0.03, 0.04)), bend=r.uniform(-0.14, 0.14))
    save("vine", m, MATS)


# ====================================================================== rocks & spires
def build_rocks():
    # boulder_a: broad mossy boulder
    r = random.Random(1660)
    for name, seed, rad, squash, rough, mi, seg, rings in (
        ("boulder_a", 11, 1.0, (1.25, 0.85, 1.05), 0.34, MI["rock_moss"], 16, 11),
        ("boulder_b", 23, 1.0, (1.0, 1.35, 0.9), 0.38, MI["rock"], 15, 11),
        ("boulder_c", 37, 1.0, (1.55, 0.62, 1.1), 0.36, MI["rock_moss"], 16, 10),
        ("rock_small", 41, 1.0, (1.1, 0.6, 1.0), 0.32, MI["rock"], 11, 7),
    ):
        m = G.Mesh(name)
        rr = random.Random(seed)
        R = 1.0 if name != "rock_small" else 0.5
        blob(m, mi, (0, 0.18 * R, 0), R, seed=seed, squash=squash, rough=rough, seg=seg, rings=rings, uv=0.42,
             flat_bottom=-0.33 * R, rx=rr.uniform(-0.15, 0.15), ry=rr.uniform(0, 6.28), col=(0.92, 0.95, 0.95))
        # a couple of small shard stones at the base
        for k in range(3):
            a = rr.uniform(0, 6.28); d = rr.uniform(0.75, 1.05) * R
            blob(m, MI["rock"], (math.cos(a) * d, 0.08 * R, math.sin(a) * d), rr.uniform(0.20, 0.32) * R, seed=seed + k + 3, squash=(1.2, 0.7, 0.9),
                 rough=0.35, seg=8, rings=5, uv=0.45, col=(0.86, 0.9, 0.92))
        save(name, m, MATS)

    # cliff_spire: tall jagged basalt stack
    m = G.Mesh("cliff_spire")
    rr = random.Random(1665)
    H = 7.5
    for k in range(5):
        t = k / 4.0
        rr_ = 1.5 * (1 - 0.55 * t) * rr.uniform(0.85, 1.1)
        cx = rr.uniform(-0.35, 0.35) * t; cz = rr.uniform(-0.35, 0.35) * t
        blob(m, MI["rock"] if k % 2 else MI["rock_moss"], (cx, -0.7 + t * H, cz), rr_, seed=80 + k, squash=(1.0, (H / 5.2) * (1.0 - 0.15 * t), 0.92),
             rough=0.40, seg=12, rings=9, uv=0.4, col=(0.88 - 0.05 * t, 0.92, 0.94))
    save("cliff_spire", m, MATS)

    # stump / driftwood for shoreline
    m = G.Mesh("driftwood")
    rr = random.Random(1666)
    pts = catmull([(-1.4, -0.6, 0.0), (-0.5, 0.25, 0.15), (0.4, 0.32, -0.1), (1.5, 0.05, 0.2)], 12)
    tube(m, MI["bark_pale"], pts, np.linspace(0.16, 0.05, len(pts)), seg=7, uv=0.5, col=(0.86, 0.84, 0.78))
    tube(m, MI["bark_pale"], catmull([(0.1, 0.3, 0.0), (0.35, 0.75, 0.3), (0.75, 0.95, 0.55)], 6), [0.09, 0.07, 0.05, 0.03, 0.03, 0.02], seg=6, uv=0.5)
    save("driftwood", m, MATS)


if __name__ == "__main__":
    which = sys.argv[1:] or ["trees", "reeds", "small", "rocks", "bush", "vine"]
    if "trees" in which:
        build_mangrove("mangrove_a", stems=1, seed=1602, height=4.8)
        build_mangrove("mangrove_b", stems=2, seed=1603, height=5.6)
        build_cypress()
        build_willow()
        build_broadleaf()
    if "reeds" in which:
        build_reeds()
    if "small" in which:
        build_fern(); build_grass_tuft(); build_lotus_pad(); build_lotus_flower()
    if "bush" in which:
        build_shrub("shrub", "sp_shrub", cells=(0, 1, 2, 3), seed=1700, w=(1.8, 2.4), h=(1.5, 2.0), n=5, inner=2)
        build_shrub("shrub_flower", "sp_shrub", cells=(1, 0, 2, 3, 1), seed=1701, w=(1.6, 2.1), h=(1.3, 1.8), n=6, inner=2, height_k=0.95)
        build_shrub("herb_clump", "sp_herb", cells=(0, 1), seed=1702, w=(1.5, 2.0), h=(1.3, 1.8), n=5, inner=1)
        build_tall_grass()
        build_daisy_patch()
    if "vine" in which:
        build_vine()
    if "rocks" in which:
        build_rocks()
