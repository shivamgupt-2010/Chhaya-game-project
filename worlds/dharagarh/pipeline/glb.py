#!/usr/bin/env python3
"""Minimal glTF 2.0 binary (.glb) writer + mesh utilities for Dharagarh.
Positions are in meters, Y up. Supports multi-primitive meshes, PBR textures (URI refs),
vertex colors, tangents optional.
"""
import json, struct, os
import numpy as np


class Mesh:
    def __init__(self, name="mesh"):
        self.name = name
        self.pos = []   # list of (N,3)
        self.nrm = []
        self.uv = []
        self.col = []
        self.idx = []   # list of (M,3) int
        self.mat = []   # material index per primitive
        self._count = 0

    def add(self, pos, nrm=None, uv=None, col=None, idx=None, mat=0, xform=None):
        """Add a primitive chunk. pos (N,3); idx (M,3) or None for sequential tris (N%3==0)."""
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
        if xform is not None:
            pos = apply_xform(pos, xform)
        n = len(pos)
        if nrm is None:
            nrm = np.zeros_like(pos)
            nrm[:, 1] = 1.0
        else:
            nrm = np.asarray(nrm, dtype=np.float64).reshape(-1, 3)
            if xform is not None:
                nrm = apply_xform_dir(nrm, xform)
        if uv is None:
            uv = np.zeros((n, 2))
        else:
            uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
        if col is None:
            col = None
        else:
            col = np.asarray(col, dtype=np.float64)
            if col.ndim == 1:
                col = np.tile(col, (n, 1))[:, :3]
            col = col[:, :3]
        if idx is None:
            idx = np.arange(n, dtype=np.int64).reshape(-1, 3)
        else:
            idx = np.asarray(idx, dtype=np.int64).reshape(-1, 3)
        self.pos.append(pos); self.nrm.append(nrm); self.uv.append(uv)
        self.col.append(col); self.idx.append(idx + self._count); self.mat.append(mat)
        self._count += n
        return self

    def add_mesh(self, other, mat_offset=0, xform=None):
        base = self._count
        obase = 0  # vertex-space offset inside `other` (its own global indexing)
        for p, n, u, c, i, m in zip(other.pos, other.nrm, other.uv, other.col, other.idx, other.mat):
            if xform is not None:
                p = apply_xform(p, xform); n = apply_xform_dir(n, xform)
            self.pos.append(p); self.nrm.append(n); self.uv.append(u); self.col.append(c)
            self.idx.append(i - obase + base); self.mat.append(m + mat_offset)
            base += len(p); obase += len(p)
        self._count = base
        return self

    def tri_count(self):
        return int(sum(len(i) for i in self.idx))

    def bounds(self):
        p = np.concatenate(self.pos)
        return p.min(0), p.max(0)

    def transform(self, xform):
        self.pos = [apply_xform(p, xform) for p in self.pos]
        self.nrm = [apply_xform_dir(n, xform) for n in self.nrm]
        return self


def translate(x, y, z):
    m = np.eye(4); m[:3, 3] = [x, y, z]; return m


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m


def scale(sx, sy=None, sz=None):
    if sy is None:
        sy = sz = sx
    m = np.eye(4); m[0, 0] = sx; m[1, 1] = sy; m[2, 2] = sz; return m


def compose(t=(0, 0, 0), ry=0.0, s=1.0, rx=0.0, rz=0.0):
    m = translate(*t)
    if ry: m = m @ rot_y(ry)
    if rx: m = m @ rot_x(rx)
    if rz: m = m @ rot_z(rz)
    if np.ndim(s) == 0:
        m = m @ scale(s)
    else:
        m = m @ scale(*s)
    return m


def apply_xform(p, m):
    return p @ m[:3, :3].T + m[:3, 3]


def apply_xform_dir(n, m):
    A = m[:3, :3]
    out = n @ np.linalg.inv(A)
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    ln[ln < 1e-9] = 1.0
    return out / ln


