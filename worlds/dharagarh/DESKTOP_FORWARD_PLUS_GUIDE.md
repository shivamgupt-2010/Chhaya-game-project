# CHHAYA — Dharagarh · Desktop Godot 4.5 Forward+ Guide (Phases 3–6 + Tiers A/B/C)

This world is now configured for **Desktop Godot 4.5 Forward+** (`renderer/rendering_method="forward_plus"`).

## 1. Quick Start (Desktop PC)
```bash
# Optional: sync all 15 rigged 2K PBR characters so world.gd auto-spawns & animates them
python3 worlds/dharagarh/pipeline/sync_cast_to_godot.py

# Open worlds/dharagarh/project.godot in Godot 4.5 -> press F5!
```

### Controls
| Key | Action |
| :--- | :--- |
| `WASD` / Arrows + Mouse | Explore (click window to capture mouse, `Esc` to release) |
| `Shift` | Sprint (smooth FOV kick `68° → 75°` + dynamic head-bob) |
| `1..6` | Force lighting beats `A..F` (`0` = auto zone-driven) |
| `C` | Toggle **Showcase Fly-Through Camera** (Gate → Avenue → Statue → Plaza → Archive → Waterfall Lake) |
| `F3` | Print live FPS / draw calls / primitives |

## 2. What Was Upgraded

### Desktop Forward+ & Tier A (Real-Time Shaders + Atmosphere)
- **`project.godot`**: `Forward Plus`, `1920×1080`, `4096` 4-split PSSM directional shadows, `4096` positional shadow atlas, `4× MSAA + FXAA`, `16×` anisotropic filtering, volumetric fog buffer `128³`.
- **`godot/scripts/world.gd`**: **SDFGI** (`4` cascades, occlusion + sky light), **SSAO**, **SSIL**, **SSR**, **Volumetric Fog** (beat-driven density & albedo), **AgX tonemapper**, `LakeProbe` + `ArchiveProbe` **`ReflectionProbe`s**, **Waterfall Gorge ribbons + mist plumes (`Z6`)**, **Archive volumetric god-ray cones (`Z4`)**, **12 flapping circling 3D birds**, **HUD zone-entry toast**, **auto-spawning rigged CHHAYA cast**, **showcase fly-through (`C`)**.
- **`godot/shaders/terrain.gdshader`**: Triplanar sedimentary cliff strata, world-space upward moss (crevice + lake wetness), wet glossy shoreline band above `WATER_Y`, cool blue-teal aerial perspective (`#5B82B8`) contrasting warm golden sunlight.
- **`godot/shaders/water.gdshader`**: Bathymetry turquoise shallows → deep emerald-teal, animated foam ring, multi-octave flowing normals (properly converted to view space), tight sun glints.
- **`godot/shaders/waterfall.gdshader`** *(new)*: Scrolling multi-octave foam ribbons with crest/plunge feathering.
- **`godot/shaders/prop_moss_wear.gdshader`** *(new — Phase 3)*: World-space top-face moss + vertical base grime AO darkening across `15` sandstone architecture prop classes.
- **`godot/shaders/foliage_wind.gdshader`**: Dual-wave gust sway + warm sun translucency/backlighting + vertical crown AO gradient.
- **`godot/shaders/post_grade.gdshader`**: AgX-paired cool-shadow / warm-highlight split tone + restrained film grain & vignette.

### Tier B (Cloud GPU Sculpted Temple Assets + Cycles Lightmap Baker)
- **`colab_notebooks/run_chhaya_world_tier_b.py` + `CHHAYA_World_TierB_Kaggle.ipynb`**: Turnkey Kaggle T4 runner to generate 4 Lost-Legacy-style sculpted `2K` PBR assets:
  `temple_dome_tower.glb`, `mossy_headless_guardian.glb`, `arched_stone_bridge.glb`, `layered_cliff_buttress.glb`.
- **`pipeline/bake_cycles_lightmaps.py`**: Headless Blender 4.x Cycles AO + UV2 baker exporting `*_uv2.glb` + `*_ao.png` ready for Godot 4.5 `LightmapGI`.

### Tier C (Pre-Rendered Film/Trailer Plates)
- **`pipeline/render_tier_c_cycles_plate.py`**: Headless Blender 4.x Cycles path-traced `4K`/`1080p` renderer (physical Nishita sky, volumetric gorge mist, AgX Medium High Contrast, OpenImageDenoise).
- **Honest hardware boundary**: True Nanite (`100M+` real-time tris) and real-time ray-traced GI (Lumen) remain beyond mobile WebGL / phone GPUs. Use **Desktop Godot Forward+** for interactive play (`SDFGI + Volumetric Fog + SSR + AgX`) and **`render_tier_c_cycles_plate.py`** on free Kaggle/Colab GPU when you need photorealistic offline film/key-art plates.

## 3. Verification Note
No Godot binary is installed on this Android/Termux device, so GDScript/GLSL/Python were carefully audited and Python scripts syntax-verified; test in Desktop Godot 4.5 (`F5`) and tweak `sdfgi_energy` / `volumetric_fog_density` / `waterfall` Y-heights to taste on your GPU.
