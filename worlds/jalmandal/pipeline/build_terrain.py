#!/usr/bin/env python3
"""Jalmandal terrain build:
  - core + far terrain meshes (GLB with tangents)
  - baked mega-textures: albedo / normal / ORM (AO, roughness, metal) for core + far
  - 1 m height grid (height_core.bin) for runtime snapping
"""
import os, sys, json, time, struct
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def as W
import glb as G

ROOT = "/storage/emulated/0/JALMANDAL"
TEX = os.path.join(ROOT, "assets/textures")
SRC = os.path.join(TEX, "src")
OUT = os.path.join(ROOT, "assets/terrain")
SHOTS = os.path.join(ROOT, "preview/shots")
os.makedirs(OUT, exist_ok=True); os.makedirs(SHOTS, exist_ok=True)

CORE_W = W.CORE_X[1] - W.CORE_X[0]
CORE_D = W.CORE_Z[1] - W.CORE_Z[0]
BAKE = 2048
BAKE_H = 2048

# ------------------------------------------------------------------ layers
PALETTE = {
    "rock_cliff":   ((0.66, 0.76, 0.82), 0.58),
    "mossy_rock":   ((0.56, 0.70, 0.66), 0.64),
    "sand":         ((0.66, 0.70, 0.62), 0.52),
    "gravel":       ((0.58, 0.66, 0.66), 0.52),
    "moss":         ((0.42, 0.60, 0.42), 0.80),
    "mossy_ground": ((0.48, 0.62, 0.46), 0.74),
    "dirt_moss":    ((0.46, 0.48, 0.40), 0.62),
    "paving":       ((0.72, 0.80, 0.84), 0.52),
    "cobble":       ((0.70, 0.78, 0.82), 0.52),
    "dry_earth":    ((0.52, 0.52, 0.46), 0.58),
}


def grade_layer(name, rgb):
    gain, sat = PALETTE.get(name, ((1, 1, 1), 1.0))
    rgb = rgb * np.array(gain, dtype=np.float32)
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    rgb = lum[..., None] + (rgb - lum[..., None]) * sat
    return np.clip(rgb, 0, 1)


def load_layer(name, size=256):
    d = os.path.join(SRC, name)
    out = {}
    for k, f in (("albedo", "albedo.jpg"), ("normal", "normal.jpg"), ("rough", "rough.jpg"), ("height", "height.jpg"), ("ao", "ao.jpg")):
        p = os.path.join(d, f)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((size, size), Image.BOX)
            out[k] = np.asarray(im, dtype=np.float32) / 255.0
    return out


def tile(tex, u, v):
    S = tex.shape[0]
    iu = np.floor(u * S).astype(np.int32) % S
    iv = np.floor(v * S).astype(np.int32) % S
    return tex[iv, iu]


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ height grids
def build_height_grid():
    nx, nz = 301, 301
    xs = np.linspace(W.CORE_X[0], W.CORE_X[1], nx)
    zs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], nz)
    X, Z = np.meshgrid(xs, zs)
    H = W.height(X, Z).astype(np.float32)
    return xs, zs, H


def horizon_ao(H, dx=1.0, ndir=12, steps=(1, 2, 3, 4, 6, 8, 11, 15, 20, 27, 36)):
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
        acc += 1.0 / np.sqrt(1.0 + np.maximum(maxsl, 0.0) ** 2.4)
    return np.clip(acc / ndir, 0.22, 1.0)


