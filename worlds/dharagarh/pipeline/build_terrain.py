#!/usr/bin/env python3
"""Dharagarh terrain build:
  - core + far terrain meshes (GLB)
  - baked 3-layer megatextures: albedo, normal, ORM (AO/Rough/Metal) for core + far
  - preview images for visual QA
"""
import os, sys, json, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def as W
import glb as G

ROOT = "/storage/emulated/0/DHARAGARH"
TEX = os.path.join(ROOT, "assets/textures")
OUT = os.path.join(ROOT, "assets/terrain")
os.makedirs(OUT, exist_ok=True)

CORE_W = W.CORE_X[1] - W.CORE_X[0]     # 400
CORE_D = W.CORE_Z[1] - W.CORE_Z[0]     # 380
BAKE_W, BAKE_H = 3072, 2918             # ~13 cm/px over core

# ------------------------------------------------------------------ layer helpers
PALETTE = {  # gain r,g,b and saturation scale to bend CC0 layers to Dharagarh sandstone-amber palette
    "sand":         ((1.06, 0.97, 0.84), 1.05),
    "dry_earth":    ((1.02, 0.93, 0.80), 1.00),
    "rock_cliff":   ((1.34, 1.16, 0.94), 0.95),
    "gravel":       ((1.04, 0.96, 0.84), 1.05),
    "paving":       ((1.05, 0.93, 0.78), 0.85),
    "cobble":       ((1.06, 0.92, 0.74), 0.85),
    "moss":         ((0.50, 0.55, 0.34), 0.40),
    "mossy_ground": ((0.70, 0.72, 0.52), 0.45),
    "dirt_moss":    ((0.98, 0.92, 0.74), 0.80),
    "mossy_rock":   ((1.0, 0.92, 0.74), 0.60),
}

def grade_layer(name, rgb):
    gain, sat = PALETTE.get(name, ((1, 1, 1), 1.0))
    rgb = rgb * np.array(gain, dtype=np.float32)
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    rgb = lum[..., None] + (rgb - lum[..., None]) * sat
    return np.clip(rgb, 0, 1)

def load_layer(name, size=256):
    d = os.path.join(TEX, name)
    out = {}
    for k, f in (("albedo", "albedo.jpg"), ("normal", "normal.jpg"), ("rough", "rough.jpg"),
                 ("height", "height.jpg"), ("ao", "ao.jpg")):
        p = os.path.join(d, f)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((size, size), Image.BOX)
            a = np.asarray(im, dtype=np.float32) / 255.0
            out[k] = a
    return out

def tile(tex, u, v, sx=1, sz=1):
    """Nearest-wrap sample a square texture at tile coords u,v (float arrays)."""
    S = tex.shape[0]
    iu = np.floor(u * S).astype(np.int32) % S
    iv = np.floor(v * S).astype(np.int32) % S
    if sx < 0: iu = (-iu) % S
    if sz < 0: iv = (-iv) % S
    return tex[iv, iu]

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def rect_sdf(x, z, x0, x1, z0, z1):
    return W.rect_sdf(x, z, x0, x1, z0, z1)

# ------------------------------------------------------------------ height grids
def build_height_grid():
    nx, nz = 401, 381   # 1 m cells over core
    xs = np.linspace(W.CORE_X[0], W.CORE_X[1], nx)
    zs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], nz)
    X, Z = np.meshgrid(xs, zs)
    print("evaluating core height 1m ...", flush=True)
    H = W.height(X, Z).astype(np.float32)
    return xs, zs, H

def horizon_ao(H, dx=1.0, ndir=10, steps=(1, 2, 3, 4, 6, 8, 11, 15, 20, 27, 36)):
    acc = np.zeros_like(H, dtype=np.float32)
    for k in range(ndir):
        ang = k * 2 * np.pi / ndir + 0.31
        ddx, ddz = np.cos(ang), np.sin(ang)
        maxsl = np.zeros_like(H, dtype=np.float32)
        for st in steps:
            sx = int(round(ddx * st)); sz = int(round(ddz * st))
            Hs = np.roll(np.roll(H, -sz, axis=0), -sx, axis=1)
            sl = (Hs - H) / (st * dx)
            np.maximum(maxsl, sl, out=maxsl)
        acc += 1.0 / np.sqrt(1.0 + np.maximum(maxsl, 0.0) ** 2)
    return np.clip(acc / ndir, 0.25, 1.0)

