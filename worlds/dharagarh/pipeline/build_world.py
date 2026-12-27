#!/usr/bin/env python3
"""Assemble Dharagarh world layout -> assets/world.json (shared by preview + Godot export)."""
import os, sys, json, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def as W

ROOT = "/storage/emulated/0/DHARAGARH"
rng = random.Random(2026)

props = []
lights = []
zones = []

def gy(x, z):
    return round(W.ground_y(x, z), 2)

def P(model, x, z, y=None, ry=0.0, s=1.0, zone="", tag="", yoff=0.0, collide=None):
    if y is None:
        y = gy(x, z)
    d = dict(model=model, pos=[round(x, 2), round(y + yoff, 2), round(z, 2)], ry=round(ry, 3), s=s, zone=zone)
    if tag: d["tag"] = tag
    if collide: d["collide"] = collide
    props.append(d)
    return d

def L(x, y, z, color="#ff9a4a", intensity=14.0, dist=15.0, kind="brazier", flicker=1.0):
    lights.append(dict(pos=[round(x, 2), round(y, 2), round(z, 2)], color=color, intensity=intensity, dist=dist, kind=kind, flicker=flicker))

def brazier(x, z, y=None, zone="", s=1.0, light=True, intensity=16.0, dist=16.0):
    if y is None: y = gy(x, z)
    P("brazier", x, z, y=y, ry=rng.uniform(0, 6.28), s=s, zone=zone, tag="brazier")
    if light:
        L(x, y + 1.55 * s, z, "#ff9a4a", intensity, dist)

# ============================================================ Z0 ARRIVAL
Z0 = "Z0"
P("gate", 0, W.GATE_Z, y=W.GATE_Y, ry=0, zone=Z0, tag="gate")
for sx in (-1, 1):
    P("stele", sx * 6.6, 125.6, y=W.GATE_Y, ry=0.0, zone=Z0)
    brazier(sx * 5.9, 124.4, y=W.GATE_Y, zone=Z0, intensity=18, dist=17)
    P("boulder_a", sx * 12.5, 133.5, ry=rng.uniform(0, 6.28), s=1.1, zone=Z0)
    P("boulder_b", sx * 10.5, 146.0, ry=rng.uniform(0, 6.28), s=1.0, zone=Z0)
    P("boulder_c", sx * 9.5, 157.0, ry=rng.uniform(0, 6.28), s=1.2, zone=Z0)
    P("snag", sx * 11.5, 152.5, ry=rng.uniform(0, 6.28), s=1.05, zone=Z0)
    P("khejri", sx * 15.5, 141.0, ry=rng.uniform(0, 6.28), s=rng.uniform(0.95, 1.15), zone=Z0)
    P("khejri", sx * 14.0, 165.0, ry=rng.uniform(0, 6.28), s=rng.uniform(0.9, 1.1), zone=Z0)
    P("pots", sx * 6.4, 159.5, ry=rng.uniform(0, 6.28), s=0.9, zone=Z0)
P("ruin_arch", -9.6, 137.0, ry=0.35, s=1.0, zone=Z0)
P("ruin_arch", 9.8, 149.0, ry=-0.3, s=0.92, zone=Z0)
P("pillar_ruin", -8.2, 131.5, ry=0.2, zone=Z0)
P("pillar_ruin", 8.4, 131.0, ry=-0.4, s=0.85, zone=Z0)
P("acacia_b", -18.0, 155.0, ry=1.2, s=1.05, zone=Z0)
P("acacia_b", 18.5, 136.0, ry=2.4, s=0.95, zone=Z0)
# wayside shrine, ruined stair and a doorframe of a long-gone gatehouse
P("shrine", 11.8, 128.6, y=W.GATE_Y - 0.15, ry=-0.62, zone=Z0)
P("stair_ruin", -14.2, 143.0, ry=0.95, s=1.05, zone=Z0)
P("door_frame", 8.6, 145.2, ry=-0.42, s=0.95, zone=Z0)
P("ivy", -6.9, 138.0, ry=0.3, zone=Z0)
P("ivy", 7.4, 149.7, ry=-0.3, zone=Z0)
P("khejri", 13.5, 125.0, ry=0.8, s=0.9, zone=Z0)

# ============================================================ Z1 AVENUE
Z1 = "Z1"
stall_models = ["stall_red", "stall_ochre", "stall_indigo"]
stall_z = [26, 36, 47, 58, 69, 80, 91, 101]
for i, z in enumerate(stall_z):
    side = -1 if i % 2 == 0 else 1
    x = side * 5.45
    y = float(W.avenue_y(z))
    P(stall_models[i % 3], x, z, y=y, ry=(-math.pi / 2 if side < 0 else math.pi / 2), s=1.0, zone=Z1, tag="stall")
    P("pots", x + side * 0.2, z + 1.9, y=y, ry=rng.uniform(0, 6.28), s=0.85, zone=Z1)
    if i % 2 == 0:
        P("pots", x - side * 0.1, z - 1.8, y=y, ry=rng.uniform(0, 6.28), s=0.75, zone=Z1)
for z in (18, 42, 64, 88, 106):
    y = float(W.avenue_y(z))
    for side in (-1, 1):
        if (z + side) % 3 == 0:
            P("pillar_ruin", side * 6.25, z, y=y, ry=rng.uniform(-0.2, 0.2), s=rng.uniform(0.8, 1.0), zone=Z1)
for z in (22, 52, 74, 97):
    y = float(W.avenue_y(z))
    for side in (-1, 1):
        if rng.random() < 0.75:
            brazier(side * 5.9, z, y=y, zone=Z1, intensity=13, dist=13)
for z in (14, 62, 104):
    y = float(W.avenue_y(z))
    P("stele", -6.2, z, y=y, ry=math.pi / 2, zone=Z1)
    P("stele", 6.2, z + 4, y=float(W.avenue_y(z + 4)), ry=-math.pi / 2, zone=Z1)
