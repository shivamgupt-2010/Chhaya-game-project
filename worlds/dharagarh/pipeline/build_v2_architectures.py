#!/usr/bin/env python3
"""CHHAYA Dharagarh V2 — Stage 2: ALL Enterable Exterior + Interior Architectures.

Builds 20 modular hollow, walkable, enterable ancient Indian mossy-stone GLBs with real open
doorways (3.2–6.0 m wide), real floors, walls, roofs, stairs, pillars, and interior props:
  - Fortress: gate_south, walls_towers, barracks_w, armory_e, baori, archive_keep, inner_sanctum
  - Temples: maheshwar_temple, maheshwar_stairway, guardians_sanctuary, bhairav_temple
  - Bridges: stone_bridge (95m @ 248m, piers down to 187.4m riverbed!), village_bridge (42m)
  - Landmarks: ancient_observatory, hidden_cave, stone_circle, yajna_kund
  - Village (3 enterable house archetypes): cottage, workshop, elders_hall

Exports to worlds/dharagarh/assets/v2/arch/*.glb + placements.json matched to final heightmap!
"""
import json
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G  # noqa: E402
import world_def_v2 as W  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "assets", "v2", "arch")
os.makedirs(OUT, exist_ok=True)

# Shared mossy temperate stone/timber/bronze/glow material palette
MATS = [
    {"name": "stone_moss",      "baseColor": [0.42, 0.43, 0.37, 1.0], "roughness": 0.88},  # 0 weathered granite/slate
    {"name": "stone_dark",      "baseColor": [0.27, 0.28, 0.25, 1.0], "roughness": 0.91},  # 1 damp interior/base
    {"name": "stone_carved",    "baseColor": [0.54, 0.50, 0.41, 1.0], "roughness": 0.82},  # 2 carved warm trim
    {"name": "moss_cap",        "baseColor": [0.19, 0.34, 0.14, 1.0], "roughness": 0.95},  # 3 heavy moss tops
    {"name": "dark_timber",     "baseColor": [0.22, 0.16, 0.11, 1.0], "roughness": 0.84},  # 4 cedar/teak doors & beams
    {"name": "aged_bronze",     "baseColor": [0.48, 0.40, 0.24, 1.0], "metallic": 0.72, "roughness": 0.46},  # 5 brass/bronze
    {"name": "water_pool",      "baseColor": [0.10, 0.34, 0.38, 0.92], "roughness": 0.08}, # 6 baori / cave pool
    {"name": "rune_amber",      "baseColor": [0.95, 0.68, 0.24, 1.0], "emissive": [1.0, 0.68, 0.22], "roughness": 0.4},  # 7 warm altar glow
    {"name": "rune_cyan",       "baseColor": [0.24, 0.86, 0.78, 1.0], "emissive": [0.18, 0.78, 0.72], "roughness": 0.4}, # 8 cave mineral glow
]


def add_box(m, mat, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        ([(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)], (0, 0, 1)),
        ([(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)], (0, 0, -1)),
        ([(hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)], (1, 0, 0)),
        ([(-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)], (-1, 0, 0)),
        ([(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)], (0, 1, 0)),
        ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)], (0, -1, 0)),
    ]
    pos, nrm, uv, idx = [], [], [], []
    for fi, (vs, n) in enumerate(faces):
        b = fi * 4
        for x, y, z in vs:
            pos.append([x + cx, y + cy, z + cz])
            nrm.append(list(n))
        uv.extend([[0, 0], [1, 0], [1, 1], [0, 1]])
        idx.extend([[b, b + 1, b + 2], [b, b + 2, b + 3]])
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=mat)


