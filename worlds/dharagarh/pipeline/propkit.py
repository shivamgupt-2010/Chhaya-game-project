#!/usr/bin/env python3
"""Prop building kit for Dharagarh: materials + geometry helpers on top of glb.py."""
import math, os, random
import numpy as np
import glb as G

ROOT = "/storage/emulated/0/DHARAGARH"
MODELS = os.path.join(ROOT, "assets/models")
TEXREL = "../textures/props/"
FOLREL = "../foliage/"

# ------------------------------------------------------------------ materials
def M(name, tex=None, rough=0.9, metal=0.0, tint=(1, 1, 1, 1), normal=True, double=False,
      alpha=None, cutoff=0.35, emissive=None, albedo=None, nrm=None, orm=True, normal_scale=1.0):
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
        d["orm"] = TEXREL + tex + "_orm.jpg"
        d["occlusion"] = d["orm"]
        d["roughness"] = 1.0
    if double:
        d["doubleSided"] = True
    if alpha:
        d["alphaMode"] = alpha
        d["alphaCutoff"] = cutoff
    if emissive is not None:
        d["emissive"] = list(emissive)
    return d

def std_materials():
    """Shared material table (indices stable across props)."""
    mats = [
        M("rock", "rock", rough=0.93),                                   # 0
        M("rock_dark", "rock_dark", rough=0.95),                         # 1
        M("rock_red", "rock_red", rough=0.93),                           # 2
        M("wood", "wood", rough=0.88),                                   # 3
        M("bark", "bark", rough=0.95),                                   # 4
        M("fabric", "fabric", rough=0.92, double=True),                  # 5
        M("paving", "paving", rough=0.86),                               # 6
        M("cobble", "cobble", rough=0.88),                               # 7
        M("sand", "sand", rough=0.97),                                   # 8
        M("moss", "moss", rough=0.95),                                   # 9
        M("glyph_glow", None, rough=0.6, tint=(0.26, 0.17, 0.07, 1), emissive=(0.95, 0.56, 0.22)),   # 10
        M("orb_glow", None, rough=0.35, tint=(0.35, 0.42, 0.18, 1), emissive=(0.85, 1.0, 0.42)),     # 11
        M("rune_teal", None, rough=0.5, tint=(0.05, 0.18, 0.2, 1), emissive=(0.25, 0.95, 0.9)),      # 12
        M("coal", None, rough=0.8, tint=(0.2, 0.05, 0.02, 1), emissive=(1.0, 0.36, 0.08)),           # 13
        M("iron", None, rough=0.55, metal=0.7, tint=(0.16, 0.14, 0.13, 1)),                          # 14
        M("leaf_acacia", None, rough=0.85, albedo=FOLREL + "leaf_acacia.png", normal=False, double=True, alpha="MASK", cutoff=0.35),  # 15
        M("leaf_banyan", None, rough=0.8, albedo=FOLREL + "leaf_banyan.png", normal=False, double=True, alpha="MASK", cutoff=0.35),  # 16
        M("grass_card", None, rough=0.9, albedo=FOLREL + "grass_card.png", normal=False, double=True, alpha="MASK", cutoff=0.3),     # 17
        M("shrub_card", None, rough=0.9, albedo=FOLREL + "shrub_card.png", normal=False, double=True, alpha="MASK", cutoff=0.3),     # 18
        M("cloth_red", "fabric", rough=0.92, tint=(0.80, 0.40, 0.26, 1), double=True),   # 19
        M("cloth_ochre", "fabric", rough=0.92, tint=(0.90, 0.74, 0.44, 1), double=True), # 20
        M("cloth_indigo", "fabric", rough=0.92, tint=(0.34, 0.42, 0.60, 1), double=True),# 21
        M("cloth_cream", "fabric", rough=0.92, tint=(0.92, 0.88, 0.78, 1), double=True),  # 22
        M("clay", "sand", rough=0.82, tint=(0.84, 0.54, 0.36, 1)),       # 23
        M("clay_dark", "sand", rough=0.85, tint=(0.62, 0.38, 0.26, 1)),  # 24
        M("water_dark", None, rough=0.08, metal=0.3, tint=(0.05, 0.09, 0.1, 1)),  # 25
        M("paper", None, rough=0.9, tint=(0.92, 0.86, 0.72, 1)),         # 26
        M("rock_moss", "rock_dark", rough=0.95, tint=(0.74, 0.84, 0.62, 1)),  # 27
        M("sandstone", "sandstone", rough=0.9),                          # 28
        M("sandstone_dark", "sandstone_dark", rough=0.92),               # 29
        M("sandstone_red", "sandstone_red", rough=0.9),                  # 30
        M("sandstone_carved", "sandstone", rough=0.88, tint=(1.06, 1.03, 0.98, 1)),  # 31
        M("glyph_stone", "sandstone_dark", rough=0.92, tint=(0.55, 0.50, 0.44, 1)),  # 32
        M("bark_pale", "bark", rough=0.95, tint=(1.12, 1.08, 1.0, 1)),   # 33
        M("grass_blade", None, rough=0.9, tint=(1.0, 0.94, 0.80, 1), double=True),  # 34: vertex-coloured real grass blades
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
    """Chamfer amount for a block: only blocks big enough that the chamfer reads at walking distance."""
    m = min(size[0], size[1], size[2])
    if m < min_dim:
        return 0.0
    return min(cap, max(0.012, m * k))

def box(mesh, mi, size, center=(0, 0, 0), ry=0.0, uv=0.5, taper=1.0, noise=None, rx=0.0, rz=0.0, col=None, bevel=None):
    if bevel is None:
        bevel = auto_bevel(size)
    b = G.make_box(size[0], size[1], size[2], uv, taper, noise, bevel)
    mesh.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=mi, xform=xf(center, ry, rx, rz))
    return mesh

