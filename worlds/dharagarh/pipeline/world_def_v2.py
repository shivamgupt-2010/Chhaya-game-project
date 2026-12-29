#!/usr/bin/env python3
"""CHHAYA — Dharagarh V2 Surveyed Engineering Heightfield (Single Source of Truth).

Playable region: 1.2 x 1.2 km (X, Z in [-600, +600] m) = 1.44 km^2
Coordinate system: +Y up, -Z North, +Z South, +X East, -X West
Datum: 100 m (SE valley outflow) .. 450 m (N/NE ridge crest)
Chunk grid: 6 x 6 (A..F West->East, 1..6 North->South), 200 x 200 m each.

Exports (single authoritative dataset):
  - assets/maps/dharagarh_v2_heightmap_512.npy   (exact float32 Y grid)
  - assets/maps/dharagarh_v2_survey_report.json  (exact sampled X, Z, Y, hydrology, bridge clearances)
"""
import json
import math
import os
import numpy as np

HALF = 600.0
SIZE = 1200.0
CHUNK_SIZE = 200.0
CHUNKS_N = 6
MIN_ELEV = 100.0
MAX_ELEV = 450.0

# Bridge & Waterfall exact engineering datums
BRIDGE_POS = (205.0, -20.0)
BRIDGE_DECK_Y = 248.0
BRIDGE_WATER_Y = 190.0
BRIDGE_BED_Y = 187.4   # 2.6 m carved channel depth under water surface at Stone Bridge

ETERNAL_FALLS_TOP = (245.0, -475.0, 398.0)
ETERNAL_FALLS_BOT = (240.0, -430.0, 245.0)
YAJNA_FALL_TOP = (-155.0, 275.0, 168.0)
YAJNA_FALL_BOT = (-145.0, 330.0, 146.0)

# Single-source list of 11 Dharagarh Village building pads (cx, cz, model, yaw)
VILLAGE_PADS = [
    (115.0, 245.0, "village_house_cottage", 0.10),
    (148.0, 242.0, "village_workshop",     -0.05),
    (185.0, 248.0, "village_elders_hall",   0.00),
    (218.0, 255.0, "village_house_cottage",-0.20),
    (106.0, 278.0, "village_house_cottage", 0.25),
    (142.0, 276.0, "village_workshop",      0.00),
    (176.0, 286.0, "village_house_cottage",-0.10),
    (212.0, 290.0, "village_house_cottage", 0.15),
    (120.0, 315.0, "village_house_cottage", 0.05),
    (160.0, 322.0, "village_workshop",     -0.15),
    (198.0, 325.0, "village_house_cottage", 0.00),
]

