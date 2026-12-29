#!/usr/bin/env python3
"""Jalmandal prop building kit: materials + geometry helpers on top of glb.py."""
import math, os, random
import numpy as np
import glb as G

ROOT = "/storage/emulated/0/JALMANDAL"
MODELS = os.path.join(ROOT, "assets/models")
TEXREL = "../textures/props/"
FOLREL = "../foliage/"

# ------------------------------------------------------------------ materials
def M(name, tex=None, rough=0.9, metal=0.0, tint=(1, 1, 1, 1), normal=True, double=False,
      alpha=None, cutoff=0.35, emissive=None, albedo=None, nrm=None, orm=True, normal_scale=1.0,
      orm_tex=None, emissive_strength=1.0):
    d = dict(name=name, baseColor=list(tint), roughness=rough, metallic=metal)
    if albedo:
        d["albedo"] = albedo
    elif tex:
        d["albedo"] = TEXREL + tex + "_albedo.jpg"
    if normal and tex and not albedo:
        d["normal"] = TEXREL + tex + "_normal.jpg"
        d["normalScale"] = normal_scale
    if nrm:
        d["normal"] = nrm
    if tex and not albedo and orm:
        d["orm"] = TEXREL + ((orm_tex or tex) + "_orm.jpg")
        d["occlusion"] = d["orm"]
        d["roughness"] = 1.0
    if double:
        d["doubleSided"] = True
    if alpha:
        d["alphaMode"] = alpha
        d["alphaCutoff"] = cutoff
    if emissive is not None:
        d["emissive"] = list(emissive)
        d["emissiveStrength"] = emissive_strength
    return d


def std_materials():
    """Shared material table (indices stable across props)."""
    mats = [
        M("wet_stone", "wet_stone", rough=0.72),                                    # 0  primary blue-grey masonry
        M("wet_stone_dark", "wet_stone_dark", rough=0.62),                          # 1  submerged basalt
        M("temple_stone", "temple_stone", rough=0.80),                              # 2  warm carved sandstone
        M("temple_stone_dark", "temple_stone_dark", rough=0.84),                    # 3
        M("temple_stone_red", "temple_stone_red", rough=0.80),                      # 4
        M("paving", "paving", rough=0.55),                                          # 5  wet flagstones
        M("wood", "wood", rough=0.78),                                              # 6
        M("wood_red", "wood_red", rough=0.74),                                      # 7  dark teak
        M("bark", "bark", rough=0.86),                                              # 8
        M("rock", "rock", rough=0.86),                                              # 9
        M("rock_moss", "rock_moss", rough=0.88),                                    # 10
        M("moss", "moss", rough=0.92),                                              # 11
        M("roof_tile", "roof_tile", rough=0.78),                                    # 12
        M("plaster", "plaster", rough=0.88),                                        # 13
        M("bronze", "bronze", rough=0.46, metal=0.82),                              # 14 verdigris copper
        M("bronze_gold", "bronze_gold", rough=0.34, metal=0.90),                    # 15 antique gilt finial
        M("iron", "iron", rough=0.52, metal=0.78),                                  # 16
        M("fabric", "fabric", rough=0.92, double=True),                             # 17
        M("cloth_teal", "fabric", rough=0.92, tint=(0.42, 0.72, 0.78, 1), double=True),    # 18
        M("cloth_ochre", "fabric", rough=0.92, tint=(0.92, 0.72, 0.40, 1), double=True),   # 19
        M("cloth_red", "fabric", rough=0.92, tint=(0.82, 0.38, 0.26, 1), double=True),     # 20
        M("cloth_cream", "fabric", rough=0.92, tint=(0.93, 0.89, 0.80, 1), double=True),   # 21
        M("lantern_glow", None, rough=0.45, tint=(0.50, 0.32, 0.14, 1), emissive=(1.0, 0.58, 0.24), emissive_strength=4.2),  # 22
        M("window_glow", None, rough=0.5, tint=(0.52, 0.34, 0.15, 1), emissive=(1.0, 0.62, 0.28), emissive_strength=3.2),   # 23
        M("rune_cyan", None, rough=0.4, tint=(0.05, 0.28, 0.30, 1), emissive=(0.20, 0.95, 1.0), emissive_strength=5.0),     # 24
        M("orb_glow", None, rough=0.2, tint=(0.30, 0.62, 0.66, 1), emissive=(0.48, 0.95, 1.0), emissive_strength=7.0),      # 25
        M("coal", None, rough=0.8, tint=(0.2, 0.05, 0.02, 1), emissive=(1.0, 0.36, 0.08), emissive_strength=3.0),           # 26
        M("water_dark", None, rough=0.06, metal=0.25, tint=(0.03, 0.10, 0.11, 1)),                                          # 27
        M("leaf_mangrove", None, rough=0.8, albedo=FOLREL + "leaf_mangrove.png", normal=False, double=True, alpha="MASK", cutoff=0.35),  # 28
        M("leaf_willow", None, rough=0.8, albedo=FOLREL + "leaf_willow.png", normal=False, double=True, alpha="MASK", cutoff=0.35),      # 29
        M("leaf_cypress", None, rough=0.85, albedo=FOLREL + "leaf_cypress.png", normal=False, double=True, alpha="MASK", cutoff=0.35),   # 30
        M("reed_card", None, rough=0.85, albedo=FOLREL + "reed_card.png", normal=False, double=True, alpha="MASK", cutoff=0.3),          # 31
        M("fern_card", None, rough=0.85, albedo=FOLREL + "fern_card.png", normal=False, double=True, alpha="MASK", cutoff=0.32),          # 32
        M("lotus_pad", None, rough=0.42, albedo=FOLREL + "lotus_pad.png", normal=False, double=True, alpha="MASK", cutoff=0.4),           # 33
        M("grass_blade", None, rough=0.85, tint=(1.0, 1.0, 1.0, 1), double=True),                                                           # 34 vertex-coloured wet grass blades
        M("lotus_petal", None, rough=0.5, tint=(1.0, 0.84, 0.90, 1), double=True, emissive=(0.55, 0.30, 0.42), emissive_strength=1.0),     # 35
        M("lotus_petal_outer", None, rough=0.55, tint=(0.96, 0.90, 0.94, 1), double=True, emissive=(0.30, 0.42, 0.55), emissive_strength=0.8),  # 36
        M("glass_stained", None, rough=0.25, tint=(0.12, 0.30, 0.34, 1), emissive=(0.16, 0.62, 0.70), emissive_strength=2.0),               # 37
        M("bark_pale", "bark", rough=0.86, tint=(1.10, 1.08, 1.02, 1)),                                                                     # 38
        M("cobble", "cobble", rough=0.50),                                                                                                   # 39 wet cobbles
        M("leaf_broadleaf", None, rough=0.78, albedo=FOLREL + "leaf_broadleaf.png", normal=False, double=True, alpha="MASK", cutoff=0.35),   # 40
        M("bush_card", None, rough=0.80, albedo=FOLREL + "bush_card.png", normal=False, double=True, alpha="MASK", cutoff=0.30),             # 41
        M("vine_card", None, rough=0.82, albedo=FOLREL + "vine_card.png", normal=False, double=True, alpha="MASK", cutoff=0.32),             # 42
        M("sp_branch", None, rough=0.78, albedo=FOLREL + "sp_branch.png", normal=False, double=True, alpha="MASK", cutoff=0.32),               # 43
        M("sp_canopy", None, rough=0.80, albedo=FOLREL + "sp_canopy.png", normal=False, double=True, alpha="MASK", cutoff=0.30),               # 44
        M("sp_shrub", None, rough=0.82, albedo=FOLREL + "sp_shrub.png", normal=False, double=True, alpha="MASK", cutoff=0.28),                 # 45
        M("sp_herb", None, rough=0.82, albedo=FOLREL + "sp_herb.png", normal=False, double=True, alpha="MASK", cutoff=0.28),                   # 46
        M("sp_grass", None, rough=0.84, albedo=FOLREL + "sp_grass.png", normal=False, double=True, alpha="MASK", cutoff=0.26),                 # 47
    ]
    return mats


