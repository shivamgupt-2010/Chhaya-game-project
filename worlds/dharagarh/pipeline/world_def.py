#!/usr/bin/env python3
"""Dharagarh world definition — shared by terrain bake, prop generators, preview & Godot export.
Coordinates: X east, Z south, Y up, metres. North = -Z. Origin = banyan square.

Layout (v2, "wide terrace" design):
  * A broad sloping city terrace (26-36 m half-width) holds the approach, gate, avenue, square,
    plaza and the carved archive bay.  Buildings sit ON the terrace (no pits / trench walls).
  * West of the terrace a rocky ridge rises (carved mountain-city), east it falls into a sandy wadi
    and rises again into far eastern hills.
  * North of the archive a mountain massif rises; the archive is cut into its foot.
  * The approach is a natural ridge/crest carrying the road south from the gate.
  * NW of the archive a canyon pass drops to Lake Dharagarh.
"""
import numpy as np
from scipy.ndimage import gaussian_filter

CORE_X = (-200.0, 200.0)
CORE_Z = (-200.0, 180.0)       # south is +
FAR = 1300.0
WATER_Y = 0.6
LAKE = (-150.0, -290.0, 78.0)  # x, z, radius
LAKE_BED = -5.5

# ---------------------------------------------------------------- layout constants
GATE_Z = 118.0
GATE_Y = 5.8
GATE_HALF = 4.6           # clear opening half width
AVE_Z0, AVE_Z1 = 2.0, 110.0
AVE_Y0, AVE_Y1 = 2.6, 5.8
SQUARE = (0.0, -8.0, 18.0, 2.4)      # x, z, radius, y
PLAZA = (0.0, -64.0, 18.0, 2.4)
ARCHIVE = dict(x0=-20.0, x1=20.0, z0=-120.0, z1=-84.0, y=2.4, h=9.5)
ARCHIVE_BACK_Z = -119.5
COURT_W = (-26.0, 60.0, 8.5, 6.5, 4.32)   # cx, cz, half_x, half_z, y
COURT_E = (26.0, 50.0, 8.5, 6.5, 4.02)
HOUSE_W = dict(x0=-26.0, x1=-17.0, z0=27.0, z1=35.0, y=3.46)     # notebook house (door on x1, z=31)
SHELTER_E = dict(x0=16.0, x1=24.0, z0=14.0, z1=21.0, y=3.06)     # Devan's shelter (door on x0, z=17.5)
PASSAGE = dict(x0=-43.0, x1=-20.0, z0=-113.0, z1=-107.0, y=2.4)
STATUE = (0.0, -37.0, 2.4)
SPAWN = (0.0, 162.0)
WELLS = [(-29.5, 58.5, 4.32), (22.0, 47.5, 4.02), (14.5, 2.5, 2.4)]
BANYAN = (-10.5, -12.0, 2.4)
BANYAN2 = (9.0, 48.0, 3.95)
PASS_A = (-48.0, -124.0)
PASS_B = (-150.0, -280.0)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def terrace_shape(h, step, flat=0.36, sharp=0.80):
    """Quantise a height field into cliff benches (flat treads + steep risers) with smooth steps."""
    q = h / step
    f = q - np.floor(q)
    s = smoothstep(flat, sharp, f)
    return (np.floor(q) + s) * step

def lerp(a, b, t):
    return a + (b - a) * t

# ---------------------------------------------------------------- noise
_rng = np.random.default_rng(7)
_NGRID = 256
_NOISE = gaussian_filter(_rng.standard_normal((_NGRID, _NGRID)), 1.2, mode="wrap")
_NOISE = (_NOISE - _NOISE.mean()) / _NOISE.std()

def value_noise(x, z, scale, seed=0):
    """Smooth periodic-ish noise sampled at world (x,z)."""
    u = (np.asarray(x) / scale * 3.1 + seed * 37.0) % _NGRID
    v = (np.asarray(z) / scale * 3.1 + seed * 91.0) % _NGRID
    x0 = np.floor(u).astype(int) % _NGRID; z0 = np.floor(v).astype(int) % _NGRID
    x1 = (x0 + 1) % _NGRID; z1 = (z0 + 1) % _NGRID
    fu = u - np.floor(u); fv = v - np.floor(v)
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    a = _NOISE[z0, x0] * (1 - fu) + _NOISE[z0, x1] * fu
    b = _NOISE[z1, x0] * (1 - fu) + _NOISE[z1, x1] * fu
    return a * (1 - fv) + b * fv