# trees on the shelf edges overlooking the avenue
for (x, z, mdl, s) in [(-10.5, 24, "khejri", 1.0), (10.5, 32, "acacia_b", 0.95), (-10.0, 70, "acacia_b", 1.0), (10.5, 84, "khejri", 1.1),
                       (-11.0, 96, "khejri", 0.9), (11.0, 14, "khejri", 0.95), (12.0, 60, "snag", 1.0), (-12.0, 44, "snag", 0.9),
                       (10.0, 108, "khejri", 1.0), (-10.5, 10, "acacia_b", 0.9)]:
    P(mdl, x, z, ry=rng.uniform(0, 6.28), s=s, zone=Z1)
# courtyards
P("court_wall", W.COURT_W[0], W.COURT_W[1], y=W.COURT_W[4], ry=0.0, zone=Z1, tag="court_w")
P("well", -29.5, 58.5, y=W.COURT_W[4], ry=0.4, zone=Z1, tag="well")
P("court_wall", W.COURT_E[0], W.COURT_E[1], y=W.COURT_E[4], ry=math.pi, zone=Z1, tag="court_e")
P("well", 22.0, 47.5, y=W.COURT_E[4], ry=1.1, zone=Z1, tag="well")
for (x, z, y, ry, mdl) in [(-22.5, 64.5, W.COURT_W[4], 2.6, "stall_ochre"), (-31.0, 54.6, W.COURT_W[4], 0.4, "stall_red"),
                           (30.5, 54.0, W.COURT_E[4], -2.4, "stall_indigo"), (21.0, 44.6, W.COURT_E[4], 0.2, "stall_ochre")]:
    P(mdl, x, z, y=y, ry=ry, zone=Z1)
for (x, z, y) in [(-19.5, 55.5, W.COURT_W[4]), (-33.0, 64.0, W.COURT_W[4]), (18.6, 53.5, W.COURT_E[4]), (33.2, 46.0, W.COURT_E[4])]:
    P("pots", x, z, y=y, ry=rng.uniform(0, 6.28), s=0.9, zone=Z1)
brazier(-24.5, 57.0, y=W.COURT_W[4], zone=Z1, intensity=14, dist=14)
brazier(27.5, 48.5, y=W.COURT_E[4], zone=Z1, intensity=14, dist=14)
P("stele", -33.2, 57.0, y=W.COURT_W[4], ry=math.pi / 2, zone=Z1)
P("stele", 33.2, 50.5, y=W.COURT_E[4], ry=-math.pi / 2, zone=Z1)
# notebook house + shelter
P("house_w", -21.5, 31.0, y=W.HOUSE_W["y"], ry=0.0, zone=Z1, tag="notebook_house")
P("shelter_e", 20.0, 17.5, y=W.SHELTER_E["y"], ry=0.0, zone=Z1, tag="devan_shelter")
P("pots", -16.0, 33.6, y=W.HOUSE_W["y"], ry=0.6, s=0.9, zone=Z1)
P("pots", 15.2, 19.6, y=W.SHELTER_E["y"], ry=2.1, s=0.85, zone=Z1)
P("khejri", -30.5, 38.0, ry=0.7, s=1.05, zone=Z1)
P("khejri", 27.0, 26.0, ry=2.2, s=0.95, zone=Z1)
P("bush_big", -15.5, 25.0, ry=0.3, s=1.0, zone=Z1)
P("bush_big", 14.5, 26.5, ry=1.3, s=1.1, zone=Z1)
# courtyard dressing: creepers rooted on the abandoned masonry + a wayside shrine
P("ivy", W.COURT_W[0] + 8.62, 56.1, y=W.COURT_W[4], ry=math.pi / 2, zone=Z1, s=1.15)
P("ivy", W.COURT_W[0] + 8.62, 63.7, y=W.COURT_W[4], ry=math.pi / 2, zone=Z1, s=0.95)
P("ivy", W.COURT_W[0] - 5.5, 60.0 + 6.62, y=W.COURT_W[4], ry=0.0, zone=Z1, s=1.0)
P("ivy", W.COURT_E[0] - 8.62, 53.6, y=W.COURT_E[4], ry=-math.pi / 2, zone=Z1, s=1.1)
P("ivy", W.COURT_E[0] - 8.62, 46.3, y=W.COURT_E[4], ry=-math.pi / 2, zone=Z1, s=0.9)
P("ivy", W.COURT_E[0] + 4.0, 50.0 - 6.62, y=W.COURT_E[4], ry=math.pi, zone=Z1, s=1.0)
P("shrine", W.COURT_W[0] - 5.6, 60.0 + 4.4, y=W.COURT_W[4], ry=0.35, zone=Z1, s=0.72)
# along the avenue: ruined stair, orphaned carved doorframes, half-buried step slabs
P("stair_ruin", -10.2, 90.5, ry=math.pi / 2, s=1.0, zone=Z1)
P("stair_ruin", 11.8, 62.0, ry=-math.pi / 2, s=0.9, zone=Z1)
P("door_frame", 9.4, 76.5, ry=-math.pi / 2, s=0.92, zone=Z1)
P("door_frame", -9.0, 39.0, ry=math.pi / 2, s=0.9, zone=Z1)
P("ivy", -9.2, 39.0, ry=math.pi / 2, zone=Z1, s=1.1)
P("ivy", -23.4, 35.05, y=W.HOUSE_W["y"], ry=0.0, zone=Z1, s=1.0)
P("ivy", -26.0, 33.0, y=W.HOUSE_W["y"], ry=-math.pi / 2, zone=Z1, s=1.05)

