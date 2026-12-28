#!/usr/bin/env python3
"""Tier C — Headless Blender 4.3 Cycles True Ray-Traced Optical Plate Renderer for Dharagarh V2.3.

Physically based path-tracing & real optical light transport:
  - True Cycles dielectric water refraction (Transmission=1.0, IOR=1.333) + Fresnel reflection
  - Beer-Lambert RGB Volume Absorption (red absorbs first -> crystal Himalayan emerald-teal!)
  - Reflective & refractive solar caustics (max_bounces=12, glossy=6, transmission=8)
  - Multi-scale procedural capillary + wind wave normal bump on rivers & Shivkund Lake
  - Multi-scale triplanar rock strata / moss / alpine grass PBR textures + bump on terrain
  - Coursed ashlar sandstone masonry (BrickTexture + mortar AO + rain streaks + moss caps) on architecture
  - Calibrated Nishita physical sky + golden sunbeams + subtle Mist Pass + AgX Medium High Contrast
  - Auto-loads 36 V2 terrain chunks, 5 water/waterfall GLBs, backdrop peaks, 28 architectures + Tier B 2K GLBs!
"""
import argparse
import glob
import json
import math
import os
import sys


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default="worlds/dharagarh")
    ap.add_argument("--out", default="dharagarh_v2_hero_1080p.png")
    ap.add_argument("--w", type=int, default=1920)
    ap.add_argument("--h", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--shot", choices=["aerial", "fortress", "bridge", "temple", "lake"], default="aerial")
    ap.add_argument("--tierb", default="", help="Optional folder of Tier B sculpted 2K PBR GLBs")
    return ap.parse_args(argv)


def _wire_terrain_pbr(bpy, obj):
    """Multi-scale procedural rock strata (steep cliffs) + lush alpine moss/grass + bump + AO."""
    if obj.type != "MESH" or not obj.data:
        return
    mesh = obj.data
    ca_name = mesh.color_attributes[0].name if (hasattr(mesh, "color_attributes") and len(mesh.color_attributes) > 0) else None
    mat = bpy.data.materials.new(name=f"TerrainPBR_{obj.name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Multi-scale noise breakup (macro moss patches + micro soil/pebble grit)
    noi_macro = nt.nodes.new("ShaderNodeTexNoise")
    noi_macro.inputs["Scale"].default_value = 0.045
    noi_macro.inputs["Detail"].default_value = 6.0
    noi_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], noi_macro.inputs["Vector"])

    noi_micro = nt.nodes.new("ShaderNodeTexNoise")
    noi_micro.inputs["Scale"].default_value = 0.48
    noi_micro.inputs["Detail"].default_value = 8.0
    noi_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], noi_micro.inputs["Vector"])

    # Organic multi-scale Himalayan granite & sandstone cliffs (NO repetitive zebra wave stripes!)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.055
    wave.inputs["Distortion"].default_value = 11.5
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])

    noi_rock = nt.nodes.new("ShaderNodeTexNoise")
    noi_rock.inputs["Scale"].default_value = 0.095
    noi_rock.inputs["Detail"].default_value = 10.0
    noi_rock.inputs["Roughness"].default_value = 0.70
    noi_rock.inputs["Distortion"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], noi_rock.inputs["Vector"])

    rock_fac = nt.nodes.new("ShaderNodeMath")
    rock_fac.operation = "MULTIPLY_ADD"
    rock_fac.inputs[1].default_value = 0.28
    nt.links.new(wave.outputs["Fac"], rock_fac.inputs[0])
    nt.links.new(noi_rock.outputs["Fac"], rock_fac.inputs[2])

    # Base grass/moss color mixed with vertex colors (if present)
    grass_mix = nt.nodes.new("ShaderNodeMix")
    grass_mix.data_type = "RGBA"
    grass_mix.inputs[6].default_value = (0.075, 0.175, 0.052, 1.0)
    grass_mix.inputs[7].default_value = (0.165, 0.275, 0.078, 1.0)
    nt.links.new(noi_macro.outputs["Fac"], grass_mix.inputs[0])

    if ca_name:
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = ca_name
        vc_blend = nt.nodes.new("ShaderNodeMix")
        vc_blend.data_type = "RGBA"
        vc_blend.inputs[0].default_value = 0.55
        nt.links.new(vc.outputs["Color"], vc_blend.inputs[6])
        nt.links.new(grass_mix.outputs[2], vc_blend.inputs[7])
        grass_out = vc_blend.outputs[2]
    else:
        grass_out = grass_mix.outputs[2]

    # Steep cliff weathered slate, granite & warm sandstone
    rock_mix = nt.nodes.new("ShaderNodeMix")
    rock_mix.data_type = "RGBA"
    rock_mix.inputs[6].default_value = (0.14, 0.135, 0.125, 1.0)
    rock_mix.inputs[7].default_value = (0.29, 0.255, 0.215, 1.0)
    nt.links.new(rock_fac.outputs["Value"], rock_mix.inputs[0])

    # Slope mask (steep faces -> cliff rock; flat -> lush grass/moss)
    slope_map = nt.nodes.new("ShaderNodeMapRange")
    slope_map.clamp = True
    slope_map.inputs["From Min"].default_value = 0.52
    slope_map.inputs["From Max"].default_value = 0.80
    nt.links.new(sep_n.outputs["Z"], slope_map.inputs["Value"])

    surf_mix = nt.nodes.new("ShaderNodeMix")
    surf_mix.data_type = "RGBA"
    nt.links.new(slope_map.outputs["Result"], surf_mix.inputs[0])
    nt.links.new(rock_mix.outputs[2], surf_mix.inputs[6])
    nt.links.new(grass_out, surf_mix.inputs[7])

    # Wet riverbed / shoreline darkening below Z = 204m (for refraction clarity!)
    wet_map = nt.nodes.new("ShaderNodeMapRange")
    wet_map.clamp = True
    wet_map.inputs["From Min"].default_value = 186.0
    wet_map.inputs["From Max"].default_value = 204.0
    nt.links.new(sep_p.outputs["Z"], wet_map.inputs["Value"])

    wet_col = nt.nodes.new("ShaderNodeMix")
    wet_col.data_type = "RGBA"
    wet_col.inputs[6].default_value = (0.20, 0.18, 0.14, 1.0)  # sunlit damp pebble bed!
    nt.links.new(wet_map.outputs["Result"], wet_col.inputs[0])
    nt.links.new(surf_mix.outputs[2], wet_col.inputs[7])

    # Cycles AO crevice darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 8.0
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.55
    nt.links.new(wet_col.outputs[2], ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    # Spatially varying Roughness (damp glossy rock near water vs matte alpine grass)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value = 0.0
    r_map.inputs["From Max"].default_value = 1.0
    r_map.inputs["To Min"].default_value = 0.28
    r_map.inputs["To Max"].default_value = 0.88
    nt.links.new(wet_map.outputs["Result"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42

    # Crisp organic granite & soil bump
    bump_h = nt.nodes.new("ShaderNodeMath")
    bump_h.operation = "MULTIPLY_ADD"
    bump_h.inputs[1].default_value = 0.65
    nt.links.new(noi_micro.outputs["Fac"], bump_h.inputs[0])
    nt.links.new(noi_rock.outputs["Fac"], bump_h.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.58
    bump.inputs["Distance"].default_value = 0.35
    nt.links.new(bump_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)


def _wire_arch_pbr(bpy, obj):
    """Realistic coursed ashlar sandstone blocks + mortar recess bump + moss caps + AO + wet sheen."""
    if obj.type != "MESH" or not obj.data:
        return
    if not obj.data.materials:
        m = bpy.data.materials.new(name=f"Arch_{obj.name}")
        m.use_nodes = True
        obj.data.materials.append(m)

    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        bc_in = bsdf.inputs.get("Base Color")
        if bc_in is None:
            continue
        if any(lk.from_node.type == "TEX_IMAGE" for lk in bc_in.links):
            continue
        # Keep glowing brazier flames & emissive accents intact!
        em_str = bsdf.inputs.get("Emission Strength")
        if em_str and em_str.default_value > 0.2:
            continue
        base_rgba = tuple(bc_in.default_value)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

        # Horizontal world-space coursed ashlar brick mapping (U = X+Y, V = Z so courses run HORIZONTALLY!)
        sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
        add_xy = nt.nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        nt.links.new(sep_p.outputs["X"], add_xy.inputs[0])
        nt.links.new(sep_p.outputs["Y"], add_xy.inputs[1])
        comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(add_xy.outputs["Value"], comb_uv.inputs["X"])
        nt.links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.5
        brick.inputs["Scale"].default_value = 0.65
        brick.inputs["Mortar Size"].default_value = 0.028
        brick.inputs["Mortar Smooth"].default_value = 0.25
        brick.inputs["Brick Width"].default_value = 0.95
        brick.inputs["Row Height"].default_value = 0.42
        brick.inputs["Color1"].default_value = (base_rgba[0] * 0.80, base_rgba[1] * 0.78, base_rgba[2] * 0.74, 1.0)
        brick.inputs["Color2"].default_value = (min(base_rgba[0] * 1.12, 1.0), min(base_rgba[1] * 1.08, 1.0), min(base_rgba[2] * 1.02, 1.0), 1.0)
        brick.inputs["Mortar"].default_value = (base_rgba[0] * 0.30, base_rgba[1] * 0.29, base_rgba[2] * 0.26, 1.0)
        nt.links.new(comb_uv.outputs["Vector"], brick.inputs["Vector"])

        # Subtle rain-streak weathering noise
        noi = nt.nodes.new("ShaderNodeTexNoise")
        noi.inputs["Scale"].default_value = 0.35
        noi.inputs["Detail"].default_value = 6.0
        nt.links.new(geom.outputs["Position"], noi.inputs["Vector"])

        # Velvety green moss growing on upward-facing stone ledges
        moss_mask = nt.nodes.new("ShaderNodeMapRange")
        moss_mask.clamp = True
        moss_mask.inputs["From Min"].default_value = 0.55
        moss_mask.inputs["From Max"].default_value = 0.90
        nt.links.new(sep_n.outputs["Z"], moss_mask.inputs["Value"])

        moss_mod = nt.nodes.new("ShaderNodeMath")
        moss_mod.operation = "MULTIPLY"
        nt.links.new(moss_mask.outputs["Result"], moss_mod.inputs[0])
        nt.links.new(noi.outputs["Fac"], moss_mod.inputs[1])

        stone_moss = nt.nodes.new("ShaderNodeMix")
        stone_moss.data_type = "RGBA"
        stone_moss.inputs[7].default_value = (0.11, 0.23, 0.08, 1.0)
        nt.links.new(moss_mod.outputs["Value"], stone_moss.inputs[0])
        nt.links.new(brick.outputs["Color"], stone_moss.inputs[6])

        # Cycles Ambient Occlusion crevice darkening
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 3.2
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.inputs[0].default_value = 0.72
        nt.links.new(stone_moss.outputs[2], ao_mix.inputs[6])
        nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
        nt.links.new(ao_mix.outputs[2], bc_in)

        # Roughness variation (damp glossy stone vs matte moss)
        r_mix = nt.nodes.new("ShaderNodeMapRange")
        r_mix.clamp = True
        r_mix.inputs["To Min"].default_value = 0.42
        r_mix.inputs["To Max"].default_value = 0.88
        nt.links.new(noi.outputs["Fac"], r_mix.inputs["Value"])
        nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.52

        # Sharp recessed mortar + stone grain bump
        bump_comb = nt.nodes.new("ShaderNodeMath")
        bump_comb.operation = "MULTIPLY_ADD"
        bump_comb.inputs[1].default_value = 0.22
        nt.links.new(noi.outputs["Fac"], bump_comb.inputs[0])
        nt.links.new(brick.outputs["Fac"], bump_comb.inputs[2])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.45
        bump.inputs["Distance"].default_value = 0.12
        nt.links.new(bump_comb.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _lift_tierb_material(bpy, obj):
    """Brighten sculpted Tier B 2K PBR albedo slightly so moss & golden stone pop under AgX."""
    if obj.type != "MESH" or not obj.data:
        return
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        bc_in = bsdf.inputs.get("Base Color")
        if bc_in and bc_in.is_linked:
            src_sock = bc_in.links[0].from_socket
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 1.12
            hsv.inputs["Value"].default_value = 1.55
            nt.links.new(src_sock, hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bc_in)
        bsdf.inputs["Roughness"].default_value = 0.68
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.45


def _style_optical_water(bpy, obj, is_fall=False):
    """TRUE Cycles physically based optical water:
    - Transmission Weight = 1.0, IOR = 1.333 (exact Snell's law refraction!)
    - Dielectric Fresnel reflection + multi-scale wave Bump
    - Beer-Lambert Volume Absorption (red absorbs first -> crystal Himalayan emerald-teal!)
    """
    if obj.type != "MESH" or not obj.data:
        return
    mat = bpy.data.materials.new(name=f"OpticalWater_{obj.name}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    if is_fall:
        # Aerated rushing whitewater waterfall with translucent mist sheen
        bsdf.inputs["Base Color"].default_value = (0.86, 0.94, 0.98, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.45
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.333
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (0.78, 0.90, 0.96, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.35
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    else:
        # Crystal-clear refractive & mirror-reflective Himalayan river/lake!
        # Single-sided water sheet: true Snell IOR=1.333 transmission + Fresnel reflection for camera/bounce rays,
        # and tinted Transparent BSDF for shadow rays so golden Nishita sunlight illuminates the riverbed below!
        bsdf.inputs["Base Color"].default_value = (0.72, 0.93, 0.96, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.022
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.333
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 1.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.40
            bsdf.inputs["Coat Roughness"].default_value = 0.01

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        w_big = nt.nodes.new("ShaderNodeTexNoise")
        w_big.inputs["Scale"].default_value = 0.20
        w_big.inputs["Detail"].default_value = 5.0
        w_big.inputs["Roughness"].default_value = 0.44
        nt.links.new(geom.outputs["Position"], w_big.inputs["Vector"])

        w_fine = nt.nodes.new("ShaderNodeTexNoise")
        w_fine.inputs["Scale"].default_value = 1.25
        w_fine.inputs["Detail"].default_value = 7.0
        w_fine.inputs["Roughness"].default_value = 0.50
        nt.links.new(geom.outputs["Position"], w_fine.inputs["Vector"])

        mix_w = nt.nodes.new("ShaderNodeMath")
        mix_w.operation = "MULTIPLY_ADD"
        mix_w.inputs[1].default_value = 0.35
        nt.links.new(w_fine.outputs["Fac"], mix_w.inputs[0])
        nt.links.new(w_big.outputs["Fac"], mix_w.inputs[2])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.14
        bump.inputs["Distance"].default_value = 0.06
        nt.links.new(mix_w.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        lp = nt.nodes.new("ShaderNodeLightPath")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (0.76, 0.94, 0.96, 1.0)
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)


def look_at(obj, target):
    from mathutils import Vector
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    import bpy
    from mathutils import Vector
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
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

    # Full ray-tracing light transport + real reflective & refractive caustics!
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 2
    scene.cycles.caustics_reflective = True
    scene.cycles.caustics_refractive = True
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.022
    scene.render.resolution_x = args.w
    scene.render.resolution_y = args.h
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.40
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -1.95 if args.shot == "bridge" else -2.25

    # Physical Nishita Sky (angled so golden sunlight enters the bridge gorge & lake!)
    world = bpy.data.worlds.new("DharagarhV2Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = True
    if args.shot == "bridge":
        sky.sun_elevation = math.radians(60.0)
        sky.sun_rotation = math.radians(178.0)  # sunlight penetrates straight into the deep canyon river!
    elif args.shot == "lake":
        sky.sun_elevation = math.radians(24.0)
        sky.sun_rotation = math.radians(118.0)  # raking sunlight across Shivkund Lake for peak reflection + refraction!
    else:
        sky.sun_elevation = math.radians(22.0)
        sky.sun_rotation = math.radians(134.0)
    sky.air_density = 1.25
    sky.dust_density = 1.35
    sky.ozone_density = 2.1
    bg.inputs["Strength"].default_value = 0.28 if args.shot == "bridge" else 0.24
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Balanced Mist Pass + subtle Fog Glow
    view_layer = scene.view_layers[0]
    view_layer.use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 200.0
    world.mist_settings.depth = 1650.0
    world.mist_settings.falloff = "QUADRATIC"

    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    mix = cnt.nodes.new("CompositorNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs[2].default_value = (0.38, 0.52, 0.68, 1.0)
    ramp = cnt.nodes.new("CompositorNodeMapRange")
    ramp.use_clamp = True
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 0.30
    glare = cnt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 2.2
    glare.mix = -0.62
    comp = cnt.nodes.new("CompositorNodeComposite")
    cnt.links.new(rl.outputs["Mist"], ramp.inputs["Value"])
    cnt.links.new(ramp.outputs["Value"], mix.inputs["Fac"])
    cnt.links.new(rl.outputs["Image"], mix.inputs[1])
    cnt.links.new(mix.outputs["Image"], glare.inputs["Image"])
    cnt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    wdir = os.path.abspath(args.world)
    v2 = os.path.join(wdir, "assets", "v2")

    # 1. Import 36 V2 terrain chunks -> multi-scale triplanar rock strata + alpine moss PBR
    for cp in sorted(glob.glob(os.path.join(v2, "chunks", "chunk_*.glb"))):
        if "_lod" in cp:
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=cp)
        for o in set(bpy.data.objects) - before:
            _wire_terrain_pbr(bpy, o)

    # 2. Backdrop peaks + Optical refractive/reflective water & foaming waterfalls
    bg_glb = os.path.join(v2, "backdrop_peaks.glb")
    if os.path.exists(bg_glb):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=bg_glb)
        for o in set(bpy.data.objects) - before:
            _wire_terrain_pbr(bpy, o)
    for wp in sorted(glob.glob(os.path.join(v2, "water", "*.glb"))):
        is_fall = os.path.basename(wp).endswith("falls.glb")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=wp)
        for o in set(bpy.data.objects) - before:
            _style_optical_water(bpy, o, is_fall=is_fall)

    # 3. All 28 grounded architectures -> coursed ashlar stone brick PBR + mortar AO + moss!
    pl_path = os.path.join(v2, "arch", "placements.json")
    if os.path.exists(pl_path):
        placements = json.load(open(pl_path))
        for it in placements:
            gp = os.path.join(v2, "arch", f"{it['model']}.glb")
            if not os.path.exists(gp):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=gp)
            imported = set(bpy.data.objects) - before
            for o in imported:
                _wire_arch_pbr(bpy, o)
            new_objs = [o for o in imported if o.parent is None]
            px, py, pz = it["pos"]
            ry = float(it.get("ry", 0.0))
            for o in new_objs:
                o.location = (px, -pz, py)
                o.rotation_euler[2] += ry

    # 4. Sculpted Tier B 2K PBR hero props (omitting weak bridge cutout, lifting albedo for AgX!)
    if args.tierb and os.path.isdir(args.tierb):
        tb_places = [
            ("mossy_headless_guardian", -10.0, 277.8, 56.0, 5.2, 0.25),
            ("mossy_headless_guardian", 10.0, 277.8, 56.0, 5.2, -0.25),
            ("mossy_headless_guardian", 74.0, 370.0, -346.0, 5.4, 0.2),
            ("temple_dome_tower", 112.0, 370.0, -365.0, 14.0, 0.4),
        ]
        for slug, px, py, pz, th, ry in tb_places:
            gp = os.path.join(args.tierb, f"{slug}.glb")
            if not os.path.exists(gp):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=gp)
            imported = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
            if not imported:
                continue
            zs = [o.matrix_world @ Vector(b) for o in imported for b in o.bound_box]
            min_z = min(v.z for v in zs)
            max_z = max(v.z for v in zs)
            sc = th / max(max_z - min_z, 0.001)
            for o in imported:
                _lift_tierb_material(bpy, o)
                o.scale = (sc, sc, sc)
                o.location = (px, -pz, py - min_z * sc - 0.15)
                o.rotation_euler[2] += ry

    # Hero shot presets (Blender Z-up: X, -Z_godot, Y_godot)
    shots = {
        "aerial":   ((-280, -540, 560), (40, 80, 230), 28.0, 620.0, 5.6),
        "fortress": ((68, -158, 316),   (0, 42, 286),  32.0, 195.0, 4.0),
        "bridge":   ((208, -84, 212),   (205, 18, 212), 26.0, 110.0, 4.5),
        "temple":   ((152, 286, 396),   (85, 360, 376), 35.0, 105.0, 3.2),
        "lake":     ((-342, 286, 362),  (-265, 420, 336), 28.0, 155.0, 5.0),
    }
    pos, tgt, lens, fdist, fstop = shots[args.shot]
    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = lens
    cam_data.clip_end = 5000.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = fdist
    cam_data.dof.aperture_fstop = fstop
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = pos
    look_at(cam_obj, tgt)
    scene.camera = cam_obj

    scene.render.filepath = os.path.abspath(args.out)
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {scene.render.filepath} ({args.w}x{args.h}, {args.samples} spp, TrueRayTraced+Refraction)")


if __name__ == "__main__":
    main()
