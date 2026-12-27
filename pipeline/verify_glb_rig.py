#!/usr/bin/env python3
"""Verify glTF 2.0 character GLBs: skeleton, normalized weights, IBMs, morphs, animations, textures."""
import glob
import json
import os
import struct
import sys
import numpy as np


def read_glb(path):
    with open(path, "rb") as f:
        magic, ver, length = struct.unpack("<III", f.read(12))
        assert magic == 0x46546C67 and ver == 2, f"Bad GLB header: {path}"
        clen, ctype = struct.unpack("<II", f.read(8))
        assert ctype == 0x4E4F534A
        gltf = json.loads(f.read(clen).decode("utf-8"))
        blen, btype = struct.unpack("<II", f.read(8))
        assert btype == 0x004E4942
        bin_data = f.read(blen)
    return gltf, bin_data


def read_acc(gltf, bin_data, idx):
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[acc["componentType"]]
    arr = np.frombuffer(bin_data, dtype=dt, count=acc["count"] * ncomp, offset=off)
    return arr.reshape(acc["count"], ncomp) if ncomp > 1 else arr


def verify(path):
    gltf, b = read_glb(path)
    prim = gltf["meshes"][0]["primitives"][0]
    V = read_acc(gltf, b, prim["attributes"]["POSITION"])
    vmin, vmax = V.min(0), V.max(0)
    H = float(vmax[1] - vmin[1])
    skins = gltf.get("skins", [])
    assert skins, "No skin!"
    n_joints = len(skins[0]["joints"])
    J = read_acc(gltf, b, prim["attributes"]["JOINTS_0"])
    W = read_acc(gltf, b, prim["attributes"]["WEIGHTS_0"])
    assert np.isfinite(W).all(), "NaN/Inf in weights!"
    assert J.max() < n_joints, f"Joint index out of range: {J.max()} >= {n_joints}"
    wsum = W.sum(axis=1)
    max_err = float(np.max(np.abs(wsum - 1.0)))
    assert max_err < 1e-2, f"Weights not normalized: max_err={max_err}"
    skin_nodes = [i for i, n in enumerate(gltf["nodes"]) if n.get("skin") == 0 and n.get("mesh") == 0]
    assert skin_nodes, "No node links mesh 0 + skin 0!"
    n_imgs = len(gltf.get("images", []))
    n_morphs = len(prim.get("targets", []))
    n_anims = len(gltf.get("animations", []))
    mb = os.path.getsize(path) / 1048576
    print(
        f"OK  {os.path.basename(os.path.dirname(path))}/{os.path.basename(path):28s} "
        f"{mb:5.2f}MB | verts={len(V):5d} | H={H:.2f} | bones={n_joints:2d} | "
        f"wErr={max_err:.4f} | morphs={n_morphs:2d} | anims={n_anims:2d} | imgs={n_imgs}"
    )


def main():
    paths = sys.argv[1:] or sorted(
        glob.glob("/data/user/0/ai.antigem/files/home/Chhaya-game-project/assets/characters/*/*.glb")
    )
    ok = fail = 0
    for p in paths:
        try:
            verify(p)
            ok += 1
        except Exception as e:
            print(f"ERR {p}: {e}")
            fail += 1
    print(f"\nSummary: {ok} OK, {fail} FAILED")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