# ============================================================ Z2 BANYAN SQUARE
Z2 = "Z2"
SQY = W.SQUARE[3]
P("banyan", W.BANYAN[0], W.BANYAN[1], y=SQY, ry=0.6, s=1.0, zone=Z2, tag="banyan")
P("well", 14.5, 2.5, y=SQY, ry=2.0, zone=Z2, tag="well")
for (x, z, ry, mdl) in [(10.5, -19.5, -2.2, "stall_red"), (-11.5, 1.5, 1.2, "stall_indigo"), (11.0, -3.5, -1.5, "stall_ochre"),
                        (-9.0, -22.5, 0.7, "stall_ochre"), (2.5, 5.5, 3.0, "stall_red")]:
    P(mdl, x, z, y=SQY, ry=ry, zone=Z2)
for (x, z) in [(8.6, -17.6), (-13.4, 3.4), (13.4, -5.4), (-7.0, -20.6), (4.6, 3.6)]:
    P("pots", x, z, y=SQY, ry=rng.uniform(0, 6.28), s=0.9, zone=Z2)
for (x, z) in [(-5.5, -6.0), (5.5, -10.5), (0.0, -21.5), (-13.0, -14.0), (13.5, -14.5)]:
    brazier(x, z, y=SQY, zone=Z2, intensity=15, dist=15)
P("stele", -14.5, -3.5, y=SQY, ry=1.2, zone=Z2)
P("stele", 12.5, -16.0, y=SQY, ry=-0.9, zone=Z2)
P("stele", 5.0, 2.0, y=SQY, ry=2.6, zone=Z2)
for (x, z, s) in [(-16.5, 5.5, 1.0), (16.0, 5.0, 1.1), (-15.5, -21.0, 0.9), (16.0, -22.0, 1.0)]:
    P("boulder_b", x, z, y=SQY, ry=rng.uniform(0, 6.28), s=s, zone=Z2)
# statue on pedestal
P("pedestal", 0, W.STATUE[1], y=SQY, ry=0.0, zone=Z2, tag="statue_pedestal")
P("statue", 0, W.STATUE[1], y=SQY + 1.56, ry=0.0, s=1.0, zone=Z2, tag="statue")
# worn flagstone processional path from the square up to the statue dais (leads the eye to the focal point)
P("altar_path", 0, -20.0, y=SQY + 0.005, ry=0.0, zone=Z2)
brazier(-4.6, -33.2, y=SQY, zone=Z2, intensity=17, dist=16)
brazier(4.6, -33.2, y=SQY, zone=Z2, intensity=17, dist=16)
P("stele", -6.5, -41.5, y=SQY, ry=0.5, zone=Z2)
P("stele", 6.5, -41.5, y=SQY, ry=-0.5, zone=Z2)
P("khejri", -15.5, -27.0, ry=0.4, s=0.95, zone=Z2)
P("khejri", 15.5, -28.5, ry=1.9, s=1.0, zone=Z2)
P("stair_ruin", -16.4, -23.2, ry=0.6, s=0.95, zone=Z2)
P("shrine", 17.6, -12.5, ry=-math.pi / 2 + 0.15, s=0.78, zone=Z2)
P("ivy", -15.1, -24.1, ry=0.6 + math.pi / 2, zone=Z2, s=0.95)
P("door_frame", 11.2, -25.6, ry=-0.35, s=0.95, zone=Z2)

# ============================================================ Z3 SHRINE PLAZA
Z3 = "Z3"
PLY = W.PLAZA[3]
for (x, z, ry) in [(-7.2, -71.5, 0.25), (0.0, -76.5, 0.0), (7.2, -71.5, -0.25)]:
    P("pedestal", x, z, y=PLY, ry=ry, s=0.72, zone=Z3, tag="guardian_pedestal")
    P("statue", x, z, y=PLY + 1.56 * 0.72, ry=ry, s=1.12, zone=Z3, tag="guardian")
for (x, z) in [(-8.5, -57.0), (8.5, -57.0), (-9.5, -69.5), (9.5, -69.5), (0.0, -80.5)]:
    brazier(x, z, y=PLY, zone=Z3, intensity=17, dist=16)
for (x, z, ry) in [(-12.5, -64.0, 1.57), (12.5, -64.0, -1.57), (-11.5, -51.5, 0.9), (11.5, -51.5, -0.9)]:
    P("stele", x, z, y=PLY, ry=ry, zone=Z3)
for k in range(8):
    a = k * math.pi / 4 + math.pi / 8
    if abs(math.cos(a)) < 0.3 and math.sin(a) < 0:
        continue
    P("pillar_ruin", math.cos(a) * 15.5, -64 + math.sin(a) * 15.5, y=PLY, ry=rng.uniform(-0.2, 0.2), s=rng.uniform(0.85, 1.0), zone=Z3)
P("ruin_arch", -10.5, -49.5, y=PLY, ry=0.25, s=0.95, zone=Z3)
P("ruin_arch", 10.5, -49.5, y=PLY, ry=-0.25, s=0.95, zone=Z3)
P("khejri", -15.0, -53.0, ry=0.9, s=1.0, zone=Z3)
P("khejri", 15.0, -77.0, ry=2.3, s=1.05, zone=Z3)
P("bush_big", -13.5, -74.0, ry=0.4, s=1.1, zone=Z3)
P("bush_big", 13.5, -55.0, ry=1.4, s=1.0, zone=Z3)

# ============================================================ Z4 ROYAL ARCHIVE
Z4 = "Z4"
ARY = W.ARCHIVE["y"]
P("archive", 0, -102.0, y=ARY, ry=0.0, zone=Z4, tag="archive")
for (x, z) in [(-8.0, -96.0), (8.0, -96.0), (-8.0, -108.0), (8.0, -108.0)]:
    brazier(x, z, y=ARY + 0.12, zone=Z4, intensity=18, dist=17)
for (x, z, ry) in [(-15.5, -88.5, 0.0), (15.5, -88.5, 0.0), (-15.5, -94.0, 0.0), (15.5, -94.0, 0.0)]:
    P("stele", x, z, y=ARY + 0.12, ry=ry, zone=Z4)
