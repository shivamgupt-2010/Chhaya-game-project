#!/usr/bin/env python3
"""Jalmandal Phase 2+3 — Colossal Hindu Sacred Monuments, Stepwell, Chariot & Sunken Ruins.

All models are procedurally sculpted sandstone/bronze-patina monoliths using ruin_ops.py
so every landmark feels ancient, broken, mossy, abandoned, and monumental across the
2,100 x 2,100 m Mandala open world (without bloating mobile tri/memory budgets).

Outputs in assets/models/:
  - varunesh_colossus.glb   (~105 m seated Lord of Waters carved into north cliff)
  - mahadwara_gopuram.glb   (~82 m twin broken Dravidian gateway towers)
  - sheshanaga_sanctum.glb  (~55 m span, 7 coiled hooded Naga arches in deep water)
  - surya_colossus.glb      (~68 m standing Vishnu/Surya waist-deep, tilted 6 deg)
  - makara_guardian.glb     (~34 m kneeling water guardian flanking sea-causeway)
  - kurma_mandapa.glb       (~120 m wide turtle island shrine + Sudarshan Chakra ring)
  - trishul_monolith.glb    (~52 m fallen bronze-patina Trishul + Shankha arch)
  - chand_baori.glb         (~90x90 m geometric flooded stepwell plunging to -14 m)
  - ratha_chariot.glb       (broken stone chariot mandapa with 10 m carved wheels)
  - sunken_cluster.glb      (Kalinga panchayatana half-submerged temple cluster)
  - ruin_arch_sea.glb       (modular broken drowned arch)
  - ruin_shikhara_lean.glb  (modular leaning sunken shikhara tower)
  - ruin_deepastambha.glb   (modular broken lamp pillar rising from lake)
  - ruin_bridge_span.glb    (collapsed stone viaduct bay patched with timber planks)
  - ruin_ashram.glb         (mossy abandoned cliffside ashram cell cluster)
  - memory_pool.glb         (glowing carved Sudarshan Chakra lotus-ring fast-travel pool)
"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glb as G
from propkit import MI, std_materials, box, cyl, tube, lathe, blob, save, tint_col
from ruin_ops import broken_wall, fallen_rubble, cracked_pillar, ruined_arch, rotting_plank_bridge, hanging_roots

MATS = std_materials()
PI = math.pi


def _m():
    return (
        MI["temple_stone"],
        MI["temple_stone_dark"],
        MI["temple_stone_red"],
        MI["wet_stone_dark"],
        MI["moss"] if "moss" in MI else MI["wet_stone"],
        MI["bronze"],
        MI["bronze_gold"],
        MI["wood"],
        MI["rope"] if "rope" in MI else MI["wood"],
        MI["bark"],
        MI["orb_glow"],
        MI["rune_cyan"],
        MI["lantern_glow"],
    )


# ------------------------------------------------------------------ 1. Varunesh Colossus (105 m)
def build_varunesh_colossus():
    rng = random.Random(3101)
    m = G.Mesh("varunesh_colossus")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Monumental stepped rock pedestal merging into the north cliff
    box(m, WS, (74, 18, 48), (0, 6, -12), uv=0.06, col=(0.76, 0.80, 0.82), bevel=1.8)
    box(m, STD, (58, 12, 36), (0, 20, -10), uv=0.07, bevel=1.4)
    # Lotus seat (padmasana petals)
    for i in range(16):
        a = 2 * PI * i / 16
        box(m, STR if i % 2 == 0 else ST, (10.5, 5.2, 7.5),
            (math.cos(a) * 24, 27.5, -6 + math.sin(a) * 14),
            ry=-a, rx=0.35, uv=0.12, bevel=0.6)
    # Crossed meditative legs (massive sculpted monoliths)
    for sx in (-1, 1):
        tube(m, ST, [(sx * 10, 31, -4), (sx * 24, 32.5, 4), (sx * 8, 33.5, 13)],
             [8.2, 6.8, 5.4], seg=10, uv=0.12, col=tint_col(rng, 0.05, cool=0.04))
    # Broad sacred torso + carved stone shoulder shawl
    lathe(m, ST, [(14.5, 0), (13.2, 10), (17.5, 22), (20.2, 34), (17.0, 42), (9.5, 46)],
          center=(0, 31, -5), seg=14, uv=0.10, sx=1.18, sz=0.72)
    # Bronze sacred necklace & glowing cyan Jal-Astra chest sigil
    for i in range(9):
        a = PI * 0.18 + PI * 0.64 * i / 8
        box(m, BG, (3.2, 3.0, 1.6), (math.cos(a - PI * 0.5) * 13.5, 63 - math.sin(a) * 5.0, 6.8),
            ry=0, uv=0.4, bevel=0.3)
    cyl(m, RU, 3.2, 3.2, 1.0, center=(0, 56.5, 9.2), seg=12, uv=0.8)
    # Four arms (2 resting holding cracked lotus water-bowl pouring falls; 2 broken/raised!)
    for sx in (-1, 1):
        # lower arms cradling giant lotus bowl
        tube(m, ST, [(sx * 18, 63, -2), (sx * 26, 48, 4), (sx * 12, 41, 14)],
             [5.2, 4.4, 3.6], seg=9, uv=0.12)
        # upper arms (west intact raised mudra, east partially broken at elbow!)
        if sx < 0:
            tube(m, ST, [(-21, 66, -6), (-36, 72, -3), (-33, 88, 2)],
                 [4.8, 4.0, 3.2], seg=8, uv=0.12)
            box(m, BR, (5.2, 7.2, 3.4), (-33, 91, 2.5), rz=0.12, uv=0.25, bevel=0.5)
        else:
            tube(m, ST, [(21, 66, -6), (34, 70, -3)], [4.8, 3.8], seg=8, uv=0.12)
    # Giant cracked lotus water bowl at lap
    lathe(m, BR, [(4.0, 0), (11.0, 4.0), (14.2, 8.5), (12.8, 9.2), (9.5, 4.8)],
          center=(0, 36.0, 15.0), seg=16, uv=0.2)
    orb_y = 48.0
    blob(m, ORB, (0, orb_y, 15.0), 3.6, seed=77, squash=(1, 1, 1), rough=0.05, seg=12, rings=8)
    # Serene monolithic head + tiered kirita-mukuta crown (slightly chipped)
    lathe(m, ST, [(6.8, 0), (8.6, 5.0), (9.4, 12.0), (8.4, 17.5), (6.0, 20.5)],
          center=(0, 74.5, -2.5), seg=12, uv=0.14, sx=0.92, sz=1.05)
    # Tiered crown & prabhavali halo arch
    for k, (r0, h0, y0) in enumerate(((10.5, 4.5, 92), (8.2, 4.8, 96.5), (5.5, 4.5, 101.0), (2.8, 5.0, 105.5))):
        cyl(m, BG if k % 2 == 0 else STD, r0, r0 * 0.78, h0, center=(0, y0, -2.5), seg=10, uv=0.18)
    # Towering broken prabhavali halo behind head
    for i in range(17):
        if i in (12, 13):
            continue  # chipped missing halo stones
        a = -PI * 0.12 + PI * 1.24 * i / 16
        box(m, STR if i % 3 == 0 else STD, (6.5, 7.2, 4.2),
            (math.cos(a) * 34.0, 68.0 + math.sin(a) * 38.0, -14.0),
            rz=a - PI * 0.5, uv=0.10, bevel=0.5)
    # Draped aerial roots & rubble apron
    hanging_roots(m, BK, rng, -22, 66, 4, width=10, drop=28, count=9)
    hanging_roots(m, BK, rng, 18, 56, 6, width=9, drop=22, count=7)
    fallen_rubble(m, ST, rng, 0, 0.2, 24, radius=26, count=22, scale=2.8, mi_moss=MO)
    save("varunesh_colossus", m, MATS)


# ------------------------------------------------------------------ 2. Twin Broken Gopurams (82 m)
def _single_gopuram(m, rng, cx, cz, tiers, broken=False, tilt_z=0.0):
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    tmp = G.Mesh("gop")
    # Heavy battered base gateway with grand vaulted passage
    bw, bd, bh = 30.0, 20.0, 18.0
    for sx in (-1, 1):
        box(tmp, WS, (10.5, bh, bd), (sx * 9.8, bh * 0.5, 0), uv=0.09, col=tint_col(rng, 0.05, cool=0.04), bevel=0.5)
    box(tmp, STD, (bw, 4.2, bd + 1.2), (0, bh + 1.6, 0), uv=0.09, bevel=0.5)
    # Tiered tapering pyramidal Dravidian tower storeys
    y = bh + 3.6
    for t in range(tiers):
        if broken and t == tiers - 1:
            # Diagonal sheared crown — looks centuries-damaged!
            box(tmp, STR, (bw * 0.34, 6.2, bd * 0.72), (-bw * 0.16, y + 3.0, 0), rz=0.14, uv=0.12, bevel=0.4)
            break
        k = 1.0 - t * 0.085
        tw, td, th = bw * k, bd * k, 7.2
        box(tmp, ST if t % 2 == 0 else STR, (tw, th, td), (0, y + th * 0.5, 0), uv=0.11,
            col=tint_col(rng, 0.07, cool=0.04), bevel=0.35)
        # Carved shrine kuta niches along front/back faces
        nk = max(3, int(tw / 4.2))
        for i in range(nk):
            if broken and t >= tiers - 2 and i > nk // 2:
                continue
            kx = -tw * 0.42 + tw * 0.84 * i / max(1, nk - 1)
            for sz in (-1, 1):
                box(tmp, STD, (2.2, th * 0.72, 1.4), (kx, y + th * 0.5, sz * (td * 0.5 + 0.35)), uv=0.16, bevel=0.25)
                if (i + t) % 4 == 0 and t < 4:
                    box(tmp, LG, (0.55, 1.5, 0.15), (kx, y + th * 0.46, sz * (td * 0.5 + 1.05)), uv=0.8)
        y += th
    if not broken:
        # Classic barrel-vaulted shala roof & bronze kalashas
        cyl(tmp, BR, 5.2, 5.2, bw * 0.44, center=(0, y + 2.8, 0), seg=10, rx=0, rz=PI * 0.5, uv=0.15)
        for kx in (-6.0, 0.0, 6.0):
            lathe(tmp, BG, [(0.8, 0), (1.4, 1.4), (0.6, 3.6), (0, 5.6)], center=(kx, y + 6.8, 0), seg=8, uv=0.4)
    # Banyan roots gripping upper carvings
    hanging_roots(tmp, BK, rng, 0, y * 0.78, bd * 0.42, width=16, drop=22, count=10)
    m.add_mesh(tmp, xform=G.translate(cx, 0, cz) @ G.rot_z(tilt_z))


def build_mahadwara_gopuram():
    rng = random.Random(3102)
    m = G.Mesh("mahadwara_gopuram")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    _single_gopuram(m, rng, -30.0, 0.0, tiers=8, broken=False, tilt_z=0.018)
    _single_gopuram(m, rng, 30.0, 0.0, tiers=7, broken=True, tilt_z=-0.032)
    # Connecting broken carved lintel bridge & sunken approach steps
    broken_wall(m, STD, rng, -17, -4, 17, -4, 0, 7.5, thick=2.4, decay=0.65, uv=0.12)
    fallen_rubble(m, ST, rng, 28, 0.2, 16, radius=18, count=24, scale=2.2, mi_moss=MO)
    fallen_rubble(m, STD, rng, -28, 0.2, -16, radius=16, count=18, scale=1.9, mi_moss=MO)
    save("mahadwara_gopuram", m, MATS)


# ------------------------------------------------------------------ 3. Sheshanaga 7-Hooded Arches (55 m)
def build_sheshanaga_sanctum():
    rng = random.Random(3103)
    m = G.Mesh("sheshanaga_sanctum")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Half-submerged circular sanctum floor
    cyl(m, WS, 24.0, 22.0, 4.0, center=(0, -3.5, 0), seg=24, uv=0.10)
    # 7 colossal curving hooded stone cobra pillars spiraling over the dark pool
    for i in range(7):
        a = -PI * 0.78 + PI * 1.56 * i / 6.0
        h = 34.0 if i == 3 else (30.0 - abs(i - 3) * 3.4)
        bx = math.cos(a) * 26.0
        bz = math.sin(a) * 24.0 - 4.0
        pts = [
            (bx * 1.15, -4.0, bz * 1.15),
            (bx * 0.96, h * 0.42, bz * 0.96),
            (bx * 0.52, h * 0.82, bz * 0.52),
            (bx * 0.22, h, bz * 0.22),
        ]
        tube(m, STD if i % 2 else WS, pts, [3.6, 3.0, 2.5, 2.0], seg=8, uv=0.14)
        # Flared stone Naga hood + glowing eye runes
        hx, hy, hz = pts[-1]
        ry = -math.atan2(bz, bx) - PI * 0.5
        box(m, ST, (10.5, 11.2, 2.4), (hx, hy + 2.5, hz), ry=ry, rx=0.35, uv=0.16, bevel=0.8)
        for sx in (-1, 1):
            box(m, RU, (0.9, 0.9, 0.5), (hx + sx * 2.1 * math.cos(ry), hy + 3.2, hz + 1.2), ry=ry, uv=0.8)
        if i in (1, 5):
            hanging_roots(m, BK, rng, hx, hy, hz, width=6, drop=14, count=5)
    # Central glowing black-stone lingam shrine barely breaching waterline
    cyl(m, STD, 6.2, 5.8, 3.2, center=(0, -1.8, 0), seg=18, uv=0.18)
    cyl(m, WS, 2.2, 1.9, 5.6, center=(0, 1.2, 0), seg=14, uv=0.22)
    blob(m, ORB, (0, 7.6, 0), 1.4, seed=44, rough=0.05, seg=10, rings=8)
    fallen_rubble(m, WS, rng, 0, -0.8, 0, radius=24, count=20, scale=1.9, mi_moss=MO)
    save("sheshanaga_sanctum", m, MATS)


# ------------------------------------------------------------------ 4. Standing Surya/Vishnu Colossus (68 m, tilted 6 deg)
def build_surya_colossus():
    rng = random.Random(3104)
    m = G.Mesh("surya_colossus")
    tmp = G.Mesh("sc")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Submerged stone legs rising straight out of deep water
    for sx in (-1, 1):
        cyl(tmp, WS, 5.8, 4.9, 26.0, center=(sx * 6.5, -8.0, 0), seg=10, uv=0.12)
    # Draped dhoti waist + broad carved torso
    lathe(tmp, ST, [(11.5, 0), (9.8, 8), (12.8, 22), (14.2, 29), (7.0, 34)],
          center=(0, 16.0, 0), seg=12, uv=0.12, sx=1.08, sz=0.72)
    box(tmp, BG, (12.0, 3.5, 8.5), (0, 18.0, 0), uv=0.22, bevel=0.5)
    # Left arm intact raised holding broken bronze solar disc; right arm collapsed at shoulder
    tube(tmp, ST, [(-13.5, 42, 0), (-21.0, 50, 2), (-19.0, 62, 5)], [3.8, 3.2, 2.5], seg=8, uv=0.14)
    cyl(tmp, BG, 5.8, 5.8, 1.4, center=(-19.0, 65.5, 5.2), seg=16, rx=PI * 0.5, uv=0.3)
    cyl(tmp, ORB, 2.2, 2.2, 1.6, center=(-19.0, 65.5, 5.2), seg=12, rx=PI * 0.5, uv=0.8)
    tube(tmp, ST, [(13.5, 42, 0), (19.0, 37, 2)], [3.8, 3.0], seg=8, uv=0.14)
    # Head + Surya crown
    lathe(tmp, ST, [(5.2, 0), (6.4, 4.5), (6.8, 9.5), (5.0, 13.5)], center=(0, 49.0, 0.5), seg=12, uv=0.16)
    cyl(tmp, BG, 6.2, 3.6, 8.8, center=(0, 61.5, 0.5), seg=10, uv=0.22)
    # Subsidence tilt 6 degrees east!
    m.add_mesh(tmp, xform=G.rot_z(-0.105) @ G.rot_x(0.035))
    # Ring of cracked floating stone lamps around knees
    for i in range(8):
        a = 2 * PI * i / 8
        px, pz = math.cos(a) * 20.0, math.sin(a) * 20.0
        box(m, WS, (2.2, 3.4, 2.2), (px, -0.5, pz), ry=a, rx=rng.uniform(-0.15, 0.15), uv=0.35, bevel=0.2)
        if i % 2 == 0:
            box(m, LG, (0.7, 0.8, 0.7), (px, 1.6, pz), uv=0.8)
    save("surya_colossus", m, MATS)


# ------------------------------------------------------------------ 5. Makara / Nandi Water Guardian (34 m)
def build_makara_guardian():
    rng = random.Random(3105)
    m = G.Mesh("makara_guardian")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    box(m, WS, (20, 6, 30), (0, 0.5, 0), uv=0.10, bevel=0.9)
    # Kneeling sacred bull/makara body mass
    body = G.Mesh("mb")
    lathe(body, ST, [(8.5, 0), (10.5, 6), (9.8, 16), (6.4, 24)], center=(0, 0, 0), seg=12, uv=0.12, sx=1.0, sz=0.86)
    m.add_mesh(body, xform=G.translate(0, 6, -4) @ G.rot_x(PI * 0.5))
    # Raised proud head & carved horns
    box(m, STD, (9.6, 11.5, 11.0), (0, 18.0, 9.5), rx=-0.18, uv=0.14, bevel=1.2)
    box(m, ST, (6.2, 5.4, 8.2), (0, 15.2, 16.5), rx=0.05, uv=0.16, bevel=0.8)
    for sx in (-1, 1):
        tube(m, BG, [(sx * 4.2, 22.5, 9.0), (sx * 6.8, 28.0, 7.5), (sx * 5.2, 33.0, 9.5)], [1.5, 1.0, 0.4], seg=7, uv=0.3)
    # Garland collar + hanging moss
    box(m, BR, (10.6, 2.2, 1.8), (0, 13.0, 13.5), uv=0.3, bevel=0.3)
    hanging_roots(m, BK, rng, 0, 14.0, 14.5, width=10, drop=11, count=7)
    fallen_rubble(m, WS, rng, 0, -0.5, 18, radius=12, count=14, scale=1.5, mi_moss=MO)
    save("makara_guardian", m, MATS)


# ------------------------------------------------------------------ 6. Kurma Sudarshan Chakra Mandapa (120 m island centerpiece)
def build_kurma_mandapa():
    rng = random.Random(3106)
    m = G.Mesh("kurma_mandapa")
    tmp = G.Mesh("km")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Giant carved turtle shell plinth
    lathe(tmp, WS, [(38, 0), (36, 3), (28, 7), (18, 9)], center=(0, -2.5, 0), seg=24, uv=0.09, sx=1.18, sz=0.95)
    # Broken Sudarshan Chakra wheel mandapa standing/tilted at center
    for i in range(16):
        if i in (5, 6, 12):
            continue
        a = 2 * PI * i / 16
        cracked_pillar(tmp, ST, STD, rng, math.cos(a) * 16.5, 6.0, math.sin(a) * 16.5, r=0.9, h=11.0,
                       broken=(i % 3 == 0), tilt=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)))
    # Giant vertical bronze Sudarshan Chakra rim & spokes (half-broken!)
    for i in range(24):
        if i in (3, 4, 5):
            continue
        a = 2 * PI * i / 24
        box(tmp, BG if i % 2 == 0 else BR, (3.4, 2.2, 1.6),
            (math.cos(a) * 11.5, 22.0 + math.sin(a) * 11.5, 0), rz=a, uv=0.25, bevel=0.2)
    for i in range(12):
        a = 2 * PI * i / 12
        box(tmp, RU if i % 3 == 0 else BR, (0.8, 10.5, 0.7),
            (math.cos(a) * 5.2, 22.0 + math.sin(a) * 5.2, 0), rz=a + PI * 0.5, uv=0.4)
    blob(tmp, ORB, (0, 22.0, 0), 2.1, seed=91, rough=0.05, seg=12, rings=8)
    m.add_mesh(tmp, xform=G.rot_z(0.055))
    fallen_rubble(m, ST, rng, 18, 0.5, 16, radius=14, count=18, scale=1.8, mi_moss=MO)
    save("kurma_mandapa", m, MATS)


# ------------------------------------------------------------------ 7. Colossal Broken Trishul & Shankha Arch (52 m)
def build_trishul_monolith():
    rng = random.Random(3107)
    m = G.Mesh("trishul_monolith")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Shattered cliff stone arch leaning behind
    ruined_arch(m, WS, STD, rng, -8, -2.5, -4, span=26, h=28, thick=4.2, ry=0.35, collapsed_side=1, moss_mi=MO)
    # 52 m fallen bronze-patina Trishul leaning diagonally!
    tr = G.Mesh("tr")
    cyl(tr, BR, 1.4, 1.05, 42.0, center=(0, -2.0, 0), seg=12, uv=0.18)
    # Damaru drum tied near neck
    lathe(tr, BG, [(2.8, 0), (1.1, 2.2), (2.8, 4.4)], center=(0, 29.0, 0), seg=12, uv=0.35)
    # Three sacred prongs
    cyl(tr, BG, 1.2, 0.15, 15.0, center=(0, 39.0, 0), seg=8, uv=0.35)
    for sx in (-1, 1):
        tube(tr, BG, [(0, 37.5, 0), (sx * 6.2, 41.0, 0), (sx * 5.8, 50.0, 0)], [1.1, 0.9, 0.18], seg=8, uv=0.35)
    m.add_mesh(tr, xform=G.translate(2.0, 0.0, 2.0) @ G.rot_z(0.29) @ G.rot_x(0.08))
    fallen_rubble(m, WS, rng, 0, -0.4, 4, radius=16, count=18, scale=1.7, mi_moss=MO)
    save("trishul_monolith", m, MATS)


# ------------------------------------------------------------------ 8. Flooded Chand-Baori Grand Stepwell (90x90 m)
def build_chand_baori():
    rng = random.Random(3108)
    m = G.Mesh("chand_baori")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # 6 concentric geometric stepped tiers plunging straight into glowing emerald water at y=0
    for tier in range(6):
        hw = 43.0 - tier * 4.4
        y_top = 4.0 - tier * 2.4
        thick = 2.8
        for side in range(4):
            a = side * PI * 0.5
            pts_x = math.sin(a) * hw
            pts_z = math.cos(a) * hw
            if side % 2 == 0:
                box(m, ST if tier < 2 else WS, (hw * 2.04, thick, 3.2), (0, y_top - thick * 0.5, pts_z),
                    uv=0.14, col=tint_col(rng, 0.05, cool=0.05), bevel=0.15)
            else:
                box(m, STD if tier < 2 else WS, (3.2, thick, hw * 2.04), (pts_x, y_top - thick * 0.5, 0),
                    uv=0.14, col=tint_col(rng, 0.05, cool=0.05), bevel=0.15)
            # Signature criss-crossing triangular double stairs along every wall face!
            if tier < 4:
                for k in range(-2, 3):
                    ox = k * (hw * 0.34)
                    if side % 2 == 0:
                        box(m, STR, (2.6, 2.2, 1.4), (ox, y_top - 1.1, pts_z - math.copysign(1.8, pts_z)),
                            uv=0.25, bevel=0.1)
                    else:
                        box(m, STR, (1.4, 2.2, 2.6), (pts_x - math.copysign(1.8, pts_x), y_top - 1.1, ox),
                            uv=0.25, bevel=0.1)
    # Corner chhatri pavilions (2 intact, 2 partially broken!)
    for idx, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        if idx == 3:
            fallen_rubble(m, ST, rng, sx * 42, 3.8, sz * 42, radius=7, count=12, scale=1.2, mi_moss=MO)
        else:
            cracked_pillar(m, ST, STD, rng, sx * 41, 4.0, sz * 41, r=0.8, h=7.5, broken=(idx == 1))
    # Glowing Memory Pool rune ring at water level
    for i in range(16):
        a = 2 * PI * i / 16
        box(m, RU, (2.2, 0.16, 0.6), (math.cos(a) * 14.5, 0.12, math.sin(a) * 14.5), ry=-a, uv=0.8)
    save("chand_baori", m, MATS)


# ------------------------------------------------------------------ 9. Broken Ratha Stone Chariot Pavilion (10 m wheels)
def build_ratha_chariot():
    rng = random.Random(3109)
    m = G.Mesh("ratha_chariot")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Half-sunken carved chariot platform
    box(m, WS, (24.0, 5.2, 16.0), (0, 1.2, 0), uv=0.14, bevel=0.4)
    # 4 monumental 10 m carved Konark-style stone wheels (1 fallen/tilted!)
    for idx, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        w = G.Mesh("wh")
        cyl(w, STR if idx != 2 else WS, 5.0, 5.0, 1.35, center=(0, 0, 0), seg=24, rx=PI * 0.5, uv=0.18)
        for sp in range(8):
            a = 2 * PI * sp / 8
            box(w, BG, (0.55, 8.8, 1.55), (0, 0, 0), rz=a, uv=0.25, bevel=0.05)
        tilt = (0.35, 0.2) if idx == 2 else (0.04, 0.0)
        m.add_mesh(w, xform=G.translate(sx * 9.5, 2.2 if idx != 2 else 0.8, sz * 9.2) @ G.rot_x(tilt[0]) @ G.rot_z(tilt[1]))
    # Broken colonnaded mandapa atop chassis
    for sx in (-1, 1):
        for sz in (-1, 0, 1):
            cracked_pillar(m, ST, STD, rng, sx * 7.8, 3.8, sz * 5.2, r=0.75, h=8.5, broken=(sz > 0 or sx > 0))
    broken_wall(m, STR, rng, -8, -5.5, 8, -5.5, 3.8, 5.2, thick=1.1, decay=0.55)
    fallen_rubble(m, ST, rng, 10, 0.2, 12, radius=10, count=16, scale=1.4, mi_moss=MO)
    save("ratha_chariot", m, MATS)


# ------------------------------------------------------------------ 10. Modular Sunken Ruins & Sea-Causeway Spans
def build_sunken_cluster():
    rng = random.Random(3110)
    m = G.Mesh("sunken_cluster")
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Central tall cracked Kalinga shikhara + 4 tilted corner shrines (panchayatana)
    shikh = G.Mesh("sh")
    box(shikh, WS, (12.0, 5.0, 12.0), (0, 0.5, 0), uv=0.14, bevel=0.35)
    for t in range(7):
        k = 1.0 - t * 0.11
        box(shikh, ST if t % 2 == 0 else STR, (9.4 * k, 3.4, 9.4 * k), (0, 4.5 + t * 3.2, 0), uv=0.16, bevel=0.25)
    m.add_mesh(shikh, xform=G.rot_z(0.055) @ G.rot_x(-0.03))
    for i, (ox, oz) in enumerate(((-14, -12), (14, -11), (-13, 13), (15, 12))):
        cracked_pillar(m, WS, STD, rng, ox, -1.5, oz, r=1.8, h=11.0 + i * 1.6, broken=(i != 0),
                       tilt=(rng.uniform(-0.09, 0.09), rng.uniform(-0.09, 0.09)))
    fallen_rubble(m, WS, rng, 0, -0.5, 14, radius=16, count=16, scale=1.6, mi_moss=MO)
    save("sunken_cluster", m, MATS)


def build_modular_ruins():
    rng = random.Random(3111)
    ST, STD, STR, WS, MO, BR, BG, WD, RP, BK, ORB, RU, LG = _m()
    # Broken drowned arch
    m = G.Mesh("ruin_arch_sea")
    ruined_arch(m, WS, STD, rng, 0, -2.0, 0, span=9.0, h=10.5, thick=1.8, collapsed_side=1, moss_mi=MO)
    hanging_roots(m, BK, rng, -2.5, 8.0, 0.5, width=4.0, drop=6.5, count=5)
    save("ruin_arch_sea", m, MATS)

    # Leaning sunken shikhara
    m = G.Mesh("ruin_shikhara_lean")
    tmp = G.Mesh("rs")
    for t in range(5):
        k = 1.0 - t * 0.13
        box(tmp, WS if t < 2 else ST, (7.0 * k, 3.2, 7.0 * k), (0, -2.0 + t * 3.0, 0), uv=0.16, bevel=0.22)
    m.add_mesh(tmp, xform=G.rot_z(0.11) @ G.rot_x(0.06))
    save("ruin_shikhara_lean", m, MATS)

    # Deepastambha lamp tower rising from water
    m = G.Mesh("ruin_deepastambha")
    cyl(m, WS, 2.2, 1.4, 14.5, center=(0, -2.5, 0), seg=10, uv=0.2)
    for k in range(3):
        yy = 3.5 + k * 3.2
        box(m, STD, (3.2 - k * 0.4, 0.45, 3.2 - k * 0.4), (0, yy, 0), uv=0.3)
        box(m, LG, (0.55, 0.65, 0.55), (0, yy + 0.55, 1.2 - k * 0.15), uv=0.8)
    save("ruin_deepastambha", m, MATS)

    # Collapsed sea-causeway viaduct span patched with crooked wood planks
    m = G.Mesh("ruin_bridge_span")
    for sx in (-1, 1):
        box(m, WS, (4.0, 7.2, 6.2), (sx * 9.5, -2.5, 0), uv=0.16, bevel=0.25)
    rotting_plank_bridge(m, WD, RP, rng, -7.8, 1.2, 0, 7.8, 1.2, 0, width=3.4)
    save("ruin_bridge_span", m, MATS)

    # Mossy cliffside ashram cell cluster
    m = G.Mesh("ruin_ashram")
    for (ox, oz, w, d, h) in ((-6, -3, 6.5, 5.2, 4.2), (5.5, 1.5, 5.8, 4.8, 3.6)):
        broken_wall(m, ST, rng, ox - w * 0.5, oz - d * 0.5, ox + w * 0.5, oz - d * 0.5, 0, h, decay=0.45)
        broken_wall(m, ST, rng, ox - w * 0.5, oz - d * 0.5, ox - w * 0.5, oz + d * 0.5, 0, h, decay=0.55)
        broken_wall(m, STD, rng, ox + w * 0.5, oz - d * 0.5, ox + w * 0.5, oz + d * 0.5, 0, h * 0.78, decay=0.6)
        box(m, LG, (0.65, 0.85, 0.65), (ox, 1.2, oz), uv=0.8)
    hanging_roots(m, BK, rng, -4, 4.8, -3, width=6, drop=4.5, count=5)
    fallen_rubble(m, ST, rng, 0, 0.1, 4, radius=8, count=12, scale=1.0, mi_moss=MO)
    save("ruin_ashram", m, MATS)

    # Memory Pool fast-travel glowing lotus-ring shrine
    m = G.Mesh("memory_pool")
    cyl(m, WS, 5.4, 5.0, 1.1, center=(0, -0.35, 0), seg=24, uv=0.22)
    cyl(m, RU, 3.8, 3.8, 0.14, center=(0, 0.24, 0), seg=24, uv=0.8)
    cyl(m, ORB, 2.2, 2.2, 0.18, center=(0, 0.28, 0), seg=20, uv=0.8)
    for i in range(8):
        a = 2 * PI * i / 8
        box(m, STD, (0.75, 1.8, 0.75), (math.cos(a) * 4.8, 0.9, math.sin(a) * 4.8), ry=-a, uv=0.35)
        box(m, RU, (0.28, 1.1, 0.28), (math.cos(a) * 4.5, 0.9, math.sin(a) * 4.5), ry=-a, uv=0.8)
    save("memory_pool", m, MATS)


BUILDERS = {
    "varunesh_colossus": build_varunesh_colossus,
    "mahadwara_gopuram": build_mahadwara_gopuram,
    "sheshanaga_sanctum": build_sheshanaga_sanctum,
    "surya_colossus": build_surya_colossus,
    "makara_guardian": build_makara_guardian,
    "kurma_mandapa": build_kurma_mandapa,
    "trishul_monolith": build_trishul_monolith,
    "chand_baori": build_chand_baori,
    "ratha_chariot": build_ratha_chariot,
    "sunken_cluster": build_sunken_cluster,
    "modular_ruins": build_modular_ruins,
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(BUILDERS.keys())
    for n in names:
        BUILDERS[n]()
