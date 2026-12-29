#!/usr/bin/env python3
"""JALMANDAL foliage atlas generator v2 — realistic painterly leaf atlases (RGBA 2x2).

Each cell is composed from layered, gradient-shaded leaves with midribs, lateral veins, specular
sheen, serrated margins and depth layering (dark back layer -> bright front layer), then downsampled
from 768px working cells to a 512px cell in a 1024px atlas.
Outputs to assets/foliage/: leaf_mangrove, leaf_willow, leaf_cypress, leaf_broadleaf, reed_card,
fern_card, lotus_pad, bush_card, vine_card (.png).
"""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw

FOL = "/storage/emulated/0/JALMANDAL/assets/foliage"
S = 768          # working cell size
OUT = 1024       # final atlas (2x2 cells of 512)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def jit(rng, c, amt=0.14, hue=0.06):
    """Per-leaf colour jitter (brightness + slight warm/cool shift)."""
    k = 1.0 + rng.uniform(-amt, amt)
    w = rng.uniform(-hue, hue)
    return np.clip(np.array(c, np.float32) * np.array([k * (1 + w), k, k * (1 - w)]), 0, 255)


def leaf_img(L, Wd, c_base, c_tip, vein, serr=0.0, asym=0.0, sheen=0.28, shade=1.0, nveins=8,
             shape="oval", rng=None, curl=0.07, tip_dark=0.0):
    """Gradient-shaded leaf image (RGBA PIL), leaf axis along +X (base left, tip right)."""
    L = max(6, int(L)); Wd = max(3, int(Wd))
    pad = 2
    w = L + pad * 2; h = Wd + pad * 2 + 2
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x - pad) / L
    v = (y - (h - 1) * 0.5) / (Wd * 0.5 + 1e-6)
    uc = np.clip(u, 0.0, 1.0)
    if shape == "heart":
        prof = np.sin(uc ** 0.72 * np.pi) ** 0.60 * (0.80 + 0.30 * np.exp(-((uc - 0.24) / 0.17) ** 2))
        prof *= (1.0 - 0.28 * uc)
    elif shape == "lance":
        prof = np.sin(uc ** 0.92 * np.pi) ** 0.92 * (1.0 - 0.30 * uc)
    elif shape == "needle":
        prof = np.sin(uc * np.pi) ** 1.15
    elif shape == "round":
        prof = np.sin(uc ** 0.85 * np.pi) ** 0.48
    else:
        prof = np.sin(uc ** 0.80 * np.pi) ** 0.74
    prof = np.maximum(prof, 0.0)
    if serr > 0:
        prof = prof * (1.0 + serr * 0.5 * np.sin(uc * max(3.0, L / max(5.0, Wd * 0.5)) * np.pi * 2.0))
    inside = (u > 0.0) & (u < 1.0) & (v < prof * (1.0 + asym)) & (v > -prof * (1.0 - asym))
    alpha = inside.astype(np.float32)
    cb = np.array(c_base, np.float32) / 255.0; ct = np.array(c_tip, np.float32) / 255.0
    g = sstep(0.04, 0.96, uc)
    col = cb[None, None, :] * (1 - g[..., None]) + ct[None, None, :] * g[..., None]
    # across-leaf form shading: one half lit, other in shade, plus a crease along the midrib
    vv = np.clip(v, -1.3, 1.3)
    col *= (1.0 - 0.17 * vv)[..., None]
    col *= np.where(v > 0, 1.06, 0.93)[..., None] * (1.0 + curl)
    # wet dark patch near the tip on some leaves
    if tip_dark > 0:
        td = sstep(0.72, 1.0, uc)[..., None] * tip_dark
        col *= (1.0 - td)
    # midrib
    wm = max(0.05, 1.25 / Wd)
    mid = np.exp(-(v / wm) ** 2)
    vc = np.array(vein, np.float32) / 255.0
    col = col * (1 - 0.58 * mid[..., None]) + vc[None, None, :] * 0.58 * mid[..., None]
    # lateral veins: diagonal stripes running from the midrib toward the margin
    if nveins > 0:
        phase = uc * nveins * 2.0 - np.abs(v) * 1.75
        lv = np.exp(-((phase - np.round(phase)) / 0.085) ** 2)
        lat = lv * (np.abs(v) > 0.08) * (np.abs(v) < 0.88) * (uc > 0.05) * (uc < 0.94) * 0.36
        col = col * (1 - lat[..., None]) + vc[None, None, :] * lat[..., None]
    # specular sheen band
    hl = np.exp(-((v + 0.40) / 0.27) ** 2) * sstep(0.10, 0.40, uc) * (1 - sstep(0.52, 0.86, uc))
    col += hl[..., None] * sheen * np.array([0.42, 0.50, 0.34], np.float32)[None, None, :]
    # darker curled margin
    edge = 1.0 - 0.26 * np.clip(np.abs(v) / np.maximum(prof, 0.03), 0, 1) ** 4
    col *= edge[..., None]
    # organic mottling + subtle per-pixel noise
    if rng is not None:
        col *= (1.0 + np.random.RandomState(rng.randint(0, 2 ** 31)).normal(0, 0.028, (h, w, 1)).astype(np.float32))
    col *= shade
    rgba = np.zeros((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(col, 0, 1)
    rgba[..., 3] = alpha
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")


def stamp(dst, leaf, x, y, ang, flip=False):
    """Paste leaf centred at (x, y), axis rotated to angle `ang` (radians, +X = right, +Y = down)."""
    im = leaf.transpose(Image.FLIP_TOP_BOTTOM) if flip else leaf
    deg = -math.degrees(ang)
    if abs(deg) > 0.05:
        im = im.rotate(deg, resample=Image.BICUBIC, expand=True)
    w, h = im.size
    dst.paste(im, (int(round(x - w * 0.5)), int(round(y - h * 0.5))), im)


def bez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1])