for (x, z, s) in [(-7.5, -82.0, 1.05), (7.5, -82.0, 1.05), (-17.0, -82.5, 0.95), (17.0, -82.5, 0.95)]:
    P("pillar_ruin", x, z, y=ARY, ry=rng.uniform(-0.15, 0.15), s=s, zone=Z4)
P("pots", -17.5, -86.5, y=ARY, ry=0.5, s=1.0, zone=Z4)
P("pots", 17.5, -86.5, y=ARY, ry=2.5, s=1.0, zone=Z4)
P("bush_big", -18.5, -79.5, ry=0.2, s=1.0, zone=Z4)
P("bush_big", 18.5, -79.5, ry=1.2, s=1.0, zone=Z4)
# ancient banyan growing against the archive's west wall, creepers on the front pillars
P("banyan", -26.5, -106.5, ry=2.1, s=0.80, zone=Z4)
P("ivy", -5.0, -96.25, y=ARY + 0.1, ry=0.12, s=1.15, zone=Z4)
P("ivy", 16.0, -96.25, y=ARY + 0.1, ry=-0.15, s=1.0, zone=Z4)
P("ivy", -20.08, -106.0, y=ARY + 0.1, ry=-math.pi / 2, s=1.25, zone=Z4)
P("ivy", -20.08, -112.5, y=ARY + 0.1, ry=-math.pi / 2, s=0.95, zone=Z4)
# passage (false Devan)
P("passage", -31.5, -110.0, y=W.PASSAGE["y"], ry=0.0, zone="Z5", tag="passage")
brazier(-23.5, -108.3, y=W.PASSAGE["y"] + 0.1, zone="Z5", intensity=11, dist=11)
brazier(-39.5, -111.7, y=W.PASSAGE["y"] + 0.1, zone="Z5", intensity=11, dist=11)
L(-42.3, 4.3, -110.0, "#4fe6dc", 12.0, 13.0, kind="rune", flicker=0.4)
L(0.0, 6.7, -115.8, "#c8ff6a", 22.0, 20.0, kind="orb", flicker=0.6)

# ============================================================ Z6 LAKE VISTA
Z6 = "Z6"
lx, lz, lr = W.LAKE
# overlook shrine on the pass above the lake
ox, oz = -104.0, -212.0
oy = gy(ox, oz)
P("pillar_ruin", ox - 3.2, oz, y=oy, ry=0.3, s=1.0, zone=Z6)
P("pillar_ruin", ox + 3.2, oz, y=oy, ry=-0.2, s=0.9, zone=Z6)
P("stele", ox, oz - 2.0, y=oy, ry=math.pi, zone=Z6)
P("shrine", ox, oz - 4.8, ry=math.pi, s=0.85, zone=Z6)
P("ivy", ox - 3.9, oz, y=oy, ry=0.3, zone=Z6, s=1.05)
brazier(ox - 2.2, oz + 1.6, y=oy, zone=Z6, intensity=15, dist=15)
brazier(ox + 2.2, oz + 1.6, y=oy, zone=Z6, intensity=15, dist=15)
for (x, z, mdl, s) in [(-80, -170, "khejri", 1.0), (-120, -180, "acacia_b", 1.0), (-70, -150, "khejri", 0.9), (-160, -205, "acacia_b", 0.95), (-60, -135, "khejri", 0.9)]:
    if math.hypot(x - lx, z - lz) > lr * 1.05 and gy(x, z) > W.WATER_Y + 0.8:
        P(mdl, x, z, ry=rng.uniform(0, 6.28), s=s, zone=Z6)

# ============================================================ ZONES
zones = [
    dict(id="Z0", name="Arrival — The Approach", x=0, z=150, r=34, beat="A"),
    dict(id="Z1", name="The Avenue of Stalls", x=0, z=56, r=58, beat="A"),
    dict(id="Z2", name="Banyan Square", x=0, z=-8, r=22, beat="B"),
    dict(id="Z3", name="Shrine Plaza of the Three Guardians", x=0, z=-64, r=22, beat="B"),
    dict(id="Z4", name="Royal Archive of Dharanath", x=0, z=-102, r=22, beat="D"),
    dict(id="Z5", name="The False-Devan Passage", x=-31.5, z=-110, r=14, beat="E"),
    dict(id="Z6", name="Lake Dharagarh — The Exit", x=-130, z=-250, r=90, beat="F"),
]

