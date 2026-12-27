#!/usr/bin/env python3
"""CHHAYA — Single-Pass Bulletproof Kaggle T4 Runner (Save & Run All safe).

Runs:
  0. Clone/pull repos + install deps + compile Hunyuan3D-2 CUDA extensions
  1. Generate any missing Style B A-pose refs (DreamShaper XL v2 Turbo fallback)
  2. Sculpt all 8 characters (steps=40, octree=320) + PyMeshLab decimate (.obj -> .glb) + backup zip
  3. Native 2K PBR paint all 8 meshes (local snapshot + trust_remote_code patch) + rolling zip
  4. Pure-Python 22-bone auto-rig + skin weights + 10 sparse morphs + 9 anims into rigged_glbs/
  5. Final bundle: /kaggle/working/chhaya_kaggle_output.zip

Everything lives in /kaggle/working so Kaggle 'Save & Run All (Commit)' persists all outputs!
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
REPO_DIR = f"{WORKDIR}/Chhaya-game-project"
HY_DIR = f"{WORKDIR}/Hunyuan3D-2"
DEC_DIR = f"{WORKDIR}/chhaya_dec_glbs"
OUT_DIR = f"{WORKDIR}/chhaya_new_glbs"
RIG_DIR = f"{WORKDIR}/chhaya_rigged_glbs"
PKG_DIR = f"{WORKDIR}/chhaya_kaggle_pkg"
LOG = f"{WORKDIR}/chhaya_all_v2.log"

for d in (DEC_DIR, OUT_DIR, RIG_DIR):
    os.makedirs(d, exist_ok=True)


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def sh(cmd, env=None, check=False):
    log(f"$ {' '.join(cmd)}")
    r = subprocess.run(cmd, env=env, text=True, capture_output=True)
    if r.returncode != 0:
        log(f"  WARN rc={r.returncode}: {(r.stderr or r.stdout)[-600:]}")
        if check:
            raise RuntimeError(f"Command failed: {cmd}")
    return r


def package_zip():
    shutil.rmtree(PKG_DIR, ignore_errors=True)
    for sub in ("refs", "dec_glbs", "glbs", "rigged_glbs"):
        os.makedirs(f"{PKG_DIR}/{sub}", exist_ok=True)
    for p in glob.glob(f"{OUT_DIR}/*.glb"):
        shutil.copy2(p, f"{PKG_DIR}/glbs/{os.path.basename(p)}")
    for p in glob.glob(f"{DEC_DIR}/*.glb"):
        shutil.copy2(p, f"{PKG_DIR}/dec_glbs/{os.path.basename(p)}")
    for p in glob.glob(f"{RIG_DIR}/*.glb"):
        shutil.copy2(p, f"{PKG_DIR}/rigged_glbs/{os.path.basename(p)}")
    for pat in [
        f"{REPO_DIR}/assets/refs/npcs/mother_npc_apose.*",
        f"{REPO_DIR}/assets/refs/npcs/gatekeeper_npc_apose.*",
        f"{REPO_DIR}/assets/refs/guardians/jalmandal_guardian_apose.*",
        f"{REPO_DIR}/assets/refs/guardians/vayushikhar_guardian_apose.*",
    ]:
        for p in glob.glob(pat):
            shutil.copy2(p, f"{PKG_DIR}/refs/{os.path.basename(p)}")
    if os.path.exists(LOG):
        shutil.copy2(LOG, f"{PKG_DIR}/chhaya_all_v2.log")
    zp = shutil.make_archive(f"{WORKDIR}/chhaya_kaggle_output", "zip", PKG_DIR)
    mb = os.path.getsize(zp) / 1048576
    counts = {s: len(os.listdir(f"{PKG_DIR}/{s}")) for s in ("refs", "dec_glbs", "glbs", "rigged_glbs")}
    log(f"ZIP UPDATED: {zp} ({mb:.2f} MB) | {counts}")


# ---------- STAGE 0: Setup & CUDA Extensions ----------
log("=== START CHHAYA ALL V2 (PERSISTENT KAGGLE COMMIT RUN) ===")
import torch

log(f"CUDA={torch.cuda.is_available()} Torch={torch.__version__} GPUs={torch.cuda.device_count()}")
for i in range(torch.cuda.device_count()):
    log(f"  GPU {i}: {torch.cuda.get_device_name(i)}")

os.chdir(WORKDIR)
if not os.path.exists(REPO_DIR):
    sh(["git", "clone", "--depth", "1", "https://github.com/shivamgupt-2010/Chhaya-game-project.git", REPO_DIR], check=True)
else:
    sh(["git", "-C", REPO_DIR, "pull", "--ff-only"])

if not os.path.exists(HY_DIR):
    sh(["git", "clone", "--depth", "1", "https://github.com/Tencent/Hunyuan3D-2.git", HY_DIR], check=True)

# Check if deps already installed
try:
    import pymeshlab, trimesh, rembg as _r, custom_rasterizer  # noqa: F401
    log("Deps + custom_rasterizer already installed.")
except Exception:
    log("Installing Python deps without touching Kaggle PyTorch...")
    sh([
        sys.executable, "-m", "pip", "install", "-q", "--upgrade-strategy", "only-if-needed",
        "diffusers>=0.30.0", "transformers>=4.46.0,<4.52.0", "accelerate",
        "einops", "omegaconf", "trimesh", "pymeshlab", "xatlas", "pygltflib",
        "opencv-python-headless", "scipy", "scikit-image", "pillow",
        "rembg", "onnxruntime", "ninja", "huggingface_hub", "pydantic>=2.0",
        "tqdm", "torchdiffeq",
    ], check=True)
    sh([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "-e", HY_DIR])

    env = os.environ.copy()
    env["TORCH_CUDA_ARCH_LIST"] = "7.5"
    env["MAX_JOBS"] = "4"
    for sub in ["hy3dgen/texgen/custom_rasterizer", "hy3dgen/texgen/differentiable_renderer"]:
        p = os.path.join(HY_DIR, sub)
        if os.path.isdir(p) and os.path.exists(os.path.join(p, "setup.py")):
            log(f"Compiling {sub} ...")
            r = subprocess.run([sys.executable, "setup.py", "install"], cwd=p, env=env, text=True, capture_output=True)
            if r.returncode != 0:
                log(f"  setup.py warn rc={r.returncode}, retrying pip install --no-build-isolation...")
                r2 = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-build-isolation", "."], cwd=p, env=env, text=True, capture_output=True)
                log(f"  fallback rc={r2.returncode} {r2.stderr[-400:] if r2.returncode else 'OK'}")
            else:
                log(f"  OK: {sub}")

sys.path.insert(0, HY_DIR)
try:
    import custom_rasterizer  # noqa: F401
    log("custom_rasterizer: OK")
except Exception as e:
    log(f"custom_rasterizer MISSING: {e}")

# Compatibility patches for diffusers / transformers / Hunyuan3D-2 paint
fake_mod = types.ModuleType("transformers.masking_utils")
fake_mod.create_causal_mask = lambda *a, **kw: None
sys.modules.setdefault("transformers.masking_utils", fake_mod)

try:
    import diffusers
    for cls_name in ["DiffusionPipeline", "StableDiffusionPipeline", "StableDiffusionImg2ImgPipeline", "AutoPipelineForImage2Image"]:
        cls = getattr(diffusers, cls_name, None)
        if cls and hasattr(cls, "from_pretrained"):
            orig = cls.from_pretrained.__func__

            def make_wrapper(f):
                @classmethod
                def wrap(c, *a, **kw):
                    kw.setdefault("trust_remote_code", True)
                    return f(c, *a, **kw)
                return wrap

            cls.from_pretrained = make_wrapper(orig)
    log("Patched diffusers trust_remote_code=True")
except Exception as e:
    log(f"diffusers patch warn: {e}")

mv_file = f"{HY_DIR}/hy3dgen/texgen/utils/multiview_utils.py"
if os.path.exists(mv_file):
    src = open(mv_file).read()
    if "trust_remote_code" not in src and "custom_pipeline=" in src:
        src2 = src.replace("custom_pipeline=", "trust_remote_code=True, custom_pipeline=")
        open(mv_file, "w").write(src2)
        log("Patched multiview_utils.py with trust_remote_code=True")

import trimesh
import pymeshlab
import huggingface_hub
from PIL import Image

# ---------- STAGE 1: Generate any missing Style B A-pose refs ----------
GEN_REFS = [
    ("npcs", "mother_npc",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero text. DEVAN MOTHER: dignified warm late-50s Indian woman, UE5 realistic 3D game character, subtle vermilion bindi, graying black hair in neat low bun, traditional deep maroon-crimson cotton saree with muted antique gold zari border draped tightly and cleanly around body and legs, modest matching blouse, barefoot, arms straight angled 35 degrees away, spread fingers, flat neutral overcast studio lighting."),
    ("npcs", "gatekeeper_npc",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero text. OLD SHRINE GATEKEEPER: weathered late-60s Indian caretaker elder, UE5 realistic 3D game character, silver mustache and trimmed beard, earnest dark eyes, faded ochre-saffron cotton kurta and compact shoulder shawl, muted ivory dhoti hugging legs cleanly, ornate antique brass key ring tucked neatly at waist belt, leather sandals, arms straight angled 35 degrees away, spread fingers, flat neutral overcast studio lighting."),
    ("guardians", "jalmandal_guardian",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero weapons, zero text. JALMANDAL GUARDIAN: towering ancient Indian mythological Water Kingdom temple sentinel colossus, UE5 Mahavatar Narsimha realistic 3D CGI. Carved wet sea-jade and dark indigo stone body fused with oxidized verdigris temple-bronze lotus armor plates, subtle glowing turquoise rune lines inlaid on chest and forearms, ornate aquatic temple mukut crown, calm glowing cyan eyes, compact deep-teal armored battle dhoti, stone greaves, arms straight angled 35 degrees away, spread fingers, flat neutral overcast lighting."),
    ("guardians", "vayushikhar_guardian",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero weapons, zero text. VAYUSHIKHAR GUARDIAN: tall regal ancient Indian Himalayan Air Kingdom wind sentinel, UE5 Mahavatar Narsimha realistic 3D CGI. Pale alabaster moonstone marble body with brushed antique bronze feathered cloud-scroll pauldrons, serene stoic sculpted face, ornate silver-bronze wind-crest mukut crown, subtle pale ice-blue glowing seams on forearms, compact ivory and slate-blue pleated armored dhoti, shin guards, arms straight angled 35 degrees away, spread fingers, flat neutral overcast lighting."),
]
need_refs = [r for r in GEN_REFS if not glob.glob(f"{REPO_DIR}/assets/refs/{r[0]}/{r[1]}_apose.*")]
if need_refs:
    try:
        from diffusers.pipelines.stable_diffusion_xl.pipeline_stable_diffusion_xl import StableDiffusionXLPipeline
        log(f"Stage 1: Generating {len(need_refs)} missing refs: {[r[1] for r in need_refs]}")
        pipe = StableDiffusionXLPipeline.from_pretrained(
            "Lykon/dreamshaper-xl-v2-turbo", torch_dtype=torch.float16, variant="fp16"
        ).to("cuda:0")
        for grp, slug, prompt in need_refs:
            out_p = f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.png"
            os.makedirs(os.path.dirname(out_p), exist_ok=True)
            img = pipe(
                prompt=prompt,
                negative_prompt="cropped, cut off feet, cut off head, side view, back view, shadows, floor, props, weapons, blurry, chibi, cartoon, western orc, multiple characters, text, watermark, frame, border",
                width=896, height=1152, num_inference_steps=10, guidance_scale=2.0,
                generator=torch.Generator("cuda:0").manual_seed(42),
            ).images[0]
            img.save(out_p)
            log(f"  REF SAVED: {slug} {img.size}")
        del pipe
        gc.collect()
        torch.cuda.empty_cache()
    except Exception as e:
        log(f"STAGE 1 WARN: {e}\n{traceback.format_exc()[-500:]}")
else:
    log("Stage 1: All refs already present!")


# ---------- STAGE 2: Sculpt + Decimate (.obj -> .glb) ----------
def decimate_mesh(raw_glb: str, dec_glb: str, target_tris: int):
    tmp_obj = dec_glb.replace(".glb", ".obj")
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(raw_glb)
    cur_f = ms.current_mesh().face_number()
    if cur_f > target_tris:
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=target_tris, preservenormal=True, preserveboundary=True
        )
    ms.save_current_mesh(tmp_obj)
    m = trimesh.load(tmp_obj, force="mesh")
    m.export(dec_glb)
    if os.path.exists(tmp_obj):
        os.remove(tmp_obj)
    return cur_f, len(m.faces)


JOBS = [
    ("guardians", "jalmandal_guardian", 52000, "guardian"),
    ("npcs", "mother_npc", 48000, "hero"),
    ("npcs", "gatekeeper_npc", 48000, "hero"),
    ("guardians", "vayushikhar_guardian", 52000, "guardian"),
    ("npcs", "archivist_npc", 48000, "hero"),
    ("heroes", "arin", 48000, "hero"),
    ("heroes", "maya", 48000, "hero"),
    ("heroes", "devan", 48000, "hero"),
]

from hy3dgen.rembg import BackgroundRemover
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover

rembg = BackgroundRemover()
need_sculpt = []
for grp, slug, tris, role in JOBS:
    dec_p = f"{DEC_DIR}/{slug}_dec.glb"
    refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
    if not refs:
        log(f"  SKIP (missing ref): {slug}")
        continue
    if os.path.exists(dec_p) and os.path.getsize(dec_p) > 50000:
        log(f"  HAVE dec: {slug}")
        continue
    need_sculpt.append((grp, slug, tris, refs[0], dec_p))

if need_sculpt:
    log(f"Stage 2: Loading Shape Pipeline for {len(need_sculpt)} sculpts: {[x[1] for x in need_sculpt]}")
    shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
        "tencent/Hunyuan3D-2", subfolder="hunyuan3d-dit-v2-0", variant="fp16", device="cuda:0"
    )
    for grp, slug, tris, ref_p, dec_p in need_sculpt:
        raw_p = f"{WORKDIR}/{slug}_raw.glb"
        try:
            t0 = time.time()
            log(f"  Sculpting {slug} (steps=40, octree=320)...")
            img = rembg(Image.open(ref_p).convert("RGBA"))
            mesh = shape_pipe(
                image=img, num_inference_steps=40, octree_resolution=320, num_chunks=16000,
                generator=torch.manual_seed(42), output_type="trimesh"
            )[0]
            mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
            mesh.export(raw_p)
            cf, nf = decimate_mesh(raw_p, dec_p, tris)
            if os.path.exists(raw_p):
                os.remove(raw_p)
            log(f"  SCULPT+DEC OK: {slug} ({cf} -> {nf} tris, {os.path.getsize(dec_p)/1048576:.2f} MB in {time.time()-t0:.1f}s)")
            torch.cuda.empty_cache()
            gc.collect()
        except Exception as e:
            log(f"  SCULPT FAIL {slug}: {e}\n{traceback.format_exc()[-500:]}")
    del shape_pipe
    gc.collect()
    torch.cuda.empty_cache()
else:
    log("Stage 2: All decimated sculpts already exist!")

# Backup zip immediately after sculpting!
package_zip()

# ---------- STAGE 3: Native 2K PBR Paint ----------
log("Stage 3: Downloading/locating Hunyuan3D-2 paint & delight snapshots...")
snap_base = "/root/.cache/huggingface/hub/models--tencent--Hunyuan3D-2/snapshots"
snaps = sorted(glob.glob(f"{snap_base}/*"))
need_dl = True
if snaps:
    cand = snaps[-1]
    if os.path.exists(os.path.join(cand, "hunyuan3d-delight-v2-0")) and os.path.exists(os.path.join(cand, "hunyuan3d-paint-v2-0-turbo")):
        model_path = cand
        need_dl = False
if need_dl:
    model_path = huggingface_hub.snapshot_download(
        "tencent/Hunyuan3D-2",
        allow_patterns=["hunyuan3d-delight-v2-0/*", "hunyuan3d-paint-v2-0-turbo/*"],
    )

delight_p = os.path.join(model_path, "hunyuan3d-delight-v2-0")
mv_p = os.path.join(model_path, "hunyuan3d-paint-v2-0-turbo")
log(f"model_path={model_path} delight={os.path.exists(delight_p)} mv={os.path.exists(mv_p)}")

from hy3dgen.texgen.pipelines import Hunyuan3DPaintPipeline, Hunyuan3DTexGenConfig

try:
    cfg = Hunyuan3DTexGenConfig(delight_p, mv_p, "hunyuan3d-paint-v2-0-turbo")
    paint_pipe = Hunyuan3DPaintPipeline(cfg)
    log("Hunyuan3DPaintPipeline READY!")

    for grp, slug, tris, role in JOBS:
        dec_p = f"{DEC_DIR}/{slug}_dec.glb"
        out_glb = f"{OUT_DIR}/{slug}.glb"
        refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
        if os.path.exists(out_glb) and os.path.getsize(out_glb) > 100000:
            log(f"  SKIP paint (exists): {slug}")
            continue
        if not os.path.exists(dec_p) or not refs:
            log(f"  SKIP paint (missing dec/ref): {slug}")
            continue
        try:
            t0 = time.time()
            log(f"  Painting {slug} (from {os.path.basename(refs[0])})...")
            mesh = trimesh.load(dec_p, force="mesh")
            img = rembg(Image.open(refs[0]).convert("RGBA"))
            tex = paint_pipe(mesh, image=img)
            tex.export(out_glb)
            log(f"  PAINT OK: {slug} ({os.path.getsize(out_glb)/1048576:.2f} MB in {time.time()-t0:.1f}s)")
            torch.cuda.empty_cache()
            gc.collect()
            # Rolling zip checkpoint after each character!
            package_zip()
        except Exception as e:
            log(f"  PAINT FAIL {slug}: {e}\n{traceback.format_exc()[-600:]}")
    del paint_pipe
    gc.collect()
    torch.cuda.empty_cache()
except Exception as e:
    log(f"STAGE 3 INIT ERROR: {e}\n{traceback.format_exc()[-1000:]}")

# ---------- STAGE 4: Auto-Rig, Weight, Morphs & Animations ----------
sys.path.insert(0, f"{REPO_DIR}/pipeline")
try:
    from auto_rig_animate_gltf import rig_and_animate_glb
    log("Stage 4: Auto-rigging, weighting & animating painted GLBs...")
    for grp, slug, tris, role in JOBS:
        src = f"{OUT_DIR}/{slug}.glb"
        dst = f"{RIG_DIR}/{slug}.glb"
        if not os.path.exists(src) or os.path.getsize(src) < 100000:
            continue
        try:
            rig_and_animate_glb(src, dst, role)
            log(f"  RIG OK: {slug} ({os.path.getsize(dst)/1048576:.2f} MB, role={role})")
        except Exception as e:
            log(f"  RIG FAIL {slug}: {e}\n{traceback.format_exc()[-400:]}")
except Exception as e:
    log(f"STAGE 4 INIT ERROR: {e}")

# ---------- STAGE 5: Final Package ----------
package_zip()
log("=== CHHAYA ALL V2 COMPLETE ===")
