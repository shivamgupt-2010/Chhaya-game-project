#!/usr/bin/env python3
"""JALMANDAL — The Water Kingdom: world definition (terrain function + landmark layout).

A drowned caldera-city at blue hour: the five-tier Jal Mahal rises from a sacred lake,
ringed by great ghats, the drowned bazaar, an aqueduct with water wheels, the Lotus Sanctum,
a half-sunken shikhara temple and lantern-lit cliff villages on the caldera wall.
Coordinates: x east, z south (+), y up (metres). Water surface at y = 0.
"""
import os, sys
import numpy as np
from scipy.ndimage import gaussian_filter

ROOT = "/storage/emulated/0/JALMANDAL"
CORE_X = (-150.0, 150.0)
CORE_Z = (-160.0, 140.0)
FAR = 1050.0
WATER_Y = 0.0
LAKE_C = (0.0, -45.0)
LAKE_R = 120.0
FAR_WATER = 140.0          # water plane half-size (huge, hides horizon)

# ---------------------------------------------------------------- landmark anchors
PALACE = (0.0, -8.0, 2.4)             # centre x, z, platform top y
PALACE_HALF = (26.0, 28.0)            # plinth half extents (x, z)
GHAT_Z0, GHAT_Z1 = 20.0, 52.0         # ghat steps z range (top -> water)
GHAT_Y0 = 2.4
CAUSEWAY_Z0, CAUSEWAY_Z1 = 52.0, 122.0
CAUSEWAY_Y0, CAUSEWAY_Y1 = 1.1, 8.6
ARRIVAL = (0.0, 128.0, 8.6)           # terrace platform centre (x, z, top y)
SANCTUM = (0.0, -92.0, 1.8)           # lotus sanctum island platform
SANCTUM_R = 19.0
SUNKEN = (-72.0, -106.0, 1.0)         # drowned shikhara temple
SUNKEN_HALF = (21.0, 19.0)
BAZAAR = (-74.0, 24.0, 0.75)          # drowned bazaar quay
BAZAAR_HALF = (26.0, 21.0)
MILL = (88.0, -22.0, 2.3)             # aqueduct / water wheel terrace
MILL_HALF = (25.0, 19.0)
VILLAGE_SE = (92.0, 98.0, 11.6)
VILLAGE_SW = (-90.0, 100.0, 10.4)
SPAWN = (0.0, 132.0)

# waterfalls that feed the lake (x, z, top y) — props are placed here
FALLS = [(-58.0, -142.0, 30.0, 12.0), (70.0, -128.0, 26.0, 10.0)]


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- noise
_NGRID = 256
_rng = np.random.default_rng(1207)
_NOISE = gaussian_filter(_rng.standard_normal((_NGRID, _NGRID)), 1.1, mode="wrap")
_NOISE = (_NOISE - _NOISE.mean()) / _NOISE.std()


def value_noise(x, z, scale, seed=0):
    u = (np.asarray(x) / scale + seed * 0.371) % _NGRID
    v = (np.asarray(z) / scale + seed * 0.613) % _NGRID
    iu = np.floor(u).astype(np.int32); iv = np.floor(v).astype(np.int32)
    fu = u - iu; fv = v - iv
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    iu0 = iu % _NGRID; iu1 = (iu + 1) % _NGRID
    iv0 = iv % _NGRID; iv1 = (iv + 1) % _NGRID
    a = _NOISE[iv0, iu0]; b = _NOISE[iv0, iu1]; c = _NOISE[iv1, iu0]; d = _NOISE[iv1, iu1]
    return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv


def fbm(x, z, scale=100.0, octaves=4, seed=0.0):
    acc = 0.0; amp = 1.0; tot = 0.0
    for o in range(octaves):
        acc = acc + amp * value_noise(x, z, scale / (2 ** o), seed + o * 1.7)
        tot += amp; amp *= 0.5
    return acc / tot


def ridged(x, z, scale=100.0, octaves=3, seed=0.0):
    acc = 0.0; amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = value_noise(x, z, scale / (2 ** o), seed + o * 2.3)
        acc += amp * (1.0 - np.abs(n) * 1.7)
        tot += amp; amp *= 0.5
    return acc / tot


def rect_sdf(x, z, x0, x1, z0, z1):
    cx = (x0 + x1) * 0.5; cz = (z0 + z1) * 0.5
    hx = (x1 - x0) * 0.5; hz = (z1 - z0) * 0.5
    dx = np.abs(x - cx) - hx; dz = np.abs(z - cz) - hz
    out = np.sqrt(np.maximum(dx, 0.0) ** 2 + np.maximum(dz, 0.0) ** 2)
    return out + np.minimum(np.maximum(dx, dz), 0.0)