def fbm(x, z, scale=120.0, octaves=4, seed=0.0):
    tot = 0.0; amp = 1.0; norm = 0.0; s = scale
    for o in range(octaves):
        tot = tot + amp * value_noise(x, z, s, seed + o * 3.0)
        norm += amp; amp *= 0.5; s *= 0.5
    return tot / norm

def ridged(x, z, scale=150.0, octaves=3, seed=0.0):
    tot = 0.0; amp = 1.0; norm = 0.0; s = scale
    for o in range(octaves):
        n = 1.0 - np.abs(value_noise(x, z, s, seed + o * 5.0))
        tot = tot + amp * n * n
        norm += amp; amp *= 0.5; s *= 0.5
    return tot / norm

def avenue_y(z):
    z = np.asarray(z, dtype=np.float64)
    return lerp(AVE_Y0, AVE_Y1, np.clip((z - AVE_Z0) / (AVE_Z1 - AVE_Z0), 0, 1))

def approach_y(z):
    """South approach ridge crest: gate terrace 5.8 -> 4.9 at z=176 -> plain 0.7 at z=240."""
    z = np.asarray(z, dtype=np.float64)
    return 5.8 - 0.9 * smoothstep(126.5, 176.0, z) - 4.2 * smoothstep(176.0, 242.0, z)

def axis_y(z):
    """Terrace height along the city axis."""
    z = np.asarray(z, dtype=np.float64)
    y = np.full(z.shape, 2.4)
    m = (z > 2.0) & (z <= 110.0)
    y = np.where(m, avenue_y(z), y)
    m = (z > 110.0) & (z <= 126.5)
    y = np.where(m, GATE_Y, y)
    m = z > 126.5
    y = np.where(m, approach_y(z), y)
    return y

# ---------------------------------------------------------------- DEM
def load_dem_grid():
    """SRTM N26E070 crop around Kuldhara -> normalised +/-3 m array at 512x512 (for bilinear sample)."""
    import os, gzip
    p = "/storage/emulated/0/DHARAGARH/assets/heightmaps/N26E070.hgt"
    if not os.path.exists(p):
        with gzip.open(p + ".gz", "rb") as f, open(p, "wb") as o:
            o.write(f.read())
    h = np.fromfile(p, dtype=">i2").reshape(3601, 3601).astype(np.float32)
    lat_c, lon_c = 26.836, 70.722
    dlat, dlon = 0.0117, 0.0130   # ~1300 m half extents
    r0 = int(round((27.0 - (lat_c + dlat)) * 3600)); r1 = int(round((27.0 - (lat_c - dlat)) * 3600))
    c0 = int(round((lon_c - dlon - 70.0) * 3600)); c1 = int(round((lon_c + dlon - 70.0) * 3600))
    crop = h[r0:r1, c0:c1].astype(np.float64)
    crop = crop - crop.mean()
    crop = crop * 0.14  # -> +-3 m
    crop = gaussian_filter(crop, 0.8)
    return crop

_dem = None
def dem_at(x, z):
    """Bilinear sample of the normalised SRTM crop. x east (+), z south (+), [-1300,1300]."""
    global _dem
    if _dem is None:
        _dem = load_dem_grid()
    H, W = _dem.shape
    u = np.clip((np.asarray(x) + FAR) / (2 * FAR), 0, 0.999999) * (W - 1)
    v = np.clip((np.asarray(z) + FAR) / (2 * FAR), 0, 0.999999) * (H - 1)
    x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int)
    fu = u - x0; fv = v - y0
    a = _dem[y0, x0] * (1 - fu) + _dem[y0, x0 + 1] * fu
    b = _dem[y0 + 1, x0] * (1 - fu) + _dem[y0 + 1, x0 + 1] * fu
    return a * (1 - fv) + b * fv

