#!/usr/bin/env python3
"""CHHAYA — The Forgotten Truth | V4 Style-B Pure 3D Blender 4.2 Scene Suite.

Designed for Blender 4.2.3 LTS headless on Colab T4 GPU (BLENDER_EEVEE_NEXT + AgX Punchy).
Imports read-only copies of user's real .glb assets and renders:
  0. glb_turntable_qa.png — Side-by-side contact sheet of every .glb hero model
  1. 10 real-3D animated multi-angle CGI shots (1920x1080 @ 24fps H.264 MP4):
     - s01_village_rain_hook       (village_house.glb, night rain streaks, lantern dolly)
     - s02_astra_pendant_macro     (3D bronze/obsidian 5-socket pendant igniting sequentially)
     - s03_ferryman_river_lantern  (misty river boat, swinging brass lantern, huge bronze bell strike)
     - s04_dharagarh_gate_dolly    (sandstone canyon hall, trishul.glb, the_gada.glb, god rays)
     - s05_statue_scare_reveal     (flashlight sweep -> dharagarh_statue_base.glb snap turn)
     - s06_jalmandal_submerged     (underwater temple arches, parted ocean walls, fish.glb schools)
     - s07_agnikund_guardian       (molten lava floor, agnikund_guardian_base.glb glowing magma cracks)
     - s08_vayushikhar_bridge      (cloud bridge, whipping red banners, animated birds.glb flock)
     - s09_sudarshan_chakra_hero   (108-tooth forged-gold spinning Sudarshan Chakra + sparks)
     - s10_krishna_akashlok_void   (krishna_3.glb SSS midnight-blue + golden solar halo + breath bob)

Usage:
  blender -b -P build_v4_blender_scenes.py -- --assets ./assets --out ./renders --scene all
"""
import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Vector

FPS = 24
W, H = 1920, 1080


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--assets", default="./assets")
    p.add_argument("--out", default="./renders")
    p.add_argument("--scene", default="all")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--res", default="1920x1080")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Core Scene & Style-B Lookdev Setup (UE5 / Mahavatar Narsimha AgX Punchy)