LANDMARKS = {
    "01": {"name": "Dharagarh Fortress",   "cx": 0.0,    "cz": -40.0,  "w": 240.0, "d": 180.0, "elev": 278.0, "r_blend": 135.0, "kind": "fortress"},
    "02": {"name": "The Eternal Falls",    "cx": 240.0,  "cz": -430.0, "w": 75.0,  "d": 120.0, "elev": 245.0, "r_blend": 0.0,   "kind": "waterfall"},
    "03": {"name": "Shivkund Lake",        "cx": -290.0, "cz": -370.0, "w": 170.0, "d": 135.0, "elev": 340.0, "r_blend": 0.0,   "kind": "lake"},
    "04": {"name": "Maheshwar Temple",     "cx": 85.0,   "cz": -360.0, "w": 76.0,  "d": 64.0,  "elev": 370.0, "r_blend": 76.0,  "kind": "temple"},
    "05": {"name": "Stone Bridge",         "cx": 205.0,  "cz": -20.0,  "w": 95.0,  "d": 14.0,  "elev": 248.0, "r_blend": 0.0,   "kind": "bridge"},
    "06": {"name": "Guardian's Sanctuary", "cx": 380.0,  "cz": 35.0,   "w": 110.0, "d": 95.0,  "elev": 255.0, "r_blend": 82.0,  "kind": "sanctuary"},
    "07": {"name": "Ancient Observatory",  "cx": -410.0, "cz": -85.0,  "w": 70.0,  "d": 70.0,  "elev": 325.0, "r_blend": 70.0,  "kind": "observatory"},
    "08": {"name": "Hidden Cave",          "cx": -335.0, "cz": 175.0,  "w": 45.0,  "d": 65.0,  "elev": 215.0, "r_blend": 42.0,  "kind": "cave"},
    "09": {"name": "The Stone Circle",     "cx": -70.0,  "cz": 205.0,  "w": 85.0,  "d": 85.0,  "elev": 188.0, "r_blend": 62.0,  "kind": "circle"},
    "10": {"name": "Yajna Kund (Ruins)",   "cx": -225.0, "cz": 355.0,  "w": 80.0,  "d": 70.0,  "elev": 156.0, "r_blend": 60.0,  "kind": "yajna"},
    "11": {"name": "Dharagarh Village",    "cx": 165.0,  "cz": 285.0,  "w": 190.0, "d": 140.0, "elev": 158.0, "r_blend": 115.0, "kind": "village"},
    "12": {"name": "Bhairav Temple",       "cx": 425.0,  "cz": 415.0,  "w": 42.0,  "d": 36.0,  "elev": 124.0, "r_blend": 46.0,  "kind": "temple"},
    "13": {"name": "Ancient Forest",       "cx": -240.0, "cz": -185.0, "w": 250.0, "d": 200.0, "elev": 285.0, "r_blend": 0.0,   "kind": "forest"},
    "14": {"name": "Deodar Cloud Ridge",   "cx": 445.0,  "cz": -355.0, "w": 240.0, "d": 280.0, "elev": 408.0, "r_blend": 0.0,   "kind": "ridge"},
    "15": {"name": "Khanda Crag Plateau",  "cx": 505.0,  "cz": 85.0,   "w": 155.0, "d": 260.0, "elev": 332.0, "r_blend": 0.0,   "kind": "plateau"},
}

# Single-source list of V4 new enterable building pads (id, name, cx, cz, w, d, elev_hint, r_blend, kind)
NEW_LANDMARKS_V4 = {
    "16": {"name": "Shivkund Ghat & Pavilion",   "cx": -222.0, "cz": -330.0, "w": 36.0, "d": 32.0, "elev": 342.0, "r_blend": 28.0, "kind": "ghat"},
    "17": {"name": "Eternal Falls Monastery",    "cx": 205.0,  "cz": -452.0, "w": 34.0, "d": 26.0, "elev": 340.0, "r_blend": 0.0,  "kind": "monastery"},
    "18": {"name": "Northern Pass Torana Gate",  "cx": -42.0,  "cz": -490.0, "w": 38.0, "d": 24.0, "elev": None,  "r_blend": 24.0, "kind": "gate"},
    "19": {"name": "Ravine Suspension Bridge",   "cx": 218.0,  "cz": -240.0, "w": 68.0, "d": 10.0, "elev": None,  "r_blend": 0.0,  "kind": "suspension_bridge"},
    "20": {"name": "Village Watermill",          "cx": 274.0,  "cz": 262.0,  "w": 22.0, "d": 18.0, "elev": None,  "r_blend": 18.0, "kind": "watermill"},
    "21": {"name": "Village Bazaar & Well",      "cx": 168.0,  "cz": 268.0,  "w": 32.0, "d": 24.0, "elev": None,  "r_blend": 22.0, "kind": "bazaar"},
    "22": {"name": "Dharamshala Pilgrim Inn",    "cx": 130.0,  "cz": 302.0,  "w": 26.0, "d": 22.0, "elev": None,  "r_blend": 22.0, "kind": "inn"},
    "23": {"name": "Confluence Aarti Ghat",      "cx": 334.0,  "cz": 374.0,  "w": 34.0, "d": 28.0, "elev": None,  "r_blend": 0.0,  "kind": "ghat"},
    "24": {"name": "Cloud Ridge Signal Beacon",  "cx": 445.0,  "cz": -355.0, "w": 34.0, "d": 32.0, "elev": None,  "r_blend": 28.0, "kind": "beacon"},
    "25": {"name": "Khanda Crag Colonnade",      "cx": 498.0,  "cz": 85.0,   "w": 42.0, "d": 28.0, "elev": None,  "r_blend": 30.0, "kind": "colonnade"},
    "26": {"name": "Old Cedar Logging Camp",     "cx": -315.0, "cz": -145.0, "w": 44.0, "d": 36.0, "elev": None,  "r_blend": 30.0, "kind": "camp"},
    "27": {"name": "Southern Great Gate",        "cx": 115.0,  "cz": 510.0,  "w": 58.0, "d": 36.0, "elev": None,  "r_blend": 38.0, "kind": "gate"},
    "28": {"name": "SW Cliffside Shrine",        "cx": -265.0, "cz": 430.0,  "w": 28.0, "d": 24.0, "elev": None,  "r_blend": 22.0, "kind": "shrine"},
    "29": {"name": "Yajna Ruined Aqueduct",      "cx": -125.0, "cz": 290.0,  "w": 64.0, "d": 14.0, "elev": None,  "r_blend": 0.0,  "kind": "aqueduct"},
}