def rrect(cx, cz, hx, hz, rad, x, z):
    """Rounded-rectangle signed distance."""
    return rect_sdf(x, z, cx - hx + rad, cx + hx - rad, cz - hz + rad, cz + hz - rad) - rad


# ---------------------------------------------------------------- terrain
def caldera_r(x, z, ang_wob=0.05):
    dx = x - LAKE_C[0]; dz = (z - LAKE_C[1]) * 0.94
    a = np.arctan2(dz, dx)
    wob = 1.0 + ang_wob * np.sin(a * 3.0 + 0.7) + ang_wob * 0.7 * np.sin(a * 5.0 - 1.2) + ang_wob * 0.4 * np.sin(a * 9.0 + 2.0)
    return np.sqrt(dx * dx + dz * dz) / wob


def island_pads(x, z):
    """Rocky island mounds under built platforms; returns (h, weight)."""
    pads = [
        (PALACE[0], PALACE[1] + 5.0, 27.0, 23.0, 9.0, 1.0),        # palace island root
        (SANCTUM[0], SANCTUM[1], 25.0, 25.0, 12.0, 1.15),
        (SUNKEN[0], SUNKEN[1], 25.0, 22.0, 10.0, 0.45),
        (BAZAAR[0], BAZAAR[1], 29.0, 23.0, 10.0, 0.25),
        (MILL[0], MILL[1], 28.0, 21.0, 9.0, 1.45),
    ]
    h = np.full(np.shape(x), -99.0, dtype=np.float64)
    w = np.zeros(np.shape(x), dtype=np.float64)
    for (cx, cz, hx, hz, rad, py) in pads:
        sd = rrect(cx, cz, hx, hz, rad, x, z)
        ww = 1.0 - smoothstep(0.0, 11.0, sd)
        ww = np.maximum(ww, w * 0.0)
        h = np.where(ww > w, py, h)
        w = np.maximum(w, ww)
    return h, w


def cliff_height(x, z, r):
    a = np.arctan2(z - LAKE_C[1], x - LAKE_C[0])
    # stepped basalt strata rising from the lake rim
    base = 21.0 + 15.0 * ridged(x, z, 85.0, 3, 4.0) + 10.0 * fbm(x, z, 140.0, 3, 9.0)
    # terrace strata shelves
    t = (r - 132.0) / 26.0
    strata = base * smoothstep(124.0, 176.0, r) + 5.0 * np.sin(np.clip(t, 0, 6) * 2.2 + 1.2 * ridged(x, z, 60.0, 2, 2.0)) * smoothstep(128.0, 160.0, r)
    # far rim mountains
    far = (42.0 + 46.0 * ridged(x, z, 190.0, 3, 6.0) + 26.0 * fbm(x, z, 130.0, 3, 11.0)) * smoothstep(190.0, 470.0, r)
    # north massif (the lake is fed from the northern range)
    north = 26.0 * smoothstep(-170.0, -420.0, z) * (0.55 + 0.45 * ridged(x, z, 150.0, 3, 7.0))
    return strata + far + north


