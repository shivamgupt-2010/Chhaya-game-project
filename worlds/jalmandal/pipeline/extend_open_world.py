#!/usr/bin/env python3
"""Extend Jalmandal's central citadel world.json into the full 2,100 x 2,100 m open-world
Hindu sacred Mandala kingdom:
  - True submergence heights on Jal Mahal, Ghats, Causeway, Sanctum, Sunken, Bazaar, Mill
  - 7 colossal Hindu monuments + Chand-Baori Stepwell + Ratha Chariot + Kalinga temples
  - 4 shattered sea-causeways + 32+ half-sunken arches, leaning shikharas & deepastambhas
  - 8 Memory Pool fast-travel shrines + abandoned lighting balance
  - 4 Varunesh gorge waterfalls + outer 2.1 km shoreline/island flora scatter
"""
import os, sys, math, json, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def as W

ROOT = W.ROOT
WJ = os.path.join(ROOT, "assets/world.json")
HMETA = os.path.join(ROOT, "assets/terrain/height_core.json")
HBIN = os.path.join(ROOT, "assets/terrain/height_core.bin")


def main():
    w = json.load(open(WJ))
    meta = json.load(open(HMETA))
    hgrid = np.fromfile(HBIN, dtype=np.float32).reshape(meta["nz"], meta["nx"])
    nx, nz = meta["nx"], meta["nz"]
    x0, x1, z0, z1 = meta["x0"], meta["x1"], meta["z0"], meta["z1"]
    dx, dz = (x1 - x0) / (nx - 1), (z1 - z0) / (nz - 1)

    def HE(x, z):
        if x < x0 or x > x1 or z < z0 or z > z1:
            return float(W.height(np.array([x]), np.array([z]))[0])
        u = (x - x0) / dx
        v = (z - z0) / dz
        i = min(nx - 2, max(0, int(u)))
        j = min(nz - 2, max(0, int(v)))
        fu, fv = u - i, v - j
        a, b = float(hgrid[j, i]), float(hgrid[j, i + 1])
        c, d = float(hgrid[j + 1, i]), float(hgrid[j + 1, i + 1])
        return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv

    # 1. Update world bounds, water size & height metadata to full 2,100 x 2,100 m
    w["height"] = meta
    w["bounds"] = {"core_x": list(W.CORE_X), "core_z": list(W.CORE_Z), "far": W.FAR}
    w["water"] = {"y": 0.0, "far": W.FAR_WATER}
    w["chunks"] = "/assets/terrain/chunks.json"

    # 2. Submerge central citadel landmarks accurately (keeping Arrival & Villages dry!)
    sub_shift = {
        "ghats": -1.68,      # bottom half of great steps completely underwater
        "causeway": -0.82,   # lower span dips almost flush with water
    }
    for p in w["props"]:
        t = p.get("tag")
        if t in sub_shift:
            p["pos"][1] = round(p["pos"][1] + sub_shift[t], 3)
        # subtle subsidence tilt recorded in world.json (supported by app.js!)
        if t == "sunken":
            p["rx"] = 0.045
            p["rz"] = -0.055
        elif t == "bazaar":
            p["rz"] = 0.012
        # shift attached central props down by matching delta on ghats/palace/sanctum/bazaar/mill
    for d in w["decks"]:
        if d.get("t") == "box" and abs(d["x"]) < 30 and abs(d["z"] + 8) < 30:
            d["y"] = 0.72
        elif d.get("t") == "disc" and abs(d["z"] + 92) < 5:
            d["y"] = round(d["y"] - 1.38, 2)
        elif d.get("t") == "box" and abs(d["x"] + 74) < 30 and abs(d["z"] - 24) < 20:
            d["y"] = 0.14
        elif d.get("t") == "box" and abs(d["x"] - 88) < 30 and abs(d["z"] + 22) < 20:
            d["y"] = 0.65

    # Abandoned mood lighting: dim ~55% of minor village/lantern lights so ruins feel forsaken
    rng = random.Random(2026)
    new_lights = []
    for l in w["lights"]:
        k = l.get("kind", "")
        if k in ("window", "lantern") and rng.random() < 0.50:
            l["intensity"] = round(l["intensity"] * 0.42, 2)
            new_lights.append(l)
        else:
            new_lights.append(l)
    w["lights"] = new_lights

    # 3. Helper to add open-world props & lights
    PROPS = w["props"]
    LIGHTS = w["lights"]

    def add_prop(model, x, y, z, ry=0.0, s=1.0, tag=None, rx=0.0, rz=0.0):
        p = {"model": model, "pos": [round(x, 2), round(y, 2), round(z, 2)], "ry": round(ry, 4), "s": round(s, 4), "snap": False}
        if tag:
            p["tag"] = tag
        if rx:
            p["rx"] = round(rx, 4)
        if rz:
            p["rz"] = round(rz, 4)
        PROPS.append(p)

    def add_light(x, y, z, color, intensity, dist, kind="rune", flicker=0.2):
        LIGHTS.append({"pos": [round(x, 2), round(y, 2), round(z, 2)], "color": color, "intensity": intensity, "dist": dist, "kind": kind, "flicker": flicker})

    # 4. Place ALL 7 Colossal Hindu Sacred Monuments + Major Outer Architectures
    add_prop("varunesh_colossus", W.VARUNESH[0], 0.5, W.VARUNESH[1], ry=0.0, s=1.0, tag="varunesh")
    add_light(0.0, 52.0, -640.0, "#7ff0ff", 65.0, 140.0, "orb", 0.25)

    add_prop("mahadwara_gopuram", W.GOPURAM[0], 6.0, W.GOPURAM[1], ry=math.pi, s=1.0, tag="gopuram")
    add_light(0.0, 26.0, 650.0, "#ffbe7a", 42.0, 95.0, "lantern", 0.35)

    add_prop("sheshanaga_sanctum", W.NAGA_SAROVAR[0], -0.4, W.NAGA_SAROVAR[1], ry=0.45, s=1.0, tag="naga")
    add_light(W.NAGA_SAROVAR[0], 8.5, W.NAGA_SAROVAR[1], "#5fe6ff", 48.0, 85.0, "orb", 0.3)

    add_prop("surya_colossus", W.SURYA_COLOSSUS[0], -0.5, W.SURYA_COLOSSUS[1], ry=-0.65, s=1.0, tag="surya")
    add_light(W.SURYA_COLOSSUS[0] - 12, 62.0, W.SURYA_COLOSSUS[1] + 5, "#ffe29c", 52.0, 110.0, "orb", 0.15)

    add_prop("makara_guardian", W.MAKARA_W[0], -0.2, W.MAKARA_W[1], ry=0.22, s=1.0, tag="makara_w")
    add_prop("makara_guardian", W.MAKARA_E[0], -0.2, W.MAKARA_E[1], ry=-0.22, s=1.0, tag="makara_e")

    add_prop("kurma_mandapa", W.KURMA_ISLAND[0], 0.6, W.KURMA_ISLAND[1], ry=0.6, s=1.0, tag="kurma")
    add_light(W.KURMA_ISLAND[0], 24.0, W.KURMA_ISLAND[1], "#88f4ff", 46.0, 85.0, "orb", 0.2)

    add_prop("trishul_monolith", W.TRISHUL_SHALLOWS[0], -0.2, W.TRISHUL_SHALLOWS[1], ry=0.9, s=1.0, tag="trishul")
    add_light(W.TRISHUL_SHALLOWS[0] + 6, 16.0, W.TRISHUL_SHALLOWS[1], "#ffae6a", 30.0, 60.0, "lantern", 0.3)

    add_prop("chand_baori", W.STEPWELL[0], 0.0, W.STEPWELL[1], ry=0.0, s=1.0, tag="stepwell")
    add_light(W.STEPWELL[0], 2.5, W.STEPWELL[1], "#44f2d8", 55.0, 80.0, "orb", 0.3)

    add_prop("ratha_chariot", W.CHARIOT_RUIN[0], -0.4, W.CHARIOT_RUIN[1], ry=-1.2, s=1.0, tag="chariot")
    add_light(W.CHARIOT_RUIN[0], 6.5, W.CHARIOT_RUIN[1], "#ffb66e", 26.0, 50.0, "lantern", 0.4)

    # Half-sunken Kalinga temple clusters
    add_prop("sunken_cluster", W.TEMPLE_NE[0], -0.6, W.TEMPLE_NE[1], ry=0.4, s=1.0, tag="temple_ne")
    add_prop("sunken_cluster", W.TEMPLE_NW[0], -0.7, W.TEMPLE_NW[1], ry=-0.8, s=0.92, tag="temple_nw")

    # Abandoned mossy cliffside ashrams
    for (ax, az, ary) in [(W.ASHRAM_SE[0], W.ASHRAM_SE[1], -0.5), (-610, -255, 0.7), (645, -240, -1.1)]:
        add_prop("ruin_ashram", ax, HE(ax, az) - 0.15, az, ry=ary, s=1.15, tag="ashram")
        add_light(ax, HE(ax, az) + 2.4, az, "#ffb066", 18.0, 28.0, "lantern", 0.5)

    # 5. Four Shattered Pillared Sea-Causeways radiating N / S / E / W
    # South route: Arrival (145) -> Mahadwara (620)
    for z in range(195, 610, 48):
        add_prop("ruin_bridge_span", rng.uniform(-3.0, 3.0), -0.35, z, ry=math.pi * 0.5 + rng.uniform(-0.08, 0.08), s=1.15, rz=rng.uniform(-0.03, 0.03))
    # North route: Sanctum (-125) -> Varunesh lagoon (-515)
    for z in range(-155, -520, -58):
        add_prop("ruin_bridge_span", rng.uniform(-4.0, 4.0), -0.55, z, ry=math.pi * 0.5 + rng.uniform(-0.1, 0.1), s=1.12, rz=rng.uniform(-0.04, 0.04))
    # West route: Bazaar (-120) -> Trishul Shallows (-580)
    for x in range(-165, -575, -62):
        add_prop("ruin_bridge_span", x, -0.5, rng.uniform(-20, 10), ry=rng.uniform(-0.09, 0.09), s=1.12)
    # East route: Mill (135) -> Ratha Chariot (515)
    for x in range(175, 515, 60):
        add_prop("ruin_bridge_span", x, -0.45, rng.uniform(-28, -8), ry=rng.uniform(-0.09, 0.09), s=1.12)

    # 6. 34 Scattered Half-Sunken Sacred Ruins ringing the 2.1 km lake (organic, broken, tilted)
    ruin_models = ["ruin_arch_sea", "ruin_shikhara_lean", "ruin_deepastambha", "ruin_arch_sea", "broken_arch", "pillar_broken"]
    placed = 0
    tries = 0
    while placed < 34 and tries < 2000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(175, 690)
        rx_ = math.cos(a) * rad
        rz_ = math.sin(a) * rad
        h = HE(rx_, rz_)
        if -5.8 < h < 1.2:
            m_name = ruin_models[placed % len(ruin_models)]
            add_prop(m_name, rx_, max(-1.8, h * 0.25 - 0.35), rz_,
                     ry=rng.uniform(0, 2 * math.pi), s=rng.uniform(0.95, 1.85),
                     rx=rng.uniform(-0.06, 0.06), rz=rng.uniform(-0.08, 0.08))
            if m_name == "ruin_deepastambha" and placed % 2 == 0:
                add_light(rx_, 8.5, rz_, "#ffba74", 20.0, 32.0, "lantern", 0.5)
            placed += 1

    # 7. Eight Memory Pool Fast-Travel Shrines (CHHAYA lore tie-in!)
    MEMORY_POOLS = [
        {"id": "citadel", "name": "Jal Mahal (Flooded Court)", "x": 0.0, "z": 18.0, "y": 1.2, "beat": "D"},
        {"id": "varunesh", "name": "Varunesh Gorge", "x": 0.0, "z": -560.0, "y": 0.8, "beat": "E"},
        {"id": "gopuram", "name": "Mahadwara Twin Gopurams", "x": 0.0, "z": 605.0, "y": 6.4, "beat": "A"},
        {"id": "naga", "name": "Naga Sarovar", "x": -465.0, "z": -395.0, "y": 0.8, "beat": "H"},
        {"id": "surya", "name": "Surya Colossus", "x": 455.0, "z": -355.0, "y": 0.8, "beat": "B"},
        {"id": "kurma", "name": "Kurma Chakra Island", "x": -445.0, "z": 365.0, "y": 2.4, "beat": "E"},
        {"id": "trishul", "name": "Trishul Shallows", "x": -620.0, "z": -30.0, "y": 0.9, "beat": "C"},
        {"id": "stepwell", "name": "Chand-Baori Stepwell", "x": 460.0, "z": 318.0, "y": 4.4, "beat": "F"},
    ]
    w["memory_pools"] = MEMORY_POOLS
    for mp in MEMORY_POOLS:
        add_prop("memory_pool", mp["x"], mp["y"] - 0.35, mp["z"], ry=0.0, s=1.0, tag="memory_pool")
        add_light(mp["x"], mp["y"] + 2.2, mp["z"], "#5fe6ff", 28.0, 34.0, "orb", 0.35)

    # 8. Replace old isolated cylinder-butte waterfalls with 4 dramatic north canyon gorge falls!
    w["falls"] = [
        {"kind": "cliff", "x": -52.0, "z": -632.0, "y": 58.0, "w": 20.0, "h": 62.0, "fall_h": 58.0, "ry": 0.16, "rx": -0.22, "turb": 1.15},
        {"kind": "cliff", "x": 52.0, "z": -632.0, "y": 58.0, "w": 20.0, "h": 62.0, "fall_h": 58.0, "ry": -0.16, "rx": -0.22, "turb": 1.15},
        {"kind": "cliff", "x": -195.0, "z": -745.0, "y": 52.0, "w": 16.0, "h": 55.0, "fall_h": 52.0, "ry": 0.25, "rx": -0.24, "turb": 1.0},
        {"kind": "cliff", "x": 215.0, "z": -732.0, "y": 54.0, "w": 16.0, "h": 57.0, "fall_h": 54.0, "ry": -0.25, "rx": -0.24, "turb": 1.0},
        # keep mill sluices & aqueduct
        {"kind": "sluice", "x": 81.5, "z": -25.45, "y": 3.15, "w": 2.6, "h": 2.5, "ry": 0.0, "turb": 0.8},
        {"kind": "sluice", "x": 89.5, "z": -25.45, "y": 4.2, "w": 2.6, "h": 3.55, "ry": 0.0, "turb": 0.8},
        {"kind": "sluice", "x": 97.5, "z": -25.45, "y": 3.15, "w": 2.6, "h": 2.5, "ry": 0.0, "turb": 0.8},
        {"kind": "aqueduct", "x": 51.45, "z": -27.2, "y": 8.1, "w": 2.0, "h": 8.1, "ry": 0.0, "turb": 0.55},
    ]

    # 9. Expand natural vegetation scatter across the full 2,100 x 2,100 m islands & rims!
    sc = w["scatter"]
    extra_defs = [
        ("cypress", 180, 3.0, 48.0, 1.4, 2.5),
        ("broadleaf", 150, 1.2, 26.0, 1.25, 2.1),
        ("willow", 95, -0.2, 4.5, 1.0, 1.6),
        ("mangroves", 110, -1.2, 1.2, 1.0, 1.55),
        ("shrub", 280, 0.8, 32.0, 1.1, 2.0),
        ("shrub_flower", 160, 0.8, 22.0, 1.0, 1.8),
        ("reeds", 320, -1.1, 0.35, 1.0, 1.8),
        ("lotus_pad", 320, -3.8, -0.25, 0.9, 1.9),
        ("lotus_flower", 75, -3.5, -0.25, 0.9, 1.5),
        ("spires", 52, -3.0, 26.0, 1.4, 3.2),
        ("rocks", 220, -2.5, 28.0, 0.9, 2.8),
    ]
    for (key, count, hmin, hmax, s0, s1) in extra_defs:
        added = 0
        t2 = 0
        while added < count and t2 < count * 35:
            t2 += 1
            x = rng.uniform(-960, 960)
            z = rng.uniform(-960, 960)
            if abs(x) < 165 and abs(z) < 165:
                continue  # keep central citadel scatter untouched
            if abs(x - W.STEPWELL[0]) < 52 and abs(z - W.STEPWELL[1]) < 52:
                continue  # keep Chand-Baori crisp & clear
            h = HE(x, z)
            if not (hmin < h < hmax):
                continue
            y_val = 0.025 if key == "lotus_pad" else (0.04 if key == "lotus_flower" else round(h - 0.12, 2))
            item = [round(x, 1), y_val, round(z, 1), round(rng.uniform(s0, s1), 3), round(rng.uniform(0, 6.28), 3)]
            if key == "rocks":
                item.append(rng.randint(0, 2))
            sc[key].append(item)
            added += 1

    # Add 8 outer sacred zones to ZONES
    w["zones"].extend([
        {"id": "Z11", "name": "Varunesh Gorge — The Lord of Waters", "x": 0, "z": -640, "r": 120, "beat": "E"},
        {"id": "Z12", "name": "Mahadwara — Broken Twin Gopurams", "x": 0, "z": 660, "r": 110, "beat": "A"},
        {"id": "Z13", "name": "Naga Sarovar — Sheshanaga Sanctum", "x": -510, "z": -430, "r": 95, "beat": "H"},
        {"id": "Z14", "name": "Surya Colossus — Drowned Shallows", "x": 500, "z": -390, "r": 95, "beat": "B"},
        {"id": "Z15", "name": "Kurma Island — Sudarshan Chakra", "x": -490, "z": 380, "r": 100, "beat": "E"},
        {"id": "Z16", "name": "Trishul Shallows — Shankha Arch", "x": -670, "z": -55, "r": 95, "beat": "C"},
        {"id": "Z17", "name": "Chand-Baori — Grand Memory Stepwell", "x": 460, "z": 370, "r": 90, "beat": "F"},
        {"id": "Z18", "name": "Broken Ratha Chariot Pavilion", "x": 580, "z": -30, "r": 85, "beat": "G"},
    ])

    json.dump(w, open(WJ, "w"), separators=(",", ":"))
    print(f"OPEN WORLD 2.1km world.json: {len(w['props'])} props, {len(w['lights'])} lights, {len(w['falls'])} falls, {len(w['zones'])} zones, {len(w['memory_pools'])} memory pools; {os.path.getsize(WJ)/1024:.0f} KB")
    print("Scatter totals:", {k: len(v) for k, v in sc.items()})


if __name__ == "__main__":
    main()
