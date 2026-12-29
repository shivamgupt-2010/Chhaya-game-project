# CHHAYA — Jalmandal: The Water Kingdom

Stylised-cinematic 3D world map for **CHHAYA: The Lore of Ashes** — a drowned caldera-lake temple city set across eight weather beats from blue hour to monsoon storm and drowned eclipse.

## Highlights
- **Landmarks & Walkable Interiors**: 5-tier **Jal Mahal** (paved arcaded halls, inner lit haveli rooms, wing shrines, hanging lamps), **Great Ghats**, **Causeway of Bells**, **Arrival Terrace & Torana** with rigged Guardian (`guardian.glb`, 22 joints, 9 animations), **Lotus Sanctum** (floating orb + rune monoliths), **Sunken Shikhara** (hollow garbhagriha), **Drowned Bazaar** (open stalls with counters, shelves, wares, lamps), **Aqueduct Mill** (hollow mill house, water wheels, sluices), **NW Outlook**, and **two Cliff Villages** (hollow plaster houses, ajar doors, hearths, lamps).
- **Natural Vegetation**: Procedural foliage atlases (`foliage_v2.py`) + Shapespark leaf/plant atlases (`sp_atlases.py`) across 20 scatter layers: mangroves, cypress, weeping willows, broadleaf trees, shrubs, flowering shrubs, herb clumps, tall grass, daisy patches, ferns, reeds, lotus pads/flowers, hanging vines, boulders, cliff spires, driftwood, and rim forests. Causeway corridor is kept clear of trees and tall shrubs.
- **Atmosphere & Lighting**: Heavy half-res SSAO + blur, PMREM IBL per beat, height-aware exponential fog, custom water shader (depth map, caustics, foam, rain rings, fresnel), tilted cliff waterfalls draping the measured rock faces, mist banks, god-rays, animated flame/ember/firefly/rain particles (static brazier flame cones removed), crisp non-blown moon/sun disc, and 8 cross-fading beats (A–H).
- **Engine Support**: Playable Three.js r170 browser preview **and** a lint-clean Godot 4.5 Mobile project (`project.godot`, `godot/Main.tscn`).

## Quick Start

### Browser Preview (Three.js r170)
```bash
cd /storage/emulated/0/JALMANDAL
python3 preview/serve.py 8766
```
Open `http://127.0.0.1:8766/preview/index.html`

- **Move:** `WASD` / Arrow keys · `Shift` sprint · click/drag to look
- **Weather beats:** keys `1`–`8` (A Blue Hour → H Drowned Eclipse) · `T` auto-beat
- **Other:** `F` toggle player lamp · `V` lake fly-through
- **QA shot mode:** `?shot=1&shotName=palace_hero&w=1280&h=720`

### Godot 4.5 (Mobile Renderer)
Open `project.godot` in Godot 4.5 and run `godot/Main.tscn`.
- **Move:** `WASD` / Arrows · `Shift` sprint · Right-click to capture mouse
- **Controls:** `1`–`8` weather beats · `0` auto-beat cycle · `F` lamp · `F3` FPS/draw calls

> **Note:** Godot scripts pass `gdformat` and `gdlint` cleanly, but have not been run inside the Godot editor on this device (no Godot binary on PATH).

## Folder Map
```text
JALMANDAL/
├── project.godot          # Godot 4.5 Mobile config
├── godot/                 # Main.tscn, scripts/, shaders/
├── assets/
│   ├── models/            # 54 GLBs (landmarks, interiors, flora, guardian, wheel)
│   ├── terrain/           # terrain_core/far.glb, baked maps, height_core.bin, lake_depth.png
│   ├── foliage/           # 9 foliage_v2 + 5 Shapespark atlases
│   ├── textures/          # Prop PBR sets + world water/mist/caustic maps
│   └── world.json         # Props, lights, colliders, decks, falls, wheels, zones, scatter
├── pipeline/              # Python procedural builders (.gdignore)
└── preview/               # Three.js r170 preview, serve.py, QA shots (.gdignore)
```

## Rebuild Commands
```bash
python3 pipeline/build_palace.py          # Jal Mahal, ghats, sanctum
python3 pipeline/build_landmarks.py       # causeway, arrival, sunken
python3 pipeline/build_town.py            # bazaar, mill, outlook
python3 pipeline/build_props.py           # village houses, props, braziers
python3 pipeline/build_flora.py           # trees, shrubs, grass, daisies, vines, rocks
python3 pipeline/build_world.py           # regenerate assets/world.json
```

## Credits & Licences
- Procedural geometry, shaders, foliage atlases, and world layout generated locally for **CHHAYA: The Lore of Ashes** (`Made with ShivAI`).
- Three.js r170 (MIT) bundled locally in `preview/libs/`.
- Base surface PBR sets derived from CC0 textures and Shapespark foliage atlases.
- No paid assets or untrusted model checkpoints.