MI = {m["name"]: i for i, m in enumerate(std_materials())}

# ------------------------------------------------------------------ transforms
def xf(center=(0, 0, 0), ry=0.0, rx=0.0, rz=0.0, s=1.0):
    m = G.translate(*center)
    if ry: m = m @ G.rot_y(ry)
    if rx: m = m @ G.rot_x(rx)
    if rz: m = m @ G.rot_z(rz)
    if np.ndim(s) == 0:
        if s != 1.0: m = m @ G.scale(s)
    else:
        m = m @ G.scale(*s)
    return m


def auto_bevel(size, k=0.075, cap=0.038, min_dim=0.22):
    m = min(size[0], size[1], size[2])
    if m < min_dim:
        return 0.0
    return min(cap, max(0.012, m * k))


def box(mesh, mi, size, center=(0, 0, 0), ry=0.0, uv=0.5, taper=1.0, noise=None, rx=0.0, rz=0.0, col=None, bevel=None, xform=None):
    if bevel is None:
        bevel = auto_bevel(size)
    b = G.make_box(size[0], size[1], size[2], uv, taper, noise, bevel)
    m = xf(center, ry, rx, rz) if xform is None else (xform @ xf(center, ry, rx, rz))
    mesh.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=mi, xform=m)
    return mesh


def cyl(mesh, mi, r0, r1, h, center=(0, 0, 0), seg=12, uv=0.5, ry=0.0, rx=0.0, rz=0.0, caps=True, col=None, xform=None):
    """Cylinder with base at center, extending +Y by h."""
    tmp = G.Mesh("t")
    G.add_cylinder(tmp, r0, r1, h, seg=seg, center=(0, 0, 0), mat=mi, uv_scale=uv, caps=caps)
    p, n, u, i = tmp.pos[0], tmp.nrm[0], tmp.uv[0], tmp.idx[0]
    m = xf(center, ry, rx, rz) if xform is None else (xform @ xf(center, ry, rx, rz))
    mesh.add(p, n, u, col=col, idx=i, mat=mi, xform=m)
    return mesh


def tube(mesh, mi, pts, radii, seg=8, uv=0.5, col=None, xform=None):
    tmp = G.Mesh("t")
    G.add_tube(tmp, pts, radii, seg=seg, mat=mi, uv_scale=uv)
    mesh.add(tmp.pos[0], tmp.nrm[0], tmp.uv[0], col=col, idx=tmp.idx[0], mat=mi, xform=xform)
    return mesh


def quad(mesh, mi, corners, uv=None, double=False, col=None):
    G.add_quad(mesh, corners, uv=uv, mat=mi, double=double, col=col)
    return mesh


def lathe(mesh, mi, profile, center=(0, 0, 0), seg=14, uv=0.6, ry=0.0, col=None, xform=None, sx=1.0, sz=1.0):
    """Surface of revolution around Y. profile = [(r, y), ...] bottom->top."""
    prof = np.asarray(profile, dtype=np.float64)
    n = len(prof)
    ang = np.linspace(0, 2 * np.pi, seg + 1)
    P, N, U = [], [], []
    dr = np.gradient(prof[:, 0]); dy = np.gradient(prof[:, 1])
    ln = np.maximum(np.sqrt(dr * dr + dy * dy), 1e-9)
    nr = dy / ln; ny = -dr / ln
    dist = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(prof[:, 0]) ** 2 + np.diff(prof[:, 1]) ** 2))])
    for j in range(n):
        for k in range(seg + 1):
            a = ang[k]
            P.append((prof[j, 0] * math.cos(a), prof[j, 1], prof[j, 0] * math.sin(a)))
            N.append((nr[j] * math.cos(a), ny[j], nr[j] * math.sin(a)))
            U.append((k / seg * 2 * math.pi * max(prof[:, 0].max(), 0.1) * uv, dist[j] * uv))
    P = np.array(P); N = np.array(N); U = np.array(U)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    row = seg + 1
    I = []
    for j in range(n - 1):
        for k in range(seg):
            a, b, c, d = j * row + k, j * row + k + 1, (j + 1) * row + k, (j + 1) * row + k + 1
            I.extend([(a, c, b), (b, c, d)])
    m = xf(center, ry) if xform is None else xform
    if sx != 1.0 or sz != 1.0:
        m = m @ G.scale(sx, 1.0, sz)
    mesh.add(P, N, U, col=col, idx=np.array(I), mat=mi, xform=m)
    return mesh


def _blob_noise(P, seed, amp):
    rng = np.random.default_rng(abs(int(seed)))
    out = np.zeros(len(P))
    for k in range(5):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        f = rng.uniform(1.2, 3.2) * (1 + k * 0.5)
        ph = rng.uniform(0, 6.28)
        out += np.sin(P @ d * f + ph) / (1 + k * 0.6)
    return out * amp / 2.2


