#!/usr/bin/env python3
"""Prepare prop-scale (512px) PBR texture sets (albedo + normal + ORM) + procedural foliage atlases (RGBA).

ORM packing: R = ambient occlusion (ao.jpg + cavity from height), G = roughness (matte remap), B = metal (0).
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

ROOT = "/storage/emulated/0/DHARAGARH"
TEX = os.path.join(ROOT, "assets/textures")
OUT = os.path.join(TEX, "props")
FOL = os.path.join(ROOT, "assets/foliage")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FOL, exist_ok=True)

# ------------------------------------------------------------------ 512px PBR sets
# name: (source set, albedo gain rgb, saturation scale, roughness floor, roughness span)
SETS = {
    "sandstone":      ("rock_cliff", (1.34, 1.25, 1.04), 0.62, 0.86, 0.12),
    "sandstone_dark": ("rock_cliff", (0.96, 0.89, 0.75), 0.62, 0.88, 0.10),
    "sandstone_red":  ("rock_cliff", (1.30, 1.04, 0.82), 0.74, 0.86, 0.12),
    "rock":           ("rock_cliff", (1.12, 1.03, 0.90), 0.80, 0.88, 0.10),
    "rock_dark":      ("mossy_rock", (0.88, 0.84, 0.75), 0.72, 0.90, 0.08),
    "rock_red":       ("rock_cliff", (1.20, 0.98, 0.82), 0.80, 0.88, 0.10),
    "wood":           ("wood", (0.96, 0.87, 0.74), 0.80, 0.82, 0.14),
    "bark":           ("bark", (0.92, 0.86, 0.76), 0.72, 0.88, 0.10),
    "fabric":         ("fabric", (1.06, 0.99, 0.86), 0.82, 0.90, 0.08),
    "paving":         ("paving", (1.14, 1.05, 0.90), 0.70, 0.86, 0.12),
    "cobble":         ("cobble", (1.12, 1.03, 0.88), 0.70, 0.86, 0.12),
    "sand":           ("sand", (1.08, 1.00, 0.88), 0.86, 0.92, 0.07),
    "moss":           ("moss", (0.58, 0.64, 0.40), 0.70, 0.92, 0.07),
}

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
    """Seamlessly tiling pseudo-noise in [0,1] from integer-frequency sines."""
    acc = np.zeros_like(xx)
    amp = 1.0; tot = 0.0
    for o in range(octaves):
        for _ in range(4):
            fx = rng.integers(f0 * (2 ** o), max(f0 * (2 ** o) + 1, f1 * (2 ** o)))
            fy = rng.integers(-fx, fx + 1)
            ph = rng.uniform(0, 6.283)
            acc += amp * np.sin(2 * np.pi * (fx * xx + fy * yy) + ph)
            tot += amp
        amp *= 0.55
    return 0.5 + 0.5 * acc / max(tot, 1e-6) * 1.9

# per-material weathering: most stone gets dust + wash streaks, soft goods stay cleaner
WEAR = {"fabric": 0.35, "moss": 0.45, "wood": 0.55, "bark": 0.35}
for name, (src, gain, sat, r_floor, r_span) in SETS.items():
    d = os.path.join(TEX, src)
    alb = load_rgb(os.path.join(d, "albedo.jpg"))
    a = grade(alb, gain, sat)
    # subtle macro colour variation baked into the tile (breaks flat colour)
    rng = np.random.default_rng(abs(hash(name)) % 1000)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32) / 512.0
    macro = 0.5 + 0.5 * np.sin(xx * 6.283 * 1.0 + 1.3) * np.sin(yy * 6.283 * 1.0 + 0.4)
    macro2 = 0.5 + 0.5 * np.sin((xx + yy) * 6.283 * 2.0 + 2.1)
    a = a * (0.93 + 0.10 * macro + 0.05 * macro2)[..., None]
    # ---- per-material wear: mottled soiling, rain-wash streaks, sun-bleached + dust-caked patches
    wk = WEAR.get(name, 1.0)
    n_big = tile_noise(rng, xx, yy, 1, 3, 2)
    n_mid = tile_noise(rng, xx, yy, 3, 7, 2)
    n_fine = tile_noise(rng, xx, yy, 8, 20, 2)
    wash = 0.5 + 0.5 * np.sin(2 * np.pi * (xx * 3 + 0.35 * np.sin(2 * np.pi * yy * 2 + 1.0)) + 2.8 * n_big)
    wash = wash ** 2.2
    grime = np.clip(0.55 * (n_big - 0.45) + 0.35 * (n_mid - 0.5), -0.4, 0.5)
    a = a * (1.0 - 0.20 * wk * wash - 0.16 * wk * np.clip(-grime, 0, 1))[..., None]
    a = a * (1.0 + 0.08 * wk * np.clip(grime, 0, 1))[..., None]
    # wind-blown sand dust settles in the lighter, sun-facing patches: desaturates + warms towards pale ochre
    lum = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    dust_amt = np.clip((0.55 * n_mid + 0.45 * n_fine - 0.42) * 1.9, 0.0, 1.0) * 0.30 * wk
    dust_col = lum[..., None] * np.array([1.16, 1.08, 0.94], dtype=np.float32) + np.array([0.025, 0.02, 0.012], dtype=np.float32)
    a = a * (1.0 - dust_amt[..., None]) + dust_col * dust_amt[..., None]
    # pitted specks / mineral flecks
    pits = np.clip((n_fine - 0.66) * 5.0, 0, 1) * 0.22 * wk
    a = a * (1.0 - pits[..., None])
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_albedo.jpg"), quality=90)
    nrm = os.path.join(d, "normal.jpg")
    if os.path.exists(nrm):
        Image.open(nrm).convert("RGB").resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, f"{name}_normal.jpg"), quality=90)
    # ORM
    ao_p = os.path.join(d, "ao.jpg"); ro_p = os.path.join(d, "rough.jpg"); he_p = os.path.join(d, "height.jpg")
    if os.path.exists(ao_p):
        ao = load_rgb(ao_p)[..., 0]
    else:
        ao = np.ones((512, 512), dtype=np.float32)
    if os.path.exists(he_p):
        h = load_rgb(he_p)[..., 0]
        cav = np.clip(gaussian_filter(h, 6.0) - h, 0, 1)
        ao = ao * (1.0 - 0.55 * np.clip(cav * 3.2, 0, 1))
    ao = np.clip(0.42 + 0.58 * ao, 0.25, 1.0)
    if os.path.exists(ro_p):
        ro = load_rgb(ro_p)[..., 0]
    else:
        ro = np.full((512, 512), 0.8, dtype=np.float32)
    ro = np.clip(r_floor + r_span * ro, 0.0, 0.99)
    ro = np.clip(ro + 0.10 * (n_mid - 0.5) - 0.12 * smoothstep01(0.62, 0.92, n_big), 0.0, 0.99)   # polished wear vs dusty matte
    ao = np.clip(ao * (0.90 + 0.12 * n_mid), 0.2, 1.0)
    orm = np.stack([ao, ro, np.zeros_like(ro)], -1)
    Image.fromarray((orm * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_orm.jpg"), quality=88)
    # keep legacy rough map for reference
    Image.fromarray((ro * 255).astype(np.uint8)).save(os.path.join(OUT, f"{name}_rough.jpg"), quality=85)
print("prop textures done:", len(SETS), "sets")

# ------------------------------------------------------------------ foliage atlases
SS = 2  # supersample
def new_canvas(w=512, h=512):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))

def leaf_poly(cx, cy, length, width, ang, n=10):
    """Pointed oval leaf polygon."""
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
        d.line([(cx - length * 0.45 * ca, cy - length * 0.45 * sa), (cx + length * 0.45 * ca, cy + length * 0.45 * sa)], fill=vein, width=max(1, SS))

def jitter_col(rng, base, amt=0.12):
    return tuple(int(np.clip(c * (1 + rng.uniform(-amt, amt)), 0, 255)) for c in base[:3]) + (255,)

def make_leaf_atlas(name, kind):
    rng = random.Random(11 if kind == "acacia" else 29)
    W = 512
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(W, W)
        d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        bx, by = S * 0.5, S * 0.96
        branches = []
        nb = 5 if kind == "acacia" else 4
        for b in range(nb):
            ang = -math.pi / 2 + (b - (nb - 1) / 2) * (0.62 if kind == "acacia" else 0.55) + rng.uniform(-0.08, 0.08)
            ln = S * rng.uniform(0.55, 0.80)
            ex, ey = bx + math.cos(ang) * ln, by + math.sin(ang) * ln
            mx, my = bx + math.cos(ang + rng.uniform(-0.2, 0.2)) * ln * 0.5, by + math.sin(ang) * ln * 0.5
            branches.append((bx, by, mx, my, ex, ey, ang))
            d.line([(bx, by), (mx, my), (ex, ey)], fill=(84, 62, 40, 255), width=int(S * 0.012), joint="curve")
        if kind == "acacia":
            for (bx, by, mx, my, ex, ey, ang) in branches:
                for t in np.linspace(0.16, 1.04, 16):
                    px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * mx + t ** 2 * ex
                    py = (1 - t) ** 2 * by + 2 * (1 - t) * t * my + t ** 2 * ey
                    for side in (-1, 1):
                        la = ang + side * rng.uniform(0.55, 1.2)
                        ll = S * rng.uniform(0.046, 0.074) * (1.12 - 0.32 * t)
                        col = jitter_col(rng, (116, 130, 62) if rng.random() < 0.62 else (146, 148, 78), 0.16)
                        draw_leaf(d, px + math.cos(la) * ll * 0.45, py + math.sin(la) * ll * 0.45, ll, ll * 0.40, la, col)
                    if rng.random() < 0.20:
                        r = S * 0.009
                        d.ellipse([px - r, py - r, px + r, py + r], fill=(224, 196, 102, 255))
        else:
            for (bx, by, mx, my, ex, ey, ang) in branches:
                for k in range(30):
                    t = rng.uniform(0.22, 1.08)
                    px = (1 - t) ** 2 * bx + 2 * (1 - t) * t * mx + t ** 2 * ex + rng.uniform(-1, 1) * S * 0.075
                    py = (1 - t) ** 2 * by + 2 * (1 - t) * t * my + t ** 2 * ey + rng.uniform(-1, 1) * S * 0.075
                    la = ang + rng.uniform(-1.4, 1.4)
                    ll = S * rng.uniform(0.062, 0.098)
                    col = jitter_col(rng, (50, 86, 42) if rng.random() < 0.58 else (86, 122, 56), 0.18)
                    draw_leaf(d, px, py, ll, ll * 0.54, la, col, vein=(36, 60, 30, 255))
        atlas.paste(im, (ox, oy))
    atlas = atlas.resize((W * 2, W * 2), Image.LANCZOS)
    atlas.save(os.path.join(FOL, name), optimize=True)

make_leaf_atlas("leaf_acacia.png", "acacia")
make_leaf_atlas("leaf_banyan.png", "banyan")
print("leaf atlases done")

def make_grass_atlas():
    """Dry grass tuft: thin arching blades, lots of transparent space so cards read as tufts, not slabs."""
    rng = random.Random(5)
    W = 512
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(W, W)
        d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        # dense golden desert tussock: many arching blades in a wide clump (reads as a round tuft, not a stick)
        nblades = rng.randint(54, 72)
        for b in range(nblades):
            bx = S * (0.5 + rng.uniform(-0.20, 0.20))
            lean = rng.uniform(-1.05, 1.05)
            h = S * rng.uniform(0.26, 0.74) * (1.0 - 0.30 * min(1.0, abs(lean)))
            # keep every blade tip inside the cell so neighbouring atlas cells never bleed in
            max_h = (S * 0.44) / max(abs(lean), 0.05)
            h = min(h, max_h, S * 0.78)
            w0 = S * rng.uniform(0.007, 0.016)
            g = rng.random()
            # warm straw/olive base -> bleached golden tip (catches low sun, no dark sticks)
            base = (int(104 + 30 * g), int(94 + 24 * g), int(50 + 14 * g), 255)
            tip = (int(196 + 20 * g), int(170 + 18 * g), int(106 + 16 * g), 255)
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
            if rng.random() < 0.26:
                tx, ty = bx + lean * h, S * 0.985 - h
                r = S * 0.009
                d.ellipse([tx - r, ty - r * 2.4, tx + r, ty + r * 0.4], fill=(224, 196, 134, 255))
        atlas.paste(im, (ox, oy))
    atlas = atlas.resize((W * 2, W * 2), Image.LANCZOS)
    atlas.save(os.path.join(FOL, "grass_card.png"), optimize=True)

make_grass_atlas()
print("grass atlas done")

def make_shrub_atlas():
    rng = random.Random(77)
    W = 512
    atlas = Image.new("RGBA", (W * 2, W * 2), (0, 0, 0, 0))
    for cell in range(4):
        im = new_canvas(W, W)
        d = ImageDraw.Draw(im)
        S = W * SS
        ox = (cell % 2) * S; oy = (cell // 2) * S
        def twig(x, y, ang, ln, depth):
            if depth <= 0 or ln < S * 0.02:
                return
            ex, ey = x + math.cos(ang) * ln, y + math.sin(ang) * ln
            d.line([(x, y), (ex, ey)], fill=(92, 72, 50, 255), width=max(2, int(S * 0.008 * depth)))
            for k in range(3):
                t = rng.uniform(0.3, 1.0)
                px, py = x + (ex - x) * t, y + (ey - y) * t
                for _ in range(2):
                    la = rng.uniform(0, 2 * math.pi)
                    ll = S * rng.uniform(0.022, 0.04)
                    col = jitter_col(rng, (104, 118, 62), 0.2)
                    draw_leaf(d, px, py, ll, ll * 0.5, la, col)
            for k in range(rng.randint(2, 3)):
                twig(ex, ey, ang + rng.uniform(-0.7, 0.7), ln * rng.uniform(0.6, 0.8), depth - 1)
        for b in range(3):
            twig(S * (0.5 + rng.uniform(-0.08, 0.08)), S * 0.97, -math.pi / 2 + rng.uniform(-0.45, 0.45), S * rng.uniform(0.26, 0.36), 4)
        atlas.paste(im, (ox, oy))
    atlas = atlas.resize((W * 2, W * 2), Image.LANCZOS)
    atlas.save(os.path.join(FOL, "shrub_card.png"), optimize=True)

make_shrub_atlas()
print("shrub atlas done")
