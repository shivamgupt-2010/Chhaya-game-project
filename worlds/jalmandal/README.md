# CHHAYA — Jalmandal: The Drowned Sacred Kingdom (`2,100 × 2,100 m` Open World)

Open-world **`2,100 × 2,100 m` (`4.41 km²`)** Hindu-mythological sacred lake kingdom for **CHHAYA: The Lore of Ashes** — streaming across **`7×7 = 49` seamless terrain chunks**, surrounded by **`±2,200 m`** misty Himalayan mountain ridges, flooded temples, broken abandoned ruins, colossal deities, drivable boat traversal, and **8 Memory Pool** fast-travel waypoints.

## Scale & Layout
- **Playable area:** **2,100 × 2,100 m** (`4.41 km²`, **49× larger** than the original `300×300 m` core), divided into **49 streaming `300×300 m` chunks** (`assets/terrain/chunks/chunk_r_c.glb`) sharing a single baked world megatexture and `512²` bathymetry depth map (`lake_depth.png`).
- **Outer mountain backdrop:** `±2,200 m` (`4.4 × 4.4 km²`) with exact edge snapping at `±1,050 m` (zero seam gaps).
- **Elevation range:** `−14.16 m` (flooded Chand-Baori stepwell floor) to **`+267.55 m`** (caldera peaks).

## Colossal Hindu Sacred Monuments & Districts
1. **Varunesh Gorge (North, `113.5 m`):** Seated Lord of Waters carved into the canyon massif, flanked by twin `58 m` cliff waterfalls pouring into a deep plunge lagoon.
2. **Mahadwara Twin Gopurams (South, `92.2 m`):** Monumental broken Dravidian gateway towers framing the southern sea-causeway axis.
3. **Sheshanaga Sanctum (NW, `60 m` span):** Seven coiled hooded Naga arches spiraling over dark Naga Sarovar around a glowing black-stone lingam shrine.
4. **Surya / Vishnu Standing Colossus (NE, `81.9 m`):** Leaning `6°`, waist-deep in water with cracked raised solar disc.
5. **Giant Makara / Nandi Guardians (`36.2 m` pair):** Flanking the shattered southern sea-causeway.
6. **Kurma Island (SW, `90 m` plinth):** Terraced turtle island crowned by a broken circular **Sudarshan Chakra** mandapa.
7. **Broken Trishul & Shankha Arch (W, `54.1 m`):** Fallen bronze-patina Trishul leaning against a shattered stone arch in turquoise shallows.
8. **Flooded Chand-Baori Grand Stepwell (SE, `92 × 91 m`):** Stepped geometric crater plunging to `−14 m` into an emerald Memory Pool.
9. **Broken Ratha Chariot Pavilion (E):** Monumental `10 m` Konark-style carved stone wheels half-dipped in shallows.
10. **Central Flooded Citadel (`300 × 300 m`):** Existing **Jal Mahal** (flooded court & interiors), **Great Ghats** (half-submerged steps), **Causeway of Bells**, **Drowned Bazaar** (flooded stalls & interiors), **Sunken Shikhara** (tilted & submerged), **Aqueduct Mill**, **Lotus Sanctum**, **Arrival Terrace** (grounded rigged Guardian), and **2 Cliff Villages**.

## Controls
- **Browser Preview (`python3 preview/serve.py 8766` → `http://127.0.0.1:8766/preview/index.html`):**
  - `WASD` / Arrows move · `Shift` sprint · click/drag look
  - **`B`:** Toggle **Boat mode** (`15 m/s` / `26 m/s` sprint across the full `2.1 × 2.1 km` lake!)
  - **`M`:** Warp through all **8 Memory Pools** (fast-travel between sacred districts)
  - `1`–`8`: Weather beats `A–H` · `T`: auto-beat · `F`: lamp · `V`: fly-through
- **Godot 4.5 Mobile (`project.godot` → `godot/Main.tscn`):**
  - `WASD` move · `Shift` sprint · **`B`** Boat mode · **`M`** Memory Pools · `1`–`8` beats · `0` auto-beat · `F` lamp · `F3` FPS/draw calls
  - *Lint-clean (`gdformat` + `gdlint`: 0 problems); not executed inside the Godot editor on this device (no Godot binary on PATH).*

## Rebuild Commands
```bash
python3 pipeline/build_chunks.py          # 49 terrain chunks + terrain_far + 2.1km maps
python3 pipeline/build_colossi.py         # 16 colossal Hindu monuments & ruin GLBs
python3 pipeline/build_world.py           # central citadel world.json
python3 pipeline/extend_open_world.py     # expand to 2.1x2.1 km, submerge, ruins, flora
```

## Credits
- Procedural geometry, ruin kit, shaders, foliage atlases, and world architecture generated for **CHHAYA: The Lore of Ashes** (`Made with ShivAI`).
- Three.js r170 (MIT) bundled locally in `preview/libs/`.
