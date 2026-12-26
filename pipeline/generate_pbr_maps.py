#!/usr/bin/env python3
"""CHHAYA — Pure-Python 5-Map PBR + Packed ORM + Emissive Texture Generator.

Generates physically consistent seamless/atlas PBR textures for CHHAYA characters,
kingdom guardians, and environments strictly honoring the glTF/Blender/Three.js
color-space contract:
  - Base Color (albedo): sRGB
  - Normal (tangent-space OpenGL +Y): Non-Color / Linear
  - Height (displacement): Non-Color / Linear
  - Roughness: Non-Color / Linear
  - AO (ambient occlusion): Non-Color / Linear
  - Metallic: Non-Color / Linear
  - ORM packed (R=AO, G=Roughness, B=Metallic): Non-Color / Linear
  - Emissive (fissures/runes): sRGB (where applicable)

Modes:
  1) --from-glb <file.glb>  : Extracts embedded BaseColor texture atlas and derives
                              Normal, Height, Roughness, AO, Metallic, ORM (+ Emissive)
  2) --from-img <file.png>  : Derives full PBR set from any albedo photo/atlas
  3) --presets              : Builds tileable 1024x1024 PBR material libraries for
                              all 5 CHHAYA kingdoms (Dharagarh, Jalmandal, Agnikund,
                              Vayushikhar, Akashlok) + Hero Bronzes/Skin/Cloth.
"""
import argparse
import io
import json
import os
import struct
import cv2
import numpy as np
from PIL import Image


def _to_u8(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr * 255.0, 0, 255).astype(np.uint8)


def _save_png(arr: np.ndarray, path: str, mode: str | None = None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if mode == "L" or arr.ndim == 2:
        Image.fromarray(arr.astype(np.uint8), mode="L").save(path, compress_level=6)
    else:
        Image.fromarray(arr.astype(np.uint8), mode="RGB").save(path, compress_level=6)


def derive_pbr_from_albedo(
    rgb_u8: np.ndarray,
    normal_strength: float = 2.8,
    rough_base: float = 0.62,
    rough_contrast: float = 0.35,
    metallic_mode: str = "auto",
    emissive_mode: str = "none",
    tile_wrap: bool = False,
) -> dict[str, np.ndarray]:
    rgb = rgb_u8.astype(np.float32) / 255.0
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

    # Height: combine local luminance relief + fine surface micro-detail
    if tile_wrap:
        from scipy.ndimage import gaussian_filter
        blur_low = gaussian_filter(lum, sigma=7.0, mode="wrap")
        blur_mid = gaussian_filter(lum, sigma=1.8, mode="wrap")
    else:
        blur_low = cv2.GaussianBlur(lum, (0, 0), sigmaX=7.0, borderType=cv2.BORDER_REFLECT_101)
        blur_mid = cv2.GaussianBlur(lum, (0, 0), sigmaX=1.8, borderType=cv2.BORDER_REFLECT_101)
    height = 0.50 + 0.65 * (blur_mid - blur_low) + 0.45 * (lum - blur_mid)
    height = np.clip((height - height.min()) / max(height.max() - height.min(), 1e-5), 0.0, 1.0)

    # Tangent-space OpenGL Normal map (+X right, +Y up, +Z out)
    if tile_wrap:
        dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * normal_strength
        dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * normal_strength
    else:
        dx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) * 0.25 * normal_strength
        dy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) * 0.25 * normal_strength
    nx = -dx
    ny = dy  # OpenGL +Y up
    nz = np.ones_like(height)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    normal_rgb = np.stack([(nx / nlen) * 0.5 + 0.5, (ny / nlen) * 0.5 + 0.5, (nz / nlen) * 0.5 + 0.5], axis=-1)

    # AO: multi-scale local cavity occlusion
    cav1 = np.clip(1.0 - np.maximum(0.0, blur_mid - lum) * 3.2, 0.25, 1.0)
    cav2 = np.clip(1.0 - np.maximum(0.0, blur_low - blur_mid) * 2.4, 0.35, 1.0)
    ao = np.clip(cav1 * 0.55 + cav2 * 0.45, 0.2, 1.0)

    # Roughness: darker crevices rougher; bright/warm highlights slightly glossier
    hsv_u8 = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2HSV)
    hue = hsv_u8[..., 0].astype(np.float32)  # OpenCV Hue is 0..179 directly
    sat = hsv_u8[..., 1].astype(np.float32) / 255.0
    val = hsv_u8[..., 2].astype(np.float32) / 255.0
    rough = rough_base + (0.5 - val) * rough_contrast + (1.0 - ao) * 0.25
    rough = np.clip(rough, 0.08, 0.96)

    # Metallic heuristic (metals: gold/bronze/copper/silver have specific hue/sat or bright low-sat)
    if metallic_mode == "gold_bronze":
        warm_metal = ((hue >= 10) & (hue <= 36) & (sat > 0.25) & (val > 0.22)).astype(np.float32)
        metallic = cv2.GaussianBlur(warm_metal, (3, 3), 0.8) * 0.92
    elif metallic_mode == "silver_steel":
        cool_metal = ((sat < 0.22) & (val > 0.45)).astype(np.float32)
        metallic = cv2.GaussianBlur(cool_metal, (3, 3), 0.8) * 0.88
    elif metallic_mode == "stone":
        metallic = np.zeros_like(lum)
    elif metallic_mode == "wet_stone":
        metallic = np.zeros_like(lum)
        rough = np.clip(rough * 0.42, 0.08, 0.45)
    else:
        warm = ((hue >= 12) & (hue <= 35) & (sat > 0.30) & (val > 0.32)).astype(np.float32)
        metallic = cv2.GaussianBlur(warm, (3, 3), 0.8) * 0.78

    # Reduce roughness where metallic is high
    rough = np.clip(rough * (1.0 - 0.55 * metallic), 0.08, 0.96)

    # Optional Emissive fissure/rune mask
    emissive = np.zeros_like(rgb)
    if emissive_mode == "magma":
        hot = (((hue <= 32) | (hue >= 164)) & (sat > 0.45) & (val > 0.34)).astype(np.float32)
        glow = cv2.GaussianBlur(hot, (5, 5), 1.4)
        emissive = np.clip(rgb * glow[..., None] * 2.4, 0.0, 1.0)
    elif emissive_mode == "cyan_rune":
        cy = ((hue >= 80) & (hue <= 116) & (sat > 0.38) & (val > 0.38)).astype(np.float32)
        glow = cv2.GaussianBlur(cy, (5, 5), 1.2)
        emissive = np.clip(rgb * glow[..., None] * 2.2, 0.0, 1.0)
    elif emissive_mode == "amber_rune":
        am = ((hue >= 14) & (hue <= 34) & (sat > 0.66) & (val > 0.78)).astype(np.float32)
        glow = cv2.GaussianBlur(am, (5, 5), 1.2)
        emissive = np.clip(rgb * glow[..., None] * 2.2, 0.0, 1.0)

    # Packed ORM (R=AO, G=Roughness, B=Metallic) — standard glTF / UE5 / Godot channel packing
    orm = np.stack([ao, rough, metallic], axis=-1)

    return {
        "albedo": rgb_u8,
        "normal": _to_u8(normal_rgb),
        "height": _to_u8(height),
        "roughness": _to_u8(rough),
        "ao": _to_u8(ao),
        "metallic": _to_u8(metallic),
        "orm": _to_u8(orm),
        "emissive": _to_u8(emissive),
    }