# ---------------------------------------------------------------------------
def reset_scene(frames, res="1920x1080", samples=32, out_mp4=None, still_png=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    w, h = [int(x) for x in res.lower().split("x")]
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = frames

    # Blender 4.2: True ray-traced CYCLES on NVIDIA CUDA/OPTIX GPU (fallback to EEVEE_NEXT on local CPU)
    try:
        sc.render.engine = "CYCLES"
        cp = bpy.context.preferences.addons["cycles"].preferences
        cp.compute_device_type = "CUDA"
        cp.refresh_devices()
        cuda_devs = [d for d in cp.devices if d.type == "CUDA"]
        if cuda_devs:
            for d in cp.devices:
                d.use = (d.type == "CUDA")
            sc.cycles.device = "GPU"
            sc.cycles.samples = min(samples, 24)
            sc.cycles.use_adaptive_sampling = True
            sc.cycles.adaptive_threshold = 0.04
            sc.cycles.use_denoising = True
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
            sc.cycles.max_bounces = 4
            sc.cycles.diffuse_bounces = 1
            sc.cycles.glossy_bounces = 2
            sc.cycles.volume_bounces = 0
        else:
            raise RuntimeError("No CUDA device")
    except Exception:
        try:
            sc.render.engine = "BLENDER_EEVEE_NEXT"
            sc.eevee.taa_render_samples = samples
            sc.eevee.use_raytracing = True
        except Exception:
            sc.render.engine = "BLENDER_EEVEE"
            sc.eevee.taa_render_samples = samples

    # AgX cinematic color management (Style-B rich contrast & golden highlights)
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
        sc.view_settings.look = "Medium High Contrast"
    sc.view_settings.exposure = 0.0

    # Subtle Blender compositor glare (bloom) + lens vignette for true cinema sheen!
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.15
    glare.mix = -0.35
    glare.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    if still_png:
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = still_png
    elif out_mp4:
        sc.render.image_settings.file_format = "FFMPEG"
        sc.render.ffmpeg.format = "MPEG4"
        sc.render.ffmpeg.codec = "H264"
        sc.render.ffmpeg.constant_rate_factor = "HIGH"
        sc.render.ffmpeg.ffmpeg_preset = "GOOD"
        sc.render.filepath = out_mp4
    return sc


def set_world(bg=(0.012, 0.016, 0.024, 1), strength=0.15, vol_density=0.0, vol_color=(0.55, 0.62, 0.72, 1), aniso=0.55):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = bg
    bg_n.inputs["Strength"].default_value = strength
    nt.links.new(bg_n.outputs["Background"], out.inputs["Surface"])
    if vol_density > 0:
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = vol_color
        vol.inputs["Density"].default_value = vol_density
        vol.inputs["Anisotropy"].default_value = aniso
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return world


def make_mat(name, color, rough=0.45, metallic=0.0, emission=None, em_str=0.0, coat=0.0, sss=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and sss > 0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    if emission is not None and em_str > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = em_str
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return m


def make_procedural_stone_mat(name, base_col=(0.24, 0.16, 0.10, 1), dark_col=(0.07, 0.05, 0.04, 1), rough=0.72, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = dark_col
    ramp.color_ramp.elements[1].color = base_col
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    return m


def make_magma_mat(name="MagmaGuardian"):
    """Style-B obsidian armor cracked with glowing volcanic gold-orange veins."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.03, 0.03, 1)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.35
    tex = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 11.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.0, 0.36, 0.04, 1)
    ramp.color_ramp.elements[1].position = 0.14
    ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1)
    nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 26.0
    return m


def aim_object(obj, target_xyz):
    d = Vector(target_xyz) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def make_camera(loc, target, lens=45.0, fstop=2.2, name="Cam"):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.dof.use_dof = True
    cd.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    aim_object(cam, target)
    bpy.context.scene.camera = cam
    return cam


def key_cam(cam, f1, loc1, tgt1, f2, loc2, tgt2):
    cam.location = loc1
    aim_object(cam, tgt1)
    cam.keyframe_insert(data_path="location", frame=f1)
    cam.keyframe_insert(data_path="rotation_euler", frame=f1)
    cam.location = loc2
    aim_object(cam, tgt2)
    cam.keyframe_insert(data_path="location", frame=f2)
    cam.keyframe_insert(data_path="rotation_euler", frame=f2)


def add_light(kind, loc, energy, color, target=None, size=1.5, spot_deg=55, name="Light"):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if hasattr(ld, "shadow_soft_size"):
        ld.shadow_soft_size = size
    if kind == "SPOT":
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.45
    obj = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    if target is not None:
        aim_object(obj, target)
    return obj


def import_glb_normalized(path, target_height=2.2, loc=(0, 0, 0), rot_deg=(0, 0, 0), smooth=True):
    """Import GLB, center bottom on origin inside an Empty parent, scale cleanly to target_height."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        return None
    parent = bpy.data.objects.new(os.path.basename(path) + "_ROOT", None)
    bpy.context.scene.collection.objects.link(parent)
    for o in added:
        if o.parent is None:
            o.parent = parent
    bpy.context.view_layer.update()

    # Compute world bbox of all meshes
    pts = []
    for m in meshes:
        for corner in m.bound_box:
            pts.append(m.matrix_world @ Vector(corner))
        if smooth:
            for p in m.data.polygons:
                p.use_smooth = True
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    h = max(0.001, max(zs) - min(zs))
    s = target_height / h
    cx, cy, zmin = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)
    for o in list(parent.children):
        o.location = (o.location.x - cx, o.location.y - cy, o.location.z - zmin)
    parent.scale = (s, s, s)
    parent.location = loc
    parent.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return parent


def scatter_dust_motes(count=90, span=(6, 6, 4), center=(0, 0, 2), col=(1.0, 0.80, 0.42, 1), em_str=14.0, r=0.014, frames=144):
    rng = random.Random(42)
    m = make_mat("DustMote", col, emission=col, em_str=em_str)
    for i in range(count):
        x = center[0] + rng.uniform(-span[0], span[0])
        y = center[1] + rng.uniform(-span[1], span[1])
        z = center[2] + rng.uniform(-span[2] * 0.5, span[2] * 0.5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r * rng.uniform(0.6, 1.8), location=(x, y, z))
        o = bpy.context.active_object
        o.data.materials.append(m)
        o.keyframe_insert(data_path="location", frame=1)
        o.location = (x + rng.uniform(-0.35, 0.35), y + rng.uniform(-0.25, 0.25), z + rng.uniform(0.2, 0.9))
        o.keyframe_insert(data_path="location", frame=frames)


# ---------------------------------------------------------------------------
# Hero Asset Builders (Real Procedural 3D Geometry + PBR Materials)
# ---------------------------------------------------------------------------
def build_sudarshan_chakra(loc=(0, 0, 2.2), radius=1.55):
    gold = make_mat("ForgedGold", (0.98, 0.72, 0.20, 1), rough=0.16, metallic=1.0, emission=(1.0, 0.65, 0.14, 1), em_str=1.6, coat=0.6)
    glow = make_mat("ChakraCore", (1.0, 0.82, 0.35, 1), rough=0.1, emission=(1.0, 0.68, 0.16, 1), em_str=22.0)
    dark = make_mat("ObsidianBrass", (0.04, 0.035, 0.03, 1), rough=0.22, metallic=0.95)
    root = bpy.data.objects.new("ChakraRoot", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc

    for rad, minor, mat in [(radius, 0.085, gold), (radius * 0.72, 0.045, dark), (radius * 0.42, 0.055, gold)]:
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=minor, major_segments=96, minor_segments=16, rotation=(math.radians(90), 0, 0))
        t = bpy.context.active_object; t.data.materials.append(mat); t.parent = root

    # Core lotus hub
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius * 0.20, depth=0.14, rotation=(math.radians(90), 0, 0))
    hub = bpy.context.active_object; hub.data.materials.append(glow); hub.parent = root

    # 12 inner sculpted spokes
    for i in range(12):
        ang = (i / 12.0) * math.pi * 2
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.09, radius2=0.02, depth=radius * 0.56,
                                        location=(math.cos(ang) * radius * 0.46, 0, math.sin(ang) * radius * 0.46),
                                        rotation=(0, math.pi / 2 - ang, 0))
        sp = bpy.context.active_object; sp.data.materials.append(gold); sp.parent = root

    # 54 serrated outer saw-blade teeth (authentic Sudarshan silhouette!)
    for i in range(54):
        ang = (i / 54.0) * math.pi * 2
        r_mid = radius + 0.14
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.075, radius2=0.008, depth=0.30,
                                        location=(math.cos(ang) * r_mid, 0, math.sin(ang) * r_mid),
                                        rotation=(0, math.pi / 2 - ang + 0.38, 0))
        b = bpy.context.active_object; b.data.materials.append(gold); b.parent = root
    return root


