#!/usr/bin/env python3
"""JALMANDAL — The Drowned Sacred Kingdom (Open-World 2,100 x 2,100 m Mandala Edition).

Coordinates: x east, z south (+), y up (metres). Water surface at y = 0.0.
Playable area: 2,100 m x 2,100 m (4.41 km^2, 7x7 = 49 streaming chunks of 300 m each).
Outer non-playable horizon ring: +/- 2,200 m (4.4 x 4.4 km^2).
Central 300x300 m citadel reuses Jal Mahal, Great Ghats, Causeway, Arrival, Lotus Sanctum,
Sunken Shikhara, Drowned Bazaar, Aqueduct Mill, and Cliff Villages — now partially submerged.
"""
import numpy as np
from scipy.ndimage import gaussian_filter

ROOT = "/storage/emulated/0/JALMANDAL"

# ---------------------------------------------------------------- world dimensions
CORE_X = (-1050.0, 1050.0)
CORE_Z = (-1050.0, 1050.0)
CHUNK_N = 7                        # 7x7 = 49 playable chunks (300 x 300 m each)
CHUNK_SIZE = 300.0
FAR = 2200.0                       # outer mountain backdrop half-extent
WATER_Y = 0.0
LAKE_C = (0.0, 0.0)                # caldera center (symmetric mandala)
LAKE_R = 820.0                     # organic caldera basin avg radius
FAR_WATER = 1120.0                 # water plane half-size

# ---------------------------------------------------------------- central citadel (flooded!)
PALACE = (0.0, -8.0, 0.72)                 # lowered from 2.4 -> outer court near/below water
PALACE_HALF = (26.0, 28.0)
GHAT_Z0, GHAT_Z1 = 20.0, 52.0
GHAT_Y0 = 0.72                             # bottom half of ghats plunges straight under y=0
CAUSEWAY_Z0, CAUSEWAY_Z1 = 52.0, 122.0
CAUSEWAY_Y0, CAUSEWAY_Y1 = 0.28, 8.6       # broken lower span dips almost flush with water
ARRIVAL = (0.0, 128.0, 8.6)                # dry cliffside approach terrace
SANCTUM = (0.0, -92.0, 0.42)               # outer rune ring flooded; dais dry
SANCTUM_R = 19.0
SUNKEN = (-72.0, -106.0, -1.45)            # truly submerged shikhara (tilted in world.json!)
SUNKEN_HALF = (21.0, 19.0)
BAZAAR = (-74.0, 24.0, 0.02)               # ankle/knee-deep flooded market aisles
BAZAAR_HALF = (26.0, 21.0)
MILL = (88.0, -22.0, 0.65)                 # sluice apron flooded, wheel half-dipped
MILL_HALF = (25.0, 19.0)
VILLAGE_SE = (92.0, 98.0, 11.6)            # dry cliff village (east)
VILLAGE_SW = (-90.0, 100.0, 10.4)          # dry cliff village (west)
OUTLOOK = (-112.0, -60.0, 15.5)            # dry NW rock spur outlook
SPAWN = (0.0, 132.0)

# ---------------------------------------------------------------- outer sacred districts (2.1 x 2.1 km mandala)
VARUNESH = (0.0, -660.0, 4.0)              # N: 105 m seated Lord of Waters carved into north gorge
GOPURAM = (0.0, 660.0, 6.5)                # S: 82 m twin broken Dravidian Mahadwara towers
NAGA_SAROVAR = (-510.0, -430.0, -1.2)      # NW: 7 coiled Sheshanaga hooded arches in deep water
SURYA_COLOSSUS = (500.0, -390.0, -2.4)     # NE: 68 m standing Vishnu/Surya waist-deep colossus
MAKARA_W = (-155.0, 310.0, -0.5)           # S-mid: 34 m kneeling water guardian (west)
MAKARA_E = (155.0, 310.0, -0.5)            # S-mid: 34 m kneeling water guardian (east)
KURMA_ISLAND = (-490.0, 380.0, 1.4)        # SW: 120 m turtle island + broken Sudarshan Chakra mandapa
TRISHUL_SHALLOWS = (-670.0, -55.0, 0.2)    # W: 52 m fallen bronze-patina Trishul & Shankha cave
STEPWELL = (460.0, 370.0, 4.2)             # SE: 90x90 m flooded Chand-Baori stepwell (plunge to -14 m)
CHARIOT_RUIN = (580.0, -30.0, 0.35)        # E: broken Ratha stone chariot with 10 m wheels
TEMPLE_NE = (320.0, -520.0, -0.9)          # NE: half-sunken Kalinga panchayatana temple cluster
TEMPLE_NW = (-330.0, -260.0, -1.1)         # NW: drowned shikhara cluster
GHAT_VILLAGE_W = (-540.0, 160.0, 0.6)      # W: drowned stilt-market & ashram ruins
ASHRAM_SE = (660.0, 260.0, 14.0)           # SE cliff: mossy abandoned banyan ashram

