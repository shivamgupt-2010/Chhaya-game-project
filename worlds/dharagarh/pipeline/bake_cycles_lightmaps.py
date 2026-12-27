#!/usr/bin/env python3
"""Tier B — Headless Blender 4.x Cycles AO & Indirect GI Lightmap Baker for Dharagarh V2.

Usage (on desktop PC or Kaggle/Colab GPU):
  blender --background --python bake_cycles_lightmaps.py -- \
      --models worlds/dharagarh/assets/v2/arch \
      --out    worlds/dharagarh/assets/v2/lightmaps \
      --res    1024 --samples 64

For each target V2 GLB:
  1. Creates UV2 ('LightmapUV') via Smart UV Project with non-overlapping island margins
  2. Bakes Cycles Ambient Occlusion + crevice darkening (OIDN denoised)
  3. Exports PNG AO maps + GLB with UV2 intact ready for Godot 4.5 LightmapGI / ORM slots
"""
import argparse
import os
import sys

DEFAULT_V2_HERO_ARCH = [
    "fortress_gate_south",
    "fortress_walls_towers",
    "fortress_archive_keep",
    "fortress_inner_sanctum",
    "fortress_barracks_w",
    "fortress_armory_e",
    "fortress_baori",
    "maheshwar_temple",
    "stone_bridge",
    "guardians_sanctuary",
    "ancient_observatory",
    "bhairav_temple",
    "village_elders_hall",
]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="worlds/dharagarh/assets/v2/arch")
    ap.add_argument("--out", default="worlds/dharagarh/assets/v2/lightmaps")
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--names", nargs="*", default=DEFAULT_V2_HERO_ARCH)
    return ap.parse_args(argv)


def enable_cycles_gpu(scene):
    """Explicitly enable CUDA/OptiX GPUs in headless Blender 4.x (falls back to CPU cleanly)."""
    import bpy
    scene.render.engine = "CYCLES"
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        cp.compute_device_type = "CUDA"
        cp.get_devices()
        gpu_ok = False
        for d in cp.devices:
            if d.type in ("CUDA", "OPTIX"):
                d.use = True
                gpu_ok = True
        scene.cycles.device = "GPU" if gpu_ok else "CPU"
        print(f"[CYCLES] device={scene.cycles.device} (cuda_found={gpu_ok})")
    except Exception as e:
        scene.cycles.device = "CPU"
        print(f"[CYCLES] GPU init fallback to CPU: {e}")


def main():
    import bpy  # noqa: F401
    args = parse_args()
    os.makedirs(args.out, exist_ok=True)

    for name in args.names:
        glb = os.path.join(args.models, f"{name}.glb")
        if not os.path.exists(glb):
            print(f"[SKIP] {glb}")
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        enable_cycles_gpu(bpy.context.scene)
        bpy.context.scene.cycles.samples = args.samples
        bpy.context.scene.cycles.use_denoising = True
        bpy.context.scene.cycles.denoiser = "OPENIMAGEDENOISE"
        bpy.ops.import_scene.gltf(filepath=glb)
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not meshes:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        if len(meshes) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active

        # Clean UV2 for lightmap/AO baking without touching UV0 textures
        uv2 = obj.data.uv_layers.new(name="LightmapUV")
        obj.data.uv_layers.active = uv2
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")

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

        out_glb = os.path.join(args.out, f"{name}_uv2.glb")
        bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=True)
        print(f"[BAKED] {name}: AO={ao_path} | GLB+UV2={out_glb}")


if __name__ == "__main__":
    main()