def compute_normals(pos, idx):
    pos = np.asarray(pos, dtype=np.float64)
    idx = np.asarray(idx).reshape(-1, 3)
    n = np.zeros_like(pos)
    v0, v1, v2 = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    for k in range(3):
        np.add.at(n, idx[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln < 1e-9] = 1.0
    return n / ln


def flat_shade(pos, idx, uv=None, col=None):
    """Duplicate vertices per face for hard edges (returns pos, nrm, uv, col, idx)."""
    pos = np.asarray(pos, dtype=np.float64)
    idx = np.asarray(idx).reshape(-1, 3)
    v0, v1, v2 = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(fn, axis=1, keepdims=True); ln[ln < 1e-12] = 1.0
    fn = fn / ln
    nrm = np.repeat(fn, 3, axis=0)
    faces = idx.reshape(-1)
    npos = pos[faces]
    nidx = np.arange(len(npos)).reshape(-1, 3)
    nuv = None if uv is None else np.asarray(uv)[faces]
    ncol = None if col is None else np.asarray(col)[faces]
    return npos, nrm, nuv, ncol, nidx


def _bevel_box(hx, hy, hz, b, uv_scale):
    """Chamfered box: 6 inset faces + 12 edge bevels + 8 corner triangles, flat normals, planar UVs."""
    b = min(b, hx * 0.42, hy * 0.42, hz * 0.42)
    ix, iy, iz = hx - b, hy - b, hz - b
    P, N, U, I = [], [], [], []

    def push(pts, n):
        n = np.array(n, dtype=np.float64); n /= max(np.linalg.norm(n), 1e-9)
        p = np.array(pts, dtype=np.float64)
        if len(p) == 4:
            c = np.cross(p[1] - p[0], p[2] - p[0])
            if np.dot(c, n) < 0:
                p = p[::-1]
        elif len(p) == 3:
            c = np.cross(p[1] - p[0], p[2] - p[0])
            if np.dot(c, n) < 0:
                p = p[::-1]
        base = len(P)
        ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
        for q in p:
            P.append(q); N.append(n)
            if ax >= ay and ax >= az: u, v = q[2], q[1]
            elif ay >= az: u, v = q[0], q[2]
            else: u, v = q[0], q[1]
            U.append((u * uv_scale, v * uv_scale))
        if len(p) == 4:
            I.extend([(base, base + 1, base + 2), (base, base + 2, base + 3)])
        else:
            I.append((base, base + 1, base + 2))

    # 6 inset faces
    push([(-ix, -iy, hz), (ix, -iy, hz), (ix, iy, hz), (-ix, iy, hz)], (0, 0, 1))
    push([(ix, -iy, -hz), (-ix, -iy, -hz), (-ix, iy, -hz), (ix, iy, -hz)], (0, 0, -1))
    push([(hx, -iy, iz), (hx, -iy, -iz), (hx, iy, -iz), (hx, iy, iz)], (1, 0, 0))
    push([(-hx, -iy, -iz), (-hx, -iy, iz), (-hx, iy, iz), (-hx, iy, -iz)], (-1, 0, 0))
    push([(-ix, hy, iz), (ix, hy, iz), (ix, hy, -iz), (-ix, hy, -iz)], (0, 1, 0))
    push([(-ix, -hy, -iz), (ix, -hy, -iz), (ix, -hy, iz), (-ix, -hy, iz)], (0, -1, 0))
    # 12 edge bevels (2 tris each, one averaged normal -> reads as a crisp chamfer)
    for sy in (-1, 1):
        for sz in (-1, 1):
            push([(-ix, sy * hy, sz * iz), (ix, sy * hy, sz * iz), (ix, sy * iy, sz * hz), (-ix, sy * iy, sz * hz)], (0, sy, sz))
    for sx in (-1, 1):
        for sz in (-1, 1):
            push([(sx * hx, -iy, sz * iz), (sx * hx, iy, sz * iz), (sx * ix, iy, sz * hz), (sx * ix, -iy, sz * hz)], (sx, 0, sz))
    for sx in (-1, 1):
        for sy in (-1, 1):
            push([(sx * hx, sy * iy, -iz), (sx * hx, sy * iy, iz), (sx * ix, sy * hy, iz), (sx * ix, sy * hy, -iz)], (sx, sy, 0))
    # wait: edge orientation above needs each quad's points on the two adjacent faces; handled by auto-orient
    # 8 corner triangles
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                push([(sx * hx, sy * iy, sz * iz), (sx * ix, sy * hy, sz * iz), (sx * ix, sy * iy, sz * hz)], (sx, sy, sz))
    return dict(pos=np.array(P), nrm=np.array(N), uv=np.array(U), idx=np.array(I))


def make_box(sx, sy, sz, uv_scale=1.0, taper_top=1.0, noise_fn=None, bevel=0.0):
    """Centered box with per-face normals, UV in meters * uv_scale. Returns dict of arrays.
    bevel > 0 builds a chamfered block (catches rim light + shows mortar shadow lines)."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    if bevel > 0 and min(sx, sy, sz) > 2.2 * bevel:
        r = _bevel_box(hx, hy, hz, bevel, uv_scale)
        if noise_fn is not None:
            r["pos"] = r["pos"] + np.array(noise_fn(r["pos"]))
        return r
    faces = [
        # normal, 4 corners CCW from outside
        ((0, 0, 1),  [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
        ((0, 0, -1), [(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)]),
        ((1, 0, 0),  [(hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)]),
        ((-1, 0, 0), [(-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)]),
        ((0, 1, 0),  [(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)]),
        ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
    ]
    P, N, U, I = [], [], [], []
    for n, quad in faces:
        q = np.array(quad, dtype=np.float64)
        if taper_top != 1.0 and n[1] == 0:
            q[:, 1] *= np.where(q[:, 1] > 0, taper_top, 1.0)
        if noise_fn is not None:
            q = q + np.array(noise_fn(q))
        b = len(P)
        P.extend(q)
        N.extend([n] * 4)
        # planar UV in meters
        if abs(n[0]) > 0.5:
            uv = [(p[2], p[1]) for p in q]
        elif abs(n[1]) > 0.5:
            uv = [(p[0], p[2]) for p in q]
        else:
            uv = [(p[0], p[1]) for p in q]
        U.extend([(u * uv_scale, v * uv_scale) for u, v in uv])
        I.extend([(b, b + 1, b + 2), (b, b + 2, b + 3)])
    return dict(pos=np.array(P), nrm=np.array(N), uv=np.array(U), idx=np.array(I))


def add_box(mesh, size, center=(0, 0, 0), uv_scale=1.0, mat=0, ry=0.0, taper_top=1.0, noise_fn=None):
    b = make_box(size[0], size[1], size[2], uv_scale, taper_top, noise_fn)
    m = translate(*center) @ rot_y(ry)
    mesh.add(b["pos"], b["nrm"], b["uv"], idx=b["idx"], mat=mat, xform=m)
    return mesh


def add_cylinder(mesh, r_bottom, r_top, height, seg=12, center=(0, 0, 0), mat=0, uv_scale=1.0,
                 caps=True, noise_fn=None, ry=0.0):
    """Y-up cylinder, center at (x, y_base, z) + height up."""
    ang = np.linspace(0, 2 * np.pi, seg + 1)
    ys = np.array([0.0, height])
    rs = np.array([r_bottom, r_top])
    P, N, U = [], [], []
    for j in range(2):
        for i in range(seg + 1):
            x = np.cos(ang[i]); z = np.sin(ang[i])
            P.append((x * rs[j], ys[j], z * rs[j]))
            slope = (r_bottom - r_top) / max(height, 1e-6)
            N.append((x, slope, z))
            U.append((i / seg * 2 * np.pi * max(rs) * uv_scale, ys[j] * uv_scale))
    P = np.array(P); N = np.array(N); U = np.array(U)
    if noise_fn is not None:
        P = P + np.array(noise_fn(P))
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    row = seg + 1
    I = []
    for i in range(seg):
        a, b, c, d = i, i + 1, row + i, row + i + 1
        I.extend([(a, c, b), (b, c, d)])
    if caps:
        # top cap
        b = len(P)
        P = np.vstack([P, [(0, height, 0)]])
        N = np.vstack([N, [(0, 1, 0)]])
        U = np.vstack([U, [(0.5 * uv_scale * r_top, 0.5 * uv_scale * r_top)]])
        for i in range(seg):
            I.append((row + i, b, row + i + 1))
        b2 = len(P)
        P = np.vstack([P, [(0, 0, 0)]])
        N = np.vstack([N, [(0, -1, 0)]])
        U = np.vstack([U, [(0, 0)]])
        for i in range(seg):
            I.append((i + 1, b2, i))
    m = translate(*center) @ rot_y(ry)
    mesh.add(P, N, U, idx=np.array(I), mat=mat, xform=m)
    return mesh


def add_tube(mesh, pts, radii, seg=8, mat=0, uv_scale=1.0, cap=False):
    """Tube along polyline pts (N,3) with radii (N,)."""
    pts = np.asarray(pts, dtype=np.float64)
    radii = np.asarray(radii, dtype=np.float64)
    n = len(pts)
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    # parallel transport frame
    ref = np.array([0, 1, 0.0])
    if abs(np.dot(ref, tang[0])) > 0.9:
        ref = np.array([1, 0, 0.0])
    nrm = np.cross(tang[0], ref); nrm /= np.linalg.norm(nrm)
    frames = []
    for i in range(n):
        t = tang[i]
        nrm = nrm - t * np.dot(nrm, t)
        ln = np.linalg.norm(nrm)
        if ln < 1e-6:
            nrm = np.cross(t, ref); ln = np.linalg.norm(nrm)
        nrm /= ln
        bi = np.cross(t, nrm)
        frames.append((nrm, bi))
    ang = np.linspace(0, 2 * np.pi, seg + 1)
    P, N, U = [], [], []
    dist = 0.0
    for i in range(n):
        if i > 0:
            dist += np.linalg.norm(pts[i] - pts[i - 1])
        nn, bb = frames[i]
        for k in range(seg + 1):
            d = np.cos(ang[k]) * nn + np.sin(ang[k]) * bb
            P.append(pts[i] + d * radii[i])
            N.append(d)
            U.append((k / seg * 2 * np.pi * max(radii[i], 0.05) * uv_scale, dist * uv_scale))
    P = np.array(P); N = np.array(N); U = np.array(U)
    row = seg + 1
    I = []
    for i in range(n - 1):
        for k in range(seg):
            a, b, c, d = i * row + k, i * row + k + 1, (i + 1) * row + k, (i + 1) * row + k + 1
            I.extend([(a, c, b), (b, c, d)])
    mesh.add(P, N, U, idx=np.array(I), mat=mat)
    return mesh


def add_plane(mesh, w, h, center=(0, 0, 0), uv=(0, 0, 1, 1), mat=0, ry=0.0, rx=0.0, seg=1, col=None):
    """Plane in XZ (normal +Y) if rx=0, or XY (normal +Z) if rx=pi/2. uv=(u0,v0,u1,v1)."""
    P = []
    U = []
    for j in range(seg + 1):
        for i in range(seg + 1):
            P.append((-w / 2 + w * i / seg, 0.0, -h / 2 + h * j / seg))
            U.append((uv[0] + (uv[2] - uv[0]) * i / seg, uv[3] + (uv[1] - uv[3]) * j / seg))
    P = np.array(P); U = np.array(U)
    I = []
    for j in range(seg):
        for i in range(seg):
            a = j * (seg + 1) + i; b = a + 1; c = a + seg + 1; d = c + 1
            I.extend([(a, b, c), (b, d, c)])
    nrm = np.tile([0.0, 1.0, 0.0], (len(P), 1))
    m = translate(*center) @ rot_y(ry) @ rot_x(rx)
    mesh.add(P, nrm, U, col=col, idx=np.array(I), mat=mat, xform=m)
    return mesh


def add_quad(mesh, corners, uv=None, mat=0, double=False, col=None):
    """Quad from 4 corners (CCW seen from front). uv optional 4x2."""
    c = np.asarray(corners, dtype=np.float64)
    n = np.cross(c[1] - c[0], c[2] - c[0]); n /= max(np.linalg.norm(n), 1e-9)
    if uv is None:
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    uv = np.asarray(uv, dtype=np.float64)
    nrm = np.tile(n, (4, 1))
    idx = np.array([(0, 1, 2), (0, 2, 3)])
    cc = None if col is None else np.tile(np.asarray(col, dtype=np.float64), (4, 1))
    mesh.add(c, nrm, uv, col=cc, idx=idx, mat=mat)
    if double:
        mesh.add(c, -nrm, uv, col=cc, idx=np.array([(0, 2, 1), (0, 3, 2)]), mat=mat)
    return mesh


def save_glb(path, mesh, materials, textures=None):
    """materials: list of dicts {name, baseColor: [r,g,b,a], albedo, normal, orm, metallic, roughness,
    emissive: [r,g,b], alphaMode, alphaCutoff, doubleSided, roughnessMap, normalScale, uvScale?}
    Textures: dict name -> relative uri path (stored so consumers resolve from project root).
    """
    textures = textures or {}
    bin_parts = []
    offset = 0
    buffer_views = []
    accessors = []
    gltf_textures = []
    gltf_images = []
    gltf_samplers = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    tex_index = {}

    def add_view(data, target=None):
        nonlocal offset
        b = bytearray(data)
        pad = (4 - len(b) % 4) % 4
        b.extend(b"\x00" * pad)
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target is not None:
            bv["target"] = target
        buffer_views.append(bv)
        bin_parts.append(bytes(b))
        offset += len(b)
        return len(buffer_views) - 1

    def add_accessor(arr, ctype, atype, target=None, minmax=False):
        arr = np.ascontiguousarray(arr)
        bv = add_view(arr.tobytes(), target)
        acc = {"bufferView": bv, "componentType": ctype, "count": int(arr.shape[0]), "type": atype}
        if minmax:
            a2 = arr.reshape(arr.shape[0], -1)
            acc["min"] = [float(v) for v in a2.min(0)]
            acc["max"] = [float(v) for v in a2.max(0)]
        accessors.append(acc)
        return len(accessors) - 1

    def tex_ref(uri):
        if uri in tex_index:
            return tex_index[uri]
        gltf_images.append({"uri": uri})
        gltf_textures.append({"source": len(gltf_images) - 1, "sampler": 0})
        tex_index[uri] = len(gltf_textures) - 1
        return tex_index[uri]

    g_mats = []
    for m in materials:
        gm = {"name": m.get("name", "mat"), "pbrMetallicRoughness": {
            "baseColorFactor": list(m.get("baseColor", [1, 1, 1, 1])),
            "metallicFactor": float(m.get("metallic", 0.0)),
            "roughnessFactor": float(m.get("roughness", 1.0)),
        }}
        if m.get("albedo"):
            gm["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tex_ref(m["albedo"])}
        if m.get("orm"):
            gm["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": tex_ref(m["orm"])}
        if m.get("normal"):
            gm["normalTexture"] = {"index": tex_ref(m["normal"]), "scale": float(m.get("normalScale", 1.0))}
        if m.get("occlusion"):
            gm["occlusionTexture"] = {"index": tex_ref(m["occlusion"])}
        if m.get("emissive"):
            gm["emissiveFactor"] = list(m["emissive"])
            if m.get("emissiveTexture"):
                gm["emissiveTexture"] = {"index": tex_ref(m["emissiveTexture"])}
        if m.get("alphaMode"):
            gm["alphaMode"] = m["alphaMode"]
            if m.get("alphaCutoff") is not None:
                gm["alphaCutoff"] = float(m["alphaCutoff"])
        if m.get("doubleSided"):
            gm["doubleSided"] = True
        g_mats.append(gm)

    prims = []
    # Mesh.add() stores indices in global (mesh-wide) vertex space, but each chunk is
    # written as its own primitive with local vertices -> re-base indices per primitive.
    vbase = 0
    for p, n, u, c, i, mt in zip(mesh.pos, mesh.nrm, mesh.uv, mesh.col, mesh.idx, mesh.mat):
        i = np.asarray(i, dtype=np.int64) - vbase
        if i.size and (i.min() < 0 or i.max() >= len(p)):
            raise ValueError(f"index out of range in {mesh.name}: min {i.min()} max {i.max()} nverts {len(p)} chunk {len(prims)} vbase {vbase} mat {mt}")
        vbase += len(p)
        attrs = {}
        attrs["POSITION"] = add_accessor(p.astype(np.float32), 5126, "VEC3", 34962, True)
        attrs["NORMAL"] = add_accessor(n.astype(np.float32), 5126, "VEC3", 34962)
        attrs["TEXCOORD_0"] = add_accessor(u.astype(np.float32), 5126, "VEC2", 34962)
        if c is not None:
            attrs["COLOR_0"] = add_accessor(c.astype(np.float32), 5126, "VEC3", 34962)
        ia = i.astype(np.uint32).reshape(-1)
        attrs_idx = add_accessor(ia, 5125, "SCALAR", 34963)
        prim = {"attributes": attrs, "indices": attrs_idx, "material": int(mt), "mode": 4}
        prims.append(prim)

    gltf = {
        "asset": {"version": "2.0", "generator": "Dharagarh pipeline"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": mesh.name}],
        "meshes": [{"name": mesh.name, "primitives": prims}],
        "materials": g_mats,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": offset}],
    }
    if gltf_textures:
        gltf["textures"] = gltf_textures
        gltf["images"] = gltf_images
        gltf["samplers"] = gltf_samplers

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4:
        json_bytes += b" "
    bin_blob = b"".join(bin_parts)
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)
    return path


def load_glb_minimal(path, xform=None, drop_materials=True):
    """Load first mesh of a GLB into a Mesh (positive-index triangles only), returning Mesh."""
    d = open(path, "rb").read()
    clen, _ = struct.unpack("<II", d[12:20])
    j = json.loads(d[20:20 + clen])
    boff = 20 + clen + 8
    binb = d[boff:]
    CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(ai):
        a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
        dt = CT[a["componentType"]]; nc = NC[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", 0)
        n = a["count"]
        if stride and stride != np.dtype(dt).itemsize * nc:
            out = np.zeros((n, nc), dtype=dt)
            for k in range(n):
                out[k] = np.frombuffer(binb, dt, nc, off + k * stride)
            return out
        arr = np.frombuffer(binb, dt, n * nc, off).reshape(n, nc)
        return arr

    out = Mesh("imported")
    for mi, m in enumerate(j.get("meshes", [])):
        for pr in m["primitives"]:
            at = pr["attributes"]
            pos = acc(at["POSITION"]).astype(np.float64)
            if "NORMAL" in at:
                nrm = acc(at["NORMAL"]).astype(np.float64)
            else:
                nrm = None
            uv = acc(at["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in at else None
            idx = acc(pr["indices"]).astype(np.int64).reshape(-1, 3) if "indices" in pr else None
            if nrm is None:
                nrm = compute_normals(pos, idx)
            out.add(pos, nrm, uv, idx=idx, mat=0, xform=xform)
    return out, j
