#!/usr/bin/env python3
"""CHHAYA — Shared Cross-Kingdom Fauna GLB Generator (18 Organic Species).

Covers all 4 elemental kingdoms in one clean reusable pipeline (zero blocks/cubes —
smooth tapered lofted torsos, arched necks, swept antlers/horns, fanned wing primaries,
and flowing tail fins with rich anatomical vertex colors!):

  Dharagarh (Earth):   deer_kakar, mountain_bharal, snow_leopard, golden_eagle,
                       himalayan_monal, mountain_crow, snow_trout
  Jalmandal (Water):   painted_crane, kingfisher, golden_koi, pond_turtle, pond_frog
  Agnikund (Fire):     ember_raven, blackbuck, basalt_lizard
  Vayushikhar (Wind):  lammergeier, himalayan_yak, cloud_butterfly

Each GLB is saved with Y-up meters, facing +Z, origin cleanly grounded (feet at y=0
for land/wading species, body centered for birds/fish/butterflies), ready for Godot 4.5
MultiMesh + vertex-wave shaders + fauna_manager.gd!
"""
import math
import os
import sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "worlds", "dharagarh", "pipeline"))
import glb as G  # noqa: E402

OUT_MODELS = os.path.join(REPO, "shared", "fauna", "models")
os.makedirs(OUT_MODELS, exist_ok=True)