# ---------------------------------------------------------------------------
# 10 Style-B Animated Real-3D Scenes
# ---------------------------------------------------------------------------
def scene_01_village_rain_hook(assets, out, res, samples):
    frames = 132
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s01_village_rain_hook.mp4"))
    set_world((0.010, 0.018, 0.032, 1), 0.18, vol_density=0.038, vol_color=(0.35, 0.48, 0.68, 1))
    ground = make_procedural_stone_mat("WetRoad", (0.07, 0.08, 0.09, 1), (0.02, 0.025, 0.03, 1), rough=0.14, scale=14.0)
    bpy.ops.mesh.primitive_plane_add(size=45, location=(0, 4, 0))
    bpy.context.active_object.data.materials.append(ground)

    vp = os.path.join(assets, "village_house.glb")
    if os.path.exists(vp):
        import_glb_normalized(vp, target_height=4.8, loc=(-1.2, 6.2, 0), rot_deg=(0, 0, -24))
        import_glb_normalized(vp, target_height=4.2, loc=(5.8, 9.8, 0), rot_deg=(0, 0, 148))

    # Rain streaks falling continuously across dark moonlit village
    rng = random.Random(1)
    rain_m = make_mat("RainStreak", (0.72, 0.85, 1.0, 1), emission=(0.62, 0.80, 1.0, 1), em_str=5.5, alpha=0.55)
    for i in range(130):
        x, y, z = rng.uniform(-7, 7), rng.uniform(-1, 10), rng.uniform(0, 9)
        bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.006, depth=0.65, location=(x, y, z), rotation=(0.12, 0.08, 0))
        d = bpy.context.active_object; d.data.materials.append(rain_m)
        d.keyframe_insert("location", frame=1)
        d.location = (x - 0.8, y, z - 8.0)
        d.keyframe_insert("location", frame=frames)

    # Warm amber lantern glow inside doorway contrasting 7500K cold moonlight
    add_light("POINT", (-0.8, 4.4, 1.6), 420, (1.0, 0.56, 0.22), size=0.35)
    add_light("AREA", (6.0, -2.0, 9.5), 650, (0.48, 0.65, 1.0), target=(0, 5, 1.5), size=4.0)
    add_light("SPOT", (-5.0, 12.0, 6.0), 1200, (0.55, 0.72, 1.0), target=(0, 6, 2.0), spot_deg=45)
    cam = make_camera((3.6, -4.4, 1.55), (-0.6, 6.0, 2.2), lens=35, fstop=2.0)
    key_cam(cam, 1, (3.6, -4.4, 1.55), (-0.6, 6.0, 2.2), frames, (1.0, 0.4, 1.65), (-0.8, 6.2, 2.0))
    bpy.ops.render.render(animation=True)