def cyl(mesh, mi, r0, r1, h, center=(0, 0, 0), seg=12, uv=0.5, ry=0.0, rx=0.0, rz=0.0, caps=True, col=None):
    """Cylinder with base at center, extending +Y by h."""
    tmp = G.Mesh("t")
    G.add_cylinder(tmp, r0, r1, h, seg=seg, center=(0, 0, 0), mat=mi, uv_scale=uv, caps=caps)
    p, n, u, i = tmp.pos[0], tmp.nrm[0], tmp.uv[0], tmp.idx[0]
    mesh.add(p, n, u, col=col, idx=i, mat=mi, xform=xf(center, ry, rx, rz))
    return mesh

def tube(mesh, mi, pts, radii, seg=8, uv=0.5, col=None):
    tmp = G.Mesh("t")
    G.add_tube(tmp, pts, radii, seg=seg, mat=mi, uv_scale=uv)
    mesh.add(tmp.pos[0], tmp.nrm[0], tmp.uv[0], col=col, idx=tmp.idx[0], mat=mi)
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
    rng = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for k in range(5):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        f = rng.uniform(1.2, 3.2) * (1 + k * 0.5)
        ph = rng.uniform(0, 6.28)
        out += np.sin(P @ d * f + ph) / (1 + k * 0.6)
    return out * amp / 2.2

def blob(mesh, mi, center, radius, seed=0, squash=(1, 1, 1), rough=0.26, seg=14, rings=9, uv=0.3, ry=0.0, col=None, flat_bottom=None, rx=0.0, rz=0.0):
    """Noise-displaced sphere (rock/boulder)."""
    P, U = [], []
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
    mesh.add(P, nrm, U, col=col, idx=I, mat=mi, xform=xf(center, ry, rx, rz))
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

def cell_uv(cell):
    """UV rect for a 2x2 atlas cell (0..3), row 0 = top of image."""
    cx = cell % 2; cy = cell // 2
    u0 = cx * 0.5; u1 = u0 + 0.5
    v1 = 1.0 - cy * 0.5; v0 = v1 - 0.5
    return (u0 + 0.01, v0 + 0.01, u1 - 0.01, v1 - 0.01)

def save(name, mesh, mats, out_dir=None):
    out_dir = out_dir or MODELS
    p = os.path.join(out_dir, name + ".glb")
    G.save_glb(p, mesh, mats)
    lo, hi = mesh.bounds()
    print(f"  {name}.glb  tris={mesh.tri_count():6d}  size=({hi[0]-lo[0]:.1f},{hi[1]-lo[1]:.1f},{hi[2]-lo[2]:.1f})  y=[{lo[1]:.2f},{hi[1]:.2f}]")
    return p