# ---------------------------------------------------------------- corridor / masks
def rect_sdf(x, z, x0, x1, z0, z1):
    """Signed distance outside axis-aligned rect (negative inside, approx)."""
    cx = (x0 + x1) / 2; cz = (z0 + z1) / 2
    hx = (x1 - x0) / 2; hz = (z1 - z0) / 2
    dx = np.abs(x - cx) - hx; dz = np.abs(z - cz) - hz
    out = np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dz, 0) ** 2)
    inn = np.minimum(np.maximum(dx, dz), 0)
    return out + inn

def terrace_hw(z):
    """Half-width of the flat city terrace along the axis."""
    z = np.asarray(z, dtype=np.float64)
    hw = lerp(26.0, 36.0, smoothstep(-4.0, 12.0, z))       # squares / archive 26, avenue 36
    hw = lerp(hw, 18.0, smoothstep(100.0, 112.0, z))       # gate terrace
    hw = lerp(hw, 13.5, smoothstep(128.0, 152.0, z))       # approach crest
    hw = lerp(hw, 10.5, smoothstep(150.0, 178.0, z))
    hw = lerp(hw, 2.0, smoothstep(176.0, 252.0, z))        # crest dies out
    return hw

def mountain_foot(ax):
    """Z of the north mountain foot line; wraps forward (south) at the sides of the archive bay."""
    return -122.5 + 31.0 * smoothstep(21.5, 48.0, ax)

def corridor_distance(x, z):
    """Distance from walkable path boundary (negative = inside path)."""
    x = np.asarray(x); z = np.asarray(z)
    d = np.full(x.shape, 999.0)
    # approach ridge (south of gate)
    m = z > 127.0
    d = np.where(m, np.minimum(d, np.abs(x) - 6.0 - np.minimum(np.maximum(z - 128.0, 0) / 6.0, 90) * 0.03), d)
    # gate terrace
    m = (z > 108.0) & (z <= 127.0)
    d = np.where(m, np.minimum(d, np.abs(x) - 10.5), d)
    # avenue (paved street)
    m = (z > -2.0) & (z <= 108.0)
    d = np.where(m, np.minimum(d, np.abs(x) - 6.6), d)
    # square
    d = np.minimum(d, np.sqrt(x * x + (z - SQUARE[1]) ** 2) - (SQUARE[2] + 0.3))
    # connector square->plaza
    m = (z > -48.0) & (z < -20.0)
    d = np.where(m, np.minimum(d, np.abs(x) - 11.0), d)
    # statue pad widening
    d = np.minimum(d, np.sqrt(x * x + (z - STATUE[1]) ** 2) - 9.0)
    # plaza
    d = np.minimum(d, np.sqrt(x * x + (z - PLAZA[1]) ** 2) - (PLAZA[2] + 0.3))
    # archive bay interior
    in_arch = (x > -20.5) & (x < 20.5) & (z > -121.0) & (z < -84.0)
    d = np.where(in_arch, np.minimum(d, -2.0 + np.minimum(np.abs(x) - 20.0, -121.0 - z)), d)
    # passage cut
    d = np.minimum(d, rect_sdf(x, z, PASSAGE["x0"] - 0.3, PASSAGE["x1"], PASSAGE["z0"] - 0.2, PASSAGE["z1"] + 0.2))
    # short links avenue -> courtyards
    d = np.minimum(d, rect_sdf(x, z, -17.5, -6.0, 57.0, 62.0))
    d = np.minimum(d, rect_sdf(x, z, 6.0, 17.5, 47.5, 51.5))
    return d