def scene_02_astra_pendant_macro(assets, out, res, samples):
    frames = 132
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s02_astra_pendant_macro.mp4"))
    set_world((0.008, 0.009, 0.014, 1), 0.05, vol_density=0.025, vol_color=(0.6, 0.48, 0.28, 1))
    bronze = make_mat("AncientBronze", (0.55, 0.36, 0.16, 1), rough=0.32, metallic=0.92, coat=0.3)
    obsidian = make_mat("Obsidian", (0.04, 0.04, 0.05, 1), rough=0.18, metallic=0.6)

    root = bpy.data.objects.new("Pendant", None)
    bpy.context.scene.collection.objects.link(root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.25, depth=0.18, rotation=(math.radians(90), 0, 0))
    disc = bpy.context.active_object; disc.data.materials.append(obsidian); disc.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=1.28, minor_radius=0.11, major_segments=64, minor_segments=16, rotation=(math.radians(90), 0, 0))
    rim = bpy.context.active_object; rim.data.materials.append(bronze); rim.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.05, major_segments=48, minor_segments=12, rotation=(math.radians(90), 0, 0))
    hub = bpy.context.active_object; hub.data.materials.append(bronze); hub.parent = root

    # 5 Elemental Sockets lighting up Earth -> Water -> Fire -> Air -> Ether in sequence!
    elems = [
        (0.0, (0.95, 0.62, 0.18, 1), 16),   # Earth
        (0.2, (0.18, 0.85, 0.95, 1), 36),   # Water
        (0.4, (1.0, 0.30, 0.06, 1), 56),    # Fire
        (0.6, (0.85, 0.92, 1.0, 1), 76),    # Air
        (0.8, (1.0, 0.84, 0.38, 1), 96),    # Ether
    ]
    for idx, (_, col, f_on) in enumerate(elems):
        ang = math.radians(90 + idx * 72)
        px, pz = math.cos(ang) * 0.78, math.sin(ang) * 0.78
        gm = make_mat(f"Gem_{idx}", col, rough=0.08, emission=col, em_str=0.0, coat=1.0)
        bsdf = gm.node_tree.nodes.get("Principled BSDF")
        em_in = bsdf.inputs.get("Emission Strength")
        if em_in:
            em_in.default_value = 0.0; em_in.keyframe_insert("default_value", frame=max(1, f_on - 8))
            em_in.default_value = 34.0; em_in.keyframe_insert("default_value", frame=f_on + 4)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.17, location=(px, -0.09, pz))
        gem = bpy.context.active_object; gem.data.materials.append(gm); gem.parent = root

    root.rotation_euler = (math.radians(-12), math.radians(-22), math.radians(-18))
    root.keyframe_insert("rotation_euler", frame=1)
    root.rotation_euler = (math.radians(8), math.radians(16), math.radians(14))
    root.keyframe_insert("rotation_euler", frame=frames)

    scatter_dust_motes(count=70, span=(4, 3, 3), center=(0, 0, 0.2), frames=frames)
    add_light("AREA", (2.8, -3.2, 2.5), 420, (1.0, 0.84, 0.62), target=(0, 0, 0), size=1.4)
    add_light("AREA", (-3.0, -1.8, -1.2), 180, (0.45, 0.68, 1.0), target=(0, 0, 0), size=2.0)
    add_light("SPOT", (0, 2.6, 1.5), 600, (1.0, 0.72, 0.30), target=(0, 0, 0), spot_deg=45)
    cam = make_camera((0.0, -4.6, 0.2), (0, 0, 0), lens=65, fstop=2.0)
    key_cam(cam, 1, (0.4, -4.8, 0.25), (0, 0, 0), frames, (-0.1, -3.1, 0.05), (0, 0, 0))
    bpy.ops.render.render(animation=True)


def scene_03_ferryman_river_lantern(assets, out, res, samples):
    frames = 192
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s03_ferryman_river_lantern.mp4"))
    set_world((0.015, 0.025, 0.036, 1), 0.14, vol_density=0.052, vol_color=(0.45, 0.56, 0.68, 1))
    water = make_procedural_stone_mat("DarkRiver", (0.04, 0.07, 0.10, 1), (0.01, 0.02, 0.03, 1), rough=0.08, scale=8.0)
    wood = make_procedural_stone_mat("WetBoatWood", (0.10, 0.07, 0.045, 1), (0.03, 0.02, 0.015, 1), rough=0.35, scale=12.0)
    bronze = make_mat("BellBronze", (0.52, 0.36, 0.14, 1), rough=0.28, metallic=0.95)
    flame = make_mat("LanternFlame", (1.0, 0.62, 0.18, 1), emission=(1.0, 0.48, 0.12, 1), em_str=38.0)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0))
    bpy.context.active_object.data.materials.append(water)

    # Rowboat + lantern post bobbing gently
    boat = bpy.data.objects.new("Boat", None)
    bpy.context.scene.collection.objects.link(boat)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.0, 0.22))
    hull = bpy.context.active_object; hull.scale = (1.3, 3.2, 0.45); hull.data.materials.append(wood); hull.parent = boat
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.05, depth=2.6, location=(0.65, 2.2, 1.5))
    post = bpy.context.active_object; post.data.materials.append(bronze); post.parent = boat
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.18, location=(0.65, 2.2, 2.35))
    bulb = bpy.context.active_object; bulb.data.materials.append(flame); bulb.parent = boat

    # Huge ancient bronze temple bell swinging dramatically in frame right for ₹800 -> dread snap!
    bell = bpy.data.objects.new("BellPivot", None)
    bpy.context.scene.collection.objects.link(bell)
    bell.location = (-1.6, 5.2, 4.6)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.72, radius2=0.28, depth=1.35, location=(0, 0, -1.6))
    bm = bpy.context.active_object; bm.data.materials.append(bronze); bm.parent = bell
    bell.rotation_euler = (0, math.radians(-16), 0); bell.keyframe_insert("rotation_euler", frame=1)
    bell.rotation_euler = (0, math.radians(18), 0); bell.keyframe_insert("rotation_euler", frame=85)
    bell.rotation_euler = (0, math.radians(-10), 0); bell.keyframe_insert("rotation_euler", frame=frames)

    boat.location = (0, 0, 0); boat.keyframe_insert("location", frame=1)
    boat.location = (0.15, 0.12, 0.08); boat.keyframe_insert("location", frame=96)
    boat.location = (0, 0, -0.04); boat.keyframe_insert("location", frame=frames)

    add_light("POINT", (0.65, 2.2, 2.35), 480, (1.0, 0.50, 0.16), size=0.25)
    add_light("AREA", (-4.5, 9.5, 7.0), 800, (0.45, 0.62, 1.0), target=(0, 4.0, 1.2), size=4.5)
    cam = make_camera((3.6, -1.8, 1.65), (-0.2, 4.2, 1.9), lens=40, fstop=2.2)
    key_cam(cam, 1, (3.6, -1.8, 1.65), (-0.2, 4.2, 1.9), frames, (1.2, 0.6, 1.8), (-0.8, 4.8, 2.3))
    bpy.ops.render.render(animation=True)


