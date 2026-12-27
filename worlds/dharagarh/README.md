# CHHAYA — World 0: DHARAGARH (Earth Kingdom)

Rock-cut desert mountain city world for **CHHAYA — The Forgotten Truth** (Godot 4.5, Mobile renderer).
Dharagarh is delivered in two forms that share the same data (`assets/`):

| Target | Entry point | Notes |
|---|---|---|
| **Godot 4.5 Mobile project** | `project.godot` → `godot/Main.tscn` | Runtime mirror of the preview (GDScript + shaders + MultiMesh scatter) |
| **Browser playtest (Three.js)** | `preview/index.html` via `python3 preview/serve.py 8765` | Used for live look-dev and screenshot QA on device; ignored by Godot (`.gdignore`) |

Everything here is **free / CC0 or generated locally** by the scripts in `pipeline/` — no paid assets and no downloaded model weights.

---

## 1. Quick start

### Browser playtest
```bash
cd DHARAGARH
python3 preview/serve.py 8765            # http://127.0.0.1:8765/preview/index.html
```
- Open `http://127.0.0.1:8765/preview/index.html` (add `?shot=1&shotName=statue` to jump straight to a QA viewpoint).
- Desktop: click to capture the mouse · **WASD / arrows** move · **Shift** run · **Esc** release.
- Mobile: drag the **left 45 %** of the screen as a joystick, drag the **right** side to look.
- Beat keys **1..6** force lighting states A–F, **T** toggles auto beat, **F** toggles the hand lamp.
- QA hooks (console): `__setShot(name)`, `__snap(name)`, `__SHOTS`, `__PERF()`, `__ERRORS`.

### Godot 4.5
1. Open `project.godot` in Godot **4.5** (Forward+ desktop or Mobile renderer on Android). The project root is this folder, so `res://assets/...` resolves directly.
2. Run `res://godot/Main.tscn` (`F5`). Debug keys: **1..6** beats (keys 1–6 on a keyboard, `InputEventKey`), **0** auto beat, **F3** prints draw calls / primitives / FPS.
3. On first open Godot imports the GLB/JPG/PNG files under `assets/` (takes a minute). For a phone build enable **ETC2/ASTC** VRAM compression (already set in `project.godot`) and export a **Mobile** preset.
4. `godot/scripts/world.gd` loads GLBs at runtime with `GLTFDocument` (identical data to the preview). `preview/`, `pipeline/`, `assets/textures/_zips/` are excluded from import via `.gdignore`.

> **Verification status:** the look-dev was play-tested and screenshot-verified in the browser preview (17 QA shots in `preview/shots/`). No Godot binary was available on the build device, so the GDScript is `gdformat`/`gdlint`-clean and written against Godot 4.5 APIs, but has not been run in-engine yet — expect small tuning (fog density, light energies, GLB material names) on first run.

---

## 2. Controls & beats

| Beat | Zone | Mood |
|---|---|---|
| **A — Arrival** | Z0 Gate approach | Late-afternoon low warm sun, dusty golden hour |
| **B — Unease** | Z1–Z2 streets / market | Sun drops, wind picks up, cooler fill |
| **C — Dust Storm** | Z3 storm stretch | Heavy dust on the horizon, dense fog, fast wind, flying leaves |
| **D — Royal Archive** | Z4 archive / arena | Shafted light, deep cool shadow, embers |
| **E — False Devan** | Z5 passage | Night; moonless blue-black, practicals only |
| **F — Lake Vista** | Z6 lake exit | Low amber sun over Lake Dharagarh |

States are cross-faded over 3.5 s (`godot/scripts/weather.gd`) and are driven automatically by the player's nearest zone (`zones` in `assets/world.json`).

---

## 3. What is in the world