PADS = [
    # x0, x1, z0, z1, y, blend
    (COURT_W[0] - COURT_W[2], COURT_W[0] + COURT_W[2], COURT_W[1] - COURT_W[3], COURT_W[1] + COURT_W[3], COURT_W[4], 6.0),
    (COURT_E[0] - COURT_E[2], COURT_E[0] + COURT_E[2], COURT_E[1] - COURT_E[3], COURT_E[1] + COURT_E[3], COURT_E[4], 6.0),
    (HOUSE_W["x0"], HOUSE_W["x1"], HOUSE_W["z0"], HOUSE_W["z1"], HOUSE_W["y"], 4.5),
    (SHELTER_E["x0"], SHELTER_E["x1"], SHELTER_E["z0"], SHELTER_E["z1"], SHELTER_E["y"], 4.5),
    (PASSAGE["x0"], PASSAGE["x1"], PASSAGE["z0"], PASSAGE["z1"], PASSAGE["y"], 3.0),
]

# ---------------------------------------------------------------- landform parts
def base_terrain(x, z):
    x = np.asarray(x); z = np.asarray(z)
    return dem_at(x, z) * 0.9 + 2.1 + 2.3 * fbm(x, z, 250.0, 3, 1.0) + 2.8 * fbm(x, z, 95.0, 3, 3.0)

def west_ridge(x, z, hw):
    """Rocky ridge rising west of the terrace."""
    dw = np.maximum(-x - hw, 0.0)
    wz = smoothstep(-104.0, -78.0, z) * (1.0 - smoothstep(150.0, 196.0, z))
    shape = smoothstep(0.0, 26.0, dw)
    hill = 12.0 + 13.0 * ridged(x, z, 105.0, 3, 4.0) + 3.5 * fbm(x, z, 30.0, 2, 9.0)
    # eroded sandstone ledges so the ridge silhouettes read as layered rock rather than smooth lumps
    wob = 2.2 * fbm(x, z, 34.0, 2, 21.0)
    hill = lerp(hill, terrace_shape(hill + wob, 5.8, 0.50, 0.88) - wob * 0.55, 0.15)
    # rocky terraces: ledges every ~7 m of rise
    led = 0.9 * np.sin(dw * 0.55 + 2.0 * fbm(x, z, 40.0, 2, 15.0))
    return wz * (shape * (hill + led) + np.minimum(0.16 * np.maximum(dw - 26.0, 0.0), 16.0))

def east_flank(x, z, hw):
    """Sandy wadi east of the terrace, rising into eastern hills."""
    de = np.maximum(x - hw, 0.0)
    ez = smoothstep(-100.0, -66.0, z) * (1.0 - smoothstep(172.0, 205.0, z))
    wadi = -4.4 * smoothstep(0.0, 34.0, de)
    hills = smoothstep(46.0, 100.0, de) * (14.0 + 15.0 * ridged(x, z, 125.0, 3, 6.0) + 4.0 * fbm(x, z, 38.0, 2, 8.0))
    return ez * (wadi + hills)

def mountain_north(x, z):
    """North massif carved around the archive; foot wraps forward at the sides."""
    x = np.asarray(x); z = np.asarray(z)
    ax = np.abs(x)
    d = mountain_foot(ax) - z
    dm = np.maximum(d, 0.0)
    t = np.clip(dm / 135.0, 0.0, 1.0)
    prof = 84.0 * t ** 0.85
    rid = ridged(x, z, 150.0, 3, 1.0)
    rid2 = ridged(x, z, 55.0, 2, 6.0)
    gully = ridged(x, z, 34.0, 3, 17.0)
    ramp = smoothstep(0.0, 9.0, dm)
    h = prof * (0.60 + 0.44 * rid + 0.16 * rid2)
    h += (fbm(x, z, 36.0, 3, 11.0) * 5.0 + 2.6 * np.sin(dm * 0.16 + rid * 6.0)) * ramp * smoothstep(0.0, 40.0, dm)
    # erosion gullies + rock benches carved into the face: breaks the smooth clay-cone silhouette into strata and ribs
    h += ramp * smoothstep(5.0, 80.0, dm) * (7.0 * (gully - 0.42) + 3.4 * fbm(x, z, 19.0, 3, 19.0))
    h += ramp * 3.6 * fbm(x, z, 24.0, 2, 13.0)
    # stratified sandstone cliffs: hard cap / soft recess benches whose contour wanders with noise;
    # mixed in only on the steeper mid faces so ridges stay crisp while the face gains readable ledges
    wob = 3.4 * fbm(x, z, 46.0, 2, 23.0)
    benched = terrace_shape(h + wob, 7.5, 0.32, 0.80) - wob * 0.5
    bk = ramp * smoothstep(14.0, 52.0, dm) * (0.55 + 0.30 * smoothstep(0.15, 0.6, rid2)) * (0.40 + 0.60 * smoothstep(0.12, 0.55, rid))
    h = lerp(h, benched, np.clip(bk, 0.0, 0.58))
    # talus / scree apron fanning out from the cliff foot
    h += ramp * (1.0 - smoothstep(8.0, 44.0, dm)) * (2.6 * fbm(x, z, 26.0, 3, 29.0) + 1.4)
    return h