# Twin cliff waterfalls carved into the north Varunesh gorge (no isolated floating cylinder mounds!)
FALLS = [
    (-52.0, -638.0, 62.0, 18.0),
    (52.0, -638.0, 62.0, 18.0),
    (-195.0, -760.0, 48.0, 14.0),
    (215.0, -745.0, 52.0, 15.0),
]


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- noise (fast wrap-grid)
_NGRID = 256
_rng = np.random.default_rng(1207)
_NOISE = gaussian_filter(_rng.standard_normal((_NGRID, _NGRID)), 1.15, mode="wrap")
_NOISE = (_NOISE - _NOISE.mean()) / _NOISE.std()


def value_noise(x, z, scale, seed=0.0):
    u = (np.asarray(x) / scale + seed * 0.371) % _NGRID
    v = (np.asarray(z) / scale + seed * 0.613) % _NGRID
    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv
    fu = fu * fu * (3.0 - 2.0 * fu)
    fv = fv * fv * (3.0 - 2.0 * fv)
    iu0 = iu % _NGRID
    iu1 = (iu + 1) % _NGRID
    iv0 = iv % _NGRID
    iv1 = (iv + 1) % _NGRID
    a = _NOISE[iv0, iu0]
    b = _NOISE[iv0, iu1]
    c = _NOISE[iv1, iu0]
    d = _NOISE[iv1, iu1]
    return (a + (b - a) * fu) * (1.0 - fv) + (c + (d - c) * fu) * fv


def fbm(x, z, scale=100.0, octaves=4, seed=0.0):
    acc = 0.0
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        acc = acc + amp * value_noise(x, z, scale / (2 ** o), seed + o * 1.73)
        tot += amp
        amp *= 0.5
    return acc / tot


def ridged(x, z, scale=100.0, octaves=3, seed=0.0):
    acc = 0.0
    amp = 1.0
    tot = 0.0
    for o in range(octaves):
        n = value_noise(x, z, scale / (2 ** o), seed + o * 2.31)
        acc += amp * (1.0 - np.abs(n) * 1.65)
        tot += amp
        amp *= 0.5
    return acc / tot


def organic_disc(x, z, cx, cz, rx, rz, h_top, h_blend, warp_scale=28.0, warp_amp=0.28, seed=1.0):
    """Domain-warped organic island mound (never a flat rectangle or pancake)."""
    wx = x + warp_scale * fbm(x, z, warp_scale * 2.1, 3, seed)
    wz = z + warp_scale * fbm(x, z, warp_scale * 2.1, 3, seed + 7.1)
    dx = (wx - cx) / rx
    dz = (wz - cz) / rz
    d = np.sqrt(dx * dx + dz * dz)
    # jagged rocky shoreline modulation
    d = d / (1.0 + warp_amp * fbm(x, z, warp_scale * 1.3, 2, seed + 13.7))
    w = 1.0 - smoothstep(0.68, 1.0 + h_blend, d)
    # gently domed/eroded top with slight rocky shelves
    top = h_top + 0.55 * fbm(x, z, max(8.0, rx * 0.45), 3, seed + 3.3)
    return top, w


def caldera_r(x, z):
    """Domain-warped radial distance from mandala caldera center."""
    wx = x + 65.0 * fbm(x, z, 280.0, 3, 2.0)
    wz = z + 65.0 * fbm(x, z, 280.0, 3, 9.0)
    a = np.arctan2(wz, wx)
    wob = 1.0 + 0.09 * np.sin(a * 3.0 + 0.6) + 0.06 * np.sin(a * 5.0 - 1.1) + 0.04 * np.sin(a * 7.0 + 2.3)
    return np.sqrt(wx * wx + wz * wz) / wob


