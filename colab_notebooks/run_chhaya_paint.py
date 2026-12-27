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
sys.path.insert(0, "/kaggle/working/Hunyuan3D-2")

fake_mod = types.ModuleType("transformers.masking_utils")
fake_mod.create_causal_mask = lambda *a, **kw: None
sys.modules.setdefault("transformers.masking_utils", fake_mod)

# Monkey-patch diffusers/transformers from_pretrained to allow trust_remote_code=True automatically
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
except Exception as e:
    print("diffusers patch warn:", e)

LOG = "/kaggle/working/chhaya_paint.log"
def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

REPO_DIR = "/kaggle/working/Chhaya-game-project"
DEC_DIR = "/kaggle/working/chhaya_dec_glbs"
OUT_DIR = "/kaggle/working/chhaya_new_glbs"
PKG_DIR = "/kaggle/working/chhaya_kaggle_pkg"
os.makedirs(OUT_DIR, exist_ok=True)

log("=== START CHHAYA NATIVE 2K PBR PAINT STAGE ===")
import torch
import trimesh
import huggingface_hub
from PIL import Image
from hy3dgen.rembg import BackgroundRemover
from hy3dgen.texgen.pipelines import Hunyuan3DPaintPipeline, Hunyuan3DTexGenConfig

# Force local cached snapshot paths directly!
snap_base = "/root/.cache/huggingface/hub/models--tencent--Hunyuan3D-2/snapshots"
snaps = sorted(glob.glob(f"{snap_base}/*"))
if not snaps:
    model_path = huggingface_hub.snapshot_download("tencent/Hunyuan3D-2", allow_patterns=["hunyuan3d-delight-v2-0/*", "hunyuan3d-paint-v2-0-turbo/*"])
else:
    model_path = snaps[-1]

delight_p = os.path.join(model_path, "hunyuan3d-delight-v2-0")
mv_p = os.path.join(model_path, "hunyuan3d-paint-v2-0-turbo")
log(f"model_path={model_path} delight={os.path.exists(delight_p)} mv={os.path.exists(mv_p)}")

# Also check if multiview custom pipeline.py needs loading cleanly
try:
    cfg = Hunyuan3DTexGenConfig(delight_p, mv_p, "hunyuan3d-paint-v2-0-turbo")
    paint_pipe = Hunyuan3DPaintPipeline(cfg)
    log("Hunyuan3DPaintPipeline READY!")
except Exception as e:
    log(f"DIRECT INIT ERROR: {e}\n{traceback.format_exc()}")
    # Fallback: try Hunyuan3DPaintPipeline with trust_remote_code patched inside multiview_utils.py
    mv_file = "/kaggle/working/Hunyuan3D-2/hy3dgen/texgen/utils/multiview_utils.py"
    if os.path.exists(mv_file):
        src = open(mv_file).read()
        if "trust_remote_code" not in src:
            src2 = src.replace("custom_pipeline=", "trust_remote_code=True, custom_pipeline=")
            open(mv_file, "w").write(src2)
            log("Patched multiview_utils.py with trust_remote_code=True")
    sys.exit(1)

rembg = BackgroundRemover()
JOBS = [
    ("guardians", "jalmandal_guardian"),
    ("npcs", "mother_npc"),
    ("npcs", "gatekeeper_npc"),
    ("guardians", "vayushikhar_guardian"),
    ("npcs", "archivist_npc"),
    ("heroes", "arin"),
    ("heroes", "maya"),
    ("heroes", "devan"),
]

for grp, slug in JOBS:
    dec_p = f"{DEC_DIR}/{slug}_dec.glb"
    out_glb = f"{OUT_DIR}/{slug}.glb"
    refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
    if os.path.exists(out_glb) and os.path.getsize(out_glb) > 100000:
        log(f"  SKIP (already painted): {slug}")
        continue
    if not os.path.exists(dec_p) or not refs:
        log(f"  SKIP (missing dec/ref): {slug}")
        continue
    try:
        log(f"  Painting {slug} (from {os.path.basename(refs[0])})...")
        t0 = time.time()
        mesh = trimesh.load(dec_p, force="mesh")
        img = rembg(Image.open(refs[0]).convert("RGBA"))
        tex = paint_pipe(mesh, image=img)
        tex.export(out_glb)
        log(f"  PAINT OK: {slug} ({os.path.getsize(out_glb)/1048576:.2f} MB in {time.time()-t0:.1f}s)")
        torch.cuda.empty_cache()
        gc.collect()
    except Exception as e:
        log(f"  PAINT FAIL {slug}: {e}\n{traceback.format_exc()[-500:]}")

# Repackage final zip
shutil.rmtree(PKG_DIR, ignore_errors=True)
os.makedirs(f"{PKG_DIR}/refs", exist_ok=True)
os.makedirs(f"{PKG_DIR}/glbs", exist_ok=True)
os.makedirs(f"{PKG_DIR}/dec_glbs", exist_ok=True)
for p in glob.glob(f"{OUT_DIR}/*.glb"):
    shutil.copy2(p, f"{PKG_DIR}/glbs/{os.path.basename(p)}")
for p in glob.glob(f"{DEC_DIR}/*.glb"):
    shutil.copy2(p, f"{PKG_DIR}/dec_glbs/{os.path.basename(p)}")
for pat in [
    f"{REPO_DIR}/assets/refs/npcs/mother_npc_apose.*",
    f"{REPO_DIR}/assets/refs/npcs/gatekeeper_npc_apose.*",
    f"{REPO_DIR}/assets/refs/guardians/jalmandal_guardian_apose.*",
    f"{REPO_DIR}/assets/refs/guardians/vayushikhar_guardian_apose.*",
]:
    for p in glob.glob(pat):
        shutil.copy2(p, f"{PKG_DIR}/refs/{os.path.basename(p)}")
zip_path = shutil.make_archive("/kaggle/working/chhaya_kaggle_output", "zip", PKG_DIR)
log(f"=== FINAL ZIP READY: {zip_path} ({os.path.getsize(zip_path)/1048576:.2f} MB) ===")
for d in ["refs", "glbs", "dec_glbs"]:
    log(f"  {d} ({len(os.listdir(f'{PKG_DIR}/{d}'))}): {sorted(os.listdir(f'{PKG_DIR}/{d}'))}")
log("=== PAINT ALL DONE ===")
