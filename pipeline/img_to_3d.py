#!/usr/bin/env python3
"""CHHAYA — Real Image-to-3D Character & Guardian Builder.

Primary:  Microsoft TRELLIS.2 (outputs textured PBR .glb with Albedo/Metallic/Roughness/Normal)
Fallback: Tencent Hunyuan3D-2.1 (outputs textured .glb)

Uses official Hugging Face Gradio ZeroGPU Spaces over plain HTTPS (zero local GPU/Blender required).
"""
import argparse
import json
import mimetypes
import os
import shutil
import struct
import sys
import time
import urllib.parse
import urllib.request
import uuid

DEFAULT_OUT_DIR = "/data/user/0/ai.antigem/files/home/Chhaya-game-project/assets/characters/guardians"


def multipart_upload(url: str, filepath: str) -> str:
    boundary = "----CHHAYA3D" + uuid.uuid4().hex
    fname = os.path.basename(filepath)
    ctype = mimetypes.guess_type(filepath)[0] or "image/png"
    with open(filepath, "rb") as f:
        data = f.read()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files"; filename="{fname}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    with urllib.request.urlopen(req, timeout=90) as resp:
        res = json.loads(resp.read().decode())
    return res[0] if isinstance(res, list) else res


def gradio_sse_call(base: str, api_prefix: str, endpoint: str, payload: list, timeout: int = 480):
    url = f"{base}{api_prefix}/call/{endpoint.lstrip('/')}"
    req = urllib.request.Request(
        url,
        data=json.dumps({"data": payload}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        event_id = json.loads(resp.read().decode())["event_id"]
    sse_url = f"{url}/{event_id}"
    req2 = urllib.request.Request(sse_url, headers={"Accept": "text/event-stream"})
    with urllib.request.urlopen(req2, timeout=timeout) as resp:
        cur_event = None
        for raw in resp:
            line = raw.decode("utf-8", errors="ignore").strip()
            if line.startswith("event:"):
                cur_event = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                dat = line.split(":", 1)[1].strip()
                if cur_event == "complete":
                    return json.loads(dat)
                elif cur_event == "error":
                    raise RuntimeError(f"Gradio error on {endpoint}: {dat[:400]}")
                elif cur_event == "log":
                    print(f"  [{endpoint}] {dat[:120]}", flush=True)
    raise RuntimeError(f"Stream ended without complete event on {endpoint}")


def audit_glb(fp: str) -> dict:
    sz = os.path.getsize(fp) / (1024 * 1024)
    with open(fp, "rb") as f:
        magic, version, length = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise RuntimeError(f"Not a valid GLB file: {fp}")
        clen, ctype = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(clen).decode())
    acc = gltf.get("accessors", [])
    tris = 0
    for m in gltf.get("meshes", []):
        for p in m.get("primitives", []):
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif "POSITION" in p.get("attributes", {}):
                tris += acc[p["attributes"]["POSITION"]]["count"] // 3
    mats = gltf.get("materials", [])
    pbr_flags = []
    for mat in mats:
        pmr = mat.get("pbrMetallicRoughness", {})
        pbr_flags.append({
            "name": mat.get("name", "mat"),
            "baseColor": "baseColorTexture" in pmr,
            "metallicRoughness": "metallicRoughnessTexture" in pmr,
            "normal": "normalTexture" in mat,
            "emissive": "emissiveTexture" in mat,
        })
    return {
        "mb": round(sz, 2),
        "tris": tris,
        "meshes": len(gltf.get("meshes", [])),
        "mats": len(mats),
        "images": len(gltf.get("images", [])),
        "skins": len(gltf.get("skins", [])),
        "animations": len(gltf.get("animations", [])),
        "pbr": pbr_flags,
    }


def extract_file_url(base: str, api_prefix: str, obj):
    if isinstance(obj, dict):
        if obj.get("url") and str(obj["url"]).startswith("http"):
            return obj["url"]
        if obj.get("path") and str(obj["path"]).endswith((".glb", ".obj", ".png")):
            return f"{base}{api_prefix}/file={urllib.parse.quote(obj['path'], safe='/')}"
        for v in obj.values():
            u = extract_file_url(base, api_prefix, v)
            if u:
                return u
    elif isinstance(obj, list):
        for v in obj:
            u = extract_file_url(base, api_prefix, v)
            if u:
                return u
    return None


def build_trellis2(
    img_path: str,
    out_glb: str,
    resolution: str = "1024",
    decimation: int = 80000,
    tex_size: int = 2048,
    seed: int = 42,
):
    base, prefix = "https://microsoft-trellis-2.hf.space", "/gradio_api"
    print(f"[TRELLIS.2] Uploading {os.path.basename(img_path)} ...", flush=True)
    up_path = multipart_upload(f"{base}{prefix}/upload", img_path)
    fd = {
        "path": up_path,
        "url": f"{base}{prefix}/file={urllib.parse.quote(up_path, safe='/')}",
        "orig_name": os.path.basename(img_path),
        "meta": {"_type": "gradio.FileData"},
    }
    print("[TRELLIS.2] /start_session ...", flush=True)
    gradio_sse_call(base, prefix, "start_session", [], timeout=60)
    print("[TRELLIS.2] /preprocess_image ...", flush=True)
    prep = gradio_sse_call(base, prefix, "preprocess_image", [fd], timeout=120)
    prep_img = prep[0] if isinstance(prep, list) else prep
    print(
        f"[TRELLIS.2] /generate_glb (res={resolution}, tris={decimation}, tex={tex_size}, seed={seed}) ...",
        flush=True,
    )
    res = gradio_sse_call(
        base,
        prefix,
        "generate_glb",
        [
            prep_img, seed, resolution,
            7.5, 0.7, 12, 5.0,
            7.5, 0.5, 12, 3.0,
            1.0, 0.0, 12, 3.0,
            decimation, tex_size,
        ],
        timeout=480,
    )
    url = extract_file_url(base, prefix, res)
    if not url:
        raise RuntimeError(f"No GLB URL in TRELLIS.2 response: {str(res)[:400]}")
    print(f"[TRELLIS.2] Downloading {url[:100]} ...", flush=True)
    urllib.request.urlretrieve(url, out_glb)


def build_hunyuan21(img_path: str, out_glb: str, octree: int = 320, steps: int = 30, seed: int = 1234):
    base, prefix = "https://tencent-hunyuan3d-2-1.hf.space", ""
    print(f"[HY2.1] Uploading {os.path.basename(img_path)} ...", flush=True)
    up_path = multipart_upload(f"{base}/upload", img_path)
    file_data = {
        "path": up_path,
        "url": f"{base}/file={urllib.parse.quote(up_path, safe='/')}",
        "orig_name": os.path.basename(img_path),
        "meta": {"_type": "gradio.FileData"},
    }
    print(f"[HY2.1] /generation_all (octree={octree}, steps={steps}, seed={seed}) ...", flush=True)
    res = gradio_sse_call(
        base,
        prefix,
        "generation_all",
        [file_data, None, None, None, None, steps, 5.0, seed, octree, True, 8000, False],
        timeout=480,
    )
    url = extract_file_url(base, prefix, res)
    if not url:
        raise RuntimeError(f"No GLB URL in HY2.1 response: {str(res)[:400]}")
    print(f"[HY2.1] Downloading {url[:100]} ...", flush=True)
    urllib.request.urlretrieve(url, out_glb)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", help="Asset slug (e.g. agnikund_guardian)")
    p.add_argument("image", help="Input full-body A-pose reference PNG/JPG")
    p.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
    p.add_argument("--mirror-dir", default=None, help="Optional secondary folder copy")
    p.add_argument("--engine", choices=["auto", "trellis2", "hy21"], default="auto")
    p.add_argument("--tris", type=int, default=80000, help="TRELLIS.2 decimation target")
    p.add_argument("--tex-size", type=int, default=2048, help="TRELLIS.2 UV texture atlas size")
    p.add_argument("--octree", type=int, default=320, help="HY2.1 octree resolution")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    out_glb = os.path.join(args.out_dir, f"{args.name}.glb")

    t0 = time.time()
    engines = ["trellis2", "hy21"] if args.engine == "auto" else [args.engine]
    last_err = None
    for eng in engines:
        try:
            if eng == "trellis2":
                build_trellis2(args.image, out_glb, decimation=args.tris, tex_size=args.tex_size, seed=args.seed)
            else:
                build_hunyuan21(args.image, out_glb, octree=args.octree, seed=args.seed)
            info = audit_glb(out_glb)
            if args.mirror_dir:
                os.makedirs(args.mirror_dir, exist_ok=True)
                shutil.copy2(out_glb, os.path.join(args.mirror_dir, f"{args.name}.glb"))
            print(f"SUCCESS [{eng}] {args.name}.glb in {time.time()-t0:.1f}s -> {json.dumps(info)}", flush=True)
            return
        except Exception as e:
            print(f"WARN [{eng}] failed: {e}", flush=True)
            last_err = e
    print(f"ERROR all engines failed: {last_err}", file=sys.stderr, flush=True)
    sys.exit(1)


if __name__ == "__main__":
    main()
