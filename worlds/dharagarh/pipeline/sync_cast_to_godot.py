#!/usr/bin/env python3
"""Sync CHHAYA's 15 rigged/animated 2K PBR character GLBs into worlds/dharagarh/assets/characters/
so Godot 4.5 Forward+ auto-spawns and animates them inside Dharagarh (world.gd::_build_chhaya_cast).
"""
import os
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC = os.path.join(ROOT, "assets", "characters")
DST = os.path.join(ROOT, "worlds", "dharagarh", "assets", "characters")

count = 0
for grp in ("heroes", "guardians", "npcs", "enemies"):
    sg = os.path.join(SRC, grp)
    dg = os.path.join(DST, grp)
    if not os.path.isdir(sg):
        continue
    os.makedirs(dg, exist_ok=True)
    for fn in sorted(os.listdir(sg)):
        if fn.endswith(".glb"):
            shutil.copy2(os.path.join(sg, fn), os.path.join(dg, fn))
            count += 1
            print(f"[SYNC] {grp}/{fn}")
print(f"Done — synced {count} rigged character GLBs into {DST}")
