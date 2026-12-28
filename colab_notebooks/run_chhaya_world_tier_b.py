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

WORKDIR = os.environ.get("CHHAYA_WORKDIR", "/kaggle/working")
HY_DIR = f"{WORKDIR}/Hunyuan3D-2"
REF_DIR = f"{WORKDIR}/tier_b_refs"
DEC_DIR = f"{WORKDIR}/tier_b_dec"
DEL_DIR = f"{WORKDIR}/tier_b_delight"
OUT_DIR = f"{WORKDIR}/tier_b_glbs"
LOG = f"{WORKDIR}/tier_b.log"

for d in (REF_DIR, DEC_DIR, DEL_DIR, OUT_DIR):
    os.makedirs(d, exist_ok=True)


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def package():
    pkg = f"{WORKDIR}/tier_b_pkg"
    shutil.rmtree(pkg, ignore_errors=True)
    for sub in ("refs", "delight", "glbs", "dec_glbs"):
        os.makedirs(f"{pkg}/{sub}", exist_ok=True)
    for p in glob.glob(f"{REF_DIR}/*"):
        shutil.copy2(p, f"{pkg}/refs/{os.path.basename(p)}")
    for p in glob.glob(f"{DEL_DIR}/*"):
        shutil.copy2(p, f"{pkg}/delight/{os.path.basename(p)}")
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

    def _run_sub(label: str, code: str) -> int:
        sp = f"{WORKDIR}/{label}.py"
        with open(sp, "w") as f:
            f.write(code)
        env = os.environ.copy()
        env.update({"CUDA_VISIBLE_DEVICES": "0", "USE_TF": "0", "USE_FLAX": "0", "USE_JAX": "0", "TOKENIZERS_PARALLELISM": "false", "PYTHONUNBUFFERED": "1"})
        log(f"START {label}")
        p = subprocess.Popen([sys.executable, "-u", sp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
        for line in p.stdout:
            log(line.rstrip())
        rc = p.wait()
        log(f"END {label} rc={rc}")
        return rc

    # Keep parent process pure stdlib (~30 MB RAM) — run every heavy stage in an isolated subprocess
    # so PyTorch/ONNX/glibc arenas NEVER accumulate across stages on 12.7 GB Colab free tier!
    slugs = [s for s, _, _ in ASSETS]
    rgba_dir = f"{WORKDIR}/tier_b_rgba"
    os.makedirs(rgba_dir, exist_ok=True)

    # Stage 1: Generate 4 isolated refs (isolated subprocess)
    need_refs = [a for a in ASSETS if not os.path.exists(f"{REF_DIR}/{a[0]}.png")]
    if need_refs:
        stage1_code = f"""
import os, torch
from diffusers.pipelines.stable_diffusion_xl.pipeline_stable_diffusion_xl import StableDiffusionXLPipeline
pipe = StableDiffusionXLPipeline.from_pretrained(
    'Lykon/dreamshaper-xl-v2-turbo', torch_dtype=torch.float16, variant='fp16', low_cpu_mem_usage=True
).to('cuda:0')
for slug, _, prompt in {need_refs!r}:
    rp = f'{REF_DIR}/{{slug}}.png'
    img = pipe(
        prompt=prompt,
        negative_prompt='cropped, shadows, floor, sky, clouds, forest background, blurry, cartoon, text, watermark, frame',
        width=1024, height=1024, num_inference_steps=12, guidance_scale=2.0,
        generator=torch.Generator('cuda:0').manual_seed(42),
    ).images[0]
    img.save(rp)
    print('REF OK:', slug, flush=True)
"""
        _run_sub("stage1_refs", stage1_code)
    else:
        log("SKIP Stage 1: all 4 refs already cached!")

    # Stage 2a: Background removal (isolated subprocess so ONNX Runtime arenas are 100% freed!)
    need_rgba = [s for s in slugs if not os.path.exists(f"{rgba_dir}/{s}.png")]
    if need_rgba:
        stage2a_code = f"""
import os, sys, types
from PIL import Image
sys.path.insert(0, {HY_DIR!r})
fake = types.ModuleType('transformers.masking_utils')
fake.create_causal_mask = lambda *a, **k: None
sys.modules.setdefault('transformers.masking_utils', fake)
from hy3dgen.rembg import BackgroundRemover
rembg = BackgroundRemover()
for slug in {need_rgba!r}:
    rp = f'{REF_DIR}/{{slug}}.png'
    if os.path.exists(rp):
        rembg(Image.open(rp).convert('RGBA')).save(f'{rgba_dir}/{{slug}}.png')
        print('RGBA OK:', slug, flush=True)
"""
        _run_sub("stage2a_rembg", stage2a_code)
    else:
        log("SKIP Stage 2a: all 4 RGBA refs already cached!")

    # Stage 2b: Sculpt + Decimate (isolated subprocess with fresh 11+ GB free RAM!)
    need_sculpt = [a for a in ASSETS if not os.path.exists(f"{DEC_DIR}/{a[0]}_dec.glb")]
    if need_sculpt:
        stage2b_code = f"""
import gc, os, sys, traceback, types, torch, trimesh, pymeshlab
from PIL import Image
sys.path.insert(0, {HY_DIR!r})
fake = types.ModuleType('transformers.masking_utils')
fake.create_causal_mask = lambda *a, **k: None
sys.modules.setdefault('transformers.masking_utils', fake)
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover
shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
    'tencent/Hunyuan3D-2', subfolder='hunyuan3d-dit-v2-0', variant='fp16', device='cuda:0'
)
for slug, tris, _ in {need_sculpt!r}:
    dec_p = f'{DEC_DIR}/{{slug}}_dec.glb'
    try:
        img = Image.open(f'{rgba_dir}/{{slug}}.png').convert('RGBA')
        mesh = shape_pipe(
            image=img, num_inference_steps=32, octree_resolution=256, num_chunks=8000,
            generator=torch.manual_seed(42), output_type='trimesh'
        )[0]
        mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
        raw_p = f'{WORKDIR}/{{slug}}_raw.glb'
        mesh.export(raw_p)
        tmp_obj = dec_p.replace('.glb', '.obj')
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(raw_p)
        if ms.current_mesh().face_number() > tris:
            ms.meshing_decimation_quadric_edge_collapse(targetfacenum=tris, preservenormal=True, preserveboundary=True)
        ms.save_current_mesh(tmp_obj)
        trimesh.load(tmp_obj, force='mesh').export(dec_p)
        os.remove(raw_p); os.remove(tmp_obj)
        print(f'SCULPT OK: {{slug}} ({{os.path.getsize(dec_p)/1048576:.2f}} MB)', flush=True)
        gc.collect(); torch.cuda.empty_cache()
    except Exception as e:
        print(f'SCULPT FAIL {{slug}}: {{e}}', flush=True)
        traceback.print_exc()
"""
        _run_sub("stage2b_sculpt", stage2b_code)
        package()
    else:
        log("SKIP Stage 2b: all 4 sculpts already cached!")

    # Stage 3: Native 2K PBR Paint — split into isolated subprocesses (Pass 3a delight + Pass 3b paint)
    # and patch hunyuanpaint/unet/modules.py to mmap the 3.5GB fp16 safetensors instead of 7GB fp32 .bin!
    import huggingface_hub
    model_path = huggingface_hub.snapshot_download(
        "tencent/Hunyuan3D-2",
        allow_patterns=["hunyuan3d-delight-v2-0/*", "hunyuan3d-paint-v2-0-turbo/*"],
    )

    if any(not os.path.exists(f"{DEL_DIR}/{s}.png") for s in slugs):
        pass3a = f"""
import gc, os, sys, types, numpy as np, torch
from PIL import Image
sys.path.insert(0, {HY_DIR!r})
fake = types.ModuleType('transformers.masking_utils')
fake.create_causal_mask = lambda *a, **k: None
sys.modules.setdefault('transformers.masking_utils', fake)
from hy3dgen.texgen.pipelines import Hunyuan3DTexGenConfig
from hy3dgen.texgen.utils.dehighlight_utils import Light_Shadow_Remover

def recenter_rgba(image, border_ratio=0.2):
    if image.mode != 'RGBA':
        return image.convert('RGB')
    alpha = np.array(image)[:, :, 3]
    nz = np.argwhere(alpha > 0)
    if nz.size == 0:
        return image
    r0, c0 = nz.min(axis=0); r1, c1 = nz.max(axis=0)
    crop = image.crop((c0, r0, c1 + 1, r1 + 1))
    w, h = crop.size
    bw, bh = int(w * border_ratio), int(h * border_ratio)
    sq = max(w + 2 * bw, h + 2 * bh)
    out = Image.new('RGBA', (sq, sq), (255, 255, 255, 0))
    out.paste(crop, ((sq - (w + 2 * bw)) // 2 + bw, (sq - (h + 2 * bh)) // 2 + bh))
    return out

cfg = Hunyuan3DTexGenConfig(
    os.path.join({model_path!r}, 'hunyuan3d-delight-v2-0'),
    os.path.join({model_path!r}, 'hunyuan3d-paint-v2-0-turbo'),
    'hunyuan3d-paint-v2-0-turbo',
)
delight = Light_Shadow_Remover(cfg)
for s in {slugs!r}:
    out = f'{DEL_DIR}/{{s}}.png'
    if os.path.exists(out):
        continue
    src = f'{rgba_dir}/{{s}}.png'
    if not os.path.exists(src):
        continue
    res = delight(recenter_rgba(Image.open(src).convert('RGBA')))
    res.save(out)
    print('DELIGHT OK:', s, flush=True)
    gc.collect(); torch.cuda.empty_cache()
"""
        _run_sub("pass3a_delight", pass3a)

    if any(not os.path.exists(f"{OUT_DIR}/{s}.glb") for s in slugs):
        # Patch modules.py to load safetensors (3.5 GB fp16) instead of 7 GB fp32 .bin!
        mod_candidates = [
            f"{HY_DIR}/hy3dgen/texgen/hunyuanpaint/unet/modules.py",
            os.path.join(model_path, "hunyuan3d-paint-v2-0-turbo", "unet", "modules.py"),
            os.path.expanduser("~/.cache/huggingface/modules/diffusers_modules/local/modules.py"),
        ]
        patch_snip = (
            "st_p = os.path.join(os.path.dirname(unet_ckpt_path), 'diffusion_pytorch_model.safetensors')\n"
            "        if os.path.exists(st_p):\n"
            "            from safetensors.torch import load_file as _st_load\n"
            "            unet_ckpt = _st_load(st_p, device='cpu')\n"
            "        else:\n"
            "            unet_ckpt = torch.load(unet_ckpt_path, map_location='cpu', weights_only=True)"
        )
        for mp_file in mod_candidates:
            if os.path.exists(mp_file):
                src = open(mp_file).read()
                if "safetensors.torch" not in src and "unet_ckpt = torch.load(unet_ckpt_path" in src:
                    src = src.replace(
                        "unet_ckpt = torch.load(unet_ckpt_path, map_location='cpu', weights_only=True)",
                        patch_snip,
                    )
                if "unet.load_state_dict(unet_ckpt, strict=True)" in src:
                    src = src.replace(
                        "unet.load_state_dict(unet_ckpt, strict=True)",
                        "unet.load_state_dict(unet_ckpt, strict=False)",
                    )
                open(mp_file, "w").write(src)
                log(f"PATCHED safetensors (strict=False) loader in: {mp_file}")

        pass3b = f"""
import gc, os, sys, traceback, types, torch, trimesh
from PIL import Image
sys.path.insert(0, {HY_DIR!r})
fake = types.ModuleType('transformers.masking_utils')
fake.create_causal_mask = lambda *a, **k: None
sys.modules.setdefault('transformers.masking_utils', fake)
import diffusers
orig_fp = diffusers.DiffusionPipeline.from_pretrained.__func__
@classmethod
def low_mem_fp(cls, *a, **kw):
    kw['low_cpu_mem_usage'] = True
    kw.setdefault('torch_dtype', torch.float16)
    return orig_fp(cls, *a, **kw)
diffusers.DiffusionPipeline.from_pretrained = low_mem_fp

from hy3dgen.texgen.pipelines import Hunyuan3DPaintPipeline, Hunyuan3DTexGenConfig
from hy3dgen.texgen.utils.multiview_utils import Multiview_Diffusion_Net
import hy3dgen.texgen.utils.multiview_utils as _mvu

def light_load(self):
    torch.cuda.empty_cache()
    self.models['delight_model'] = lambda img: img
    self.models['multiview_model'] = Multiview_Diffusion_Net(self.config)
Hunyuan3DPaintPipeline.load_models = light_load

def low_ram_mv_init(self, config):
    from diffusers import DiffusionPipeline, EulerAncestralDiscreteScheduler, LCMScheduler
    self.device = config.device
    self.view_size = 512
    cp = os.path.join(os.path.dirname(os.path.abspath(_mvu.__file__)), '..', 'hunyuanpaint')
    # Ensure cached diffusers module also uses safetensors mmap before loading!
    hf_mod = os.path.expanduser('~/.cache/huggingface/modules/diffusers_modules/local/modules.py')
    if os.path.exists(hf_mod):
        s = open(hf_mod).read()
        if 'safetensors.torch' not in s and 'unet_ckpt = torch.load(unet_ckpt_path' in s:
            open(hf_mod, 'w').write(s.replace(
                "unet_ckpt = torch.load(unet_ckpt_path, map_location='cpu', weights_only=True)",
                "st_p = os.path.join(os.path.dirname(unet_ckpt_path), 'diffusion_pytorch_model.safetensors'); unet_ckpt = __import__('safetensors.torch', fromlist=['load_file']).load_file(st_p, device='cpu') if os.path.exists(st_p) else torch.load(unet_ckpt_path, map_location='cpu', weights_only=True)",
            ))
    pipeline = DiffusionPipeline.from_pretrained(
        config.multiview_ckpt_path, trust_remote_code=True, custom_pipeline=cp,
        torch_dtype=torch.float16, low_cpu_mem_usage=True,
    )
    if config.pipe_name in ['hunyuanpaint']:
        pipeline.scheduler = EulerAncestralDiscreteScheduler.from_config(pipeline.scheduler.config, timestep_spacing='trailing')
    elif config.pipe_name in ['hunyuanpaint-turbo']:
        pipeline.scheduler = LCMScheduler.from_config(pipeline.scheduler.config, timestep_spacing='trailing')
        pipeline.set_turbo(True)
    pipeline.set_progress_bar_config(disable=True)
    for attr in ('unet', 'vae', 'text_encoder', 'image_encoder'):
        mod = getattr(pipeline, attr, None)
        if mod is not None and hasattr(mod, 'to'):
            setattr(pipeline, attr, mod.to(self.device))
            gc.collect()
    self.pipeline = pipeline
Multiview_Diffusion_Net.__init__ = low_ram_mv_init

cfg = Hunyuan3DTexGenConfig(
    os.path.join({model_path!r}, 'hunyuan3d-delight-v2-0'),
    os.path.join({model_path!r}, 'hunyuan3d-paint-v2-0-turbo'),
    'hunyuan3d-paint-v2-0-turbo',
)
pp = Hunyuan3DPaintPipeline(cfg)
for s in {slugs!r}:
    dec_p = f'{DEC_DIR}/{{s}}_dec.glb'
    del_p = f'{DEL_DIR}/{{s}}.png'
    out_p = f'{OUT_DIR}/{{s}}.glb'
    if not os.path.exists(dec_p) or not os.path.exists(del_p) or os.path.exists(out_p):
        continue
    try:
        mesh = trimesh.load(dec_p, force='mesh')
        img = Image.open(del_p).convert('RGB')
        tex = pp(mesh, image=img)
        tex.export(out_p)
        print('PAINT OK:', s, round(os.path.getsize(out_p)/1048576, 2), 'MB', flush=True)
        gc.collect(); torch.cuda.empty_cache()
    except Exception as e:
        print('PAINT FAIL:', s, e, flush=True)
        traceback.print_exc()
"""
        _run_sub("pass3b_paint", pass3b)
        package()
    log("=== TIER B COMPLETE ===")


if __name__ == "__main__":
    main()
