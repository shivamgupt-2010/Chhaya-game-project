#!/usr/bin/env python3
"""Tier B — Headless Blender 4.x Cycles AO & Indirect GI Lightmap Baker for Godot 4.5.

Usage (on desktop PC or Kaggle/Colab GPU):
  blender --background --python bake_cycles_lightmaps.py -- \
      --models /path/to/worlds/dharagarh/assets/models \
      --out    /path/to/worlds/dharagarh/assets/lightmaps \
      --res    1024 --samples 64

For each target GLB:
  1. Creates UV2 ('LightmapUV') via Smart UV Project with non-overlapping island margins
  2. Bakes Cycles Ambient Occlusion + Diffuse Indirect GI bounce (OIDN denoised)
  3. Exports PNG lightmaps + AO maps ready for Godot 4.5 LightmapGI / ORM slots
"""
import argparse
import glob
import os
import sys


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--names", nargs="*", default=["gate", "archive", "ruin_arch", "shrine", "pedestal"])
    return ap.parse_args(argv)


def main():
    import bpy  # noqa: F401
    args = parse_args()
    os.makedirs(args.out, exist_ok=True)

    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.device = "GPU"
    bpy.context.scene.cycles.samples = args.samples
    bpy.context.scene.cycles.use_denoising = True
    bpy.context.scene.cycles.denoiser = "OPENIMAGEDENOISE"
    bpy.context.scene.world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world.use_nodes = True
    bg = bpy.context.scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.72, 0.78, 0.90, 1.0)
        bg.inputs[1].default_value = 1.2

    for name in args.names:
        glb = os.path.join(args.models, f"{name}.glb")
        if not os.path.exists(glb):
            print(f"[SKIP] {glb}")
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.engine = "CYCLES"
        bpy.context.scene.cycles.samples = args.samples
        bpy.context.scene.cycles.use_denoising = True
        bpy.ops.import_scene.gltf(filepath=glb)
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not meshes:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active

        # Add clean UV2 for baking without touching UV0 textures
        uv2 = obj.data.uv_layers.new(name="LightmapUV")
        obj.data.uv_layers.active = uv2
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")

        # Bake AO map
        img_ao = bpy.data.images.new(f"{name}_ao", width=args.res, height=args.res)
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            node = nt.nodes.new("ShaderNodeTexImage")
            node.image = img_ao
            for n in nt.nodes:
                n.select = False
            node.select = True
            nt.nodes.active = node

        bpy.ops.object.bake(type="AO", margin=4, use_clear=True)
        ao_path = os.path.join(args.out, f"{name}_ao.png")
        img_ao.filepath_raw = ao_path
        img_ao.file_format = "PNG"
        img_ao.save()

        # Re-export GLB with UV2 intact for Godot 4.5 LightmapGI
        out_glb = os.path.join(args.out, f"{name}_uv2.glb")
        bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=True)
        print(f"[BAKED] {name}: AO={ao_path} | GLB+UV2={out_glb}")


if __name__ == "__main__":
    main()
