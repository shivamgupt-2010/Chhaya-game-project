#!/usr/bin/env python3
"""Jalmandal 2,100 x 2,100 m chunked terrain pipeline:
  - 513x513 master height grid -> assets/terrain/height_core.bin (+ height_core.json)
  - Shared 1024x1024 world albedo / normal / ORM baked textures (zero seams across all 49 chunks!)
  - 512x512 lake_depth.png covering full [-1050, 1050] playable basin
  - 7x7 = 49 terrain chunk GLBs in assets/terrain/chunks/chunk_r_c.glb (300x300 m each)
  - Seamless outer mountain rim terrain_far.glb (+/- 2,200 m) snapping exact edges to +/- 1,050 m!
"""
import os, sys, json, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def as W
import glb as G

ROOT = W.ROOT
OUT = os.path.join(ROOT, "assets/terrain")
CHUNKS_DIR = os.path.join(OUT, "chunks")
SRC = os.path.join(ROOT, "assets/textures/src")
SHOTS = os.path.join(ROOT, "preview/shots")
os.makedirs(CHUNKS_DIR, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

NX = NZ = 513                       # ~4.10 m texel over 2,100 m
BAKE = 1024                         # crisp shared world megatexture (fast & tiny in git)
CHUNK_N = W.CHUNK_N                 # 7x7 = 49
CHUNK_SIZE = W.CHUNK_SIZE           # 300.0 m
CHUNK_SEG = 24                      # 25x25 verts = 1,152 tris/chunk (~56k tris total!)


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_tile(name, size=256):
    p = os.path.join(SRC, name, "albedo.jpg")
    if os.path.exists(p):
        return np.asarray(Image.open(p).convert("RGB").resize((size, size), Image.BOX), dtype=np.float32) / 255.0
    return np.full((size, size, 3), 0.45, dtype=np.float32)


def sample_tile(tex, u, v):
    S = tex.shape[0]
    iu = np.floor(u * S).astype(np.int32) % S
    iv = np.floor(v * S).astype(np.int32) % S
    return tex[iv, iu]


def bake_world_textures(H):
    """Bake shared 1024^2 albedo, normal, ORM and 512^2 lake_depth across [-1050, +1050]."""
    t0 = time.time()
    x0, x1 = W.CORE_X
    z0, z1 = W.CORE_Z
    span = x1 - x0  # 2100.0

    # Lake depth map (512^2) — crisp shoreline foam & underwater tint across entire 2.1 km!
    d512 = zoom(H, (512.0 / H.shape[0], 512.0 / H.shape[1]), order=1).astype(np.float32)
    depth = np.clip((W.WATER_Y - d512) / 10.0, 0.0, 1.0)
    Image.fromarray((depth * 255.0).astype(np.uint8), mode="L").save(os.path.join(OUT, "lake_depth.png"))

    # Upsample heightfield to BAKE^2 for shading & normal
    Hf = zoom(H, (BAKE / H.shape[0], BAKE / H.shape[1]), order=1).astype(np.float32)
    px = span / BAKE
    gz, gx = np.gradient(Hf, px, px)
    slope = np.sqrt(gx * gx + gz * gz)

    # Multi-scale cheap horizon AO (blurred Laplacian-style cavity darkening)
    smooth_lo = gaussian_filter(Hf, 14.0)
    smooth_hi = gaussian_filter(Hf, 4.0)
    cav = np.clip(1.0 + (Hf - smooth_lo) * 0.018 + (Hf - smooth_hi) * 0.045, 0.34, 1.05)

    # World coordinates for tiling PBR detail textures
    xs = np.linspace(x0, x1, BAKE, dtype=np.float32)
    zs = np.linspace(z0, z1, BAKE, dtype=np.float32)
    X, Z = np.meshgrid(xs, zs)

    t_rock = load_tile("rock_cliff") * np.array([0.56, 0.64, 0.70], dtype=np.float32)
    t_moss = load_tile("mossy_ground") * np.array([0.46, 0.62, 0.44], dtype=np.float32)
    t_sand = load_tile("sand") * np.array([0.56, 0.60, 0.56], dtype=np.float32)
    t_gravel = load_tile("gravel") * np.array([0.48, 0.56, 0.58], dtype=np.float32)

    u = X / 42.0
    v = Z / 42.0
    c_rock = sample_tile(t_rock, u, v)
    c_moss = sample_tile(t_moss, u * 1.15, v * 1.15)
    c_sand = sample_tile(t_sand, u * 1.3, v * 1.3)
    c_grav = sample_tile(t_gravel, u * 1.5, v * 1.5)

    # Stratified rock bands on cliffs
    strata = 0.80 + 0.24 * np.sin(Hf * 0.42 + 0.9 * np.sin(X * 0.015 + Z * 0.017))
    c_rock = np.clip(c_rock * strata[..., None], 0.0, 1.0)

    # Layer blend weights
    w_water = sm(0.6, -2.8, Hf)                   # submerged silt/sand
    w_damp = sm(-0.6, 0.25, Hf) * (1.0 - sm(0.65, 2.2, Hf))  # wet algae waterline!
    w_cliff = sm(0.32, 0.85, slope)
    w_grass = sm(0.5, 4.5, Hf) * (1.0 - sm(0.28, 0.72, slope)) * (1.0 - sm(45.0, 90.0, Hf))

    rgb = c_grav * 0.85
    rgb = rgb * (1.0 - w_grass[..., None]) + c_moss * w_grass[..., None]
    rgb = rgb * (1.0 - w_cliff[..., None]) + c_rock * w_cliff[..., None]
    rgb = rgb * (1.0 - w_damp[..., None] * 0.65) + (c_moss * 0.48) * (w_damp[..., None] * 0.65)
    rgb = rgb * (1.0 - w_water[..., None]) + (c_sand * np.array([0.36, 0.50, 0.54], dtype=np.float32)) * w_water[..., None]
    # macro tonal variation breaks up repetition at 2 km altitude
    macro = 0.88 + 0.24 * (np.sin(X * 0.0085 + Z * 0.006) * 0.5 + np.cos(X * 0.005 - Z * 0.011) * 0.5)
    rgb = np.clip(rgb * cav[..., None] * macro[..., None], 0.0, 1.0)
    Image.fromarray((rgb * 255.0).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_albedo.jpg"), quality=88)

    # Normal map (glTF tangent space: R=nx, G=-nz, B=ny)
    nx_ = -gx * 1.15
    nz_ = -gz * 1.15
    ny_ = np.ones_like(nx_)
    inv = 1.0 / np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_ + 1e-6)
    nrgb = np.stack([nx_ * inv * 0.5 + 0.5, -nz_ * inv * 0.5 + 0.5, ny_ * inv * 0.5 + 0.5], axis=-1)
    Image.fromarray((np.clip(nrgb, 0.0, 1.0) * 255.0).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_normal.jpg"), quality=86)

    # ORM: R=AO, G=Roughness (glossy damp waterline ~0.34, dry matte stone ~0.90), B=Metal(0)
    ao = np.clip(cav, 0.28, 1.0)
    rough = np.clip(0.92 - 0.14 * w_cliff - 0.56 * w_damp - 0.35 * w_water, 0.28, 0.96)
    orm = np.stack([ao, rough, np.zeros_like(ao)], axis=-1)
    Image.fromarray((orm * 255.0).astype(np.uint8)).save(os.path.join(OUT, "terrain_core_orm.jpg"), quality=82)

    # Save top-down albedo preview for quick visual verification
    Image.fromarray((rgb * 255.0).astype(np.uint8)).resize((512, 512), Image.BOX).save(
        os.path.join(SHOTS, "terrain_core_albedo_preview.jpg"), quality=86
    )
    print(f"  baked 2.1km textures + lake_depth in {time.time()-t0:.1f}s", flush=True)


def make_grid_mesh(name, xs, zs, H, mat_idx=0, uv_bounds=None):
    """Build a triangulated terrain grid mesh with exact normals & world UVs."""
    nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs)
    P = np.stack([X, H, Z], axis=-1).reshape(-1, 3).astype(np.float32)

    # World-space UVs so all 49 chunks share the single baked texture seamlessly!
    bx0, bx1, bz0, bz1 = uv_bounds if uv_bounds else (W.CORE_X[0], W.CORE_X[1], W.CORE_Z[0], W.CORE_Z[1])
    U = np.clip((X - bx0) / (bx1 - bx0), 0.0, 1.0)
    V = np.clip((Z - bz0) / (bz1 - bz0), 0.0, 1.0)
    UV = np.stack([U, V], axis=-1).reshape(-1, 2).astype(np.float32)

    dx = (xs[-1] - xs[0]) / max(1, nx - 1)
    dz = (zs[-1] - zs[0]) / max(1, nz - 1)
    gz, gx = np.gradient(H, dz, dx)
    nrm = np.stack([-gx, np.ones_like(gx), -gz], axis=-1)
    nrm = (nrm / (np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-6)).reshape(-1, 3).astype(np.float32)

    # Triangle indices (CCW upward)
    ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1))
    a = (jj * nx + ii).ravel()
    b = (jj * nx + ii + 1).ravel()
    c = ((jj + 1) * nx + ii).ravel()
    d = ((jj + 1) * nx + ii + 1).ravel()
    idx = np.concatenate([
        np.stack([a, c, b], axis=-1),
        np.stack([b, c, d], axis=-1),
    ], axis=0).astype(np.uint32)

    m = G.Mesh(name)
    col = np.ones((len(P), 3), dtype=np.float32)
    m.pos.append(P)
    m.nrm.append(nrm)
    m.uv.append(UV)
    m.col.append(col)
    m.idx.append(idx)
    m.mat.append(int(mat_idx))
    m._count = len(P)
    return m