def far_hills(x, z):
    """Distant ranges + dunes beyond the core; keeps core clean."""
    x = np.asarray(x); z = np.asarray(z)
    r = np.maximum(np.abs(x) - 215.0, 0.0) + np.maximum(np.abs(z + 10.0) - 205.0, 0.0)
    f1 = smoothstep(40.0, 460.0, r)
    f2 = smoothstep(420.0, 1050.0, r)
    northness = smoothstep(170.0, -380.0, z)
    ridges = ridged(x, z, 520.0, 3, 21.0)
    med = ridged(x, z, 210.0, 2, 23.0)
    rng2 = fbm(x, z, 330.0, 2, 27.0)
    hN = 22.0 + 70.0 * ridges + 18.0 * med + 14.0 * rng2
    hS = 6.0 + 24.0 * fbm(x, z, 300.0, 3, 31.0) + 10.0 * med
    # distant backbone: broad ridged massifs blended with rolling ranges (no needle cones on the horizon)
    far2 = 0.52 * ridged(x, z, 820.0, 2, 33.0) + 0.48 * (0.5 + 0.5 * fbm(x, z, 480.0, 2, 35.0))
    h = f1 * lerp(hS, hN, northness) + f2 * 46.0 * far2
    # eroded ribs / scree breaks on the distant ranges so they don't read as smooth dunes
    h += f1 * smoothstep(90.0, 480.0, r) * (11.0 * (ridged(x, z, 125.0, 3, 37.0) - 0.42) + 4.2 * fbm(x, z, 62.0, 2, 41.0))
    # mesa / strata benches: wide 16 m benches with noisy contour lines, strongest on the far ranges
    wob = 6.0 * fbm(x, z, 380.0, 2, 39.0)
    hb = terrace_shape(h + wob, 16.0, 0.40, 0.84) - wob * 0.5
    h = lerp(h, hb, np.clip(f1 * 0.55 + f2 * 0.25, 0.0, 0.58))
    return np.minimum(h, 165.0)

def pass_mask(x, z):
    """Valley pass from NW of the archive down to the lake (weight, t along pass, distance)."""
    x = np.asarray(x); z = np.asarray(z)
    ax, az = PASS_A; bx, bz = PASS_B
    dx, dz = bx - ax, bz - az
    t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
    px = ax + dx * t; pz = az + dz * t
    dist = np.sqrt((x - px) ** 2 + (z - pz) ** 2)
    w = lerp(15.0, 44.0, smoothstep(0.45, 1.0, t))
    wt = 1.0 - smoothstep(w, w + 36.0, dist + 5.0 * fbm(x, z, 55.0, 2, 19.0))
    return wt, t, dist

def lake_r(x, z):
    lx, lz, _lr = LAKE
    return np.sqrt((x - lx) ** 2 + (z - lz) ** 2)

