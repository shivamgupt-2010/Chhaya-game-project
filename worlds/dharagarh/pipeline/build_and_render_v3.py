#!/usr/bin/env python3
"""Dharagarh V3 — Ghost-of-Tsushima-Inspired Cycles Builder & True Optical Renderer.

Major leap over V2.4:
  1. REAL CC0 2K PBR photo scans from Poly Haven (mossy_stone_wall, mossy_sandstone,
     japanese_stone_wall, cliff_side, forest_floor, leafy_grass, ganges_river_pebbles,
     roof_slates_03, mossy_cobblestone) + real 2K misty mountain HDRIs!
  2. TRUE SMOOTH CURVED & BEVELED hero architecture (ZERO stepped Minecraft blocks!):
     - stone_bridge_v3: 32-segment curved barrel-arch vaults, radial beveled voussoirs,
       chamfered cutwater piers, carved stringcourse & parapet lanterns, enterable deck!
     - maheshwar_temple_v3: Smooth parabolic lofted Nagara shikhara + corner urushringas,
       ribbed amalaka & kalasha finial, octagonal beveled pillars, sloped slate chhajja eaves!
     - fortress_v3: Sloping battered curtain walls, round conical-roof bastion turrets,
       arched gateway vault, grand pillared Archive Keep, mossy cobblestone courtyard!
  3. DENSE, LUSH MULTI-LAYERED VEGETATION (~10,000+ real photogrammetry instances!):
     - pine_tree_01, fir_tree_01, pine_sapling_medium, fir_sapling_medium, island_tree_01
     - fern_02, grass_medium_01, shrub_02, rock_moss_set_01, boulder_01
     - Real subsurface translucency on foliage cards so golden sunlight glows through canopies!
  4. TRUE OPTICAL WATER (Snell IOR=1.333 refraction, Fresnel reflection, Transparent Shadow Rays)
     revealing REAL Indian ganges_river_pebbles beneath Shivkund Lake & the Stone Bridge river!
"""
import argparse
import glob
import json
import math
import os
import random
import sys


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--cc0", required=True)
    ap.add_argument("--tierb", default="")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--export-glb-dir", default="")
    ap.add_argument("--w", type=int, default=1920)
    ap.add_argument("--h", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--shots", default="lake,bridge,temple,fortress,aerial")
    return ap.parse_args(argv)


# ---------------------------------------------------------------------------
# Heightmap sampler (exact single-source Dharagarh V2 1.2x1.2 km terrain!)
# ---------------------------------------------------------------------------
class TerrainSampler:
    def __init__(self, world_dir: str):
        import numpy as np
        hm_p = os.path.join(world_dir, "assets", "maps", "dharagarh_v2_heightmap_512.npy")
        self.h = np.load(hm_p).astype("float32")
        self.res = self.h.shape[0]

    def y_at(self, x: float, z_godot: float) -> float:
        u = max(0.0, min(self.res - 1.001, (x + 600.0) / 1200.0 * (self.res - 1)))
        v = max(0.0, min(self.res - 1.001, (z_godot + 600.0) / 1200.0 * (self.res - 1)))
        i, j = int(u), int(v)
        fu, fv = u - i, v - j
        a, b = self.h[j, i], self.h[j, i + 1]
        c, d = self.h[j + 1, i], self.h[j + 1, i + 1]
        return float((a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv)

    def slope_at(self, x: float, z_godot: float) -> float:
        eps = 2.0
        dx = (self.y_at(x + eps, z_godot) - self.y_at(x - eps, z_godot)) / (2 * eps)
        dz = (self.y_at(x, z_godot + eps) - self.y_at(x, z_godot - eps)) / (2 * eps)
        return math.sqrt(dx * dx + dz * dz)


# ---------------------------------------------------------------------------
# CC0 2K PBR Material Builder (Box-Projected Triplanar, ZERO UV Stretching!)
# ---------------------------------------------------------------------------
def _find_tex(cc0_dir: str, name: str, slot: str):
    for ext in ("jpg", "png"):
        p = os.path.join(cc0_dir, "textures", name, f"{slot}.{ext}")
        if os.path.exists(p):
            return p
    return None


def apply_world_box_uv(obj, uv_per_meter=0.25):
    """Pure bmesh axis-aligned world-space box UV projection (zero mode-switch risk!).
    Creates valid UVMap tangents so Poly Haven 2K nor_gl NormalMaps align pixel-for-pixel
    with Diffuse & Roughness across every curved arch, bastion, pillar, wall & slate roof."""
    import bmesh
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.verify()
    off = obj.location
    for f in bm.faces:
        wn = f.normal
        ax, ay, az = abs(wn.x), abs(wn.y), abs(wn.z)
        for lp in f.loops:
            wp = lp.vert.co + off
            if ax >= ay and ax >= az:
                u, v = wp.y * uv_per_meter, wp.z * uv_per_meter
            elif ay >= az:
                u, v = wp.x * uv_per_meter, wp.z * uv_per_meter
            else:
                u, v = wp.x * uv_per_meter, wp.y * uv_per_meter
            lp[uv_layer].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    me.update()


def make_cc0_box_mat(bpy, cc0_dir: str, tex_name: str, scale=0.28, tint=(1.0, 1.0, 1.0),
                     rough_mult=1.08, bump_str=0.65, ao_fac=0.72, blend=0.35,
                     moss_amt=0.45, spec_lvl=0.28):
    """V4.3 Crisp Chiseled Matte PBR Shader (ZERO plastic sheen + razor-sharp 2K stone!):
      - Aligned UVMap coordinates (via apply_world_box_uv) so Diffuse, Roughness & nor_gl
        NormalMap align 100% pixel-for-pixel with valid tangents on EVERY architecture!
      - Realistic low dielectric Specular IOR Level (0.26-0.34) + matte rough floor [0.62, 0.98]
      - Macro patch breakup + vertical rain streaks + upward velvet moss + crevice AO + edge wear!
    """
    mat = bpy.data.materials.new(name=f"CC0_{tex_name}_{scale:.2f}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Use real UVMap (populated in true world meters by apply_world_box_uv) scaled cleanly!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    uv_rel = scale / 0.25
    mp.inputs["Scale"].default_value = (uv_rel, uv_rel, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    diff_p = _find_tex(cc0_dir, tex_name, "Diffuse")
    nor_p = _find_tex(cc0_dir, tex_name, "nor_gl")
    rough_p = _find_tex(cc0_dir, tex_name, "Rough")
    arm_p = _find_tex(cc0_dir, tex_name, "arm")

    def img_node(path, colorspace):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        n.image.colorspace_settings.name = colorspace
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    # 1. Macro weathering noise (kills repeating tile patterns & clean-toy look!)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.085
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    # 2. Vertical rain streaks / soot staining running down walls!
    mp_st = nt.nodes.new("ShaderNodeMapping")
    mp_st.inputs["Scale"].default_value = (0.45, 0.45, 0.06)
    nt.links.new(geom.outputs["Position"], mp_st.inputs["Vector"])
    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.6
    n_streak.inputs["Detail"].default_value = 4.0
    nt.links.new(mp_st.outputs["Vector"], n_streak.inputs["Vector"])

    streak_mr = nt.nodes.new("ShaderNodeMapRange")
    streak_mr.clamp = True
    streak_mr.inputs["From Min"].default_value = 0.46
    streak_mr.inputs["From Max"].default_value = 0.76
    streak_mr.inputs["To Min"].default_value = 0.0
    streak_mr.inputs["To Max"].default_value = 0.34
    nt.links.new(n_streak.outputs["Fac"], streak_mr.inputs["Value"])

    # 3. Base Diffuse * tint * macro variation * rain streaks * crevice AO * upward moss!
    src_col = None
    if diff_p:
        dn = img_node(diff_p, "sRGB")
        src_col = dn.outputs["Color"]

        if tint != (1.0, 1.0, 1.0):
            tm = nt.nodes.new("ShaderNodeMix")
            tm.data_type = "RGBA"
            tm.blend_type = "MULTIPLY"
            tm.inputs[0].default_value = 1.0
            tm.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
            nt.links.new(src_col, tm.inputs[6])
            src_col = tm.outputs[2]

        # Macro patch darkening/warming (kills uniform plastic wrap!)
        mac_mr = nt.nodes.new("ShaderNodeMapRange")
        mac_mr.clamp = True
        mac_mr.inputs["From Min"].default_value = 0.25
        mac_mr.inputs["From Max"].default_value = 0.78
        mac_mr.inputs["To Min"].default_value = 0.70
        mac_mr.inputs["To Max"].default_value = 1.08
        nt.links.new(n_macro.outputs["Fac"], mac_mr.inputs["Value"])
        mm = nt.nodes.new("ShaderNodeMix")
        mm.data_type = "RGBA"
        mm.blend_type = "MULTIPLY"
        mm.inputs[0].default_value = 0.80
        nt.links.new(src_col, mm.inputs[6])
        nt.links.new(mac_mr.outputs["Result"], mm.inputs[7])
        src_col = mm.outputs[2]

        # Vertical damp rain streaks (only on vertical faces!)
        vert_mask = nt.nodes.new("ShaderNodeMapRange")
        vert_mask.clamp = True
        vert_mask.inputs["From Min"].default_value = 0.45
        vert_mask.inputs["From Max"].default_value = 0.85
        vert_mask.inputs["To Min"].default_value = 1.0
        vert_mask.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_n.outputs["Z"], vert_mask.inputs["Value"])
        st_fac = nt.nodes.new("ShaderNodeMath")
        st_fac.operation = "MULTIPLY"
        nt.links.new(streak_mr.outputs["Result"], st_fac.inputs[0])
        nt.links.new(vert_mask.outputs["Result"], st_fac.inputs[1])
        st_mix = nt.nodes.new("ShaderNodeMix")
        st_mix.data_type = "RGBA"
        st_mix.blend_type = "MULTIPLY"
        nt.links.new(st_fac.outputs["Value"], st_mix.inputs[0])
        st_mix.inputs[7].default_value = (0.34, 0.36, 0.30, 1.0)
        nt.links.new(src_col, st_mix.inputs[6])
        src_col = st_mix.outputs[2]

        # Upward-facing velvety moss blanket on ledges, merlons & slate roofs!
        up_mr = nt.nodes.new("ShaderNodeMapRange")
        up_mr.clamp = True
        up_mr.inputs["From Min"].default_value = 0.52
        up_mr.inputs["From Max"].default_value = 0.88
        nt.links.new(sep_n.outputs["Z"], up_mr.inputs["Value"])
        ms_mul = nt.nodes.new("ShaderNodeMath")
        ms_mul.operation = "MULTIPLY"
        nt.links.new(up_mr.outputs["Result"], ms_mul.inputs[0])
        nt.links.new(n_macro.outputs["Fac"], ms_mul.inputs[1])
        ms_sc = nt.nodes.new("ShaderNodeMath")
        ms_sc.operation = "MULTIPLY"
        ms_sc.use_clamp = True
        ms_sc.inputs[1].default_value = moss_amt * 1.35
        nt.links.new(ms_mul.outputs["Value"], ms_sc.inputs[0])
        ms_mix = nt.nodes.new("ShaderNodeMix")
        ms_mix.data_type = "RGBA"
        nt.links.new(ms_sc.outputs["Value"], ms_mix.inputs[0])
        ms_mix.inputs[7].default_value = (0.095, 0.175, 0.062, 1.0)
        nt.links.new(src_col, ms_mix.inputs[6])
        src_col = ms_mix.outputs[2]

        # Deep crevice ambient occlusion (seats arches, voussoirs & wall corners!)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 5.0
        aom = nt.nodes.new("ShaderNodeMix")
        aom.data_type = "RGBA"
        aom.blend_type = "MULTIPLY"
        aom.inputs[0].default_value = ao_fac
        nt.links.new(src_col, aom.inputs[6])
        nt.links.new(ao.outputs["Color"], aom.inputs[7])
        src_col = aom.outputs[2]

        # Subtle chiseled stone edge wear
        pt_mr = nt.nodes.new("ShaderNodeMapRange")
        pt_mr.clamp = True
        pt_mr.inputs["From Min"].default_value = 0.51
        pt_mr.inputs["From Max"].default_value = 0.62
        pt_mr.inputs["To Min"].default_value = 0.0
        pt_mr.inputs["To Max"].default_value = 0.22
        nt.links.new(geom.outputs["Pointiness"], pt_mr.inputs["Value"])
        ew_mix = nt.nodes.new("ShaderNodeMix")
        ew_mix.data_type = "RGBA"
        ew_mix.blend_type = "MIX"
        nt.links.new(pt_mr.outputs["Result"], ew_mix.inputs[0])
        ew_mix.inputs[7].default_value = (0.56, 0.53, 0.45, 1.0)
        nt.links.new(src_col, ew_mix.inputs[6])
        nt.links.new(ew_mix.outputs[2], bsdf.inputs["Base Color"])

    # 4. Matte weathered Roughness floor (kills glossy plastic toy sheen!)
    r_raw = None
    if rough_p:
        r_raw = img_node(rough_p, "Non-Color").outputs["Color"]
    elif arm_p:
        an = img_node(arm_p, "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(an.outputs["Color"], sep.inputs["Color"])
        r_raw = sep.outputs["Green"]
    if r_raw is not None:
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.clamp = True
        rm.inputs["From Min"].default_value = 0.0
        rm.inputs["From Max"].default_value = 1.0
        rm.inputs["To Min"].default_value = min(0.90, 0.56 * rough_mult)
        rm.inputs["To Max"].default_value = 0.98
        nt.links.new(r_raw, rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.88

    # 5. CRISP REAL 2K nor_gl NormalMap (valid UV tangents via apply_world_box_uv!)
    if nor_p:
        nn = img_node(nor_p, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = min(2.2, bump_str * 2.4)
        nt.links.new(nn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec_lvl
    return mat


def make_terrain_cc0_mat(bpy, cc0_dir: str):
    """Real 2K CC0 PBR terrain: lush forest_floor + leafy_grass valleys, cliff_side crags, ganges_river_pebbles bed!"""
    mat = bpy.data.materials.new("DharagarhV3_TerrainCC0")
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

    def load_box(tex_name, slot, scale, cs):
        p = _find_tex(cc0_dir, tex_name, slot)
        if not p:
            return None
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = cs
        n.projection = "BOX"
        n.projection_blend = 0.35
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    g_col = load_box("leafy_grass", "Diffuse", 0.085, "sRGB")
    f_col = load_box("forest_floor", "Diffuse", 0.075, "sRGB")
    c_col = load_box("cliff_side", "Diffuse", 0.048, "sRGB")
    p_col = load_box("ganges_river_pebbles", "Diffuse", 0.14, "sRGB")
    c_nor = load_box("cliff_side", "nor_gl", 0.048, "Non-Color")
    g_nor = load_box("forest_floor", "nor_gl", 0.075, "Non-Color")

    # Macro patch breakup between leafy green meadow & mossy dark forest floor
    noi = nt.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 0.022
    noi.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], noi.inputs["Vector"])

    veg_mix = nt.nodes.new("ShaderNodeMix")
    veg_mix.data_type = "RGBA"
    nt.links.new(noi.outputs["Fac"], veg_mix.inputs[0])
    nt.links.new(g_col.outputs["Color"], veg_mix.inputs[6])
    nt.links.new(f_col.outputs["Color"], veg_mix.inputs[7])

    # Slope mask: steep cliffs -> real cliff_side photo texture!
    slope = nt.nodes.new("ShaderNodeMapRange")
    slope.clamp = True
    slope.inputs["From Min"].default_value = 0.56
    slope.inputs["From Max"].default_value = 0.80
    nt.links.new(sep_n.outputs["Z"], slope.inputs["Value"])

    # Lush cool emerald green meadow & mossy dark-pine forest floor (Ghost of Tsushima vibrancy!)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = 0.56
    hsv.inputs["Saturation"].default_value = 1.48
    hsv.inputs["Value"].default_value = 0.92
    nt.links.new(veg_mix.outputs[2], hsv.inputs["Color"])

    moss_tint = nt.nodes.new("ShaderNodeMix")
    moss_tint.data_type = "RGBA"
    moss_tint.blend_type = "MIX"
    moss_tint.inputs[0].default_value = 0.42
    moss_tint.inputs[7].default_value = (0.055, 0.165, 0.048, 1.0)
    nt.links.new(hsv.outputs["Color"], moss_tint.inputs[6])

    land_mix = nt.nodes.new("ShaderNodeMix")
    land_mix.data_type = "RGBA"
    nt.links.new(slope.outputs["Result"], land_mix.inputs[0])
    nt.links.new(c_col.outputs["Color"], land_mix.inputs[6])
    nt.links.new(moss_tint.outputs[2], land_mix.inputs[7])

    # Submerged pebble bed around rivers/lake (Z < 196m or Shivkund Lake rim < 344m!)
    bed_mask = nt.nodes.new("ShaderNodeMapRange")
    bed_mask.clamp = True
    bed_mask.inputs["From Min"].default_value = 186.0
    bed_mask.inputs["From Max"].default_value = 200.0
    nt.links.new(sep_p.outputs["Z"], bed_mask.inputs["Value"])

    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    nt.links.new(bed_mask.outputs["Result"], final_col.inputs[0])
    nt.links.new(p_col.outputs["Color"], final_col.inputs[6])
    nt.links.new(land_mix.outputs[2], final_col.inputs[7])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 10.0
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs[0].default_value = 0.52
    nt.links.new(final_col.outputs[2], ao_mix.inputs[6])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    # Blend cliff & forest floor true world-space Bump relief (zero UV tangent breakage!)
    t_lum = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(final_col.outputs[2], t_lum.inputs["Color"])
    t_noi = nt.nodes.new("ShaderNodeTexNoise")
    t_noi.inputs["Scale"].default_value = 0.045
    t_noi.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], t_noi.inputs["Vector"])
    t_h = nt.nodes.new("ShaderNodeMath")
    t_h.operation = "MULTIPLY_ADD"
    t_h.inputs[1].default_value = 0.65
    nt.links.new(t_lum.outputs["Val"], t_h.inputs[0])
    nt.links.new(t_noi.outputs["Fac"], t_h.inputs[2])
    nm = nt.nodes.new("ShaderNodeBump")
    nm.inputs["Strength"].default_value = 0.85
    nm.inputs["Distance"].default_value = 0.45
    nt.links.new(t_h.outputs["Value"], nm.inputs["Height"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24

    # Glossy wet riverbed vs matte moss
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.clamp = True
    rm.inputs["To Min"].default_value = 0.25
    rm.inputs["To Max"].default_value = 0.88
    nt.links.new(bed_mask.outputs["Result"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def make_optical_water_mat(bpy, is_fall=False):
    mat = bpy.data.materials.new("V3_OpticalWater" + ("_Fall" if is_fall else ""))
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if is_fall:
        # Procedural foaming cascade streaks (kills flat grey ribbon look on Eternal Falls!)
        geom_f = nt.nodes.new("ShaderNodeNewGeometry")
        mp_f = nt.nodes.new("ShaderNodeMapping")
        mp_f.inputs["Scale"].default_value = (0.38, 0.38, 0.035)
        nt.links.new(geom_f.outputs["Position"], mp_f.inputs["Vector"])
        fn = nt.nodes.new("ShaderNodeTexNoise")
        fn.inputs["Scale"].default_value = 2.4
        fn.inputs["Detail"].default_value = 7.0
        fn.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp_f.outputs["Vector"], fn.inputs["Vector"])
        fr = nt.nodes.new("ShaderNodeMapRange")
        fr.clamp = True
        fr.inputs["From Min"].default_value = 0.36
        fr.inputs["From Max"].default_value = 0.72
        nt.links.new(fn.outputs["Fac"], fr.inputs["Value"])
        fmix = nt.nodes.new("ShaderNodeMix")
        fmix.data_type = "RGBA"
        nt.links.new(fr.outputs["Result"], fmix.inputs[0])
        fmix.inputs[6].default_value = (0.28, 0.50, 0.62, 1.0)
        fmix.inputs[7].default_value = (0.94, 0.98, 1.00, 1.0)
        nt.links.new(fmix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.16
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.38
        if "Emission Color" in bsdf.inputs:
            nt.links.new(fmix.outputs[2], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.45
        fb = nt.nodes.new("ShaderNodeBump")
        fb.inputs["Strength"].default_value = 0.55
        fb.inputs["Distance"].default_value = 0.35
        nt.links.new(fn.outputs["Fac"], fb.inputs["Height"])
        nt.links.new(fb.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.68, 0.92, 0.95, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.018
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.333
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 1.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.65
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.45
            bsdf.inputs["Coat Roughness"].default_value = 0.01

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        w1 = nt.nodes.new("ShaderNodeTexNoise")
        w1.inputs["Scale"].default_value = 0.24
        w1.inputs["Detail"].default_value = 5.0
        w1.inputs["Roughness"].default_value = 0.42
        nt.links.new(geom.outputs["Position"], w1.inputs["Vector"])
        w2 = nt.nodes.new("ShaderNodeTexNoise")
        w2.inputs["Scale"].default_value = 1.4
        w2.inputs["Detail"].default_value = 7.0
        nt.links.new(geom.outputs["Position"], w2.inputs["Vector"])
        wm = nt.nodes.new("ShaderNodeMath")
        wm.operation = "MULTIPLY_ADD"
        wm.inputs[1].default_value = 0.32
        nt.links.new(w2.outputs["Fac"], wm.inputs[0])
        nt.links.new(w1.outputs["Fac"], wm.inputs[2])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.14
        bp.inputs["Distance"].default_value = 0.06
        nt.links.new(wm.outputs["Value"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.78, 0.95, 0.97, 1.0)
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Smooth Curved & Beveled Hero Architecture Builders (ZERO blocky boxes!)
# ---------------------------------------------------------------------------
def _bevel_and_assign(bpy, bm, name, mat, smooth=False, bev_w=0.14, col=None):
    import bmesh
    if bev_w > 0.0:
        edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > 0.45]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bev_w, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def _add_box(bm, cx, cy, cz, sx, sy, sz):
    import bmesh
    from mathutils import Matrix
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def build_stone_bridge_v3(bpy, mat_wall, mat_trim, mat_dark, origin=(205.0, 20.0, 0.0)):
    """True smooth 32-segment twin barrel-arch stone gorge bridge (Blender Z-up!)."""
    import bmesh
    from mathutils import Matrix
    col = bpy.data.collections.new("StoneBridgeV3")
    bpy.context.scene.collection.children.link(col)
    deck_z = 248.0
    foot_z = 182.0
    spring_z = 226.0
    half_y = 7.2
    arch_r = 12.2
    segs = 32

    # 1. Spandrel wall + smooth arched soffit extruded along X (twin arches centered at -15.5, +15.5)
    bm = bmesh.new()
    for cx in (-15.5, 15.5):
        # Build smooth barrel vault arch ring + spandrel masonry above each arch segment!
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            x0, z0 = cx - math.cos(a0) * arch_r, spring_z + math.sin(a0) * (arch_r * 1.15)
            x1, z1 = cx - math.cos(a1) * arch_r, spring_z + math.sin(a1) * (arch_r * 1.15)
            top_z = deck_z - 1.6
            # Quad spandrel fill extruded [-half_y, +half_y]
            v = [
                bm.verts.new((x0, -half_y, z0)), bm.verts.new((x1, -half_y, z1)),
                bm.verts.new((x1, -half_y, top_z)), bm.verts.new((x0, -half_y, top_z)),
                bm.verts.new((x0, half_y, z0)), bm.verts.new((x1, half_y, z1)),
                bm.verts.new((x1, half_y, top_z)), bm.verts.new((x0, half_y, top_z)),
            ]
            bm.faces.new((v[0], v[1], v[2], v[3]))
            bm.faces.new((v[7], v[6], v[5], v[4]))
            bm.faces.new((v[0], v[4], v[5], v[1]))  # smooth curved underside vault!
            bm.faces.new((v[3], v[2], v[6], v[7]))
            bm.faces.new((v[0], v[3], v[7], v[4]))
            bm.faces.new((v[1], v[5], v[6], v[2]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
    # Seal solid masonry spandrel piers directly above center pier (x=0) & outer abutments (x=+/-32)
    top_z = deck_z - 1.5
    sp_h = top_z - (spring_z - 1.2)
    sp_cz = (spring_z - 1.2) + sp_h * 0.5
    _add_box(bm, 0.0, 0.0, sp_cz, 7.6, half_y * 2.0, sp_h)
    _add_box(bm, -33.2, 0.0, sp_cz, 12.2, half_y * 2.0, sp_h)
    _add_box(bm, 33.2, 0.0, sp_cz, 12.2, half_y * 2.0, sp_h)
    spandrel = _bevel_and_assign(bpy, bm, "Bridge_SpandrelVault", mat_wall, smooth=False, bev_w=0.08, col=col)

    # 2. Radially oriented, smooth-beveled voussoir arch stones on both facades!
    bm_v = bmesh.new()
    for cx in (-15.5, 15.5):
        for k in range(21):
            a = math.pi * (k + 0.5) / 21
            is_key = (k == 10)
            r_in = arch_r - 0.15
            vx = cx - math.cos(a) * (r_in + 0.95)
            vz = spring_z + math.sin(a) * ((r_in + 0.95) * 1.15)
            ang = math.atan2(math.cos(a) * 1.15, math.sin(a))
            vw = 2.6 if is_key else 1.85
            vh = 3.2 if is_key else 2.15
            vd = half_y * 2 + (0.95 if is_key else 0.52)
            mat_m = Matrix.Translation((vx, 0.0, vz)) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Diagonal((vw, vd, vh, 1.0))
            bmesh.ops.create_cube(bm_v, size=1.0, matrix=mat_m)
    _bevel_and_assign(bpy, bm_v, "Bridge_Voussoirs", mat_trim, smooth=False, bev_w=0.14, col=col)

    # 3. Three tapered monumental piers with pointed cutwater prows into the river!
    bm_p = bmesh.new()
    for px in (-30.5, 0.0, 30.5):
        ph = spring_z - foot_z + 2.0
        _add_box(bm_p, px, 0.0, foot_z + ph * 0.5, 6.8, half_y * 2.05, ph)
        # Flared submerged plinth
        _add_box(bm_p, px, 0.0, foot_z + 9.0, 9.6, half_y * 2.45, 18.0)
        # Pointed triangular cutwaters upstream & downstream
        for sy in (-1, 1):
            cy = sy * (half_y + 2.0)
            m_tri = Matrix.Translation((px, cy, foot_z + ph * 0.48)) @ Matrix.Rotation(math.pi * 0.25, 4, "Z") @ Matrix.Diagonal((5.2, 5.2, ph * 0.96, 1.0))
            bmesh.ops.create_cube(bm_p, size=1.0, matrix=m_tri)
    # Deep cliff abutments
    for sx in (-1, 1):
        _add_box(bm_p, sx * 52.0, 0.0, (deck_z + foot_z) * 0.5, 22.0, half_y * 2.4, deck_z - foot_z)
    _bevel_and_assign(bpy, bm_p, "Bridge_PiersCutwaters", mat_wall, smooth=False, bev_w=0.22, col=col)

    # 4. Walkable road deck + projecting corbeled cornice + carved balustrades & lanterns
    bm_d = bmesh.new()
    _add_box(bm_d, 0.0, 0.0, deck_z - 0.85, 118.0, half_y * 2.02, 1.8)
    _add_box(bm_d, 0.0, 0.0, deck_z - 2.0, 118.0, half_y * 2.24, 0.9)
    for sy in (-1, 1):
        py = sy * (half_y - 0.55)
        _add_box(bm_d, 0.0, py, deck_z + 0.72, 114.0, 0.9, 1.45)
        _add_box(bm_d, 0.0, py, deck_z + 1.56, 114.0, 1.25, 0.34)
        for px in range(-48, 49, 16):
            _add_box(bm_d, px, py, deck_z + 1.15, 1.55, 1.55, 2.3)
            _add_box(bm_d, px, py, deck_z + 2.45, 2.0, 2.0, 0.38)
    _bevel_and_assign(bpy, bm_d, "Bridge_DeckParapet", mat_trim, smooth=False, bev_w=0.10, col=col)

    # Glowing temple braziers on major pier bollards
    bm_f = bmesh.new()
    mat_glow = bpy.data.materials.new("BrazierFlameV3")
    mat_glow.use_nodes = True
    bsdf = mat_glow.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.65, 0.2, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.14, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.0
    for px in (-30.5, 0.0, 30.5):
        for sy in (-1, 1):
            m_b = Matrix.Translation((px, sy * (half_y - 0.55), deck_z + 3.15))
            bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=0.45, matrix=m_b)
    _bevel_and_assign(bpy, bm_f, "Bridge_Braziers", mat_glow, smooth=True, bev_w=0.0, col=col)

    for ob in col.objects:
        ob.location = origin
    return col


def build_maheshwar_temple_v3(bpy, mat_wall, mat_trim, mat_slate, origin=(85.0, 360.0, 370.0)):
    """True parabolic curved lofted Nagara shikhara + corner urushringas + octagonal pillars + chhajja eaves!"""
    import bmesh
    from mathutils import Matrix
    col = bpy.data.collections.new("MaheshwarTempleV3")
    bpy.context.scene.collection.children.link(col)

    # 1. Deep battered retaining foundation + stepped jagati plinth with mouldings
    bm = bmesh.new()
    _add_box(bm, 0, 0, -9.0, 36.0, 42.0, 18.0)
    _add_box(bm, 0, 0, 1.0, 33.0, 39.0, 2.2)
    _add_box(bm, 0, 0, 2.5, 31.2, 37.2, 0.9)
    # Hollow sanctum walls (open south entrance doorway facing -Y in Blender!)
    _add_box(bm, 0, 8.5, 8.2, 19.0, 1.6, 11.2)
    _add_box(bm, -8.8, 0.0, 8.2, 1.6, 18.4, 11.2)
    _add_box(bm, 8.8, 0.0, 8.2, 1.6, 18.4, 11.2)
    _add_box(bm, -5.8, -8.5, 8.2, 7.6, 1.6, 11.2)
    _add_box(bm, 5.8, -8.5, 8.2, 7.6, 1.6, 11.2)
    _add_box(bm, 0, -8.5, 11.6, 4.4, 1.6, 4.4)
    _add_box(bm, 0, 0.0, 14.0, 21.0, 20.0, 1.2)
    _bevel_and_assign(bpy, bm, "Temple_JagatiSanctum", mat_wall, smooth=False, bev_w=0.16, col=col)

    # 2. Smooth parabolic curved Nagara Shikhara tower (24 lofted ratha rings!) + 4 corner urushringas
    def _add_nagara_spire(target_bm, cx, cy, z0, base_r, h, rings=24):
        prev_ring = None
        for ri in range(rings + 1):
            t = ri / rings
            # Iconic Rekha-prasada parabolic curve + subtle horizontal bhumi ribs!
            curve = math.pow(1.0 - t * 0.86, 0.62)
            rib = 1.0 + 0.045 * math.sin(t * math.pi * 24.0)
            rad = base_r * curve * rib
            z = z0 + t * h
            # Cross-shaped ratha (20-point stepped star outline!)
            pts = []
            for k in range(20):
                ang = 2.0 * math.pi * k / 20.0
                r_mod = 1.0 + 0.14 * (1.0 if abs(math.cos(ang * 2)) > 0.72 else -0.45)
                pts.append(target_bm.verts.new((cx + math.cos(ang) * rad * r_mod, cy + math.sin(ang) * rad * r_mod, z)))
            if prev_ring is not None:
                for k in range(20):
                    kn = (k + 1) % 20
                    target_bm.faces.new((prev_ring[k], prev_ring[kn], pts[kn], pts[k]))
            prev_ring = pts
        target_bm.faces.new(prev_ring)

    bm_s = bmesh.new()
    _add_nagara_spire(bm_s, 0.0, 0.5, 14.5, 9.6, 26.5, rings=28)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_nagara_spire(bm_s, sx * 7.2, 0.5 + sy * 7.0, 14.5, 3.2, 11.2, rings=14)
    # Ribbed Amalaka stone disc + Kalasha lotus finial!
    bmesh.ops.create_cone(bm_s, cap_ends=True, segments=28, radius1=3.2, radius2=2.8, depth=1.6,
                          matrix=Matrix.Translation((0.0, 0.5, 41.6)))
    bmesh.ops.create_uvsphere(bm_s, u_segments=20, v_segments=12, radius=1.25,
                              matrix=Matrix.Translation((0.0, 0.5, 43.4)) @ Matrix.Diagonal((1.0, 1.0, 1.6, 1.0)))
    _bevel_and_assign(bpy, bm_s, "Temple_NagaraShikhara", mat_trim, smooth=False, bev_w=0.0, col=col)

    # 3. Sloped overhanging chhajja eaves + carved octagonal mandapa pillars
    bm_e = bmesh.new()
    for sx in (-1, 1):
        m_e = Matrix.Translation((sx * 10.6, 0.0, 13.0)) @ Matrix.Rotation(math.radians(-22 * sx), 4, "Y") @ Matrix.Diagonal((3.6, 22.8, 0.45, 1.0))
        bmesh.ops.create_cube(bm_e, size=1.0, matrix=m_e)
    for sy in (-1, 1):
        m_e = Matrix.Translation((0.0, sy * 10.2 - (3.5 if sy < 0 else 0), 13.0)) @ Matrix.Rotation(math.radians(22 * sy), 4, "X") @ Matrix.Diagonal((23.0, 3.8, 0.45, 1.0))
        bmesh.ops.create_cube(bm_e, size=1.0, matrix=m_e)
    _bevel_and_assign(bpy, bm_e, "Temple_SlateEaves", mat_slate, smooth=False, bev_w=0.06, col=col)

    bm_c = bmesh.new()
    for px in (-6.8, -2.6, 2.6, 6.8):
        bmesh.ops.create_cone(bm_c, cap_ends=True, segments=8, radius1=0.68, radius2=0.56, depth=9.8,
                              matrix=Matrix.Translation((px, -14.2, 7.8)))
        _add_box(bm_c, px, -14.2, 3.2, 1.85, 1.85, 0.85)
        _add_box(bm_c, px, -14.2, 12.6, 2.1, 2.1, 0.72)
    _add_box(bm_c, 0, -12.0, 13.2, 17.5, 6.8, 0.9)
    _bevel_and_assign(bpy, bm_c, "Temple_PillarsPortico", mat_trim, smooth=False, bev_w=0.08, col=col)

    for ob in col.objects:
        ob.location = origin
    return col


def build_fortress_v3(bpy, mat_wall, mat_trim, mat_slate, mat_cobble, origin=(0.0, 40.0, 277.8)):
    """Bridge-grade Dharagarh Fortress V3.2: curved arched gateway vault w/ radial beveled voussoirs,
    battered stone walls, crisp crenellations, corbeled round bastion turrets, pillared Keep &
    double-tier Himalayan hipped slate roofs w/ ridge finials!"""
    import bmesh
    from mathutils import Matrix
    col = bpy.data.collections.new("FortressV3")
    bpy.context.scene.collection.children.link(col)

    # Courtyard mossy cobblestone floor
    bm_fl = bmesh.new()
    _add_box(bm_fl, 0, 0, 0.25, 188.0, 168.0, 0.6)
    _bevel_and_assign(bpy, bm_fl, "Fort_CourtyardCobble", mat_cobble, smooth=False, bev_w=0.0, col=col)

    # Outer curtain walls + battered base plinth skirts + deep gatehouse towers
    bm_w = bmesh.new()
    _add_box(bm_w, 0, 84, 7.5, 192, 6.5, 16.0)
    _add_box(bm_w, -94, 0, 7.5, 6.5, 172, 16.0)
    _add_box(bm_w, 94, 0, 7.5, 6.5, 172, 16.0)
    _add_box(bm_w, -54, -84, 7.5, 84, 6.5, 16.0)
    _add_box(bm_w, 54, -84, 7.5, 84, 6.5, 16.0)
    # Battered foundation skirt along front wall
    _add_box(bm_w, -54, -84, 1.4, 86, 8.8, 3.2)
    _add_box(bm_w, 54, -84, 1.4, 86, 8.8, 3.2)
    # Flanking Gatehouse Barbican Towers
    _add_box(bm_w, -13.5, -86, 11.2, 11.5, 15.0, 23.0)
    _add_box(bm_w, 13.5, -86, 11.2, 11.5, 15.0, 23.0)
    # Smooth 20-segment curved vaulted gateway arch spandrel (matches stone_bridge_v3!)
    arch_r, spring_z, top_z, hy = 7.8, 8.0, 20.6, 6.6
    for k in range(20):
        a0 = math.pi * k / 20
        a1 = math.pi * (k + 1) / 20
        x0, z0 = -math.cos(a0) * arch_r, spring_z + math.sin(a0) * (arch_r * 0.92)
        x1, z1 = -math.cos(a1) * arch_r, spring_z + math.sin(a1) * (arch_r * 0.92)
        v = [
            bm_w.verts.new((x0, -86 - hy, z0)), bm_w.verts.new((x1, -86 - hy, z1)),
            bm_w.verts.new((x1, -86 - hy, top_z)), bm_w.verts.new((x0, -86 - hy, top_z)),
            bm_w.verts.new((x0, -86 + hy, z0)), bm_w.verts.new((x1, -86 + hy, z1)),
            bm_w.verts.new((x1, -86 + hy, top_z)), bm_w.verts.new((x0, -86 + hy, top_z)),
        ]
        bm_w.faces.new((v[0], v[1], v[2], v[3]))
        bm_w.faces.new((v[7], v[6], v[5], v[4]))
        bm_w.faces.new((v[0], v[4], v[5], v[1]))
        bm_w.faces.new((v[3], v[2], v[6], v[7]))
        bm_w.faces.new((v[0], v[3], v[7], v[4]))
        bm_w.faces.new((v[1], v[5], v[6], v[2]))
    bmesh.ops.remove_doubles(bm_w, verts=bm_w.verts, dist=0.05)

    # Grand Royal Archive Keep + double-tier Barracks & Armory bodies
    _add_box(bm_w, 0, 32, 9.2, 50, 32, 18.4)
    _add_box(bm_w, 0, 32, 22.8, 30, 18, 9.2)  # upper clerestory tier!
    _add_box(bm_w, -62, -16, 6.8, 28, 46, 13.6)
    _add_box(bm_w, -62, -16, 16.4, 18, 28, 6.2)  # Barracks upper clerestory!
    _add_box(bm_w, 62, -16, 6.8, 28, 46, 13.6)
    _add_box(bm_w, 62, -16, 16.4, 18, 28, 6.2)   # Armory upper clerestory!
    _bevel_and_assign(bpy, bm_w, "Fort_CurtainWallsKeep", mat_wall, smooth=False, bev_w=0.14, col=col)

    # Radially beveled gatehouse voussoirs + projecting cornices + octagonal portico pillars + sharp crenellations!
    bm_t = bmesh.new()
    for k in range(15):
        a = math.pi * (k + 0.5) / 15
        is_key = (k == 7)
        vx = -math.cos(a) * (arch_r + 0.7)
        vz = spring_z + math.sin(a) * ((arch_r + 0.7) * 0.92)
        ang = math.atan2(math.cos(a) * 0.92, math.sin(a))
        mat_m = Matrix.Translation((vx, -86.0, vz)) @ Matrix.Rotation(ang, 4, "Y") @ Matrix.Diagonal((2.1 if is_key else 1.5, hy * 2 + (1.1 if is_key else 0.55), 2.7 if is_key else 1.9, 1.0))
        bmesh.ops.create_cube(bm_t, size=1.0, matrix=mat_m)
    # Wall pilasters + projecting cornice stringcourse
    for x in range(-80, 81, 14):
        if abs(x) < 20:
            continue
        _add_box(bm_t, x, -87.4, 7.2, 2.2, 1.6, 15.0)
    _add_box(bm_t, -54, -84, 15.0, 86, 8.2, 1.0)
    _add_box(bm_t, 54, -84, 15.0, 86, 8.2, 1.0)
    _add_box(bm_t, 0, -86, 20.8, 40.0, 16.0, 1.1)
    # Sharp beveled merlons / crenellations along front wall & gatehouse
    for x in range(-88, 89, 7):
        if abs(x) < 19:
            continue
        _add_box(bm_t, x, -84, 16.6, 3.8, 6.4, 2.4)
    for x in (-17, -10, 10, 17):
        _add_box(bm_t, x, -92.5, 23.6, 2.8, 2.2, 2.2)
    # Archive Keep carved octagonal portico colonnade + plinth & cornice
    _add_box(bm_t, 0, 13.5, 1.4, 52.0, 11.0, 2.8)
    _add_box(bm_t, 0, 32, 18.4, 53.0, 35.0, 1.2)
    for px in (-20, -12, -4, 4, 12, 20):
        bmesh.ops.create_cone(bm_t, cap_ends=True, segments=8, radius1=0.78, radius2=0.64, depth=14.0,
                              matrix=Matrix.Translation((px, 11.2, 9.8)))
        _add_box(bm_t, px, 11.2, 3.2, 2.1, 2.1, 0.9)
        _add_box(bm_t, px, 11.2, 16.8, 2.3, 2.3, 0.8)
    # Barracks & Armory carved colonnade pilasters along inner courtyard faces
    for sx in (-1, 1):
        px_col = sx * 47.0
        for py in (-32, -22, -12, -2, 8):
            bmesh.ops.create_cone(bm_t, cap_ends=True, segments=8, radius1=0.62, radius2=0.52, depth=12.4,
                                  matrix=Matrix.Translation((px_col, py, 6.8)))
            _add_box(bm_t, px_col, py, 1.0, 1.7, 1.7, 0.8)
        _add_box(bm_t, sx * 62.0, -16, 13.4, 30.5, 48.5, 0.9)
    # Round corner bastion turrets with corbeled parapet rings!
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = sx * 94.0, sy * 84.0
            bmesh.ops.create_cone(bm_t, cap_ends=True, segments=24, radius1=10.8, radius2=9.4, depth=24.0,
                                  matrix=Matrix.Translation((tx, ty, 11.0)))
            bmesh.ops.create_cone(bm_t, cap_ends=True, segments=24, radius1=10.2, radius2=11.0, depth=1.8,
                                  matrix=Matrix.Translation((tx, ty, 22.8)))
    _bevel_and_assign(bpy, bm_t, "Fort_BastionsTrim", mat_trim, smooth=False, bev_w=0.08, col=col)

    # Double-tier Himalayan overhanging slate roofs + conical bastion roofs + ridge finials!
    bm_r = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = sx * 94.0, sy * 84.0
            bmesh.ops.create_cone(bm_r, cap_ends=True, segments=24, radius1=12.4, radius2=0.35, depth=10.5,
                                  matrix=Matrix.Translation((tx, ty, 28.8)))
            bmesh.ops.create_uvsphere(bm_r, u_segments=12, v_segments=8, radius=0.9,
                                      matrix=Matrix.Translation((tx, ty, 34.4)))
    for cx, cy, sx, sy, zt, h in [
        (0, 32, 57, 40, 18.8, 4.8),   # Archive lower overhanging roof skirt
        (0, 32, 36, 23, 27.4, 7.2),   # Archive upper hipped roof crown!
        (-62, -16, 33, 52, 13.6, 4.4),
        (-62, -16, 22, 33, 19.6, 4.8),  # Barracks upper hipped slate crown!
        (62, -16, 33, 52, 13.6, 4.4),
        (62, -16, 22, 33, 19.6, 4.8),   # Armory upper hipped slate crown!
        (-13.5, -86, 14.5, 18.0, 22.8, 4.8),
        (13.5, -86, 14.5, 18.0, 22.8, 4.8),
    ]:
        bmesh.ops.create_cone(bm_r, cap_ends=True, segments=4, radius1=max(sx, sy) * 0.72, radius2=max(sx, sy) * 0.16, depth=h,
                              matrix=Matrix.Translation((cx, cy, zt + h * 0.5)) @ Matrix.Rotation(math.pi * 0.25, 4, "Z") @ Matrix.Diagonal((sx / max(sx, sy), sy / max(sx, sy), 1.0, 1.0)))
    _bevel_and_assign(bpy, bm_r, "Fort_SlateRoofs", mat_slate, smooth=False, bev_w=0.06, col=col)

    # Glowing flanking gatehouse braziers (matches bridge!)
    bm_f = bmesh.new()
    mat_glow = bpy.data.materials.new("FortBrazierGlow")
    mat_glow.use_nodes = True
    bsdf = mat_glow.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.65, 0.2, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.14, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 9.0
    for bx in (-9.6, 9.6):
        bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=0.65, matrix=Matrix.Translation((bx, -94.5, 4.5)))
    _bevel_and_assign(bpy, bm_f, "Fort_GateBraziers", mat_glow, smooth=True, bev_w=0.0, col=col)

    for ob in col.objects:
        ob.location = origin
    return col


# ---------------------------------------------------------------------------
# Poly Haven CC0 Photogrammetry Flora & Rock Loader + Mass Instancing!
# ---------------------------------------------------------------------------
def _load_ph_model(bpy, cc0_dir: str, aid: str, foliage_sss=0.45):
    gp = os.path.join(cc0_dir, "models", aid, f"{aid}.gltf")
    if not os.path.exists(gp):
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gp)
    all_objs = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    # Poly Haven glTF bundles LOD0+LOD1+LOD2+LOD3+variants stacked together (5x RAM blowup!).
    # Keep ONLY ONE crisp LOD (prefer LOD2/LOD1 for trees, else single '_a' variant) and drop duplicates!
    names = sorted(o.name for o in all_objs)
    keep = []
    if any("_LOD" in o.name for o in all_objs):
        for lod_tag in ("_LOD2", "_LOD1", "_LOD0"):
            cands = [o for o in all_objs if lod_tag in o.name]
            if cands:
                # Pick first variant (e.g., _a) so trees never stack 3 trees inside 1 instance!
                cands.sort(key=lambda o: o.name)
                keep = [cands[0]]
                break
    else:
        a_cands = [o for o in all_objs if o.name.endswith("_a") or o.name.endswith("_01")]
        keep = [a_cands[0]] if a_cands else [sorted(all_objs, key=lambda o: o.name)[0]]
    keep_set = set(keep)
    for o in all_objs:
        if o not in keep_set:
            bpy.data.objects.remove(o, do_unlink=True)
    objs = keep
    for ob in objs:
        ob.hide_render = True
        ob.hide_viewport = True
        for slot in ob.material_slots:
            m = slot.material
            if m and m.use_nodes and ("needle" in m.name.lower() or "leaf" in m.name.lower() or "foliage" in m.name.lower() or "fern" in m.name.lower() or "grass" in m.name.lower() or "shrub" in m.name.lower() or aid in ("fern_02", "grass_medium_01", "shrub_02")):
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf and "Subsurface Weight" in bsdf.inputs:
                    bsdf.inputs["Subsurface Weight"].default_value = foliage_sss
                if bsdf and "Roughness" in bsdf.inputs:
                    bsdf.inputs["Roughness"].default_value = 0.56
    print(f"  [PH MODEL] {aid}: kept {[o.name for o in objs]} (dropped {len(all_objs)-len(objs)} extra LODs/variants, tris={sum(len(o.data.polygons) for o in objs)})", flush=True)
    return objs


def _scatter_linked(bpy, col, templates, x, z_godot, y, scale, yaw, tilt=0.0):
    from mathutils import Euler
    for tmpl in templates:
        inst = bpy.data.objects.new(f"I_{tmpl.name}", tmpl.data)
        inst.location = (x, -z_godot, y)
        inst.rotation_euler = Euler((tilt, 0.0, yaw))
        inst.scale = (scale, scale, scale)
        col.objects.link(inst)


def _gen_botanical_card_img(bpy, name: str, kind: str, seed: int = 7):
    """Paint crisp 512x512 RGBA alpha-cutout pine needle bough / broadleaf oak twig sprays
    in pure numpy straight into bpy.data.images (zero external Pillow dependency!)."""
    import numpy as np
    if name in bpy.data.images:
        return bpy.data.images[name]
    rng = random.Random(seed)
    S = 512
    buf = np.zeros((S, S, 4), dtype=np.float32)

    def draw_seg(x0, y0, x1, y1, r_px, col):
        n = max(int(math.hypot(x1 - x0, y1 - y0) / max(r_px * 0.45, 0.8)), 2)
        ys, xs = np.linspace(y0, y1, n), np.linspace(x0, x1, n)
        ir = max(int(math.ceil(r_px)), 1)
        for cx, cy in zip(xs, ys):
            ix, iy = int(cx), int(cy)
            y_lo, y_hi = max(0, iy - ir), min(S, iy + ir + 1)
            x_lo, x_hi = max(0, ix - ir), min(S, ix + ir + 1)
            buf[y_lo:y_hi, x_lo:x_hi, 0] = col[0]
            buf[y_lo:y_hi, x_lo:x_hi, 1] = col[1]
            buf[y_lo:y_hi, x_lo:x_hi, 2] = col[2]
            buf[y_lo:y_hi, x_lo:x_hi, 3] = 1.0

    def draw_leaf(cx, cy, rx, ry, ang, col):
        ir = int(max(rx, ry)) + 2
        y_lo, y_hi = max(0, int(cy) - ir), min(S, int(cy) + ir + 1)
        x_lo, x_hi = max(0, int(cx) - ir), min(S, int(cx) + ir + 1)
        if x_lo >= x_hi or y_lo >= y_hi:
            return
        yy, xx = np.mgrid[y_lo:y_hi, x_lo:x_hi]
        dx, dy = xx - cx, yy - cy
        ca, sa = math.cos(ang), math.sin(ang)
        lx = (dx * ca + dy * sa) / max(rx, 1.0)
        ly = (-dx * sa + dy * ca) / max(ry, 1.0)
        mask = (lx * lx + ly * ly * (1.0 + 0.65 * np.abs(lx))) <= 1.0
        sub = buf[y_lo:y_hi, x_lo:x_hi]
        sub[mask, 0] = col[0]
        sub[mask, 1] = col[1]
        sub[mask, 2] = col[2]
        sub[mask, 3] = 1.0

    if kind == "deodar":
        # Central twig (Blender UV y=0 is bottom, y=S is top!)
        draw_seg(256, 10, 256, 472, 4.5, (0.20, 0.14, 0.09))
        for k in range(30):
            t = k / 29.0
            sy = 24 + t * 440
            span = (1.0 - t * 0.72) * 208 + 26
            for side in (-1, 1):
                ex = 256 + side * span * rng.uniform(0.84, 1.06)
                ey = sy + rng.uniform(22, 54)
                draw_seg(256, sy, ex, ey, max(1.6, 3.0 * (1 - t * 0.45)), (0.18, 0.13, 0.08))
                for j in range(20):
                    u = j / 19.0
                    bx, by = 256 + (ex - 256) * u, sy + (ey - sy) * u
                    for ns in (-1, 1):
                        ang = math.atan2(ey - sy, ex - 256) + ns * rng.uniform(0.50, 1.15)
                        ln = rng.uniform(18, 38) * (1.0 - u * 0.30)
                        g = rng.uniform(0.24, 0.50)
                        col = (g * rng.uniform(0.28, 0.42), g, g * rng.uniform(0.26, 0.40))
                        draw_seg(bx, by, bx + math.cos(ang) * ln, by + math.sin(ang) * ln, rng.uniform(1.4, 2.3), col)
    else:
        twigs = [((256, 14), (256, 405)), ((256, 125), (118, 305)), ((256, 148), (392, 320)),
                 ((256, 255), (146, 412)), ((256, 265), (366, 418))]
        for (x0, y0), (x1, y1) in twigs:
            draw_seg(x0, y0, x1, y1, 3.6, (0.20, 0.14, 0.09))
            for _ in range(17):
                u = rng.uniform(0.16, 1.0)
                cx = x0 + (x1 - x0) * u + rng.uniform(-44, 44)
                cy = y0 + (y1 - y0) * u + rng.uniform(-44, 44)
                g = rng.uniform(0.26, 0.54)
                col = (g * rng.uniform(0.28, 0.44), g, g * rng.uniform(0.20, 0.34))
                draw_leaf(cx, cy, rng.uniform(22, 38), rng.uniform(12, 22), rng.uniform(0, math.pi), col)

    img = bpy.data.images.new(name, width=S, height=S, alpha=True)
    img.pixels.foreach_set(buf.ravel())
    img.pack()
    return img


def _make_card_mat(bpy, name: str, card_img, sss: float = 0.42):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = card_img
    tex.extension = "CLIP"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.35
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_card(bm, uv_layer, matrix, w, h, bend=0.18):
    """Add a slightly arched 2-segment quad foliage card with clean (0..1) UVs."""
    from mathutils import Vector
    hw = w * 0.5
    rows = []
    for vy, vz, bv in ((0.0, 0.0, 0.0), (0.5, 0.0, bend * h), (1.0, 0.0, -bend * 0.35 * h)):
        v0 = bm.verts.new(matrix @ Vector((-hw, vy * h, vz + bv)))
        v1 = bm.verts.new(matrix @ Vector((hw, vy * h, vz + bv)))
        rows.append((v0, v1, vy))
    for ri in range(2):
        a0, a1, va = rows[ri]
        b0, b1, vb = rows[ri + 1]
        f = bm.faces.new((a0, a1, b1, b0))
        for loop, uv in zip(f.loops, ((0.0, va), (1.0, va), (1.0, vb), (0.0, vb))):
            loop[uv_layer].uv = uv


def _make_himalayan_deodar_proto(bpy, cc0_dir: str, name="HimalayanDeodar", height=19.0, seed=7):
    """Feathered alpha-cutout Himalayan Deodar Cedar (~180 tris total, ZERO marshmallow blobs!)."""
    import bmesh
    from mathutils import Matrix, Euler
    rng = random.Random(seed)
    card_img = _gen_botanical_card_img(bpy, f"CardDeodar_{seed}", "deodar", seed)
    mat_bark = make_cc0_box_mat(bpy, cc0_dir, "cliff_side", 0.55, (0.48, 0.36, 0.26), 0.96, 0.45, 0.55)
    mat_nd = _make_card_mat(bpy, f"DeodarCard_{name}", card_img, sss=0.38)

    bm_t = bmesh.new()
    bmesh.ops.create_cone(bm_t, cap_ends=True, segments=7, radius1=0.56, radius2=0.06, depth=height,
                          matrix=Matrix.Translation((0.0, 0.0, height * 0.5)))
    bm_f = bmesh.new()
    uv_l = bm_f.loops.layers.uv.new("UVMap")
    n_tiers = 10
    for ti in range(n_tiers):
        frac = ti / (n_tiers - 1)
        z = height * (0.20 + frac * 0.74)
        span = height * (0.34 * (1.0 - frac * 0.78) + 0.05)
        n_b = 6 if frac < 0.65 else 4
        for bi in range(n_b):
            ang = (bi / n_b) * math.tau + ti * 0.71 + rng.uniform(-0.2, 0.2)
            droop = math.radians(-18 + frac * 22 + rng.uniform(-6, 6))
            roll = math.radians(rng.uniform(-16, 16))
            m = Matrix.Translation((0.0, 0.0, z)) @ Euler((droop, roll, ang)).to_matrix().to_4x4()
            _add_card(bm_f, uv_l, m, span * 0.95, span * 1.15, bend=-0.16)
    # Crossed crown spire cards
    for ang in (0.0, math.pi * 0.5):
        m = Matrix.Translation((0.0, 0.0, height * 0.86)) @ Euler((math.radians(82), 0.0, ang)).to_matrix().to_4x4()
        _add_card(bm_f, uv_l, m, 3.2, 4.2, bend=0.04)

    me_t = bpy.data.meshes.new(f"{name}_Trunk")
    bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free()
    for p in me_t.polygons: p.use_smooth = True
    ob_t = bpy.data.objects.new(f"{name}_Trunk", me_t); ob_t.data.materials.append(mat_bark)
    ob_t.hide_render = True; ob_t.hide_viewport = True
    bpy.context.scene.collection.objects.link(ob_t)

    me_f = bpy.data.meshes.new(f"{name}_Needles")
    bm_f.normal_update(); bm_f.to_mesh(me_f); bm_f.free()
    for p in me_f.polygons: p.use_smooth = True
    ob_f = bpy.data.objects.new(f"{name}_Needles", me_f); ob_f.data.materials.append(mat_nd)
    ob_f.hide_render = True; ob_f.hide_viewport = True
    bpy.context.scene.collection.objects.link(ob_f)
    print(f"  [DEODAR CARD] {name}: trunk={len(me_t.polygons)} + cards={len(me_f.polygons)} faces", flush=True)
    return [ob_t, ob_f]


def _make_broadleaf_proto(bpy, cc0_dir: str, name="MountainOak", height=13.5, seed=19):
    """Feathered alpha-cutout Himalayan Broadleaf Oak (~160 faces, ZERO balloon spheres!)."""
    import bmesh
    from mathutils import Matrix, Euler
    rng = random.Random(seed)
    card_img = _gen_botanical_card_img(bpy, f"CardOak_{seed}", "oak", seed)
    mat_bark = make_cc0_box_mat(bpy, cc0_dir, "cliff_side", 0.55, (0.45, 0.35, 0.26), 0.96, 0.45, 0.55)
    mat_lf = _make_card_mat(bpy, f"OakCard_{name}", card_img, sss=0.46)

    bm_t = bmesh.new()
    bm_f = bmesh.new()
    uv_l = bm_f.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm_t, cap_ends=True, segments=7, radius1=0.58, radius2=0.20, depth=height * 0.56,
                          matrix=Matrix.Translation((0.0, 0.0, height * 0.28)))
    for bi in range(6):
        ang = (bi / 6) * math.tau + rng.uniform(-0.25, 0.25)
        tilt = math.radians(rng.uniform(28, 46))
        blen = height * rng.uniform(0.30, 0.42)
        rot = Euler((tilt, 0.0, ang)).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_t, cap_ends=True, segments=5, radius1=0.20, radius2=0.05, depth=blen,
                              matrix=Matrix.Translation((0, 0, height * 0.50)) @ rot @ Matrix.Translation((0, 0, blen * 0.5)))
        tip = rot @ Matrix.Translation((0, 0, blen * 0.85))
        tx, ty, tz = tip.translation.x, tip.translation.y, tip.translation.z + height * 0.50
        for ci in range(4):
            ca = ang + ci * 1.57 + rng.uniform(-0.3, 0.3)
            cp = math.radians(rng.uniform(18, 62))
            m = Matrix.Translation((tx, ty, tz)) @ Euler((cp, rng.uniform(-0.4, 0.4), ca)).to_matrix().to_4x4()
            _add_card(bm_f, uv_l, m, rng.uniform(4.2, 6.2), rng.uniform(4.2, 6.0), bend=0.14)
    # Central crown cards
    for ca in (0.0, 1.05, 2.1):
        m = Matrix.Translation((0, 0, height * 0.72)) @ Euler((math.radians(48), 0, ca)).to_matrix().to_4x4()
        _add_card(bm_f, uv_l, m, 6.5, 6.2, bend=0.16)

    me_t = bpy.data.meshes.new(f"{name}_Trunk")
    bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free()
    for p in me_t.polygons: p.use_smooth = True
    ob_t = bpy.data.objects.new(f"{name}_Trunk", me_t); ob_t.data.materials.append(mat_bark)
    ob_t.hide_render = True; ob_t.hide_viewport = True
    bpy.context.scene.collection.objects.link(ob_t)
    me_f = bpy.data.meshes.new(f"{name}_Leaves")
    bm_f.normal_update(); bm_f.to_mesh(me_f); bm_f.free()
    for p in me_f.polygons: p.use_smooth = True
    ob_f = bpy.data.objects.new(f"{name}_Leaves", me_f); ob_f.data.materials.append(mat_lf)
    ob_f.hide_render = True; ob_f.hide_viewport = True
    bpy.context.scene.collection.objects.link(ob_f)
    print(f"  [OAK CARD] {name}: trunk={len(me_t.polygons)} + cards={len(me_f.polygons)} faces", flush=True)
    return [ob_t, ob_f]


def scatter_kingdom_flora(bpy, ts: TerrainSampler, cc0_dir: str):
    rng = random.Random(42)
    fcol = bpy.data.collections.new("DharagarhV3_DenseFlora")
    bpy.context.scene.collection.children.link(fcol)

    # Lush lightweight (~1.5k-2.5k tri) Himalayan Deodar & Mountain Oak prototypes for MASSIVE dense forests
    # + REAL Poly Haven photogrammetry undergrowth (fern_02=784t, shrub_02=7.5kt, grass_medium_01=6.4kt)
    # + REAL Poly Haven photogrammetry mossy rocks (rock_moss_set_01=11kt, boulder_01=66kt)!
    trees_tall = [
        ("deodar_a", _make_himalayan_deodar_proto(bpy, cc0_dir, "DeodarA", 20.0, 7), 1.0),
        ("deodar_b", _make_himalayan_deodar_proto(bpy, cc0_dir, "DeodarB", 16.5, 13), 1.0),
        ("oak_a", _make_broadleaf_proto(bpy, cc0_dir, "OakEmerald", 13.5, 19), 1.0),
        ("oak_b", _make_broadleaf_proto(bpy, cc0_dir, "OakOlive", 12.0, 21), 1.0),
    ]
    ferns = _load_ph_model(bpy, cc0_dir, "fern_02", 0.50)
    shrubs = _load_ph_model(bpy, cc0_dir, "shrub_02", 0.45)
    grass = _load_ph_model(bpy, cc0_dir, "grass_medium_01", 0.52)
    rocks = [
        _load_ph_model(bpy, cc0_dir, "rock_moss_set_01", 0.0),
        _load_ph_model(bpy, cc0_dir, "boulder_01", 0.0),
    ]
    rocks = [t for t in rocks if t]
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    print(f"[FLORA] loaded tall={len(trees_tall)} fern={bool(ferns)} shrub={bool(shrubs)} grass={bool(grass)} rocks={len(rocks)}", flush=True)

    def excluded(x, zg):
        if -102 < x < 102 and -128 < zg < 52:
            return True
        if math.hypot(x - 85, zg + 360) < 34:
            return True
        if 96 < x < 230 and 228 < zg < 335:
            return True
        if 150 < x < 260 and -36 < zg < -4:
            return True
        # Clear camera sightline bubbles (Blender Y = -z_godot -> z_godot = -cam_y)
        for cam_x, cam_zg, r in (
            (-340, -295, 34),  # lake camera
            (206, 98, 22),     # bridge camera
            (156, -296, 36),   # temple camera
            (98, 172, 34),     # fortress camera
            (-262, -365, 24),  # ghat camera
            (172, -405, 26),   # monastery camera (west of waterfall!)
            (312, 264, 34),    # watermill camera (wide clear river corridor!)
            (290, 263, 28),    # watermill sightline midpoint
            (135, 565, 34),    # southgate camera
        ):
            if math.hypot(x - cam_x, zg - cam_zg) < r:
                return True
        # Clear V4 new architecture footprints
        for fx, fz, fr in (
            (-222, -330, 22), (205, -452, 20), (-42, -490, 22), (274, 262, 16),
            (168, 268, 20), (130, 302, 18), (334, 374, 20), (445, -355, 20),
            (498, 85, 24), (-315, -145, 26), (115, 510, 28), (-265, 430, 18),
        ):
            if math.hypot(x - fx, zg - fz) < fr:
                return True
        return False

    counts = {"trees": 0, "shrubs_ferns": 0, "grass": 0, "rocks": 0}

    # 1. MASSIVE Kingdom-Wide Forest (7,000+ lush Himalayan Deodar & Mountain Oak trees!)
    for _ in range(11000):
        x = rng.uniform(-575, 575)
        zg = rng.uniform(-575, 575)
        if excluded(x, zg):
            continue
        y = ts.y_at(x, zg)
        if y < 112.0 or y > 425.0:
            continue
        if math.hypot(x + 290, zg + 370) < 62:
            continue
        if ts.slope_at(x, zg) > 0.78:
            continue
        _, tmpl, sm = rng.choice(trees_tall)
        sc = sm * rng.uniform(0.75, 1.48)
        _scatter_linked(bpy, fcol, tmpl, x, zg, y - 0.5, sc, rng.uniform(0, math.tau), rng.uniform(-0.04, 0.04))
        counts["trees"] += 1
        if counts["trees"] >= 6800:
            break

    # 2. Extra dense Hero Framing Trees & Real Photogrammetry Undergrowth around landmarks!
    hero_zones = [
        (85, -360, 29, 108, 360),    # Maheshwar temple lush forest halo
        (-290, -370, 58, 138, 420),  # Shivkund lake emerald shore
        (0, -40, 106, 185, 380),     # Fortress hillside surround
        (205, -20, 24, 105, 280),    # Stone Bridge gorge rims
        (115, 510, 32, 95, 220),     # Southern Great Gate valley framing
        (274, 262, 22, 82, 180),     # Village Watermill riverside woods
    ]
    for cx, cz, rmin, rmax, n_tr in hero_zones:
        for _ in range(n_tr):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(rmin, rmax)
            x, zg = cx + math.cos(a) * r, cz + math.sin(a) * r
            if excluded(x, zg) or abs(x) > 580 or abs(zg) > 580:
                continue
            y = ts.y_at(x, zg)
            if y < 112.0 or ts.slope_at(x, zg) > 0.85:
                continue
            _, tmpl, sm = rng.choice(trees_tall)
            _scatter_linked(bpy, fcol, tmpl, x, zg, y - 0.45, sm * rng.uniform(0.85, 1.42), rng.uniform(0, math.tau))
            counts["trees"] += 1
            if ferns and rng.random() < 0.72:
                _scatter_linked(bpy, fcol, ferns, x + rng.uniform(-3.5, 3.5), zg + rng.uniform(-3.5, 3.5), y - 0.14, rng.uniform(2.0, 3.6), rng.uniform(0, math.tau))
                counts["shrubs_ferns"] += 1
            if shrubs and rng.random() < 0.68:
                _scatter_linked(bpy, fcol, shrubs, x + rng.uniform(-4.5, 4.5), zg + rng.uniform(-4.5, 4.5), y - 0.18, rng.uniform(1.5, 2.8), rng.uniform(0, math.tau))
                counts["shrubs_ferns"] += 1

    # 3. Rolling Ghost-of-Tsushima meadow grass carpets around lake, temple, fortress & bridge!
    if grass:
        for cx, cz, rmax, ng in [(85, -360, 82, 520), (-290, -370, 120, 620), (0, 58, 128, 560), (205, -20, 95, 320)]:
            for _ in range(ng):
                a = rng.uniform(0, math.tau)
                r = rng.uniform(8, rmax)
                x, zg = cx + math.cos(a) * r, cz + math.sin(a) * r
                y = ts.y_at(x, zg)
                if y < 193.0 or ts.slope_at(x, zg) > 0.58:
                    continue
                if math.hypot(x + 290, zg + 370) < 55:
                    continue
                _scatter_linked(bpy, fcol, grass, x, zg, y - 0.08, rng.uniform(2.4, 4.6), rng.uniform(0, math.tau))
                counts["grass"] += 1

    # 4. Real photogrammetry mossy boulders anchoring lake rim, gorge walls & temple hill!
    if rocks:
        for cx, cz, rmin, rmax, nr in [(-290, -370, 48, 88, 140), (205, -20, 10, 72, 130), (85, -360, 20, 66, 80), (0, -40, 105, 168, 110)]:
            for _ in range(nr):
                a = rng.uniform(0, math.tau)
                r = rng.uniform(rmin, rmax)
                x, zg = cx + math.cos(a) * r, cz + math.sin(a) * r
                y = ts.y_at(x, zg)
                if y < 186.5:
                    continue
                tmpl = rng.choice(rocks)
                _scatter_linked(bpy, fcol, tmpl, x, zg, y - 0.4, rng.uniform(1.8, 5.2), rng.uniform(0, math.tau))
                counts["rocks"] += 1

    print(f"[SCATTER COMPLETE] {counts}", flush=True)


def look_at(obj, target):
    from mathutils import Vector
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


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
        gpu = False
        for d in cp.devices:
            if d.type in ("CUDA", "OPTIX"):
                d.use = True
                gpu = True
        scene.cycles.device = "GPU" if gpu else "CPU"
        print(f"[CYCLES V3] device={scene.cycles.device}", flush=True)
    except Exception as e:
        scene.cycles.device = "CPU"
        print(f"[CYCLES V3] CPU fallback: {e}", flush=True)

    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 5
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 16  # crucial for dense alpha-card foliage!
    scene.cycles.caustics_reflective = True
    scene.cycles.caustics_refractive = True
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.render.resolution_x = args.w
    scene.render.resolution_y = args.h
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.35

    # Real 2K Misty Mountain HDRI + Golden Sun Key Light (Ghost of Tsushima cinema lighting!)
    world = bpy.data.worlds.new("DharagarhV3_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdri_p = os.path.join(args.cc0, "hdris", "drakensberg_solitary_mountain_puresky.hdr")
    if not os.path.exists(hdri_p):
        hdri_p = os.path.join(args.cc0, "hdris", "kloofendal_misty_morning_puresky.hdr")
    if os.path.exists(hdri_p):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_p, check_existing=True)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(118))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85
    else:
        bg.inputs["Color"].default_value = (0.45, 0.58, 0.72, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp low-angle golden key sun (Tsushima golden sunbeams!)
    sun_d = bpy.data.lights.new("GoldenSun", "SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.89, 0.72)
    sun_d.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("GoldenSun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(62), 0, math.radians(-136))

    # Misty Himalayan valley aerial perspective + subtle sunbloom
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 130.0
    world.mist_settings.depth = 1450.0
    world.mist_settings.falloff = "QUADRATIC"
    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()
    rl = cnt.nodes.new("CompositorNodeRLayers")
    mix = cnt.nodes.new("CompositorNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs[2].default_value = (0.50, 0.62, 0.74, 1.0)
    ramp = cnt.nodes.new("CompositorNodeMapRange")
    ramp.use_clamp = True
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 0.36
    glare = cnt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 1.65
    glare.mix = -0.55
    comp = cnt.nodes.new("CompositorNodeComposite")
    cnt.links.new(rl.outputs["Mist"], ramp.inputs["Value"])
    cnt.links.new(ramp.outputs["Value"], mix.inputs["Fac"])
    cnt.links.new(rl.outputs["Image"], mix.inputs[1])
    cnt.links.new(mix.outputs["Image"], glare.inputs["Image"])
    cnt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    # Materials from REAL CC0 2K PBR maps — anti-plastic weathering, matte stone, world-space bump!
    mat_ter = make_terrain_cc0_mat(bpy, args.cc0)
    mat_wall = make_cc0_box_mat(bpy, args.cc0, "mossy_stone_wall", 0.24, (0.94, 0.92, 0.87), 1.12, 0.72, 0.72, moss_amt=0.52, spec_lvl=0.26)
    mat_trim = make_cc0_box_mat(bpy, args.cc0, "mossy_sandstone", 0.28, (0.96, 0.90, 0.80), 1.10, 0.62, 0.68, moss_amt=0.38, spec_lvl=0.28)
    mat_fort = make_cc0_box_mat(bpy, args.cc0, "japanese_stone_wall", 0.22, (0.90, 0.88, 0.83), 1.14, 0.76, 0.74, moss_amt=0.54, spec_lvl=0.25)
    mat_slate = make_cc0_box_mat(bpy, args.cc0, "roof_slates_03", 0.35, (0.64, 0.70, 0.72), 1.05, 0.65, 0.68, moss_amt=0.42, spec_lvl=0.34)
    mat_cobble = make_cc0_box_mat(bpy, args.cc0, "mossy_cobblestone", 0.16, (0.82, 0.89, 0.76), 1.08, 0.78, 0.74, moss_amt=0.60, spec_lvl=0.28)
    mat_water = make_optical_water_mat(bpy, is_fall=False)
    mat_fall = make_optical_water_mat(bpy, is_fall=True)

    # 1. Load 36 terrain chunks + backdrop peaks + water ribbons
    v2 = os.path.join(args.world, "assets", "v2")
    for cp in sorted(glob.glob(os.path.join(v2, "chunks", "chunk_*.glb"))):
        if "_lod" in cp:
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=cp)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(mat_ter)
    bg_glb = os.path.join(v2, "backdrop_peaks.glb")
    if os.path.exists(bg_glb):
        # Smooth deep blue-slate misty mountain material (zero banding on distant peaks!)
        mat_peaks = bpy.data.materials.new("MistyBackdropPeaks")
        mat_peaks.use_nodes = True
        pb = mat_peaks.node_tree.nodes.get("Principled BSDF")
        pb.inputs["Base Color"].default_value = (0.14, 0.21, 0.27, 1.0)
        pb.inputs["Roughness"].default_value = 0.96
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=bg_glb)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(mat_peaks)
    for wp in sorted(glob.glob(os.path.join(v2, "water", "*.glb"))):
        is_f = os.path.basename(wp).endswith("falls.glb")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=wp)
        for o in set(bpy.data.objects) - before:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(mat_fall if is_f else mat_water)

    # 2. Build TRUE SMOOTH CURVED & BEVELED V3 Hero Architecture (ZERO blocky boxes!)
    c_bridge = build_stone_bridge_v3(bpy, mat_wall, mat_trim, mat_slate, origin=(205.0, 20.0, 0.0))
    c_temple = build_maheshwar_temple_v3(bpy, mat_wall, mat_trim, mat_slate, origin=(85.0, 360.0, 370.0))
    c_fort = build_fortress_v3(bpy, mat_fort, mat_trim, mat_slate, mat_cobble, origin=(0.0, 40.0, 277.8))

    # 2b. Import ALL 14 V4 new enterable architectures + wayside deepa lanterns from placements.json!
    v4_models = {
        "shivkund_ghat_pavilion", "eternal_falls_monastery", "northern_pass_gate",
        "ravine_suspension_bridge", "village_watermill", "village_bazaar_well",
        "dharamshala_inn", "confluence_aarti_ghat", "cloud_ridge_beacon",
        "khanda_crag_colonnade", "logging_camp_sawmill", "southern_great_gate",
        "sw_cliff_shrine", "yajna_ruined_aqueduct", "wayside_deepa_lantern",
    }
    pl_p = os.path.join(v2, "arch", "placements.json")
    if os.path.exists(pl_p):
        mat_wood = make_cc0_box_mat(bpy, args.cc0, "forest_floor", 0.35, (0.52, 0.34, 0.22), 0.90, 0.38, 0.50)
        mat_cloth = bpy.data.materials.new("V4CrimsonCloth")
        mat_cloth.use_nodes = True
        cb = mat_cloth.node_tree.nodes.get("Principled BSDF")
        cb.inputs["Base Color"].default_value = (0.54, 0.14, 0.11, 1.0)
        cb.inputs["Roughness"].default_value = 0.88
        mat_flame = bpy.data.materials.new("V4FlameGlow")
        mat_flame.use_nodes = True
        fb = mat_flame.node_tree.nodes.get("Principled BSDF")
        fb.inputs["Base Color"].default_value = (1.0, 0.68, 0.22, 1.0)
        fb.inputs["Emission Color"].default_value = (1.0, 0.58, 0.14, 1.0)
        fb.inputs["Emission Strength"].default_value = 9.0
        mat_moss_cap = make_cc0_box_mat(bpy, args.cc0, "forest_floor", 0.30, (0.45, 0.85, 0.38), 0.96, 0.42, 0.55)
        mat_bronze = bpy.data.materials.new("V4AgedBronze")
        mat_bronze.use_nodes = True
        bb = mat_bronze.node_tree.nodes.get("Principled BSDF")
        bb.inputs["Base Color"].default_value = (0.58, 0.45, 0.24, 1.0)
        bb.inputs["Metallic"].default_value = 0.82
        bb.inputs["Roughness"].default_value = 0.36
        mat_map = {
            "stone_moss": mat_wall, "stone_dark": mat_fort, "stone_carved": mat_trim,
            "moss_cap": mat_moss_cap, "aged_bronze": mat_bronze,
            "slate_roof": mat_slate, "dark_timber": mat_wood, "cloth_crimson": mat_cloth,
            "rune_amber": mat_flame, "water_pool": mat_water,
        }
        v4_count = 0
        for it in json.load(open(pl_p)):
            mdl = it.get("model", "")
            if mdl not in v4_models:
                continue
            gp = os.path.join(v2, "arch", f"{mdl}.glb")
            if not os.path.exists(gp):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=gp)
            imp = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
            px, py, pz = it["pos"]
            ry = float(it.get("ry", 0.0))
            for o in imp:
                o.location = (px, -pz, py)
                o.rotation_euler[2] += ry
                for slot in o.material_slots:
                    if slot.material:
                        bname = slot.material.name.split(".")[0]
                        if bname in mat_map:
                            slot.material = mat_map[bname]
                apply_world_box_uv(o, 0.25)
            v4_count += 1
        print(f"[V4 ARCH IN CYCLES] Imported {v4_count} V4 architecture & lantern placements!", flush=True)

    # Apply pixel-accurate world-space box UVs to V3 hero architecture (enables crisp 2K nor_gl!)
    uv_arch_count = 0
    for col in (c_bridge, c_temple, c_fort):
        for o in col.objects:
            if o.type == "MESH":
                apply_world_box_uv(o, 0.25)
                uv_arch_count += 1
    print(f"[V4.3 BOX UV OK] Applied real-meter box UVs to {uv_arch_count} hero arch meshes!", flush=True)

    # Bring kingdom alive in Cycles: drop Dharagarh fauna accents (eagle, deer, monal)!
    fauna_dir = os.path.join(v2, "..", "fauna", "models")
    if os.path.isdir(fauna_dir):
        for sp, px, py, pz, sc, ry in [
            ("golden_eagle", 205.0, 258.0, -45.0, 1.8, 0.6),
            ("golden_eagle", 42.0, 326.0, -90.0, 1.9, -0.8),
            ("deer_kakar", -242.0, 340.5, -335.0, 1.15, 0.9),
            ("himalayan_monal", -228.0, 341.0, -326.0, 1.2, -0.5),
        ]:
            fp = os.path.join(fauna_dir, f"{sp}.glb")
            if not os.path.exists(fp):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=fp)
            for o in set(bpy.data.objects) - before:
                if o.type == "MESH":
                    o.location = (px, -pz, py)
                    o.scale = (sc, sc, sc)
                    o.rotation_euler[2] += ry
        print("[V4.3 FAUNA IN CYCLES] Placed soaring Golden Eagles, Deer & Monal!", flush=True)

    # Optional Tier B sculpted 2K PBR mossy dome tower & guardians flanking temple/fortress!
    if args.tierb and os.path.isdir(args.tierb):
        for slug, px, py, pz, th, ry in [
            ("temple_dome_tower", 114.0, 370.0, -364.0, 14.5, 0.35),
            ("mossy_headless_guardian", -10.0, 277.8, 56.0, 5.2, 0.2),
            ("mossy_headless_guardian", 10.0, 277.8, 56.0, 5.2, -0.2),
        ]:
            gp = os.path.join(args.tierb, f"{slug}.glb")
            if not os.path.exists(gp):
                continue
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=gp)
            imp = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
            if not imp:
                continue
            pts = [o.matrix_world @ Vector(b) for o in imp for b in o.bound_box]
            mn_z, mx_z = min(v.z for v in pts), max(v.z for v in pts)
            sc = th / max(mx_z - mn_z, 0.001)
            for o in imp:
                o.scale = (sc, sc, sc)
                o.location = (px, -pz, py - mn_z * sc - 0.15)
                o.rotation_euler[2] += ry

    # 3. Scatter ~10,000+ REAL Photogrammetry CC0 Trees, Shrubs, Ferns, Grass & Mossy Boulders!
    ts = TerrainSampler(args.world)
    scatter_kingdom_flora(bpy, ts, args.cc0)

    # 4. Render hero shots! (Blender Z-up: X, -Z_godot, Y_godot)
    shots = {
        "lake":      ((-340, 295, 360),  (-262, 425, 340), 26.0, 155.0, 5.0),
        "bridge":    ((206, -98, 224),   (205, 18, 218),   26.0, 118.0, 4.5),
        "temple":    ((158, 286, 404),   (85, 360, 392),   30.0, 112.0, 4.0),
        "fortress":  ((118, -198, 342),  (0, 40, 288),     26.0, 240.0, 5.0),
        "ghat":      ((-262, 365, 353),  (-222, 330, 344), 28.0, 55.0, 4.5),
        "monastery": ((172, 405, 364),   (212, 452, 346),  26.0, 62.0, 4.5),
        "watermill": ((240, -242, 168),  (274, -262, 158), 26.0, 42.0, 4.5),
        "southgate": ((132, -568, 146),  (115, -510, 134), 26.0, 62.0, 4.5),
        "aerial":    ((-310, -540, 580), (40, 50, 235),    24.0, 650.0, 6.4),
    }
    os.makedirs(args.out_dir, exist_ok=True)
    cd = bpy.data.cameras.new("CamV3")
    cd.clip_end = 5000.0
    cam = bpy.data.objects.new("CamV3", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for sname in [s.strip() for s in args.shots.split(",") if s.strip() in shots]:
        pos, tgt, lens, fdist, fstop = shots[sname]
        # Give the deep bridge gorge higher midday angle so sunlight illuminates the river pebbles!
        if sname == "bridge":
            sun_o.rotation_euler = (math.radians(32), 0, math.radians(-178))
            scene.view_settings.exposure = -0.1
        elif sname == "lake":
            sun_o.rotation_euler = (math.radians(66), 0, math.radians(-115))
            scene.view_settings.exposure = -0.35
        elif sname == "ghat":
            sun_o.rotation_euler = (math.radians(48), 0, math.radians(-62))
            scene.view_settings.exposure = 0.05
        elif sname in ("monastery", "watermill", "southgate"):
            sun_o.rotation_euler = (math.radians(44), 0, math.radians(-128))
            scene.view_settings.exposure = 0.0
        else:
            sun_o.rotation_euler = (math.radians(62), 0, math.radians(-136))
            scene.view_settings.exposure = -0.30
        cam.location = pos
        cd.lens = lens
        cd.dof.use_dof = True
        cd.dof.focus_distance = fdist
        cd.dof.aperture_fstop = fstop
        look_at(cam, tgt)
        out_p = os.path.join(args.out_dir, f"dharagarh_v3_{sname}_1080p.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[V3 RENDER OK] {out_p} ({os.path.getsize(out_p)/1048576:.2f} MB)", flush=True)

    # 5. Export upgraded smooth V3 hero GLBs (without packing huge 2K textures for lean repo size)
    if args.export_glb_dir:
        os.makedirs(args.export_glb_dir, exist_ok=True)
        for col, fn in [(c_bridge, "stone_bridge_v3.glb"), (c_temple, "maheshwar_temple_v3.glb"), (c_fort, "fortress_v3.glb")]:
            bpy.ops.object.select_all(action="DESELECT")
            for ob in col.objects:
                ob.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(args.export_glb_dir, fn),
                                      use_selection=True, export_format="GLB", export_materials="PLACEHOLDER")
            print(f"[EXPORT V3 GLB] {fn}", flush=True)


if __name__ == "__main__":
    main()
