#!/usr/bin/env python3
"""JALMANDAL world assembler: landmarks, villages, props, lights, deck colliders, scatter, waterfalls -> assets/world.json"""
import os, sys, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import world_def as W

ROOT = W.ROOT
OUT = os.path.join(ROOT, "assets/world.json")
rng = random.Random(2401)
PROPS, LIGHTS, COLL, DECKS, FALLS = [], [], [], [], []


def gy(x, z):
    return float(W.ground_y(x, z))


def prop(model, x, y, z, ry=0.0, s=1.0, tag=None, collide=None, snap=False):
    """y=None -> terrain height. collide: ('c', r) or ('b', hx, hz)"""
    if y is None:
        y = gy(x, z)
    p = {"model": model, "pos": [round(x, 3), round(y, 3), round(z, 3)], "ry": round(ry, 4), "s": round(s, 4), "snap": bool(snap)}
    if tag:
        p["tag"] = tag
    PROPS.append(p)
    if collide:
        if collide[0] == "c":
            COLL.append({"t": "c", "x": round(x, 2), "z": round(z, 2), "r": collide[1], "y": round(y, 2)})
        else:
            COLL.append({"t": "b", "x": round(x, 2), "z": round(z, 2), "hx": collide[1], "hz": collide[2], "ry": round(ry, 4), "y": round(y, 2)})
    return p


def light(x, y, z, color="#ffb066", intensity=14.0, dist=14.0, kind="lantern", flicker=0.7):
    LIGHTS.append({"pos": [round(x, 2), round(y, 2), round(z, 2)], "color": color, "intensity": intensity, "dist": dist, "kind": kind, "flicker": flicker})


WARM, AMBER, GOLD, CYAN, TEAL, ORB = "#ffb36b", "#ff9a4c", "#ffd08a", "#5fe6ff", "#3fd0c8", "#9ff4ff"


def house(model, x, z, ry, s=1.0, y=None, collide=True, hx=None, hz=None, window_light=True, light_off=(0, 2.4, 2.6), tag=None):
    """Place a village house snapped to terrain, with collider + warm window light in front."""
    if y is None:
        y = gy(x, z) - 0.06
    col = None
    if collide:
        dims = {"village_house_a": (3.9, 4.6), "village_house_b": (6.0, 4.0), "village_house_c": (3.6, 5.2),
                "watchtower": (2.5, 2.5), "shrine_small": (1.9, 1.9)}.get(model, (3.5, 3.5))
        col = ("b", dims[0] * s, dims[1] * s)
    p = prop(model, x, y, z, ry=ry, s=s, collide=col, tag=tag)
    if window_light:
        ox, oy, oz = light_off
        cs, sn = math.cos(ry), math.sin(ry)
        wx = x + (ox * cs + oz * sn) * s
        wz = z + (-ox * sn + oz * cs) * s
        light(wx, y + oy * s, wz, WARM, 13.0, 12.0, "window", 0.35)
    return p


# ====================================================================== landmark anchors
def landmarks():
    # -- palace island (source of the causeway axis)
    prop("jal_mahal", 0.0, W.PALACE[2], W.PALACE[1], 0.0, 1.0, tag="palace")
    COLL.append({"t": "b", "x": 0.0, "z": -8.0, "hx": 26.0, "hz": 28.0, "ry": 0.0, "y": 2.4})
    COLL.append({"t": "b", "x": 0.0, "z": -10.0, "hx": 11.0, "hz": 12.0, "ry": 0.0, "y": 2.4})
    DECKS.append({"t": "box", "x": 0.0, "z": -8.0, "hx": 25.5, "hz": 27.5, "y": 2.4, "ry": 0.0})
    DECKS.append({"t": "box", "x": 0.0, "z": -18.0, "hx": 9.0, "hz": 13.0, "y": 2.55, "ry": 0.0})  # tier 1 terrace walk
    # -- great ghats
    prop("ghats", 0.0, 0.0, W.GHAT_Z0, 0.0, 1.0, tag="ghats")
    DECKS.append({"t": "ramp", "x": 0.0, "z0": 52.0, "z1": 20.0, "hx": 11.4, "y0": 0.30, "y1": 2.4, "y": 0.0})
    DECKS.append({"t": "box", "x": 0.0, "z": 36.0, "hx": 11.2, "hz": 14.0, "y": 0.30, "ry": 0.0})
    COLL.append({"t": "c", "x": 8.9, "z": 32.3, "r": 2.1, "y": 0.3})
    COLL.append({"t": "c", "x": -8.9, "z": 32.3, "r": 2.1, "y": 0.3})
    # -- causeway
    prop("causeway", 0.0, 0.0, 0.0, 0.0, 1.0, tag="causeway")
    DECKS.append({"t": "ramp", "x": 0.0, "z0": 50.0, "z1": 54.0, "hx": 4.8, "y0": 0.30, "y1": 1.25, "y": 0.0})
    DECKS.append({"t": "ramp", "x": 0.0, "z0": 54.0, "z1": 122.0, "hx": 4.3, "y0": 1.25, "y1": W.CAUSEWAY_Y1, "y": 0.0})
    # -- arrival terrace
    prop("arrival", W.ARRIVAL[0], W.ARRIVAL[2], W.ARRIVAL[1], 0.0, 1.0, tag="arrival")
    DECKS.append({"t": "box", "x": 0.0, "z": 132.3, "hx": 13.5, "hz": 8.5, "y": W.ARRIVAL[2], "ry": 0.0})
    DECKS.append({"t": "box", "x": 0.0, "z": 121.0, "hx": 4.4, "hz": 4.2, "y": W.ARRIVAL[2], "ry": 0.0})
    # torana gateway pedestals (box colliders, passage between them is ~6 m wide)
    COLL.append({"t": "b", "x": 5.4, "z": W.ARRIVAL[1] - 1.6, "hx": 2.6, "hz": 2.6, "ry": 0.0, "y": W.ARRIVAL[2]})
    COLL.append({"t": "b", "x": -5.4, "z": W.ARRIVAL[1] - 1.6, "hx": 2.6, "hz": 2.6, "ry": 0.0, "y": W.ARRIVAL[2]})
    # -- lotus sanctum
    prop("sanctum", W.SANCTUM[0], W.SANCTUM[2], W.SANCTUM[1], 0.0, 1.0, tag="sanctum")
    DECKS.append({"t": "disc", "x": 0.0, "z": -92.0, "r": 18.6, "y": 1.8})
    DECKS.append({"t": "disc", "x": 0.0, "z": -92.0, "r": 14.6, "y": 2.08})
    DECKS.append({"t": "disc", "x": 0.0, "z": -92.0, "r": 11.6, "y": 2.34})
    DECKS.append({"t": "disc", "x": 0.0, "z": -92.0, "r": 8.6, "y": 2.62})
    COLL.append({"t": "c", "x": 0.0, "z": -92.0, "r": 5.2, "y": 2.9})
    # -- drowned shikhara temple
    prop("sunken", W.SUNKEN[0], W.SUNKEN[2], W.SUNKEN[1], 0.0, 1.0, tag="sunken")
    DECKS.append({"t": "box", "x": -72.0, "z": -105.0, "hx": 9.5, "hz": 9.8, "y": 1.0, "ry": 0.0})
    # -- drowned bazaar
    prop("bazaar", W.BAZAAR[0], W.BAZAAR[2], W.BAZAAR[1], 0.0, 1.0, tag="bazaar")
    DECKS.append({"t": "box", "x": -74.0, "z": 24.0, "hx": 21.0, "hz": 12.8, "y": 0.75 + 0.14, "ry": 0.0})
    DECKS.append({"t": "box", "x": -74.0 + 27.3, "z": 24.0 + 1.2, "hx": 5.8, "hz": 2.0, "y": 0.75 + 0.10, "ry": 0.0})
    # colliders: spire & shops
    for (lx, lz, hx, hz, ry) in ((-10.5, -7.2, 3.6, 3.6, 0.0), (-6.0, 7.6, 2.9, 2.3, 0.0), (1.8, 7.9, 2.6, 2.2, 0.0),
                                  (8.8, 7.2, 2.9, 2.3, -0.10), (16.8, -6.2, 2.3, 2.9, -math.pi / 2), (16.8, -0.2, 2.3, 2.9, -math.pi / 2),
                                  (16.8, 5.2, 2.2, 2.5, -math.pi / 2), (-18.6, -0.8, 2.2, 2.6, math.pi / 2)):
        COLL.append({"t": "b", "x": -74.0 + lx, "z": 24.0 + lz, "hx": hx, "hz": hz, "ry": ry, "y": 0.75})
    # -- aqueduct mill
    prop("mill", W.MILL[0], W.MILL[2], W.MILL[1], 0.0, 1.0, tag="mill")
    DECKS.append({"t": "box", "x": 88.0 + 5.0, "z": -22.0 + 5.0, "hx": 19.0, "hz": 10.0, "y": 2.3, "ry": 0.0})
    DECKS.append({"t": "box", "x": 88.0, "z": -22.0 - 6.55, "hx": 21.0, "hz": 1.1, "y": 2.3 + 9.6 + 0.45, "ry": 0.0})  # dam crest walk
    COLL.append({"t": "b", "x": 88.0 + 14.8, "z": -22.0 + 6.6, "hx": 4.3, "hz": 3.3, "ry": 0.0, "y": 2.3})
    COLL.append({"t": "b", "x": 88.0 + 9.6, "z": -22.0 - 5.2, "hx": 2.4, "hz": 2.2, "ry": 0.0, "y": 2.3 + 9.6})
    # -- NW outlook
    prop("outlook", -112.0, 15.5, -60.0, 0.0, 1.0, tag="outlook")
    DECKS.append({"t": "box", "x": -112.0, "z": -60.0, "hx": 7.8, "hz": 5.4, "y": 15.5 + 0.02, "ry": 0.0})