def height(x, z, detail=True):
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    r = caldera_r(x, z)

    # 1. Flooded caldera lake bed: deep basin with organic submerged sandbars & channels
    bed = -8.2 + 5.8 * smoothstep(220.0, 760.0, r)
    bed += 2.6 * fbm(x, z, 150.0, 4, 21.0)
    # submerged rocky ridges & shoals across the open lake
    bed += 3.1 * np.maximum(0.0, fbm(x, z, 72.0, 3, 31.0) - 0.25) * smoothstep(90.0, 620.0, r)
    h = bed

    # 2. Towering eroded mountain caldera rim (starts ~780 m -> rises smoothly into ±2200 m peaks)
    rim_w = smoothstep(735.0, 960.0, r + 45.0 * fbm(x, z, 180.0, 3, 41.0))
    strata = (
        64.0
        + 48.0 * ridged(x, z, 260.0, 4, 4.0)
        + 32.0 * fbm(x, z, 360.0, 3, 9.0)
    )
    # subtle basalt step benches along cliff faces
    shelf = 8.5 * np.sin(np.clip((r - 740.0) / 70.0, 0.0, 8.0) * 2.1 + 1.1 * ridged(x, z, 110.0, 2, 2.0))
    far_peaks = (
        145.0
        + 130.0 * ridged(x, z, 420.0, 4, 6.0)
        + 68.0 * fbm(x, z, 280.0, 3, 11.0)
    ) * smoothstep(940.0, 1820.0, r)
    # north Kailasa massif rises behind the Varunesh gorge (no floating cylinder!)
    north_wall = smoothstep(-540.0, -760.0, z) * (1.0 - smoothstep(280.0, 560.0, np.abs(x)))
    north_cliff = (82.0 + 38.0 * ridged(x, z, 135.0, 3, 17.0) + 18.0 * fbm(x, z, 70.0, 2, 23.0)) * north_wall
    h = lerp(h, strata + shelf + far_peaks, rim_w)
    h = np.maximum(h, lerp(h, north_cliff, north_wall * 0.92))

    # 3. Organic rocky archipelago islands & shoals (replacing cupcake rectangles!)
    islands = [
        # Central citadel islands (deliberately low/half-flooded!)
        (PALACE[0], PALACE[1], 36.0, 38.0, 0.15, 0.55, 12.0, 0.22, 101.0),
        (SANCTUM[0], SANCTUM[1], 28.0, 28.0, -0.35, 0.50, 9.0, 0.26, 102.0),
        (SUNKEN[0], SUNKEN[1], 26.0, 24.0, -2.1, 0.65, 9.0, 0.30, 103.0),
        (BAZAAR[0], BAZAAR[1], 34.0, 28.0, -0.55, 0.55, 10.0, 0.28, 104.0),
        (MILL[0], MILL[1], 34.0, 26.0, 0.45, 0.55, 10.0, 0.26, 105.0),
        # Dry south approach ridge connecting Arrival Terrace back to Mahadwara
        (ARRIVAL[0], ARRIVAL[1] + 22.0, 42.0, 34.0, 7.8, 0.72, 14.0, 0.24, 106.0),
        # Dry cliff village rock spurs (east & west, naturally sloped down to water)
        (VILLAGE_SE[0], VILLAGE_SE[1], 46.0, 36.0, 10.6, 0.78, 14.0, 0.26, 107.0),
        (VILLAGE_SW[0], VILLAGE_SW[1], 46.0, 36.0, 9.6, 0.78, 14.0, 0.26, 108.0),
        (OUTLOOK[0], OUTLOOK[1], 30.0, 24.0, 14.4, 0.85, 11.0, 0.28, 109.0),
        # Outer colossal sacred islands
        (GOPURAM[0], GOPURAM[1], 115.0, 78.0, 5.8, 0.75, 28.0, 0.25, 201.0),
        (KURMA_ISLAND[0], KURMA_ISLAND[1], 105.0, 88.0, 1.8, 0.72, 26.0, 0.26, 202.0),
        (TRISHUL_SHALLOWS[0], TRISHUL_SHALLOWS[1], 95.0, 80.0, -0.35, 0.85, 32.0, 0.30, 203.0),
        (CHARIOT_RUIN[0], CHARIOT_RUIN[1], 88.0, 74.0, -0.15, 0.80, 28.0, 0.28, 204.0),
        (STEPWELL[0], STEPWELL[1], 118.0, 112.0, 4.1, 0.65, 24.0, 0.22, 205.0),
        (GHAT_VILLAGE_W[0], GHAT_VILLAGE_W[1], 92.0, 68.0, -0.25, 0.75, 24.0, 0.28, 206.0),
        (ASHRAM_SE[0], ASHRAM_SE[1], 90.0, 74.0, 13.5, 0.85, 24.0, 0.26, 207.0),
        (TEMPLE_NE[0], TEMPLE_NE[1], 72.0, 62.0, -1.25, 0.75, 22.0, 0.30, 208.0),
        (TEMPLE_NW[0], TEMPLE_NW[1], 68.0, 58.0, -1.35, 0.75, 22.0, 0.30, 209.0),
        # Natural wilderness islets (give sightlines & break open water gently)
        (-280.0, 180.0, 48.0, 38.0, 2.2, 0.85, 18.0, 0.32, 301.0),
        (295.0, 165.0, 54.0, 42.0, 3.0, 0.85, 18.0, 0.32, 302.0),
        (310.0, -210.0, 46.0, 36.0, 1.8, 0.80, 16.0, 0.32, 303.0),
        (-260.0, -520.0, 60.0, 46.0, 4.5, 0.85, 22.0, 0.30, 304.0),
        (250.0, 560.0, 58.0, 44.0, 5.2, 0.85, 22.0, 0.30, 305.0),
        (-610.0, -260.0, 74.0, 58.0, 8.0, 0.90, 26.0, 0.30, 306.0),
        (650.0, -240.0, 76.0, 58.0, 7.2, 0.90, 26.0, 0.30, 307.0),
    ]
    for (cx, cz, rx, rz, h_top, hb, ws, wa, sd) in islands:
        top, w = organic_disc(x, z, cx, cz, rx, rz, h_top, hb, ws, wa, sd)
        h = lerp(h, np.maximum(h, top), w)

    # 4. Sculpted flooded basins for the colossal landmarks
    # (a) SE Chand-Baori Stepwell crater plunging to -14 m inside the plateau
    swx = np.abs(x - STEPWELL[0])
    swz = np.abs(z - STEPWELL[1])
    sw_d = np.maximum(swx, swz)
    sw_w = 1.0 - smoothstep(38.0, 48.0, sw_d)
    step_y = lerp(-14.0, 4.0, np.clip((sw_d - 16.0) / 28.0, 0.0, 1.0))
    # crisp terraced stair steps carved in the rock
    step_y = np.floor((step_y + 14.0) / 2.0) * 2.0 - 14.0
    h = lerp(h, step_y, sw_w)

    # (b) Subtle flat seating under Arrival Terrace, Villages, Mahadwara, Outlook (kept small & blended!)
    for (cx, cz, rad, py, bl) in [
        (ARRIVAL[0], ARRIVAL[1] + 2.0, 18.0, ARRIVAL[2] - 0.12, 8.0),
        (VILLAGE_SE[0], VILLAGE_SE[1], 26.0, VILLAGE_SE[2] - 0.18, 12.0),
        (VILLAGE_SW[0], VILLAGE_SW[1], 26.0, VILLAGE_SW[2] - 0.18, 12.0),
        (OUTLOOK[0], OUTLOOK[1], 14.0, OUTLOOK[2] - 0.05, 8.0),
        (GOPURAM[0], GOPURAM[1], 56.0, GOPURAM[2] - 0.15, 18.0),
        (ASHRAM_SE[0], ASHRAM_SE[1], 36.0, ASHRAM_SE[2] - 0.1, 16.0),
    ]:
        dist = np.sqrt((x - cx) ** 2 + (z - cz) ** 2)
        w = 1.0 - smoothstep(rad * 0.65, rad + bl, dist)
        h = lerp(h, py, w)

    # (c) Deep lagoon immediately under Varunesh Colossus waterfall plunge pool
    vd = np.sqrt((x - 0.0) ** 2 + (z + 585.0) ** 2)
    h = lerp(h, -9.5, 1.0 - smoothstep(32.0, 95.0, vd))

    # (d) Deep Naga Sarovar pool
    nd = np.sqrt((x - NAGA_SAROVAR[0]) ** 2 + (z - NAGA_SAROVAR[1]) ** 2)
    h = lerp(h, -6.2, 1.0 - smoothstep(40.0, 115.0, nd))

    if detail:
        # Organic micro-relief across non-water ground & submerged shelves
        h = h + 0.55 * fbm(x, z, 22.0, 3, 71.0) + 0.18 * fbm(x, z, 6.5, 2, 79.0)

    return h