def draw_twig(d, pts, col, w0, w1):
    """Tapered twig polyline."""
    n = len(pts) - 1
    for i in range(n):
        t = i / max(1, n - 1)
        ww = max(1, int(round(w0 * (1 - t) + w1 * t)))
        d.line([pts[i], pts[i + 1]], fill=col, width=ww)
        if ww > 2:
            d.ellipse([pts[i][0] - ww / 2, pts[i][1] - ww / 2, pts[i][0] + ww / 2, pts[i][1] + ww / 2], fill=col)


def new_cell():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def save_atlas(cells, name):
    atlas = Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))
    for i, im in enumerate(cells):
        atlas.paste(im.resize((OUT // 2, OUT // 2), Image.LANCZOS), ((i % 2) * (OUT // 2), (i // 2) * (OUT // 2)))
    atlas.save(os.path.join(FOL, name), optimize=True)
    print("  wrote", name, atlas.size)


# ============================================================================ 1. mangrove — glossy oval leaves on fanning twigs
def atlas_mangrove():
    cells = []
    for cell in range(4):
        rng = random.Random(3100 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        bx, by = S * (0.46 + rng.uniform(-0.05, 0.05)), S * 0.985
        nb = 5
        twigs = []
        for b in range(nb):
            ang = -math.pi / 2 + (b - (nb - 1) / 2) * 0.56 + rng.uniform(-0.10, 0.10)
            ln = S * rng.uniform(0.56, 0.84) * (1.0 - 0.10 * abs(b - (nb - 1) / 2))
            ex = bx + math.cos(ang) * ln; ey = by + math.sin(ang) * ln
            mx = bx + math.cos(ang + rng.uniform(-0.22, 0.22)) * ln * 0.52
            my = by + math.sin(ang + rng.uniform(-0.22, 0.22)) * ln * 0.52
            twigs.append((b, (bx, by), (mx, my), (ex, ey), ang, ln))
        # back layer: darker twigs and leaves (offset), then front layer
        for layer, (tw_scale, dark) in enumerate(((0.86, 0.62), (1.0, 1.0))):
            for (b, p0, p1, p2, ang, ln) in twigs:
                p0_ = (p0[0] + (1 - layer) * rng.uniform(-18, 18), p0[1])
                p2_ = (p0_[0] + (p2[0] - p0[0]) * tw_scale, p0_[1] + (p2[1] - p0[1]) * tw_scale)
                p1_ = (p0_[0] + (p1[0] - p0[0]) * tw_scale, p0_[1] + (p1[1] - p0[1]) * tw_scale)
                pts = [bez(p0_, p1_, p2_, t / 14) for t in range(15)]
                draw_twig(d, pts, (int(66 * dark), int(54 * dark), int(38 * dark), 255), S * 0.016 * tw_scale, S * 0.006)
                nl = 11 if layer == 0 else 13
                for k in range(nl):
                    t = 0.16 + 0.84 * k / (nl - 1)
                    px, py = bez(p0_, p1_, p2_, t)
                    tx, ty = 2 * (1 - t) * (p1_[0] - p0_[0]) + 2 * t * (p2_[0] - p1_[0]), 2 * (1 - t) * (p1_[1] - p0_[1]) + 2 * t * (p2_[1] - p1_[1])
                    tang = math.atan2(ty, tx)
                    sides = (1, -1) if k < nl - 1 else (0,)
                    for side in sides:
                        la = tang + side * rng.uniform(0.72, 1.25)
                        ll = S * rng.uniform(0.135, 0.185) * (1.08 - 0.22 * t) * tw_scale
                        wd = ll * rng.uniform(0.46, 0.56)
                        if rng.random() < 0.50:
                            cb, ct = (26, 60, 38), (66, 118, 60)
                        elif rng.random() < 0.6:
                            cb, ct = (34, 76, 40), (94, 142, 66)
                        else:
                            cb, ct = (42, 74, 34), (128, 148, 62)   # sun-yellowed
                        if layer == 0:
                            cb = np.array(cb) * 0.62; ct = np.array(ct) * 0.62
                        sh = (0.80 + 0.25 * t) * (0.65 + 0.35 * layer) * rng.uniform(0.9, 1.08)
                        leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (20, 46, 34),
                                        serr=0.04, asym=rng.uniform(-0.12, 0.12), sheen=0.42, shade=sh, nveins=7,
                                        shape="oval", rng=rng, curl=0.09, tip_dark=rng.uniform(0, 0.12))
                        cx = px + math.cos(la) * ll * 0.46; cy = py + math.sin(la) * ll * 0.46
                        stamp(im, leaf, cx, cy, la, flip=rng.random() < 0.5)
        cells.append(im)
    save_atlas(cells, "leaf_mangrove.png")


# ============================================================================ 2. willow — drooping strands of lanceolate leaves
def atlas_willow():
    cells = []
    for cell in range(4):
        rng = random.Random(3200 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        nstr = 10
        strands = []
        for s in range(nstr):
            x0 = S * (0.5 + rng.uniform(-0.30, 0.30)); y0 = S * rng.uniform(0.0, 0.06)
            sway = rng.uniform(-0.13, 0.13); ln = S * rng.uniform(0.58, 0.95) * (1.0 - 0.30 * abs(x0 / S - 0.5))
            strands.append((x0, y0, sway, ln))
        strands.sort(key=lambda q: rng.random())
        for si, (x0, y0, sway, ln) in enumerate(strands):
            layer = 0.60 if si < 3 else 1.0
            pts = []
            for k in range(26):
                t = k / 25
                pts.append((x0 + sway * S * t * t + math.sin(t * 6.4 + si * 1.7) * S * 0.016, y0 + ln * t))
            draw_twig(d, pts, (int(96 * layer), int(84 * layer), int(48 * layer), 255), S * 0.0065, S * 0.003)
            for k in range(3, 25):
                t = k / 25
                px, py = pts[k]
                nleaf = 2 if rng.random() < 0.75 else 1
                for q in range(nleaf):
                    side = 1 if (k + q) % 2 == 0 else -1
                    la = math.pi / 2 + side * rng.uniform(0.26, 0.66)
                    ll = S * rng.uniform(0.085, 0.135) * (0.85 + 0.25 * t)
                    wd = ll * rng.uniform(0.22, 0.30)
                    r = rng.random()
                    if r < 0.45:
                        cb, ct = (60, 88, 42), (140, 160, 78)
                    elif r < 0.8:
                        cb, ct = (78, 104, 44), (172, 182, 92)
                    else:
                        cb, ct = (120, 130, 52), (186, 176, 84)   # yellowing strand
                    cb = np.array(cb) * layer; ct = np.array(ct) * layer
                    leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (58, 80, 40),
                                    shape="lance", sheen=0.34, shade=rng.uniform(0.86, 1.08), nveins=6, rng=rng, curl=0.08)
                    stamp(im, leaf, px + math.cos(la) * ll * 0.44, py + math.sin(la) * ll * 0.44 + rng.uniform(-3, 3), la, flip=rng.random() < 0.5)
        cells.append(im)
    save_atlas(cells, "leaf_willow.png")


# ============================================================================ 3. cypress — feathery flat scale-leaf sprays
def atlas_cypress():
    cells = []
    for cell in range(4):
        rng = random.Random(3300 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        bx, by = S * 0.5, S * 0.99
        nspray = 6
        for sp in range(nspray):
            layer = 0.62 if sp < 2 else 1.0
            ang = -math.pi / 2 + (sp - (nspray - 1) / 2) * 0.30 + rng.uniform(-0.07, 0.07)
            ln = S * rng.uniform(0.62, 0.92) * (1.0 - 0.08 * abs(sp - (nspray - 1) / 2))
            ex = bx + math.cos(ang) * ln; ey = by + math.sin(ang) * ln
            mx = bx + math.cos(ang + rng.uniform(-0.14, 0.14)) * ln * 0.5
            my = by + math.sin(ang + rng.uniform(-0.14, 0.14)) * ln * 0.5
            pts = [bez((bx, by), (mx, my), (ex, ey), t / 18) for t in range(19)]
            draw_twig(d, pts, (int(52 * layer), int(44 * layer), int(32 * layer), 255), S * 0.008, S * 0.003)
            # side branchlets (pinnate) with dense overlapping scale-leaves
            for k in range(2, 19):
                t = k / 18
                px, py = pts[k]
                tang = math.atan2(pts[k][1] - pts[k - 1][1], pts[k][0] - pts[k - 1][0])
                bl = S * 0.19 * (1.0 - t * 0.78) * rng.uniform(0.85, 1.1)
                for side in (-1, 1):
                    ba = tang + side * rng.uniform(0.72, 0.95)
                    bx1 = px + math.cos(ba) * bl; by1 = py + math.sin(ba) * bl
                    bmx = px + math.cos(ba - side * 0.18) * bl * 0.5; bmy = py + math.sin(ba - side * 0.18) * bl * 0.5
                    bpts = [bez((px, py), (bmx, bmy), (bx1, by1), u / 5) for u in range(6)]
                    draw_twig(d, bpts, (int(50 * layer), int(44 * layer), int(32 * layer), 255), max(1, S * 0.004), 1)
                    for q in range(1, 6):
                        u = q / 5
                        qx, qy = bpts[q]
                        for s2 in (-1, 1):
                            la = ba + s2 * rng.uniform(0.45, 0.9)
                            ll = S * rng.uniform(0.036, 0.058) * (1.15 - 0.45 * u)
                            wd = ll * rng.uniform(0.42, 0.58)
                            r = rng.random()
                            if r < 0.5:
                                cb, ct = (22, 48, 42), (52, 88, 66)
                            elif r < 0.85:
                                cb, ct = (30, 60, 46), (70, 106, 74)
                            else:
                                cb, ct = (42, 68, 44), (96, 122, 72)   # fresh tip growth
                            if layer < 1.0:
                                cb = np.array(cb) * 0.62; ct = np.array(ct) * 0.62
                            leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (24, 46, 36),
                                            shape="lance", sheen=0.22, shade=rng.uniform(0.86, 1.1) * (0.72 + 0.28 * layer),
                                            nveins=0, rng=rng, curl=0.06)
                            stamp(im, leaf, qx + math.cos(la) * ll * 0.42, qy + math.sin(la) * ll * 0.42, la, flip=rng.random() < 0.5)
                # scales directly along the main rachis
                for s2 in (-1, 1):
                    la = tang + s2 * rng.uniform(0.5, 0.8)
                    ll = S * rng.uniform(0.03, 0.045)
                    leaf = leaf_img(ll, ll * 0.45, (int(24 * layer), int(52 * layer), int(44 * layer)), (int(58 * layer), int(96 * layer), int(70 * layer)),
                                    (26, 48, 38), shape="lance", sheen=0.2, nveins=0, rng=rng)
                    stamp(im, leaf, px + math.cos(la) * ll * 0.4, py + math.sin(la) * ll * 0.4, la)
        # pointed leader tip
        for k in range(4):
            la = -math.pi / 2 + (k - 1.5) * 0.25
            ll = S * 0.09
            leaf = leaf_img(ll, ll * 0.34, (36, 70, 50), (86, 118, 76), (30, 54, 42), shape="lance", sheen=0.2, nveins=0, rng=rng)
            stamp(im, leaf, S * 0.5 + math.cos(la) * S * 0.38, S * 0.06 + math.sin(la) * S * 0.02, la)
        cells.append(im)
    save_atlas(cells, "leaf_cypress.png")


# ============================================================================ 4. broadleaf — tropical peepal/banyan cluster
def atlas_broadleaf():
    cells = []
    for cell in range(4):
        rng = random.Random(3400 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        bx, by = S * (0.5 + rng.uniform(-0.04, 0.04)), S * 0.99
        nb = 4
        forks = []
        for b in range(nb):
            ang = -math.pi / 2 + (b - (nb - 1) / 2) * 0.50 + rng.uniform(-0.10, 0.10)
            ln = S * rng.uniform(0.40, 0.56)
            ex = bx + math.cos(ang) * ln + rng.uniform(-0.04, 0.04) * S; ey = by + math.sin(ang) * ln
            mx = bx + math.cos(ang + rng.uniform(-0.3, 0.3)) * ln * 0.55; my = by + math.sin(ang) * ln * 0.55
            forks.append(((bx, by), (mx, my), (ex, ey), ang))
        for layer, dark in enumerate((0.60, 1.0)):
            for (p0, p1, p2, ang) in forks:
                p0_ = (p0[0] + (1 - layer) * rng.uniform(-26, 26), p0[1])
                pts = [bez(p0_, p1, p2, t / 12) for t in range(13)]
                pts = [(q[0] + (1 - layer) * rng.uniform(-10, 10), q[1]) for q in pts]
                draw_twig(d, pts, (int(72 * dark), int(58 * dark), int(40 * dark), 255), S * 0.020, S * 0.007)
                # leaf rosette at 3 points along the upper half of the fork
                for (tt, nleaf, sc) in ((0.55, 5, 0.78), (0.82, 7, 0.92), (1.0, 8, 1.0)):
                    cx, cy = bez(p0_, p1, p2, tt)
                    for k in range(nleaf):
                        la = ang + (k - (nleaf - 1) / 2) * 0.52 + rng.uniform(-0.16, 0.16)
                        ll = S * rng.uniform(0.21, 0.29) * sc * (0.92 + 0.12 * layer)
                        wd = ll * rng.uniform(0.60, 0.72)
                        r = rng.random()
                        if r < 0.42:
                            cb, ct = (24, 62, 28), (70, 128, 44)
                        elif r < 0.80:
                            cb, ct = (34, 76, 32), (96, 144, 52)
                        else:
                            cb, ct = (52, 88, 34), (134, 152, 60)
                        if layer == 0:
                            cb = np.array(cb) * 0.6; ct = np.array(ct) * 0.6
                        leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (148, 164, 92),
                                        shape="heart", serr=0.025, asym=rng.uniform(-0.08, 0.08), sheen=0.34,
                                        shade=rng.uniform(0.9, 1.06) * (0.86 + 0.14 * layer), nveins=8, rng=rng,
                                        curl=0.10, tip_dark=rng.uniform(0, 0.10))
                        rr = S * rng.uniform(0.03, 0.09) * sc
                        stamp(im, leaf, cx + math.cos(la) * (ll * 0.42 + rr), cy + math.sin(la) * (ll * 0.42 + rr), la, flip=rng.random() < 0.5)
        cells.append(im)
    save_atlas(cells, "leaf_broadleaf.png")


# ============================================================================ 5. reeds — tall blades + cattail heads
def atlas_reeds():
    cells = []
    for cell in range(4):
        rng = random.Random(3500 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        blades = []
        nbl = 78
        for b in range(nbl):
            bx = S * (0.5 + rng.uniform(-0.30, 0.30))
            lean = rng.uniform(-0.95, 0.95)
            layer = 0.55 if b < 18 else 1.0
            h = S * rng.uniform(0.36, 0.90) * (1.0 - 0.26 * min(1.0, abs(lean))) * (0.8 + 0.2 * layer)
            max_h = (S * 0.47) / max(abs(lean), 0.06)
            h = min(h, max_h, S * 0.92)
            w0 = S * rng.uniform(0.008, 0.017) * (0.8 + 0.2 * layer)
            g = rng.random()
            base = np.array([34 + 20 * g, 68 + 26 * g, 40 + 14 * g], np.float32) * layer
            tip = np.array([124 + 34 * g, 150 + 26 * g, 76 + 20 * g], np.float32) * (0.86 + 0.14 * layer)
            blades.append((bx, lean, h, w0, base, tip, g))
        blades.sort(key=lambda q: q[5].mean())   # darker back blades first
        for (bx, lean, h, w0, base, tip, g) in blades:
            segs = 10
            left, right = [], []
            for s in range(segs + 1):
                t = s / segs
                x = bx + lean * h * (t ** 1.8)
                y = S * 0.99 - h * t
                w = w0 * (1 - t) ** 0.75 + 0.4
                left.append((x - w, y)); right.append((x + w, y))
            for s in range(segs):
                t = s / segs
                c0 = base * (1 - t) + tip * t
                c1 = base * (1 - (t + 1 / segs)) + tip * (t + 1 / segs)
                cm = tuple(int(v) for v in np.clip((c0 + c1) * 0.5, 0, 255)) + (255,)
                d.polygon([left[s], left[s + 1], right[s + 1], right[s]], fill=cm)
                # highlight stripe along one side
                if s < segs - 1:
                    hl = 0.5 * (left[s][0] + right[s][0]), 0.5 * (left[s][1] + right[s][1])
                    d.line([hl, (0.5 * (left[s + 1][0] + right[s + 1][0]), 0.5 * (left[s + 1][1] + right[s + 1][1]))],
                           fill=tuple(int(v) for v in np.clip(c1 * 1.18 + 12, 0, 255)) + (255,), width=max(1, int(w0 * 0.5)))
            if rng.random() < 0.20:
                # cattail: thin stalk + velvety brown sausage head
                tx, ty = bx + lean * h * 0.90, S * 0.99 - h * 0.90
                sw = S * 0.019
                d.line([(tx, ty + S * 0.10), (tx, ty)], fill=(86, 108, 58, 255), width=max(2, int(S * 0.005)))
                for k in range(14):
                    a = rng.uniform(0, 6.28)
                    oy = rng.uniform(-0.085, 0.012) * S
                    d.ellipse([tx - sw + rng.uniform(-2, 2), ty + oy - sw * 0.9, tx + sw + rng.uniform(-2, 2), ty + oy + sw * 0.9],
                              fill=(int(88 + rng.uniform(-14, 16)), int(58 + rng.uniform(-10, 12)), 34, 255))
                d.ellipse([tx - sw * 0.35, ty - sw * 1.9, tx + sw * 0.1, ty + sw * 0.3], fill=(128, 88, 52, 170))
        cells.append(im)
    save_atlas(cells, "reed_card.png")


# ============================================================================ 6. fern — arching fronds with pinnate leaflets
def atlas_fern():
    cells = []
    for cell in range(4):
        rng = random.Random(3600 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        bx, by = S * 0.5, S * 0.985
        nf = 7
        for f in range(nf):
            layer = 0.58 if f in (0, 1) else 1.0
            ang = -math.pi / 2 + (f - (nf - 1) / 2) * 0.38 + rng.uniform(-0.08, 0.08)
            ln = S * rng.uniform(0.62, 0.90) * (1.0 - 0.10 * abs(f - (nf - 1) / 2))
            curl = rng.uniform(0.14, 0.30) * (1 if f >= (nf - 1) / 2 else 0.7)
            pts = []
            for k in range(25):
                t = k / 24
                px = bx + math.cos(ang) * ln * t - math.sin(ang) * curl * ln * t * t * 0.55
                py = by + math.sin(ang) * ln * t + math.cos(ang) * curl * ln * t * t * 0.55
                pts.append((px, py))
            draw_twig(d, pts, (int(64 * layer), int(86 * layer), int(42 * layer), 255), S * 0.010 * (0.7 + 0.3 * layer), S * 0.003)
            # pinnae
            for k in range(3, 25):
                t = k / 24
                px, py = pts[k]
                tang = math.atan2(pts[k][1] - pts[k - 1][1], pts[k][0] - pts[k - 1][0])
                pl = S * 0.175 * (1 - t) ** 0.68 + S * 0.022
                for side in (-1, 1):
                    la = tang + side * rng.uniform(1.08, 1.36)
                    nleaf = 6
                    for q in range(nleaf):
                        u = (q + 0.5) / nleaf
                        lx = px + math.cos(la) * pl * u; ly = py + math.sin(la) * pl * u
                        ll = S * rng.uniform(0.045, 0.062) * (1.25 - 0.72 * u) * (1.05 - 0.35 * t) * (0.9 + 0.12 * layer)
                        wd = ll * rng.uniform(0.36, 0.46)
                        r = rng.random()
                        if r < 0.55:
                            cb, ct = (38, 92, 48), (86, 140, 66)
                        elif r < 0.85:
                            cb, ct = (50, 108, 54), (116, 160, 76)
                        else:
                            cb, ct = (84, 122, 50), (148, 168, 74)   # young frond
                        if layer < 1.0:
                            cb = np.array(cb) * 0.62; ct = np.array(ct) * 0.62
                        leaf = leaf_img(ll, wd, jit(rng, cb, 0.07), jit(rng, ct, 0.07), (112, 146, 78),
                                        shape="lance", serr=0.10, sheen=0.26, shade=rng.uniform(0.86, 1.08) * (0.84 + 0.16 * layer),
                                        nveins=4, rng=rng, curl=0.07)
                        stamp(im, leaf, lx, ly, la + side * rng.uniform(0.0, 0.25), flip=rng.random() < 0.5)
        cells.append(im)
    save_atlas(cells, "fern_card.png")


# ============================================================================ 7. lotus pad — veined waxy pad with droplets
def atlas_lotus_pad():
    cells = []
    for cell in range(4):
        rng = random.Random(3700 + cell)
        cx, cy = S * 0.5, S * 0.5
        R = S * 0.455
        notch = rng.uniform(0, 2 * math.pi)
        y, x = np.mgrid[0:S, 0:S].astype(np.float32)
        dx = x - cx; dy = y - cy
        r = np.sqrt(dx * dx + dy * dy) / R
        th = np.arctan2(dy, dx)
        # wavy lobed rim
        rim = 1.0 + 0.030 * np.sin(th * 7 + cell * 1.3) + 0.018 * np.sin(th * 13 + 0.7)
        # notch wedge
        dn = np.abs(((th - notch + np.pi) % (2 * np.pi)) - np.pi)
        wedge = dn < (0.055 + 0.14 * np.clip(r - 0.25, 0, 1))
        inside = (r < rim * 0.985) & (~wedge)
        alpha = inside.astype(np.float32)
        # base colours: deep centre -> teal-green mid -> lighter yellow-green rim
        c0 = np.array([22, 62, 46], np.float32) / 255; c1 = np.array([38, 92, 64], np.float32) / 255; c2 = np.array([86, 132, 74], np.float32) / 255
        t1 = sstep(0.0, 0.55, r)[..., None]; t2 = sstep(0.55, 1.0, r)[..., None]
        col = c0 * (1 - t1) + c1 * t1
        col = col * (1 - t2) + c2 * t2
        # radial veins
        nv = 22
        va = (th - notch) / (2 * np.pi) * nv
        vd = np.abs(va - np.round(va)) / nv * (2 * np.pi) * np.maximum(r, 0.05)
        vein = np.exp(-(vd / 0.012) ** 2) * sstep(0.06, 0.2, r) * (1 - sstep(0.93, 1.0, r))
        col = col * (1 - 0.45 * vein[..., None]) + np.array([118, 156, 96], np.float32)[None, None, :] / 255 * 0.45 * vein[..., None]
        # centre hub + specular waxy sheen (soft top-left light)
        hub = np.exp(-(r / 0.09) ** 2)
        col = col * (1 - 0.5 * hub[..., None]) + np.array([96, 128, 72], np.float32)[None, None, :] / 255 * 0.5 * hub[..., None]
        sheen = np.exp(-(((dx + 0.22 * R) ** 2 + (dy + 0.26 * R) ** 2) / (0.34 * R) ** 2)) * 0.26
        col += sheen[..., None] * np.array([0.62, 0.78, 0.72], np.float32)[None, None, :]
        # mottling + radial streaks
        n = np.random.RandomState(rng.randint(0, 2 ** 31)).normal(0, 0.03, (S, S, 1)).astype(np.float32)
        streak = 0.05 * np.sin(th * 46 + rng.uniform(0, 6)) * (r ** 1.5)
        col = col * (1 + n + streak[..., None] * 0.6)
        # rim highlight
        rimh = sstep(0.93, 0.985, r) * (1 - sstep(0.985, 1.03, r))
        col = col * (1 - 0.5 * rimh[..., None]) + np.array([132, 166, 104], np.float32)[None, None, :] / 255 * 0.5 * rimh[..., None]
        rgba = np.zeros((S, S, 4), np.float32)
        rgba[..., :3] = np.clip(col, 0, 1); rgba[..., 3] = alpha
        im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        # water droplets with dark underside + bright specular dot
        for k in range(rng.randint(3, 7)):
            a = rng.uniform(0, 6.28); rr = R * rng.uniform(0.18, 0.80)
            px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            dw = S * rng.uniform(0.012, 0.026)
            d.ellipse([px - dw, py - dw * 0.55 + dw * 0.25, px + dw, py + dw * 0.55 + dw * 0.25], fill=(10, 30, 24, 120))
            d.ellipse([px - dw, py - dw * 0.6, px + dw, py + dw * 0.55], fill=(150, 196, 180, 150))
            d.ellipse([px - dw * 0.55, py - dw * 0.45, px - dw * 0.05, py - dw * 0.12], fill=(236, 248, 244, 220))
        cells.append(im)
    save_atlas(cells, "lotus_pad.png")


# ============================================================================ 8. bush — flowering shrub sprigs
def flower_img(size, petal_col, centre_col, rng, petals=5):
    n = int(size) | 1
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    dx = (x - n * 0.5) / (n * 0.5); dy = (y - n * 0.5) / (n * 0.5)
    r = np.sqrt(dx * dx + dy * dy); th = np.arctan2(dy, dx)
    # petal rosette
    pr = np.cos(th * petals) * 0.5 + 0.5
    rad = 0.42 + 0.52 * pr
    ins = r < rad
    a = ins.astype(np.float32)
    shade = 0.72 + 0.34 * (1 - np.clip(r / np.maximum(rad, 0.05), 0, 1)) + 0.10 * np.sin(th * petals + 0.5)
    col = np.array(petal_col, np.float32)[None, None, :] / 255 * (shade[..., None] * (1.0 - 0.25 * np.clip(dy, 0, 1)[..., None]))
    # creases between petals
    cr = np.exp(-((pr / 0.06) ** 2)) * 0.35
    col *= (1 - cr[..., None])
    hub = r < 0.24
    col[hub] = np.array(centre_col, np.float32) / 255
    col[hub & (r < 0.14)] *= 0.72
    rgba = np.zeros((n, n, 4), np.float32)
    rgba[..., :3] = np.clip(col, 0, 1); rgba[..., 3] = a
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")


def atlas_bush():
    cells = []
    schemes = [((240, 240, 232), (226, 190, 70)), ((244, 170, 190), (250, 214, 110)), ((236, 128, 92), (250, 200, 90)), ((176, 96, 190), (250, 220, 120))]
    for cell in range(4):
        rng = random.Random(3800 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        bx, by = S * 0.5, S * 0.99
        ntw = 7
        twigs = []
        for k in range(ntw):
            ang = -math.pi / 2 + (k - (ntw - 1) / 2) * 0.32 + rng.uniform(-0.08, 0.08)
            ln = S * rng.uniform(0.50, 0.86) * (1.0 - 0.14 * abs(k - (ntw - 1) / 2))
            p2 = (bx + math.cos(ang) * ln, by + math.sin(ang) * ln)
            p1 = (bx + math.cos(ang + rng.uniform(-0.25, 0.25)) * ln * 0.55, by + math.sin(ang + rng.uniform(-0.25, 0.25)) * ln * 0.55)
            twigs.append((ang, (bx, by), p1, p2))
        for layer, dark in ((0.62, 0.66), (1.0, 1.0)):
            for (ang, p0, p1, p2) in twigs:
                p0_ = (p0[0] + (1 - layer) * rng.uniform(-24, 24), p0[1])
                pts = [bez(p0_, p1, p2, t / 10) for t in range(11)]
                draw_twig(d, pts, (int(70 * dark), int(56 * dark), int(38 * dark), 255), S * 0.012, S * 0.004)
                for k in range(2, 11):
                    t = k / 10
                    px, py = pts[k]
                    for side in (-1, 1):
                        la = ang + side * rng.uniform(0.6, 1.25)
                        ll = S * rng.uniform(0.085, 0.130) * (1.06 - 0.18 * t)
                        wd = ll * rng.uniform(0.50, 0.64)
                        r = rng.random()
                        if r < 0.5:
                            cb, ct = (28, 64, 34), (74, 122, 52)
                        else:
                            cb, ct = (40, 78, 36), (104, 142, 60)
                        if layer < 1.0:
                            cb = np.array(cb) * 0.62; ct = np.array(ct) * 0.62
                        leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (110, 132, 76),
                                        shape="oval", serr=0.05, sheen=0.30, shade=rng.uniform(0.88, 1.08) * (0.82 + 0.18 * layer),
                                        nveins=6, rng=rng, curl=0.08)
                        stamp(im, leaf, px + math.cos(la) * ll * 0.5, py + math.sin(la) * ll * 0.5, la, flip=rng.random() < 0.5)
                if cell < 3:
                    # flower clusters near the tips
                    for (tt, nf_) in ((0.72, 2), (0.90, 3)):
                        fx, fy = bez(p0_, p1, p2, tt)
                        for q in range(nf_):
                            pc = schemes[cell][0] if rng.random() < 0.8 else jit(rng, schemes[cell][0], 0.1)
                            fl = flower_img(S * rng.uniform(0.085, 0.115), pc, schemes[cell][1], rng, petals=5)
                            if layer < 1.0:
                                arr = np.array(fl, np.float32); arr[..., :3] *= 0.62; fl = Image.fromarray(arr.astype(np.uint8), "RGBA")
                            stamp(im, fl, fx + rng.uniform(-0.07, 0.07) * S, fy + rng.uniform(-0.07, 0.07) * S, 0.0)
                else:
                    # pure-leaf cell: a few berries
                    if rng.random() < 0.5:
                        fx, fy = bez(p0_, p1, p2, 0.9)
                        for q in range(3):
                            bl = leaf_img(S * 0.035, S * 0.035, (110, 30, 40), (190, 60, 66), (150, 130, 70), shape="round", sheen=0.5, nveins=0, rng=rng)
                            bxq, byq = fx + rng.uniform(-0.05, 0.05) * S, fy + rng.uniform(-0.05, 0.05) * S
                            stamp(im, bl, bxq, byq, 0.0)
        cells.append(im)
    save_atlas(cells, "bush_card.png")


# ============================================================================ 9. vine — hanging creeper strands with heart leaves
def atlas_vine():
    cells = []
    for cell in range(4):
        rng = random.Random(3900 + cell)
        im = new_cell(); d = ImageDraw.Draw(im)
        nstr = 9
        strands = []
        for s in range(nstr):
            x0 = S * (0.5 + rng.uniform(-0.34, 0.34)); ln = S * rng.uniform(0.50, 0.95) * (1.0 - 0.25 * abs(x0 / S - 0.5))
            sway = rng.uniform(-0.16, 0.16)
            strands.append((x0, ln, sway, rng.uniform(0, 6)))
        strands.sort(key=lambda q: q[1])
        for si, (x0, ln, sway, ph) in enumerate(strands):
            layer = 0.62 if si < 3 else 1.0
            pts = [(x0 + sway * S * (k / 24) ** 2 + math.sin((k / 24) * 5.0 + ph) * S * 0.022, ln * (k / 24)) for k in range(25)]
            draw_twig(d, pts, (int(62 * layer), int(84 * layer), int(42 * layer), 255), S * 0.007, S * 0.003)
            for k in range(1, 25):
                t = k / 24
                px, py = pts[k]
                side = 1 if k % 2 == 0 else -1
                la = math.pi / 2 + side * rng.uniform(0.55, 1.05)
                ll = S * rng.uniform(0.10, 0.145) * (1.06 - 0.2 * t)
                wd = ll * rng.uniform(0.60, 0.72)
                r = rng.random()
                cb, ct = ((26, 66, 34), (72, 122, 50)) if r < 0.6 else ((38, 78, 34), (98, 136, 58))
                if layer < 1.0:
                    cb = np.array(cb) * 0.62; ct = np.array(ct) * 0.62
                leaf = leaf_img(ll, wd, jit(rng, cb, 0.08), jit(rng, ct, 0.08), (118, 138, 78),
                                shape="heart", sheen=0.34, shade=rng.uniform(0.86, 1.08) * (0.84 + 0.16 * layer), nveins=6, rng=rng, curl=0.09)
                stamp(im, leaf, px + math.cos(la) * ll * 0.45, py + math.sin(la) * ll * 0.45, la, flip=rng.random() < 0.5)
                if k % 5 == 0:
                    # curly tendril
                    ta = la + side * 0.9
                    tx, ty = px + math.cos(ta) * S * 0.05, py + math.sin(ta) * S * 0.05
                    d.arc([tx - S * 0.022, ty - S * 0.022, tx + S * 0.022, ty + S * 0.022], 0, 300,
                          fill=(int(120 * layer), int(150 * layer), int(84 * layer), 255), width=2)
        cells.append(im)
    save_atlas(cells, "vine_card.png")


if __name__ == "__main__":
    os.makedirs(FOL, exist_ok=True)
    which = sys.argv[1:] if len(sys.argv) > 1 else ["mangrove", "willow", "cypress", "broadleaf", "reeds", "fern", "lotus", "bush", "vine"]
    table = {"mangrove": atlas_mangrove, "willow": atlas_willow, "cypress": atlas_cypress, "broadleaf": atlas_broadleaf,
             "reeds": atlas_reeds, "fern": atlas_fern, "lotus": atlas_lotus_pad, "bush": atlas_bush, "vine": atlas_vine}
    for nm in which:
        print("building", nm)
        table[nm]()
    print("done")