def add_loft(m, spine, radii, col, segs=10, mat=0):
    """Smooth organic tube along 3D spine [(x,y,z),...] with elliptical radii [(rx,ry),...]."""
    pos, nrm, uv, cols, idx = [], [], [], [], []
    n = len(spine)
    pts = [np.array(p, dtype=np.float64) for p in spine]
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tl = np.linalg.norm(t)
        t = (t / tl) if tl > 1e-6 else np.array([0.0, 0.0, 1.0])
        ref = np.array([0.0, 1.0, 0.0]) if abs(t[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
        u = np.cross(ref, t); u /= max(np.linalg.norm(u), 1e-6)
        v = np.cross(t, u)
        rx, ry = radii[i]
        c_i = np.array(col[i] if isinstance(col[0], (list, tuple)) else col, dtype=np.float64)
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ca, sa = math.cos(a), math.sin(a)
            off = u * (ca * rx) + v * (sa * ry)
            n_dir = u * ca + v * sa
            n_dir /= max(np.linalg.norm(n_dir), 1e-6)
            pos.append((pts[i] + off).tolist())
            nrm.append(n_dir.tolist())
            uv.append([k / segs, i / max(1, n - 1)])
            cols.append(c_i.tolist())
    for i in range(n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            a = i * segs + k
            b = i * segs + kn
            c = (i + 1) * segs + k
            d = (i + 1) * segs + kn
            idx.append([a, c, b])
            idx.append([b, c, d])
    # End caps
    c0 = len(pos)
    pos.append(pts[0].tolist()); nrm.append((pts[0] - pts[1]).tolist())
    uv.append([0.5, 0.0]); cols.append((col[0] if isinstance(col[0], (list, tuple)) else col))
    c1 = len(pos)
    pos.append(pts[-1].tolist()); nrm.append((pts[-1] - pts[-2]).tolist())
    uv.append([0.5, 1.0]); cols.append((col[-1] if isinstance(col[0], (list, tuple)) else col))
    for k in range(segs):
        kn = (k + 1) % segs
        idx.append([c0, k, kn])
        idx.append([c1, (n - 1) * segs + kn, (n - 1) * segs + k])
    m.add(np.array(pos), np.array(nrm), np.array(uv), np.array(cols), np.array(idx, dtype=np.int64), mat=mat)


def add_wing(m, root, span, chord_root, chord_tip, sweep, lift, col_base, col_tip, side=1.0, segs=6):
    """Graceful arched feathered wing airfoil ribbon (mirrored by side=+1/-1)."""
    pos, nrm, uv, cols, idx = [], [], [], [], []
    for i in range(segs + 1):
        t = i / float(segs)
        x = root[0] + side * t * span
        y = root[1] + math.sin(t * math.pi * 0.78) * lift - (t ** 2) * lift * 0.25
        z_lead = root[2] - t * sweep + 0.04 * math.sin(t * math.pi)
        chord = chord_root * (1.0 - t * 0.58) + chord_tip * t * 0.45
        c_row = [col_base[j] * (1.0 - t) + col_tip[j] * t for j in range(3)]
        pos.append([x, y, z_lead])
        pos.append([x, y - 0.03 * (1.0 - t), z_lead - chord])
        nrm.extend([[0.0, 1.0, 0.0], [0.0, 1.0, 0.0]])
        uv.extend([[t, 0.0], [t, 1.0]])
        cols.extend([c_row, [v * 0.78 for v in c_row]])
    for i in range(segs):
        a = i * 2
        if side > 0:
            idx.append([a, a + 1, a + 2])
            idx.append([a + 1, a + 3, a + 2])
        else:
            idx.append([a, a + 2, a + 1])
            idx.append([a + 1, a + 2, a + 3])
    m.add(np.array(pos), np.array(nrm), np.array(uv), np.array(cols), np.array(idx, dtype=np.int64), mat=0)


def add_quadruped(name, body_len, body_h, rx, ry, neck_h, neck_fwd, leg_h, leg_r,
                  col_body, col_belly, col_leg, horns=None, tail_len=0.25, ear_sz=0.14):
    m = G.Mesh(name)
    hl = body_len * 0.5
    # Torso spine (rump -> chest)
    spine = [(0, body_h - 0.03, -hl), (0, body_h + 0.04, -hl * 0.25),
             (0, body_h + 0.02, hl * 0.35), (0, body_h - 0.01, hl)]
    radii = [(rx * 0.76, ry * 0.80), (rx, ry), (rx * 1.04, ry * 1.06), (rx * 0.72, ry * 0.76)]
    cols = [col_body, col_body, col_belly, col_body]
    add_loft(m, spine, radii, cols, segs=10)
    # Neck + Head + Snout
    nz0, ny0 = hl * 0.78, body_h + ry * 0.35
    neck = [(0, ny0, nz0), (0, ny0 + neck_h * 0.55, nz0 + neck_fwd * 0.55),
            (0, ny0 + neck_h, nz0 + neck_fwd), (0, ny0 + neck_h - 0.04, nz0 + neck_fwd + 0.22)]
    nr = [(rx * 0.48, ry * 0.46), (rx * 0.34, ry * 0.36), (rx * 0.36, ry * 0.34), (rx * 0.14, ry * 0.14)]
    add_loft(m, neck, nr, [col_body, col_body, col_body, col_leg], segs=8)
    hx, hy, hz = 0.0, ny0 + neck_h + 0.06, nz0 + neck_fwd
    # Ears
    for sx in (-1, 1):
        add_loft(m, [(sx * rx * 0.26, hy, hz - 0.03), (sx * (rx * 0.34 + ear_sz), hy + ear_sz * 0.9, hz - 0.07)],
                 [(0.04, 0.05), (0.015, 0.02)], col_body, segs=6)
    # Optional horns / antlers!
    if horns == "antler":
        for sx in (-1, 1):
            add_loft(m, [(sx * 0.08, hy + 0.05, hz - 0.02), (sx * 0.22, hy + 0.34, hz - 0.10),
                         (sx * 0.34, hy + 0.52, hz + 0.02)],
                     [(0.026, 0.026), (0.018, 0.018), (0.008, 0.008)], (0.58, 0.49, 0.36), segs=6)
            add_loft(m, [(sx * 0.18, hy + 0.25, hz - 0.07), (sx * 0.26, hy + 0.38, hz + 0.10)],
                     [(0.016, 0.016), (0.007, 0.007)], (0.58, 0.49, 0.36), segs=5)
    elif horns == "curved":
        for sx in (-1, 1):
            add_loft(m, [(sx * 0.09, hy + 0.05, hz - 0.02), (sx * 0.26, hy + 0.24, hz - 0.18),
                         (sx * 0.32, hy + 0.14, hz - 0.36)],
                     [(0.048, 0.048), (0.034, 0.034), (0.012, 0.012)], (0.34, 0.31, 0.27), segs=6)
    elif horns == "yak":
        for sx in (-1, 1):
            add_loft(m, [(sx * 0.16, hy + 0.04, hz), (sx * 0.48, hy + 0.18, hz + 0.08),
                         (sx * 0.42, hy + 0.42, hz + 0.18)],
                     [(0.055, 0.055), (0.038, 0.038), (0.014, 0.014)], (0.28, 0.24, 0.20), segs=7)
    elif horns == "spiral":
        for sx in (-1, 1):
            add_loft(m, [(sx * 0.06, hy + 0.06, hz - 0.02), (sx * 0.16, hy + 0.34, hz - 0.12),
                         (sx * 0.26, hy + 0.62, hz - 0.22)],
                     [(0.032, 0.032), (0.022, 0.022), (0.008, 0.008)], (0.24, 0.20, 0.16), segs=6)
    # 4 tapered grounded legs (feet exactly at y=0.0!)
    for sx in (-1, 1):
        for fz, off_z in [(hl * 0.62, 0.04), (-hl * 0.68, -0.05)]:
            lx = sx * rx * 0.62
            add_loft(m, [(lx, leg_h, fz), (lx, leg_h * 0.48, fz + off_z * 0.5), (lx, 0.0, fz + off_z)],
                     [(leg_r * 1.45, leg_r * 1.55), (leg_r, leg_r), (leg_r * 0.72, leg_r * 0.78)],
                     [col_body, col_leg, col_leg], segs=7)
    # Tail
    add_loft(m, [(0, body_h + 0.02, -hl + 0.04), (0, body_h - tail_len * 0.65, -hl - tail_len * 0.7)],
             [(0.045, 0.045), (0.022, 0.022)], col_leg, segs=6)
    return m


def add_bird(name, body_len, rx, ry, span, chord, sweep, lift, col_body, col_wing_tip,
             col_beak=(0.88, 0.68, 0.20), leg_h=0.0, neck_h=0.0, crest=False):
    m = G.Mesh(name)
    hl = body_len * 0.5
    spine = [(0, 0.0, -hl), (0, ry * 0.25, 0.0), (0, ry * 0.45, hl * 0.75)]
    radii = [(rx * 0.45, ry * 0.42), (rx, ry), (rx * 0.68, ry * 0.72)]
    add_loft(m, spine, radii, [col_wing_tip, col_body, col_body], segs=8)
    # Head + Neck + Beak
    hy = ry * 0.55 + neck_h
    hz = hl * 0.78 + neck_h * 0.35
    if neck_h > 0.01:
        add_loft(m, [(0, ry * 0.4, hl * 0.65), (0, hy, hz)], [(rx * 0.48, ry * 0.48), (rx * 0.32, ry * 0.32)], col_body, segs=7)
    add_loft(m, [(0, hy, hz - 0.03), (0, hy + 0.02, hz + body_len * 0.22), (0, hy, hz + body_len * 0.38)],
             [(rx * 0.55, ry * 0.55), (rx * 0.38, ry * 0.36), (0.012, 0.012)],
             [col_body, col_body, col_beak], segs=7)
    if crest:
        add_loft(m, [(0, hy + ry * 0.45, hz + 0.02), (0, hy + ry * 0.95, hz - 0.08)],
                 [(0.02, 0.02), (0.05, 0.01)], (0.14, 0.85, 0.62), segs=5)
    # Tail fan
    add_wing(m, (0, 0.0, -hl + 0.04), body_len * 0.26, body_len * 0.48, body_len * 0.28, 0.14, 0.04, col_body, col_wing_tip, side=1.0, segs=3)
    add_wing(m, (0, 0.0, -hl + 0.04), body_len * 0.26, body_len * 0.48, body_len * 0.28, 0.14, 0.04, col_body, col_wing_tip, side=-1.0, segs=3)
    # Main soaring wings
    add_wing(m, (rx * 0.65, ry * 0.3, body_len * 0.08), span * 0.5, chord, chord * 0.35, sweep, lift, col_body, col_wing_tip, side=1.0)
    add_wing(m, (-rx * 0.65, ry * 0.3, body_len * 0.08), span * 0.5, chord, chord * 0.35, sweep, lift, col_body, col_wing_tip, side=-1.0)
    # Optional wading legs (cranes!)
    if leg_h > 0.01:
        for sx in (-1, 1):
            add_loft(m, [(sx * rx * 0.42, -ry * 0.4, 0.0), (sx * rx * 0.42, -leg_h, -0.04)],
                     [(0.026, 0.026), (0.016, 0.016)], (0.28, 0.24, 0.20), segs=6)
    return m


def add_fish(name, length, rx, ry, col_head, col_tail):
    m = G.Mesh(name)
    hl = length * 0.5
    spine = [(0, 0, hl), (0, 0.01, hl * 0.35), (0, 0, -hl * 0.35), (0, 0, -hl)]
    radii = [(rx * 0.22, ry * 0.26), (rx, ry), (rx * 0.56, ry * 0.62), (0.012, ry * 0.22)]
    add_loft(m, spine, radii, [col_head, col_head, col_tail, col_tail], segs=8)
    # Flowing fanned tail fin + dorsal fin
    add_loft(m, [(0, 0, -hl + 0.02), (0, 0, -hl - length * 0.36)],
             [(0.014, ry * 0.25), (0.008, ry * 1.15)], col_tail, segs=5)
    add_loft(m, [(0, ry * 0.9, hl * 0.1), (0, ry * 1.45, -hl * 0.32)],
             [(0.012, 0.05), (0.008, 0.09)], col_tail, segs=4)
    # Pectoral side fins
    for sx in (-1, 1):
        add_wing(m, (sx * rx * 0.78, -ry * 0.2, hl * 0.2), length * 0.22, length * 0.16, length * 0.08, 0.06, -0.03, col_head, col_tail, side=sx, segs=3)
    return m


def add_turtle():
    m = G.Mesh("pond_turtle")
    add_loft(m, [(0, 0.10, -0.26), (0, 0.16, 0.0), (0, 0.10, 0.26)],
             [(0.12, 0.06), (0.24, 0.12), (0.14, 0.06)], (0.22, 0.28, 0.16), segs=10)
    add_loft(m, [(0, 0.09, 0.24), (0, 0.12, 0.38)], [(0.055, 0.048), (0.038, 0.032)], (0.26, 0.34, 0.20), segs=7)
    for sx in (-1, 1):
        for sz in (-0.14, 0.14):
            add_loft(m, [(sx * 0.18, 0.07, sz), (sx * 0.28, 0.01, sz + (0.06 if sz > 0 else -0.04))],
                     [(0.045, 0.03), (0.032, 0.02)], (0.26, 0.34, 0.20), segs=6)
    return m


def add_frog():
    m = G.Mesh("pond_frog")
    add_loft(m, [(0, 0.06, -0.09), (0, 0.08, 0.0), (0, 0.06, 0.10)],
             [(0.045, 0.032), (0.075, 0.048), (0.032, 0.026)], (0.18, 0.48, 0.16), segs=8)
    for sx in (-1, 1):
        add_loft(m, [(sx * 0.06, 0.05, -0.05), (sx * 0.12, 0.02, -0.10)], [(0.022, 0.018), (0.014, 0.01)], (0.16, 0.40, 0.14), segs=5)
        add_loft(m, [(sx * 0.05, 0.04, 0.06), (sx * 0.08, 0.01, 0.10)], [(0.014, 0.012), (0.010, 0.008)], (0.16, 0.40, 0.14), segs=5)
    return m


def add_lizard():
    m = G.Mesh("basalt_lizard")
    add_loft(m, [(0, 0.04, -0.36), (0, 0.06, -0.12), (0, 0.07, 0.14), (0, 0.06, 0.28)],
             [(0.010, 0.010), (0.042, 0.028), (0.055, 0.034), (0.028, 0.020)],
             [(0.58, 0.26, 0.14), (0.24, 0.20, 0.18), (0.28, 0.22, 0.18), (0.64, 0.30, 0.16)], segs=7)
    for sx in (-1, 1):
        for sz in (-0.08, 0.10):
            add_loft(m, [(sx * 0.05, 0.05, sz), (sx * 0.12, 0.01, sz + 0.03)],
                     [(0.016, 0.014), (0.010, 0.008)], (0.24, 0.20, 0.18), segs=5)
    return m


def add_butterfly():
    m = G.Mesh("cloud_butterfly")
    add_loft(m, [(0, 0, -0.06), (0, 0, 0.06)], [(0.008, 0.008), (0.010, 0.010)], (0.14, 0.12, 0.10), segs=5)
    add_wing(m, (0.008, 0.004, 0.03), 0.14, 0.10, 0.05, -0.02, 0.05, (0.98, 0.80, 0.28), (0.34, 0.72, 0.96), side=1.0, segs=3)
    add_wing(m, (-0.008, 0.004, 0.03), 0.14, 0.10, 0.05, -0.02, 0.05, (0.98, 0.80, 0.28), (0.34, 0.72, 0.96), side=-1.0, segs=3)
    return m


SPECIES = {
    # Dharagarh (Earth)
    "deer_kakar":      lambda: add_quadruped("deer_kakar", 1.25, 0.86, 0.24, 0.26, 0.44, 0.22, 0.74, 0.052, (0.58, 0.36, 0.20), (0.76, 0.60, 0.44), (0.32, 0.20, 0.12), horns="antler", tail_len=0.22),
    "mountain_bharal": lambda: add_quadruped("mountain_bharal", 1.18, 0.78, 0.26, 0.27, 0.32, 0.16, 0.62, 0.056, (0.48, 0.50, 0.54), (0.72, 0.72, 0.70), (0.28, 0.28, 0.30), horns="curved", tail_len=0.16),
    "snow_leopard":    lambda: add_quadruped("snow_leopard", 1.38, 0.62, 0.22, 0.21, 0.18, 0.20, 0.54, 0.062, (0.78, 0.76, 0.72), (0.86, 0.84, 0.80), (0.42, 0.40, 0.38), horns=None, tail_len=0.82),
    "golden_eagle":    lambda: add_bird("golden_eagle", 0.78, 0.14, 0.13, 2.25, 0.42, 0.18, 0.16, (0.26, 0.18, 0.12), (0.48, 0.36, 0.22)),
    "himalayan_monal": lambda: add_bird("himalayan_monal", 0.58, 0.15, 0.14, 0.92, 0.24, 0.08, 0.06, (0.12, 0.42, 0.68), (0.88, 0.42, 0.16), crest=True),
    "mountain_crow":   lambda: add_bird("mountain_crow", 0.44, 0.09, 0.08, 0.96, 0.22, 0.10, 0.08, (0.10, 0.11, 0.14), (0.18, 0.20, 0.24), col_beak=(0.22, 0.22, 0.24)),
    "snow_trout":      lambda: add_fish("snow_trout", 0.46, 0.06, 0.09, (0.38, 0.48, 0.44), (0.64, 0.72, 0.68)),
    # Jalmandal (Water)
    "painted_crane":   lambda: add_bird("painted_crane", 0.82, 0.14, 0.14, 1.95, 0.34, 0.12, 0.10, (0.90, 0.92, 0.94), (0.86, 0.32, 0.36), col_beak=(0.94, 0.72, 0.22), leg_h=0.92, neck_h=0.58),
    "kingfisher":      lambda: add_bird("kingfisher", 0.26, 0.055, 0.055, 0.44, 0.12, 0.04, 0.04, (0.10, 0.64, 0.86), (0.86, 0.42, 0.14)),
    "golden_koi":      lambda: add_fish("golden_koi", 0.56, 0.08, 0.12, (0.98, 0.44, 0.12), (0.98, 0.92, 0.78)),
    "pond_turtle":     add_turtle,
    "pond_frog":       add_frog,
    # Agnikund (Fire)
    "ember_raven":     lambda: add_bird("ember_raven", 0.52, 0.11, 0.10, 1.24, 0.26, 0.12, 0.10, (0.14, 0.10, 0.11), (0.72, 0.22, 0.12), col_beak=(0.24, 0.18, 0.16)),
    "blackbuck":       lambda: add_quadruped("blackbuck", 1.20, 0.82, 0.21, 0.24, 0.46, 0.20, 0.72, 0.046, (0.18, 0.14, 0.12), (0.88, 0.84, 0.76), (0.20, 0.16, 0.14), horns="spiral", tail_len=0.18),
    "basalt_lizard":   add_lizard,
    # Vayushikhar (Wind)
    "lammergeier":     lambda: add_bird("lammergeier", 1.05, 0.17, 0.15, 2.85, 0.46, 0.22, 0.18, (0.76, 0.46, 0.24), (0.22, 0.20, 0.22)),
    "himalayan_yak":   lambda: add_quadruped("himalayan_yak", 1.95, 1.08, 0.44, 0.48, 0.34, 0.28, 0.78, 0.095, (0.16, 0.14, 0.13), (0.24, 0.20, 0.18), (0.14, 0.12, 0.12), horns="yak", tail_len=0.58),
    "cloud_butterfly": add_butterfly,
}


def main():
    mats = [{"name": "fauna_vcol", "baseColor": [1.0, 1.0, 1.0, 1.0], "roughness": 0.78, "doubleSided": True}]
    total_tris = 0
    for name, fn in SPECIES.items():
        mesh = fn()
        p = os.path.join(OUT_MODELS, f"{name}.glb")
        G.save_glb(p, mesh, mats)
        tc = mesh.tri_count()
        total_tris += tc
        print(f"FAUNA OK: {name:18s} {tc:4d} tris  ({os.path.getsize(p)/1024:.1f} KB)")
    print(f"=== ALL {len(SPECIES)} CROSS-KINGDOM FAUNA GLBs READY ({total_tris:,} tris total) ===")


if __name__ == "__main__":
    main()