def ground_y(x, z):
    return float(height(np.array([x]), np.array([z]))[0])


def lake_depth(x, z):
    return np.maximum(0.0, WATER_Y - height(x, z, False))


if __name__ == "__main__":
    pts = {
        "palace": PALACE[:2], "ghat_bot": (0, 52), "arrival": ARRIVAL[:2],
        "sanctum": SANCTUM[:2], "sunken": SUNKEN[:2], "bazaar": BAZAAR[:2],
        "mill": MILL[:2], "vill_se": VILLAGE_SE[:2], "vill_sw": VILLAGE_SW[:2],
        "varunesh": VARUNESH[:2], "varunesh_pool": (0, -585), "north_cliff": (0, -720),
        "gopuram": GOPURAM[:2], "naga": NAGA_SAROVAR[:2], "surya": SURYA_COLOSSUS[:2],
        "kurma": KURMA_ISLAND[:2], "trishul": TRISHUL_SHALLOWS[:2],
        "stepwell_rim": (460 + 46, 370), "stepwell_bot": STEPWELL[:2],
        "chariot": CHARIOT_RUIN[:2], "temple_ne": TEMPLE_NE[:2],
        "east_rim": (960, 0), "corner_nw": (-1050, -1050), "far_n": (0, -1800),
    }
    for nm, (x, z) in pts.items():
        print(f"{nm:15s} ({x:7.1f},{z:7.1f}) y={ground_y(x, z):7.2f}")
