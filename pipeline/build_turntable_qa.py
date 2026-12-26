#!/usr/bin/env python3
"""CHHAYA — Pure-Python Solid Triangle 4-Angle GLB Turnaround QA Renderer.

Renders crisp FRONT | 3/4 | SIDE | BACK preview sheets from any textured .glb
file using numpy + PIL/cv2 z-buffer triangle rasterization (zero Blender/GPU needed!).
Unlike point-cloud previews, real textured triangles show solid surfaces cleanly.
"""
import argparse
import io
import json
import math
import os
import struct
import numpy as np
from PIL import Image, ImageDraw


def _read_accessor(gltf, bin_data, idx):
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    count = acc["count"]
    ctype = acc["componentType"]
    dtype_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    ncomp_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    dt = dtype_map[ctype]
    nc = ncomp_map[acc["type"]]
    stride = bv.get("byteStride", 0)
    item_sz = np.dtype(dt).itemsize * nc
    if stride and stride != item_sz:
        raw = np.frombuffer(bin_data, dtype=np.uint8, count=count * stride, offset=offset).reshape(count, stride)
        arr = np.frombuffer(raw[:, :item_sz].tobytes(), dtype=dt).reshape(count, nc)
    else:
        arr = np.frombuffer(bin_data, dtype=dt, count=count * nc, offset=offset).reshape(count, nc)
    return arr.astype(np.float32) if dt == np.float32 else arr


def load_glb_first_mesh(path: str):
    with open(path, "rb") as f:
        magic, _, _ = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"Not GLB: {path}")
        jlen, _ = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(jlen).decode())
        bhdr = f.read(8)
        blen, _ = struct.unpack("<II", bhdr)
        bin_data = f.read(blen)

    verts_all, uvs_all, faces_all = [], [], []
    v_off = 0
    tex_img = None
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            pos = _read_accessor(gltf, bin_data, attrs["POSITION"])
            if "TEXCOORD_0" in attrs:
                uv = _read_accessor(gltf, bin_data, attrs["TEXCOORD_0"])
            else:
                uv = np.zeros((len(pos), 2), dtype=np.float32)
            if "indices" in prim:
                idx = _read_accessor(gltf, bin_data, prim["indices"]).reshape(-1, 3).astype(np.int32)
            else:
                idx = np.arange(len(pos) // 3 * 3, dtype=np.int32).reshape(-1, 3)
            verts_all.append(pos)
            uvs_all.append(uv)
            faces_all.append(idx + v_off)
            v_off += len(pos)
            if tex_img is None and "material" in prim:
                mat = gltf["materials"][prim["material"]]
                bct = mat.get("pbrMetallicRoughness", {}).get("baseColorTexture")
                if bct and "index" in bct:
                    ti = gltf["textures"][bct["index"]]["source"]
                    im_info = gltf["images"][ti]
                    if "bufferView" in im_info:
                        bv = gltf["bufferViews"][im_info["bufferView"]]
                        off = bv.get("byteOffset", 0)
                        raw = bin_data[off : off + bv["byteLength"]]
                        tex_img = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
    verts = np.vstack(verts_all)
    uvs = np.vstack(uvs_all)
    faces = np.vstack(faces_all)
    return verts, uvs, faces, tex_img, gltf


def render_view(verts, uvs, faces, tex, yaw_deg: float, w: int = 360, h: int = 460) -> Image.Image:
    # Center & normalize Y-up mesh
    mn = verts.min(axis=0)
    mx = verts.max(axis=0)
    center = (mn + mx) * 0.5
    extent = max((mx - mn).max(), 1e-5)
    v = (verts - center) / extent

    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    rot = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]], dtype=np.float32)
    vr = v @ rot.T

    # Simple orthographic-ish studio projection (slight perspective)
    cam_d = 2.6
    z = cam_d - vr[:, 2]
    scale = min(w, h) * 0.86 * (cam_d / np.maximum(z, 0.2))
    sx = w * 0.5 + vr[:, 0] * scale
    sy = h * 0.52 - vr[:, 1] * scale

    # Per-face normal & lighting
    p0 = vr[faces[:, 0]]
    p1 = vr[faces[:, 1]]
    p2 = vr[faces[:, 2]]
    fn = np.cross(p1 - p0, p2 - p0)
    flen = np.linalg.norm(fn, axis=1, keepdims=True) + 1e-8
    fn /= flen

    # Back-face cull in view space (+Z faces camera)
    vis = fn[:, 2] > -0.05
    f_vis = faces[vis]
    fn_vis = fn[vis]
    if len(f_vis) == 0:
        return Image.new("RGB", (w, h), (30, 34, 42))

    # Three-point studio shading (key front-right, cool fill left, warm rim)
    key = np.array([0.45, 0.55, 0.70], dtype=np.float32); key /= np.linalg.norm(key)
    fill = np.array([-0.6, 0.2, 0.5], dtype=np.float32); fill /= np.linalg.norm(fill)
    rim = np.array([0.0, 0.5, -0.85], dtype=np.float32); rim /= np.linalg.norm(rim)
    lit = (
        0.30
        + 0.62 * np.maximum(0.0, fn_vis @ key)
        + 0.22 * np.maximum(0.0, fn_vis @ fill)
        + 0.16 * np.maximum(0.0, fn_vis @ rim)
    )
    lit = np.clip(lit, 0.20, 1.15)

    # Sample centroid texture color per triangle (fast, solid, zero speckles!)
    if tex is not None:
        th, tw = tex.shape[:2]
        uv_c = (uvs[f_vis[:, 0]] + uvs[f_vis[:, 1]] + uvs[f_vis[:, 2]]) / 3.0
        tx = np.clip((uv_c[:, 0] % 1.0) * (tw - 1), 0, tw - 1).astype(np.int32)
        ty = np.clip((uv_c[:, 1] % 1.0) * (th - 1), 0, th - 1).astype(np.int32)
        base_col = tex[ty, tx].astype(np.float32)
    else:
        base_col = np.full((len(f_vis), 3), 185.0, dtype=np.float32)
    cols = np.clip(base_col * lit[:, None], 0, 255).astype(np.uint8)

    # Painter's algorithm sort (back to front) + cv2 fillConvexPoly for super-crisp triangles
    import cv2
    zc = (vr[f_vis[:, 0], 2] + vr[f_vis[:, 1], 2] + vr[f_vis[:, 2], 2]) / 3.0
    order = np.argsort(zc)
    canvas = np.full((h, w, 3), (32, 36, 44), dtype=np.uint8)
    px = sx[f_vis].astype(np.int32)
    py = sy[f_vis].astype(np.int32)
    for i in order:
        pts = np.stack([px[i], py[i]], axis=1)
        c = (int(cols[i, 0]), int(cols[i, 1]), int(cols[i, 2]))
        cv2.fillConvexPoly(canvas, pts, c, lineType=cv2.LINE_AA)
    return Image.fromarray(canvas, mode="RGB")


