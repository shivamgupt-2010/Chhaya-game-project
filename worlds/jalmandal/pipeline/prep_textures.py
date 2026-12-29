#!/usr/bin/env python3
"""JALMANDAL texture preparation:
  - 512px PBR prop sets (albedo + normal + ORM) derived from CC0 source layers, re-graded to the
    wet blue-hour water-kingdom palette with algae/moss/water-stain weathering
  - procedural sets: verdigris bronze, antique gilt, wrought iron, slate roof tile, weathered plaster
  - procedural foliage atlases (RGBA 2x2): mangrove, willow, cypress, reeds, fern, lotus pad
  - world textures: tiling water normal maps, caustic network, mist sprite
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

ROOT = "/storage/emulated/0/JALMANDAL"
TEX = os.path.join(ROOT, "assets/textures")
SRC = os.path.join(TEX, "src")
OUT = os.path.join(TEX, "props")
FOL = os.path.join(ROOT, "assets/foliage")
WORLD = os.path.join(TEX, "world")
for d in (OUT, FOL, WORLD):
    os.makedirs(d, exist_ok=True)

# ====================================================================== helpers
def grade(rgb, gain, sat):
    rgb = rgb * np.array(gain, dtype=np.float32)
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    rgb = lum[..., None] + (rgb - lum[..., None]) * sat
    return np.clip(rgb, 0, 1)


def load_rgb(path, size=512):
    return np.asarray(Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0


def smoothstep01(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def tile_noise(rng, xx, yy, f0, f1, octaves=3):
    acc = np.zeros_like(xx)
    amp = 1.0; tot = 0.0
    for o in range(octaves):
        for _ in range(4):
            fx = int(rng.integers(f0 * (2 ** o), max(f0 * (2 ** o) + 1, f1 * (2 ** o))))
            fy = int(rng.integers(-fx, fx + 1))
            ph = rng.uniform(0, 6.283)
            acc += amp * np.sin(2 * np.pi * (fx * xx + fy * yy) + ph)
            tot += amp
        amp *= 0.55
    return 0.5 + 0.5 * acc / max(tot, 1e-6) * 1.9


def save_set(name, alb, nrm, ao, rough, metal=0.0):
    Image.fromarray((np.clip(alb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_albedo.jpg"), quality=91)
    Image.fromarray((np.clip(nrm, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_normal.jpg"), quality=92)
    orm = np.stack([np.clip(ao, 0, 1), np.clip(rough, 0, 1), np.full_like(rough, metal)], -1)
    Image.fromarray((orm * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_orm.jpg"), quality=90)


def height_to_normal(h, strength=2.0):
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    nx = -dx * strength; ny = -dy * strength; nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], -1)


YY, XX = np.mgrid[0:512, 0:512].astype(np.float32) / 512.0

# ====================================================================== putty / stone sets
# name: (src, gain rgb, sat, rough floor, rough span, wetness 0..1, moss 0..1, streak 0..1, metal)
SETS = {
    "wet_stone":         ("rock_cliff",  (0.74, 0.86, 0.90), 0.52, 0.46, 0.26, 0.75, 0.55, 0.85, 0.0),
    "wet_stone_dark":    ("mossy_rock",  (0.46, 0.57, 0.62), 0.48, 0.36, 0.24, 0.95, 0.70, 0.70, 0.0),
    "temple_stone":      ("rock_cliff",  (1.16, 1.04, 0.84), 0.60, 0.68, 0.22, 0.35, 0.35, 0.65, 0.0),
    "temple_stone_dark": ("rock_cliff",  (0.86, 0.80, 0.66), 0.58, 0.70, 0.22, 0.35, 0.50, 0.75, 0.0),
    "temple_stone_red":  ("rock_cliff",  (1.22, 0.92, 0.74), 0.68, 0.68, 0.22, 0.35, 0.32, 0.65, 0.0),
    "paving":            ("paving",      (0.78, 0.86, 0.90), 0.50, 0.34, 0.30, 0.90, 0.45, 0.40, 0.0),
    "cobble":            ("cobble",      (0.76, 0.84, 0.88), 0.50, 0.36, 0.30, 0.90, 0.45, 0.45, 0.0),
    "wood":              ("wood",        (0.68, 0.63, 0.55), 0.62, 0.58, 0.20, 0.50, 0.30, 0.60, 0.0),
    "wood_red":          ("wood",        (0.76, 0.48, 0.36), 0.74, 0.52, 0.22, 0.45, 0.25, 0.50, 0.0),
    "bark":              ("bark",        (0.58, 0.60, 0.55), 0.52, 0.78, 0.14, 0.55, 0.65, 0.35, 0.0),
    "rock":              ("rock_cliff",  (0.80, 0.87, 0.90), 0.52, 0.72, 0.18, 0.55, 0.60, 0.50, 0.0),
    "rock_moss":         ("mossy_rock",  (0.60, 0.70, 0.64), 0.58, 0.76, 0.16, 0.55, 0.85, 0.40, 0.0),
    "moss":              ("moss",        (0.48, 0.62, 0.44), 0.72, 0.86, 0.10, 0.55, 0.10, 0.10, 0.0),
    "fabric":            ("fabric",      (1.06, 1.00, 0.88), 0.82, 0.90, 0.08, 0.0, 0.0, 0.10, 0.0),
    "sand":              ("sand",        (0.90, 0.86, 0.74), 0.62, 0.62, 0.20, 0.60, 0.30, 0.20, 0.0),
    "plaster_src":       ("sand",        (0.86, 0.86, 0.80), 0.30, 0.82, 0.14, 0.20, 0.35, 0.80, 0.0),
    "slate_src":         ("rock_cliff",  (0.62, 0.72, 0.78), 0.42, 0.50, 0.24, 0.75, 0.55, 0.70, 0.0),
}

for name, (src, gain, sat, r_floor, r_span, wet, moss_k, streak_k, metal) in SETS.items():
    d = os.path.join(SRC, src)
    alb = load_rgb(os.path.join(d, "albedo.jpg"))
    a = grade(alb, gain, sat)
    rng = np.random.default_rng(abs(hash(name)) % 9973 + 17)
    n_big = tile_noise(rng, XX, YY, 1, 3, 2)
    n_mid = tile_noise(rng, XX, YY, 3, 7, 2)
    n_fine = tile_noise(rng, XX, YY, 9, 22, 2)
    # vertical rain/water streaks (sliding down walls)
    streak = 0.5 + 0.5 * np.sin(2 * np.pi * (XX * 9 + 0.6 * np.sin(2 * np.pi * YY * 2 + 1.0)) + 4.2 * n_big)
    streak = smoothstep01(0.55, 0.92, streak) * smoothstep01(0.25, 0.75, tile_noise(rng, XX, YY, 1, 2, 1))
    dark = 1.0 - 0.30 * streak_k * streak
    a = a * dark[..., None]
    # wetness: darker, slightly bluer/cooler in damp low patches
    damp = smoothstep01(0.35, 0.72, n_big * 0.65 + n_mid * 0.35)
    a = a * (1.0 - 0.16 * wet * damp)[..., None]
    a[..., 2] = np.clip(a[..., 2] * (1.0 + 0.06 * wet * damp), 0, 1)
    # algae / moss: green-teal film growing in the damp, pitted patches
    moss_m = smoothstep01(0.56, 0.86, 0.55 * n_big + 0.45 * n_mid + 0.12 * n_fine) * moss_k
    moss_col = np.stack([0.10 + 0.10 * n_fine, 0.22 + 0.14 * n_fine, 0.14 + 0.08 * n_fine], -1) * (0.75 + 0.5 * np.stack([n_mid, n_big, n_mid], -1))
    a = a * (1 - 0.62 * moss_m[..., None]) + moss_col * 0.62 * moss_m[..., None]
    # speckled mineral deposits
    pits = smoothstep01(0.70, 0.92, n_fine) * 0.20 * (0.4 + 0.6 * (1 - wet))
    a = a * (1 - pits[..., None]) + np.array([0.62, 0.64, 0.60], dtype=np.float32) * pits[..., None] * 0.45
    a = np.clip(a, 0, 1)
    # normal
    nrm_p = os.path.join(d, "normal.jpg")
    nrm = load_rgb(nrm_p) if os.path.exists(nrm_p) else np.full((512, 512, 3), 0.5, dtype=np.float32)
    # ORM
    ao_p = os.path.join(d, "ao.jpg"); he_p = os.path.join(d, "height.jpg"); ro_p = os.path.join(d, "rough.jpg")
    ao = load_rgb(ao_p)[..., 0] if os.path.exists(ao_p) else np.ones((512, 512), dtype=np.float32)
    if os.path.exists(he_p):
        h = load_rgb(he_p)[..., 0]
        cav = np.clip(gaussian_filter(h, 6.0) - h, 0, 1)
        ao = ao * (1.0 - 0.60 * np.clip(cav * 3.4, 0, 1))
    ao = np.clip(0.40 + 0.60 * ao, 0.22, 1.0) * (0.90 + 0.12 * n_mid)
    ro = load_rgb(ro_p)[..., 0] if os.path.exists(ro_p) else np.full((512, 512), 0.8, dtype=np.float32)
    ro = r_floor + r_span * ro
    ro = ro + 0.10 * (n_mid - 0.5) - 0.20 * wet * damp - 0.10 * moss_m      # wet/mossy areas are glossier/darker
    ro = np.clip(ro, 0.16, 0.98)
    save_set(name, a, nrm, ao, ro, metal)
print("stone/wood sets done:", len(SETS))

# ====================================================================== procedural metal & special sets
def fbm_periodic(rng, size=512, f0=2, f1=24, octaves=4):
    """Periodic fbm via FFT-filtered noise in [0,1]."""
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = rng.standard_normal((size, size))
        F = np.fft.fft2(n)
        fy = np.fft.fftfreq(size)[:, None] * size; fx = np.fft.fftfreq(size)[None, :] * size
        fr = np.sqrt(fx * fx + fy * fy)
        cut = f0 * (2 ** o)
        filt = np.exp(-(fr / cut) ** 2 * 0.5)
        nf = np.real(np.fft.ifft2(F * filt))
        nf = (nf - nf.min()) / (nf.max() - nf.min() + 1e-9)
        acc += amp * nf; tot += amp; amp *= 0.55
    acc /= tot
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-9)

# --- verdigris bronze (domes, finials, spouts)
rng = np.random.default_rng(101)
n1 = fbm_periodic(rng, 512, 2, 16, 4); n2 = fbm_periodic(rng, 512, 8, 48, 3); n3 = fbm_periodic(rng, 512, 1, 4, 2)
patina = smoothstep01(0.30, 0.68, n1 * 0.7 + n3 * 0.3)
alb = np.zeros((512, 512, 3), dtype=np.float32)
copper = np.array([0.42, 0.24, 0.15], dtype=np.float32)
verd = np.array([0.16, 0.44, 0.40], dtype=np.float32)
verd2 = np.array([0.36, 0.62, 0.55], dtype=np.float32)
alb[:] = copper
alb = alb * (1 - patina[..., None]) + (verd * (1 - n2[..., None] * 0.6) + verd2 * n2[..., None] * 0.6) * patina[..., None]
alb *= (0.82 + 0.36 * n2)[..., None]
tarn = smoothstep01(0.55, 0.8, n3) * (1 - patina) * 0.5
alb *= (1 - tarn[..., None] * 0.6)
h = patina * 0.6 + n2 * 0.4
save_set("bronze", np.clip(alb, 0, 1), height_to_normal(h, 7.0), 0.62 + 0.38 * patina, 0.30 + 0.32 * patina + 0.1 * n2, 0.85)

# --- antique gilt bronze
rng = np.random.default_rng(202)
n1 = fbm_periodic(rng, 512, 2, 18, 4); n2 = fbm_periodic(rng, 512, 6, 40, 3)
gold = np.array([0.86, 0.62, 0.24], dtype=np.float32)
dark = np.array([0.30, 0.20, 0.10], dtype=np.float32)
gpat = smoothstep01(0.45, 0.8, n1 * 0.6 + n2 * 0.4)
alb = gold[None, None, :] * (1 - 0.62 * gpat[..., None]) + dark[None, None, :] * 0.62 * gpat[..., None]
alb *= (0.88 + 0.25 * n2)[..., None]
save_set("bronze_gold", np.clip(alb, 0, 1), height_to_normal(gpat + n2 * 0.5, 6.0), 0.72 + 0.28 * (1 - gpat), 0.22 + 0.34 * gpat, 0.92)

# --- wrought iron
rng = np.random.default_rng(303)
n1 = fbm_periodic(rng, 512, 3, 26, 4); n2 = fbm_periodic(rng, 512, 12, 64, 2)
iron = np.array([0.075, 0.08, 0.085], dtype=np.float32)
rust = np.array([0.34, 0.16, 0.08], dtype=np.float32)
rr = smoothstep01(0.55, 0.85, n1 * 0.7 + n2 * 0.3)
alb = iron[None, None, :] * (1 - rr[..., None]) + rust[None, None, :] * rr[..., None] * 0.9
alb *= (0.8 + 0.4 * n2)[..., None]
save_set("iron", np.clip(alb, 0, 1), height_to_normal(n1 + n2 * 0.6, 6.0), 0.65 + 0.35 * n1, 0.34 + 0.36 * rr, 0.80)

# --- slate roof tile (overlapping scalloped slate shingles with moss)
rng = np.random.default_rng(404)
W = 512
rows, cols = 10, 8
hh = np.zeros((W, W), dtype=np.float32)
alb = np.zeros((W, W, 3), dtype=np.float32)
ao = np.ones((W, W), dtype=np.float32)
ro = np.full((W, W), 0.5, dtype=np.float32)
yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
cell_h = W / rows; cell_w = W / cols
row_i = np.floor(yy / cell_h).astype(np.int32)
fy = (yy - row_i * cell_h) / cell_h                         # 0 top of row .. 1 bottom edge
shift = (row_i % 2) * cell_w * 0.5
col_f = (xx + shift) / cell_w
col_i = np.floor(col_f).astype(np.int32)
fx = col_f - col_i                                        # 0..1 across tile, 0 at left seam
# rounded bottom edge: scallop
edge_y = 1.0 - 0.12 * (1.0 - np.cos((fx - 0.5) * 2 * math.pi) * 0.5)   # scalloped profile
gap = np.abs(((fx + 0.5) % 1.0) - 0.5)                     # distance to seam
gap2 = np.abs(fx - 0.5) + 0.5 - 0.5
seam = (fx < 0.035) | (fx > 0.965)
edge = fy > edge_y - 0.05
tile_h = np.clip((fy + 0.35) / edge_y, 0, 1)               # slope up from top to bottom
hh = tile_h * 0.8 + 0.2 * (1 - np.abs(fx - 0.5) * 2) ** 2 * 0.4
ao = np.where(seam | edge, 0.45, 1.0) * (0.8 + 0.2 * fy)
# per-tile random shade
prng = np.random.default_rng(77)
tint_tab = prng.uniform(0.72, 1.12, size=(rows + 3, cols + 3)).astype(np.float32)
ti = (row_i + 1) % (rows + 2); ci = (col_i + 20) % (cols + 2)
shade = tint_tab[ti, ci]
base = np.array([0.34, 0.40, 0.46], dtype=np.float32)
alb = base[None, None, :] * shade[..., None]
nz1 = fbm_periodic(prng, 512, 3, 30, 3); nz2 = fbm_periodic(prng, 512, 10, 60, 2)
alb *= (0.8 + 0.35 * nz2)[..., None]
mossm = smoothstep01(0.58, 0.85, nz1 * 0.65 + (1 - tile_h) * 0.35) * 0.75
mcol = np.array([0.16, 0.28, 0.16], dtype=np.float32)
alb = alb * (1 - mossm[..., None]) + mcol[None, None, :] * mossm[..., None]
ro = np.where(seam | edge, 0.8, 0.36 + 0.25 * nz2) + 0.25 * mossm
ro = np.clip(ro, 0.2, 0.95)
hgt = hh * (1 - 0.55 * (seam | edge)) + nz2 * 0.12
nrm = height_to_normal(gaussian_filter(hgt, 0.8), 16.0)
save_set("roof_tile", np.clip(alb, 0, 1), nrm, np.clip(ao * (0.88 + 0.12 * nz2), 0.2, 1), ro, 0.0)

# --- weathered plaster (cliff cottages): lime wash with cracks, damp stains, exposed stone patches
rng = np.random.default_rng(505)
n1 = fbm_periodic(rng, 512, 2, 14, 4); n2 = fbm_periodic(rng, 512, 6, 40, 3); n3 = fbm_periodic(rng, 512, 1, 3, 2)
base = np.array([0.74, 0.72, 0.64], dtype=np.float32)
alb = base[None, None, :] * (0.84 + 0.26 * n1[..., None]) * (0.94 + 0.10 * n2[..., None])
# teal-green damp rising stains (bottom-heavy via low freq)
damp = smoothstep01(0.5, 0.82, n1 * 0.6 + n3 * 0.4)
alb = alb * (1 - 0.34 * damp[..., None]) + np.array([0.36, 0.44, 0.38], dtype=np.float32)[None, None, :] * 0.34 * damp[..., None]
# exposed stone patches (peeling plaster)
peel = smoothstep01(0.66, 0.80, n1 * 0.55 + n2 * 0.45)
stone_c = np.array([0.46, 0.44, 0.38], dtype=np.float32) * (0.8 + 0.3 * n2[..., None])
alb = alb * (1 - peel[..., None]) + stone_c * peel[..., None]
hh = (1 - peel) * 0.7 + n2 * 0.25
# crack network: ridges of n2
crack = smoothstep01(0.48, 0.5, n2) * smoothstep01(0.52, 0.5, n2)
alb *= (1 - 0.55 * crack[..., None])
save_set("plaster", np.clip(alb, 0, 1), height_to_normal(hh + n2 * 0.15, 9.0), np.clip(0.55 + 0.45 * (1 - 0.5 * peel) * (0.9 + 0.1 * n2), 0.25, 1), np.clip(0.78 + 0.14 * n2 - 0.15 * damp, 0.5, 0.96), 0.0)
print("special sets done")

# ====================================================================== foliage atlases
SS = 2
W = 512


def new_canvas():
    return Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))


def leaf_poly(cx, cy, length, width, ang, n=10):
    pts = []
    ca, sa = math.cos(ang), math.sin(ang)
    for i in range(n + 1):
        t = i / n
        x = (t - 0.5) * length
        y = math.sin(t * math.pi) ** 0.8 * width * 0.5
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    for i in range(n, -1, -1):
        t = i / n
        x = (t - 0.5) * length
        y = -math.sin(t * math.pi) ** 0.8 * width * 0.5
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def draw_leaf(d, cx, cy, length, width, ang, col, vein=None):
    d.polygon(leaf_poly(cx, cy, length, width, ang), fill=col)
    if vein:
        ca, sa = math.cos(ang), math.sin(ang)
        d.line([(cx - length * 0.44 * ca, cy - length * 0.44 * sa), (cx + length * 0.44 * ca, cy + length * 0.44 * sa)], fill=vein, width=max(1, SS))


def jitter_col(rng, base, amt=0.12):
    return tuple(int(np.clip(c * (1 + rng.uniform(-amt, amt)), 0, 255)) for c in base[:3]) + (255,)


def save_atlas(atlas, name):
    atlas = atlas.resize((W * 2, W * 2), Image.LANCZOS)
    atlas.save(os.path.join(FOL, name), optimize=True)


def make_leaf_atlas(name, kind, seed):
    rng = random.Random(seed)
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(); d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        if kind == "mangrove":
            # spray of glossy elliptical leaves on 5 twigs fanning from the bottom
            bx, by = S * 0.5, S * 0.97
            nb = 5
            for b in range(nb):
                ang = -math.pi / 2 + (b - (nb - 1) / 2) * 0.60 + rng.uniform(-0.08, 0.08)
                ln = S * rng.uniform(0.52, 0.80)
                ex, ey = bx + math.cos(ang) * ln, by + math.sin(ang) * ln
                mx, my = bx + math.cos(ang + rng.uniform(-0.25, 0.25)) * ln * 0.5, by + math.sin(ang) * ln * 0.5
                d.line([(bx, by), (mx, my), (ex, ey)], fill=(58, 46, 34, 255), width=int(S * 0.013), joint="curve")
                for t in np.linspace(0.18, 1.02, 13):
                    px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * mx + t ** 2 * ex
                    py = (1 - t) ** 2 * by + 2 * (1 - t) * t * my + t ** 2 * ey
                    for side in (-1, 1):
                        la = ang + side * rng.uniform(0.65, 1.25)
                        ll = S * rng.uniform(0.095, 0.150) * (1.12 - 0.25 * t)
                        base = (38, 86, 62) if rng.random() < 0.55 else (64, 116, 78)
                        col = jitter_col(rng, base, 0.18)
                        draw_leaf(d, px + math.cos(la) * ll * 0.46, py + math.sin(la) * ll * 0.46, ll, ll * 0.46, la, col, vein=(22, 52, 40, 255))
                        # wet sheen highlight
                        if rng.random() < 0.35:
                            hx = px + math.cos(la) * ll * 0.35 - math.sin(la) * ll * 0.10
                            hy = py + math.sin(la) * ll * 0.35 + math.cos(la) * ll * 0.10
                            r = S * 0.012
                            d.ellipse([hx - r, hy - r * 0.5, hx + r, hy + r * 0.5], fill=(150, 200, 160, 120))
        elif kind == "willow":
            # long drooping strands from top centre
            for s in range(7):
                x0 = S * (0.5 + rng.uniform(-0.16, 0.16)); y0 = S * 0.03
                sway = rng.uniform(-0.10, 0.10); ln = S * rng.uniform(0.55, 0.92)
                pts = []
                for k in range(15):
                    t = k / 14
                    pts.append((x0 + sway * S * t * t + math.sin(t * 5 + s) * S * 0.012, y0 + ln * t))
                d.line(pts, fill=(86, 74, 44, 255), width=max(2, int(S * 0.005)))
                for k in range(2, 15):
                    px, py = pts[k]
                    for side in (-1, 1):
                        if rng.random() < 0.88:
                            la = math.pi / 2 + side * rng.uniform(0.30, 0.70)
                            ll = S * rng.uniform(0.085, 0.13)
                            col = jitter_col(rng, (112, 142, 74) if rng.random() < 0.6 else (84, 122, 64), 0.16)
                            draw_leaf(d, px + math.cos(la) * ll * 0.45, py + math.sin(la) * ll * 0.45, ll, ll * 0.30, la, col)
        elif kind == "cypress":
            # dense dark conifer sprays
            bx, by = S * 0.5, S * 0.98
            for b in range(7):
                ang = -math.pi / 2 + (b - 3) * 0.26 + rng.uniform(-0.05, 0.05)
                ln = S * rng.uniform(0.62, 0.90) * (1.0 - 0.06 * abs(b - 3))
                ex, ey = bx + math.cos(ang) * ln, by + math.sin(ang) * ln
                mx, my = bx + math.cos(ang + rng.uniform(-0.12, 0.12)) * ln * 0.5, by + math.sin(ang) * ln * 0.5
                d.line([(bx, by), (mx, my), (ex, ey)], fill=(46, 42, 34, 255), width=int(S * 0.010), joint="curve")
                for t in np.linspace(0.08, 1.0, 34):
                    px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * mx + t ** 2 * ex
                    py = (1 - t) ** 2 * by + 2 * (1 - t) * t * my + t ** 2 * ey
                    for side in (-1, 1):
                        la = ang + side * rng.uniform(0.55, 1.0)
                        ll = S * rng.uniform(0.050, 0.080) * (1.08 - 0.3 * t)
                        col = jitter_col(rng, (30, 66, 52) if rng.random() < 0.6 else (44, 86, 66), 0.18)
                        draw_leaf(d, px + math.cos(la) * ll * 0.42, py + math.sin(la) * ll * 0.42, ll, ll * 0.42, la, col)
        atlas.paste(im, (ox, oy))
    save_atlas(atlas, name)


make_leaf_atlas("leaf_mangrove.png", "mangrove", 31)
make_leaf_atlas("leaf_willow.png", "willow", 47)
make_leaf_atlas("leaf_cypress.png", "cypress", 59)
print("leaf atlases done")


def make_reed_atlas():
    rng = random.Random(5)
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(); d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        nblades = rng.randint(44, 60)
        for b in range(nblades):
            bx = S * (0.5 + rng.uniform(-0.22, 0.22))
            lean = rng.uniform(-0.85, 0.85)
            h = S * rng.uniform(0.34, 0.86) * (1.0 - 0.28 * min(1.0, abs(lean)))
            max_h = (S * 0.45) / max(abs(lean), 0.05)
            h = min(h, max_h, S * 0.86)
            w0 = S * rng.uniform(0.006, 0.013)
            g = rng.random()
            base = (int(38 + 22 * g), int(74 + 26 * g), int(44 + 14 * g), 255)
            tip = (int(120 + 26 * g), int(148 + 22 * g), int(78 + 16 * g), 255)
            segs = 8
            left, right = [], []
            for s in range(segs + 1):
                t = s / segs
                x = bx + lean * h * (t ** 1.7)
                y = S * 0.985 - h * t
                w = w0 * (1 - t) ** 0.8 + 0.45
                left.append((x - w, y)); right.append((x + w, y))
            for s in range(segs):
                t = s / segs
                col = tuple(int(base[k] * (1 - t) + tip[k] * t) for k in range(3)) + (255,)
                d.polygon([left[s], left[s + 1], right[s + 1], right[s]], fill=col)
            if rng.random() < 0.16:
                # cattail spike near the tip
                tx, ty = bx + lean * h * 0.86, S * 0.985 - h * 0.86
                sw = S * 0.016
                d.rounded_rectangle([tx - sw, ty - S * 0.075, tx + sw, ty + S * 0.02], radius=sw, fill=(76, 52, 34, 255))
        atlas.paste(im, (ox, oy))
    save_atlas(atlas, "reed_card.png")


make_reed_atlas()
print("reed atlas done")


def make_fern_atlas():
    rng = random.Random(77)
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(); d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        bx, by = S * 0.5, S * 0.97
        for f in range(6):
            ang = -math.pi / 2 + (f - 2.5) * 0.36 + rng.uniform(-0.08, 0.08)
            ln = S * rng.uniform(0.55, 0.86)
            # arching rachis
            pts = []
            for k in range(13):
                t = k / 12
                px = bx + math.cos(ang) * ln * t + math.cos(ang) * 0.0
                py = by + math.sin(ang) * ln * t + 0.20 * ln * t * t
                pts.append((px, py))
            d.line(pts, fill=(54, 76, 40, 255), width=int(S * 0.008), joint="curve")
            for k in range(2, 13):
                t = k / 12
                px, py = pts[k]
                # tangent
                tx, ty = pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]
                tang = math.atan2(ty, tx)
                for side in (-1, 1):
                    la = tang + side * rng.uniform(1.15, 1.45)
                    ll = S * (0.15 * (1 - t) ** 0.7 + 0.025) * rng.uniform(0.85, 1.1)
                    col = jitter_col(rng, (46, 104, 56) if rng.random() < 0.55 else (74, 132, 66), 0.16)
                    draw_leaf(d, px + math.cos(la) * ll * 0.42, py + math.sin(la) * ll * 0.42 + 0.02 * S * t, ll, ll * 0.34, la, col)
        atlas.paste(im, (ox, oy))
    save_atlas(atlas, "fern_card.png")


make_fern_atlas()
print("fern atlas done")


def make_lotus_pad_atlas():
    rng = random.Random(88)
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(); d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        cx, cy = S * 0.5, S * 0.5
        R = S * 0.44
        notch = rng.uniform(0, 2 * math.pi)
        # pad polygon with a pie notch
        pts = [(cx, cy)]
        for k in range(0, 97):
            a = notch + 0.16 + (2 * math.pi - 0.32) * k / 96
            rr = R * (1.0 + 0.03 * math.sin(a * 7 + cell))
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        d.polygon(pts, fill=(34, 84, 58, 255))
        # radial veins + gradient shading (lighter rim, darker centre)
        for k in range(18):
            a = notch + 0.2 + (2 * math.pi - 0.4) * k / 17
            d.line([(cx, cy), (cx + math.cos(a) * R * 0.94, cy + math.sin(a) * R * 0.94)], fill=(78, 128, 86, 255), width=max(2, int(S * 0.006)))
        for k in range(36):
            a = rng.uniform(0, 6.28); rr = R * rng.uniform(0.1, 0.86)
            px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            w = S * rng.uniform(0.01, 0.03)
            d.ellipse([px - w, py - w * 0.6, px + w, py + w * 0.6], fill=(58, 110, 74, 110))
        # rim highlight
        d.arc([cx - R * 0.98, cy - R * 0.98, cx + R * 0.98, cy + R * 0.98], 0, 360, fill=(104, 148, 92, 255), width=int(S * 0.014))
        # water droplets
        for k in range(rng.randint(2, 5)):
            a = rng.uniform(0, 6.28); rr = R * rng.uniform(0.15, 0.78)
            px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            dw = S * rng.uniform(0.012, 0.026)
            d.ellipse([px - dw, py - dw * 0.8, px + dw, py + dw * 0.8], fill=(190, 222, 214, 190))
        atlas.paste(im, (ox, oy))
    save_atlas(atlas, "lotus_pad.png")


make_lotus_pad_atlas()
print("lotus pad atlas done")

# ====================================================================== world textures (water normals, caustics, mist)
def periodic_noise(rng, size, sigma_px):
    n = rng.standard_normal((size, size))
    F = np.fft.fft2(n)
    fy = np.fft.fftfreq(size)[:, None]; fx = np.fft.fftfreq(size)[None, :]
    fr = np.sqrt(fx * fx + fy * fy)
    filt = np.exp(-(fr * size / (2 * sigma_px)) ** 2 * 0.5)
    # band-pass to keep only mid frequencies (periodic)
    lo = np.exp(-(fr * size / (sigma_px * 0.35)) ** 2 * 0.5)
    nf = np.real(np.fft.ifft2(F * filt * (1 - lo * 0.85)))
    return nf.astype(np.float32)


def save_water_normal(name, seed, sigma):
    rng = np.random.default_rng(seed)
    h = periodic_noise(rng, 512, sigma)
    h2 = periodic_noise(rng, 512, sigma * 0.45)
    h = h / (np.abs(h).max() + 1e-6) * 0.75 + h2 / (np.abs(h2).max() + 1e-6) * 0.30
    nrm = height_to_normal(h, 26.0)
    Image.fromarray((np.clip(nrm, 0, 1) * 255).astype(np.uint8)).save(os.path.join(WORLD, name), quality=92)


save_water_normal("water_n1.png", 7, 46)
save_water_normal("water_n2.png", 13, 17)
print("water normals done")


def make_caustics():
    rng = np.random.default_rng(21)
    S = 512
    # interference of periodic band-limited signals -> thin bright caustic filaments
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    acc = np.zeros((S, S), dtype=np.float32)
    for k in range(7):
        f = rng.uniform(2.0, 5.0)
        a = rng.uniform(0, 2 * math.pi)
        ph = rng.uniform(0, 6.28)
        wob = periodic_noise(rng, S, 40) * 0.55
        acc += np.sin(2 * math.pi * f * (xx * math.cos(a) + yy * math.sin(a)) + ph + wob)
    acc /= 7.0
    ridg = 1.0 - np.clip(np.abs(acc) * 2.6, 0, 1)
    c = np.clip(ridg, 0, 1) ** 2.2
    c2 = gaussian_filter(c, 1.2)
    c = np.clip(0.55 * c + 0.45 * c2, 0, 1)
    c = c / max(c.max(), 1e-6)
    img = np.stack([c, c, c], -1)
    Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(WORLD, "caustics.png"))
    return c


make_caustics()
print("caustics done")


def make_mist():
    rng = np.random.default_rng(41)
    S = 256
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / (S - 1) * 2 - 1
    r = np.sqrt(xx * xx + yy * yy)
    n = periodic_noise(rng, S, 30)
    n = (n - n.min()) / (n.max() - n.min() + 1e-9)
    fall = np.clip(1.0 - r, 0, 1) ** 1.7
    a = np.clip(fall * (0.45 + 0.85 * n), 0, 1)
    rgba = np.stack([np.ones_like(a), np.ones_like(a), np.ones_like(a), a], -1)
    Image.fromarray((rgba * 255).astype(np.uint8)).save(os.path.join(WORLD, "mist.png"))
    # rain streak sprite (vertical soft line)
    s = 32
    y2, x2 = np.mgrid[0:s, 0:s].astype(np.float32) / (s - 1)
    al = np.exp(-((x2 - 0.5) / 0.07) ** 2) * np.clip(np.sin(np.pi * y2), 0, 1) ** 0.6
    rgba = np.stack([np.ones_like(al), np.ones_like(al), np.ones_like(al), al], -1)
    Image.fromarray((rgba * 255).astype(np.uint8)).save(os.path.join(WORLD, "rain.png"))


make_mist()
print("mist + rain done — all textures ready")
