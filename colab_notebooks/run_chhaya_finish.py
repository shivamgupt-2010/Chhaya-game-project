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

# Bypass diffusers.pipelines.ideogram4 import quirk on transformers<4.52
fake_mod = types.ModuleType("transformers.masking_utils")
fake_mod.create_causal_mask = lambda *a, **kw: None
sys.modules.setdefault("transformers.masking_utils", fake_mod)

LOG = "/kaggle/working/chhaya_finish.log"
def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

REPO_DIR = "/kaggle/working/Chhaya-game-project"
DEC_DIR = "/kaggle/working/chhaya_dec_glbs"
OUT_DIR = "/kaggle/working/chhaya_new_glbs"
PKG_DIR = "/kaggle/working/chhaya_kaggle_pkg"
os.makedirs(DEC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

log("=== START CHHAYA SINGLE-GPU FINISHER ===")
try:
    out = subprocess.check_output(["git", "-C", REPO_DIR, "pull", "--ff-only"]).decode()
    log(f"git pull: {out.strip()}")
except Exception as e:
    log(f"git pull warn: {e}")

import torch
import trimesh
import pymeshlab
from PIL import Image

def decimate_mesh(raw_glb: str, dec_glb: str, target_tris: int):
    """Decimate via PyMeshLab saving to .obj (since PyMeshLab can't write .glb directly!), then convert to .glb."""
    tmp_obj = dec_glb.replace(".glb", ".obj")
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(raw_glb)
    # Also ensure face count isn't already lower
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

# -------- STAGE 1: Generate any missing A-pose refs (gatekeeper_npc, vayushikhar_guardian) --------
GEN_REFS = [
    ("npcs", "gatekeeper_npc",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero text. OLD SHRINE GATEKEEPER: weathered late-60s Indian caretaker elder, UE5 realistic 3D game character, silver mustache and trimmed beard, earnest dark eyes, faded ochre-saffron cotton kurta and compact shoulder shawl, muted ivory dhoti hugging legs cleanly, ornate antique brass key ring tucked neatly at waist belt, leather sandals, arms straight angled 35 degrees away, spread fingers, flat neutral overcast studio lighting."),
    ("guardians", "vayushikhar_guardian",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero weapons, zero text. VAYUSHIKHAR GUARDIAN: tall regal ancient Indian Himalayan Air Kingdom wind sentinel, UE5 Mahavatar Narsimha realistic 3D CGI. Pale alabaster moonstone marble body with brushed antique bronze feathered cloud-scroll pauldrons, serene stoic sculpted face, ornate silver-bronze wind-crest mukut crown, subtle pale ice-blue glowing seams on forearms, compact ivory and slate-blue pleated armored dhoti, shin guards, arms straight angled 35 degrees away, spread fingers, flat neutral overcast lighting."),
]
need_refs = [r for r in GEN_REFS if not glob.glob(f"{REPO_DIR}/assets/refs/{r[0]}/{r[1]}_apose.*")]
if need_refs:
    try:
        from diffusers.pipelines.stable_diffusion_xl.pipeline_stable_diffusion_xl import StableDiffusionXLPipeline
        log(f"Stage 1: Generating {len(need_refs)} missing refs via DreamShaper XL v2 Turbo...")
        pipe = StableDiffusionXLPipeline.from_pretrained(
            "Lykon/dreamshaper-xl-v2-turbo", torch_dtype=torch.float16, variant="fp16"
        ).to("cuda:0")
        for grp, slug, prompt in need_refs:
            out_p = f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.png"
            os.makedirs(os.path.dirname(out_p), exist_ok=True)
            log(f"  Generating ref: {slug}")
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
        log(f"STAGE 1 WARN (continuing with existing refs): {e}\n{traceback.format_exc()[-500:]}")
else:
    log("Stage 1: All refs already present!")

# -------- STAGE 2: Sculpt missing raw GLBs & Decimate ALL raw GLBs via .obj -> .glb --------
JOBS = [
    ("guardians", "jalmandal_guardian", 52000),
    ("npcs", "mother_npc", 48000),
    ("npcs", "gatekeeper_npc", 48000),
    ("guardians", "vayushikhar_guardian", 52000),
    ("npcs", "archivist_npc", 48000),
    ("heroes", "arin", 48000),
    ("heroes", "maya", 48000),
    ("heroes", "devan", 48000),
]

from hy3dgen.rembg import BackgroundRemover
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover

rembg = BackgroundRemover()

# Check which need sculpting
need_sculpt = []
for grp, slug, tris in JOBS:
    raw_p = f"/kaggle/working/{slug}_raw.glb"
    dec_p = f"{DEC_DIR}/{slug}_dec.glb"
    refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
    if not refs:
        log(f"  SKIP (missing ref): {slug}")
        continue
    if os.path.exists(dec_p) and os.path.getsize(dec_p) > 50000:
        log(f"  HAVE dec: {slug}")
        continue
    if os.path.exists(raw_p) and os.path.getsize(raw_p) > 50000:
        log(f"  HAVE raw: {slug} ({os.path.getsize(raw_p)/1048576:.2f} MB)")
        continue
    need_sculpt.append((grp, slug, tris, refs[0], raw_p))

if need_sculpt:
    log(f"Stage 2: Loading Shape Pipeline for {len(need_sculpt)} sculpts: {[x[1] for x in need_sculpt]}")
    shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
        "tencent/Hunyuan3D-2", subfolder="hunyuan3d-dit-v2-0", variant="fp16", device="cuda:0"
    )
    for grp, slug, tris, ref_p, raw_p in need_sculpt:
        try:
            log(f"  Sculpting {slug} (steps=40, octree=320)...")
            img = rembg(Image.open(ref_p).convert("RGBA"))
            mesh = shape_pipe(
                image=img, num_inference_steps=40, octree_resolution=320, num_chunks=16000,
                generator=torch.manual_seed(42), output_type="trimesh"
            )[0]
            mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
            mesh.export(raw_p)
            log(f"  RAW OK: {slug} ({os.path.getsize(raw_p)/1048576:.2f} MB)")
            torch.cuda.empty_cache()
        except Exception as e:
            log(f"  SCULPT FAIL {slug}: {e}\n{traceback.format_exc()[-400:]}")
    del shape_pipe
    gc.collect()
    torch.cuda.empty_cache()
else:
    log("Stage 2: All raw meshes already exist!")

# Decimate EVERY raw mesh cleanly (.obj -> .glb)
dec_list = []
for grp, slug, tris in JOBS:
    raw_p = f"/kaggle/working/{slug}_raw.glb"
    dec_p = f"{DEC_DIR}/{slug}_dec.glb"
    refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
    if not refs:
        continue
    if os.path.exists(dec_p) and os.path.getsize(dec_p) > 50000:
        dec_list.append((grp, slug, refs[0], dec_p))
        continue
    if os.path.exists(raw_p) and os.path.getsize(raw_p) > 50000:
        try:
            cf, nf = decimate_mesh(raw_p, dec_p, tris)
            log(f"  DECIMATED OK: {slug} ({cf} -> {nf} tris, {os.path.getsize(dec_p)/1048576:.2f} MB)")
            dec_list.append((grp, slug, refs[0], dec_p))
        except Exception as e:
            log(f"  DECIMATE FAIL {slug}: {e}")

# -------- STAGE 3: Native 2K PBR Paint ALL Decimated Meshes --------
log(f"Stage 3: Painting {len(dec_list)} meshes via hunyuan3d-paint-v2-0-turbo...")
try:
    from hy3dgen.texgen import Hunyuan3DPaintPipeline
    paint_pipe = Hunyuan3DPaintPipeline.from_pretrained(
        "tencent/Hunyuan3D-2", subfolder="hunyuan3d-paint-v2-0-turbo"
    )
    for grp, slug, ref_p, dec_p in dec_list:
        out_glb = f"{OUT_DIR}/{slug}.glb"
        if os.path.exists(out_glb) and os.path.getsize(out_glb) > 100000:
            log(f"  SKIP paint (exists): {slug}")
            continue
        try:
            log(f"  Painting {slug}...")
            mesh = trimesh.load(dec_p, force="mesh")
            img = rembg(Image.open(ref_p).convert("RGBA"))
            tex = paint_pipe(mesh, image=img)
            tex.export(out_glb)
            log(f"  PAINT OK: {slug} ({os.path.getsize(out_glb)/1048576:.2f} MB)")
            torch.cuda.empty_cache()
        except Exception as e:
            log(f"  PAINT FAIL {slug}: {e}\n{traceback.format_exc()[-500:]}")
    del paint_pipe
    gc.collect()
    torch.cuda.empty_cache()
except Exception as e:
    log(f"STAGE 3 INIT ERROR: {e}\n{traceback.format_exc()[-700:]}")

# -------- STAGE 4: Bundle Output Zip --------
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
log("=== ALL DONE ===")