# Detailed Fortress sub-structures (relative to Fortress center (0, -40))
FORTRESS_SUB = [
    ("gate_south",     0.0,    +88.0,  34.0, 18.0, "South Gatehouse"),
    ("gate_north",     18.0,   -88.0,  22.0, 14.0, "North Postern"),
    ("gate_east",      +116.0, +10.0,  16.0, 24.0, "East Bridgehead"),
    ("barracks_w",     -84.0,  +22.0,  34.0, 62.0, "West Barracks"),
    ("armory_e",       +82.0,  +26.0,  32.0, 52.0, "East Armory"),
    ("baori_well",     -48.0,  +44.0,  26.0, 26.0, "Stepwell Baori"),
    ("parade_court",   0.0,    +32.0,  72.0, 48.0, "Lower Courtyard"),
    ("upper_terrace",  0.0,    -26.0,  122.0, 68.0, "Upper Terrace"),
    ("archive_keep",   0.0,    -34.0,  72.0, 48.0, "Royal Archive Keep"),
    ("inner_sanctum",  0.0,    -64.0,  34.0, 26.0, "Inner Sanctum"),
    ("watch_nw",       -116.0, -86.0,  20.0, 20.0, "NW Tower"),
    ("watch_ne",       +116.0, -86.0,  20.0, 20.0, "NE Tower"),
    ("watch_sw",       -116.0, +86.0,  20.0, 20.0, "SW Tower"),
    ("watch_se",       +116.0, +86.0,  20.0, 20.0, "SE Tower"),
    ("bastion_w",      -118.0, -10.0,  18.0, 22.0, "W Bastion"),
    ("east_breach",    +116.0, -40.0,  14.0, 24.0, "Ruined Breach"),
]

# STRICTLY DOWNHILL HYDROLOGY SPLINES: (x, z, water_elev_m, half_width_m)
MAIN_RIVER = [
    (270.0, -595.0, 418.0, 9.0),
    (255.0, -520.0, 408.0, 11.0),
    (245.0, -475.0, 398.0, 13.0),   # #02 Eternal Falls TOP LIP (398 m)
    (240.0, -430.0, 245.0, 24.0),   # #02 Eternal Falls BOTTOM POOL (245 m, 153 m drop!)
    (232.0, -340.0, 232.0, 17.0),
    (218.0, -240.0, 218.0, 15.0),
    (208.0, -135.0, 204.0, 14.0),
    (205.0,  -20.0, 190.0, 15.0),   # Under #05 Stone Bridge (deck 248 m, water 190 m, bed 187.4 m)
    (220.0,   95.0, 173.0, 16.0),
    (265.0,  195.0, 156.0, 16.0),
    (295.0,  285.0, 142.0, 17.0),   # Village riverside crossing
    (320.0,  365.0, 130.0, 19.0),   # Confluence with West Tributary (exact 130.0 m match!)
    (375.0,  430.0, 118.0, 22.0),   # Below Bhairav Temple
    (455.0,  515.0, 109.0, 24.0),
    (540.0,  595.0, 102.0, 26.0),   # SE valley outflow
]