- **Terrain** — 400 m × 380 m playable core on a 1.5 m grid (68 k verts) with a baked megatexture (albedo + normal + ORM, 1 m texels) and a 12.5 m-grid far mesh (44 k verts) aligned exactly to the core bounds, baking eroded ridges, gullies, strata and the lake crater. Ground shading layers: hardpan + gravel detail at two world scales, wind ripples, sparse crack seams, macro variation, matte roughness (≥ 0.88), aerial desaturation and strata on the far mesh. Lake Dharagarh sits at (−150, −290) in a closed crater.
- **Hero structures** — mountain gate with banyan roots (Z0), banyan square with well and pivot (Z1), indigo/ochre/red market stalls, courtyard houses, shrine plaza with three stone guardians and the Dharanath colossus + **worn altar path** of flagstones, sunken steps, rubble and pendant carvings (Z2), royal archive colonnade with orb chamber, false-Devan sealed passage (Z5) and the lake overlook (Z6).
- **Props** — 220 placed GLB props, 32 practical lights (braziers, lamps), 221 colliders, 34 GLB models built procedurally in `pipeline/build_props.py` + `props_arch*.py`.
- **Vegetation** — dry golden tussock grass (3 wide alpha-scissor cards), thorn shrubs, acacia, khejri, banyan, ivy climbers, snags; 3 977 grass / 470 shrub / 230 boulder / 541 pebble instances scattered by density masks (soil, slope, lake shore, terrace) and drawn as MultiMeshes with per-instance tint/scale/rotation. Foliage uses a wind vertex shader.
- **Lighting & atmosphere** — procedural sky shader (gradient, horizon haze, sun disc/corona, cirrus + stratocumulus, dust veil), directional sun with 2-split soft shadows, hemisphere fill, pooled fog-bounded practical lights with flicker, warm rim light behind the statue, contact-shadow blobs under props, exponential distance fog, ACES-style filmic tonemap + restrained glow + final grade pass, dust motes and wind-blown leaves, animated lake shader (teal body, cooled fresnel, ripple normal, tight sun glints).

---

## 4. Folder map

```text
DHARAGARH/
├── project.godot            Godot 4.5 Mobile project (autoload Wind)
├── icon.svg
├── godot/
│   ├── Main.tscn            Root scene (world.gd)
│   ├── scripts/             world.gd · weather.gd · player.gd · wind.gd
│   └── shaders/             terrain · water · sky · foliage_wind · post_grade
├── preview/                 Browser playtest (Three.js, .gdignore)
│   ├── index.html · app.js · serve.py · libs/
│   └── shots/               QA screenshots (17 shots: statue, arrival, lake, …)
├── assets/
│   ├── world.json           props, lights, zones, colliders, scatter, spawn, water, height grid
│   ├── models/*.glb         34 prop / tree / grass models (embedded PBR textures)
│   ├── terrain/             terrain_core.glb + terrain_far.glb + baked albedo/normal/orm + height_core.bin
│   ├── textures/            CC0 PBR layers (ambientCG) + generated prop texture sets + foliage atlases
│   │   ├── ground/          grain detail albedo/normal/height
│   │   ├── props/           13 shared prop material sets (albedo/normal/orm/rough)
│   │   └── _zips/           original ambientCG downloads (source only, .gdignore)
│   ├── foliage/             grass / shrub / acacia / banyan alpha cards
│   └── heightmaps/          SRTM N26E070 tile used to seed the macro terrain (source only)
├── pipeline/                Offline build scripts (.gdignore)
└── .gdlintrc, README.md
```

## 5. Rebuilding assets

Requires Python 3.14 with `numpy`, `scipy`, `Pillow`, `opencv-python`; no Godot/Blender needed.

```bash
python3 pipeline/prep_textures.py        # unpack ambientCG zips -> textures/<layer>/
python3 pipeline/gen_ground_detail.py    # hardpan/gravel detail maps
python3 pipeline/build_terrain.py all    # ~150 s: bake megatexture, far mesh, core mesh, height grid
python3 pipeline/prep_prop_textures.py   # prop texture sets + foliage atlases
python3 pipeline/build_props.py          # all GLB models (or: build_props.py grass statue …)
python3 pipeline/build_world.py          # layout + scatter + lights + colliders -> assets/world.json
```