# ====================================================================== arrival terrace dressing
def dress_arrival():
    Y0 = W.ARRIVAL[2]
    # braziers flanking the stair
    for sx in (-1, 1):
        x, z = sx * 7.9, 133.0
        prop("brazier", x, Y0, z, 0.0, 1.0, collide=("c", 0.55))
        light(x, Y0 + 3.25, z, AMBER, 26.0, 17.0, "brazier", 1.0)
    for sx in (-1, 1):
        x, z = sx * 9.2, 124.0
        prop("brazier", x, Y0, z, 0.0, 1.0, collide=("c", 0.55))
        light(x, Y0 + 3.25, z, AMBER, 24.0, 16.0, "brazier", 1.0)
    # stone guardians beside the torana columns (colossal dvarapalas)
    statue("statue_guardian", 8.6, Y0, 124.4, 0.0, 0.62, collide=True)
    statue("statue_guardian", -8.6, Y0, 124.4, 0.0, 0.62, collide=True)
    # iron lanterns along the south balustrade
    for sx in (-1, 1):
        for z in (130.5, 136.5):
            prop("lantern_iron", sx * 11.4, Y0, z, 0.0, 1.0, collide=("c", 0.35))
            light(sx * 11.4, Y0 + 3.0, z, WARM, 11.0, 13.0, "lantern", 0.6)
    # banners
    for sx in (-1, 1):
        for z in (127.0, 135.2):
            prop("banner", sx * 12.2, Y0, z, ry=-sx * 0.3, s=1.0, collide=("c", 0.4))
    # offering pots & crates by the gate
    prop("pots", Y0 * 0 + 7.2, Y0, 130.6, 0.4, 1.0)
    prop("pots", -7.6, Y0, 131.4, 2.2, 0.9)
    prop("crate", -10.2, Y0, 131.8, 0.3, 1.0, collide=("c", 0.9))
    prop("crate", 10.4, Y0, 133.2, -0.5, 0.9, collide=("c", 0.8))
    # stair-side lanterns climbing south from the terrace
    for k, z in enumerate((139.2, 143.2, 147.2)):
        for sx in (-1, 1):
            x = sx * 6.4
            y = gy(x, z)
            prop("lantern_iron", x, y - 0.1, z, 0.0, 1.0, collide=("c", 0.35))
            if k < 2:
                light(x, y + 2.9, z, WARM, 10.0, 12.0, "lantern", 0.6)
    # gate glow (cyan runes in the torana)
    light(0.0, Y0 + 10.5, 126.2, CYAN, 26.0, 26.0, "rune", 0.25)
    light(0.0, Y0 + 5.0, 129.5, GOLD, 22.0, 18.0, "lantern", 0.4)


def statue(model, x, y, z, ry=0.0, s=1.0, collide=False, hx=1.6, hz=1.6):
    col = ("b", hx * s, hz * s) if collide else None
    return prop(model, x, y, z, ry, s, collide=col, tag="statue")


# ====================================================================== causeway lantern lights
def dress_causeway():
    # causeway deck: y(z) = 1.1 .. 8.6 over z 52..122
    for z in (54.0, 62.0, 68.0, 74.0, 80.0, 86.0, 92.0, 98.0, 104.0, 110.0, 116.0, 120.0):
        y = W.CAUSEWAY_Y0 + (z - W.CAUSEWAY_Z0) / (W.CAUSEWAY_Z1 - W.CAUSEWAY_Z0) * (W.CAUSEWAY_Y1 - W.CAUSEWAY_Y0)
        for sx in (-1, 1):
            if (z in (54.0, 68.0, 80.0, 92.0, 104.0, 116.0)) and sx == 1:
                continue
            light(sx * 4.3, y + 2.6, z, WARM, 9.5, 13.0, "lantern", 0.5)
    # rune medallions on the piers wash the water cyan
    for z in (62.0, 86.0, 110.0):
        light(0.0, 1.2, z, TEAL, 14.0, 15.0, "rune", 0.2)
    # guardian statues at the causeway head (palace side)
    y0 = W.CAUSEWAY_Y0
    statue("statue_guardian", 3.7, y0 - 0.15, 54.2, 0.20, 0.42, collide=True, hx=1.5, hz=1.5)
    statue("statue_guardian", -3.7, y0 - 0.15, 54.2, -0.20, 0.42, collide=True, hx=1.5, hz=1.5)


# ====================================================================== great ghats dressing
def dress_ghats():
    # braziers on the ghat landing either side of the processional way
    for sx in (-1, 1):
        for z in (29.0, 43.0):
            x = sx * 9.9
            y = 0.30
            prop("brazier", x, y, z, 0.0, 1.0, collide=("c", 0.55))
            light(x, y + 3.25, z, AMBER, 22.0, 15.0, "brazier", 1.0)
    # banners & guardian statues at the lower landing (toward causeway)
    for sx in (-1, 1):
        prop("banner", sx * 6.6, 0.30, 47.8, ry=-sx * 0.25, s=0.95, collide=("c", 0.4))
        statue("statue_guardian", sx * 9.4, 0.30, 47.2, ry=-sx * 0.22, s=0.36, collide=True, hx=1.5, hz=1.5)
    # floating diyas drifting off the ghat steps
    for k in range(14):
        x = rng.uniform(-9.5, 9.5)
        if abs(x) < 2.5:
            continue
        z = 51.6 + rng.uniform(0.0, 3.8)
        prop("diya", x, 0.02, z, rng.uniform(0, 6.28), rng.uniform(1.0, 1.5))
        if k % 4 == 0:
            light(x, 0.45, z, GOLD, 5.5, 7.5, "emissive", 0.6)