# ============================================================ SCATTER
def scatter():
    """Location-driven dressing (not uniform random):
    - grass: dry tussocks hugging path edges, wall plinths, courtyard cracks, lake shore, pass
    - shrubs: thorny clumps on slopes and terrace shoulders
    - rocks: boulders sunk into the ground near slope breaks / bluffs
    - pebbles: small debris strewn along the walked path apron and courtyard feet
    """
    rng2 = np.random.default_rng(77)
    grass, shrubs, rocks, pebbles = [], [], [], []
    E = 0.8

    def slope_at(xs, zs):
        hx = (W.height(xs + E, zs) - W.height(xs - E, zs)) / (2 * E)
        hz = (W.height(xs, zs + E) - W.height(xs, zs - E)) / (2 * E)
        return np.sqrt(hx * hx + hz * hz)

    def clumps(xs, zs, s):
        # non-regular tussock noise so plants grow in patches, not an even sprinkle
        return 0.5 + 0.5 * np.sin(xs * s + np.sin(zs * s * 0.83 + 0.5) * 2.2) * np.sin(zs * s * 0.91 + 0.7)

    def footprints(xs, zs, gate=True):
        f = ((np.abs(xs + 21.5) < 5.4) & (np.abs(zs - 31) < 4.8)) | ((np.abs(xs - 20) < 4.9) & (np.abs(zs - 17.5) < 4.2)) | \
            ((np.abs(xs) < 20.6) & (zs < -83) & (zs > -121)) | ((xs > -44.5) & (xs < -19) & (np.abs(zs + 110) < 4.4))
        if gate:
            f |= (np.abs(xs) < 5.2) & (zs > 113) & (zs < 123)
        for (wx, wz, _wy) in W.WELLS:
            f |= np.sqrt((xs - wx) ** 2 + (zs - wz) ** 2) < 2.0
        return f

    lx, lz, lr = W.LAKE
    cw, ce = W.COURT_W, W.COURT_E
    # pass corridor to lake
    ax, az, bx, bz = -48.0, -124.0, -150.0, -290.0
    dx, dz = bx - ax, bz - az
    L2 = math.hypot(dx, dz); pnx, pnz = -dz / L2, dx / L2

    # ============ 1. dry grass: path edges, wall plinths, cracks, shore, pass
    N = 36000
    xs = rng2.uniform(-125, 125, N); zs = rng2.uniform(-135, 175, N)
    H = W.height(xs, zs); sl = slope_at(xs, zs); d_corr = W.corridor_distance(xs, zs)
    cl = clumps(xs, zs, 0.31)
    edge = np.exp(-((d_corr - 0.9) / 2.3) ** 2) * (d_corr > -0.4)
    d_wall_w = np.minimum(np.abs(np.abs(xs - cw[0]) - cw[2]), np.abs(np.abs(zs - cw[1]) - cw[3]))
    d_wall_e = np.minimum(np.abs(np.abs(xs - ce[0]) - ce[2]), np.abs(np.abs(zs - ce[1]) - ce[3]))
    near_w_wall = (np.abs(xs - cw[0]) < cw[2] + 1.6) & (np.abs(zs - cw[1]) < cw[3] + 1.6) & (d_wall_w < 1.0)
    near_e_wall = (np.abs(xs - ce[0]) < ce[2] + 1.6) & (np.abs(zs - ce[1]) < ce[3] + 1.6) & (d_wall_e < 1.0)
    in_cw = (np.abs(xs - cw[0]) < cw[2] - 0.8) & (np.abs(zs - cw[1]) < cw[3] - 0.8)
    in_ce = (np.abs(xs - ce[0]) < ce[2] - 0.8) & (np.abs(zs - ce[1]) < ce[3] - 0.8)
    # around the banyan and statue pedestals: tufts in the paving cracks
    crack = np.zeros(N, dtype=bool)
    for (px_, pz_, rr_) in [(W.BANYAN[0], W.BANYAN[1], 8.5), (0.0, W.STATUE[1], 5.5), (0.0, W.PLAZA[1], 9.0)]:
        d0 = np.sqrt((xs - px_) ** 2 + (zs - pz_) ** 2)
        crack |= (d0 > rr_ * 0.45) & (d0 < rr_)
    p = 0.92 * edge * (sl < 0.55) * (0.28 + 0.72 * cl)
    p += 0.85 * (near_w_wall | near_e_wall) * (0.4 + 0.6 * cl)
    p += 0.22 * (in_cw | in_ce) * cl
    p += 0.30 * crack * cl
    p += 0.11 * (d_corr > 6.0) * (sl < 0.30) * (H < 13.0) * (cl ** 2.2)   # sparse dry tussocks on the terrace
    p += 0.26 * (d_corr > 10.0) * (sl > 0.25) * (sl < 0.72) * cl          # scrub floor at the foot of slopes
    p *= (~footprints(xs, zs))
    keep = rng2.uniform(0, 1, N) < p
    idx = np.nonzero(keep)[0]
    if len(idx) > 3900:
        idx = rng2.choice(idx, 3900, replace=False)
    for i in idx:
        grass.append([round(float(xs[i]), 2), round(float(H[i]) - 0.03, 2), round(float(zs[i]), 2),
                      round(float(rng2.uniform(0.50, 1.15)), 2), round(float(rng2.uniform(0, 6.28)), 2)])
    # lake shore ring (green reeds where water almost reaches)
    ang = rng2.uniform(0, 2 * np.pi, 12000)
    rad = lr * rng2.uniform(1.14, 1.50, 12000)          # strictly on the dry bank outside the water disc (r=1.12*lr)
    xs = lx + np.cos(ang) * rad; zs = lz + np.sin(ang) * rad
    H = W.height(xs, zs)
    ok = (H > W.WATER_Y + 0.50) & (H < W.WATER_Y + 3.0)
    idx = np.nonzero(ok)[0]
    if len(idx) > 900: idx = rng2.choice(idx, 900, replace=False)
    for i in idx:
        grass.append([round(float(xs[i]), 2), round(float(H[i]) - 0.05, 2), round(float(zs[i]), 2),
                      round(float(rng2.uniform(0.70, 1.25)), 2), round(float(rng2.uniform(0, 6.28)), 2)])
    # pass to the lake: grass only on its verges, not down the middle of the trail
    M = 6000
    tt = rng2.uniform(0.02, 1.0, M)
    lat = rng2.uniform(-15, 15, M) * np.where(rng2.uniform(0, 1, M) < 0.5, -1, 1)
    px = ax + dx * tt; pz = az + dz * tt
    xs = px + pnx * np.abs(lat); zs = pz + pnz * np.abs(lat)
    H = W.height(xs, zs)
    sl = slope_at(xs, zs)
    ok = (H > W.WATER_Y + 0.60) & (H < 30.0) & (sl < 0.8) & (np.abs(lat) > 2.2) & (W.lake_r(xs, zs) > lr * 1.15)
    idx = np.nonzero(ok)[0]
    if len(idx) > 760: idx = rng2.choice(idx, 760, replace=False)
    for i in idx:
        grass.append([round(float(xs[i]), 2), round(float(H[i]) - 0.03, 2), round(float(zs[i]), 2),
                      round(float(rng2.uniform(0.60, 1.20)), 2), round(float(rng2.uniform(0, 6.28)), 2)])

    # ============ 2. thorny shrubs: slopes first, terrace shoulders second
    N2 = 12000
    xs = rng2.uniform(-150, 150, N2); zs = rng2.uniform(-150, 170, N2)
    H = W.height(xs, zs); sl = slope_at(xs, zs); d_corr = W.corridor_distance(xs, zs)
    cl = clumps(xs, zs, 0.19)
    fp = footprints(xs, zs)
    p = 0.66 * ((sl > 0.22) & (sl < 0.95)) * (0.35 + 0.65 * cl)
    p += 0.36 * ((sl > 0.08) & (sl <= 0.22)) * (cl ** 1.6)
    p = np.where((~fp) & (d_corr > 1.8) & (H > W.WATER_Y + 0.6) & (W.lake_r(xs, zs) > lr * 1.12), p, 0.0)
    keep = rng2.uniform(0, 1, N2) < p
    idx = np.nonzero(keep)[0]
    if len(idx) > 470:
        idx = rng2.choice(idx, 470, replace=False)
    for i in idx:
        shrubs.append([round(float(xs[i]), 2), round(float(H[i]) - 0.05, 2), round(float(zs[i]), 2),
                       round(float(rng2.uniform(0.65, 1.5)), 2), round(float(rng2.uniform(0, 6.28)), 2)])

    # ============ 3. boulders: embedded into the ground (y offset below terrain), near slope breaks / bluffs
    N3 = 7000
    xs = rng2.uniform(-170, 170, N3); zs = rng2.uniform(-170, 178, N3)
    H = W.height(xs, zs); sl = slope_at(xs, zs); d_corr = W.corridor_distance(xs, zs)
    fp = footprints(xs, zs); cl = clumps(xs, zs, 0.23)
    p = 0.42 * (d_corr > 2.2) * (d_corr < 16.0) * (0.35 + 0.65 * (sl > 0.18)) * (0.4 + 0.6 * cl)
    p += 0.50 * (sl > 0.35) * (sl < 0.85) * (d_corr < 75.0) * (0.4 + 0.6 * cl)   # never on near-vertical cliff faces
    p += 0.16 * (d_corr >= 25.0) * (sl <= 0.35)
    p = np.where((~fp) & (d_corr > 2.2) & (sl < 0.85), p, 0.0)
    keep = rng2.uniform(0, 1, N3) < p
    idx = np.nonzero(keep)[0]
    if len(idx) > 230:
        idx = rng2.choice(idx, 230, replace=False)
    for i in idx:
        s = float(rng2.uniform(0.35, 1.25))
        rocks.append([round(float(xs[i]), 2), round(float(H[i]) - 0.34 * s, 2), round(float(zs[i]), 2), round(s, 2),
                      round(float(rng2.uniform(0, 6.28)), 2), int(rng2.integers(0, 3))])

    # ============ 4. pebbles / small debris along the walked path apron and courtyard feet
    N4 = 9000
    xs = rng2.uniform(-80, 80, N4); zs = rng2.uniform(-90, 168, N4)
    H = W.height(xs, zs); d_corr = W.corridor_distance(xs, zs)
    p = 0.9 * np.exp(-((d_corr + 0.4) / 2.6) ** 2) * (d_corr > -5.0)
    court_d = np.minimum(np.maximum(np.abs(xs - cw[0]) - cw[2], np.abs(zs - cw[1]) - cw[3]),
                         np.maximum(np.abs(xs - ce[0]) - ce[2], np.abs(zs - ce[1]) - ce[3]))
    p += 0.5 * ((court_d > -0.8) & (court_d < 0.5))
    p = np.where((~footprints(xs, zs)) & (d_corr > -5.5), p, 0.0)
    keep = rng2.uniform(0, 1, N4) < p
    idx = np.nonzero(keep)[0]
    if len(idx) > 560:
        idx = rng2.choice(idx, 560, replace=False)
    for i in idx:
        pebbles.append([round(float(xs[i]), 2), round(float(H[i]) - 0.03, 2), round(float(zs[i]), 2),
                        round(float(rng2.uniform(0.45, 1.2)), 2), round(float(rng2.uniform(0, 6.28)), 2)])
    return grass, shrubs, rocks, pebbles