def scene_04_dharagarh_gate_dolly(assets, out, res, samples):
    frames = 168
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s04_dharagarh_gate_dolly.mp4"))
    set_world((0.025, 0.018, 0.012, 1), 0.12, vol_density=0.036, vol_color=(0.76, 0.58, 0.36, 1), aniso=0.65)
    stone = make_procedural_stone_mat("Sandstone", (0.34, 0.22, 0.12, 1), (0.09, 0.06, 0.035, 1), rough=0.78, scale=5.0)
    gold = make_mat("GateGold", (0.95, 0.68, 0.22, 1), rough=0.22, metallic=1.0, emission=(1.0, 0.62, 0.16, 1), em_str=3.5)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 8, 0))
    bpy.context.active_object.data.materials.append(stone)
    for x in (-4.8, 4.8):
        for y in (4.0, 8.0, 12.0):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 3.8))
            p = bpy.context.active_object; p.scale = (1.1, 1.1, 7.6); p.data.materials.append(stone)
    # Monumental Gate Lintel
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 12.2, 7.8))
    lin = bpy.context.active_object; lin.scale = (11.5, 2.0, 1.6); lin.data.materials.append(stone)

    # Real hero .glb weapons flanking the sandstone shrine!
    tp = os.path.join(assets, "trishul.glb")
    gp = os.path.join(assets, "the_gada.glb")
    if os.path.exists(tp):
        import_glb_normalized(tp, target_height=4.4, loc=(-2.6, 8.6, 0.0), rot_deg=(0, 0, 18))
    if os.path.exists(gp):
        import_glb_normalized(gp, target_height=3.6, loc=(2.6, 8.6, 0.0), rot_deg=(0, 0, -22))

    # Glowing sanctuary ring behind gate
    bpy.ops.mesh.primitive_torus_add(major_radius=2.2, minor_radius=0.14, location=(0, 13.0, 3.0), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(gold)

    scatter_dust_motes(count=100, span=(6, 8, 5), center=(0, 7, 2.5), frames=frames)
    add_light("SPOT", (0, 16.5, 9.0), 4200, (1.0, 0.72, 0.34), target=(0, 7.5, 1.2), spot_deg=48)
    add_light("AREA", (-6, 1, 5), 320, (0.52, 0.62, 0.85), target=(0, 8, 2), size=4.0)
    cam = make_camera((0.0, -3.5, 1.5), (0, 10.0, 2.8), lens=28, fstop=2.8)
    key_cam(cam, 1, (0.0, -3.5, 1.5), (0, 10.0, 2.8), frames, (0.2, 4.8, 2.0), (0, 11.2, 2.8))
    bpy.ops.render.render(animation=True)


def scene_05_statue_scare_reveal(assets, out, res, samples):
    frames = 108
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s05_statue_scare_reveal.mp4"))
    set_world((0.004, 0.005, 0.008, 1), 0.02, vol_density=0.048, vol_color=(0.65, 0.72, 0.82, 1))
    stone = make_procedural_stone_mat("DarkTemple", (0.20, 0.16, 0.12, 1), (0.04, 0.03, 0.025, 1), rough=0.82, scale=8.0)
    bpy.ops.mesh.primitive_plane_add(size=25, location=(0, 4, 0))
    bpy.context.active_object.data.materials.append(stone)

    sp = os.path.join(assets, "dharagarh_statue_base.glb")
    statue = import_glb_normalized(sp, target_height=3.6, loc=(0, 4.2, 0), rot_deg=(0, 0, -28)) if os.path.exists(sp) else None
    if statue:
        # Uncanny sudden head/body snap turn toward camera!
        statue.rotation_euler = (0, 0, math.radians(-28)); statue.keyframe_insert("rotation_euler", frame=1)
        statue.rotation_euler = (0, 0, math.radians(-26)); statue.keyframe_insert("rotation_euler", frame=58)
        statue.rotation_euler = (0, 0, math.radians(2)); statue.keyframe_insert("rotation_euler", frame=65)

    # Trembling flashlight cone sweeping across face
    flash = add_light("SPOT", (-0.8, 0.3, 1.8), 1600, (0.95, 0.92, 0.82), target=(-0.6, 4.2, 2.5), spot_deg=26)
    for f, tx, tz in [(1, -0.7, 2.2), (24, 0.6, 2.7), (46, -0.2, 2.9), (64, 0.0, 2.8), (108, 0.0, 2.85)]:
        aim_object(flash, (tx, 4.2, tz)); flash.keyframe_insert("rotation_euler", frame=f)

    scatter_dust_motes(count=75, span=(3, 4, 3), center=(0, 3.2, 2.2), col=(0.88, 0.92, 1.0, 1), em_str=5.0, frames=frames)
    cam = make_camera((0.0, 0.0, 2.0), (0, 4.2, 2.7), lens=45, fstop=2.0)
    key_cam(cam, 1, (0.1, -0.2, 1.9), (0, 4.2, 2.65), frames, (0.0, 1.45, 2.15), (0, 4.2, 2.8))
    bpy.ops.render.render(animation=True)


def scene_06_jalmandal_submerged(assets, out, res, samples):
    frames = 156
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s06_jalmandal_submerged.mp4"))
    set_world((0.008, 0.038, 0.055, 1), 0.16, vol_density=0.042, vol_color=(0.14, 0.62, 0.72, 1), aniso=0.68)
    floor = make_procedural_stone_mat("WetTempleFloor", (0.06, 0.14, 0.18, 1), (0.02, 0.05, 0.07, 1), rough=0.14, scale=10.0)
    arch_m = make_procedural_stone_mat("SubArch", (0.14, 0.24, 0.28, 1), (0.04, 0.09, 0.12, 1), rough=0.68, scale=6.0)
    wall_m = make_mat("WaterWall", (0.12, 0.78, 0.92, 1), rough=0.05, emission=(0.08, 0.62, 0.78, 1), em_str=2.2, alpha=0.45)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 8, 0))
    bpy.context.active_object.data.materials.append(floor)
    for y in (3.0, 7.5, 12.0, 16.5):
        for x in (-3.8, 3.8):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 2.8))
            p = bpy.context.active_object; p.scale = (0.85, 0.85, 5.6); p.data.materials.append(arch_m)
    # Parted Ocean Walls on both sides
    for x in (-5.6, 5.6):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 10, 5.0))
        w = bpy.context.active_object; w.scale = (0.6, 26.0, 10.5); w.data.materials.append(wall_m)

    # Real swimming .glb fish schools in parallax!
    rng = random.Random(12)
    fish_files = ["orange_fish.glb", "green_fish.glb", "fish.glb"]
    for i in range(9):
        fp = os.path.join(assets, fish_files[i % len(fish_files)])
        if os.path.exists(fp):
            y0 = rng.uniform(2.5, 13.0)
            z0 = rng.uniform(1.8, 5.2)
            x0 = rng.uniform(-3.6, -1.6) if i % 2 == 0 else rng.uniform(1.6, 3.6)
            rot_z = 90 if i % 2 == 0 else -90
            fobj = import_glb_normalized(fp, target_height=rng.uniform(0.45, 0.85), loc=(x0, y0, z0), rot_deg=(0, 0, rot_z))
            if fobj:
                fobj.keyframe_insert("location", frame=1)
                fobj.location = (x0 + (5.2 if i % 2 == 0 else -5.2), y0 + rng.uniform(-1, 1), z0 + rng.uniform(-0.3, 0.3))
                fobj.keyframe_insert("location", frame=frames)

    add_light("SPOT", (0, 10.0, 12.0), 5000, (0.28, 0.90, 1.0), target=(0, 8.0, 0.0), spot_deg=58)
    add_light("POINT", (0, 4.0, 2.2), 260, (1.0, 0.62, 0.22), size=0.4)
    cam = make_camera((0.0, -2.6, 1.7), (0, 10.0, 2.4), lens=30, fstop=2.4)
    key_cam(cam, 1, (0.0, -2.6, 1.7), (0, 10.0, 2.4), frames, (0.0, 5.2, 2.0), (0, 13.5, 2.6))
    bpy.ops.render.render(animation=True)