# ------------------------------------------------------------------ bake
def bake_core(xs, zs, H1):
    t0 = time.time()
    BW, BH = BAKE_W, BAKE_H
    X = np.linspace(W.CORE_X[0], W.CORE_X[1], BW, dtype=np.float32)[None, :]
    Z = np.linspace(W.CORE_Z[0], W.CORE_Z[1], BH, dtype=np.float32)[:, None]
    px = (W.CORE_X[1] - W.CORE_X[0]) / BW
    pz = (W.CORE_Z[1] - W.CORE_Z[0]) / BH

    # upsample height to bake res
    Hf = zoom(H1, (BH / H1.shape[0], BW / H1.shape[1]), order=1).astype(np.float32)
    gz, gx = np.gradient(Hf, pz, px)
    slope = np.sqrt(gx * gx + gz * gz)

    # AO: horizon AO on the 1 m grid (roll-based, wrap artifacts pushed to edges via clipping later)
    ao1 = horizon_ao(H1, 1.0)
    ao1[:6, :] = ao1[6:7, :]; ao1[-6:, :] = ao1[-7:-6, :]
    ao1[:, :6] = ao1[:, 6:7]; ao1[:, -6:] = ao1[:, -7:-6]
    AO = zoom(ao1, (BH / H1.shape[0], BW / H1.shape[1]), order=1).astype(np.float32)

    # noise fields evaluated coarse then zoomed
    nxs = np.linspace(W.CORE_X[0], W.CORE_X[1], 512, dtype=np.float32)
    nzs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 488, dtype=np.float32)
    NXg, NZg = np.meshgrid(nxs, nzs)
    def zn(fn):
        a = fn(NXg, NZg).astype(np.float32)
        return zoom(a, (BH / a.shape[0], BW / a.shape[1]), order=1).astype(np.float32)
    n_wear = zn(lambda x, z: W.fbm(x, z, 9.0, 3, 31.0))
    n_patch = zn(lambda x, z: W.fbm(x, z, 42.0, 3, 37.0))
    n_drift = zn(lambda x, z: W.fbm(x, z, 15.0, 3, 41.0))
    n_streak = zn(lambda x, z: W.fbm(x * 0.35 + z * 0.12, z * 1.6 - x * 0.1, 20.0, 3, 47.0))
    n_moss = zn(lambda x, z: W.fbm(x, z, 6.0, 2, 53.0))
    n_min = zn(lambda x, z: W.fbm(x, z, 120.0, 3, 61.0))
    n_salt = zn(lambda x, z: W.fbm(x, z, 58.0, 3, 67.0))

    # masks
    def sm(a, b, x): return smoothstep(a, b, x)
    r_sq = np.sqrt(X * X + (Z - W.SQUARE[1]) ** 2)
    r_pl = np.sqrt(X * X + (Z - W.PLAZA[1]) ** 2)
    # plaza paving (radial flagstone) with noisy edge
    m_pl = 1 - sm(W.PLAZA[2] - 1.5, W.PLAZA[2] + 1.2, r_pl + n_wear * 1.4)
    # avenue, gate, approach
    m_ave = (1 - sm(5.6, 7.6, np.abs(X) + n_wear * 0.6)) * sm(-1.0, 2.0, Z) * (1 - sm(107.5, 110.0, Z))
    m_gate = (1 - sm(8.5, 11.0, np.abs(X) + n_wear * 0.6)) * sm(107.0, 109.5, Z) * (1 - sm(125.0, 128.5, Z))
    m_app = (1 - sm(4.2, 7.5, np.abs(X) + n_wear * 1.0)) * sm(126.5, 129.5, Z) * (1 - sm(170.0, 200.0, Z))
    m_arch = 1 - sm(-0.6, 1.4, rect_sdf(X, Z, W.ARCHIVE["x0"] + 1.0, W.ARCHIVE["x1"] - 1.0, W.ARCHIVE["z0"] + 0.6, W.ARCHIVE["z1"] - 1.0))
    m_sq = 1 - sm(W.SQUARE[2] - 1.0, W.SQUARE[2] + 1.5, r_sq + n_wear * 1.6)
    cw, ce = W.COURT_W, W.COURT_E
    m_cw = 1 - sm(-0.6, 1.6, rect_sdf(X, Z, cw[0] - cw[2], cw[0] + cw[2], cw[1] - cw[3], cw[1] + cw[3]))
    m_ce = 1 - sm(-0.6, 1.6, rect_sdf(X, Z, ce[0] - ce[2], ce[0] + ce[2], ce[1] - ce[3], ce[1] + ce[3]))
    ps = W.PASSAGE
    m_pass = 1 - sm(-0.4, 1.2, rect_sdf(X, Z, ps["x0"], ps["x1"], ps["z0"], ps["z1"]))

    # wear: holes in paving showing sand
    hole = sm(-0.05, 0.25, n_wear + 0.15)
    w_paving = np.clip(m_pl + m_ave * (1 - 0.55 * hole) * 0.9 + m_gate * (1 - 0.4 * hole) + m_arch * (0.92 - 0.35 * hole), 0, 1)
    w_cobble = np.clip((m_sq + m_cw + m_ce + m_pass) * (1 - 0.5 * sm(0.0, 0.35, n_drift)), 0, 1)
    w_path_sand = np.clip(m_app * (1 - 0.35 * hole) + (m_ave + m_gate) * hole * 0.5, 0, 1)

    # path/dusty shoulder mask for splat selection
    onwalk = np.clip(w_paving + w_cobble + w_path_sand, 0, 1)

    # terrain base weights
    slope_s = slope
    w_rock = sm(0.36, 0.72, slope_s + 0.08 * n_wear)
    # shelf tops + mountain + cliff: rock
    w_rock = np.clip(w_rock + sm(7.5, 13.0, Hf) * 0.35, 0, 1)
    w_gravel = (1 - w_rock) * np.clip(sm(0.16, 0.40, slope_s) * 1.2 + 0.35 * (1 - sm(0.0, 2.6, np.abs(np.abs(X) - 8.0) if False else np.full_like(X, 99.0))), 0, 1)
    w_gravel = (1 - w_rock) * np.clip(sm(0.14, 0.36, slope_s) + 0.55 * (1 - sm(0.0, 3.0, np.abs(slope_s - 0.24) * 14.0)) * 0.0, 0, 1) * 0.9
    w_dry = (1 - w_rock) * np.clip(sm(-0.15, 0.35, n_patch), 0, 1) * 0.75

    # moss weight: cavities + north faces + zone accents
    cav = np.clip(gaussian_filter(Hf, 14) - Hf, 0, 4)      # ~2.8 m blur radius
    cav_s = sm(0.10, 1.1, cav) * (0.55 + 0.45 * sm(-0.2, 0.3, n_moss))
    north = np.clip(gz, 0, 1.2) / 1.2
    gate_root = np.clip(1 - sm(6.0, 13.0, np.sqrt(X * X + (Z - W.GATE_Z) ** 2)), 0, 1)
    well_m = np.zeros_like(X)
    for (wx, wz, _wy) in W.WELLS:
        well_m = np.maximum(well_m, 1 - sm(2.2, 5.5, np.sqrt((X - wx) ** 2 + (Z - wz) ** 2)))
    arch_back = np.clip(1 - sm(0.5, 3.5, np.abs(Z - (W.ARCHIVE_BACK_Z - 1.0)))) * (np.abs(X) < 22)
    w_moss = np.clip(0.62 * cav_s * sm(0.20, 0.55, slope_s) + 0.24 * north * sm(0.15, 0.5, slope_s) * (0.3 + 0.7 * sm(0.0, 0.3, n_moss))
                     + 0.42 * gate_root + 0.40 * well_m + 0.45 * arch_back, 0, 0.72)
    w_moss = w_moss * (1 - 0.85 * onwalk) * (0.30 + 0.70 * sm(-0.25, 0.35, n_moss))

    # normalize base weights
    base = np.clip(1 - w_paving - w_cobble - w_path_sand, 0, 1)
    w_sand = base * (1 - w_rock) * (1 - w_dry) * (1 - w_gravel) * (1 - w_moss)
    w_dry = base * (1 - w_rock) * w_dry * (1 - w_gravel) * (1 - w_moss)
    w_gravel = base * (1 - w_rock) * w_gravel * (1 - w_moss)
    w_rock = base * w_rock * (1 - w_moss)
    w_sand += base * (1 - w_rock) * (1 - w_dry) * w_gravel * w_moss * 0.0  # noop, keep names clear
    tot = w_sand + w_dry + w_gravel + w_rock + w_moss + w_paving + w_cobble + w_path_sand
    tot = np.maximum(tot, 1e-4)
    w_sand, w_dry, w_gravel, w_rock, w_moss, w_paving, w_cobble, w_path_sand = [
        a / tot for a in (w_sand, w_dry, w_gravel, w_rock, w_moss, w_paving, w_cobble, w_path_sand)]

    print(f"masks ready {time.time()-t0:.1f}s; layer mix:", {k: round(float(np.mean(v)), 3) for k, v in
          dict(sand=w_sand, dry=w_dry, gravel=w_gravel, rock=w_rock, moss=w_moss, paving=w_paving, cobble=w_cobble, path=w_path_sand).items()}, flush=True)

    # load layers at 256 px, tile sizes (metres)
    L = {k: load_layer(k) for k in ["sand", "dry_earth", "rock_cliff", "gravel", "paving", "cobble", "moss", "dirt_moss", "mossy_rock"]}
    TILE_M = dict(sand=7.0, dry_earth=9.0, rock_cliff=10.0, gravel=4.2, paving=3.4, cobble=2.8, moss=2.2, dirt_moss=4.6, mossy_rock=6.5)

    albedo = np.zeros((BH, BW, 3), dtype=np.uint8)
    rough_o = np.zeros((BH, BW), dtype=np.uint8)
    height_o = np.zeros((BH, BW), dtype=np.float32)

    # pre-grade tiling layers (albedo + rough) once (256 px tiles -> cheap)
    G_L = {}
    for k, tex in L.items():
        G_L[k] = dict(alb=grade_layer(k, tex["albedo"]), rough=tex.get("rough", np.full((256, 256, 3), 0.8, np.float32))[..., 0],
                      height=tex.get("height", np.full((256, 256, 3), 0.5, np.float32))[..., 0],
                      nrm=tex.get("normal", None))

    STRIP = 160
    for r0 in range(0, BH, STRIP):
        r1 = min(BH, r0 + STRIP)
        Xs = X; Zs = Z[r0:r1]
        sl = slice(r0, r1)
        acc = np.zeros((r1 - r0, BW, 3), dtype=np.float32)
        rgh = np.zeros((r1 - r0, BW), dtype=np.float32)
        hgt = np.zeros((r1 - r0, BW), dtype=np.float32)

        def add_layer(key, w, tile_m, seed_off=0.0, sx=1, sz=1):
            nonlocal acc, rgh, hgt
            gl = G_L[key]
            u = Xs / tile_m + seed_off * 0.37
            v = Zs / tile_m + seed_off * 0.61
            # two-scale sample to break tiling
            a = tile(gl["alb"], u, v, sx, sz) * 0.62 + tile(gl["alb"], u * 0.37 + 0.21, v * 0.37 + 0.43, sz, sx) * 0.38
            acc += a * w[..., None]
            rgh += tile(gl["rough"], u, v, sx, sz) * w
            hgt += (tile(gl["height"], u, v, sx, sz) - 0.5) * w

        w2 = w_sand[sl]; add_layer("sand", w2, TILE_M["sand"], 0.0)
        add_layer("dry_earth", w_dry[sl], TILE_M["dry_earth"], 1.0)
        add_layer("gravel", w_gravel[sl], TILE_M["gravel"], 2.0)
        add_layer("rock_cliff", w_rock[sl], TILE_M["rock_cliff"], 3.0)
        add_layer("paving", w_paving[sl], TILE_M["paving"], 4.0)
        add_layer("cobble", w_cobble[sl], TILE_M["cobble"], 5.0)
        add_layer("moss", w_moss[sl], TILE_M["moss"], 6.0)
        add_layer("dirt_moss", w_path_sand[sl] * 0.55 + w_moss[sl] * 0.25, TILE_M["dirt_moss"], 7.0)
        # mossy rock accent in moss areas on steep slope
        add_layer("mossy_rock", np.clip(w_moss[sl] * (0.5 + 0.5 * sm(0.3, 0.7, slope[sl])), 0, 1) * 0.8, TILE_M["mossy_rock"], 8.0)

        # --- grading & atmosphere ---
        # dust film: thin sand-coloured overlay, stronger on windward (east/south) flats & near paths
        dust = np.clip(0.16 + 0.22 * sm(-0.1, 0.35, n_streak[sl]) + 0.28 * (1 - sm(0.5, 3.0, np.abs(slope[sl] - 0.12) * 10)), 0, 0.55)
        dust = dust * (1 - 0.5 * onwalk[sl])
        sand_col = np.array([0.74, 0.63, 0.47], dtype=np.float32)
        acc = acc * (1 - dust[..., None] * 0.55) + sand_col * (dust[..., None] * 0.55)

        # sun-bleach variation + strata banding on rock
        var = 0.90 + 0.16 * n_patch[sl] + 0.08 * n_wear[sl]
        acc *= var[..., None]
        strata = np.sin(Hf[sl] * 1.9 + gx[sl] * 2.5) * 0.5 + 0.5
        rockw = w_rock[sl] * 0.6
        acc *= (1 - rockw[..., None] * 0.16 * (1 - strata[..., None]))

        # ---- geology colour: stratified rock bands (iron-red / ochre / buff), pale gypsum cap rock,
        #      wind-scoured alkali patches on flats, cooler coarse scree in the cliff-to-flat transition
        lw = np.array([0.299, 0.587, 0.114], dtype=np.float32)
        bandw = 0.5 + 0.5 * np.sin(Hf[sl] * 1.05 + 2.2 * n_min[sl] + 0.9 * np.sin(Hf[sl] * 0.31 + 1.3 * n_patch[sl]))
        bt = np.stack([0.96 + 0.18 * bandw, 0.91 + 0.11 * bandw, 0.86 + 0.10 * bandw], -1)
        rw = np.clip(w_rock[sl] * 1.2, 0.0, 1.0)[..., None]
        acc = acc * (1.0 - 0.62 * rw) + (acc * bt) * (0.62 * rw)
        lum_c = (acc @ lw)[..., None]
        capm = (np.clip(w_rock[sl] * (1.0 - sm(0.22, 0.55, slope[sl])) * sm(22.0, 68.0, Hf[sl]), 0.0, 1.0) * 0.50)[..., None]
        cap_col = lum_c * np.array([1.16, 1.10, 0.99], dtype=np.float32) + np.array([0.03, 0.028, 0.02], dtype=np.float32)
        acc = acc * (1.0 - capm) + cap_col * capm
        salt = (np.clip(sm(0.24, 0.60, n_salt[sl]) * (1.0 - sm(0.06, 0.20, slope[sl])), 0.0, 1.0) * (1.0 - onwalk[sl]) * (1.0 - w_rock[sl]) * 0.42)[..., None]
        acc = acc * (1.0 - salt) + (lum_c * 1.20 + np.array([0.03, 0.03, 0.022], dtype=np.float32)) * salt
        scree_w = (np.clip(sm(0.24, 0.46, slope[sl]) * (1.0 - sm(0.50, 0.76, slope[sl])) * (1.0 - 0.4 * w_rock[sl]), 0.0, 1.0) * (1.0 - onwalk[sl]) * 0.55)[..., None]
        acc = acc * (1.0 - scree_w) + (acc * np.array([0.93, 0.92, 0.93], dtype=np.float32) + np.array([0.012, 0.011, 0.010], dtype=np.float32)) * scree_w
        # sun-facing / shaded aspect tint: slightly warmer on sunlit south-east faces, cooler in the north hollows
        asp = np.clip(gz[sl] * 0.35, -0.10, 0.10)[..., None]
        acc *= (1.0 + asp * np.array([0.30, 0.12, -0.10], dtype=np.float32))

        # AO: horizon AO * cavity (stronger now: cliffs and gullies keep deep creases even in flat ambient)
        ao = AO[sl] * (0.82 + 0.18 * sm(0.0, 0.6, AO[sl]))
        ao *= 1.0 - 0.16 * sm(0.15, 1.4, cav[sl])
        ao = np.clip(ao, 0.28, 1.0)
        acc *= (0.72 + 0.28 * ao)[..., None]

        # global palette lock: warm shadows, slightly stronger contrast
        lum = acc @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        acc = lum[..., None] + (acc - lum[..., None]) * 1.06
        acc = np.clip((acc - 0.5) * 1.06 + 0.5, 0, 1)

        albedo[sl] = (np.clip(acc, 0, 1) * 255).astype(np.uint8)
        r = np.clip(rgh, 0.25, 0.98)
        # matte desert ground: no polished walked stone, dust/paving stay near-diffuse (0.86..0.98)
        r = 0.88 + 0.10 * r + 0.04 * w_gravel[sl] + 0.05 * w_sand[sl] - 0.07 * w_paving[sl] - 0.06 * w_cobble[sl]
        r = np.clip(r + 0.03 * w_moss[sl] + 0.02 * (n_wear[sl] - 0.5), 0.80, 0.985)
        rough_o[sl] = (r * 255).astype(np.uint8)
        height_o[sl] = Hf[sl] * 0.62 + hgt * 0.085 + hgt * 0.0

    print(f"albedo/rough done {time.time()-t0:.1f}s", flush=True)

    # normal map from combined height (downsample to 2048)
    NW, NH = 2048, 1946
    Hs = np.asarray(Image.fromarray(height_o).resize((NW, NH), Image.BILINEAR), dtype=np.float32)
    dz, dx = np.gradient(Hs, pz * BH / NH, px * BW / NW)
    # soften micro noise a little
    dx = gaussian_filter(dx, 0.6); dz = gaussian_filter(dz, 0.6)
    strength = 0.85
    nx_ = -dx * strength; nz_ = -dz * strength; ny_ = np.ones_like(nx_)
    ln = np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
    # glTF tangent space: tangent=+X, bitangent=+Z (w=-1) -> R=x slope, G=z slope, B=up
    nrm = np.stack([nx_ / ln, nz_ / ln, ny_ / ln], -1)
    nrm_img = ((nrm * 0.5 + 0.5) * 255).astype(np.uint8)
    Image.fromarray(nrm_img).save(os.path.join(OUT, "terrain_core_normal.jpg"), quality=92, subsampling=0)

    # ORM (2048): R=AO, G=rough, B=0
    ao_s = np.asarray(Image.fromarray((np.clip(AO, 0, 1) * 255).astype(np.uint8)).resize((NW, NH), Image.BILINEAR), dtype=np.float32) / 255.0
    ro_s = np.asarray(Image.fromarray(rough_o).resize((NW, NH), Image.BILINEAR), dtype=np.float32) / 255.0
    orm = np.stack([np.clip(ao_s, 0, 1), ro_s, np.zeros_like(ro_s)], -1)
    Image.fromarray((orm * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_orm.jpg"), quality=92, subsampling=0)
    Image.fromarray(albedo).save(os.path.join(OUT, "terrain_core_albedo.jpg"), quality=90, subsampling=1)
    Image.fromarray(rough_o).save(os.path.join(OUT, "terrain_core_rough.jpg"), quality=88)
    # splat mask (1024): R = stony (rock + gravel/scree), G = dune sand, B = dry earth / worn path / moss base
    SW, SH = 1024, 973
    def _u8(a):
        return Image.fromarray((np.clip(a, 0.0, 1.0) * 255).astype(np.uint8)).resize((SW, SH), Image.BILINEAR)
    r_im = _u8(np.clip(w_rock + w_gravel * 0.85, 0.0, 1.0))
    g_im = _u8(np.clip(w_sand * 1.18 + w_path_sand * 0.25, 0.0, 1.0))
    b_im = _u8(np.clip(w_dry + w_path_sand * 0.65 + w_moss * 0.35 + w_paving * 0.35 + w_cobble * 0.35, 0.0, 1.0))
    Image.merge("RGB", (r_im, g_im, b_im)).save(os.path.join(OUT, "terrain_core_splat.png"))
    print(f"splat map saved {time.time()-t0:.1f}s", flush=True)
    # preview: downsized
    Image.fromarray(albedo).resize((1024, 973), Image.LANCZOS).save(os.path.join(ROOT, "preview/shots/terrain_albedo_preview.jpg"), quality=88)
    Image.fromarray((np.clip(AO, 0, 1) * 255).astype(np.uint8)).resize((512, 486), Image.LANCZOS).save(os.path.join(ROOT, "preview/shots/terrain_ao_preview.jpg"))
    print(f"core bake complete {time.time()-t0:.1f}s", flush=True)

# ------------------------------------------------------------------ far bake (1024)
def bake_far():
    S = 1024
    x = np.linspace(-W.FAR, W.FAR, S, dtype=np.float32)
    X, Z = np.meshgrid(x, x)
    H = W.height(X, Z, detail=False).astype(np.float32)
    gz, gx = np.gradient(H, 2 * W.FAR / S)
    slope = np.sqrt(gx * gx + gz * gz)
    L = {k: load_layer(k, 128) for k in ["sand", "dry_earth", "rock_cliff"]}
    w_rock = smoothstep(0.24, 0.56, slope + 0.07 * W.fbm(X, Z, 220.0, 2, 3.0))
    w_dry = (1 - w_rock) * np.clip(W.fbm(X, Z, 160.0, 3, 5.0) + 0.25, 0, 1)
    w_sand = np.clip(1 - w_rock - w_dry, 0, 1)
    acc = np.zeros((S, S, 3), dtype=np.float32)
    for k, w, tm in (("sand", w_sand, 34.0), ("dry_earth", w_dry, 38.0), ("rock_cliff", w_rock, 44.0)):
        alb = grade_layer(k, L[k]["albedo"])
        acc += tile(alb, X / tm, Z / tm) * w[..., None]
    az = W.WATER_Y
    lake = H < az - 0.5
    acc[lake] = np.array([0.42, 0.36, 0.26], dtype=np.float32)   # lakebed
    # baked geological strata + wash streaks on the far ranges (the shader adds finer bands on top)
    strata = 0.5 + 0.5 * np.sin(H * 0.40 + np.sin(X * 0.0105 + Z * 0.008) * 3.0)
    streak = W.fbm(X, Z, 95.0, 2, 7.0)
    acc *= (0.80 + 0.26 * strata + 0.12 * streak)[..., None]
    # mineral bands: iron-red vs buff sandstone layers following elevation (offset by low-frequency noise)
    bandw = 0.5 + 0.5 * np.sin(H * 0.21 + 2.6 * W.fbm(X, Z, 420.0, 2, 9.0) + 0.8 * np.sin(H * 0.07))
    acc *= np.stack([0.90 + 0.16 * bandw, 0.88 + 0.10 * bandw, 0.86 + 0.07 * bandw], -1)
    # valley / gully occlusion from a blurred height field
    Hb = gaussian_filter(H, 2.5)
    ao_f = np.clip(0.84 + 0.16 * (H - Hb) / 6.5, 0.58, 1.0)
    acc *= (0.70 + 0.30 * ao_f)[..., None]
    # aerial base: slightly darker + cooler + lower saturation so far ridges sit back in the haze instead of glowing white
    lum = acc @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    acc = lum[..., None] + (acc - lum[..., None]) * 0.86
    acc *= np.array([0.802, 0.762, 0.752], dtype=np.float32)
    acc = np.clip(acc, 0, 1)
    Image.fromarray((acc * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_albedo.jpg"), quality=88)
    # far normal
    dz, dx = np.gradient(H, 2 * W.FAR / S)
    nx_, nz_ = -dx * 1.3, -dz * 1.3
    ny_ = np.ones_like(nx_)
    ln = np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
    nrm = np.stack([nx_ / ln, nz_ / ln, ny_ / ln], -1)
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_normal.jpg"), quality=90)
    rough = np.clip(0.93 + 0.04 * w_sand - 0.05 * w_rock, 0.86, 0.98)
    orm = np.stack([ao_f.astype(np.float32), rough, np.zeros_like(rough)], -1)
    Image.fromarray((np.clip(orm, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_orm.jpg"), quality=88)

# ------------------------------------------------------------------ lake bathymetry (for shoreline shading)
def make_lake_depth():
    lx, lz, lr = W.LAKE
    R = lr * 1.25
    S = 384
    xs = np.linspace(lx - R, lx + R, S, dtype=np.float32)
    zs = np.linspace(lz - R, lz + R, S, dtype=np.float32)
    X, Z = np.meshgrid(xs, zs)
    H = W.height(X, Z, detail=False).astype(np.float32)
    dep = np.clip((W.WATER_Y - H) / (W.WATER_Y - W.LAKE_BED), 0.0, 1.0)
    Image.fromarray((dep * 255).astype(np.uint8)).save(os.path.join(OUT, "lake_depth.png"))
    print(f"lake depth {S}x{S} R={R:.1f} shallow_frac={(dep > 0.02).mean():.2f}", flush=True)

# ------------------------------------------------------------------ meshes
def make_grid_mesh(xs, zs, uv_bounds, skip_rect=None):
    X, Z = np.meshgrid(xs, zs)
    H = W.height(X, Z).astype(np.float64)
    eps = 0.75
    hx = (W.height(X + eps, Z, False) - W.height(X - eps, Z, False)) / (2 * eps)
    hz = (W.height(X, Z + eps, False) - W.height(X, Z - eps, False)) / (2 * eps)
    n = np.stack([-hx, np.ones_like(hx), -hz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    u0, u1, v0, v1 = uv_bounds
    U = (X - u0) / (u1 - u0)
    V = (Z - v0) / (v1 - v0)
    nx, nz = len(xs), len(zs)
    idx = []
    for j in range(nz - 1):
        for i in range(nx - 1):
            if skip_rect is not None:
                cx = (xs[i] + xs[i + 1]) / 2; cz = (zs[j] + zs[j + 1]) / 2
                x0, x1, z0, z1 = skip_rect
                if x0 < cx < x1 and z0 < cz < z1:
                    continue
            a = j * nx + i; b = a + 1; c = a + nx; d = c + 1
            idx.append((a, c, b)); idx.append((b, c, d))
    idx = np.array(idx)
    pos = np.stack([X, H, Z], -1).reshape(-1, 3)
    nrm = n.reshape(-1, 3)
    uv = np.stack([U, V], -1).reshape(-1, 2)
    tan = np.tile(np.array([1.0, 0.0, 0.0, -1.0]), (len(pos), 1))
    return pos, nrm, uv, idx, tan, float(H.min()), float(H.max())

def save_terrain_glb(path, pos, nrm, uv, idx, tan, mat, tex_rel):
    m = G.Mesh("terrain")
    m.pos.append(pos); m.nrm.append(nrm); m.uv.append(uv); m.idx.append(idx); m.mat.append(0)
    mats = [dict(name=mat, albedo=tex_rel + "_albedo.jpg", normal=tex_rel + "_normal.jpg",
                 orm=tex_rel + "_orm.jpg", occlusion=tex_rel + "_orm.jpg", roughness=1.0, metallic=0.0)]
    # patch save_glb to include tangents
    _save_glb_tan(path, m, mats, tan)

def _save_glb_tan(path, mesh, materials, tan):
    import struct
    # quick approach: temporarily monkey-patch by writing tangents into glb via custom builder
    textures = {}
    bin_parts = []; offset = 0; views = []; accs = []; gtex = []; gimg = []; tindex = {}
    def add_view(data, target=None):
        nonlocal offset
        b = bytearray(data); pad = (4 - len(b) % 4) % 4; b.extend(b"\x00" * pad)
        v = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target is not None: v["target"] = target
        views.append(v); bin_parts.append(bytes(b)); offset += len(b)
        return len(views) - 1
    def add_acc(arr, ctype, atype, target=None, minmax=False):
        arr = np.ascontiguousarray(arr); bv = add_view(arr.tobytes(), target)
        a = {"bufferView": bv, "componentType": ctype, "count": int(arr.shape[0]), "type": atype}
        if minmax:
            a2 = arr.reshape(arr.shape[0], -1); a["min"] = [float(v) for v in a2.min(0)]; a["max"] = [float(v) for v in a2.max(0)]
        accs.append(a); return len(accs) - 1
    def tref(uri):
        if uri not in tindex:
            gimg.append({"uri": uri}); gtex.append({"source": len(gimg) - 1, "sampler": 0})
            tindex[uri] = len(gtex) - 1
        return tindex[uri]
    gmats = []
    for m in materials:
        gm = {"name": m["name"], "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1],
              "metallicFactor": m.get("metallic", 0.0), "roughnessFactor": m.get("roughness", 1.0)}}
        if m.get("albedo"): gm["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tref(m["albedo"])}
        if m.get("orm"): gm["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": tref(m["orm"])}
        if m.get("normal"): gm["normalTexture"] = {"index": tref(m["normal"]), "scale": 1.0}
        if m.get("occlusion"): gm["occlusionTexture"] = {"index": tref(m["occlusion"]), "strength": 0.85}
        gmats.append(gm)
    prims = []
    for p, n, u, t, i, mt in zip(mesh.pos, mesh.nrm, mesh.uv, [tan], mesh.idx, mesh.mat):
        attrs = {
            "POSITION": add_acc(p.astype(np.float32), 5126, "VEC3", 34962, True),
            "NORMAL": add_acc(n.astype(np.float32), 5126, "VEC3", 34962),
            "TANGENT": add_acc(t.astype(np.float32), 5126, "VEC4", 34962),
            "TEXCOORD_0": add_acc(u.astype(np.float32), 5126, "VEC2", 34962),
        }
        idx_a = add_acc(i.astype(np.uint32).reshape(-1), 5125, "SCALAR", 34963)
        prims.append({"attributes": attrs, "indices": idx_a, "material": mt, "mode": 4})
    gltf = {"asset": {"version": "2.0", "generator": "Dharagarh"},
            "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": mesh.name}],
            "meshes": [{"name": mesh.name, "primitives": prims}], "materials": gmats,
            "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": offset}],
            "textures": gtex, "images": gimg, "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]}
    jb = json.dumps(gltf, separators=(",", ":")).encode()
    while len(jb) % 4: jb += b" "
    bb = b"".join(bin_parts)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total)); f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
        f.write(struct.pack("<II", len(bb), 0x004E4942)); f.write(bb)

def build_meshes():
    t0 = time.time()
    # core grid 1.5 m
    xs = np.linspace(W.CORE_X[0], W.CORE_X[1], 267)
    zs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 254)
    pos, nrm, uv, idx, tan, hmin, hmax = make_grid_mesh(xs, zs, (W.CORE_X[0], W.CORE_X[1], W.CORE_Z[0], W.CORE_Z[1]))
    save_terrain_glb(os.path.join(OUT, "terrain_core.glb"), pos, nrm, uv, idx, tan, "terrain_core", "terrain_core")
    print("core mesh", len(pos), "verts", len(idx), "tris", f"{time.time()-t0:.1f}s", hmin, hmax, flush=True)
    # far grid 25 m whose cell edges land exactly on the core boundary (x = +-200, z = -200 / +180):
    # no overlap, no gap, so the coarse far mesh can never poke through the detailed core mesh
    # 12.5 m far cells (still ~44k verts) so the lake basin / distant ranges read as rock formations, not low-poly facets
    far_xs = np.arange(-W.FAR, W.FAR + 0.1, 12.5)
    far_zs = far_xs.copy()
    far_zs = np.where(np.abs(far_zs - 175.0) < 1.0, W.CORE_Z[1], far_zs)      # 175 -> 180 aligns with core south edge
    skip = (W.CORE_X[0] + 0.5, W.CORE_X[1] - 0.5, W.CORE_Z[0] + 0.5, W.CORE_Z[1] - 0.5)
    pos, nrm, uv, idx, tan, hmin, hmax = make_grid_mesh(far_xs, far_zs, (-W.FAR, W.FAR, -W.FAR, W.FAR), skip_rect=skip)
    save_terrain_glb(os.path.join(OUT, "terrain_far.glb"), pos, nrm, uv, idx, tan, "terrain_far", "terrain_far")
    print("far mesh", len(pos), "verts", len(idx), "tris", flush=True)

def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "bake", "far"):
        bake_far()
        print("far bake done", flush=True)
    if what in ("all", "bake"):
        xs, zs, H1 = build_height_grid()
        bake_core(xs, zs, H1)
    if what in ("all", "mesh"):
        build_meshes()
    if what in ("all", "lake"):
        make_lake_depth()

if __name__ == "__main__":
    main()
