#!/usr/bin/env python3
"""Generate a seamless 1024x1024 'desert hardpan + fine gravel' detail texture triple
(albedo / normal / height) used by the terrain shader at multiple world-space scales.

Why: the large terrain megatexture can only carry ~10 cm/px, so all sub-decimetre
information (sand grains, fine gravel, hairline mud cracks, pebble colour) has to come
from a tiling detail layer. The old detail map was near-flat (std 0.013) which is why
the ground read as smooth plastic.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

OUT = "/storage/emulated/0/DHARAGARH/assets/textures/ground"
os.makedirs(OUT, exist_ok=True)
S = 1024
rng = np.random.default_rng(20261227)


def fft_noise(sigma_px, seed):
    r = np.random.default_rng(seed)
    w = r.standard_normal((S, S))
    f = np.fft.fft2(w)
    ky = np.fft.fftfreq(S)[:, None]
    kx = np.fft.fftfreq(S)[None, :]
    k2 = kx * kx + ky * ky
    filt = np.exp(-2.0 * (np.pi ** 2) * (sigma_px ** 2) * k2)
    out = np.real(np.fft.ifft2(f * filt))
    out -= out.mean()
    out /= (out.std() + 1e-9)
    return out


def wrap_patch(cx, cy, rx, ry, pad=3):
    """Return (ys, xs, dx, dy) indices with wrap-around for an ellipse centered at cx, cy."""
    x0, x1 = int(np.floor(cx - rx - pad)), int(np.ceil(cx + rx + pad))
    y0, y1 = int(np.floor(cy - ry - pad)), int(np.ceil(cy + ry + pad))
    xs = np.arange(x0, x1 + 1)
    ys = np.arange(y0, y1 + 1)
    dx = (xs[None, :] - cx) / max(rx, 0.5)
    dy = (ys[:, None] - cy) / max(ry, 0.5)
    return ys % S, xs % S, dx, dy


def draw_pebble(alb, hgt, cx, cy, rx, ry, ang, col, hard=1.0):
    ys, xs, dx, dy = wrap_patch(cx, cy, rx, ry)
    ca, sa = np.cos(ang), np.sin(ang)
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    rr = np.sqrt(u * u + v * v)
    # slightly irregular pebble outline
    th = np.arctan2(v, u)
    edge = 1.0 + 0.10 * np.sin(th * 3.0 + cx * 0.7) + 0.06 * np.sin(th * 5.0 + cy * 0.9)
    m = np.clip((edge - rr) * (0.55 * min(rx, ry)) * hard, 0.0, 1.0)
    if m.max() <= 0:
        return
    # dome height + directional shading (sun from upper-left)
    dome = np.sqrt(np.clip(1.0 - (rr / edge) ** 2, 0.0, 1.0))
    lit = np.clip(0.80 + 0.38 * (u * 0.6 + v * 0.6) * 0.6, 0.55, 1.25)
    shade = (1.0 - m) * 0.0
    # contact shadow crescent on lower-right, wrapping
    ys2, xs2, dx2, dy2 = wrap_patch(cx + rx * 0.28, cy + ry * 0.30, rx * 0.85, ry * 0.85)
    dxs = dx2 * rx * 1.0; dys = dy2 * ry * 1.0
    pr = np.sqrt(dxs * dxs + dys * dys) / (0.5 * (rx + ry))
    shadow = np.clip(1.0 - pr, 0, 1) ** 1.5 * 0.42
    patch = alb[np.ix_(ys2, xs2)]
    patch *= (1.0 - shadow[..., None] * 0.8)
    alb[np.ix_(ys2, xs2)] = patch
    # deposit pebble
    p = alb[np.ix_(ys, xs)]
    target = np.array(col, dtype=np.float32)[None, None, :] * lit[..., None]
    a = (m ** 0.65)[..., None]
    alb[np.ix_(ys, xs)] = p * (1 - a) + target * a
    hpatch = hgt[np.ix_(ys, xs)]
    hpatch += m * (0.55 + 0.45 * dome) * (0.35 + 0.25 * min(1.0, rx / 6.0))
    hgt[np.ix_(ys, xs)] = hpatch


def main():
    # ---------------- base hardpan soil
    base = np.zeros((S, S, 3), dtype=np.float32)
    base[:] = np.array([0.615, 0.505, 0.385], dtype=np.float32)
    n_low = fft_noise(90.0, 1)
    n_mid = fft_noise(22.0, 2)
    n_hi = fft_noise(3.5, 3)
    n_micro = fft_noise(1.0, 4)
    lum = 1.0 + 0.075 * n_low + 0.065 * n_mid + 0.050 * n_hi + 0.045 * n_micro
    # colour drift: cooler grey patches and warmer ochre patches
    drift = fft_noise(140.0, 5)
    warm = np.clip(drift, -1.5, 1.5)
    base[..., 0] *= lum * (1.0 + 0.035 * warm)
    base[..., 1] *= lum * (1.0 + 0.010 * warm)
    base[..., 2] *= lum * (1.0 - 0.045 * warm)
    alb = base.copy()
    hgt = 0.10 * n_mid + 0.06 * n_hi + 0.035 * n_micro
    hgt = (hgt - hgt.mean()).astype(np.float32)

    # ---------------- wind ripples (very low, directional)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rip = np.sin((xx * 0.72 + yy * 0.69) * (2 * np.pi / S) * 26.0 + 2.2 * n_low + 1.0 * n_mid)
    alb *= (1.0 + 0.018 * rip)[..., None]
    hgt += 0.035 * rip

    # ---------------- hairline cracks (wrapped random walks)
    crack_img = Image.new("L", (S, S), 0)
    dr = ImageDraw.Draw(crack_img)
    for c in range(26):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        ang = rng.uniform(0, 2 * np.pi)
        pts = [(x, y)]
        n = int(rng.integers(24, 90))
        for _ in range(n):
            ang += rng.normal(0, 0.42)
            step = rng.uniform(5.0, 12.0)
            x += np.cos(ang) * step; y += np.sin(ang) * step
            pts.append((x, y))
            if rng.uniform() < 0.06:   # short spur branch
                bx, by = x, y; ba = ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2)
                spur = [(bx, by)]
                for _k in range(int(rng.integers(4, 12))):
                    ba += rng.normal(0, 0.35)
                    bx += np.cos(ba) * 6.0; by += np.sin(ba) * 6.0
                    spur.append((bx, by))
                for ox in (-S, 0, S):
                    for oy in (-S, 0, S):
                        dr.line([(px + ox, py + oy) for px, py in spur], fill=150, width=1)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                dr.line([(px + ox, py + oy) for px, py in pts], fill=255, width=int(rng.integers(1, 3)))
    cr = np.asarray(crack_img, dtype=np.float32) / 255.0
    cr = np.clip(gaussian_filter(cr, 0.55) * 1.35, 0, 1)
    alb *= (1.0 - 0.40 * cr)[..., None]
    alb *= (1.0 + cr[..., None] * np.array([0.05, 0.01, -0.04], dtype=np.float32))   # crack tint
    hgt -= 0.30 * cr

    # ---------------- fine gravel + pebbles
    # small dense grit (1-4 px)
    from scipy.ndimage import maximum_filter
    grit_mask = fft_noise(1.1, 11) > 0.55
    for _ in range(2600):
        cx, cy = rng.uniform(0, S, 2)
        rx = rng.uniform(0.9, 3.2); ry = rx * rng.uniform(0.65, 1.0)
        ang = rng.uniform(0, np.pi)
        palette = [(0.72, 0.62, 0.49), (0.55, 0.50, 0.44), (0.68, 0.56, 0.40), (0.44, 0.40, 0.36),
                   (0.58, 0.47, 0.34), (0.78, 0.70, 0.58), (0.50, 0.42, 0.33)]
        col = palette[int(rng.integers(0, len(palette)))]
        j = rng.uniform(0.86, 1.12)
        col = tuple(min(1.0, c * j) for c in col)
        draw_pebble(alb, hgt, cx, cy, rx, ry, ang, col, hard=1.0)
    # medium pebbles (4-10 px)
    for _ in range(520):
        cx, cy = rng.uniform(0, S, 2)
        rx = rng.uniform(3.8, 9.5); ry = rx * rng.uniform(0.62, 1.0)
        ang = rng.uniform(0, np.pi)
        palette = [(0.70, 0.62, 0.51), (0.56, 0.52, 0.47), (0.66, 0.52, 0.37), (0.42, 0.39, 0.36),
                   (0.60, 0.46, 0.32), (0.76, 0.68, 0.57), (0.48, 0.38, 0.28), (0.39, 0.35, 0.31)]
        col = palette[int(rng.integers(0, len(palette)))]
        j = rng.uniform(0.85, 1.14)
        col = tuple(min(1.0, c * j) for c in col)
        draw_pebble(alb, hgt, cx, cy, rx, ry, ang, col, hard=1.0)
    # sparse larger stones (10-22 px) with finer surface noise
    stone_mask = np.zeros((S, S), dtype=np.float32)
    for _ in range(46):
        cx, cy = rng.uniform(0, S, 2)
        rx = rng.uniform(10.0, 21.0); ry = rx * rng.uniform(0.6, 0.95)
        ang = rng.uniform(0, np.pi)
        palette = [(0.66, 0.59, 0.50), (0.55, 0.51, 0.47), (0.63, 0.50, 0.37), (0.41, 0.38, 0.35),
                   (0.58, 0.44, 0.31), (0.71, 0.62, 0.50)]
        col = palette[int(rng.integers(0, len(palette)))]
        draw_pebble(alb, hgt, cx, cy, rx, ry, ang, col, hard=0.9)
        ys, xs, dx, dy = wrap_patch(cx, cy, rx, ry)
        stone_mask[np.ix_(ys, xs)] = np.maximum(stone_mask[np.ix_(ys, xs)], (dx * dx + dy * dy < 1.0).astype(np.float32))
    # surface pitting on stones + soil
    pit = fft_noise(1.6, 21)
    alb *= (1.0 + 0.055 * pit * (0.35 + 0.65 * stone_mask))[..., None]
    hgt += 0.05 * pit * stone_mask

    # soft ambient occlusion in the cracks / around stones at low level: low-freq height shadowing not needed,
    # keep contrast healthy but not noisy
    alb = np.clip(alb, 0.02, 0.98)

    # ---------------- outputs
    alb8 = (np.clip(alb, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)
    Image.fromarray(alb8).save(os.path.join(OUT, "grain_albedo.jpg"), quality=93, subsampling=0)

    # height -> normal (periodic central differences)
    h = gaussian_filter(hgt, 0.55, mode="wrap")
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dz = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    strength = 5.2
    nx = -dx * strength; nz = -dz * strength; ny = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.stack([nx / ln, nz / ln, ny / ln], -1)   # glTF-style: tangent X -> R, Z -> G, up -> B
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "grain_normal.jpg"), quality=93, subsampling=0)

    # height map (for pore AO / parallax if needed)
    hn = (hgt - hgt.min()) / (hgt.max() - hgt.min() + 1e-6)
    Image.fromarray((hn * 255).astype(np.uint8)).save(os.path.join(OUT, "grain_height.jpg"), quality=90)

    lum = alb8.astype(np.float32) / 255 @ np.array([0.299, 0.587, 0.114])
    print("grain detail: lum mean %.3f std %.3f p2 %.3f p98 %.3f" % (lum.mean(), lum.std(), np.percentile(lum, 2), np.percentile(lum, 98)))
    # contact sheet preview
    prev = Image.fromarray(alb8).resize((512, 512), Image.LANCZOS)
    prev.save("/storage/emulated/0/DHARAGARH/preview/shots/grain_prev.jpg", quality=90)


if __name__ == "__main__":
    main()