# ------------------------------------------------------------------ core bake
def bake_core(xs, zs, H1):
    t0 = time.time()
    BW, BH = BAKE, BAKE_H
    X = np.linspace(W.CORE_X[0], W.CORE_X[1], BW, dtype=np.float32)[None, :]
    Z = np.linspace(W.CORE_Z[0], W.CORE_Z[1], BH, dtype=np.float32)[:, None]
    px = CORE_W / BW; pz = CORE_D / BH
    Hf = zoom(H1, (BH / H1.shape[0], BW / H1.shape[1]), order=1).astype(np.float32)
    gz, gx = np.gradient(Hf, pz, px)
    slope = np.sqrt(gx * gx + gz * gz)
    print("  gradient", flush=True)

    ao1 = horizon_ao(H1, 1.0)
    ao1[:6, :] = ao1[6:7, :]; ao1[-6:, :] = ao1[-7:-6, :]
    ao1[:, :6] = ao1[:, 6:7]; ao1[:, -6:] = ao1[:, -7:-6]
    AO = zoom(ao1, (BH / H1.shape[0], BW / H1.shape[1]), order=1).astype(np.float32)

    # coarse noise fields, zoomed
    nxs = np.linspace(W.CORE_X[0], W.CORE_X[1], 384, dtype=np.float32)
    nzs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 384, dtype=np.float32)
    NXg, NZg = np.meshgrid(nxs, nzs)

    def zn(fn, sig=0.0):
        a = fn(NXg, NZg).astype(np.float32)
        if sig > 0:
            a = gaussian_filter(a, sig, mode="nearest")
        return zoom(a, (BH / a.shape[0], BW / a.shape[1]), order=1).astype(np.float32)

    n_big = zn(lambda x, z: W.fbm(x, z, 64.0, 3, 31.0))
    n_mid = zn(lambda x, z: W.fbm(x, z, 21.0, 3, 37.0))
    n_fine = zn(lambda x, z: W.fbm(x, z, 6.5, 2, 41.0))
    n_moss = zn(lambda x, z: W.fbm(x, z, 15.0, 3, 47.0))
    n_streak = zn(lambda x, z: W.fbm(x * 0.62 + z * 0.18, z * 0.22 - x * 0.08, 17.0, 3, 53.0))
    n_hue = zn(lambda x, z: W.fbm(x, z, 90.0, 2, 59.0))
    print("  noise", flush=True)

    L = {k: load_layer(k, 256) for k in ["sand", "gravel", "rock_cliff", "mossy_rock", "moss", "mossy_ground", "dirt_moss", "paving", "cobble", "dry_earth"]}

    def lay(k, tm):
        return tile(grade_layer(k, L[k]["albedo"]), X / tm, Z / tm)

    def layr(k, tm):
        r = L[k].get("rough", np.full((256, 256, 3), 0.8, dtype=np.float32))[..., 0]
        return tile(np.stack([r, r, r], -1), X / tm, Z / tm)[..., 0]

    # ---------------- masks
    H = Hf
    st = slope
    # flat-ish climbing areas on steep natural terrain get rock; ledge moss where slope < 0.55
    ledge = 1 - sm(0.45, 0.85, st)
    # strata banding (geology)
    strata = 0.5 + 0.5 * np.sin(H * 0.58 + 2.2 * W.fbm(X, Z, 80.0, 2, 3.0) + 0.9 * np.sin(H * 0.16) + 1.4 * n_big)
    # land layers
    w_moss = np.clip(ledge * (0.35 + 0.9 * sm(0.28, 0.72, n_moss + 0.25 * n_mid)) * (1.0 - sm(26.0, 58.0, H) * 0.55), 0, 1)
    w_soil = np.clip((1 - ledge) * 0.0 + 0.20 * sm(0.35, 0.7, n_big), 0, 1) * (1 - w_moss * 0.7)
    w_rock = np.clip(1.0 - w_moss - w_soil, 0, 1)
    rock_c = lay("rock_cliff", 17.0) * (0.80 + 0.30 * strata[..., None])
    # dark streaks + mineral veins on cliff
    rock_c *= (1.0 - 0.26 * sm(0.52, 0.82, n_streak))[..., None]
    mrock_c = lay("mossy_rock", 13.0)
    moss_c = lay("moss", 9.0) * (0.86 + 0.28 * n_fine[..., None])
    mgr_c = lay("mossy_ground", 11.0)
    soil_c = lay("dirt_moss", 10.0)
    land = rock_c * w_rock[..., None] + (mgr_c * 0.55 + moss_c * 0.45) * w_moss[..., None] + soil_c * w_soil[..., None]
    land_r = (0.62 * w_rock + 0.86 * w_moss + 0.80 * w_soil) + 0.10 * (n_fine - 0.5) + 0.10 * (1 - strata)
    print("  land", flush=True)

    # ---------------- underwater lakebed
    depth = np.maximum(0.0, -H)
    sand_c = lay("sand", 9.0)
    grav_c = lay("gravel", 7.0)
    algae = sm(0.50, 0.76, n_moss * 0.6 + n_mid * 0.4)
    bed = (sand_c * (1 - 0.55 * algae[..., None]) + grav_c * 0.25 + np.array([0.10, 0.22, 0.14], dtype=np.float32) * (0.55 * algae[..., None]))
    bed = bed * (0.92 - 0.35 * sm(0.0, 5.5, depth))[..., None]
    deep_tint = np.array([0.045, 0.115, 0.13], dtype=np.float32)
    bed = bed * (1 - 0.62 * sm(1.0, 7.5, depth)[..., None]) + deep_tint * (0.62 * sm(1.0, 7.5, depth)[..., None])
    bed_r = 0.55 - 0.20 * sm(0.0, 6.0, depth)

    # ---------------- wet shoreline band
    w_shore = sm(2.6, 1.2, H) * sm(-2.2, -0.3, H)
    shore_c = lay("mossy_rock", 8.0) * 0.55 + np.array([0.035, 0.05, 0.055], dtype=np.float32) * 0.45
    shore_c *= (0.82 + 0.25 * n_fine[..., None])
    # blend land -> shore -> bed by height
    alb = land.copy()
    rough = land_r.copy()
    t_shore = sm(2.4, 0.9, H)
    alb = alb * (1 - t_shore[..., None]) + shore_c * t_shore[..., None]
    rough = rough * (1 - t_shore) + 0.34 * t_shore
    t_bed = sm(-0.4, -1.6, H)
    alb = alb * (1 - t_bed[..., None]) + bed * t_bed[..., None]
    rough = rough * (1 - t_bed) + bed_r * t_bed
    # wet band just above water (glossy dark strip 0 .. 0.6m)
    wet_hi = sm(0.95, 0.05, H)
    rough = rough * (1 - 0.55 * wet_hi) + 0.16 * 0.55 * wet_hi
    alb *= (1.0 - 0.18 * wet_hi)[..., None]
    print("  base blend", flush=True)

    # ---------------- built pads
    def pad_mask(cx, cz, hx, hz, rad, blend):
        sd = W.rrect(cx, cz, hx, hz, rad, X, Z)
        return 1.0 - sm(0.0, blend, sd + 1.6 * (n_mid - 0.5))

    p_arr = pad_mask(0.0, 130.0, 16.0, 11.0, 5.0, 3.0)
    p_vs = pad_mask(W.VILLAGE_SE[0], W.VILLAGE_SE[1], 22.0, 15.0, 8.0, 4.5)
    p_vw = pad_mask(W.VILLAGE_SW[0], W.VILLAGE_SW[1], 22.0, 15.0, 8.0, 4.5)
    p_out = pad_mask(-112.0, -60.0, 14.0, 10.0, 6.0, 3.5)
    # stair pass corridor: |x|<5.5, z 136..214
    pass_w = (1 - sm(4.6, 8.0, np.abs(X) + 1.2 * (n_mid - 0.5))) * sm(135.0, 140.0, Z) * (1 - sm(212.0, 224.0, Z))
    # paving/cobble textures
    pav_c = lay("paving", 5.0) * (0.86 + 0.20 * n_fine[..., None])
    cob_c = lay("cobble", 4.2) * (0.84 + 0.22 * n_fine[..., None])
    # village pads: cobble with moss & dirt creeping in
    v_mix = sm(0.40, 0.68, n_moss * 0.55 + n_fine * 0.35) * 0.8
    vil_c = cob_c * (1 - v_mix[..., None]) + (soil_c * 0.6 + moss_c * 0.4) * v_mix[..., None]
    for (pm, colr, rr) in ((p_arr, pav_c, 0.42), (p_vs, vil_c, 0.58), (p_vw, vil_c, 0.58), (p_out, pav_c, 0.46)):
        alb = alb * (1 - pm[..., None]) + colr * pm[..., None]
        rough = rough * (1 - pm) + (rr + 0.10 * (n_fine - 0.5)) * pm
    # stair corridor baked as banded stone steps
    step_band = 0.5 + 0.5 * np.sin(Z * 2.0 * np.pi / 1.15)
    step_c = (pav_c * 0.92 + cob_c * 0.10) * (0.72 + 0.36 * step_band[..., None])
    # horizontal tread shadow line each 1.15m
    edge = sm(0.42, 0.5, step_band) * sm(1.0, 0.88, step_band)
    step_c *= (1.0 - 0.35 * edge)[..., None]
    alb = alb * (1 - pass_w[..., None]) + step_c * pass_w[..., None]
    rough = rough * (1 - pass_w) + 0.44 * pass_w
    # wet moss fringes around pads
    fringe = np.clip((p_arr + p_vs + p_vw + p_out + pass_w), 0, 1)
    alb *= (1.0 - 0.10 * fringe)[..., None]
    print("  pads", flush=True)

    # ---------------- strata / atmosphere grading
    # blue-hour cool global grade + subtle saturation lift in lit flats
    lum = alb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    alb = lum[..., None] + (alb - lum[..., None]) * 1.06
    alb *= np.array([0.94, 0.985, 1.02], dtype=np.float32)
    # variation by low-frequency hue noise
    alb *= (0.92 + 0.16 * n_hue)[..., None]
    # baked AO multiply
    ao_c = np.clip(AO * (0.90 + 0.12 * n_mid), 0.20, 1.0)
    alb *= (0.55 + 0.45 * ao_c)[..., None]
    # lakebed: AO irrelevant; lift so it glows turquoise through water
    alb = np.clip(alb, 0.0, 1.0)

    Image.fromarray((alb * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_albedo.jpg"), quality=90)
    rough = np.clip(rough, 0.12, 0.97)
    orm = np.stack([ao_c, rough, np.zeros_like(rough)], -1)
    Image.fromarray((np.clip(orm, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_orm.jpg"), quality=88)

    # normal map from height (mesostructure); tangent space (x=+X, y=+Z, z=up)
    k_n = 2.6
    nx_ = -gx * k_n; nz_ = -gz * k_n; ny_ = np.ones_like(nx_)
    ln = np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
    nrm = np.stack([nx_ / ln * 0.5 + 0.5, nz_ / ln * 0.5 + 0.5, ny_ / ln * 0.5 + 0.5], -1)
    Image.fromarray((nrm * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_normal.jpg"), quality=90)

    # previews
    Image.fromarray((alb * 255).astype(np.uint8)).resize((700, 700), Image.LANCZOS).save(os.path.join(SHOTS, "terrain_core_albedo_preview.jpg"), quality=88)
    Image.fromarray((ao_c * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(os.path.join(SHOTS, "terrain_ao_preview.jpg"), quality=85)
    print(f"core bake complete {time.time()-t0:.1f}s", flush=True)


# ------------------------------------------------------------------ far bake
def bake_far():
    S = 1024
    x = np.linspace(-W.FAR, W.FAR, S, dtype=np.float32)
    X, Z = np.meshgrid(x, x)
    H = W.height(X, Z, detail=False).astype(np.float32)
    gz, gx = np.gradient(H, 2 * W.FAR / S)
    slope = np.sqrt(gx * gx + gz * gz)
    L = {k: load_layer(k, 128) for k in ["rock_cliff", "mossy_rock", "moss", "dirt_moss", "sand"]}
    w_rock = sm(0.26, 0.60, slope + 0.08 * W.fbm(X, Z, 200.0, 2, 3.0))
    w_moss = np.clip((1 - w_rock) * (0.35 + 0.8 * sm(0.30, 0.72, W.fbm(X, Z, 150.0, 3, 5.0))) * (1 - sm(40.0, 90.0, H) * 0.6), 0, 1)
    w_rock = np.clip(w_rock + 0.15, 0, 1)
    w_moss *= (1 - w_rock * 0.6)
    w_dry = np.clip(1 - w_rock - w_moss, 0, 1)
    acc = np.zeros((S, S, 3), dtype=np.float32)
    for k, w, tm in (("rock_cliff", w_rock, 46.0), ("moss", w_moss, 36.0), ("dirt_moss", w_dry, 40.0)):
        a = grade_layer(k, L[k]["albedo"])
        acc += tile(a, X / tm, Z / tm) * w[..., None]
    acc = np.clip(acc, 0, 1)
    # strata + stains
    strata = 0.5 + 0.5 * np.sin(H * 0.50 + np.sin(X * 0.012 + Z * 0.009) * 3.0)
    acc *= (0.80 + 0.26 * strata + 0.10 * W.fbm(X, Z, 110.0, 2, 7.0))[..., None]
    # flooded caldera basin outside the core: lakebed
    lake = H < -0.4
    acc[lake] = np.array([0.06, 0.13, 0.14], dtype=np.float32)
    # valley AO
    Hb = gaussian_filter(H, 2.5)
    ao_f = np.clip(0.84 + 0.16 * (H - Hb) / 7.0, 0.55, 1.0)
    acc *= (0.66 + 0.34 * ao_f)[..., None]
    # aerial perspective base: cooler & slightly desaturated
    lum = acc @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    acc = lum[..., None] + (acc - lum[..., None]) * 0.86
    acc *= np.array([0.78, 0.86, 0.94], dtype=np.float32)
    acc = np.clip(acc, 0, 1)
    Image.fromarray((acc * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_albedo.jpg"), quality=88)
    # far normal (same tangent convention)
    k_n = 1.5
    nx_, nz_, ny_ = -gx * k_n, -gz * k_n, np.ones_like(gx)
    ln = np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
    nrm = np.stack([nx_ / ln, nz_ / ln, ny_ / ln], -1)
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_normal.jpg"), quality=90)
    rough = np.clip(0.90 + 0.04 * w_moss - 0.10 * w_rock, 0.72, 0.97)
    orm = np.stack([ao_f.astype(np.float32), rough, np.zeros_like(rough)], -1)
    Image.fromarray((np.clip(orm, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_orm.jpg"), quality=88)
    print("far bake done", flush=True)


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
    U = (X - u0) / (u1 - u0); V = (Z - v0) / (v1 - v0)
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
    _save_glb_tan(path, m, mats, tan)


def _save_glb_tan(path, mesh, materials, tan):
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
        if m.get("occlusion"): gm["occlusionTexture"] = {"index": tref(m["occlusion"]), "strength": 0.9}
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
    gltf = {"asset": {"version": "2.0", "generator": "Jalmandal"},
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
    # core grid ~1.2 m
    xs = np.linspace(W.CORE_X[0], W.CORE_X[1], 251)
    zs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 251)
    pos, nrm, uv, idx, tan, hmin, hmax = make_grid_mesh(xs, zs, (W.CORE_X[0], W.CORE_X[1], W.CORE_Z[0], W.CORE_Z[1]))
    save_terrain_glb(os.path.join(OUT, "terrain_core.glb"), pos, nrm, uv, idx, tan, "terrain_core", "terrain_core")
    print("core mesh", len(pos), "verts", len(idx), "tris", f"{time.time()-t0:.1f}s", hmin, hmax, flush=True)
    # far grid 12.5 m aligned to core edges in Z
    step = 12.5
    far_xs = np.arange(-W.FAR, W.FAR + 0.1, step)
    allz = np.arange(-W.FAR, W.FAR + 0.1, step)
    # replace nodes strictly inside core z range by the two core edges
    outer_lo = allz[allz <= W.CORE_Z[0]].copy(); outer_lo = outer_lo[outer_lo < W.CORE_Z[0] - 0.1]
    outer_hi = allz[allz >= W.CORE_Z[1]].copy(); outer_hi = outer_hi[outer_hi > W.CORE_Z[1] + 0.1]
    far_zs = np.concatenate([outer_lo, [W.CORE_Z[0], W.CORE_Z[1]], outer_hi])
    skip = (W.CORE_X[0] + 0.5, W.CORE_X[1] - 0.5, W.CORE_Z[0] + 0.5, W.CORE_Z[1] - 0.5)
    pos, nrm, uv, idx, tan, hmin, hmax = make_grid_mesh(far_xs, far_zs, (-W.FAR, W.FAR, -W.FAR, W.FAR), skip_rect=skip)
    save_terrain_glb(os.path.join(OUT, "terrain_far.glb"), pos, nrm, uv, idx, tan, "terrain_far", "terrain_far")
    print("far mesh", len(pos), "verts", len(idx), "tris", flush=True)


def save_height_grid(xs, zs, H1):
    (H1.astype(np.float32)).tofile(os.path.join(OUT, "height_core.bin"))
    meta = {"nx": len(xs), "nz": len(zs), "x0": float(xs[0]), "x1": float(xs[-1]), "z0": float(zs[0]), "z1": float(zs[-1]),
            "min": float(H1.min()), "max": float(H1.max())}
    json.dump(meta, open(os.path.join(OUT, "height_core.json"), "w"), indent=1)
    print("height grid saved", meta)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "far"):
        bake_far()
    if what in ("all", "bake"):
        xs, zs, H1 = build_height_grid()
        save_height_grid(xs, zs, H1)
        bake_core(xs, zs, H1)
    if what in ("all", "mesh"):
        build_meshes()


if __name__ == "__main__":
    main()