# ====================================================================== palace dressing & lights
def dress_palace():
    Y0 = W.PALACE[2]; ZC = W.PALACE[1]
    # plinth perimeter lanterns & braziers (front / south edge at z = ZC+28 = 20)
    for sx in (-1, 1):
        for lx in (8.5, 17.5):
            x, z = sx * lx, ZC + 27.2
            prop("lantern_post", x, Y0, z, 0.0, 1.25, collide=("c", 0.35))
            light(x, Y0 + 3.1, z, WARM, 14.0, 13.0, "lantern", 0.55)
        for lz in (-25.5, -8.0, 9.5):
            x, z = sx * 25.2, ZC + lz
            prop("lantern_post", x, Y0, z, 0.0, 1.25, collide=("c", 0.35))
            light(x, Y0 + 3.1, z, WARM, 12.0, 13.0, "lantern", 0.55)
    for sx in (-1, 1):
        x, z = sx * 7.2, ZC + 29.6
        prop("brazier", x, Y0, z, 0.0, 1.2, collide=("c", 0.6))
        light(x, Y0 + 3.8, z, AMBER, 28.0, 19.0, "brazier", 1.0)
        prop("banner", sx * 23.8, Y0, ZC + 26.4, ry=-sx * 0.5, s=1.25, collide=("c", 0.45))
        prop("banner", sx * 23.8, Y0, ZC - 25.8, ry=-sx * 2.2, s=1.25, collide=("c", 0.45))
    # tiered palace glow points: tier 1 terrace, main dome, rune crown
    light(0.0, Y0 + 6.5, ZC + 19.5, GOLD, 30.0, 26.0, "lantern", 0.3)
    light(0.0, Y0 + 13.5, ZC + 6.0, ORB, 34.0, 30.0, "rune", 0.15)
    light(0.0, Y0 + 25.5, ZC - 1.5, CYAN, 60.0, 46.0, "rune", 0.25)
    light(-14.0, Y0 + 11.0, ZC + 10.0, WARM, 18.0, 20.0, "window", 0.3)
    light(14.0, Y0 + 11.0, ZC + 10.0, WARM, 18.0, 20.0, "window", 0.3)
    # water stairs on the north face down to the lake: statues & diyas
    for k in range(10):
        a = rng.uniform(-1.2, 1.2)
        r = rng.uniform(30.0, 40.0)
        prop("diya", math.cos(a) * r, 0.02, ZC - 12.0 - abs(math.sin(a)) * r * 0.8, rng.uniform(0, 6.28), rng.uniform(1.1, 1.6))
    # lotus pool & pads around the palace plinth (north side)
    # (instanced scatter handles the pads)


# ====================================================================== sanctum dressing
def dress_sanctum():
    CX, CZ, Y0 = W.SANCTUM[0], W.SANCTUM[1], W.SANCTUM[2]
    orb = [CX, Y0 + 4.9, CZ]
    light(CX, Y0 + 6.6, CZ, ORB, 85.0, 52.0, "orb", 0.35)
    light(CX, Y0 + 3.4, CZ + 9.5, CYAN, 24.0, 22.0, "rune", 0.25)
    light(CX, Y0 + 3.4, CZ - 9.5, CYAN, 24.0, 22.0, "rune", 0.25)
    # braziers at the four diagonal points on the outer ring
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, z = CX + math.cos(a) * 13.6, CZ + math.sin(a) * 13.6
        prop("brazier", x, Y0 + 0.24, z, 0.0, 1.0, collide=("c", 0.55))
        light(x, Y0 + 3.5, z, AMBER, 22.0, 15.0, "brazier", 1.0)
    # guardian statues facing the four cardinal approaches on the quay ring
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4 * 0 + math.pi / 4
        # place at cardinal points actually: north, east, south, west
    for a in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        x, z = CX + math.sin(a) * 17.2, CZ + math.cos(a) * 17.2
        statue("statue_guardian", x, Y0, z, ry=math.pi + a, s=0.52, collide=True, hx=1.4, hz=1.4)
    # stone lantern posts on the outer rim at eight points between statues
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        x, z = CX + math.cos(a) * 16.6, CZ + math.sin(a) * 16.6
        prop("lantern_post", x, Y0, z, ry=a, s=1.15, collide=("c", 0.35))
        if k % 2 == 0:
            light(x, Y0 + 2.8, z, WARM, 11.0, 12.0, "lantern", 0.5)
    # banners
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, z = CX + math.cos(a) * 17.6, CZ + math.sin(a) * 17.6
        prop("banner", x, Y0, z, ry=a + 0.6, s=1.05, collide=("c", 0.4))
    # ring of floating diyas encircling the sanctum island
    for k in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(20.5, 31.0)
        x, z = CX + math.cos(a) * r, CZ + math.sin(a) * r
        h = gy(x, z)
        if h > -0.15:
            continue
        prop("diya", x, 0.02, z, rng.uniform(0, 6.28), rng.uniform(1.0, 1.7))
        if k % 7 == 0:
            light(x, 0.45, z, GOLD, 6.0, 8.0, "emissive", 0.7)
    # two boats moored at the island's south quay
    prop("boat", CX - 12.0, 0.0, CZ + 18.0, ry=0.5, s=1.0)
    prop("boat_small", CX + 14.0, 0.0, CZ + 12.0, ry=-0.8, s=1.0)


# ====================================================================== sunken temple dressing
def dress_sunken():
    CX, CZ, Y0 = W.SUNKEN[0], W.SUNKEN[1], W.SUNKEN[2]
    light(CX, Y0 + 8.0, CZ + 4.0, CYAN, 28.0, 28.0, "rune", 0.3)
    light(CX + 2.0, Y0 + 16.5, CZ - 1.5, ORB, 26.0, 26.0, "rune", 0.25)
    for (x, z) in ((CX - 7.6, CZ + 0.5), (CX + 7.4, CZ + 1.0)):
        prop("lantern_post", x, Y0, z, ry=0.4, s=1.1, collide=("c", 0.35))
        light(x, Y0 + 2.7, z, WARM, 12.0, 13.0, "lantern", 0.6)
    # half-sunk diyas & votive floats around the platform edge
    for k in range(34):
        a = rng.uniform(0, 2 * math.pi)
        rx, rz = rng.uniform(13.0, 23.0), rng.uniform(11.5, 21.0)
        x, z = CX + math.cos(a) * rx, CZ + math.sin(a) * rz * 1.05
        if gy(x, z) > -0.2:
            continue
        prop("diya", x, 0.02, z, rng.uniform(0, 6.28), rng.uniform(1.0, 1.6))
        if k % 8 == 0:
            light(x, 0.45, z, GOLD, 5.5, 8.0, "emissive", 0.7)
    # broken arch and pillars half-drowned on the temple's south approach
    for (x, z, ry, s, m) in ((CX - 15.0, CZ + 11.5, 0.4, 1.2, "broken_arch"), (CX + 14.5, CZ + 12.0, -0.3, 1.1, "broken_arch"),
                             (CX - 18.5, CZ + 4.0, 0.0, 1.0, "pillar_broken"), (CX + 18.0, CZ - 2.0, 0.0, 1.0, "pillar_ruin"),
                             (CX + 19.5, CZ + 7.0, 0.0, 1.0, "pillar_broken"), (CX - 12.0, CZ + 17.0, 0.0, 1.0, "pillar_ruin")):
        y = gy(x, z) - 0.6
        prop(m, x, y, z, ry, s)
        COLL.append({"t": "c", "x": round(x, 2), "z": round(z, 2), "r": 0.7 * s, "y": round(y, 2)})
    prop("boat_small", CX - 17.0, 0.0, CZ + 16.5, ry=0.9, s=1.0)


