import gc
import glob
import os
import shutil
import sys
import time
import traceback

os.environ["USE_TF"] = "0"
os.environ["USE_FLAX"] = "0"
os.environ["USE_JAX"] = "0"
sys.path.insert(0, "/kaggle/working/Hunyuan3D-2")

LOG = "/kaggle/working/chhaya_run.log"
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

log("=== START CHHAYA KAGGLE BUILD ===")

# ---------- STAGE 1: Generate 4 Missing Style B A-Pose Ref Sheets ----------
NEW_REFS = [
    ("npcs", "mother_npc",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero text. DEVAN MOTHER: dignified warm late-50s Indian woman, UE5 realistic 3D game character, subtle vermilion bindi, graying black hair in neat low bun, traditional deep maroon-crimson cotton saree with muted antique gold zari border draped tightly and cleanly around body and legs (no billowing loose pallu), modest matching blouse, small earrings, barefoot, arms straight angled 35 degrees away, spread fingers, flat neutral overcast studio lighting."),
    ("npcs", "gatekeeper_npc",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero text. OLD SHRINE GATEKEEPER: weathered late-60s Indian caretaker elder, UE5 realistic 3D game character, silver mustache and trimmed beard, earnest dark eyes, faded ochre-saffron cotton kurta and compact shoulder shawl, muted ivory dhoti hugging legs cleanly, ornate antique brass key ring tucked neatly at waist belt, leather sandals, arms straight angled 35 degrees away, spread fingers, flat neutral overcast studio lighting."),
    ("guardians", "jalmandal_guardian",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero weapons, zero text. JALMANDAL GUARDIAN: towering ancient Indian mythological Water Kingdom temple sentinel colossus, UE5 Mahavatar Narsimha realistic 3D CGI. Carved wet sea-jade and dark indigo stone body fused with oxidized verdigris temple-bronze lotus armor plates, subtle glowing turquoise rune lines inlaid on chest and forearms, ornate aquatic temple mukut crown, calm glowing cyan eyes, compact deep-teal armored battle dhoti, stone greaves, arms straight angled 35 degrees away, spread fingers, flat neutral overcast lighting."),
    ("guardians", "vayushikhar_guardian",
     "Full-body symmetrical front A-pose 3D character reference on PURE SOLID #FFFFFF WHITE background, zero shadows, zero floor, zero props, zero weapons, zero text. VAYUSHIKHAR GUARDIAN: tall regal ancient Indian Himalayan Air Kingdom wind sentinel, UE5 Mahavatar Narsimha realistic 3D CGI. Pale alabaster moonstone marble body with brushed antique bronze feathered cloud-scroll pauldrons, serene stoic sculpted face, ornate silver-bronze wind-crest mukut crown, subtle pale ice-blue glowing seams on forearms, compact ivory and slate-blue pleated armored dhoti, shin guards, arms straight angled 35 degrees away, spread fingers, flat neutral overcast lighting."),
]

import torch
need_refs = [r for r in NEW_REFS if not glob.glob(f"{REPO_DIR}/assets/refs/{r[0]}/{r[1]}_apose.*")]
if need_refs:
    try:
        from diffusers import AutoPipelineForText2Image
        log(f"Stage 1: Loading DreamShaper XL v2 Turbo for {len(need_refs)} refs...")
        pipe = AutoPipelineForText2Image.from_pretrained(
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
        log(f"STAGE 1 ERROR: {e}\n{traceback.format_exc()}")
else:
    log("Stage 1: All refs already present!")

# ---------- STAGE 2: Sculpt (steps=40, octree=320) via Hunyuan3D-2 ----------
import trimesh
import pymeshlab
from PIL import Image
from hy3dgen.rembg import BackgroundRemover
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover

JOBS = [
    ("npcs", "mother_npc", 48000),
    ("npcs", "gatekeeper_npc", 48000),
    ("npcs", "archivist_npc", 48000),
    ("guardians", "jalmandal_guardian", 56000),
    ("guardians", "vayushikhar_guardian", 56000),
    ("heroes", "arin", 48000),
    ("heroes", "maya", 48000),
    ("heroes", "devan", 48000),
]

rembg = BackgroundRemover()
dec_list = []

log("Stage 2: Loading Hunyuan3D-2 Shape Pipeline...")
try:
    shape_pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
        "tencent/Hunyuan3D-2", subfolder="hunyuan3d-dit-v2-0", variant="fp16", device="cuda:0"
    )
    for grp, slug, tris in JOBS:
        refs = sorted(glob.glob(f"{REPO_DIR}/assets/refs/{grp}/{slug}_apose.*"))
        if not refs:
            log(f"  MISSING REF: {slug}")
            continue
        dec_p = f"{DEC_DIR}/{slug}_dec.glb"
        if os.path.exists(dec_p) and os.path.getsize(dec_p) > 50000:
            log(f"  SKIP sculpt (exists): {slug}")
            dec_list.append((grp, slug, refs[0], dec_p))
            continue
        try:
            log(f"  Sculpting {slug} (steps=40, octree=320)...")
            img = rembg(Image.open(refs[0]).convert("RGBA"))
            mesh = shape_pipe(
                image=img, num_inference_steps=40, octree_resolution=320, num_chunks=16000,
                generator=torch.manual_seed(42), output_type="trimesh"
            )[0]
            mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
            raw_p = f"/kaggle/working/{slug}_raw.glb"
            mesh.export(raw_p)
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(raw_p)
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=tris, preservenormal=True, preserveboundary=True
            )
            ms.save_current_mesh(dec_p)
            if os.path.exists(raw_p):
                os.remove(raw_p)
            log(f"  SCULPT OK: {slug} ({os.path.getsize(dec_p)/1048576:.2f} MB)")
            dec_list.append((grp, slug, refs[0], dec_p))
            torch.cuda.empty_cache()
        except Exception as e:
            log(f"  SCULPT FAIL {slug}: {e}\n{traceback.format_exc()[-500:]}")
    del shape_pipe
    gc.collect()
    torch.cuda.empty_cache()
except Exception as e:
    log(f"STAGE 2 INIT ERROR: {e}\n{traceback.format_exc()}")

# ---------- STAGE 3: Native 2K PBR Paint via Hunyuan3D-2 Paint Turbo ----------
log(f"Stage 3: Painting {len(dec_list)} sculpted meshes...")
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
except Exception as e:
    log(f"STAGE 3 INIT ERROR: {e}\n{traceback.format_exc()[-800:]}")

# ---------- STAGE 4: Bundle Output Zip ----------
try:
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
    log(f"ZIP READY: {zip_path} ({os.path.getsize(zip_path)/1048576:.2f} MB)")
    for d in ["refs", "glbs", "dec_glbs"]:
        log(f"  {d}: {sorted(os.listdir(f'{PKG_DIR}/{d}'))}")
except Exception as e:
    log(f"STAGE 4 ERROR: {e}")

log("=== ALL DONE ===")