def blob(mesh, mi, center, radius, seed=0, squash=(1, 1, 1), rough=0.26, seg=14, rings=9, uv=0.3, ry=0.0, col=None,
         flat_bottom=None, rx=0.0, rz=0.0, xform=None):
    """Noise-displaced sphere (rock/boulder)."""
    P = []
    for j in range(rings + 1):
        th = math.pi * j / rings
        for i in range(seg + 1):
            ph = 2 * math.pi * i / seg
            P.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
    P = np.array(P)
    d = _blob_noise(P, seed, rough)
    R = radius * (1.0 + d)
    P = P * R[:, None]
    P = P * np.array(squash)[None, :]
    if flat_bottom is not None:
        P[:, 1] = np.maximum(P[:, 1], flat_bottom)
    row = seg + 1
    I = []
    for j in range(rings):
        for i in range(seg):
            a, b, c, dd = j * row + i, j * row + i + 1, (j + 1) * row + i, (j + 1) * row + i + 1
            I.extend([(a, b, c), (b, dd, c)])
    I = np.array(I)
    nrm = G.compute_normals(P, I)
    U = np.stack([np.arctan2(P[:, 2], P[:, 0]) * radius * uv, P[:, 1] * uv], -1)
    m = xf(center, ry, rx, rz) if xform is None else (xform @ xf(center, ry, rx, rz))
    mesh.add(P, nrm, U, col=col, idx=I, mat=mi, xform=m)
    return mesh


def card(mesh, mi, center, w, h, yaw=0.0, tilt=0.0, uv=(0, 0, 1, 1), double=True, col=None, bend=0.0):
    """Vertical card, bottom-centre at center. uv=(u0,v0,u1,v1) with v0=bottom."""
    c, s = math.cos(yaw), math.sin(yaw)
    u0, v0, u1, v1 = uv
    pts = [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, h, bend), (-w / 2, h, bend)]
    P = []
    for (x, y, z) in pts:
        y2 = y * math.cos(tilt) - z * math.sin(tilt)
        z2 = y * math.sin(tilt) + z * math.cos(tilt)
        P.append((center[0] + x * c + z2 * s, center[1] + y2, center[2] - x * s + z2 * c))
    G.add_quad(mesh, P, uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat=mi, double=double, col=col)
    return mesh


def cell_uv(cell, nx=2, ny=2):
    """UV rect for an atlas cell (row 0 = top of image)."""
    cx = cell % nx; cy = cell // nx
    u0 = cx / nx; u1 = u0 + 1 / nx
    v1 = 1.0 - cy / ny; v0 = v1 - 1 / ny
    return (u0 + 0.01, v0 + 0.01, u1 - 0.01, v1 - 0.01)


def save(name, mesh, mats, out_dir=None):
    out_dir = out_dir or MODELS
    p = os.path.join(out_dir, name + ".glb")
    G.save_glb(p, mesh, mats)
    lo, hi = mesh.bounds()
    print(f"  {name}.glb  tris={mesh.tri_count():6d}  size=({hi[0]-lo[0]:.1f},{hi[1]-lo[1]:.1f},{hi[2]-lo[2]:.1f})  y=[{lo[1]:.2f},{hi[1]:.2f}]", flush=True)
    return p


# ------------------------------------------------------------------ organic paths / roots
def catmull(pts, n=24):
    P = np.asarray(pts, dtype=np.float64)
    if len(P) < 3:
        return np.linspace(P[0], P[-1], n)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    segs = len(P) - 1
    for k in range(n):
        u = k / (n - 1) * segs
        i = min(int(u), segs - 1); t = u - i
        p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    return np.array(out)