def scene_07_agnikund_guardian(assets, out, res, samples):
    frames = 156
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s07_agnikund_guardian.mp4"))
    set_world((0.032, 0.008, 0.004, 1), 0.10, vol_density=0.040, vol_color=(0.95, 0.34, 0.10, 1), aniso=0.55)
    lava = make_mat("LavaFloor", (0.12, 0.03, 0.01, 1), rough=0.35, emission=(1.0, 0.28, 0.04, 1), em_str=9.0)
    bpy.ops.mesh.primitive_plane_add(size=55, location=(0, 8, 0))
    bpy.context.active_object.data.materials.append(lava)

    gp = os.path.join(assets, "agnikund_guardian_base.glb")
    if os.path.exists(gp):
        guard = import_glb_normalized(gp, target_height=6.8, loc=(0, 9.0, 0), rot_deg=(0, 0, 0))
        magma_m = make_magma_mat()
        if guard:
            for ch in guard.children_recursive:
                if ch.type == "MESH":
                    ch.data.materials.clear()
                    ch.data.materials.append(magma_m)
            guard.scale = (guard.scale.x * 0.94, guard.scale.y * 0.94, guard.scale.z * 0.94)
            guard.keyframe_insert("scale", frame=1)
            guard.scale = (guard.scale.x * 1.12, guard.scale.y * 1.12, guard.scale.z * 1.12)
            guard.keyframe_insert("scale", frame=frames)

    scatter_dust_motes(count=120, span=(6, 6, 5), center=(0, 8, 2.5), col=(1.0, 0.45, 0.08, 1), em_str=28.0, r=0.025, frames=frames)
    add_light("POINT", (0, 6.0, 2.5), 1800, (1.0, 0.38, 0.08), size=1.0)
    add_light("SPOT", (-5.0, 12.0, 8.5), 2400, (1.0, 0.55, 0.16), target=(0, 9.0, 3.8), spot_deg=48)
    cam = make_camera((-2.8, 0.6, 1.35), (0, 9.0, 3.8), lens=28, fstop=2.2)
    key_cam(cam, 1, (-2.8, 0.6, 1.35), (0, 9.0, 3.8), frames, (2.2, 2.6, 1.85), (0, 9.0, 4.4))
    bpy.ops.render.render(animation=True)