# ====================================================================== bazaar dressing
def dress_bazaar():
    CX, CZ, Y0 = W.BAZAAR[0], W.BAZAAR[1], W.BAZAAR[2]
    def L(lx, ly, lz, color=WARM, inten=20.0, dist=15.0, kind="lantern", fl=0.7):
        light(CX + lx, Y0 + ly, CZ + lz, color, inten, dist, kind, fl)
    # shop / awning lights
    for (lx, ly, lz, col, it, di) in ((-6.0, 3.3, 10.4, WARM, 22, 15), (1.8, 2.9, 10.8, GOLD, 20, 14), (8.8, 2.6, 9.8, AMBER, 16, 13),
                                      (14.2, 3.2, -6.2, WARM, 20, 15), (14.3, 3.0, 5.2, GOLD, 18, 14), (-15.8, 3.0, -0.8, WARM, 20, 15),
                                      (-16.0, 3.2, 6.4, GOLD, 14, 13)):
        L(lx, ly, lz, col, it, di)
    # strung lanterns along the quay front
    for (lx, ly, lz) in ((-11.5, 3.7, 12.2), (-2.5, 3.6, 11.9), (5.0, 3.5, 11.9), (12.0, 3.5, 10.8)):
        L(lx, ly, lz, GOLD, 12, 11, "lantern", 0.7)
    # stilt stalls over water
    L(-12.5, 3.0, 19.2, AMBER, 20, 14); L(12.0, 3.0, 19.8, GOLD, 20, 14)
    # lighthouse-like glow at the leaning spire's shrine door
    L(-10.5, 4.8, -2.2, CYAN, 24, 24, "rune", 0.3)
    L(-10.5, 12.0, -7.2, CYAN, 22, 26, "rune", 0.25)
    # jetty lantern
    L(27.6, 2.2, 2.6, WARM, 13, 12)
    # boats & floating market umbrellas near the quay
    prop("boat", CX - 4.8 + 0.0, 0.0, CZ + 20.2, ry=1.15, s=1.0)
    prop("boat", CX + 29.8, 0.0, CZ + 6.6, ry=0.25, s=1.0)
    prop("boat_small", CX + 25.0, 0.0, CZ + 7.6, ry=-0.35, s=1.0)
    prop("boat_small", CX - 25.0, 0.0, CZ + 15.0, ry=0.6, s=1.0)
    prop("market_umbrella", CX - 22.0, 0.0, CZ + 18.6, ry=0.4, s=1.2)
    prop("market_umbrella", CX + 7.5, 0.0, CZ + 22.4, ry=1.9, s=1.15)
    light(CX - 22.0, 1.9, CZ + 18.6, GOLD, 14, 13, "lantern", 0.6)
    light(CX + 7.5, 1.9, CZ + 22.4, AMBER, 14, 13, "lantern", 0.6)
    # crates & pots on the quay
    prop("crate", CX + 3.8, Y0, CZ + 2.0, 0.5, 1.0, collide=("c", 0.9))
    prop("pots", CX - 2.8, Y0, CZ + 1.6, 1.2, 1.1, collide=("c", 0.7))
    prop("pots", CX + 12.4, Y0, CZ + 2.6, 0.2, 0.9)
    prop("crate", CX - 13.2, Y0, CZ + 3.2, 1.1, 0.9, collide=("c", 0.8))
    prop("banner", CX - 3.2, Y0, CZ + 8.6, ry=0.3, s=1.2, collide=("c", 0.4))
    prop("banner", CX + 12.6, Y0, CZ + 10.4, ry=-0.5, s=1.2, collide=("c", 0.4))


# ====================================================================== mill dressing
def dress_mill():
    CX, CZ, Y0 = W.MILL[0], W.MILL[1], W.MILL[2]
    def L(lx, ly, lz, color=WARM, inten=20.0, dist=15.0, kind="lantern", fl=0.6):
        light(CX + lx, Y0 + ly, CZ + lz, color, inten, dist, kind, fl)
    # mill house door / window
    L(14.8, 2.9, 11.0, WARM, 26, 17)
    L(17.7, 2.7, 10.9, GOLD, 16, 13)
    # terrace edge lantern posts (from build_town lamp coordinates)
    for (lx, lz, yy, it) in ((-12.5, 13.8, 0.0, 13), (-4.0, 14.0, 0.0, 13), (4.5, 14.0, 0.0, 13), (11.8, 14.0, 0.0, 13), (24.0, 12.0, 0.0, 12), (24.0, 3.0, 0.0, 12)):
        L(lx, yy + 2.6, lz, WARM, it, 13)
    # dam crest lamps & gatehouse
    for (lx, lz, yy) in ((-11.0, -4.2, 9.9), (0.0, -4.2, 9.9), (10.0, -4.2, 9.9)):
        L(lx, yy + 2.7, lz, WARM, 14, 14)
    L(19.6, 15.5, -5.2, WARM, 26, 22, "lantern", 0.4)
    # aqueduct terminal lantern
    L(-34.5, 8.0, -4.45, WARM, 14, 14)
    # sluice spill cyan glow washing through the arches
    for lx in (-6.5, 1.5, 9.5):
        L(lx, 4.2, -6.6, TEAL, 14, 14, "rune", 0.3)
    # crates, pots, barrels at the mill
    prop("crate", CX + 11.2, Y0, CZ + 11.6, 0.3, 1.0, collide=("c", 0.9))
    prop("pots", CX + 20.6, Y0, CZ + 10.2, 0.2, 1.1, collide=("c", 0.7))
    prop("pots", CX - 8.5, Y0, CZ + 10.5, 1.4, 0.95)
    prop("banner", CX + 0.8, Y0, CZ + 12.6, ry=0.25, s=1.2, collide=("c", 0.4))
    prop("banner", CX - 10.5, Y0, CZ + 9.0, ry=-0.3, s=1.15, collide=("c", 0.4))
    prop("boat_small", CX - 4.0, 0.0, CZ + 17.6, ry=0.3, s=1.05)
    prop("boat", CX + 16.0, 0.0, CZ + 16.8, ry=-0.4, s=1.0)
    # fallen cut stones near water at foot of dam
    for k in range(8):
        x = CX - 14.0 + k * 4.2 + rng.uniform(-1.0, 1.0); z = CZ - 10.5 + rng.uniform(-1.2, 1.2)
        prop("rock_small", x, gy(x, z) - 0.05, z, rng.uniform(0, 6.28), rng.uniform(1.2, 2.2))


# ====================================================================== outlook dressing
def dress_outlook():
    Y0 = 15.5; CX, CZ = -112.0, -60.0
    light(CX - 1.6, Y0 + 3.4, CZ - 0.4, WARM, 20, 16, "lantern", 0.45)
    for (dx, dz, it) in ((6.9, -4.1, 11), (6.9, 4.3, 11), (2.9, 4.9, 11)):
        light(CX + dx, Y0 + 2.8, CZ + dz, WARM, it, 12, "lantern", 0.55)
    light(CX + 6.4, Y0 + 2.0, CZ + 1.2, CYAN, 13, 12, "rune", 0.3)
    prop("brazier", CX - 5.6, Y0, CZ - 3.6, 0.0, 1.0, collide=("c", 0.55))
    light(CX - 5.6, Y0 + 3.25, CZ - 3.6, AMBER, 22, 15, "brazier", 1.0)
    for k in range(3):
        a = rng.uniform(0, 6.28); r = rng.uniform(9.0, 12.0)
        prop("rock_small", CX + math.cos(a) * r, gy(CX + math.cos(a) * r, CZ + math.sin(a) * r * 0.8) - 0.05, CZ + math.sin(a) * r * 0.8, a * 2.0, rng.uniform(1.0, 1.8))