def height(x, z, detail=True):
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    r = caldera_r(x, z)
    # lake bed: deep central channel, shelving into the rim
    bed = -7.6 + 6.0 * smoothstep(38.0, 122.0, r) + 1.5 * fbm(x, z, 46.0, 3, 21.0)
    # gentle submerged rock knolls
    bed += 1.8 * np.maximum(0.0, fbm(x, z, 24.0, 2, 31.0) - 0.35) * smoothstep(30.0, 90.0, r)
    h = bed
    # cliffs around the caldera rim
    cliff = cliff_height(x, z, r)
    wcl = smoothstep(118.0, 142.0, r + 5.0 * (fbm(x, z, 60.0, 2, 41.0) - 0.5))
    h = lerp(h, cliff, wcl)
    # rocky island mounds under the built platforms
    ip, iw = island_pads(x, z)
    h = lerp(h, np.maximum(h, ip + 0.32 * fbm(x, z, 7.0, 2, 5.0)), iw)
    # ---- carved terraces (flat pads + blend) ----
    def pad(cx, cz, hx, hz, rad, py, blend, soft_fn=None):
        nonlocal h
        sd = rrect(cx, cz, hx, hz, rad, x, z)
        w = 1.0 - smoothstep(0.0, blend, sd)
        if soft_fn is not None:
            py = py + soft_fn
        h = lerp(h, py, w)
        return w

    # arrival terrace cut into the south cliff
    pad(ARRIVAL[0], ARRIVAL[1] + 2.0, 16.0, 11.0, 5.0, ARRIVAL[2] - 0.15, 7.0)
    # causeway cutting: carve a canyon through the rising cliff foot so the elevated causeway reaches the terrace gate
    cw = (1.0 - smoothstep(5.6, 11.5, np.abs(x))) * smoothstep(91.0, 97.0, z) * (1.0 - smoothstep(117.0, 122.5, z))
    decky = CAUSEWAY_Y0 + np.clip((z - CAUSEWAY_Z0) / (CAUSEWAY_Z1 - CAUSEWAY_Z0), 0.0, 1.0) * (CAUSEWAY_Y1 - CAUSEWAY_Y0)
    h = lerp(h, np.minimum(h, decky - 0.55), cw)
    # stair pass behind the arrival terrace climbing into the range
    pass_w = 1.0 - smoothstep(6.0, 17.0, np.abs(x))
    zz = smoothstep(136.0, 210.0, z)
    pass_h = ARRIVAL[2] - 0.15 + 34.0 * zz * zz + 2.5 * fbm(x, z, 20.0, 2, 3.0) * zz
    h = lerp(h, pass_h, pass_w * smoothstep(136.0, 146.0, z) * (1.0 - smoothstep(230.0, 300.0, z)))
    # cliff villages on terraces east & west
    pad(VILLAGE_SE[0], VILLAGE_SE[1], 22.0, 15.0, 8.0, VILLAGE_SE[2] - 0.2, 9.0)
    pad(VILLAGE_SW[0], VILLAGE_SW[1], 22.0, 15.0, 8.0, VILLAGE_SW[2] - 0.2, 9.0)
    # NW outlook shelf (viewpoint over the drowned temple)
    pad(-112.0, -60.0, 14.0, 10.0, 6.0, 15.5, 8.0)
    # NE falls lip
    pad(72.0, -132.0, 13.0, 8.0, 5.0, 24.0, 8.0)
    pad(-60.0, -146.0, 12.0, 8.0, 5.0, 27.0, 8.0)
    if detail:
        # rough natural detail, skipped on flat pads
        flat = np.zeros_like(h)
        for (cx, cz, hx, hz, rad, py) in [(ARRIVAL[0], ARRIVAL[1] + 2.0, 16.0, 11.0, 5.0, ARRIVAL[2]),
                                          (VILLAGE_SE[0], VILLAGE_SE[1], 22.0, 15.0, 8.0, VILLAGE_SE[2]),
                                          (VILLAGE_SW[0], VILLAGE_SW[1], 22.0, 15.0, 8.0, VILLAGE_SW[2]),
                                          (-112.0, -60.0, 14.0, 10.0, 6.0, 15.5)]:
            sd = rrect(cx, cz, hx, hz, rad, x, z)
            flat = np.maximum(flat, 1.0 - smoothstep(0.0, 5.0, sd))
        dm = (1.0 - flat) * (0.35 + 0.65 * smoothstep(0.0, 4.0, h))
        h = h + dm * (0.55 * fbm(x, z, 15.0, 3, 17.0) + 0.18 * fbm(x, z, 4.2, 2, 23.0))
    return h


def ground_y(x, z):
    return float(height(np.array([x]), np.array([z]))[0])


def normal_at(x, z, eps=0.8):
    hx = (height(x + eps, z, False) - height(x - eps, z, False)) / (2 * eps)
    hz = (height(x, z + eps, False) - height(x, z - eps, False)) / (2 * eps)
    n = np.stack([-hx, np.ones_like(hx), -hz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def lake_depth(x, z):
    """Water depth in metres (>= 0 where submerged)."""
    return np.maximum(0.0, WATER_Y - height(x, z, False))


if __name__ == "__main__":
    for nm, (x, z) in {"spawn": SPAWN, "arrival": ARRIVAL[:2], "gate": (0, 122), "causeway_mid": (0, 88),
                       "water_c": (0, 70), "palace": PALACE[:2], "ghat_top": (0, 22), "ghat_bot": (0, 52),
                       "sanctum": SANCTUM[:2], "sunken": SUNKEN[:2], "bazaar": BAZAAR[:2], "mill": MILL[:2],
                       "vill_se": VILLAGE_SE[:2], "vill_sw": VILLAGE_SW[:2], "outlook": (-112, -60),
                       "lake_c": (0, -20), "east_rim": (128, 0), "north_rim": (0, -150), "far_n": (0, -400)}.items():
        print(f"{nm:13s} ({x:7.1f},{z:7.1f}) y={ground_y(x, z):7.2f}")