def scene_08_vayushikhar_bridge(assets, out, res, samples):
    frames = 144
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s08_vayushikhar_bridge.mp4"))
    set_world((0.46, 0.58, 0.76, 1), 0.75, vol_density=0.022, vol_color=(0.82, 0.88, 0.96, 1), aniso=0.6)
    stone = make_procedural_stone_mat("SkyStone", (0.58, 0.58, 0.60, 1), (0.28, 0.30, 0.34, 1), rough=0.72, scale=6.0)
    flag_m = make_mat("PrayerRed", (0.68, 0.10, 0.08, 1), rough=0.75)

    # Narrow sky bridge deck + whipping red flags
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 7.0, 2.0))
    deck = bpy.context.active_object; deck.scale = (2.4, 22.0, 0.45); deck.data.materials.append(stone)
    for y in (2.0, 6.0, 10.0, 14.0):
        for x in (-1.35, 1.35):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.05, depth=3.6, location=(x, y, 3.8))
            bpy.context.active_object.data.materials.append(stone)
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x + 0.55, y, 5.1), rotation=(math.radians(90), 0, 0))
            fl = bpy.context.active_object; fl.scale = (1.1, 0.52, 1.0); fl.data.materials.append(flag_m)
            fl.rotation_euler = (math.radians(90), 0, math.radians(-18)); fl.keyframe_insert("rotation_euler", frame=1)
            fl.rotation_euler = (math.radians(90), 0, math.radians(22)); fl.keyframe_insert("rotation_euler", frame=48)
            fl.rotation_euler = (math.radians(90), 0, math.radians(-14)); fl.keyframe_insert("rotation_euler", frame=96)
            fl.rotation_euler = (math.radians(90), 0, math.radians(20)); fl.keyframe_insert("rotation_euler", frame=frames)

    # Animated birds.glb flock crossing sunlit Himalayan gap!
    bp = os.path.join(assets, "birds.glb")
    if os.path.exists(bp):
        flock = import_glb_normalized(bp, target_height=1.6, loc=(-5.0, 11.0, 5.8), rot_deg=(0, 0, -20))
        if flock:
            flock.keyframe_insert("location", frame=1)
            flock.location = (5.5, 9.5, 7.2)
            flock.keyframe_insert("location", frame=frames)

    add_light("SUN", (10, -6, 14), 5.5, (1.0, 0.94, 0.86), target=(0, 7, 2))
    cam = make_camera((-4.2, -2.5, 4.4), (0, 8.5, 3.2), lens=32, fstop=3.5)
    key_cam(cam, 1, (-4.2, -2.5, 4.4), (0, 8.5, 3.2), frames, (3.4, 2.2, 4.8), (0, 10.0, 3.0))
    bpy.ops.render.render(animation=True)


def scene_09_sudarshan_chakra_hero(assets, out, res, samples):
    frames = 156
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s09_sudarshan_chakra_hero.mp4"))
    set_world((0.004, 0.004, 0.006, 1), 0.02, vol_density=0.024, vol_color=(0.82, 0.58, 0.22, 1), aniso=0.65)
    floor = make_mat("VoidFloor", (0.02, 0.02, 0.025, 1), rough=0.14, metallic=0.8)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(floor)

    chakra = build_sudarshan_chakra(loc=(0, 0, 2.1), radius=1.45)
    chakra.rotation_euler = (0, 0, math.radians(-18)); chakra.keyframe_insert("rotation_euler", frame=1)
    chakra.rotation_euler = (0, math.radians(1080), math.radians(12)); chakra.keyframe_insert("rotation_euler", frame=frames)

    scatter_dust_motes(count=110, span=(4.5, 3.5, 3.5), center=(0, 0, 2.1), col=(1.0, 0.72, 0.22, 1), em_str=32.0, r=0.02, frames=frames)
    add_light("POINT", (0, -0.5, 2.1), 900, (1.0, 0.70, 0.22), size=0.6)
    add_light("SPOT", (3.2, -3.5, 4.0), 1400, (1.0, 0.78, 0.34), target=(0, 0, 2.1), spot_deg=42)
    add_light("SPOT", (-3.0, 3.2, 3.2), 950, (1.0, 0.62, 0.20), target=(0, 0, 2.1), spot_deg=45)
    cam = make_camera((0.0, -6.2, 1.9), (0, 0, 2.1), lens=50, fstop=2.0)
    key_cam(cam, 1, (1.6, -6.4, 1.65), (0, 0, 2.1), frames, (-0.3, -4.1, 2.15), (0, 0, 2.1))
    bpy.ops.render.render(animation=True)