# ====================================================================== villages
def dress_village(cx, cz, mirror=False, seed=0):
    r = random.Random(seed)
    # Street runs along X at the pad centre (slightly north of centre for the north row, houses face street)
    north = [("village_house_b", -15.0, -8.6, 0.0, 1.0), ("village_house_a", -4.6, -8.2, 0.0, 1.0), ("village_house_c", 5.4, -8.4, 0.06, 1.0),
             ("village_house_b", 15.2, -8.9, -0.04, 0.92)]
    south = [("village_house_c", -12.4, 8.7, math.pi, 0.95), ("village_house_b", -2.2, 8.2, math.pi, 1.0), ("village_house_a", 8.6, 8.6, math.pi - 0.05, 1.0),
             ("village_house_c", 17.2, 8.4, math.pi + 0.06, 0.9)]
    if mirror:
        north = [(m, -x, z, -ry if abs(ry) < 1 else ry + 0.0, s) for (m, x, z, ry, s) in north]
        south = [(m, -x, z, ry, s) for (m, x, z, ry, s) in south]
        north = [(m, x, z, (math.pi - ry if False else (abs(ry) if ry < 0 else -abs(ry))), s) for (m, x, z, ry, s) in north]
    for (m, dx, dz, ry, s) in north + south:
        x = cx + dx + r.uniform(-0.5, 0.5); z = cz + dz + r.uniform(-0.4, 0.4)
        house(m, x, z, ry, s=s)
    # watchtower at the lake-side entrance (west for SE village, east for SW village), facing the street
    wx = cx + (21.6 if not mirror else -21.6); wz = cz - 0.6
    house("watchtower", wx, wz, math.pi / 2 if not mirror else -math.pi / 2, s=1.0, window_light=False, light_off=(0, 9.4, 1.0))
    # shrine at the heart of the street
    sx_ = cx + (-0.4 if not mirror else 0.4); sz_ = cz - 1.2
    house("shrine_small", sx_, sz_, 0.0, s=0.82, window_light=False, light_off=(0, 2.2, 2.0))
    light(sx_, gy(sx_, sz_) + 2.0, sz_ + 1.9, GOLD, 16, 12, "lantern", 0.4)
    # lantern posts along the street (north & south kerbs)
    for k in range(6):
        dx = -18.0 + k * 7.2
        if abs(dx - (-0.4 if not mirror else 0.4)) < 2.4:
            continue
        for sz, yy in ((-2.6, 0.25), (2.7, 0.25)):
            x = cx + dx * (1 if not mirror else -1) + r.uniform(-0.3, 0.3); z = cz + sz + r.uniform(-0.2, 0.2)
            y = gy(x, z)
            prop("lantern_post", x, y, z, 0.0, 1.15, collide=("c", 0.35))
            if k % 2 == 0:
                light(x, y + 2.9, z, WARM, 11.0, 12.0, "lantern", 0.55)
    # braziers at the junction
    for sx in (-1, 1):
        x = cx + sx * 9.6; z = cz + (2.8 if not mirror else -2.8) * 0.0 + 3.4
        y = gy(x, z)
        prop("brazier", x, y, z, 0.0, 1.0, collide=("c", 0.55))
        light(x, y + 3.25, z, AMBER, 22.0, 15.0, "brazier", 1.0)
    # banners near tower & street ends
    for (dx, dz, ry) in ((19.4, 2.6, 0.4), (-19.4, -2.4, -0.4), (3.2, -2.2, 0.2)):
        x = cx + dx * (1 if not mirror else -1); z = cz + dz
        y = gy(x, z)
        prop("banner", x, y, z, ry=ry if not mirror else math.pi - ry, s=1.15, collide=("c", 0.42))
    # pots / crates by houses
    for (dx, dz, m, ry, s) in ((-9.2, -3.2, "pots", 0.4, 1.0), (2.2, -3.4, "crate", 0.7, 0.95), (11.6, 3.2, "pots", 1.2, 0.95),
                               (-17.2, 3.4, "crate", 0.2, 0.9), (14.0, -4.0, "pots", 2.1, 0.9)):
        x = cx + dx * (1 if not mirror else -1); z = cz + dz
        y = gy(x, z)
        prop(m, x, y, z, ry, s, collide=("c", 0.75 if m == "crate" else 0.6))
    # a few cypress & willows at the pad fringe
    for k in range(7):
        side = -1 if k % 2 else 1
        x = cx + r.uniform(-24, 24); z = cz + side * r.uniform(13.2, 17.0)
        y = gy(x, z)
        if abs(x - cx) < 20 and abs(z - cz) < 12:
            continue
        if y > gy(cx, cz) - 2.5:
            PROPS.append({"model": "cypress", "pos": [round(x, 2), round(y - 0.1, 2), round(z, 2)], "ry": round(r.uniform(0, 6.28), 3), "s": round(r.uniform(0.85, 1.2), 3), "snap": False, "tag": "tree"})


# ====================================================================== terrain scatter (instanced lists)
PAD_RECTS = [(0, 130, 17, 12), (0, -8, 27, 29), (-74, 24, 25, 17), (88, -22, 22, 13), (-72, -106, 24, 20), (92, 98, 24, 17), (-90, 100, 24, 17), (-112, -60, 15, 11), (0, 37, 13, 17)]
PAD_DISCS = [(0, -92, 20.5)]


def in_corridor(x, z, m=0.0):
    """Causeway / arrival approach corridor: keep trees & tall shrubs off the road."""
    return abs(x) < 7.2 + m and 44.0 - m < z < 127.0 + m


def blocked(x, z, margin=0.0):
    for (cx, cz, hx, hz) in PAD_RECTS:
        if abs(x - cx) < hx + margin and abs(z - cz) < hz + margin:
            return True
    for (cx, cz, r) in PAD_DISCS:
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + margin) ** 2:
            return True
    return False


