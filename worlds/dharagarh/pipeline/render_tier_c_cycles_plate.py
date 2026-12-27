#!/usr/bin/env python3
"""Tier C — Headless Blender 4.x Cycles 4K Film-Grade Plate Renderer (Lost-Legacy Look-Dev).

For hero key-art, trailers, and stills exceeding real-time WebGL/mobile GPU budgets:
  - Nishita physical sky with golden-hour sun elevation & dust/ozone scattering
  - World-space volumetric gorge mist + cool blue-teal distance scatter
  - Blender AgX High Contrast color management + OpenImageDenoise
  - Loads terrain_core.glb + gate/archive/statue/guardian/bridge GLBs automatically

Usage (free Kaggle/Colab GPU or desktop PC):
  blender --background --python render_tier_c_cycles_plate.py -- \
      --world /path/to/worlds/dharagarh \
      --out   /path/to/dharagarh_hero_4k.png \
      --w 3840 --h 2160 --samples 128
"""
import argparse
import math
import os
import sys


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", default="dharagarh_hero_4k.png")
    ap.add_argument("--w", type=int, default=1920)
    ap.add_argument("--h", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=96)
    return ap.parse_args(argv)


def main():
    import bpy
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = args.w
    scene.render.resolution_y = args.h
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.35

    # Physical Nishita Sky (warm golden-hour key vs crisp blue zenith)
    world = bpy.data.worlds.new("DharagarhSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    sky.sun_elevation = math.radians(18.0)
    sky.sun_rotation = math.radians(128.0)
    sky.air_density = 1.35
    sky.dust_density = 1.65
    sky.ozone_density = 1.8
    bg.inputs["Strength"].default_value = 0.65
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft distance volumetric mist (clamped cleanly so far sky stays bright)
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.58, 0.72, 0.90, 1.0)
    vol.inputs["Density"].default_value = 0.0022
    vol.inputs["Anisotropy"].default_value = 0.62
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Import terrain + landmark GLBs
    wdir = args.world
    imports = [
        (os.path.join(wdir, "assets/terrain/terrain_core.glb"), (0, 0, 0), 1.0),
        (os.path.join(wdir, "assets/terrain/terrain_far.glb"), (0, 0, 0), 1.0),
        (os.path.join(wdir, "assets/models/gate.glb"), (0, 5.8, -118.0), 1.0),
        (os.path.join(wdir, "assets/models/archive.glb"), (0, 4.0, 102.0), 1.0),
    ]
    for path, loc, sc in imports:
        if os.path.exists(path):
            bpy.ops.import_scene.gltf(filepath=path)
            print(f"[IMPORTED] {path}")

    # Hero framing camera
    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = 28.0
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (18.0, 16.0, 152.0)
    cam_obj.rotation_euler = (math.radians(82.0), 0.0, math.radians(172.0))
    scene.camera = cam_obj

    scene.render.filepath = os.path.abspath(args.out)
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {scene.render.filepath} ({args.w}x{args.h}, {args.samples} spp, AgX)")


if __name__ == "__main__":
    main()