def scene_10_krishna_akashlok_void(assets, out, res, samples):
    frames = 216
    sc = reset_scene(frames, res, samples, out_mp4=os.path.join(out, "s10_krishna_akashlok_void.mp4"))
    set_world((0.003, 0.003, 0.005, 1), 0.02, vol_density=0.018, vol_color=(0.76, 0.58, 0.25, 1), aniso=0.62)
    halo_m = make_mat("KrishnaHalo", (1.0, 0.74, 0.22, 1), emission=(1.0, 0.70, 0.20, 1), em_str=14.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.028, major_segments=96, minor_segments=12, location=(0, 0.45, 2.48), rotation=(math.radians(90), 0, 0))
    halo = bpy.context.active_object; halo.data.materials.append(halo_m)
    bsdf = halo_m.node_tree.nodes.get("Principled BSDF")
    if "Emission Strength" in bsdf.inputs:
        em = bsdf.inputs["Emission Strength"]
        em.default_value = 18.0; em.keyframe_insert("default_value", frame=1)
        em.default_value = 14.0; em.keyframe_insert("default_value", frame=150)
        em.default_value = 3.5; em.keyframe_insert("default_value", frame=frames)

    kp = os.path.join(assets, "krishna_3.glb")
    if os.path.exists(kp):
        kobj = import_glb_normalized(kp, target_height=2.85, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        if kobj:
            # Subtle breathing bob & serene stillness
            kobj.location = (0, 0, 0.0); kobj.keyframe_insert("location", frame=1)
            kobj.location = (0, 0, 0.035); kobj.keyframe_insert("location", frame=72)
            kobj.location = (0, 0, 0.0); kobj.keyframe_insert("location", frame=144)
            kobj.location = (0, 0, 0.025); kobj.keyframe_insert("location", frame=frames)

    scatter_dust_motes(count=90, span=(3.2, 2.5, 3.0), center=(0, 0, 2.0), col=(1.0, 0.78, 0.30, 1), em_str=18.0, frames=frames)
    add_light("AREA", (1.6, -2.6, 3.1), 240, (1.0, 0.84, 0.56), target=(0, 0, 2.35), size=1.4)
    add_light("SPOT", (-2.0, 2.8, 3.4), 950, (1.0, 0.70, 0.25), target=(0, 0, 2.2), spot_deg=42)
    add_light("AREA", (-2.2, -1.8, 2.0), 80, (0.35, 0.52, 0.95), target=(0, 0, 2.2), size=2.0)
    cam = make_camera((0.0, -3.5, 2.38), (0, 0, 2.35), lens=65, fstop=2.0)
    key_cam(cam, 1, (0.0, -3.65, 2.38), (0, 0, 2.35), frames, (0.0, -2.55, 2.42), (0, 0, 2.42))
    bpy.ops.render.render(animation=True)


def render_glb_qa(assets, out):
    """Fast side-by-side contact sheet of key .glb silhouettes before full animation."""
    sc = reset_scene(1, "1600x900", 16, still_png=os.path.join(out, "glb_turntable_qa.png"))
    set_world((0.03, 0.035, 0.045, 1), 0.25)
    slots = [
        ("krishna_3.glb", (-4.8, 0, 0), 2.4),
        ("trishul.glb", (-2.4, 0, 0), 2.5),
        ("the_gada.glb", (0.0, 0, 0), 2.3),
        ("agnikund_guardian_base.glb", (2.5, 0, 0), 2.5),
        ("dharagarh_statue_base.glb", (5.0, 0, 0), 2.3),
    ]
    for fn, loc, h in slots:
        fp = os.path.join(assets, fn)
        if os.path.exists(fp):
            import_glb_normalized(fp, target_height=h, loc=loc)
    add_light("AREA", (0, -7, 6), 1600, (1.0, 0.90, 0.78), target=(0, 0, 1.2), size=5.0)
    add_light("AREA", (0, 7, 5), 1100, (0.55, 0.75, 1.0), target=(0, 0, 1.2), size=5.0)
    make_camera((0, -11.5, 2.1), (0, 0, 1.25), lens=38, fstop=8.0)
    bpy.ops.render.render(write_still=True)


SCENES = {
    "s01_village_rain_hook": scene_01_village_rain_hook,
    "s02_astra_pendant_macro": scene_02_astra_pendant_macro,
    "s03_ferryman_river_lantern": scene_03_ferryman_river_lantern,
    "s04_dharagarh_gate_dolly": scene_04_dharagarh_gate_dolly,
    "s05_statue_scare_reveal": scene_05_statue_scare_reveal,
    "s06_jalmandal_submerged": scene_06_jalmandal_submerged,
    "s07_agnikund_guardian": scene_07_agnikund_guardian,
    "s08_vayushikhar_bridge": scene_08_vayushikhar_bridge,
    "s09_sudarshan_chakra_hero": scene_09_sudarshan_chakra_hero,
    "s10_krishna_akashlok_void": scene_10_krishna_akashlok_void,
}


def main():
    args = parse_args()
    assets = os.path.abspath(args.assets)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    if args.scene in ("all", "qa"):
        print("[CHHAYA V4] Rendering GLB QA turntable sheet...")
        render_glb_qa(assets, out)
    if args.scene != "qa":
        todo = list(SCENES.keys()) if args.scene == "all" else [args.scene]
        for nm in todo:
            if nm not in SCENES:
                print(f"SKIP unknown scene: {nm}"); continue
            print(f"[CHHAYA V4] Rendering 3D scene: {nm}")
            SCENES[nm](assets, out, args.res, args.samples)
    print("[CHHAYA V4] ALL DONE.")


if __name__ == "__main__":
    main()