def _mat(name, alb, nrm, orm):
    return {
        "name": name,
        "baseColor": [1.0, 1.0, 1.0, 1.0],
        "metallic": 0.0,
        "roughness": 1.0,
        "albedo": alb,
        "normal": nrm,
        "orm": orm,
        "occlusion": orm,
        "doubleSided": False,
    }


def build_chunks_and_far(H_full):
    """Export 7x7 = 49 chunk GLBs (sharing exact vertices at edges) + seamless outer ring."""
    t0 = time.time()
    # Wipe stale chunk files
    for f in os.listdir(CHUNKS_DIR):
        if f.endswith(".glb"):
            os.remove(os.path.join(CHUNKS_DIR, f))

    core_mat = [_mat("terrain_core", "../terrain_core_albedo.jpg", "../terrain_core_normal.jpg", "../terrain_core_orm.jpg")]
    far_mat = [_mat("terrain_far", "terrain_far_albedo.jpg", "terrain_far_normal.jpg", "terrain_far_orm.jpg")]

    manifest = []
    # Exact subsampling stride from 513x513 grid for 49 seamless chunks -> CHUNK_SEG = 24?
    # Wait: 512 / 7 isn't integer; sample directly from W.height on exact shared grid boundaries!
    # That guarantees ZERO cracks between adjacent chunks!
    step = CHUNK_SIZE / CHUNK_SEG
    for r in range(CHUNK_N):
        cz0 = W.CORE_Z[0] + r * CHUNK_SIZE
        cz1 = cz0 + CHUNK_SIZE
        zs = np.linspace(cz0, cz1, CHUNK_SEG + 1)
        for c in range(CHUNK_N):
            cx0 = W.CORE_X[0] + c * CHUNK_SIZE
            cx1 = cx0 + CHUNK_SIZE
            xs = np.linspace(cx0, cx1, CHUNK_SEG + 1)
            Xg, Zg = np.meshgrid(xs, zs)
            Hg = W.height(Xg, Zg).astype(np.float32)
            name = f"chunk_{r}_{c}"
            m = make_grid_mesh(name, xs, zs, Hg, mat_idx=0)
            out_path = os.path.join(CHUNKS_DIR, name + ".glb")
            G.save_glb(out_path, m, core_mat)
            manifest.append({
                "id": name,
                "r": r, "c": c,
                "cx": round((cx0 + cx1) * 0.5, 1),
                "cz": round((cz0 + cz1) * 0.5, 1),
                "x0": cx0, "x1": cx1, "z0": cz0, "z1": cz1,
                "hmin": round(float(Hg.min()), 2),
                "hmax": round(float(Hg.max()), 2),
                "file": f"/assets/terrain/chunks/{name}.glb",
            })
    with open(os.path.join(OUT, "chunks.json"), "w") as f:
        json.dump({"n": CHUNK_N, "size": CHUNK_SIZE, "chunks": manifest}, f, separators=(",", ":"))
    print(f"  built {len(manifest)} terrain chunks in {time.time()-t0:.1f}s", flush=True)

    # Also write one combined low-res terrain_core.glb (103x103) for Godot/legacy compatibility
    xs_c = np.linspace(W.CORE_X[0], W.CORE_X[1], 103)
    zs_c = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 103)
    Xc, Zc = np.meshgrid(xs_c, zs_c)
    Hc = W.height(Xc, Zc).astype(np.float32)
    m_core = make_grid_mesh("terrain_core", xs_c, zs_c, Hc, 0)
    G.save_glb(os.path.join(OUT, "terrain_core.glb"), m_core, [
        _mat("terrain_core", "terrain_core_albedo.jpg", "terrain_core_normal.jpg", "terrain_core_orm.jpg")
    ])

    # Seamless outer mountain ring (4 rings around [-1050, +1050] -> [-2200, +2200])
    t1 = time.time()
    Nf = 89
    xs_f = np.linspace(-W.FAR, W.FAR, Nf)
    zs_f = np.linspace(-W.FAR, W.FAR, Nf)
    # Snap inner vertices near +/- 1050 directly onto +/- 1050 to seal seam slits!
    ix = np.argmin(np.abs(xs_f - W.CORE_X[0])); xs_f[ix] = W.CORE_X[0]
    ix2 = np.argmin(np.abs(xs_f - W.CORE_X[1])); xs_f[ix2] = W.CORE_X[1]
    iz = np.argmin(np.abs(zs_f - W.CORE_Z[0])); zs_f[iz] = W.CORE_Z[0]
    iz2 = np.argmin(np.abs(zs_f - W.CORE_Z[1])); zs_f[iz2] = W.CORE_Z[1]
    Xf, Zf = np.meshgrid(xs_f, zs_f)
    Hf = W.height(Xf, Zf).astype(np.float32)
    # Sink ONLY strictly interior cells slightly below core (-4.5 m) so core always wins cleanly with zero z-fight or gaps!
    strict_in = (np.abs(Xf) < W.CORE_X[1] - 4.0) & (np.abs(Zf) < W.CORE_Z[1] - 4.0)
    Hf_skirt = np.where(strict_in, Hf - 6.0, Hf)

    # Bake simple 512^2 far albedo/normal/orm
    xs_b = np.linspace(-W.FAR, W.FAR, 512, dtype=np.float32)
    zs_b = np.linspace(-W.FAR, W.FAR, 512, dtype=np.float32)
    Xb, Zb = np.meshgrid(xs_b, zs_b)
    Hb = W.height(Xb, Zb, False).astype(np.float32)
    gz, gx = np.gradient(Hb, (2 * W.FAR) / 512.0, (2 * W.FAR) / 512.0)
    sl = np.sqrt(gx * gx + gz * gz)
    w_r = sm(0.28, 0.78, sl)
    w_g = sm(2.0, 22.0, Hb) * (1.0 - sm(0.32, 0.75, sl)) * (1.0 - sm(85.0, 145.0, Hb))
    col = np.full((512, 512, 3), [0.22, 0.28, 0.34], dtype=np.float32)
    col = col * (1.0 - w_g[..., None]) + np.array([0.20, 0.29, 0.25], dtype=np.float32) * w_g[..., None]
    col = col * (1.0 - w_r[..., None]) + np.array([0.28, 0.33, 0.38], dtype=np.float32) * w_r[..., None]
    strata = 0.86 + 0.18 * np.sin(Hb * 0.12)
    col = np.clip(col * strata[..., None], 0.0, 1.0)
    Image.fromarray((col * 255.0).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_albedo.jpg"), quality=84)
    nx_, nz_, ny_ = -gx * 0.8, -gz * 0.8, np.ones_like(gx)
    inv = 1.0 / np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_ + 1e-6)
    Image.fromarray((np.clip(np.stack([nx_ * inv * 0.5 + 0.5, -nz_ * inv * 0.5 + 0.5, ny_ * inv * 0.5 + 0.5], -1), 0, 1) * 255).astype(np.uint8)).save(
        os.path.join(OUT, "terrain_far_normal.jpg"), quality=82
    )
    orm_f = np.stack([np.full_like(Hb, 0.88), np.full_like(Hb, 0.94), np.zeros_like(Hb)], axis=-1)
    Image.fromarray((orm_f * 255.0).astype(np.uint8)).save(os.path.join(OUT, "terrain_far_orm.jpg"), quality=80)

    m_far = make_grid_mesh("terrain_far", xs_f, zs_f, Hf_skirt, 0, (-W.FAR, W.FAR, -W.FAR, W.FAR))
    G.save_glb(os.path.join(OUT, "terrain_far.glb"), m_far, far_mat)
    print(f"  built seamless terrain_far.glb (+/-{W.FAR:.0f} m) in {time.time()-t1:.1f}s", flush=True)


def main():
    t0 = time.time()
    print("=== Building 2,100 x 2,100 m Jalmandal chunked terrain ===", flush=True)
    xs = np.linspace(W.CORE_X[0], W.CORE_X[1], NX)
    zs = np.linspace(W.CORE_Z[0], W.CORE_Z[1], NZ)
    X, Z = np.meshgrid(xs, zs)
    H = W.height(X, Z).astype(np.float32)

    H.tofile(os.path.join(OUT, "height_core.bin"))
    meta = {
        "nx": NX, "nz": NZ,
        "x0": W.CORE_X[0], "x1": W.CORE_X[1],
        "z0": W.CORE_Z[0], "z1": W.CORE_Z[1],
        "min": float(H.min()), "max": float(H.max()),
    }
    with open(os.path.join(OUT, "height_core.json"), "w") as f:
        json.dump(meta, f)
    print(f"  height_core.bin {NX}x{NZ}  range=[{meta['min']:.2f}, {meta['max']:.2f}] m", flush=True)

    bake_world_textures(H)
    build_chunks_and_far(H)
    print(f"=== Terrain complete in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()