WEST_TRIBUTARY = [
    (-290.0, -305.0, 340.0, 7.0),   # #03 Shivkund Lake outlet (exact 340.0 m match!)
    (-265.0, -235.0, 305.0, 8.0),
    (-215.0, -160.0, 265.0, 8.5),
    (-165.0,  -80.0, 232.0, 9.0),
    (-145.0,   20.0, 208.0, 9.5),
    (-150.0,  125.0, 188.0, 10.0),
    (-155.0,  245.0, 172.0, 10.5),
    (-155.0,  275.0, 168.0, 11.0),  # Yajna fall TOP LIP (168 m)
    (-145.0,  330.0, 146.0, 12.0),  # Yajna fall BOTTOM POOL (146 m, 22 m drop!)
    (-75.0,   415.0, 138.0, 12.5),
    (55.0,    440.0, 134.0, 13.0),
    (205.0,   405.0, 131.5, 14.0),
    (320.0,   365.0, 130.0, 17.0),  # Exact confluence match with Main River (130.0 m)!
]

ROADS = [
    ("Main Causeway", "main", [(165, 285), (100, 245), (30, 190), (0, 125), (0, 48)]),
    ("Fortress to Bridge", "main", [(116, -30), (158, -22), (205, -20), (252, -16), (325, 22), (380, 35)]),
    ("Maheshwar Stairway", "stairs", [(18, -128), (35, -195), (56, -265), (72, -320), (85, -342)]),
    ("Observatory Ridge Track", "ancient", [(-118, -50), (-205, -60), (-295, -72), (-378, -82)]),
    ("Lake Forest Trail", "ancient", [(-65, -118), (-150, -210), (-230, -295), (-270, -335)]),
    ("Circle & Yajna Walk", "main", [(0, 125), (-45, 170), (-70, 205), (-125, 265), (-190, 330), (-225, 355)]),
    ("Village Crossing & Bhairav", "main", [(240, 285), (295, 285), (355, 320), (400, 375), (425, 415)]),
    ("Hidden Cave Trail", "hidden", [(-285, 280), (-312, 232), (-335, 175)]),
    ("Sanctuary Descent", "ancient", [(380, 82), (392, 185), (408, 295), (425, 395)]),
    ("Khanda Beacon Track", "ancient", [(435, 42), (485, 65), (505, 85)]),
]


