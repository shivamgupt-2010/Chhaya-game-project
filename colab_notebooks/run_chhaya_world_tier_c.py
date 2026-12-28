#!/usr/bin/env python3
"""CHHAYA World Tier C (+ Tier B Cycles AO Lightmaps) — Headless Blender 4.3 on Kaggle GPU.

Clones Chhaya-game-project (main), installs Blender 4.3.0 Linux x64, then:
  1. Bakes Cycles Ambient Occlusion + UV2 GLBs for 13 V2.1 hero architectures (bake_cycles_lightmaps.py)
  2. Renders 4 AgX film-grade Cycles plates (aerial, fortress, bridge, temple) w/ Nishita sky,
     volumetric valley mist, multi-bounce GI, and physical camera DOF (render_tier_c_cycles_plate.py)
  3. Packages everything cleanly into /kaggle/working/chhaya_world_tier_c.zip
"""
import os
import shutil
import subprocess
import sys
import time

WORKDIR = "/kaggle/working"
REPO_DIR = f"{WORKDIR}/Chhaya-game-project"
REPO_URL = "https://github.com/shivamgupt-2010/Chhaya-game-project.git"
BLENDER_VER = "4.3.0"
BLENDER_DIR = f"{WORKDIR}/blender-{BLENDER_VER}-linux-x64"
BLENDER_BIN = f"{BLENDER_DIR}/blender"
OUT_DIR = f"{WORKDIR}/tier_c_out"
LM_DIR = f"{OUT_DIR}/lightmaps"
PLATE_DIR = f"{OUT_DIR}/plates"
LOG = f"{WORKDIR}/tier_c.log"

for d in (OUT_DIR, LM_DIR, PLATE_DIR):
    os.makedirs(d, exist_ok=True)


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def package():
    if os.path.exists(LOG):
        shutil.copy2(LOG, f"{OUT_DIR}/tier_c.log")
    zp = shutil.make_archive(f"{WORKDIR}/chhaya_world_tier_c", "zip", OUT_DIR)
    log(f"ZIP: {zp} ({os.path.getsize(zp) / 1048576:.2f} MB)")


def main():
    log("=== START CHHAYA WORLD TIER C + CYCLES AO ===")
    # 1. Clone/update repo
    if not os.path.exists(REPO_DIR):
        log(f"Cloning {REPO_URL} ...")
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, REPO_DIR], check=True)
    else:
        subprocess.run(["git", "-C", REPO_DIR, "pull", "--ff-only"], check=False)

    # 2. Download & extract official Blender 4.3 headless binary
    if not os.path.exists(BLENDER_BIN):
        tar_url = f"https://download.blender.org/release/Blender4.3/blender-{BLENDER_VER}-linux-x64.tar.xz"
        tar_path = f"{WORKDIR}/blender.tar.xz"
        log(f"Downloading Blender {BLENDER_VER} ...")
        subprocess.run(["curl", "-L", "-sS", "-o", tar_path, tar_url], check=True)
        subprocess.run(["tar", "-xf", tar_path, "-C", WORKDIR], check=True)
        os.remove(tar_path)
    subprocess.run([BLENDER_BIN, "--version"], check=True)

    # 3. Bake Cycles AO + UV2 lightmap GLBs (skip if already baked in /kaggle/working)
    world_dir = f"{REPO_DIR}/worlds/dharagarh"
    bake_py = f"{world_dir}/pipeline/bake_cycles_lightmaps.py"
    existing_ao = [f for f in os.listdir(LM_DIR) if f.endswith("_ao.png")]
    if len(existing_ao) >= 12:
        log(f"SKIP Cycles AO bake: {len(existing_ao)} AO maps already present!")
    else:
        log("Baking Cycles AO lightmaps (1024x1024, 48 spp) ...")
        subprocess.run([
            BLENDER_BIN, "--background", "--python", bake_py, "--",
            "--models", f"{world_dir}/assets/v2/arch",
            "--out", LM_DIR,
            "--res", "1024", "--samples", "48",
        ], check=False)
        package()

    # 4. Render 4 film-grade Cycles AgX hero plates (1920x1080, 48 spp adaptive + OIDN + Mist Pass + Fog Glow)
    plate_py = f"{world_dir}/pipeline/render_tier_c_cycles_plate.py"
    for shot in ("aerial", "fortress", "bridge", "temple"):
        out_png = f"{PLATE_DIR}/dharagarh_v2_{shot}_1080p.png"
        log(f"Rendering Cycles plate: {shot} ...")
        cmd = [
            BLENDER_BIN, "--background", "--python", plate_py, "--",
            "--world", world_dir,
            "--out", out_png,
            "--w", "1920", "--h", "1080", "--samples", "48",
            "--shot", shot,
        ]
        tb_dir = f"{WORKDIR}/tier_b_glbs"
        if os.path.isdir(tb_dir) and any(f.endswith(".glb") for f in os.listdir(tb_dir)):
            cmd += ["--tierb", tb_dir]
        rc = subprocess.run(cmd, check=False).returncode
        if rc == 0 and os.path.exists(out_png):
            log(f"PLATE OK: {out_png} ({os.path.getsize(out_png) / 1048576:.2f} MB)")
        else:
            log(f"PLATE FAIL: {shot} (rc={rc})")
        package()

    log("=== TIER C COMPLETE ===")


if __name__ == "__main__":
    main()