# ------------------------------------------------------------------ organic paths / roots
def catmull(pts, n=24):
    """Catmull-Rom spline through control points -> n samples."""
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
    """Smooth organic polyline from start to end (sine-wobble control points + Catmull-Rom)."""
    s = np.array(start, dtype=np.float64); e = np.array(end, dtype=np.float64)
    d = e - s
    L = max(np.linalg.norm(d), 1e-6)
    # perpendicular basis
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
    """Smooth tapering root tube."""
    pts = root_path(rng, start, end, n=n, wig=wig, sag=sag)
    t = np.linspace(0, 1, len(pts))
    radii = r0 + (r1 - r0) * t ** 0.85
    if bulge:
        radii = radii * (1.0 + bulge * np.sin(t * math.pi))
    tube(mesh, mi, pts, radii, seg=seg, uv=uv, col=col)
    return pts

# ------------------------------------------------------------------ masonry helpers
def tint_col(rng, amt=0.10, warm=0.04):
    """Per-block vertex colour: brightness + slight warm/cool shift."""
    b = 1.0 + rng.uniform(-amt, amt)
    w = rng.uniform(-warm, warm)
    return (min(1.0, b * (1.0 + w)), b, min(1.0, b * (1.0 - w)))

def ashlar(mesh, mi, rng, length, height, thick, course_h=0.55, block_w=1.3, tint=0.10, gap=0.014,
           jitter=0.03, xform=None, top_fn=None, skip_fn=None, base_y=0.0, alt_mi=None, alt_p=0.12,
           front=0.0, uv=0.42, col_amt=None):
    """Ashlar block wall in local XY plane: spans x in [-length/2, length/2], y in [base_y, base_y+height],
    front face at z=front, thickness extends to z=front-thick. Staggered courses, per-block tint & depth jitter.
    top_fn(x) -> local max height (broken tops); skip_fn(x, y) -> True to leave a hole (openings)."""
    tmp = G.Mesh("w")
    n_courses = max(1, int(math.ceil(height / course_h)))
    ca = tint if col_amt is None else col_amt
    for c in range(n_courses):
        y0 = base_y + c * course_h
        ch = min(course_h, base_y + height - y0)
        if ch <= 0.02:
            break
        # stagger joints per course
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
            if top_fn is not None:
                th = top_fn(cx)
                if y0 >= th:
                    continue
                if y0 + ch > th:
                    ch2 = max(0.12, th - y0)
                    cy = y0 + ch2 / 2
                else:
                    ch2 = ch
            else:
                ch2 = ch
            zj = rng.uniform(-jitter, jitter)
            m_use = mi
            if alt_mi is not None and rng.random() < alt_p:
                m_use = alt_mi
            col = tint_col(rng, ca)
            bw_, bh_, bt_ = w - gap, ch2 - gap, thick
            bev = min(0.030, max(0.010, min(bw_, bh_, bt_) * 0.065)) if min(bw_, bh_, bt_) > 0.16 else 0.0
            b = G.make_box(bw_, bh_, bt_, uv, bevel=bev)
            tmp.add(b["pos"], b["nrm"], b["uv"], col=col, idx=b["idx"], mat=m_use, xform=G.translate(cx, cy, front - thick / 2 + zj))
    mesh.add_mesh(tmp, xform=xform)
    return mesh

def cornice(mesh, mi, rng, length, y, depth=0.55, thick=0.22, brackets=True, bracket_step=1.05, xform=None, front=0.0, bh=0.26, col=None):
    """Chhajja-style overhanging cornice along local X at height y, projecting +Z from `front`."""
    tmp = G.Mesh("c")
    box(tmp, mi, (length, thick, depth), (0, y + thick / 2, front + depth / 2 - 0.08), uv=0.5, col=col)
    # drip lip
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