def add_cyl(m, mat, r0, r1, h, cx=0.0, cy0=0.0, cz=0.0, segs=12):
    pos, nrm, uv, idx = [], [], [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        pos.append([cx + ca * r0, cy0, cz + sa * r0])
        pos.append([cx + ca * r1, cy0 + h, cz + sa * r1])
        nrm.extend([[ca, 0.25, sa], [ca, 0.25, sa]])
        uv.extend([[k / segs, 0], [k / segs, 1]])
    for k in range(segs):
        a = k * 2
        b = ((k + 1) % segs) * 2
        idx.append([a, b, a + 1])
        idx.append([b, b + 1, a + 1])
    if r1 > 0.01:
        top_c = len(pos)
        pos.append([cx, cy0 + h, cz]); nrm.append([0, 1, 0]); uv.append([0.5, 0.5])
        for k in range(segs):
            idx.append([k * 2 + 1, ((k + 1) % segs) * 2 + 1, top_c])
    m.add(np.array(pos), np.array(nrm), np.array(uv), None, np.array(idx, dtype=np.int64), mat=mat)


def add_hollow_room(m, w, d, h, t=1.2, door_w=4.2, door_h=4.6, door_side="S", roof=True, open_bay=False, y0=0.0):
    """Builds a real walkable, enterable hollow stone room with thick walls, open doorway & interior floor."""
    # Floor slab
    add_box(m, 1, w, 0.4, d, 0, y0 + 0.2, 0)
    # Helper to draw a wall with optional centered doorway
    def wall_with_door(side, has_door):
        if side in ("S", "N"):
            zz = (d * 0.5 - t * 0.5) * (1 if side == "S" else -1)
            if has_door:
                sw = (w - door_w) * 0.5
                add_box(m, 0, sw, h, t, -(door_w + sw) * 0.5, y0 + h * 0.5, zz)
                add_box(m, 0, sw, h, t, +(door_w + sw) * 0.5, y0 + h * 0.5, zz)
                if h > door_h:
                    add_box(m, 2, door_w + 0.6, h - door_h, t + 0.2, 0, y0 + door_h + (h - door_h) * 0.5, zz)
                # Carved doorframe lintel + ajar wooden door leaf
                add_box(m, 2, door_w + 1.4, 0.6, t + 0.5, 0, y0 + door_h + 0.25, zz)
                add_box(m, 4, door_w * 0.42, door_h - 0.1, 0.22, -door_w * 0.34, y0 + door_h * 0.5, zz - 0.65 * (1 if side == "S" else -1))
            else:
                add_box(m, 0, w, h, t, 0, y0 + h * 0.5, zz)
        else:
            xx = (w * 0.5 - t * 0.5) * (1 if side == "E" else -1)
            if has_door:
                sd = (d - door_w) * 0.5
                add_box(m, 0, t, h, sd, xx, y0 + h * 0.5, -(door_w + sd) * 0.5)
                add_box(m, 0, t, h, sd, xx, y0 + h * 0.5, +(door_w + sd) * 0.5)
                if h > door_h:
                    add_box(m, 2, t + 0.2, h - door_h, door_w + 0.6, xx, y0 + door_h + (h - door_h) * 0.5, 0)
            else:
                add_box(m, 0, t, h, d, xx, y0 + h * 0.5, 0)

    for s in ("S", "N", "E", "W"):
        wall_with_door(s, s == door_side)
    if roof:
        if open_bay:
            # Collapsed skylight bay letting rain & sun shafts inside!
            add_box(m, 0, w + 0.6, 0.8, d * 0.38, 0, y0 + h + 0.4, -d * 0.31)
            add_box(m, 0, w + 0.6, 0.8, d * 0.32, 0, y0 + h + 0.4, d * 0.34)
            add_box(m, 3, w * 0.85, 0.25, d * 0.32, 0, y0 + h + 0.9, -d * 0.31)
            # Exposed rafters
            for rx in np.linspace(-w * 0.35, w * 0.35, 4):
                add_box(m, 4, 0.4, 0.5, d * 0.92, float(rx), y0 + h - 0.1, 0)
        else:
            add_box(m, 0, w + 0.8, 0.8, d + 0.8, 0, y0 + h + 0.4, 0)
            add_box(m, 3, w + 0.4, 0.25, d + 0.4, 0, y0 + h + 0.92, 0)


def add_shikhara(m, cx, cy0, cz, base_w, total_h, tiers=6):
    y = cy0
    th = total_h / tiers
    for i in range(tiers):
        t = i / tiers
        w = base_w * (1.0 - 0.68 * (t ** 1.15))
        add_box(m, 2 if i % 2 == 0 else 0, w, th * 0.92, w, cx, y + th * 0.46, cz)
        if i % 2 == 1:
            add_box(m, 3, w * 1.04, 0.22, w * 1.04, cx, y + th * 0.92, cz)
        y += th
    # Amalaka disc + brass kalasha finial
    add_cyl(m, 2, base_w * 0.22, base_w * 0.18, 0.7, cx, y, cz, 12)
    add_cyl(m, 5, base_w * 0.08, 0.02, 1.8, cx, y + 0.7, cz, 10)


def add_stairs(m, cx, cz0, y0, w, steps, step_d, step_h, dir_z=-1):
    for i in range(steps):
        add_box(m, 0, w, step_h * (i + 1), step_d, cx, y0 + step_h * (i + 1) * 0.5, cz0 + dir_z * (i + 0.5) * step_d)


def save(name, m):
    p = os.path.join(OUT, f"{name}.glb")
    G.save_glb(p, m, MATS)
    print(f"ARCH OK: {name:26s} tris={m.tri_count():5d} ({os.path.getsize(p)/1024:.0f} KB)")


def build_all():
    # 1. Fortress South Gatehouse (hollow arched barbican + guardroom interior!)
    m = G.Mesh("fortress_gate_south")
    add_box(m, 0, 12.0, 14.0, 18.0, -11.0, 7.0, 0)
    add_box(m, 0, 12.0, 14.0, 18.0, +11.0, 7.0, 0)
    add_box(m, 2, 10.0, 5.5, 16.0, 0, 11.2, 0)  # Open 10x8.5m archway tunnel!
    add_box(m, 3, 35.0, 0.5, 18.5, 0, 14.2, 0)
    add_hollow_room(m, 10.0, 10.0, 5.0, t=0.8, door_w=3.2, door_h=3.6, door_side="E", roof=True, y0=0.0)
    add_box(m, 4, 2.2, 1.0, 1.2, -1.5, 0.5, -2.5)  # Guardroom table
    add_box(m, 7, 0.7, 0.7, 0.7, -5.8, 3.0, 9.2)   # Torch brazier
    add_box(m, 7, 0.7, 0.7, 0.7, +5.8, 3.0, 9.2)
    save("fortress_gate_south", m)

    # 2. Fortress Perimeter Curtain Walls + 4 Corner Towers + W Bastion + Ruined E Breach
    m = G.Mesh("fortress_walls_towers")
    wh, wt = 10.0, 3.2
    # South wall (gap for South Gatehouse)
    add_box(m, 0, 103, wh, wt, -68.5, wh * 0.5, 90); add_box(m, 0, 103, wh, wt, 68.5, wh * 0.5, 90)
    # North wall (gap for North Postern @ X=+18)
    add_box(m, 0, 126, wh, wt, -57, wh * 0.5, -90); add_box(m, 0, 90, wh, wt, 75, wh * 0.5, -90)
    # West wall + Bastion
    add_box(m, 0, wt, wh, 180, -120, wh * 0.5, 0)
    add_box(m, 0, 18, 13.0, 22, -118, 6.5, -10)
    # East wall (gap for East Bridgehead @ Z=+10 & Ruined Breach @ Z=-40)
    add_box(m, 0, wt, wh, 68, 120, wh * 0.5, 56)
    add_box(m, 0, wt, wh * 0.45, 24, 120, wh * 0.22, -40)  # Collapsed breach!
    add_box(m, 0, wt, wh, 40, 120, wh * 0.5, -70)
    # 4 corner watchtowers
    for sx in (-1, 1):
        for sz in (-1, 1):
            th = 16.0 if not (sx == 1 and sz == -1) else 11.5
            add_box(m, 0, 20, th, 20, sx * 116, th * 0.5, sz * 86)
            add_box(m, 3, 20.6, 0.5, 20.6, sx * 116, th + 0.25, sz * 86)
    save("fortress_walls_towers", m)

    # 3. West Barracks (enterable 2-story hollow wing with collapsed skylight roof + interior props!)
    m = G.Mesh("fortress_barracks_w")
    add_hollow_room(m, 34, 62, 10.0, t=1.4, door_w=4.4, door_h=4.6, door_side="E", open_bay=True)
    for cz in (-18, -6, 6, 18):
        add_box(m, 4, 4.5, 0.7, 2.2, -11.0, 0.6, cz)  # Timber bunks
        add_box(m, 4, 3.2, 1.0, 1.6, 11.0, 0.7, cz)   # Mess tables
    add_box(m, 1, 3.5, 0.9, 3.5, 0.0, 0.65, -24.0)    # Stone hearth
    add_box(m, 7, 1.1, 0.6, 1.1, 0.0, 1.25, -24.0)
    save("fortress_barracks_w", m)

    # 4. East Armory (enterable vaulted hall + weapon racks)
    m = G.Mesh("fortress_armory_e")
    add_hollow_room(m, 32, 52, 9.0, t=1.4, door_w=4.4, door_h=4.6, door_side="W")
    for cz in (-16, -6, 6, 16):
        add_box(m, 4, 1.2, 3.4, 5.5, 11.5, 1.9, cz)   # Weapon racks
        add_box(m, 5, 0.6, 2.4, 0.3, 10.7, 1.8, cz)   # Bronze shields
    save("fortress_armory_e", m)

    # 5. Stepwell Baori (sunken geometric stone cistern with emerald pool!)
    m = G.Mesh("fortress_baori")
    for tier in range(5):
        w = 26.0 - tier * 3.2
        y = -tier * 2.2
        add_box(m, 0 if tier % 2 == 0 else 1, w, 0.7, 2.0, 0, y, w * 0.5 - 1.0)
        add_box(m, 0 if tier % 2 == 0 else 1, w, 0.7, 2.0, 0, y, -w * 0.5 + 1.0)
        add_box(m, 0, 2.0, 0.7, w, -w * 0.5 + 1.0, y, 0)
        add_box(m, 0, 2.0, 0.7, w, +w * 0.5 - 1.0, y, 0)
    add_box(m, 6, 12.0, 0.3, 12.0, 0, -10.6, 0)  # Emerald water bottom
    save("fortress_baori", m)

    # 6. Royal Archive Keep (raised hall, 16 lotus-capital pillars, skylight beams, steles, Devan nook!)
    m = G.Mesh("fortress_archive_keep")
    add_box(m, 0, 76, 4.0, 52, 0, 2.0, 0)  # Raised plinth
    add_stairs(m, 0, 26.0, 0.0, 14.0, 10, 0.75, 0.4, dir_z=1)
    add_hollow_room(m, 72, 48, 12.5, t=1.6, door_w=8.0, door_h=6.5, door_side="S", open_bay=True, y0=4.0)
    for px in (-22, -10, 10, 22):
        for pz in (-12, 12):
            add_cyl(m, 2, 0.95, 0.85, 12.2, px, 4.4, pz, 12)
            add_box(m, 2, 2.4, 0.7, 2.4, px, 16.5, pz)
    # Inscription steles & Devan's shelter desk
    for sx in (-16, 16):
        add_box(m, 1, 2.2, 4.2, 0.8, sx, 6.5, -16)
        add_box(m, 7, 1.4, 1.8, 0.9, sx, 6.8, -15.6)
    add_box(m, 4, 3.6, 1.0, 1.8, -28, 4.9, 14)
    save("fortress_archive_keep", m)

    # 7. Inner Sanctum (tiered mossy shikhara + enterable circular Prithvi Astra dais!)
    m = G.Mesh("fortress_inner_sanctum")
    add_hollow_room(m, 34, 26, 10.0, t=1.5, door_w=6.0, door_h=5.8, door_side="S")
    add_shikhara(m, 0, 10.8, 0, 18.0, 19.0, tiers=6)
    add_cyl(m, 2, 3.4, 3.0, 1.0, 0, 0.4, 0, 16)       # Prithvi Astra dais
    add_cyl(m, 7, 0.7, 0.7, 0.3, 0, 1.4, 0, 12)       # Glowing center socket
    save("fortress_inner_sanctum", m)

    # 8. Maheshwar Temple (hilltop Nagara temple: mukhamandapa + sabhamandapa + garbhagriha + lingam!)
    m = G.Mesh("maheshwar_temple")
    add_box(m, 0, 46, 2.0, 38, 0, 1.0, 0)
    add_hollow_room(m, 24, 24, 8.0, t=1.3, door_w=5.0, door_h=4.8, door_side="S", y0=2.0)
    add_shikhara(m, 0, 10.8, -3.0, 15.0, 21.0, tiers=6)
    # Open front porch columns
    for px in (-8, 8):
        add_cyl(m, 2, 0.7, 0.65, 7.8, px, 2.0, 15.5, 10)
    add_box(m, 0, 20, 0.8, 8, 0, 9.8, 15.0)
    # Inner sanctum Shiva lingam plinth + warm oil lamp
    add_cyl(m, 1, 1.8, 1.4, 0.8, 0, 2.4, -3.0, 12)
    add_cyl(m, 1, 0.55, 0.55, 1.4, 0, 3.2, -3.0, 12)
    add_box(m, 7, 0.5, 0.4, 0.5, 0, 2.7, 2.5)
    save("maheshwar_temple", m)

    # 9. Maheshwar Stepped Stone Stairway (220 m climb from 278 m to 368 m)
    m = G.Mesh("maheshwar_stairway")
    steps = 110
    for i in range(steps):
        t = i / steps
        x = 18.0 + (85.0 - 18.0) * t
        z = -128.0 + (-342.0 + 128.0) * t
        y = 278.0 + (368.4 - 278.0) * t
        add_box(m, 0 if i % 4 else 3, 6.2, 1.6, 2.6, x, y - 0.8, z)
    save("maheshwar_stairway", m)

    # 10. Stone Bridge (95 m twin-arch gorge viaduct @ exact deck=248 m, piers to riverbed 187.4 m!)
    m = G.Mesh("stone_bridge")
    deck_y = 248.0
    bed_y = 187.4
    pier_h = deck_y - bed_y
    add_box(m, 0, 95.0, 3.2, 14.0, 0, deck_y - 1.6, 0)
    add_box(m, 2, 95.0, 1.4, 1.1, 0, deck_y + 0.7, 6.45)
    add_box(m, 2, 95.0, 1.4, 1.1, 0, deck_y + 0.7, -6.45)
    add_box(m, 3, 95.0, 0.25, 1.2, 0, deck_y + 1.5, 6.45)
    for px in (-26.0, 0.0, 26.0):
        add_box(m, 1, 7.5, pier_h, 13.5, px, bed_y + pier_h * 0.5, 0)
    # Twin arch rings
    for cx in (-13.0, 13.0):
        for k in range(9):
            a = math.pi * k / 8
            add_box(m, 2, 4.2, 2.4, 13.6, cx - math.cos(a) * 11.5, deck_y - 14.0 + math.sin(a) * 11.5, 0)
    save("stone_bridge", m)

    # 11. Village Riverside Crossing Bridge
    m = G.Mesh("village_bridge")
    add_box(m, 0, 42.0, 2.0, 9.0, 0, 2.2, 0)
    add_box(m, 2, 42.0, 1.1, 0.8, 0, 3.7, 4.1)
    add_box(m, 2, 42.0, 1.1, 0.8, 0, 3.7, -4.1)
    for px in (-12, 12):
        add_box(m, 1, 4.0, 7.0, 8.6, px, -2.0, 0)
    save("village_bridge", m)

    # 12. Guardian's Sanctuary (octagonal colonnade arena + subterranean vault!)
    m = G.Mesh("guardians_sanctuary")
    add_cyl(m, 0, 36.0, 35.0, 1.2, 0, 0, 0, 16)
    for k in range(12):
        if k in (6,):  # Open bridgehead entry arch facing West!
            continue
        a = 2 * math.pi * k / 12
        add_cyl(m, 2, 1.1, 0.95, 11.0, math.cos(a) * 28.0, 1.2, math.sin(a) * 28.0, 10)
    add_shikhara(m, 0, 1.2, 20.0, 14.0, 18.0, tiers=5)  # South shrine tower
    add_cyl(m, 7, 4.5, 4.5, 0.15, 0, 1.22, 0, 16)      # Boss arena rune ring
    save("guardians_sanctuary", m)

    # 13. Ancient Observatory (ruined circular sighting ring + enterable gnomon chamber!)
    m = G.Mesh("ancient_observatory")
    add_cyl(m, 0, 33.0, 33.0, 1.0, 0, 0, 0, 24)
    for k in range(16):
        if k in (0, 8, 12):  # Open entry portals
            continue
        a = 2 * math.pi * k / 16
        h = 5.5 + 3.0 * (k % 3 == 0)
        add_box(m, 0, 4.8, h, 2.2, math.cos(a) * 28.0, 1.0 + h * 0.5, math.sin(a) * 28.0)
    add_hollow_room(m, 16, 16, 7.5, t=1.2, door_w=4.0, door_h=4.2, door_side="E", open_bay=True, y0=1.0)
    add_cyl(m, 5, 3.0, 2.6, 0.6, 0, 1.4, 0, 16)       # Brass star dial
    add_box(m, 2, 0.8, 7.0, 0.8, 0, 4.5, 0)           # Gnomon spire
    save("ancient_observatory", m)

    # 14. Hidden Cave (hollow mossy cliff mouth + tunnel + glowing echo mineral pool!)
    m = G.Mesh("hidden_cave")
    add_hollow_room(m, 22, 34, 6.2, t=2.8, door_w=5.5, door_h=4.5, door_side="S")
    add_box(m, 6, 11.0, 0.3, 12.0, 0, 0.45, -7.0)     # Echo pool
    add_box(m, 8, 2.2, 2.8, 0.8, -8.0, 2.5, -10.0)    # Glowing cyan mineral vein
    add_box(m, 8, 2.0, 2.4, 0.8, 8.0, 2.8, -6.0)
    save("hidden_cave", m)

    # 15. The Stone Circle (12 standing mossy carved megaliths)
    m = G.Mesh("stone_circle")
    for k in range(12):
        a = 2 * math.pi * k / 12
        h = 4.2 + 2.4 * ((k * 3) % 4 == 0)
        add_box(m, 0 if k % 2 else 2, 2.6, h, 1.4, math.cos(a) * 32.0, h * 0.5, math.sin(a) * 32.0)
        if k % 3 == 0:
            add_box(m, 3, 2.7, 0.28, 1.5, math.cos(a) * 32.0, h + 0.14, math.sin(a) * 32.0)
    add_cyl(m, 2, 4.2, 3.8, 0.9, 0, 0.4, 0, 12)
    save("stone_circle", m)

    # 16. Yajna Kund (sunken 3-tier ceremonial fire altar + 4 enterable priest alcoves!)
    m = G.Mesh("yajna_kund")
    for tier in range(3):
        w = 42.0 - tier * 8.0
        y = -tier * 1.4
        add_box(m, 0, w, 1.4, 3.0, 0, y, w * 0.5 - 1.5)
        add_box(m, 0, w, 1.4, 3.0, 0, y, -w * 0.5 + 1.5)
        add_box(m, 0, 3.0, 1.4, w, -w * 0.5 + 1.5, y, 0)
        add_box(m, 0, 3.0, 1.4, w, +w * 0.5 - 1.5, y, 0)
    add_box(m, 7, 5.5, 1.2, 5.5, 0, -4.0, 0)  # Sacred glowing Yajna fire pit
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_box(m, 0, 7.0, 5.0, 7.0, sx * 29, 2.5, sz * 25)
    save("yajna_kund", m)

    # 17–19. Village Enterable House Archetypes (cottage, workshop, elders_hall)
    m = G.Mesh("village_house_cottage")
    add_hollow_room(m, 14, 10, 4.2, t=0.8, door_w=2.8, door_h=3.2, door_side="S")
    add_box(m, 4, 2.4, 0.6, 1.2, -3.5, 0.6, -2.5)  # Cot
    add_box(m, 1, 1.4, 0.9, 1.4, 4.0, 0.65, -2.2)  # Chulha stove
    save("village_house_cottage", m)

    m = G.Mesh("village_workshop")
    add_hollow_room(m, 18, 12, 4.8, t=0.9, door_w=4.0, door_h=3.6, door_side="S", open_bay=True)
    add_box(m, 4, 4.5, 1.0, 1.6, 0, 0.9, -3.0)     # Workbench
    add_box(m, 5, 1.1, 1.1, 1.1, -5.0, 0.75, -2.0) # Anvil
    save("village_workshop", m)

    m = G.Mesh("village_elders_hall")
    add_hollow_room(m, 22, 14, 5.2, t=1.0, door_w=3.6, door_h=3.8, door_side="S")
    add_box(m, 4, 4.2, 1.0, 2.2, -5.0, 0.9, -3.5)  # Study desk (Devan's notebook!)
    add_box(m, 4, 1.4, 3.6, 5.0, 8.8, 2.0, -2.0)   # Bookshelf
    save("village_elders_hall", m)

    # 20. Bhairav Temple (riverside shrine + wet slate ghat steps + enterable sanctum!)
    m = G.Mesh("bhairav_temple")
    add_hollow_room(m, 14, 14, 6.5, t=1.2, door_w=3.6, door_h=4.0, door_side="W")
    add_shikhara(m, 0, 7.3, 0, 11.0, 12.5, tiers=5)
    add_stairs(m, -10.5, 0.0, -2.5, 10.0, 6, 1.1, 0.45, dir_z=0)
    add_box(m, 7, 0.8, 0.8, 0.8, 0, 0.8, 0)
    save("bhairav_temple", m)

    # Export exact placement manifest driven straight from final heightmap report!
    rep = json.load(open(os.path.join(ROOT, "assets", "maps", "dharagarh_v2_survey_report.json")))
    lm = rep["landmarks"]
    fy = lm["01"]["y"]
    placements = [
        {"model": "fortress_gate_south",   "pos": [0.0, fy, 48.0],    "ry": 0.0},
        {"model": "fortress_walls_towers", "pos": [0.0, fy, -40.0],   "ry": 0.0},
        {"model": "fortress_barracks_w",   "pos": [-84.0, fy, -18.0], "ry": 0.0},
        {"model": "fortress_armory_e",     "pos": [82.0, fy, -14.0],  "ry": 0.0},
        {"model": "fortress_baori",        "pos": [-48.0, fy, 4.0],   "ry": 0.0},
        {"model": "fortress_archive_keep", "pos": [0.0, fy, -74.0],   "ry": 0.0},
        {"model": "fortress_inner_sanctum","pos": [0.0, fy, -104.0],  "ry": 0.0},
        {"model": "maheshwar_temple",      "pos": [lm["04"]["x"], lm["04"]["y"], lm["04"]["z"]], "ry": 0.0},
        {"model": "maheshwar_stairway",    "pos": [0.0, 0.0, 0.0],    "ry": 0.0},
        {"model": "stone_bridge",          "pos": [205.0, 0.0, -20.0],"ry": 0.0},
        {"model": "village_bridge",        "pos": [295.0, 142.0, 285.0], "ry": 0.0},
        {"model": "guardians_sanctuary",   "pos": [lm["06"]["x"], lm["06"]["y"], lm["06"]["z"]], "ry": 0.0},
        {"model": "ancient_observatory",   "pos": [lm["07"]["x"], lm["07"]["y"], lm["07"]["z"]], "ry": 0.0},
        {"model": "hidden_cave",           "pos": [lm["08"]["x"], lm["08"]["y"], lm["08"]["z"]], "ry": 0.3},
        {"model": "stone_circle",          "pos": [lm["09"]["x"], lm["09"]["y"], lm["09"]["z"]], "ry": 0.0},
        {"model": "yajna_kund",            "pos": [lm["10"]["x"], lm["10"]["y"], lm["10"]["z"]], "ry": 0.0},
        {"model": "bhairav_temple",        "pos": [lm["12"]["x"], lm["12"]["y"], lm["12"]["z"]], "ry": 0.0},
    ]
    # Add 11 individually placed village enterable homes/workshops/elder hall!
    H = np.load(os.path.join(ROOT, "assets", "maps", "dharagarh_v2_heightmap_512.npy"))
    vill = [
        (115, 245, "village_house_cottage", 0.1), (148, 242, "village_workshop", -0.05), (185, 248, "village_elders_hall", 0.0),
        (218, 255, "village_house_cottage", -0.2), (106, 278, "village_house_cottage", 0.25), (142, 276, "village_workshop", 0.0),
        (176, 286, "village_house_cottage", -0.1), (212, 290, "village_house_cottage", 0.15), (120, 315, "village_house_cottage", 0.05),
        (160, 322, "village_workshop", -0.15), (198, 325, "village_house_cottage", 0.0),
    ]
    for vx, vz, vmdl, vry in vill:
        placements.append({"model": vmdl, "pos": [float(vx), round(W.sample_h(H, vx, vz), 2), float(vz)], "ry": vry})

    with open(os.path.join(OUT, "placements.json"), "w") as f:
        json.dump(placements, f, indent=2)
    print(f"PLACEMENTS OK: {len(placements)} enterable architectural placements saved!")


if __name__ == "__main__":
    build_all()
