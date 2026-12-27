#!/usr/bin/env python3
"""CHHAYA World Tier B — Sculpt & 2K PBR Paint 4 Lost-Legacy-Style Hero Architecture Assets on Kaggle T4.

Generates (via DreamShaper XL v2 Turbo + Hunyuan3D-2 steps=40, octree=320 + native 2K PBR paint):
  1. temple_dome_tower.glb       — Multi-tiered carved Hoysala/Dravidian mossy sandstone shikhara tower
  2. mossy_headless_guardian.glb — Weathered ancient temple relic guardian statue with moss & garlands
  3. arched_stone_bridge.glb     — Carved twin-arch stone gorge bridge with mossy parapets
  4. layered_cliff_buttress.glb  — Stratified overhanging sandstone cliff wall with hanging moss

Outputs persistent /kaggle/working/chhaya_world_tier_b.zip!
"""
import gc
import glob
import os
import shutil
import subprocess
import sys
import time
import traceback
import types

os.environ["CUDA_VISIBLE_DEVICES"] = "0"
os.environ["USE_TF"] = "0"
os.environ["USE_FLAX"] = "0"
os.environ["USE_JAX"] = "0"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

WORKDIR = "/kaggle/working"
HY_DIR = f"{WORKDIR}/Hunyuan3D-2"
REF_DIR = f"{WORKDIR}/tier_b_refs"
DEC_DIR = f"{WORKDIR}/tier_b_dec"
OUT_DIR = f"{WORKDIR}/tier_b_glbs"
LOG = f"{WORKDIR}/tier_b.log"

for d in (REF_DIR, DEC_DIR, OUT_DIR):
    os.makedirs(d, exist_ok=True)


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def package():
    pkg = f"{WORKDIR}/tier_b_pkg"
    shutil.rmtree(pkg, ignore_errors=True)
    for sub in ("refs", "glbs", "dec_glbs"):
        os.makedirs(f"{pkg}/{sub}", exist_ok=True)
    for p in glob.glob(f"{REF_DIR}/*"):
        shutil.copy2(p, f"{pkg}/refs/{os.path.basename(p)}")
    for p in glob.glob(f"{OUT_DIR}/*.glb"):
        shutil.copy2(p, f"{pkg}/glbs/{os.path.basename(p)}")
    for p in glob.glob(f"{DEC_DIR}/*.glb"):
        shutil.copy2(p, f"{pkg}/dec_glbs/{os.path.basename(p)}")
    if os.path.exists(LOG):
        shutil.copy2(LOG, f"{pkg}/tier_b.log")
    zp = shutil.make_archive(f"{WORKDIR}/chhaya_world_tier_b", "zip", pkg)
    log(f"ZIP: {zp} ({os.path.getsize(zp)/1048576:.2f} MB)")


ASSETS = [
    ("temple_dome_tower", 56000,
     "Isolated 3D game asset on PURE SOLID #FFFFFF WHITE background, zero shadows, zero sky, zero ground plane, zero text. Ancient Indian Hoysala and Rajasthani carved sandstone temple shikhara dome tower, weathered golden-ochre stone covered in green moss patches in crevices, ornate stacked tiers with arched niches and lotus dome finial, Uncharted Lost Legacy UE5 photorealistic 3D prop, flat neutral studio lighting."),
    ("mossy_headless_guardian", 52000,
     "Isolated 3D game asset on PURE SOLID #FFFFFF WHITE background, zero shadows, zero sky, zero ground plane, zero text. Ancient weathered headless stone guardian warrior statue from an Indian jungle temple, missing head and one forearm, intricately carved beaded chest ornaments and stone dhoti drapery, heavy velvety green moss and cracks across shoulders and torso, Uncharted Lost Legacy UE5 photorealistic sculpture, flat neutral studio lighting."),
    ("arched_stone_bridge", 52000,
     "Isolated 3D game asset on PURE SOLID #FFFFFF WHITE background, zero shadows, zero sky, zero ground plane, zero text. Ancient carved Indian stone arched gorge bridge with twin rounded arches, ornate weathered balustrades, stepped stone deck with green moss growing in block seams, subtle hanging vines, Uncharted Lost Legacy UE5 photorealistic modular architecture asset, flat neutral studio lighting."),
    ("layered_cliff_buttress", 54000,
     "Isolated 3D game asset on PURE SOLID #FFFFFF WHITE background, zero shadows, zero sky, zero ground plane, zero text. Dramatic stratified overhanging sandstone cliff rock formation with horizontal sedimentary ledges, vertical cracks, lush green moss blankets on top shelves and clinging roots, Uncharted Lost Legacy UE5 photorealistic environment scan, flat neutral studio lighting."),
]