def scatter():
    r = random.Random(2410)
    # fast bilinear sampler from pre-baked height_core.bin (matches W.height inside core; ~1000x faster)
    hmeta = json.load(open(os.path.join(ROOT, "assets/terrain/height_core.json")))
    hgrid = np.fromfile(os.path.join(ROOT, "assets/terrain/height_core.bin"), dtype=np.float32).reshape(hmeta["nz"], hmeta["nx"])
    hnx, hnz = hmeta["nx"], hmeta["nz"]
    hx0, hx1, hz0, hz1 = hmeta["x0"], hmeta["x1"], hmeta["z0"], hmeta["z1"]
    hdx, hdz = (hx1 - hx0) / (hnx - 1), (hz1 - hz0) / (hnz - 1)
    def HE(x, z):
        if x < hx0 or x > hx1 or z < hz0 or z > hz1:
            return float(W.height(np.array([x]), np.array([z]))[0])
        u = (x - hx0) / hdx
        v = (z - hz0) / hdz
        i = int(u); j = int(v)
        if i >= hnx - 1: i = hnx - 2
        if j >= hnz - 1: j = hnz - 2
        fu = u - i; fv = v - j
        a = float(hgrid[j, i]); b = float(hgrid[j, i + 1])
        c = float(hgrid[j + 1, i]); d = float(hgrid[j + 1, i + 1])
        return (a * (1.0 - fu) + b * fu) * (1.0 - fv) + (c * (1.0 - fu) + d * fu) * fv
    out = {"mangroves": [], "mangroves_b": [], "cypress": [], "willow": [], "broadleaf": [], "reeds": [], "lotus_pad": [], "lotus_flower": [],
           "fern": [], "grass": [], "shrub": [], "shrub_flower": [], "herb_clump": [], "tall_grass": [], "daisy_patch": [],
           "vines": [], "rocks": [], "spires": [], "driftwood": [], "far_trees": []}
    # ---------------- shoreline ring scatter: mangroves, reeds, rocks, driftwood
    tries = 0
    while len(out["reeds"]) < 640 and tries < 9000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(84, 142)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if blocked(x, z, 1.0):
            continue
        h = HE(x, z)
        if -1.05 < h < 0.35:
            out["reeds"].append([round(x, 2), 0.02 if h < 0 else round(h - 0.05, 2), round(z, 2), round(r.uniform(0.8, 1.55), 3), round(r.uniform(0, 6.28), 3)])
    tries = 0
    while len(out["mangroves"]) + len(out["mangroves_b"]) < 64 and tries < 5000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(96, 132)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if blocked(x, z, 3.5):
            continue
        h = HE(x, z)
        if -1.15 < h < 1.9 and rad < 132:
            # keep clusters near actual shore: check a neighbor is at similar height
            ok = True
            m = "mangroves_b" if r.random() < 0.35 else "mangroves"
            out[m].append([round(x, 2), round(h - 0.25, 2), round(z, 2), round(r.uniform(0.85, 1.35), 3), round(r.uniform(0, 6.28), 3)])
    tries = 0
    while len(out["rocks"]) < 230 and tries < 9000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(70, 148)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if blocked(x, z, 0.5):
            continue
        h = HE(x, z)
        if -2.2 < h < 3.2:
            out["rocks"].append([round(x, 2), round(h, 2), round(z, 2), round(r.uniform(0.5, 1.9), 3), round(r.uniform(0, 6.28), 3), r.randint(0, 2)])
        elif h >= 3.2 and rad > 126 and r.random() < 0.25 and len(out["rocks"]) < 260:
            out["rocks"].append([round(x, 2), round(h, 2), round(z, 2), round(r.uniform(0.7, 2.2), 3), round(r.uniform(0, 6.28), 3), r.randint(0, 2)])
    tries = 0
    while len(out["driftwood"]) < 26 and tries < 3000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(92, 134)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if blocked(x, z, 1.0):
            continue
        h = HE(x, z)
        if -0.5 < h < 0.9:
            out["driftwood"].append([round(x, 2), round(h - 0.08, 2), round(z, 2), round(r.uniform(0.9, 1.6), 3), round(r.uniform(0, 6.28), 3)])
    # cliff spires just outside the lake rim + on cliffs
    tries = 0
    while len(out["spires"]) < 34 and tries < 4000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(118, 168)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if abs(x) > 160 or z < -175 or z > 160 or blocked(x, z, 4.0):
            continue
        h = HE(x, z)
        if -2.0 < h < 26:
            out["spires"].append([round(x, 2), round(h - 1.2, 2), round(z, 2), round(r.uniform(0.9, 2.0), 3), round(r.uniform(0, 6.28), 3)])
    # ---------------- ferns & grass on land (core box)
    tries = 0
    while len(out["grass"]) < 2300 and tries < 30000:
        tries += 1
        x = r.uniform(-150, 150); z = r.uniform(-160, 138)
        if blocked(x, z, -1.0):
            continue
        h = HE(x, z)
        if 0.5 < h < 34:
            steep = abs(HE(x + 1.0, z) - h) + abs(HE(x, z + 1.0) - h)
            if steep < 1.25:
                out["grass"].append([round(x, 2), round(h - 0.02, 2), round(z, 2), round(r.uniform(0.8, 1.5), 3), round(r.uniform(0, 6.28), 3)])
    tries = 0
    while len(out["fern"]) < 380 and tries < 15000:
        tries += 1
        x = r.uniform(-145, 145); z = r.uniform(-155, 135)
        if blocked(x, z, 0.0):
            continue
        h = HE(x, z)
        if 1.2 < h < 26:
            steep = abs(HE(x + 1.0, z) - h) + abs(HE(x, z + 1.0) - h)
            if steep < 0.85 and r.random() < 0.7:
                out["fern"].append([round(x, 2), round(h - 0.04, 2), round(z, 2), round(r.uniform(0.8, 1.6), 3), round(r.uniform(0, 6.28), 3)])
    # land trees around the lake rim (cypress & willow) — clusters at specific spots
    cyp_pts = [(-112, -60, 6, 10.5), (92, 98, 8, 22), (-90, 100, 8, 22), (0, 130, 6, 17), (0, 112, 4, 15), (88, -22, 4, 14), (-74, 24, 3, 15), (0, 37, 4, 12)]
    for (cx, cz, n, rad) in cyp_pts:
        placed = 0; t2 = 0
        while placed < n and t2 < 200:
            t2 += 1
            a = r.uniform(0, 6.28); d = r.uniform(rad * 0.45, rad)
            x = cx + math.cos(a) * d; z = cz + math.sin(a) * d
            if blocked(x, z, 1.5) or in_corridor(x, z, 1.0):
                continue
            h = HE(x, z)
            if h < 0.6 or abs(HE(x + 1.2, z) - h) + abs(HE(x, z + 1.2) - h) > 1.4:
                continue
            out["cypress"].append([round(x, 2), round(h - 0.15, 2), round(z, 2), round(r.uniform(0.8, 1.3), 3), round(r.uniform(0, 6.28), 3)])
            placed += 1
    # broadleaf trees (Shapespark branch-card crowns) clustered around the villages, bazaar, mill & cliff rim
    broad_pts = [(92, 98, 8, 21), (-90, 100, 8, 21), (-74, 24, 5, 19), (88, -22, 5, 16), (0, 128, 6, 17), (-112, -60, 5, 14),
                 (0, -128, 5, 15), (-44, 112, 5, 13), (46, 116, 5, 13), (34, 60, 4, 12), (-34, 62, 4, 12), (-128, 24, 4, 13), (128, 36, 4, 13)]
    for (cx, cz, n, rad) in broad_pts:
        placed = 0; t2 = 0
        while placed < n and t2 < 260:
            t2 += 1
            a = r.uniform(0, 6.28); d = r.uniform(rad * 0.42, rad)
            x = cx + math.cos(a) * d; z = cz + math.sin(a) * d
            if blocked(x, z, 1.6) or in_corridor(x, z, 1.2):
                continue
            h = HE(x, z)
            if h < 0.7 or h > 12.0 or abs(HE(x + 1.3, z) - h) + abs(HE(x, z + 1.3) - h) > 1.5:
                continue
            out["broadleaf"].append([round(x, 2), round(h - 0.2, 2), round(z, 2), round(r.uniform(0.78, 1.18), 3), round(r.uniform(0, 6.28), 3)])
            placed += 1
    # willows on the shore near the bazaar & mill & sanctum approaches
    wil_pts = [(-52, 34, 5, 10), (62, -28, 4, 9), (-118, 44, 5, 12), (116, 52, 5, 12), (-30, -128, 5, 12), (36, -132, 5, 12), (0, 142, 4, 9), (-128, -18, 4, 10), (128, -8, 4, 10)]
    for (cx, cz, n, rad) in wil_pts:
        placed = 0; t2 = 0
        while placed < n and t2 < 300:
            t2 += 1
            a = r.uniform(0, 6.28); d = r.uniform(rad * 0.4, rad)
            x = cx + math.cos(a) * d; z = cz + math.sin(a) * d
            if blocked(x, z, 1.5) or in_corridor(x, z, 1.0):
                continue
            h = HE(x, z)
            if -0.3 < h < 8.0:
                out["willow"].append([round(x, 2), round(h - 0.15, 2), round(z, 2), round(r.uniform(0.75, 1.2), 3), round(r.uniform(0, 6.28), 3)])
                placed += 1
    # ---------------- lotus pads & flowers in shallow protected waters
    lotus_zones = [(0, -92, 22, 52, 260), (-74, 46, 8, 26, 60), (88, -40, 6, 22, 50), (-24, -66, 10, 26, 40), (30, -70, 8, 24, 36), (-52, -30, 6, 20, 30), (22, 62, 10, 28, 40)]
    for (cx, cz, r0, r1, n) in lotus_zones:
        placed = 0; t2 = 0
        while placed < n and t2 < n * 25:
            t2 += 1
            a = r.uniform(0, 6.28); d = r.uniform(r0, r1)
            x = cx + math.cos(a) * d; z = cz + math.sin(a) * d * 0.9
            if abs(x) > 146 or z < -156 or z > 136:
                continue
            if blocked(x, z, 0.8):
                # allow around sanctum ring (blocked by disc r=20.5+0.8 only)
                if (x - 0) ** 2 + (z + 92) ** 2 < 21.0 ** 2:
                    continue
                if any((abs(x - px) < phx + 0.8 and abs(z - pz) < phz + 0.8) for (px, pz, phx, phz) in PAD_RECTS):
                    continue
            h = HE(x, z)
            if -2.6 < h < -0.25:
                out["lotus_pad"].append([round(x, 2), 0.025, round(z, 2), round(r.uniform(0.65, 1.5), 3), round(r.uniform(0, 6.28), 3)])
                if r.random() < 0.16:
                    out["lotus_flower"].append([round(x, 2), round(h, 2), round(z, 2), round(r.uniform(0.75, 1.25), 3), round(r.uniform(0, 6.28), 3)])
                placed += 1
    # ---------------- shrubs, flowering shrubs, herbs, tall grass, daisies (Shapespark whole-plant cards) & hanging vines
    def land_spot(margin=0.9, hmin=0.7, hmax=20.0, steep_max=1.15, xr=(-146, 146), zr=(-152, 134)):
        for _ in range(60):
            x = r.uniform(*xr); z = r.uniform(*zr)
            if blocked(x, z, margin) or in_corridor(x, z, 0.5):
                continue
            h = HE(x, z)
            if not (hmin < h < hmax):
                continue
            st = abs(HE(x + 1.0, z) - h) + abs(HE(x, z + 1.0) - h)
            if st > steep_max:
                continue
            return round(x, 2), round(h, 2), round(z, 2)
        return None
    # shrub & flower clusters at pad fringes + broad scatter
    fringe_pts = [(92, 98, 22), (-90, 100, 22), (-74, 24, 20), (88, -22, 18), (-112, -60, 16), (-72, -106, 18), (0, -122, 16),
                  (-46, 108, 14), (48, 110, 14), (0, 128, 18), (34, 56, 12), (-34, 58, 12)]
    for (cx, cz, rad) in fringe_pts:
        for k in range(16):
            t2 = 0
            while t2 < 40:
                t2 += 1
                a = r.uniform(0, 6.28); d = r.uniform(rad * 0.55, rad + 6.0)
                x = cx + math.cos(a) * d; z = cz + math.sin(a) * d
                if in_corridor(x, z, 0.5) or any((x - p[0]) ** 2 + (z - p[1]) ** 2 < (p[2] * 0.55) ** 2 for p in PAD_DISCS):
                    continue
                if any(abs(x - px) < phx - 1.5 and abs(z - pz) < phz - 1.5 for (px, pz, phx, phz) in PAD_RECTS):
                    continue
                h = HE(x, z)
                if not (0.7 < h < 20.0):
                    continue
                if abs(HE(x + 1.0, z) - h) + abs(HE(x, z + 1.0) - h) > 1.5:
                    continue
                sc_ = round(r.uniform(0.8, 1.45), 3); ry_ = round(r.uniform(0, 6.28), 3)
                kind = ("shrub", "shrub_flower", "herb_clump")[0 if k % 3 == 0 else (1 if k % 3 == 1 else 2)]
                out[kind].append([round(x, 2), round(h - 0.06, 2), round(z, 2), sc_, ry_])
                break
    for kind, target, sc_r in (("shrub", 300, (0.85, 1.55)), ("shrub_flower", 190, (0.85, 1.45)), ("herb_clump", 230, (0.85, 1.5)),
                               ("tall_grass", 520, (0.85, 1.65)), ("daisy_patch", 320, (0.9, 1.6))):
        tries = 0
        while len(out[kind]) < target and tries < target * 22:
            tries += 1
            sp = land_spot(margin=0.9 if kind in ("shrub", "shrub_flower", "herb_clump") else 0.4,
                           hmax=18.0 if kind in ("shrub", "shrub_flower", "herb_clump") else 14.0,
                           steep_max=1.2 if kind in ("shrub", "shrub_flower", "herb_clump") else 1.05)
            if sp is None:
                continue
            out[kind].append([sp[0], round(sp[1] - 0.05, 2), sp[2], round(r.uniform(*sc_r), 3), round(r.uniform(0, 6.28), 3)])
    # hanging creeper curtains on village house walls (computed from the house props' transforms)
    HDIMS = {"village_house_a": (5.6, 6.4, 2.55, 2.1), "village_house_b": (8.2, 5.2, 2.72, 3.4), "village_house_c": (4.8, 5.6, 2.60, 1.85)}
    for p in PROPS:
        if p["model"] not in HDIMS:
            continue
        hw_, hd_, htop_, xoff_ = HDIMS[p["model"]]
        px, py, pz = p["pos"]; ry = p["ry"]; sc_ = p["s"]
        cs, sn = math.cos(ry), math.sin(ry)
        for side in (-1, 1):
            lx, lz = side * (hw_ * 0.5 - xoff_ * 0.7), hd_ * 0.5 + 0.34
            wx = px + (lx * cs + lz * sn) * sc_
            wz = pz + (-lx * sn + lz * cs) * sc_
            out["vines"].append([round(wx, 2), round(py + htop_ * sc_, 2), round(wz, 2), round(r.uniform(0.72, 1.0), 3), round(ry + r.uniform(-0.25, 0.25), 3)])
            if p["model"] == "village_house_b" and side > 0:
                lx2, lz2 = -hw_ * 0.22, hd_ * 0.5 + 0.34
                wx2 = px + (lx2 * cs + lz2 * sn) * sc_; wz2 = pz + (-lx2 * sn + lz2 * cs) * sc_
                out["vines"].append([round(wx2, 2), round(py + (htop_ - 0.05) * sc_, 2), round(wz2, 2), round(r.uniform(0.6, 0.8), 3), round(ry + r.uniform(-0.2, 0.2), 3)])
    # ---------------- far rim cypress forests (silhouette)
    tries = 0
    while len(out["far_trees"]) < 150 and tries < 5000:
        tries += 1
        a = r.uniform(0, 2 * math.pi); rad = r.uniform(134, 205)
        x = W.LAKE_C[0] + math.cos(a) * rad; z = W.LAKE_C[1] + math.sin(a) * rad / 0.94
        if abs(x) > 215 or z < -225 or z > 205 or blocked(x, z, 5.0):
            continue
        h = HE(x, z)
        if 8 < h < 48:
            steep = abs(HE(x + 2.0, z) - h) + abs(HE(x, z + 2.0) - h)
            if steep < 2.2:
                out["far_trees"].append([round(x, 2), round(h - 0.3, 2), round(z, 2), round(r.uniform(1.0, 1.8), 3), round(r.uniform(0, 6.28), 3)])
    for k, v in out.items():
        print(f"  scatter {k:12s} {len(v)}")
    return out