def _fbm(size: int, octaves: int = 5, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        freq = 4 * (2 ** o)
        grid = rng.random((freq, freq), dtype=np.float32)
        layer = cv2.resize(grid, (size, size), interpolation=cv2.INTER_CUBIC)
        acc += layer * amp
        total += amp
        amp *= 0.52
    acc /= max(total, 1e-6)
    return (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)


def _voronoi_cracks(size: int, num_pts: int = 38, seed: int = 7, warp_amp: float = 0.055, width: float = 0.022) -> np.ndarray:
    rng = np.random.default_rng(seed)
    pts = rng.random((num_pts, 2), dtype=np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    # Domain warp with seamless multi-octave FBM so fissures look organic, never polygonal!
    wx = (_fbm(size, 4, seed=seed + 101) - 0.5) * warp_amp * 2.0
    wy = (_fbm(size, 4, seed=seed + 211) - 0.5) * warp_amp * 2.0
    ux = (xx + wx) % 1.0
    uy = (yy + wy) % 1.0
    d1 = np.full((size, size), 1e9, dtype=np.float32)
    d2 = np.full((size, size), 1e9, dtype=np.float32)
    for px, py in pts:
        dx = np.abs(ux - px)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(uy - py)
        dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        swap = dist < d1
        d2 = np.where(swap, d1, np.minimum(d2, dist))
        d1 = np.where(swap, dist, d1)
    edge = d2 - d1
    return np.clip(1.0 - edge / width, 0.0, 1.0)


def build_kingdom_presets(out_root: str, size: int = 1024):
    presets = [
        ("agnikund_basalt_magma", "magma", "stone", 4.2, 0.86, 0.28),
        ("dharagarh_sandstone_moss", "amber_rune", "stone", 3.6, 0.88, 0.30),
        ("jalmandal_wet_slate_cyan", "cyan_rune", "wet_stone", 3.2, 0.28, 0.24),
        ("vayushikhar_moonstone_silver", "none", "silver_steel", 2.8, 0.44, 0.24),
        ("akashlok_obsidian_gold", "amber_rune", "gold_bronze", 3.0, 0.32, 0.28),
        ("temple_aged_bronze", "none", "gold_bronze", 3.4, 0.38, 0.32),
    ]
    manifest = {}
    for idx, (slug, em_mode, met_mode, nstr, rbase, rcon) in enumerate(presets):
        rng = np.random.default_rng(700 + idx)
        n1 = _fbm(size, 6, seed=10 + idx * 17)
        n2 = _fbm(size, 5, seed=99 + idx * 23)
        micro = rng.normal(0.0, 0.022, (size, size)).astype(np.float32)
        cracks = _voronoi_cracks(size, num_pts=26 + idx * 4, seed=21 + idx * 13, warp_amp=0.068, width=0.024)
        cracks_fine = _voronoi_cracks(size, num_pts=68 + idx * 6, seed=55 + idx * 19, warp_amp=0.045, width=0.011)
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
        strata = 0.5 + 0.5 * np.sin((yy * 14.0 + n1 * 2.8) * np.pi)

        if slug == "agnikund_basalt_magma":
            rock = 0.06 + 0.08 * n1 + 0.03 * n2 + micro * 1.1
            base = np.stack([rock * 1.05, rock * 0.96, rock * 0.94], axis=-1)
            hot = ((cracks ** 2.6) * (0.45 + 0.55 * n2) + (cracks_fine ** 3.2) * 0.35 * (n1 > 0.45))
            hot = np.clip(hot, 0.0, 1.0)
            base[..., 0] = np.clip(base[..., 0] + hot * 1.25, 0, 1)
            base[..., 1] = np.clip(base[..., 1] + (hot ** 1.45) * 0.62, 0, 1)
            base[..., 2] = np.clip(base[..., 2] + (hot ** 2.6) * 0.14, 0, 1)
        elif slug == "dharagarh_sandstone_moss":
            s_val = 0.52 + 0.14 * n1 + 0.08 * strata + micro * 1.2
            base = np.stack([s_val * 1.08, s_val * 0.78, s_val * 0.49], axis=-1)
            moss = np.clip((n2 - 0.56) * 3.1, 0, 1) * np.clip(cracks * 0.7 + 0.3, 0, 1)
            base = base * (1 - moss[..., None] * 0.62) + np.array([0.16, 0.25, 0.11]) * (moss[..., None] * 0.62)
            carve = (cracks ** 1.9) * 0.42 + (cracks_fine ** 2.2) * 0.18
            base *= (1.0 - np.clip(carve, 0, 0.65)[..., None])
            # Inlaid ancient amber rune glow along deep fissure pockets
            rune = ((cracks > 0.66) & (n1 > 0.48)).astype(np.float32) * (cracks ** 1.4)
            base[..., 0] = np.clip(base[..., 0] + rune * 0.85, 0, 1)
            base[..., 1] = np.clip(base[..., 1] + rune * 0.52, 0, 1)
            base[..., 2] = np.clip(base[..., 2] + rune * 0.05, 0, 1)
        elif slug == "jalmandal_wet_slate_cyan":
            sl = 0.06 + 0.08 * n1 + 0.04 * strata + micro * 0.8
            base = np.stack([sl * 0.75, sl * 1.55, sl * 1.95], axis=-1)
            algae = np.clip((n2 - 0.62) * 2.5, 0, 1)
            base = base * (1 - algae[..., None] * 0.45) + np.array([0.04, 0.20, 0.17]) * (algae[..., None] * 0.45)
            vein = ((cracks ** 2.4) * (0.4 + 0.6 * (n2 > 0.36))).astype(np.float32)
            base[..., 0] = np.clip(base[..., 0] + vein * 0.04, 0, 1)
            base[..., 1] = np.clip(base[..., 1] + vein * 0.82, 0, 1)
            base[..., 2] = np.clip(base[..., 2] + vein * 0.92, 0, 1)
        elif slug == "vayushikhar_moonstone_silver":
            m = 0.73 + 0.13 * n1 + 0.05 * strata + micro * 0.6
            base = np.stack([m * 0.96, m * 0.99, m * 1.05], axis=-1)
            vein = (cracks ** 2.8) * 0.28 + (cracks_fine ** 2.5) * 0.16
            base = base * (1.0 - vein[..., None]) + np.array([0.52, 0.62, 0.74]) * vein[..., None]
        elif slug == "akashlok_obsidian_gold":
            ob = 0.05 + 0.04 * n1 + 0.02 * n2 + micro * 0.5
            base = np.stack([ob * 1.15, ob * 0.85, ob * 1.75], axis=-1)
            inlay = np.clip((cracks ** 3.0) * 1.6 * (n2 > 0.34), 0.0, 1.0)
            base = base * (1 - inlay[..., None]) + np.array([0.96, 0.76, 0.24]) * inlay[..., None]
        else:  # temple_aged_bronze (hammered dimples + fine brushing + verdigris patina)
            dimples = _voronoi_cracks(size, num_pts=140, seed=303, warp_amp=0.015, width=0.055)
            brush = np.mean(rng.normal(0, 0.025, (size, size // 8)).astype(np.float32), axis=1, keepdims=True)
            b_tex = cv2.resize(np.repeat(brush, 16, axis=1), (size, size))
            b_val = 0.44 + 0.18 * n1 - 0.08 * dimples + b_tex + micro * 0.7
            base = np.stack([b_val * 1.12, b_val * 0.80, b_val * 0.44], axis=-1)
            patina = np.clip((n2 - 0.64) * 3.2, 0, 1) * (0.4 + 0.6 * dimples)
            base = base * (1 - patina[..., None] * 0.58) + np.array([0.14, 0.36, 0.31]) * (patina[..., None] * 0.58)

        rgb_u8 = _to_u8(base)
        maps = derive_pbr_from_albedo(
            rgb_u8,
            normal_strength=nstr,
            rough_base=rbase,
            rough_contrast=rcon,
            metallic_mode=met_mode,
            emissive_mode=em_mode,
            tile_wrap=True,
        )
        mdir = os.path.join(out_root, slug)
        files = {}
        for mname, arr in maps.items():
            out_p = os.path.join(mdir, f"{slug}_{mname}.png")
            _save_png(arr, out_p, mode="L" if arr.ndim == 2 else "RGB")
            files[mname] = os.path.relpath(out_p, out_root)
        manifest[slug] = {
            "resolution": f"{size}x{size}",
            "tileable": True,
            "color_space": {
                "albedo": "sRGB",
                "emissive": "sRGB",
                "normal": "Non-Color (OpenGL +Y)",
                "height": "Non-Color",
                "roughness": "Non-Color",
                "ao": "Non-Color",
                "metallic": "Non-Color",
                "orm": "Non-Color (R=AO, G=Roughness, B=Metallic)",
            },
            "maps": files,
        }
        print(f"[PBR] Generated 8-map tileable preset: {slug} ({size}x{size})")

    with open(os.path.join(out_root, "pbr_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)


def extract_albedo_from_glb(glb_path: str) -> np.ndarray | None:
    with open(glb_path, "rb") as f:
        magic, _, _ = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            return None
        json_len, _ = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(json_len).decode())
        bin_hdr = f.read(8)
        if len(bin_hdr) < 8:
            return None
        bin_len, _ = struct.unpack("<II", bin_hdr)
        bin_data = f.read(bin_len)
    imgs = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    if not imgs:
        return None
    # Prefer baseColorTexture of first material
    idx = 0
    for mat in gltf.get("materials", []):
        bct = mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if bct and "index" in bct:
            tex = gltf["textures"][bct["index"]]
            if "source" in tex:
                idx = tex["source"]
                break
    img_info = imgs[idx]
    if "bufferView" not in img_info:
        return None
    bv = bvs[img_info["bufferView"]]
    off = bv.get("byteOffset", 0)
    raw = bin_data[off : off + bv["byteLength"]]
    pil = Image.open(io.BytesIO(raw)).convert("RGB")
    return np.array(pil)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--presets", action="store_true", help="Generate all 6 seamless CHHAYA kingdom PBR sets")
    p.add_argument("--from-glb", help="Extract baseColor atlas from GLB and build PBR maps")
    p.add_argument("--from-img", help="Derive PBR maps from an image")
    p.add_argument("--slug", default="asset")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--metallic-mode", default="auto", choices=["auto", "stone", "wet_stone", "gold_bronze", "silver_steel"])
    p.add_argument("--emissive-mode", default="none", choices=["none", "magma", "cyan_rune", "amber_rune"])
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    if args.presets:
        build_kingdom_presets(args.out_dir, size=args.size)
        return
    if args.from_glb:
        rgb = extract_albedo_from_glb(args.from_glb)
        if rgb is None:
            raise RuntimeError(f"No embedded baseColor texture in {args.from_glb}")
    elif args.from_img:
        rgb = np.array(Image.open(args.from_img).convert("RGB"))
    else:
        raise SystemExit("Pass --presets, --from-glb, or --from-img")

    maps = derive_pbr_from_albedo(
        rgb,
        metallic_mode=args.metallic_mode,
        emissive_mode=args.emissive_mode,
        tile_wrap=False,
    )
    mdir = os.path.join(args.out_dir, args.slug)
    for k, arr in maps.items():
        _save_png(arr, os.path.join(mdir, f"{args.slug}_{k}.png"), mode="L" if arr.ndim == 2 else "RGB")
    print(f"[PBR] Built {args.slug} PBR set ({rgb.shape[1]}x{rgb.shape[0]}) -> {mdir}")


if __name__ == "__main__":
    main()