grass, shrubs, rocks, pebbles = scatter()
print("scatter:", len(grass), "grass,", len(shrubs), "shrubs,", len(rocks), "rocks,", len(pebbles), "pebbles")

# ============================================================ COLLIDERS
colliders = []
def circle(x, z, r, y=None):
    colliders.append(dict(t="c", x=round(x, 2), z=round(z, 2), r=round(r, 2), y=round(gy(x, z) if y is None else y, 2)))
def boxc(x, z, hx, hz, ry=0.0, y=None):
    colliders.append(dict(t="b", x=round(x, 2), z=round(z, 2), hx=round(hx, 2), hz=round(hz, 2), ry=round(ry, 3), y=round(gy(x, z) if y is None else y, 2)))

for p in props:
    m = p["model"]; x, y, z = p["pos"]; ry = p["ry"]; s = p["s"]
    if m == "gate":
        for sx in (-1, 1):
            boxc(x + sx * 10.0, z, 5.6, 5.8, 0, y)      # battered pylons (inner faces at x=+-4.4)
    elif m == "shrine":
        circle(x, z, 1.9 * s, y)
    elif m == "stair_ruin":
        boxc(x, z, 1.95 * s, 2.7 * s, ry, y)
    elif m == "door_frame":
        for sx in (-1, 1):
            circle(x + math.cos(ry) * sx * 1.15 * s, z - math.sin(ry) * sx * 1.15 * s, 0.45 * s, y)
    elif m == "archive":
        boxc(x, z - 15.2, 20.0, 0.9, 0, y)          # back wall (local z -17.2 + 102)
        for sx in (-1, 1):
            boxc(x + sx * 19.25, z - 9.5, 0.8, 7.5, 0, y)
            for pz in (-14.0, -10.0, -6.0, -2.0, 2.0):
                circle(x + sx * 12.0, z + pz, 0.85, y)
        for px in (-16.5, -5.5, 5.5, 16.5):
            circle(x + px, z + 5.5, 0.85, y)
        boxc(x, z - 13.8, 1.7, 1.7, 0, y)            # pedestal
    elif m == "passage":
        for sz in (-1, 1):
            boxc(x, z + sz * 3.25, 12.0, 0.65, 0, y)
        for px in (-8.0, -4.0, 0.0, 4.0, 8.0):
            for sz in (-1, 1):
                circle(x + px, z + sz * 2.35, 0.55, y)
        boxc(x - 11.2, z, 0.5, 1.8, 0, y)
    elif m == "house_w":
        boxc(x - 4.3, z, 0.25, 4.0, 0, y)            # west wall
        boxc(x, z - 3.78, 4.5, 0.25, 0, y)           # north wall
        boxc(x, z + 3.78, 4.5, 0.25, 0, y)           # south wall
        boxc(x + 4.3, z - 2.28, 0.25, 1.65, 0, y)    # east wall south of door
        boxc(x + 4.3, z + 2.28, 0.25, 1.65, 0, y)    # east wall north of door
    elif m == "shelter_e":
        boxc(x + 3.78, z, 0.25, 3.5, 0, y)
        boxc(x + 2.0, z - 3.28, 1.85, 0.25, 0, y)
        boxc(x + 2.0, z + 3.28, 1.85, 0.25, 0, y)
        for px, pz in ((-3.8, -3.2), (-3.8, 3.2), (-0.2, -3.2), (-0.2, 3.2)):
            circle(x + px, z + pz, 0.2, y)
    elif m == "court_wall":
        hx, hz = 8.5, 6.5
        boxc(x, z - hz, hx, 0.3, 0, y); boxc(x, z + hz, hx, 0.3, 0, y); boxc(x - hx, z, 0.3, hz, 0, y)
        boxc(x + hx, z - 4.2, 0.3, 2.3, 0, y); boxc(x + hx, z + 4.2, 0.3, 2.3, 0, y)
    elif m == "well":
        circle(x, z, 1.35, y)
    elif m.startswith("stall"):
        boxc(x, z, 1.35, 1.1, ry, y)
    elif m == "brazier":
        circle(x, z, 0.42, y)
    elif m == "stele":
        circle(x, z, 0.55, y)
    elif m == "pedestal":
        circle(x, z, 2.3 * s, y)
    elif m == "pillar_ruin":
        circle(x, z, 0.65 * s, y)
    elif m == "ruin_arch":
        for sx in (-1, 1):
            circle(x + math.cos(ry) * sx * 2.7 * s, z - math.sin(ry) * sx * 2.7 * s, 0.75 * s, y)
    elif m.startswith("boulder"):
        circle(x, z, 1.15 * s, y)
    elif m in ("banyan", "khejri", "acacia_b", "snag"):
        circle(x, z, (1.5 if m == "banyan" else 0.45) * s, y)