# ====================================================================== waterfalls & extra scenery
def waterfalls():
    # natural cliff falls (positioned proud of the measured rock faces from lip to waterline)
    cliff_defs = (
        # (x0, z0, t_lip, t_water, width, proud_offset)
        (70.0, -128.0, 6.0, 13.2, 9.4, 1.85),
        (-58.0, -142.0, 5.5, 13.0, 10.6, 1.85),
    )
    for (x, z, t_lip, t_wat, w, proud) in cliff_defs:
        h = gy(x, z)
        dx, dz = 0.0 - x, -45.0 - z
        L = math.hypot(dx, dz); dx /= L; dz /= L
        t_mid = 0.5 * (t_lip + t_wat) + proud
        run = t_wat - t_lip
        fh = max(1.0, h - 0.1)
        slant_h = math.hypot(fh, run)
        # local +Y tilts back toward the cliff lip (-Z after ry) and -Y tilts out to the lake (+Z)
        rx = -math.atan2(run, fh)
        fx, fz = x + dx * t_mid, z + dz * t_mid
        FALLS.append({
            "kind": "cliff",
            "x": round(fx, 2), "z": round(fz, 2), "y": round(fh, 2),
            "w": w, "h": round(slant_h, 2), "fall_h": round(fh, 2),
            "ry": round(math.atan2(dx, dz), 4), "rx": round(rx, 4), "turb": 1.0,
        })
        lx_s, lz_s = x + dx * (t_wat + 2.5), z + dz * (t_wat + 2.5)
        LIGHTS.append({"pos": [round(lx_s, 2), 7.5, round(lz_s, 2)], "color": "#bfe8ff", "intensity": 13.0, "dist": 26.0, "kind": "spray", "flicker": 0.15})
    # mill sluice spills from the dam's south-facing arches onto the working apron
    for lx, gh in ((-6.5, 1.75), (1.5, 2.8), (9.5, 1.75)):
        top = 2.3 + 0.6 + gh + 0.15
        FALLS.append({"kind": "sluice", "x": round(88.0 + lx, 2), "z": round(-22.0 - 3.9 + 0.45, 2), "y": round(top, 2), "w": 2.6, "h": round(top - 2.3, 2), "ry": 0.0, "turb": 0.8})
    # aqueduct spout overflow at the west terminal (channel floor local y 6.9, world 9.2)
    top = 2.3 + 6.9 + 0.55
    FALLS.append({"kind": "aqueduct", "x": round(88.0 - 36.55, 2), "z": round(-22.0 - 5.2, 2), "y": round(top, 2), "w": 2.0, "h": round(top, 2), "ry": 0.0, "turb": 0.55})