def chunk_label(x: float, z: float) -> str:
    col = int(np.clip((x + HALF) // CHUNK_SIZE, 0, CHUNKS_N - 1))
    row = int(np.clip((z + HALF) // CHUNK_SIZE, 0, CHUNKS_N - 1))
    return f"{'ABCDEF'[col]}{row + 1}"


def _hash2(ix, iz):
    return np.sin(ix * 127.1 + iz * 311.7) * 43758.5453 % 1.0


def _vnoise(x, z):
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    ux = fx * fx * (3.0 - 2.0 * fx)
    uz = fz * fz * (3.0 - 2.0 * fz)
    a = _hash2(ix, iz)
    b = _hash2(ix + 1.0, iz)
    c = _hash2(ix, iz + 1.0)
    d = _hash2(ix + 1.0, iz + 1.0)
    return (a * (1 - ux) + b * ux) * (1 - uz) + (c * (1 - ux) + d * ux) * uz


def fbm(x, z, octaves=5):
    s = np.zeros_like(x, dtype=np.float64)
    amp, freq = 0.5, 1.0
    for _ in range(octaves):
        s += amp * (_vnoise(x * freq, z * freq) * 2.0 - 1.0)
        freq *= 2.03
        amp *= 0.5
    return s


def ridged(x, z, octaves=4):
    s = np.zeros_like(x, dtype=np.float64)
    amp, freq = 0.5, 1.0
    for _ in range(octaves):
        n = 1.0 - np.abs(_vnoise(x * freq, z * freq) * 2.0 - 1.0)
        s += amp * (n * n)
        freq *= 2.1
        amp *= 0.5
    return s


def _dense_polyline(pts, step=8.0):
    out = []
    for i in range(len(pts) - 1):
        x0, z0, e0, w0 = pts[i]
        x1, z1, e1, w1 = pts[i + 1]
        d = math.hypot(x1 - x0, z1 - z0)
        n = max(2, int(math.ceil(d / step)))
        for k in range(n):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, e0 + (e1 - e0) * t, w0 + (w1 - w0) * t))
    out.append(pts[-1])
    return np.array(out, dtype=np.float64)


def sample_river_field(X, Z, pts):
    pl = _dense_polyline(pts, step=12.0)
    flat_x, flat_z = X.ravel(), Z.ravel()
    best_d2 = np.full(flat_x.shape, 1e18, dtype=np.float64)
    best_e = np.zeros(flat_x.shape, dtype=np.float64)
    best_w = np.ones(flat_x.shape, dtype=np.float64) * 10.0
    bs = 20000
    for i0 in range(0, len(flat_x), bs):
        i1 = min(i0 + bs, len(flat_x))
        dx = flat_x[i0:i1, None] - pl[None, :, 0]
        dz = flat_z[i0:i1, None] - pl[None, :, 1]
        d2 = dx * dx + dz * dz
        idx = np.argmin(d2, axis=1)
        best_d2[i0:i1] = d2[np.arange(i1 - i0), idx]
        best_e[i0:i1] = pl[idx, 2]
        best_w[i0:i1] = pl[idx, 3]
    sh = X.shape
    return np.sqrt(best_d2).reshape(sh), best_e.reshape(sh), best_w.reshape(sh)


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_heightfield(res=512):
    xs = np.linspace(-HALF, HALF, res)
    zs = np.linspace(-HALF, HALF, res)
    X, Z = np.meshgrid(xs, zs)

    north_t = np.clip((-Z + HALF) / SIZE, 0.0, 1.0)
    west_t = np.clip((-X + HALF) / SIZE, 0.0, 1.0)
    base = 112.0 + 285.0 * (north_t ** 1.35) + 42.0 * (west_t ** 1.4) * north_t

    n_ridge = ridged(X * 0.0028 + 3.1, Z * 0.0028 - 1.7, octaves=4)
    n_detail = fbm(X * 0.0085 - 2.4, Z * 0.0085 + 4.2, octaves=5)
    H = base + (n_ridge - 0.35) * 82.0 * (0.35 + 0.65 * north_t) + n_detail * 22.0

    # #14 Deodar Cloud Ridge (NE forested high escarpment framing Eternal Falls)
    ne_d = np.hypot((X - 445.0) / 170.0, (Z + 355.0) / 215.0)
    ne_m = 1.0 - _smoothstep(0.45, 1.25, ne_d)
    H = H * (1.0 - ne_m * 0.80) + (408.0 + n_ridge * 38.0 + n_detail * 10.0) * (ne_m * 0.80)

    # #15 Khanda Crag Plateau (E rocky highland boundary east of Guardian's Sanctuary)
    e_d = np.hypot((X - 515.0) / 115.0, (Z - 85.0) / 205.0)
    e_m = 1.0 - _smoothstep(0.42, 1.18, e_d)
    H = H * (1.0 - e_m * 0.82) + (332.0 + n_ridge * 22.0 + n_detail * 8.0) * (e_m * 0.82)

    # NE shelf behind Eternal Falls top lip (keeps 398m lip crisp)
    ne_shelf = _smoothstep(120, 215, X) * _smoothstep(-445, -505, Z)
    H = H * (1.0 - 0.78 * ne_shelf) + (414.0 + n_detail * 8.0) * (0.78 * ne_shelf)

    # Isolated western ridge supporting #07 Ancient Observatory
    obs_d = np.hypot((X + 410.0) / 115.0, (Z + 85.0) / 130.0)
    obs_m = 1.0 - _smoothstep(0.45, 1.25, obs_d)
    H = H * (1.0 - obs_m * 0.84) + 325.0 * (obs_m * 0.84)

    # Eastern cliff bastion supporting #06 Guardian's Sanctuary
    sanc_d = np.hypot((X - 380.0) / 96.0, (Z - 35.0) / 100.0)
    sanc_m = 1.0 - _smoothstep(0.42, 1.18, sanc_d)
    H = H * (1.0 - sanc_m * 0.84) + 255.0 * (sanc_m * 0.84)

    # Central plateau holding #01 Dharagarh Fortress
    fort_d = np.maximum(np.abs(X) / 145.0, np.abs(Z + 40.0) / 115.0)
    fort_m = 1.0 - _smoothstep(0.65, 1.25, fort_d)
    H = H * (1.0 - fort_m * 0.90) + 278.0 * (fort_m * 0.90)

    # Blend flat plateaus cleanly before river carving so gorge walls stay crisp
    for lid, info in LANDMARKS.items():
        if info["r_blend"] <= 0:
            continue
        dx = (X - info["cx"]) / (info["w"] * 0.62)
        dz = (Z - info["cz"]) / (info["d"] * 0.62)
        w = 1.0 - _smoothstep(0.72, 1.48, np.sqrt(dx * dx + dz * dz))
        H = H * (1.0 - w * 0.94) + info["elev"] * (w * 0.94)

    # Extra-wide flat crest directly beneath Maheshwar Temple plinth (prevents overhanging corners)
    mt_d = np.maximum(np.abs(X - 85.0) / 30.0, np.abs(Z + 360.0) / 26.0)
    mt_m = 1.0 - _smoothstep(0.85, 1.55, mt_d)
    H = H * (1.0 - mt_m) + 370.0 * mt_m

    # Carve flat terrace pads beneath ALL 11 village buildings (eliminates doorway clipping!)
    for vx, vz, vmdl, _ in VILLAGE_PADS:
        pw = 13.5 if "elders" in vmdl else (11.5 if "workshop" in vmdl else 9.5)
        pd = 10.5 if "elders" in vmdl else (9.0 if "workshop" in vmdl else 7.5)
        # Local pad elevation sampled near village gentle slope baseline (~158-174 m)
        vi = int(np.clip((vx + HALF) / SIZE * (res - 1), 0, res - 1))
        vj = int(np.clip((vz + HALF) / SIZE * (res - 1), 0, res - 1))
        pad_y = float(H[vj, vi])
        vd = np.maximum(np.abs(X - vx) / pw, np.abs(Z - vz) / pd)
        vm = 1.0 - _smoothstep(0.85, 1.75, vd)
        H = H * (1.0 - vm) + pad_y * vm

    # Carve flat terrace pads beneath V4 new enterable architectures (zero floating corners!)
    for _, info in NEW_LANDMARKS_V4.items():
        if info["r_blend"] <= 0:
            continue
        nx, nz = info["cx"], info["cz"]
        pw, pd = info["w"] * 0.52, info["d"] * 0.52
        vi = int(np.clip((nx + HALF) / SIZE * (res - 1), 0, res - 1))
        vj = int(np.clip((nz + HALF) / SIZE * (res - 1), 0, res - 1))
        pad_y = float(info["elev"]) if info["elev"] is not None else float(H[vj, vi])
        vd = np.maximum(np.abs(X - nx) / pw, np.abs(Z - nz) / pd)
        vm = 1.0 - _smoothstep(0.80, 1.65, vd)
        H = H * (1.0 - vm) + pad_y * vm

    # Carve Main Gorge River & West Tributary valleys LAST so riverbeds stay strictly accurate
    d_main, e_main, w_main = sample_river_field(X, Z, MAIN_RIVER)
    d_trib, e_trib, w_trib = sample_river_field(X, Z, WEST_TRIBUTARY)

    # Natural terraced canyon shoulders + stratified rock crag relief (fixes flat smooth cliff wall!)
    gorge_t = 1.0 - _smoothstep(w_main * 0.72, w_main * 4.8, d_main)
    channel_main = 1.0 - _smoothstep(w_main * 0.35, w_main * 1.15, d_main)
    bed_main = e_main - 2.6 * channel_main
    crag_n = fbm(X * 0.018 + 5.7, Z * 0.018 - 3.1, octaves=4) * 18.0
    ledge = np.sin(H * 0.14 + crag_n * 0.25) * 0.9 * (1.0 - channel_main) * np.clip(gorge_t * (1.0 - gorge_t) * 4.0, 0.0, 1.0)
    shoulder_noise = crag_n * (1.0 - channel_main) * np.clip((d_main - w_main * 1.1) / (w_main * 1.8), 0.0, 1.0) * gorge_t
    H = H * (1.0 - gorge_t * 0.94) + (bed_main + 5.5 * (1.0 - channel_main)) * (gorge_t * 0.94) + ledge + shoulder_noise
    # Subtle natural rock relief on Khanda Crag east wall (no artificial step-bands!)
    east_wall = (1.0 - _smoothstep(0.35, 1.45, e_d)) * np.clip((X - 240.0) / 140.0, 0.0, 1.0) * (1.0 - channel_main)
    H += (np.sin(H * 0.14 + n_detail * 2.4) * 0.8 + n_detail * 11.5) * east_wall
    H = np.where(d_main < w_main * 0.85, np.minimum(H, e_main - 2.6), H)

    trib_t = 1.0 - _smoothstep(w_trib * 0.55, w_trib * 3.6, d_trib)
    channel_trib = 1.0 - _smoothstep(w_trib * 0.30, w_trib * 1.12, d_trib)
    bed_trib = e_trib - 1.8 * channel_trib
    t_crag = fbm(X * 0.026 - 1.2, Z * 0.026 + 4.9, octaves=3) * 6.5 * (1.0 - channel_trib) * trib_t
    H = H * (1.0 - trib_t * 0.90) + (bed_trib + 3.2 * (1.0 - channel_trib)) * (trib_t * 0.90) + t_crag
    H = np.where(d_trib < w_trib * 0.80, np.minimum(H, e_trib - 1.8), H)

    # Carve #03 Shivkund Lake basin (exact water level = 340.0 m)
    ld = np.hypot((X + 290.0) / 86.0, (Z + 370.0) / 68.0)
    lake_mask = 1.0 - _smoothstep(0.75, 1.12, ld)
    lake_bed = 340.0 - 9.5 * (1.0 - np.clip(ld, 0.0, 1.0) ** 2)
    H = H * (1.0 - lake_mask) + lake_bed * lake_mask

    H = np.clip(H, MIN_ELEV, MAX_ELEV).astype(np.float32)

    is_lake = ld < 0.92
    is_main = d_main < w_main * 0.92
    is_trib = d_trib < w_trib * 0.88
    water_mask = is_lake | is_main | is_trib

    cell = SIZE / (res - 1)
    gy, gx = np.gradient(H, cell)
    slope = np.sqrt(gx * gx + gy * gy)
    wet_river = np.exp(-np.minimum(d_main, d_trib) / 85.0)
    wet_lake = np.exp(-(np.maximum(ld - 0.85, 0.0) * 85.0) / 70.0)
    moisture = np.clip(0.38 + 0.55 * np.maximum(wet_river, wet_lake) + 0.14 * n_detail, 0.0, 1.0)

    return {
        "X": X, "Z": Z, "H": H, "slope": slope, "moisture": moisture,
        "water_mask": water_mask, "is_lake": is_lake, "is_main": is_main, "is_trib": is_trib,
        "d_main": d_main, "d_trib": d_trib, "res": res,
    }


def sample_h(H, x, z):
    res = H.shape[0]
    u = int(np.clip((x + HALF) / SIZE * (res - 1), 0, res - 1))
    v = int(np.clip((z + HALF) / SIZE * (res - 1), 0, res - 1))
    return float(H[v, u])


def verify_and_export(data, out_dir=None):
    H = data["H"]
    # 1. Verify EVERY spline segment is strictly downhill
    for name, pts in (("MAIN_RIVER", MAIN_RIVER), ("WEST_TRIBUTARY", WEST_TRIBUTARY)):
        for i in range(len(pts) - 1):
            assert pts[i][2] >= pts[i + 1][2], f"{name} UPHILL at seg {i}: {pts[i]} -> {pts[i+1]}"
        # Also sample final heightmap bed at every spline vertex
        bed_vals = [sample_h(H, p[0], p[1]) for p in pts]
        print(f"HYDROLOGY OK: {name:16s} water {pts[0][2]:.1f}->{pts[-1][2]:.1f}m | sampled bed {bed_vals[0]:.1f}->{bed_vals[-1]:.1f}m")
    assert WEST_TRIBUTARY[0][2] == 340.0, "Lake outlet must match Shivkund 340 m!"
    assert WEST_TRIBUTARY[-1][2] == 130.0, "Tributary confluence must match Main River 130 m!"

    # 2. Exact Stone Bridge clearances (SEPARATE over water vs over bed!)
    bx, bz = BRIDGE_POS
    bed_under = sample_h(H, bx, bz)
    assert bed_under < BRIDGE_WATER_Y < BRIDGE_DECK_Y, (
        f"Bridge physics error: bed={bed_under:.1f} must be < water={BRIDGE_WATER_Y:.1f} < deck={BRIDGE_DECK_Y:.1f}"
    )
    clear_water = BRIDGE_DECK_Y - BRIDGE_WATER_Y
    clear_bed = BRIDGE_DECK_Y - bed_under
    print(f"BRIDGE @ ({bx:.0f}, {bz:.0f}): deck={BRIDGE_DECK_Y:.1f}m | water={BRIDGE_WATER_Y:.1f}m (clear={clear_water:.1f}m) | bed={bed_under:.1f}m (clear={clear_bed:.1f}m)")

    # 3. Exact Landmark Registry (SINGLE authoritative terrain Y per landmark!)
    registry = {}
    for lid, info in LANDMARKS.items():
        y_actual = sample_h(H, info["cx"], info["cz"])
        rec = {
            "id": lid, "name": info["name"], "x": info["cx"], "z": info["cz"],
            "y": round(y_actual, 1), "chunk": chunk_label(info["cx"], info["cz"]),
            "kind": info["kind"],
        }
        if lid == "05":
            rec.update({
                "deck_y": BRIDGE_DECK_Y, "water_y": BRIDGE_WATER_Y, "bed_y": round(bed_under, 1),
                "clearance_water_m": round(clear_water, 1), "clearance_bed_m": round(clear_bed, 1),
            })
        elif lid == "02":
            rec.update({
                "top_lip": list(ETERNAL_FALLS_TOP), "bottom_pool": list(ETERNAL_FALLS_BOT),
                "drop_m": round(ETERNAL_FALLS_TOP[2] - ETERNAL_FALLS_BOT[2], 1),
            })
        elif lid == "03":
            rec.update({"water_surface_y": 340.0, "bed_y": round(y_actual, 1)})
        registry[lid] = rec

    # Include all V4 new landmarks in the single authoritative registry
    for lid, info in NEW_LANDMARKS_V4.items():
        y_actual = sample_h(H, info["cx"], info["cz"])
        registry[lid] = {
            "id": lid, "name": info["name"], "x": info["cx"], "z": info["cz"],
            "y": round(y_actual, 1), "chunk": chunk_label(info["cx"], info["cz"]),
            "kind": info["kind"],
        }

    report = {
        "bounds_m": [-HALF, HALF],
        "chunk_size_m": CHUNK_SIZE,
        "chunks_grid": [CHUNKS_N, CHUNKS_N],
        "elev_range_m": [round(float(H.min()), 1), round(float(H.max()), 1)],
        "water_fraction_pct": round(float(data["water_mask"].mean() * 100.0), 2),
        "landmarks": registry,
        "main_river": MAIN_RIVER,
        "west_tributary": WEST_TRIBUTARY,
    }
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        np.save(os.path.join(out_dir, "dharagarh_v2_heightmap_512.npy"), H)
        with open(os.path.join(out_dir, "dharagarh_v2_survey_report.json"), "w") as f:
            json.dump(report, f, indent=2)
    return report


if __name__ == "__main__":
    d = build_heightfield(512)
    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "maps"))
    rep = verify_and_export(d, out)
    print(f"EXPORTED heightmap + report to {out} | range={rep['elev_range_m']}")