def pendant(mesh, mi, center, size=0.6, ry=0.0, simple=False, col=None, ring_mi=None, depth=0.42):
    """The Dharagarh pendant: a hanging lotus-bud pendant (ring boss + teardrop bud + two side curls).
    Built facing +Z, centred at `center` (top ring at +0.55*size, bud tip at -0.95*size)."""
    tmp = G.Mesh("p")
    # bud (lathe around Y, squashed in Z)
    prof = [(0.0, -0.95), (0.20, -0.72), (0.36, -0.42), (0.40, -0.16), (0.30, 0.06), (0.14, 0.16), (0.0, 0.18)]
    lathe(tmp, mi, [(r * size, y * size) for r, y in prof], center=(0, 0, 0), seg=10, uv=0.9, sz=depth, col=col)
    # ring boss
    blob(tmp, ring_mi if ring_mi is not None else mi, (0, 0.50 * size, 0), 0.20 * size, seed=5, squash=(1, 1, 0.55), rough=0.05, seg=10, rings=6, uv=0.9, col=col)
    # top bar
    box(tmp, mi, (0.62 * size, 0.10 * size, 0.16 * size), (0, 0.72 * size, 0), uv=0.9, col=col)
    if not simple:
        for sx in (-1, 1):
            blob(tmp, mi, (sx * 0.46 * size, -0.10 * size, 0), 0.17 * size, seed=7 + sx, squash=(0.8, 1.25, 0.5), rough=0.05, seg=8, rings=5, uv=0.9, col=col)
    mesh.add_mesh(tmp, xform=xf(center, ry))
    return mesh

def niche(mesh, mi_frame, mi_dark, center, w, h, depth=0.32, ry=0.0, arch=True, sill=True, col=None, mi_glow=None):
    """Recessed wall niche facing +Z at center (bottom-centre). Dark back, jambs, corbelled top, sill."""
    tmp = G.Mesh("n")
    # dark recess back
    box(tmp, mi_dark, (w, h, 0.10), (0, h / 2, -depth + 0.05), uv=0.6, col=(0.62, 0.60, 0.58))
    # jambs
    for sx in (-1, 1):
        box(tmp, mi_frame, (0.20, h + 0.1, depth + 0.06), (sx * (w / 2 + 0.08), h / 2, -depth / 2 + 0.03), uv=0.7, col=col)
    if sill:
        box(tmp, mi_frame, (w + 0.5, 0.16, depth + 0.14), (0, -0.06, -depth / 2 + 0.07), uv=0.7, col=col)
    if arch:
        # corbelled pointed top: 3 shrinking courses
        for k in range(3):
            cw = w + 0.36 - k * (w * 0.26)
            box(tmp, mi_frame, (cw, 0.16, depth + 0.06), (0, h + 0.08 + k * 0.16, -depth / 2 + 0.03), uv=0.7, col=col)
        box(tmp, mi_frame, (w * 0.34, 0.18, depth + 0.06), (0, h + 0.08 + 3 * 0.16, -depth / 2 + 0.03), uv=0.7, col=col)
    else:
        box(tmp, mi_frame, (w + 0.5, 0.20, depth + 0.10), (0, h + 0.08, -depth / 2 + 0.05), uv=0.7, col=col)
    if mi_glow is not None:
        box(tmp, mi_glow, (w * 0.72, 0.05, 0.04), (0, h * 0.62, -depth + 0.12), uv=1.0)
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
    cyl(mesh, mi, r * 1.02, r * 0.92, sh, center=(x, yb, z), seg=seg, uv=uv)
    # carved bands on shaft
    for fy in (0.30, 0.62):
        cyl(mesh, mi_acc, r * 1.06, r * 1.06, 0.14, center=(x, yb + sh * fy, z), seg=seg, uv=uv, col=tint_col(rng, 0.05))
    if capital:
        yc = yb + sh
        lathe(mesh, mi_acc, [(r * 0.95, 0.0), (r * 1.12, 0.14), (r * 1.42, 0.34), (r * 1.5, 0.42)], center=(x, yc, z), seg=seg, uv=uv)
        box(mesh, mi_acc, (r * 3.1, 0.22, r * 3.1), (x, yc + 0.53, z), uv=uv, col=tint_col(rng, 0.05))
    return