def main():
    log("=== START CHHAYA WORLD TIER B ===")
    if not os.path.exists(HY_DIR):
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/Tencent/Hunyuan3D-2.git", HY_DIR], check=True)
    subprocess.run([
        sys.executable, "-m", "pip", "install", "-q", "--upgrade-strategy", "only-if-needed",
        "numpy>=1.26,<2.2", "scipy>=1.11,<1.16",
        "diffusers>=0.30.0,<0.34.0", "transformers>=4.46.0,<4.52.0", "accelerate",
        "huggingface_hub>=0.25.0,<1.0",
        "einops", "omegaconf", "trimesh", "pymeshlab", "xatlas", "pygltflib",
        "opencv-python-headless<4.12", "scikit-image", "pillow<12.0",
        "rembg", "onnxruntime", "ninja", "pybind11", "pydantic>=2.0", "tqdm", "torchdiffeq",
    ], check=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "-e", HY_DIR])

    env = os.environ.copy()
    env["TORCH_CUDA_ARCH_LIST"] = "7.5"
    env["MAX_JOBS"] = "4"
    for sub in ("hy3dgen/texgen/custom_rasterizer", "hy3dgen/texgen/differentiable_renderer"):
        p = os.path.join(HY_DIR, sub)
        if os.path.exists(os.path.join(p, "setup.py")):
            subprocess.run([sys.executable, "setup.py", "install"], cwd=p, env=env, check=False)

    sys.path.insert(0, HY_DIR)
    fake_mod = types.ModuleType("transformers.masking_utils")
    fake_mod.create_causal_mask = lambda *a, **kw: None
    sys.modules.setdefault("transformers.masking_utils", fake_mod)

    mv_file = f"{HY_DIR}/hy3dgen/texgen/utils/multiview_utils.py"
    if os.path.exists(mv_file):
        src = open(mv_file).read()
        if "trust_remote_code" not in src and "custom_pipeline=" in src:
            open(mv_file, "w").write(src.replace("custom_pipeline=", "trust_remote_code=True, custom_pipeline="))

    import torch, trimesh, pymeshlab, huggingface_hub
    from PIL import Image
    import diffusers
    for cls_name in ("DiffusionPipeline", "StableDiffusionPipeline", "StableDiffusionImg2ImgPipeline", "AutoPipelineForImage2Image"):
        cls = getattr(diffusers, cls_name, None)
        if cls and hasattr(cls, "from_pretrained"):
            orig = cls.from_pretrained.__func__
            def make_wrap(f):
                @classmethod
                def wrap(c, *a, **kw):
                    kw.setdefault("trust_remote_code", True)
                    return f(c, *a, **kw)
                return wrap
            cls.from_pretrained = make_wrap(orig)

    # Stage 1: Generate 4 isolated refs (skip SDXL load completely if all refs already exist!)
    need_refs = [a for a in ASSETS if not os.path.exists(f"{REF_DIR}/{a[0]}.png")]
    if need_refs:
        from diffusers.pipelines.stable_diffusion_xl.pipeline_stable_diffusion_xl import StableDiffusionXLPipeline
        pipe = StableDiffusionXLPipeline.from_pretrained(
            "Lykon/dreamshaper-xl-v2-turbo", torch_dtype=torch.float16, variant="fp16"
        ).to("cuda:0")
        for slug, _, prompt in need_refs:
            rp = f"{REF_DIR}/{slug}.png"
            img = pipe(
                prompt=prompt,
                negative_prompt="cropped, shadows, floor, sky, clouds, forest background, blurry, cartoon, text, watermark, frame",
                width=1024, height=1024, num_inference_steps=12, guidance_scale=2.0,
                generator=torch.Generator("cuda:0").manual_seed(42),
            ).images[0]
            img.save(rp)
            log(f"REF OK: {slug}")
        del pipe; gc.collect(); torch.cuda.empty_cache()
    else:
        log("SKIP Stage 1: all 4 refs already cached!")

    # Stage 2a: Pre-remove backgrounds on all 4 refs and free rembg/ONNX RAM before loading 6.5 GB DiT!
    from hy3dgen.rembg import BackgroundRemover
    rgba_dir = f"{WORKDIR}/tier_b_rgba"
    os.makedirs(rgba_dir, exist_ok=True)
    need_rgba = [slug for slug, _, _ in ASSETS if not os.path.exists(f"{rgba_dir}/{slug}.png")]
    if need_rgba:
        rembg = BackgroundRemover()
        for slug in need_rgba:
            rp = f"{REF_DIR}/{slug}.png"
            if os.path.exists(rp):
                rembg(Image.open(rp).convert("RGBA")).save(f"{rgba_dir}/{slug}.png")
                log(f"RGBA OK: {slug}")
        del rembg; gc.collect(); torch.cuda.empty_cache()

    # Stage 2b: Sculpt + Decimate (.obj -> .glb) w/ low-RAM settings safe for 12.7 GB Colab free tier!
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover
    need_sculpt = [a for a in ASSETS if not os.path.exists(f"{DEC_DIR}/{a[0]}_dec.glb")]
    if need_sculpt:
        shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
            "tencent/Hunyuan3D-2", subfolder="hunyuan3d-dit-v2-0", variant="fp16", device="cuda:0"
        )
        for slug, tris, _ in need_sculpt:
            dec_p = f"{DEC_DIR}/{slug}_dec.glb"
            try:
                img = Image.open(f"{rgba_dir}/{slug}.png").convert("RGBA")
                mesh = shape_pipe(
                    image=img, num_inference_steps=32, octree_resolution=256, num_chunks=8000,
                    generator=torch.manual_seed(42), output_type="trimesh"
                )[0]
                mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
                raw_p = f"{WORKDIR}/{slug}_raw.glb"
                mesh.export(raw_p)
                tmp_obj = dec_p.replace(".glb", ".obj")
                ms = pymeshlab.MeshSet()
                ms.load_new_mesh(raw_p)
                if ms.current_mesh().face_number() > tris:
                    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=tris, preservenormal=True, preserveboundary=True)
                ms.save_current_mesh(tmp_obj)
                trimesh.load(tmp_obj, force="mesh").export(dec_p)
                os.remove(raw_p); os.remove(tmp_obj)
                log(f"SCULPT OK: {slug} ({os.path.getsize(dec_p)/1048576:.2f} MB)")
                gc.collect(); torch.cuda.empty_cache()
            except Exception as e:
                log(f"SCULPT FAIL {slug}: {e}\n{traceback.format_exc()[-400:]}")
        del shape_pipe; gc.collect(); torch.cuda.empty_cache()
        package()

    # Stage 3: Native 2K PBR Paint
    model_path = huggingface_hub.snapshot_download(
        "tencent/Hunyuan3D-2",
        allow_patterns=["hunyuan3d-delight-v2-0/*", "hunyuan3d-paint-v2-0-turbo/*"],
    )
    from hy3dgen.texgen.pipelines import Hunyuan3DPaintPipeline, Hunyuan3DTexGenConfig
    cfg = Hunyuan3DTexGenConfig(
        os.path.join(model_path, "hunyuan3d-delight-v2-0"),
        os.path.join(model_path, "hunyuan3d-paint-v2-0-turbo"),
        "hunyuan3d-paint-v2-0-turbo",
    )
    paint_pipe = Hunyuan3DPaintPipeline(cfg)
    for slug, _, _ in ASSETS:
        dec_p = f"{DEC_DIR}/{slug}_dec.glb"
        out_p = f"{OUT_DIR}/{slug}.glb"
        if not os.path.exists(dec_p) or os.path.exists(out_p):
            continue
        try:
            mesh = trimesh.load(dec_p, force="mesh")
            img = Image.open(f"{rgba_dir}/{slug}.png").convert("RGBA")
            tex = paint_pipe(mesh, image=img)
            tex.export(out_p)
            log(f"PAINT OK: {slug} ({os.path.getsize(out_p)/1048576:.2f} MB)")
            package()
            torch.cuda.empty_cache()
        except Exception as e:
            log(f"PAINT FAIL {slug}: {e}\n{traceback.format_exc()[-400:]}")
    log("=== TIER B COMPLETE ===")


if __name__ == "__main__":
    main()