def carve_water(x, z, h):
    """Canyon pass + Lake Dharagarh bowl carved into the surrounding land."""
    x = np.asarray(x); z = np.asarray(z)
    w_pass, t, _dist = pass_mask(x, z)
    floor = lerp(3.8, -2.2, smoothstep(0.0, 0.92, t)) + 1.4 * fbm(x, z, 42.0, 2, 14.0)
    wp = w_pass * smoothstep(0.0, 0.09, t)
    h = lerp(h, floor, wp * 0.93)
    _lx, _lz, lr = LAKE
    r = lake_r(x, z)
    bowl = LAKE_BED + 0.9 * smoothstep(0.0, 0.55 * lr, r) + 7.9 * smoothstep(0.86 * lr, 1.10 * lr, r)
    wl = 1.0 - smoothstep(1.02 * lr, 1.46 * lr, r + 6.0 * fbm(x, z, 70.0, 2, 29.0))
    h = lerp(h, bowl, wl)
    # rim: keep land around the lake above the waterline
    rim = smoothstep(0.98 * lr, 1.20 * lr, r) * (1.0 - smoothstep(1.45 * lr, 2.3 * lr, r))
    h = lerp(h, np.maximum(h, 2.6 + 0.035 * (r - lr)) + 1.2 * fbm(x, z, 60.0, 2, 39.0), rim * 0.85)
    return h

def height(x, z, detail=True):
    """Final terrain height (m) at world (x, z). Works on numpy arrays."""
    x = np.asarray(x, dtype=np.float64); z = np.asarray(z, dtype=np.float64)
    ax = np.abs(x)
    hw = terrace_hw(z)
    h = base_terrain(x, z)
    h = h + west_ridge(x, z, hw) + east_flank(x, z, hw)
    h = h + mountain_north(x, z) + far_hills(x, z)
    h = carve_water(x, z, h)
    # city terrace
    delta = ax - hw
    foot = mountain_foot(ax)
    w_long = smoothstep(-0.5, 4.5, z - foot) * (1.0 - smoothstep(178.0, 216.0, z))
    w = (1.0 - smoothstep(0.0, 9.0, delta)) * w_long
    ty = axis_y(z) + 0.10 * smoothstep(6.0, 28.0, ax) + 0.05 * fbm(x, z, 12.0, 2, 5.0)
    h = lerp(h, ty, w)
    # local pads
    for (x0, x1, z0, z1, py, blend) in PADS:
        sd = rect_sdf(x, z, x0, x1, z0, z1)
        h = lerp(h, py, 1.0 - smoothstep(0.0, blend, sd))
    if detail:
        dmask = 1.0 - 0.9 * w
        h = h + dmask * (0.30 * fbm(x, z, 17.0, 3, 17.0) + 0.10 * fbm(x, z, 4.6, 2, 23.0))
    return h

def normal_at(x, z, eps=0.7):
    hx = (height(x + eps, z, False) - height(x - eps, z, False)) / (2 * eps)
    hz = (height(x, z + eps, False) - height(x, z - eps, False)) / (2 * eps)
    n = np.stack([-hx, np.ones_like(hx), -hz], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)

def ground_y(x, z):
    return float(height(np.array([x]), np.array([z]))[0])

def terrace_mask(x, z):
    ax = np.abs(np.asarray(x, float)); z = np.asarray(z, float)
    w = (1.0 - smoothstep(0.0, 9.0, ax - terrace_hw(z))) * smoothstep(-0.5, 4.5, z - mountain_foot(ax)) * (1.0 - smoothstep(178.0, 216.0, z))
    return w

if __name__ == "__main__":
    for nm, (x, z) in {"spawn": SPAWN, "gate": (0, 118), "ave_mid": (0, 56), "square": (0, -8), "statue": (STATUE[0], STATUE[1]),
                       "plaza": (0, -64), "archive": (0, -100), "archive_back": (0, -119),
                       "mountain": (0, -160), "mountain_n": (0, -200),
                       "ave_edge_w": (-30, 56), "ave_edge_e": (30, 56), "wadi_e": (55, 56), "ridge_w": (-70, 56),
                       "court_w": (COURT_W[0], COURT_W[1]), "court_e": (COURT_E[0], COURT_E[1]),
                       "house_w": (-21, 31), "shelter": (20, 17.5), "passage": (-34, -110),
                       "pass_mid": (-95, -200), "overlook": (-104, -212), "lake": (LAKE[0], LAKE[1]),
                       "lake_edge": (-150, -212), "plain_sw": (-120, 120), "plain_se": (120, 130)}.items():
        print(f"{nm:13s} ({x:7.1f},{z:7.1f}) y={ground_y(x, z):7.2f}")