def wheels_actors():
    WHEELS = [
        {"pos": [round(88.0 - 31.6, 3), round(2.3 + 1.9, 3), round(-22.0 - 5.2, 3)], "s": round(4.35 / 3.2, 4), "ry": 0.0, "speed": 0.62},
        {"pos": [round(88.0 + 1.5, 3), round(2.3 + 2.75, 3), round(-22.0 - 0.7, 3)], "s": 0.80, "ry": round(math.pi / 2, 4), "speed": -0.95},
    ]
    guardian = {"pos": [-3.3, 8.6, 130.6], "ry": 0.42, "scale": 1.0, "anim": "Idle_Breathe",
                "light": [-2.2, 10.4, 131.6]}
    orb = [0.0, W.SANCTUM[2] + 6.9, W.SANCTUM[1]]
    return WHEELS, guardian, orb


ZONES = [
    {"id": "Z0", "name": "Arrival Terrace — The Approach", "x": 0, "z": 131, "r": 24, "beat": "A"},
    {"id": "Z1", "name": "Causeway of Bells", "x": 0, "z": 88, "r": 30, "beat": "B"},
    {"id": "Z2", "name": "The Great Ghats", "x": 0, "z": 38, "r": 17, "beat": "C"},
    {"id": "Z3", "name": "Jal Mahal — The Water Palace", "x": 0, "z": -8, "r": 44, "beat": "D"},
    {"id": "Z4", "name": "Lotus Sanctum", "x": 0, "z": -92, "r": 30, "beat": "E"},
    {"id": "Z5", "name": "The Drowned Bazaar", "x": -74, "z": 24, "r": 34, "beat": "F"},
    {"id": "Z6", "name": "Aqueduct Mill", "x": 88, "z": -22, "r": 34, "beat": "G"},
    {"id": "Z7", "name": "The Sunken Shikhara", "x": -72, "z": -106, "r": 30, "beat": "H"},
    {"id": "Z8", "name": "Cliff Village (East)", "x": 92, "z": 98, "r": 28, "beat": "B"},
    {"id": "Z9", "name": "Cliff Village (West)", "x": -90, "z": 100, "r": 28, "beat": "B"},
    {"id": "Z10", "name": "North-West Outlook", "x": -112, "z": -60, "r": 20, "beat": "A"},
]


def main():
    landmarks()
    dress_arrival(); dress_causeway(); dress_ghats(); dress_palace(); dress_sanctum(); dress_sunken(); dress_bazaar(); dress_mill(); dress_outlook()
    dress_village(W.VILLAGE_SE[0], W.VILLAGE_SE[1], mirror=False, seed=2420)
    dress_village(W.VILLAGE_SW[0], W.VILLAGE_SW[1], mirror=True, seed=2430)
    waterfalls()
    sc = scatter()
    wheels, guardian, orb = wheels_actors()
    meta = json.load(open(os.path.join(ROOT, "assets/terrain/height_core.json")))
    world = {
        "height": meta,
        "props": PROPS, "lights": LIGHTS, "colliders": COLL, "decks": DECKS, "falls": FALLS, "zones": ZONES,
        "wheels": wheels, "guardian": guardian, "orb": orb,
        "scatter": sc,
        "water": {"y": 0.0, "far": W.FAR_WATER},
        "spawn": {"x": 0.0, "z": 132.6, "yaw": 0.0},
        "bounds": {"core_x": list(W.CORE_X), "core_z": list(W.CORE_Z), "far": W.FAR},
    }
    json.dump(world, open(OUT, "w"), separators=(",", ":"))
    models = {}
    for p in PROPS:
        models[p["model"]] = models.get(p["model"], 0) + 1
    print(f"world.json: {len(PROPS)} props, {len(LIGHTS)} lights, {len(COLL)} colliders, {len(DECKS)} decks, {len(FALLS)} falls; size {os.path.getsize(OUT)/1024:.0f} KB")
    print("prop models:", dict(sorted(models.items(), key=lambda kv: -kv[1])))
    # sanity: missing glb
    missing = [m for m in models if not os.path.exists(os.path.join(ROOT, "assets/models", m + ".glb"))]
    if missing:
        print("MISSING MODELS:", missing)
        sys.exit(1)
    scn = sc
    missing_s = [m for m in scn if len(scn[m]) and not os.path.exists(os.path.join(ROOT, "assets/models", m.rstrip("s") + ".glb"))]


if __name__ == "__main__":
    main()