# ============================================================ SAND DRIFTS (wind-blown aprons against walls / bases)
# local offsets [lx, lz, local_ry, scale] with local +Z pointing away from the wall; openings stay clear
DRIFT_LOCAL = {
    "gate": [(-6.6, 6.0, 0.0, 1.15), (6.6, 6.0, 0.0, 1.15), (-13.6, 6.0, 0.0, 1.25), (13.6, 6.0, 0.0, 1.25),
             (-15.8, -2.2, -math.pi / 2, 1.15), (15.8, -2.2, math.pi / 2, 1.15), (-15.8, 2.6, -math.pi / 2, 1.0), (15.8, 2.6, math.pi / 2, 1.0),
             (-8.4, -6.0, math.pi, 1.2), (8.4, -6.0, math.pi, 1.2), (-14.0, -6.0, math.pi, 1.1), (14.0, -6.0, math.pi, 1.1)],
    "archive": [(-20.3, -14.0, -math.pi / 2, 1.35), (-20.3, -9.0, -math.pi / 2, 1.2), (-20.3, -4.0, -math.pi / 2, 1.3),
                (20.3, -14.0, math.pi / 2, 1.35), (20.3, -9.0, math.pi / 2, 1.2), (20.3, -4.0, math.pi / 2, 1.3),
                (-15.0, -17.6, math.pi, 1.4), (-7.5, -17.6, math.pi, 1.25), (0.0, -17.6, math.pi, 1.35), (7.5, -17.6, math.pi, 1.25), (15.0, -17.6, math.pi, 1.4),
                (-13.4, 21.8, 0.0, 1.25), (-17.6, 10.5, 0.0, 1.15), (13.4, 21.8, 0.0, 1.25), (17.6, 10.5, 0.0, 1.15)],
    "passage": [(-9.0, 4.25, 0.0, 1.2), (-3.0, 4.25, 0.0, 1.1), (3.0, 4.25, 0.0, 1.2), (9.0, 4.25, 0.0, 1.15),
                (-9.0, -4.25, math.pi, 1.2), (-3.0, -4.25, math.pi, 1.1), (3.0, -4.25, math.pi, 1.2), (9.0, -4.25, math.pi, 1.15)],
    "house_w": [(-4.75, -2.2, -math.pi / 2, 1.0), (-4.75, 1.6, -math.pi / 2, 0.95), (-2.2, -4.05, math.pi, 0.95), (1.6, -4.05, math.pi, 0.9),
                (-2.2, 4.05, 0.0, 0.95), (1.4, 4.05, 0.0, 0.85), (4.75, 3.0, math.pi / 2, 0.75)],
    "shelter_e": [(4.05, -1.4, math.pi / 2, 0.95), (4.05, 1.8, math.pi / 2, 0.9), (0.6, -3.55, math.pi, 0.95), (2.8, -3.55, math.pi, 0.9),
                  (0.6, 3.55, 0.0, 0.95), (2.8, 3.55, 0.0, 0.9)],
    "court_wall": [(-3.2, -6.85, math.pi, 1.2), (3.4, -6.85, math.pi, 1.1), (8.85, -3.0, math.pi / 2, 1.1), (8.85, 3.4, math.pi / 2, 1.15),
                   (-8.85, -3.4, -math.pi / 2, 1.15), (-8.85, 2.2, -math.pi / 2, 1.05), (-2.6, 6.85, 0.0, 1.15), (4.0, 6.85, 0.0, 1.1)],
    "shrine": [(-1.9, 0.2, -math.pi / 2, 0.55), (1.9, 0.2, math.pi / 2, 0.55), (0.4, 1.55, 0.0, 0.6)],
    "stair_ruin": [(-1.9, 0.4, -math.pi / 2, 0.65), (2.1, -0.6, math.pi / 2, 0.7), (0.2, 2.9, 0.0, 0.8)],
    "door_frame": [(-1.6, 0.25, -math.pi / 2, 0.5), (1.6, 0.25, math.pi / 2, 0.5)],
    "ruin_arch": [(-2.5, 1.1, -math.pi / 2, 0.75), (2.5, 1.1, math.pi / 2, 0.75), (0.6, 0.9, 0.0, 0.6)],
    "pedestal": [(-1.9, 1.9, math.pi * 0.25, 0.75), (1.9, 1.9, -math.pi * 0.25, 0.75), (-1.9, -1.9, math.pi * 0.75, 0.75), (1.9, -1.9, -math.pi * 0.75, 0.75)],
    "well": [(-1.3, 0.9, -math.pi * 0.3, 0.6), (1.3, -0.7, math.pi * 0.7, 0.55)],
    "banyan": [(-2.6, 1.4, -math.pi * 0.35, 1.15), (2.4, -1.9, math.pi * 0.65, 1.05), (0.4, 2.8, 0.0, 1.0)],
    "khejri": [(-0.5, 0.55, -0.3, 0.62), (0.6, -0.45, 2.6, 0.55)],
    "acacia_b": [(-0.45, 0.55, -0.2, 0.62), (0.55, -0.4, 2.9, 0.55)],
    "snag": [(0.35, 0.35, 0.6, 0.45)],
    "boulder_a": [(-0.2, 0.5, 0.2, 0.6)], "boulder_b": [(0.25, 0.45, -0.5, 0.6)], "boulder_c": [(0.0, 0.5, 0.9, 0.65)],
    "stele": [(-0.35, 0.42, -0.4, 0.42), (0.4, 0.35, 1.1, 0.38)],
    "brazier": [(0.25, 0.3, 0.8, 0.3)],
    "stall_red": [(-1.35, 0.9, -math.pi * 0.4, 0.55), (1.3, -0.4, math.pi * 0.55, 0.5)],
    "stall_ochre": [(-1.3, -0.5, -math.pi * 0.6, 0.55), (1.35, 0.8, math.pi * 0.35, 0.5)],
    "stall_indigo": [(-1.2, 0.9, -0.3, 0.55), (1.3, -0.7, 2.7, 0.5)],
    "pots": [(-0.5, 0.45, 0.7, 0.34)],
    "pillar_ruin": [(0.3, 0.35, 0.9, 0.42)],
}
drifts = []
def drift_ok(x, z, y0):
    if abs(x) > 186 or z < -188 or z > 172:
        return False
    g = float(W.height(np.array([x]), np.array([z]))[0])
    if abs(g - y0) > 1.6:
        return False
    # keep steep slopes clean (drifts would float on cliff faces)
    gx = float(W.height(np.array([x + 0.6]), np.array([z]))[0]) - g
    gz = float(W.height(np.array([x]), np.array([z + 0.6]))[0]) - g
    return (gx * gx + gz * gz) < 0.32