def build_qa_sheet(glb_path: str, out_jpg: str, title: str = ""):
    verts, uvs, faces, tex, gltf = load_glb_first_mesh(glb_path)
    sz_mb = os.path.getsize(glb_path) / (1024 * 1024)
    views = [("FRONT", 0), ("3/4", 42), ("SIDE", 90), ("BACK", 180)]
    pw, ph = 360, 460
    sheet = Image.new("RGB", (pw * 4, ph + 54), (20, 24, 30))
    draw = ImageDraw.Draw(sheet)
    header = f"{title or os.path.basename(glb_path)} | {sz_mb:.2f} MB | {len(faces):,} tris"
    draw.text((16, 16), header, fill=(242, 204, 118))
    for i, (label, yaw) in enumerate(views):
        im = render_view(verts, uvs, faces, tex, yaw, w=pw, h=ph)
        sheet.paste(im, (i * pw, 54))
        draw.text((i * pw + 12, 62), label, fill=(220, 228, 240))
    os.makedirs(os.path.dirname(out_jpg) or ".", exist_ok=True)
    sheet.save(out_jpg, quality=92)
    print(f"[QA] Saved 4-angle sheet -> {out_jpg} ({len(faces):,} tris)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("glb")
    p.add_argument("out_jpg")
    p.add_argument("--title", default="")
    args = p.parse_args()
    build_qa_sheet(args.glb, args.out_jpg, args.title)


if __name__ == "__main__":
    main()