def root_path(rng, start, end, n=14, wig=0.35, sag=0.0):
    s = np.array(start, dtype=np.float64); e = np.array(end, dtype=np.float64)
    d = e - s
    L = max(np.linalg.norm(d), 1e-6)
    up = np.array([0.0, 1.0, 0.0])
    side = np.cross(d, up)
    if np.linalg.norm(side) < 1e-4:
        side = np.array([1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    fwd = np.cross(side, d / L)
    nctl = max(4, n // 3)
    ph1, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    f1, f2 = rng.uniform(0.7, 1.4), rng.uniform(1.6, 2.6)
    ctl = []
    for i in range(nctl):
        t = i / (nctl - 1)
        w = math.sin(t * math.pi) ** 0.8
        p = s + d * t
        p = p + side * (math.sin(t * math.pi * f1 + ph1) * wig * w) + fwd * (math.sin(t * math.pi * f2 + ph2) * wig * 0.45 * w)
        p[1] -= sag * math.sin(t * math.pi)
        ctl.append(p)
    return catmull(ctl, n)


def root(mesh, mi, rng, start, end, r0, r1, n=22, wig=0.35, sag=0.0, seg=8, uv=0.45, col=None, bulge=0.0):
    pts = root_path(rng, start, end, n=n, wig=wig, sag=sag)
    t = np.linspace(0, 1, len(pts))
    radii = r0 + (r1 - r0) * t ** 0.85
    if bulge:
        radii = radii * (1.0 + bulge * np.sin(t * math.pi))
    tube(mesh, mi, pts, radii, seg=seg, uv=uv, col=col)
    return pts


# ------------------------------------------------------------------ masonry helpers
def tint_col(rng, amt=0.10, warm=0.04, cool=0.0):
    b = 1.0 + rng.uniform(-amt, amt)
    w = rng.uniform(-warm, warm)
    c = rng.uniform(-cool, cool)
    return (min(1.0, b * (1.0 + w - c * 0.5)), b, min(1.0, b * (1.0 - w + c)))


def ashlar(mesh, mi, rng, length, height, thick, course_h=0.55, block_w=1.3, tint=0.10, gap=0.014,
           jitter=0.03, xform=None, top_fn=None, skip_fn=None, base_y=0.0, alt_mi=None, alt_p=0.12,
           front=0.0, uv=0.42, col_amt=None, cool=0.03):
    """Ashlar block wall in local XY plane: spans x in [-length/2, length/2], y in [base_y, base_y+height],
    front face at z=front, thickness extends to z=front-thick."""
    tmp = G.Mesh("w")
    n_courses = max(1, int(math.ceil(height / course_h)))
    ca = tint if col_amt is None else col_amt
    for c in range(n_courses):
        y0 = base_y + c * course_h
        ch = min(course_h, base_y + height - y0)
        if ch <= 0.02:
            break
        off = (c % 2) * block_w * 0.5 + rng.uniform(-0.12, 0.12) * block_w
        x = -length / 2 - off
        while x < length / 2:
            bw = block_w * rng.uniform(0.78, 1.28)
            xa = max(x, -length / 2); xb = min(x + bw, length / 2)
            x += bw
            if xb - xa < 0.12:
                continue
            cx = (xa + xb) / 2; w = xb - xa
            cy = y0 + ch / 2
            if skip_fn is not None and skip_fn(cx, cy):
                continue
            ch2 = ch
            if top_fn is not None:
                th = top_fn(cx)
                if y0 >= th:
                    continue
                if y0 + ch > th:
                    ch2 = max(0.12, th - y0)
                    cy = y0 + ch2 / 2
            zj = rng.uniform(-jitter, jitter)
            m_use = mi
            if alt_mi is not None and rng.random() < alt_p:
                m_use = alt_mi
            col = tint_col(rng, ca, cool=cool)
            bw_, bh_, bt_ = w - gap, ch2 - gap, thick
            bev = min(0.032, max(0.010, min(bw_, bh_, bt_) * 0.065)) if min(bw_, bh_, bt_) > 0.16 else 0.0
            b = G.make_box(bw_, bh_, bt_, uv, bevel=bev)
            tmp.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=m_use, xform=G.translate(cx, cy, front - thick / 2 + zj))
    mesh.add_mesh(tmp, xform=xform)
    return mesh


def arch_ring(mesh, mi, rng, cx, y0, z, span, rise, depth=0.5, thick=0.36, n=9, pointed=0.55, col=None, ry=0.0, xform=None):
    """Voussoir arch ring (in local XY plane, at z, projecting toward +Z by depth).
    Pointed cusped-ish profile via pointed=0.55 (0 = semicircle)."""
    tmp = G.Mesh("a")
    half = span * 0.5
    col = col or tint_col(rng, 0.07, cool=0.02)
    for i in range(n + 1):
        t = i / n
        a = math.pi * t
        x = -math.cos(a) * half
        # superellipse-ish pointed arch
        y = rise * (math.sin(a) ** (1.0 - 0.35 * pointed))
        # tangent
        dx = math.sin(a) * half
        dy = rise * (1.0 - 0.35 * pointed) * (math.sin(a) ** max(0.01, -0.35 * pointed)) * math.cos(a) if 0 < t < 1 else 1.0
        ang = math.atan2(dy, dx) if abs(dx) + abs(dy) > 1e-6 else 0.0
        c = col if col else tint_col(rng, 0.07, cool=0.02)
        seg_len = (math.pi * (half + rise) * 0.5) / n * 1.12
        b = G.make_box(seg_len, thick, depth, 0.6, bevel=min(0.03, thick * 0.12), taper_top=0.94)
        tmp.add(b["pos"], b["nrm"], b["uv"], col=c, idx=b["idx"], mat=mi,
                xform=G.translate(cx + x, y0 + y + thick * 0.45, z - depth * 0.5) @ G.rot_z(ang))
    # keystone
    kw = thick * 0.55
    b = G.make_box(kw, thick * 1.25, depth * 1.08, 0.6, bevel=0.025, taper_top=0.82)
    tmp.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=mi, xform=G.translate(cx, y0 + rise + thick * 0.55, z - depth * 0.5))
    m = xf((0, 0, 0), ry) if xform is None else xform
    mesh.add_mesh(tmp, xform=m)
    return mesh


def cornice(mesh, mi, rng, length, y, depth=0.55, thick=0.22, brackets=True, bracket_step=1.05, xform=None, front=0.0, bh=0.26, col=None):
    """Chhajja-style overhanging cornice along local X at height y, projecting +Z from `front`."""
    tmp = G.Mesh("c")
    box(tmp, mi, (length, thick, depth), (0, y + thick / 2, front + depth / 2 - 0.08), uv=0.5, col=col)
    box(tmp, mi, (length, thick * 0.55, 0.12), (0, y + thick * 0.2, front + depth - 0.06), uv=0.5, col=col)
    if brackets:
        n = max(1, int(length / bracket_step))
        for i in range(n):
            bx = -length / 2 + (i + 0.5) * length / n
            box(tmp, mi, (0.16, bh, depth * 0.62), (bx, y - bh / 2 + 0.02, front + depth * 0.30), uv=0.6, col=tint_col(rng, 0.06))
    mesh.add_mesh(tmp, xform=xform)
    return mesh


def merlons(mesh, mi, rng, length, y, step=1.05, w=0.58, h=0.5, d=0.42, xform=None, front=0.0, skip_fn=None, col=None):
    """Row of stepped parapet merlons (kangura) along local X at height y, sitting on front edge."""
    tmp = G.Mesh("m")
    n = max(1, int(length / step))
    for i in range(n):
        bx = -length / 2 + (i + 0.5) * length / n
        if skip_fn is not None and skip_fn(bx):
            continue
        c = col or tint_col(rng, 0.08)
        box(tmp, mi, (w, h * 0.62, d), (bx, y + h * 0.31, front - d / 2), uv=0.6, col=c)
        box(tmp, mi, (w * 0.62, h * 0.42, d * 0.8), (bx, y + h * 0.62 + h * 0.21, front - d / 2), uv=0.6, col=c)
    mesh.add_mesh(tmp, xform=xform)
    return mesh


def niche(mesh, mi_frame, mi_dark, center, w, h, depth=0.32, ry=0.0, arch=True, sill=True, col=None, mi_glow=None):
    """Recessed wall niche facing +Z at center (bottom-centre). Dark back, jambs, corbelled top, sill."""
    tmp = G.Mesh("n")
    box(tmp, mi_dark, (w, h, 0.10), (0, h / 2, -depth + 0.05), uv=0.6, col=(0.45, 0.47, 0.46))
    for sx in (-1, 1):
        box(tmp, mi_frame, (0.20, h + 0.1, depth + 0.06), (sx * (w / 2 + 0.08), h / 2, -depth / 2 + 0.03), uv=0.7, col=col)
    if sill:
        box(tmp, mi_frame, (w + 0.5, 0.16, depth + 0.14), (0, -0.06, -depth / 2 + 0.07), uv=0.7, col=col)
    if arch:
        for k in range(3):
            cw = w + 0.36 - k * (w * 0.26)
            box(tmp, mi_frame, (cw, 0.16, depth + 0.06), (0, h + 0.08 + k * 0.16, -depth / 2 + 0.03), uv=0.7, col=col)
        box(tmp, mi_frame, (w * 0.34, 0.18, depth + 0.06), (0, h + 0.08 + 3 * 0.16, -depth / 2 + 0.03), uv=0.7, col=col)
    else:
        box(tmp, mi_frame, (w + 0.5, 0.20, depth + 0.10), (0, h + 0.08, -depth / 2 + 0.05), uv=0.7, col=col)
    if mi_glow is not None:
        box(tmp, mi_glow, (w * 0.62, h * 0.72, 0.04), (0, h * 0.5, -depth + 0.12), uv=1.0)
    mesh.add_mesh(tmp, xform=xf(center, ry))
    return mesh


def pillar(mesh, mi, mi_acc, x, z, h, r=0.40, seg=8, broken=False, rng=None, base=True, capital=True, y0=0.0, uv=0.55):
    """Carved stone column: stepped base, octagonal shaft with bands, flared capital (or broken top)."""
    rng = rng or random.Random(int(x * 31 + z * 17 + h * 7))
    if base:
        box(mesh, mi_acc, (r * 2.9, 0.26, r * 2.9), (x, y0 + 0.13, z), uv=uv, col=tint_col(rng, 0.06))
        box(mesh, mi_acc, (r * 2.45, 0.22, r * 2.45), (x, y0 + 0.37, z), uv=uv, col=tint_col(rng, 0.06))
        cyl(mesh, mi, r * 1.22, r * 1.02, 0.26, center=(x, y0 + 0.48, z), seg=seg, uv=uv)
        yb = y0 + 0.74
    else:
        yb = y0
    top = y0 + h
    if broken:
        sh = max(0.5, top - yb - 0.6)
        cyl(mesh, mi, r * 1.02, r * 0.94, sh, center=(x, yb, z), seg=seg, uv=uv)
        blob(mesh, mi, (x + rng.uniform(-0.08, 0.08), yb + sh + 0.05, z + rng.uniform(-0.08, 0.08)), r * 1.02, seed=int(abs(x * 13 + z * 7)) + 3, squash=(1, 0.5, 1), rough=0.32, seg=10, rings=6, uv=uv)
        return
    sh = top - yb - 0.72
    if sh > 0.05:
        cyl(mesh, mi, r * 1.02, r * 0.92, sh, center=(x, yb, z), seg=seg, uv=uv)
        for fy in (0.30, 0.62):
            cyl(mesh, mi_acc, r * 1.06, r * 1.06, 0.14, center=(x, yb + sh * fy, z), seg=seg, uv=uv, col=tint_col(rng, 0.05))
    if capital:
        yc = yb + max(sh, 0.0)
        lathe(mesh, mi_acc, [(r * 0.95, 0.0), (r * 1.12, 0.14), (r * 1.42, 0.34), (r * 1.5, 0.42)], center=(x, yc, z), seg=seg, uv=uv)
        box(mesh, mi_acc, (r * 3.1, 0.22, r * 3.1), (x, yc + 0.53, z), uv=uv, col=tint_col(rng, 0.05))
    return


# ------------------------------------------------------------------ Jalmandal architectural kit
def dome(mesh, mi, center, radius, height=1.0, seg=18, uv=0.5, ribs=0, rib_mi=None, ry=0.0, col=None, finial=True, finial_mi=None):
    """Onion / lotus dome: profile from base ring to pointed top, optional ribs and gilt kalasha finial."""
    R = radius; H = height
    prof = [(R * 0.96, 0.0), (R * 1.04, 0.10 * H), (R * 1.10, 0.24 * H), (R * 1.08, 0.40 * H), (R * 0.96, 0.57 * H),
            (R * 0.76, 0.73 * H), (R * 0.48, 0.86 * H), (R * 0.22, 0.95 * H), (R * 0.07, 1.0 * H)]
    lathe(mesh, mi, prof, center=center, seg=seg, uv=uv, col=col, ry=ry)
    if ribs and rib_mi is not None:
        for i in range(ribs):
            a = 2 * math.pi * i / ribs
            pts = [(center[0] + math.cos(a) * p[0] * 1.02, center[1] + p[1], center[2] + math.sin(a) * p[0] * 1.02) for p in prof[1:-1]]
            tube(mesh, rib_mi, pts, [0.055 * (R / 2.0 + 0.4)] * len(pts), seg=5, uv=0.5)
    if finial:
        fm = finial_mi if finial_mi is not None else mi
        yb = center[1] + H
        # kalasha: pot + neck + bud spike
        lathe(mesh, fm, [(0.0, 0.30), (0.38, 0.28), (0.52, 0.18), (0.55, 0.05), (0.42, 0.0), (0.34, -0.05), (0.20, -0.03)],
              center=(center[0], yb - 0.02 * R, center[2]), seg=10, uv=0.8, xform=None)
        lathe(mesh, fm, [(0.16, 0.0), (0.22, 0.10), (0.10, 0.22), (0.0, 0.48)], center=(center[0], yb + 0.25 * R, center[2]), seg=8, uv=0.8)
    return mesh


def chhatri(mesh, mi, mi_acc, mi_dome, center, size=2.6, height=4.6, cols=4, rng=None, seg=8, dome_frac=1.0,
            open_sides=True, mi_glow=None, finial=True, base_pad=True, ribs=0):
    """Open pavilion: square plinth, 4 (or 8) carved columns, lintel ring, chhajja, dome + finial."""
    rng = rng or random.Random(int(center[0] * 17 + center[2] * 31 + size * 10))
    cx, cy, cz = center
    half = size * 0.5
    if base_pad:
        box(mesh, mi, (size * 1.18, 0.28, size * 1.18), (cx, cy + 0.14, cz), uv=0.5, col=tint_col(rng, 0.06))
        box(mesh, mi_acc, (size * 1.08, 0.16, size * 1.08), (cx, cy + 0.36, cz), uv=0.5)
        y0 = cy + 0.44
    else:
        y0 = cy
    ph = height * 0.56
    pos = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    if cols == 8:
        pos += [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for (sx, sz) in pos:
        pillar(mesh, mi, mi_acc, cx + sx * half * 0.88, cz + sz * half * 0.88, ph, r=size * 0.062, seg=seg, y0=y0, rng=rng)
    yt = y0 + ph
    # lintel ring
    for (ax, az, lx, lz) in [(0, -1, size, 0.30), (0, 1, size, 0.30), (-1, 0, 0.30, size), (1, 0, 0.30, size)]:
        box(mesh, mi, (lx, 0.30, lz), (cx + ax * half * 0.90, yt + 0.66, cz + az * half * 0.90), uv=0.5, col=tint_col(rng, 0.05))
    # chhajja slab
    box(mesh, mi_acc, (size * 1.26, 0.16, size * 1.26), (cx, yt + 0.88, cz), uv=0.5)
    box(mesh, mi, (size * 1.14, 0.24, size * 1.14), (cx, yt + 1.06, cz), uv=0.5)
    box(mesh, mi_acc, (size * 1.02, 0.14, size * 1.02), (cx, yt + 1.24, cz), uv=0.5)
    # little hanging pendants on corners
    for (sx, sz) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        blob(mesh, mi_acc, (cx + sx * half * 1.04, yt + 0.76, cz + sz * half * 1.04), size * 0.09, seed=int(abs(sx * 3 + sz * 7 + size * 5)), squash=(0.8, 1.2, 0.8), rough=0.05, seg=8, rings=5, uv=0.8)
    # dome
    dr = size * 0.40
    dome(mesh, mi_dome, (cx, yt + 1.30, cz), dr, height=dr * 1.55 * dome_frac, seg=16, ribs=ribs, rib_mi=mi_acc, finial=finial)
    if mi_glow is not None:
        # hanging lantern inside the pavilion
        box(mesh, mi_glow, (0.34, 0.46, 0.34), (cx, yt - 0.35, cz), uv=1.0)
        box(mesh, mi_acc, (0.46, 0.08, 0.46), (cx, yt - 0.08, cz), uv=0.8)
    return mesh


def shikhara(mesh, mi, mi_acc, center, base=4.4, height=13.0, tiers=9, mi_finial=None, rng=None, curve=1.35, ry=0.0):
    """Curvilinear Nagara-style temple tower: stack of shrinking chamfered square tiers + amalaka + kalasha."""
    rng = rng or random.Random(int(center[0] * 11 + center[2] * 7 + height))
    cx, cy, cz = center
    y = cy
    for i in range(tiers):
        t = i / max(1, tiers - 1)
        w = base * (1.0 - 0.62 * (t ** curve)) + 0.08
        th = height / tiers * (1.0 - 0.25 * t)
        box(mesh, mi, (w, th, w), (cx, y + th * 0.5, cz), ry=ry, uv=0.45, col=tint_col(rng, 0.06, cool=0.02), bevel=min(0.06, th * 0.14))
        # slim string course between tiers
        box(mesh, mi_acc, (w + 0.14, 0.12, w + 0.14), (cx, y + th + 0.02, cz), ry=ry, uv=0.5)
        # corner bands (like Nagara latas)
        for (sx, sz) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            box(mesh, mi_acc, (w * 0.16, th * 0.92, w * 0.16), (cx + sx * w * 0.46, y + th * 0.5, cz + sz * w * 0.46), ry=ry, uv=0.5, col=tint_col(rng, 0.05))
        y += th + 0.06
    # amalaka (ribbed disc) + kalasha
    topw = base * 0.40
    lathe(mesh, mi_acc, [(topw * 0.52, 0.0), (topw * 0.86, 0.10), (topw * 0.94, 0.24), (topw * 0.72, 0.40), (topw * 0.36, 0.48), (0.0, 0.52)],
          center=(cx, y, cz), seg=14, uv=0.7, ry=ry, sx=1.0, sz=1.0)
    fm = mi_finial if mi_finial is not None else mi_acc
    lathe(mesh, fm, [(0.0, 0.72), (topw * 0.30, 0.70), (topw * 0.36, 0.62), (topw * 0.30, 0.54), (topw * 0.16, 0.50)], center=(cx, y - 0.02, cz), seg=10, uv=0.8)
    lathe(mesh, fm, [(topw * 0.17, 0.0), (topw * 0.22, 0.10), (topw * 0.10, 0.24), (0.0, 0.55 * topw + 0.25)], center=(cx, y + 0.66, cz), seg=8, uv=0.8)
    return mesh


def jharokha(mesh, mi, mi_acc, center, w=1.7, h=2.2, depth=0.85, ry=0.0, rng=None, mi_glow=None, mi_dome=None):
    """Projecting Rajput balcony window: corbelled base, carved frame, arched opening, mini dome roof.
    Built facing +Z, center = bottom-centre at wall face."""
    rng = rng or random.Random(int(center[0] * 7 + center[2] * 13 + w * 31))
    tmp = G.Mesh("j")
    # corbelled brackets
    for sx in (-0.34, 0.0, 0.34):
        box(tmp, mi_acc, (w * 0.20, 0.42, depth * 0.86), (sx * w, -0.24, depth * 0.40), uv=0.6, col=tint_col(rng, 0.06))
    # floor slab
    box(tmp, mi, (w * 1.16, 0.20, depth + 0.12), (0, 0.02, depth * 0.50), uv=0.5)
    # side piers
    for sx in (-1, 1):
        box(tmp, mi, (0.22, h, depth), (sx * w * 0.44, 0.12 + h * 0.5, depth * 0.5), uv=0.55, col=tint_col(rng, 0.05))
    # back panel (with glowing window or dark recess)
    box(tmp, mi, (w * 0.92, h, 0.16), (0, 0.12 + h * 0.5, 0.06), uv=0.55)
    if mi_glow is not None:
        box(tmp, mi_glow, (w * 0.50, h * 0.62, 0.06), (0, 0.12 + h * 0.46, 0.16), uv=1.0)
    else:
        box(tmp, mi_acc, (w * 0.50, h * 0.62, 0.06), (0, 0.12 + h * 0.46, 0.16), uv=0.6, col=(0.22, 0.24, 0.25))
    # arched top ring
    arch_ring(tmp, mi, rng, 0, 0.12 + h * 0.74, depth + 0.10, w * 0.78, h * 0.36, depth=0.24, thick=0.17, n=7, pointed=0.7)
    # front railing / sill
    box(tmp, mi, (w * 1.04, 0.14, depth + 0.10), (0, 0.16, depth * 0.52), uv=0.5)
    for k in range(4):
        box(tmp, mi_acc, (0.10, 0.46, 0.10), (-w * 0.42 + k * w * 0.28, 0.46, depth * 0.94), uv=0.7)
    box(tmp, mi, (w * 1.06, 0.10, 0.16), (0, 0.72, depth * 0.94), uv=0.5)
    # chhajja roof + mini dome
    box(tmp, mi_acc, (w * 1.34, 0.14, depth + 0.44), (0, 0.12 + h + 0.07, depth * 0.52), uv=0.5)
    box(tmp, mi, (w * 1.16, 0.16, depth + 0.24), (0, 0.12 + h + 0.22, depth * 0.50), uv=0.5)
    if mi_dome is not None:
        dome(tmp, mi_dome, (0, 0.12 + h + 0.30, depth * 0.5), w * 0.38, height=w * 0.62, seg=12, finial=True, finial_mi=mi_acc)
    mesh.add_mesh(tmp, xform=xf(center, ry))
    return mesh


def wall_with_arches(mesh, mi, rng, length, height, thick, n_arch=1, arch_w=1.6, arch_h=2.8, base_y=0.0, xform=None,
                     mi_frame=None, alt_mi=None, course_h=0.5, block_w=1.1, pier=0.9, front=0.0, top_cornice=True,
                     cornice_mi=None, depth_arch=None, tint=0.09):
    """Masonry wall along local X with n_arch pointed arched openings; openings start at base_y + optional step."""
    frame = mi_frame if mi_frame is not None else mi
    tmp = G.Mesh("wa")
    span = length / n_arch
    openings = [((i + 0.5) * span - length / 2, arch_w) for i in range(n_arch)]

    def skip(x, y):
        for (ox, ow) in openings:
            if abs(x - ox) < ow * 0.5:
                # arch shape: rectangular up to spring, then pointed-ish narrowing
                spring = arch_h - ow * 0.58
                if y < spring:
                    return True
                tt = (y - spring) / (ow * 0.58)
                if tt >= 1.0:
                    continue
                half_w = ow * 0.5 * (1.0 - tt * tt) ** 0.5
                if abs(x - ox) < half_w:
                    return True
        return False

    ashlar(tmp, mi, rng, length, height, thick, course_h=course_h, block_w=block_w, xform=None, skip_fn=skip, base_y=base_y,
           alt_mi=alt_mi, alt_p=0.14, front=front, tint=tint, cool=0.04)
    # arch rings + jambs + sill blocks
    da = depth_arch if depth_arch is not None else thick * 1.05
    for (ox, ow) in openings:
        spring = base_y + arch_h - ow * 0.58
        arch_ring(tmp, frame, rng, ox, spring, front + 0.06, ow, ow * 0.58, depth=da, thick=0.30, n=9, pointed=0.6)
        # raised jamb pilasters
        for sx in (-1, 1):
            box(tmp, frame, (0.20, spring - base_y, 0.14), (ox + sx * (ow * 0.5 + 0.10), base_y + (spring - base_y) * 0.5, front + 0.04), uv=0.6)
    if top_cornice:
        cm = cornice_mi if cornice_mi is not None else frame
        cornice(tmp, cm, rng, length + 0.3, base_y + height, depth=0.45, thick=0.18, xform=None, front=front)
    mesh.add_mesh(tmp, xform=xform)
    return mesh


def stair_steps(mesh, mi, mi_side, rng, width, n_steps, step_h, step_d, top_y=0.0, z0=0.0, x=0.0, side_thick=0.35,
                side_h=None, block_w=1.4, top_mat=None, y_dir=1):
    """Flight of stone steps descending toward +Z (if y_dir=1) from z0 (top) and y=top_y.
    Each step is built from staggered beveled tread blocks with slight per-block tint. Side cheek walls included."""
    total_run = n_steps * step_d
    total_rise = n_steps * step_h
    for i in range(n_steps):
        zt = z0 + i * step_d
        yt = top_y - (i + 1) * step_h
        # tread slab
        nb = max(1, int(round(width / block_w)))
        bw = width / nb
        for k in range(nb):
            cxp = x - width * 0.5 + (k + 0.5) * bw + rng.uniform(-0.02, 0.02)
            box(mesh, (top_mat if top_mat is not None else mi), (bw - 0.02, step_h + 0.36, step_d + 0.04),
                (cxp, yt - 0.18 + step_h * 0.5 + 0.10, zt + step_d * 0.5), uv=0.42, col=tint_col(rng, 0.08, cool=0.03), bevel=0.03)
    if mi_side is not None:
        for sx in (-1, 1):
            xc = x + sx * (width * 0.5 + side_thick * 0.5)
            hgt = side_h if side_h is not None else total_rise + 0.55
            ashlar(mesh, mi_side, rng, total_run, hgt + 0.5, side_thick, course_h=0.42, block_w=0.95, xform=None, base_y=0.0,
                   front=0.0, tint=0.08, cool=0.04)
            # rotate: ashlar built in XY plane -> place along Z via rot_y(pi/2), centred
            pass
    return mesh


def stair_flight(mesh, mi, mi_side, rng, width, n_steps, step_h, step_d, top_y=0.0, z0=0.0, x=0.0, cheek=True,
                 cheek_h=0.5, cheek_w=0.42, block_w=1.5, tread_mi=None, riser_mi=None, cheek_mi=None, descend=1):
    """Flight descending toward +Z from top (z0, top_y). Cheek walls are ashlar balustrades following the slope."""
    tm = tread_mi if tread_mi is not None else mi
    rm = riser_mi if riser_mi is not None else mi
    for i in range(n_steps):
        zt = z0 + i * step_d
        yt = top_y - (i + 1) * step_h
        nb = max(1, int(round(width / block_w)))
        bw = width / nb
        for k in range(nb):
            cxp = x - width * 0.5 + (k + 0.5) * bw
            c = tint_col(rng, 0.075, cool=0.03)
            # riser block (full drop down so the flight never shows gaps)
            box(mesh, rm, (bw - 0.025, step_h + 0.42, 0.30), (cxp, yt - 0.21 + step_h * 0.5 + 0.06, zt + 0.15), uv=0.42, col=c, bevel=0.032)
            # tread slab projecting forward
            box(mesh, tm, (bw - 0.02, 0.16, step_d + 0.10), (cxp, yt + 0.02, zt + step_d * 0.5 + 0.02), uv=0.40, col=tint_col(rng, 0.06, cool=0.02), bevel=0.028)
    if cheek:
        cm = cheek_mi if cheek_mi is not None else mi_side
        total_run = n_steps * step_d
        for sx in (-1, 1):
            xc = x + sx * (width * 0.5 + cheek_w * 0.5)
            # sloped balustrade built from stepped blocks along Z
            for i in range(n_steps):
                zt = z0 + i * step_d
                yt = top_y - (i + 1) * step_h
                box(mesh, cm, (cheek_w, cheek_h + step_h, step_d + 0.06), (xc, yt + (cheek_h + step_h) * 0.5 - 0.04, zt + step_d * 0.5), uv=0.45,
                    col=tint_col(rng, 0.07, cool=0.03), bevel=0.03)
                # rounded coping stone
                box(mesh, cm, (cheek_w + 0.12, 0.14, step_d + 0.06), (xc, yt + cheek_h + step_h + 0.02, zt + step_d * 0.5), uv=0.5,
                    col=tint_col(rng, 0.05), bevel=0.04)
    return mesh


def lantern(mesh, mi, mi_glow, mi_acc, center, h=2.4, rng=None, arm=0.0, style="stone"):
    """Stone lamp post or hanging lantern. center = base. If arm>0, a bracket arm extends +X and the lantern hangs."""
    rng = rng or random.Random(int(center[0] * 5 + center[2] * 3))
    cx, cy, cz = center
    tmp = G.Mesh("ln")
    if style == "stone":
        box(tmp, mi, (0.62, 0.22, 0.62), (0, 0.11, 0), uv=0.5)
        box(tmp, mi_acc, (0.46, 0.18, 0.46), (0, 0.31, 0), uv=0.5)
        cyl(tmp, mi, 0.15, 0.12, h * 0.55, center=(0, 0.40, 0), seg=8, uv=0.5)
        box(tmp, mi_acc, (0.42, 0.10, 0.42), (0, 0.40 + h * 0.55, 0), uv=0.5)
        # lantern housing
        box(tmp, mi_acc, (0.34, 0.10, 0.34), (0, 0.50 + h * 0.55, 0), uv=0.5)
        box(tmp, mi_glow, (0.26, 0.36, 0.26), (0, 0.70 + h * 0.55, 0), uv=1.0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                box(tmp, mi_acc, (0.045, 0.42, 0.045), (sx * 0.16, 0.70 + h * 0.55, sz * 0.16), uv=0.6)
        lathe(tmp, mi_acc, [(0.30, 0.0), (0.26, 0.07), (0.10, 0.17), (0.0, 0.26)], center=(0, 0.91 + h * 0.55, 0), seg=8, uv=0.7)
        box(tmp, mi_glow, (0.10, 0.16, 0.10), (0, 1.05 + h * 0.55, 0), uv=1.0)
    else:
        box(tmp, mi, (0.28, 0.24, 0.28), (0, 0.12, 0), uv=0.5)
        cyl(tmp, mi, 0.085, 0.065, h, center=(0, 0.24, 0), seg=8, uv=0.5)
        box(tmp, mi_acc, (0.10, 0.10, 0.10), (0, 0.24 + h, 0), uv=0.6)
        if arm > 0:
            box(tmp, mi_acc, (arm, 0.08, 0.08), (arm * 0.5, 0.24 + h - 0.05, 0), uv=0.6)
            box(tmp, mi_acc, (0.06, 0.34, 0.06), (arm * 0.9, 0.24 + h - 0.22, 0), uv=0.6)
            hx = arm * 0.9; hy = 0.24 + h - 0.36
        else:
            hx = 0; hy = 0.24 + h - 0.30
        box(tmp, mi_acc, (0.26, 0.06, 0.26), (hx, hy, 0), uv=0.6)
        box(tmp, mi_glow, (0.22, 0.34, 0.22), (hx, hy - 0.20, 0), uv=1.0)
        lathe(tmp, mi_acc, [(0.19, 0.0), (0.12, 0.08), (0.05, 0.14), (0.0, 0.18)], center=(hx, hy - 0.20, 0), seg=6, uv=0.7)
    mesh.add_mesh(tmp, xform=G.translate(cx, cy, cz))
    return mesh


def waterwheel(mesh, rng, radius=3.2, width=1.4, mi_wood=None, mi_acc=None, mi_iron=None):
    """Overshot water wheel in the XY plane centred at origin (rotates around Z in preview)."""
    mw = mi_wood if mi_wood is not None else MI["wood"]
    ma = mi_acc if mi_acc is not None else MI["wood_red"]
    mi = mi_iron if mi_iron is not None else MI["iron"]
    tmp = G.Mesh("ww")
    seg = 12
    # rim rings (two, at z = +-width/2) built as segmented tube along circle
    for zz in (-width * 0.5, width * 0.5):
        pts = [(math.cos(2 * math.pi * i / seg) * radius, math.sin(2 * math.pi * i / seg) * radius, zz) for i in range(seg + 1)]
        tube(tmp, mw, pts, [0.13] * len(pts), seg=6, uv=0.5)
        pts2 = [(math.cos(2 * math.pi * i / seg) * (radius - 0.42), math.sin(2 * math.pi * i / seg) * (radius - 0.42), zz) for i in range(seg + 1)]
        tube(tmp, mw, pts2, [0.09] * len(pts2), seg=6, uv=0.5)
    # paddles
    npad = 16
    for i in range(npad):
        a = 2 * math.pi * i / npad
        px, py = math.cos(a) * (radius - 0.28), math.sin(a) * (radius - 0.28)
        box(tmp, ma, (0.72, 0.09, width + 0.16), (px, py, 0), ry=0.0, rz=a + math.pi * 0.5, uv=0.5, col=tint_col(rng, 0.08), bevel=0.02)
    # spokes
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.15
        for zz in (-width * 0.42, width * 0.42):
            # spoke bar from hub to rim
            cx, cy = math.cos(a) * radius * 0.52, math.sin(a) * radius * 0.52
            box(tmp, mw, (radius * 0.98, 0.13, 0.13), (cx, cy, zz), rz=a, uv=0.5, col=tint_col(rng, 0.06))
    # hub + axle
    cyl(tmp, mi, 0.34, 0.34, width + 0.9, center=(0, -(width + 0.9) * 0.5, 0), rx=math.pi * 0.5, seg=10, uv=0.5)
    cyl(tmp, ma, 0.56, 0.56, 0.5, center=(0, -0.25, 0), rx=math.pi * 0.5, seg=12, uv=0.5)
    # outer gear ring
    for i in range(22):
        a = 2 * math.pi * i / 22
        box(tmp, mi, (0.18, 0.22, 0.16), (math.cos(a) * (radius + 0.20), math.sin(a) * (radius + 0.20), width * 0.5 + 0.02), rz=a, uv=0.6, bevel=0.02)
    mesh.add_mesh(tmp)
    return mesh