for p in props:
    lst = DRIFT_LOCAL.get(p["model"])
    if not lst:
        continue
    px, py, pz = p["pos"]; pry = p["ry"]; ps = p.get("s", 1.0)
    for (dlx, dlz, lry, ls) in lst:
        ca, sa = math.cos(pry), math.sin(pry)
        wx = px + (dlx * ps) * ca + (dlz * ps) * sa
        wz = pz - (dlx * ps) * sa + (dlz * ps) * ca
        if not drift_ok(wx, wz, py):
            continue
        sc = round(ls * (0.85 + 0.3 * rng.random()) * (0.6 + 0.4 * ps), 2)
        drifts.append([round(wx, 2), round(py + 0.015, 2), round(wz, 2), sc, round(pry + lry + rng.uniform(-0.16, 0.16), 3)])
print("drifts:", len(drifts))

# height grid for runtime ground sampling (2 m cells over core)
hx_ = np.linspace(W.CORE_X[0], W.CORE_X[1], 201); hz_ = np.linspace(W.CORE_Z[0], W.CORE_Z[1], 191)
HX, HZ = np.meshgrid(hx_, hz_)
HH = W.height(HX, HZ).astype(np.float32)
HH.tofile(os.path.join(ROOT, "assets/terrain/height_core.bin"))
height_meta = dict(nx=201, nz=191, x0=W.CORE_X[0], x1=W.CORE_X[1], z0=W.CORE_Z[0], z1=W.CORE_Z[1])

world = dict(colliders=colliders, height=height_meta, 
    props=props, lights=lights, zones=zones, grass=grass, shrubs=shrubs, rocks=rocks, pebbles=pebbles, drifts=drifts,
    water=dict(x=lx, z=lz, y=W.WATER_Y, r=lr),
    spawn=dict(x=0.0, y=round(gy(0, 162) + 1.7, 2), z=162.0, yaw=0.0),
    bounds=dict(core_x=list(W.CORE_X), core_z=list(W.CORE_Z), far=W.FAR),
)
out = os.path.join(ROOT, "assets/world.json")
json.dump(world, open(out, "w"), separators=(",", ":"))
print("wrote", out, os.path.getsize(out), "bytes;", len(props), "props,", len(lights), "lights,", len(colliders), "colliders")