`pipeline/world_def.py` holds all coordinates, zone definitions, height functions and the lake constants — edit it, not the builders.

## 6. Mobile performance notes

- Renderer: **Mobile** (`gl_compatibility` fallback for web), 1280×720 canvas, FXAA, no MSAA, 2048 directional shadow atlas with 2 splits (90 m), no real-time GI, no SSAO/SSIL. Ambient comes from the beat-driven colour (baked AO is in every ORM map); contact shadows are alpha-blended blob discs.
- Terrain = 2 draws (core + far). Scatter = 6 MultiMesh draws (grass, shrub, 3 boulders, pebbles) with distance culling (`visibility_range_end`: grass 95 m, pebbles 70 m, shrubs 150 m). Foliage uses alpha-scissor + depth prepass, not alpha blending; grass casts no shadows.
- Practical lights: pool of **8** `OmniLight3D`, shadows off, nearest-within-70 m selection, range clamped to ≤ 9.5 m (braziers) / 11 m, attenuation 2.
- Sky is a cheap analytical shader (5-octave FBM, radiance 128); fog is exponential, glow is 1 pass.
- Import hints: Normal maps as Normal Map (OpenGL +Y), ORM as linear, albedo sRGB, mipmaps + anisotropic 4×; `assets/textures/_zips`, `heightmaps`, `preview`, `pipeline` are ignored by Godot.
- Budgets: target 60 fps on mid-range phones; expect ≈ 90–130 draw calls in the statue square and ≈ 500 k triangles in the worst vista (far mesh + scatter).

## 7. Asset credits & licences

| Asset | Source | Licence |
|---|---|---|
| Ground / rock / paving / wood / bark / moss / fabric / cobble PBR layers (`assets/textures/*`, via `_zips/`) | [ambientCG](https://ambientcg.com) — Bark015, Fabric085, Ground037/054/068/093C/097, Moss002, PavingStones070/149, Rock061/064, Wood035 | **CC0 1.0** |
| SRTM height tile `assets/heightmaps/N26E070.hgt` | NASA / USGS SRTM (public domain) | Public domain |
| Terrain bake, megatexture, far mesh, GLB props, procedural textures, atlases, shaders, scripts | Generated in `pipeline/` for this project | Project-owned |
| Three.js r170 (`preview/libs/`) | threejs.org | MIT |

No AI-generated 3D checkpoints/weights and no paid assets are used.

## 8. Audio suggestions (not included)

- Bed: low desert wind loop (60–90 s), pitch/volume driven by `Wind.sample_gust()`; second "dust hiss" layer in beat C.
- Location loops: banyan leaves in Z1, market creak/crow ambience (sparse), shrine hollow drone + earth hum in Z2 (rises when guardians are near), archive stone-shaft reverb + paper flutter in Z4 (oratory: see `docs/DHARAGARH_WORLD_PLAN.md` § Audio), lake lapping + distant koonj birds in Z6.
- One-shots: brazier crackle per practical, footsteps (sand / stone / flagstone by terrain), cloth flap on stall awnings, statue stone-grind for the moving statue beat.
- Mix: music stem (tanpura / bansuri / frame drum) ducks −6 dB under storm wind and guardian encounters.

## 9. Known limitations / next steps

- Godot project is lint-clean but needs a first in-engine run (see note above) — expect to tune sky/water uniforms and re-check GLB embedded-material names against `FOLIAGE_CARDS` / `GLOW` tables.
- Near mountain ridges remain somewhat angular at the 1.5 m grid; softening would need a higher-resolution core bake and LOD1 terrain.
- Lake reflections use a sky model rather than screen-space reflections (kept cheap for Mobile); the far crater wall reads flat in haze.
- Distant peaks on the lake horizon are simple low-poly cones behind the fog band.
- Characters, guardians, interactables, collision-with-terrain physics and audio are out of scope for this world pass; the three stone guardians are static props at the shrine plaza.
