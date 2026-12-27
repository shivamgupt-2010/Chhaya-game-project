# DHARAGARH — Kingdom of Earth · Full Free-to-Play World Plan

**Game:** CHHAYA — The Forgotten Truth (Godot 4.5, Mobile renderer)
**Chapter II world** — the first kingdom past the ferry. Rock-cut desert city inside a mountain, Earth guardian **Dharanath**, **Prithvi Astra**.
**Cost target:** ₹0 — every asset CC0 / MIT / public-domain, or generated free on Colab T4 / HF ZeroGPU.
**Name note:** user wrote "Dhanagarh" — repo, refs and PBR sets use **Dharagarh** (`dharagarh_sandstone_moss`, `dharagarh_statue_base.glb`, `dharagarh_guardian`). This plan uses Dharagarh.

---

## 0. World Bible → Design Pillars

| Story beat (chhaya_storyline_revised.md) | World requirement |
|---|---|
| Scene 1 — gatekeeper, root-covered mountain gate with ancient carvings | Hero landmark, fog reveal, carved doorway |
| Scene 2 — deserted rock-cut city: markets, homes, kitchens, wells, courtyards; statue at street end that moves | Dense, believable abandoned town (not empty rock) |
| Scene 3 — house with Devan's notebook, door closing, stone face behind hanging cloth | Interior "house" set + cloth + prop storytelling |
| Scene 4 — three stone guardians rise from ground; pendant barrier; symbols on chests match doorway | Fight plaza, destructible/rise FX, symbol glyph system |
| Scene 5 — royal archive, Dharanath emerges from mountain, pillars rise, floor fractures, inscription puzzle, Prithvi Astra awakens | Arena set-piece, emissive inscriptions, pillar/floor animation |
| Scene 6 — Devan's shelter, recording, knock behind wall, passage opens, look-alike at far end | Small interior + corridor + silhouette moment |
| Exit → immense lake (Jalmandal) | Vista / transition tunnel |

**Mood target:** "A real Indian desert-mountain fort city that was lived in yesterday — and left this morning." Curiosity → unease → terror → determination.

**Art direction (locked from chapter1_lighting_lookdev_sheet.md):**
- Palette: **sandstone amber + shadow grey**; single signature light cue: **warm rim + torch flicker + inscription glow**.
- Material anchor: rough limestone/sandstone, carved normals, dust; moss in shaded crevices only.
- Realism reference: Kuldhara ghost village (Jaisalmer), Jodhpur Mehrangarh sandstone cliffs, Ajanta/Ellora rock-cut facades, Rajasthan stepwells (baori).
- Zero chibi, zero cartoony gradients. Geometry does the storytelling; emissive is reserved for runes, pendants, braziers, astra.

---

## 1. World Map — Zones, Scale, Flow

Playable core: **~360 m × 260 m** (mobile-friendly, corridors and sightlines), backdrop skirt **~1.2 km** low-poly cliffs/valley.

```
                       N
  Z0  CLOUD PASS / LAKE ROUTE (backdrop, Jalmandal tunnel)
                    ▲
  Z5  PASSAGE OF THE FALSE DEVAN ──┐
                    ▲              │
  Z4  ROYAL ARCHIVE (Dharanath arena) ◄── Z4b inscription hall
                    ▲
  Z3  SHRINE PLAZA / FIRST FIGHT (3 stone guardians)
                    ▲
  Z2  HOUSE OF THE NOTEBOOK / Devan's shelter (interior, 2 floors)
                    ▲
  Z1  MAIN AVENUE: market row → courtyards → banyan square → statue
                    ▲
  Z0  MOUNTAIN GATE (root-covered carved gate, guard point, fog reveal)
```

| Zone | Size | Gameplay | Key assets |
|---|---|---|---|
| **Z0 Gate & Approach** | 40×30 m + vista | reveal, checkpoint, fog | Root-covered gate, carved frieze, torches, stair cut in cliff |
| **Z1 Rock-cut City Avenue** | 120×50 m | explore, statue scare, ambience | 8–10 modular cliff façades, market row, 4 courtyards, 3 wells, kitchen, banyan square, moving statue (2-pose mesh/rig) |
| **Z2 Notebook House + Shelter** | 14×10 m ×2 + 10×6 m | interior horror, notebook pickup, wall passage | Room kit, hanging cloth, door (hinged), lamp, bedroll, recorder, notebook, pots, wall-opening panel |
| **Z3 Shrine Plaza** | 34×26 m | first fight (3 stone guardians), barrier puzzle | Paved plaza, broken pillars, chest-symbol runes, ground-emerge FX, barrier slab mesh |
| **Z4 Royal Archive + Arena** | 44×30 m hall, 8 m high | boss/arena, pillar rise, floor fracture, inscription arrangement | Pillar forest (14–18 columns), fractured floor slabs, movable inscription steles, guardian statue/throne, brazier, astra altar |
| **Z5 Passage of the False Devan** | 30 m corridor | 6-knock beat, look-alike silhouette, lights out | Rough-hewn passage, hanging roots/cloth, silhouette figure (Devan mesh, back-lit), wall panel |
| **Z6 Vista to Jalmandal** | backdrop | transition | Rim cliff, lake glint, tunnel gate |

**Traversal loop:** Gate → avenue (statue) → house (notebook, cloth scare) → plaza (fight) → archive (puzzle/boss) → shelter → passage → lake route.

---

## 2. Terrain — Source, Method, Spec

### 2.1 Heightmap source (free)
| Source | Resolution | License | Use |
|---|---|---|---|
| **Copernicus GLO-30 DEM** (dataspace.copernicus.eu) | 30 m | Free, attribution | Macro desert-mountain topography around Jaisalmer / Jodhpur |
| **SRTM 1-arcsec** (NASA Earthdata / OpenTopography, free signup) | 30 m | Public domain | Backup / comparison |
| **ISRO Bhuvan** (bhuvan.nrsc.gov.in, free signup) | 30 m+ | Free, attribution | Indian-official terrain (CartoDEM) |
| **Terrain.party / Mapzen Terrarium tiles** | 30–90 m | Open | Fast preview WMS/tiles |
| **ArtStation-style Blockout** | hand-sculpt | own | The **mountain gate cut, city terraces, archive bowl** — real DEM is only the macro base; sculpt the carved valley |

### 2.2 In-engine terrain
- **Terrain3D** (TokisanGames/Terrain3D, MIT, GitHub) — heightmap, control map (splat), hole map, foliage instancing.
- Import flow: DEM 30 m crop (~2.5 km × 2.5 km around Jaisalmer escarpment) → resize 2048² → **Blender GIS / Python** smooth + carve city terraces → Terrain3D region (`region_size` 512, 2–3 regions core @ 0.5–1 m vertex spacing for playable, 4 m backdrop).
- Hand-carved details: approach stair-cut, avenue terraces (3 levels), plaza depression, archive carved bowl, lake-side cliff rim.
- Collision: Terrain3D collision (heightmap) + trimesh for cliffs/structures.

### 2.3 Terrain layer / splat set (PBR)
All CC0 from **Poly Haven** (`polyhaven.com/textures`) and **ambientCG** (`ambientcg.com`), 2K core layers, 1K distant. Search terms listed so each file can be picked in-browser; verify license badge per download.

| Splat layer | Where | Poly Haven / ambientCG search terms | Maps | Notes |
|---|---|---|---|---|
| **L1 Dune sand** | washes, courtyard floors, ledges | `aerial_beach_01`, `sand`, ambientCG `Ground037/054` | albedo, normal, rough, AO, height | wind-ripple normal; low contrast, tan |
| **L2 Dry cracked earth** | dry riverbed, empty water channels | `dry_ground`, ambientCG `Ground068`, `Ground042` | full | mud-crack normal for storytelling |
| **L3 Sandstone cliff** | cliff faces, rock-cut walls | Poly Haven `rock_face`, `rock_wall`, `sandstone` textures; ambientCG `Rock030/034/044` | albedo, normal, rough, AO | hero rock; also use as meso-detail/decals |
| **L4 Scree / gravel** | slope transitions, stable edges | ambientCG `Ground029/033`, `Gravel023` | full | blends sand↔rock |
| **L5 Weathered flagstone paving** | avenue, plaza, archive floor | Poly Haven `cobblestone_floor`, ambientCG `PavingStones070/131` | full | sand-drift decals on top |
| **L6 Moss / lichen** | shaded crevices, well rims, gate roots | Poly Haven `moss`, ambientCG `Moss002/004` | full | **only in AO crevices + north faces**, mask by cavity/AO; never broad green |
| **L7 Dust film overlay** | distance + windward faces | own (from L1) | tint/detail | 2-layer clear-coat style detail blend in Terrain3D shader |

**Existing local set:** `assets/textures_pbr/dharagarh_sandstone_moss/` (8 maps, 1024²) — use for guardian/statue/gate trim; upgrade to 2K if close-up.

### 2.4 Terrain shader rules
- 4–5 splat weights max per fragment on Mobile; 2K textures only for L1/L3/L5, rest 1K.
- Slope mask (steep→rock), height mask, curvature/cavity mask (cavity→moss+dark damp), windward mask (dust).
- Macro variation: second UV at 0.07× scale to break tiling; color variation via noise tint.
- Triplanar only on cliffs; keep UV planar on flat.
- Vertex AO baked from local heightmap (`Terrain3D` occluder) or per-vertex darkening in path corridors.

---

## 3. PBR Texture Sources (full table — all free)

| Need | Free source | License | Format after prep |
|---|---|---|---|
| Terrain layers (sand, dry earth, sandstone, gravel, paving, moss) | **Poly Haven**, **ambientCG** | CC0 | 2K/1K JPG/PNG → KTX2 (Basis) or Godot VRAM-compressed |
| Building / prop materials: mud-brick plaster, red sandstone ashlar, weathered teak, dark iron, aged bronze, terracotta, soot | **Poly Haven**, **ambientCG**, **ShareTextures** | CC0 | 1K–2K sets |
| Rock-cut temple stone, carved details | ambientCG `Rock*`, Poly Haven `sandstone_*`, own photos in public domain (Wikimedia CC0) | CC0/PD | tileable 2K |
| Cloth (hanging drape, bedroll, guard clothes, market awnings) | ambientCG `Fabric*`, Poly Haven `fabric_*` | CC0 | 1K, normal + rough |
| Wood (doors, carts, beams, charpai) | Poly Haven `wood_*`, ambientCG `Wood*` | CC0 | 1K–2K |
| Metals (lamps, lota, pots, gate studs, coins) | Poly Haven `metal_*`, ambientCG `Metal*` | CC0 | 1K, ORM required |
| Decals: cracks, stains, sand drifts, moss streaks, runes | ambientCG `Decal*` + own atlas | CC0/own | 512–1K, alpha |
| Kingdom hero PBR (already in repo) | `assets/textures_pbr/dharagarh_sandstone_moss/` | own | 1K now, 2K later |
| Extra AI PBR sets (carved relief, baked dust) | **Comfy-Tatami** on Colab (Apache 2.0) or local `pbr-texture-studio/` | Apache 2.0 / own | BaseColor, Normal, Height, Rough, AO |

**Naming:** `t_dharagarh_<surface>_<map>.png` — `_albedo` sRGB, `_normal` OpenGL +Y, `_orm` (R=AO, G=Rough, B=Metal), `_height`, `_emissive`.
**Import in Godot:** ORM packed, Normal Map +Y, sRGB off for ORM/Normal/Height, mipmaps on, anisotropic 2–4×, KTX2 for shipped builds.

---

## 4. Hero Props (priority order)

Status column: ✅ in repo / 🟡 partial / ⬜ to make. Route: **CC0 download** (Poly Haven/ambientCG/Sketchfab CC0) → **adapt in Blender** → **AI-gen on Colab** (Hunyuan3D-2 / TRELLIS — existing `pipeline/img_to_3d.py` + Colab notebook) → **`hullyeah`** decimate/UV/ORM bake.

### P0 — Unmissable landmarks (7)
| # | Prop | How | Status |
|---|---|---|---|
| 1 | **Mountain Gate** — 12 m carved sandstone portal swallowed by banyan roots; 5-element frieze over lintel; doorway rune ring | Modular Blender stone kit + bark/root curves (Sapling/bmesh skin) + carved normal decal; Hunyuan3D variant optional | ⬜ (storyline has strong seed; design in Blender) |
| 2 | **Dharanath (Earth Guardian)** — stone-and-root colossus, glowing inscription seams, carries mountain slab shoulders | Existing `dharagarh_statue_base.glb` + `dharagarh_guardian` ref → Colab Hunyuan3D/TRELLIS → rig with `bonedry`/Blender | 🟡 (`dharagarh_statue_base.glb` in repo) |
| 3 | **Guardian Statue at street end** (the one that turns) — 3.2 m carved sage/warrior on plinth | `dharagarh_statue_base.glb` + new carved normal; two poses or 180° pivot (anim) | 🟡 |
| 4 | **Three Stone Guardians** (fight) — 2.6 m animated carved golems with chest rune discs | Base = statue variant, re-pose; chest rune emissive slot | ⬜ |
| 5 | **Royal Archive pillar hall** — 16 carved columns (3 variants), lotus-capital beams, fractured floor slabs, steles with inscriptions | Blender modular kit (same style as CHHAYA gatehouse work in `gdd_main.txt` history) | ⬜ |
| 6 | **Prithvi Astra altar + pendant pedestal** — circular carved dais, 5-symbol ring, one glowing earth glyph | Blender + emissive rune texture; `generate_pbr_maps.py` style | ⬜ |
| 7 | **Rock-cut city façade kit** — 6 modular carved cliff fronts (colonnade, jharokha balcony, doorway, stepped entrance, window jali, plain) + side walls/roofs | Blender kit, 1.5–3k tris each, atlas texture | ⬜ |

### P1 — World-building & gameplay (18)
| # | Prop | How / free source | Status |
|---|---|---|---|
| 8 | Modular mud-brick / sandstone house (3 sizes) + interiors | `village_house.glb` ✅ + Blender modular kit | 🟡 |
| 9 | Teak door (open/closed), doorframe, latch | Poly Haven wood + Blender | ⬜ |
| 10 | Jali lattice window screen (3 patterns) | Blender + alpha/geometry | ⬜ |
| 11 | Hanging cloth drapes (cloth scare, awnings) | BoneDry XPBD cloth / Godot cloth sim or baked shape keys | ⬜ |
| 12 | **Stepwell (baori) + 3 draw wells** with rope, pulley, stone rim, dark water plane | Blender + PBR; moss layer | ⬜ |
| 13 | Market row kit: wooden stalls, cloth awnings, crates, baskets, sacks | Poly Haven/ambientCG + Blender | ⬜ |
| 14 | Courtyard props: charpai (cot), chulha (stove), grinding stone (sil batta), churn, clay pots (matka), brass lota, lantern, diya | Blender primitives + CC0 textures; Hunyuan3D for pots | ⬜ |
| 15 | Broken pillars / column stumps / fallen beams (5 variants) | Blender + decals | ⬜ |
| 16 | Inscription steles (movable, 3-symbol puzzle) + wall inscription slabs | Blender + emissive rune atlas | ⬜ |
| 17 | Stone barrier slab (Prithvi Astra raise) | Blender + rock PBR, scale/rise anim | ⬜ |
| 18 | Devan's shelter set: bedroll, recorder/tape, notebook, oil lamp, cup, papers | Blender + CC0 fabric/paper; Hunyuan3D notebook | ⬜ |
| 19 | Fire braziers / wall torches (4 designs) + flame shader + light | CC0 flame Sprite/Shader; Godot OmniLight flicker | ⬜ |
| 20 | Boulders / cliff chunks (6 variants, 0.5–4 m) | Poly Haven rocks CC0 + decimate | ⬜ |
| 21 | Pebbles / rubble scatter (3 variants) | ambientCG / Poly Haven | ⬜ |
| 22 | Banyan roots & hanging vines (gate + archive) | Blender curves + bark; `Sapling` | ⬜ |
| 23 | False-Devan silhouette (Devan mesh reuse, back-lit, cloth) | existing hero Devan mesh / ref | 🟡 |
| 24 | Entry/exit tunnel gate to lake + lake vista glint plane | Blender + water shader | ⬜ |
| 25 | Signs of life: sandals at doors, tiffin, toys, carvings/graffiti, handprints | Blender / decals | ⬜ |
| 26 | Guard post: shield, spear (earth kingdom), stool, tattered banner | Blender + cloth shader | ⬜ |

### P2 — Polish (8)
Birds (existing `birds.glb` ✅), crows circling gate; dust-devil mesh; god-ray cards; hanging chains/bells; cracked bell at gate; animal skeleton (free CC0 skulls); distant cliff silhouette meshes; symbols/rune decal sheet; cobwebs (posts-apocalypse).

**Budget:** hero props ≤ 15k tris (Dharanath/gate 30–60k with LOD1/2), kit pieces 300–3k tris, scatter ≤ 300 tris. Textures 1K (hero 2K), ORM packed. All GLB → Godot import, LODs via `hullyeah`/meshoptimizer.

---

## 5. Vegetation List (arid Rajasthan / Aravind-Thar rock flora)

Dharagarh is a **dry sandstone** kingdom — sparse, sculptural, wind-bent vegetation; green only where water/moss lives. Density target: ~55% bare rock/sand, 30% dry grass/scrub, 12% trees, 3% lush accents (wells, north crevice, gate roots).

### 5.1 Trees (hero → mid)
| Species | Role | Count | Source / How |
|---|---|---|---|
| **Banyan / Peepal** (Ficus) — gnarled, wide crown, aerial roots | Hero landmark at gate (roots over gate) + banyan square | 2–3 | Sapling Tree Gen + root curves in Blender; leaf cards from CC0 atlas (ambientCG/Poly Haven leaf textures) |
| **Khejri** (Prosopis cineraria) — small thorny, umbrella crown, Rajasthan state tree | Mid trees, silhouettes against cliffs | 8–12 | Sapling → custom canopy cards |
| **Neem** | Mid tree near courtyards | 3–4 | Sapling |
| **Babool / Acacia** (Vachellia nilotica) — flat-top, thorns | Dead/sparse silhouettes on ridges | 6–8 | Sapling |
| **Rohida / Desert Oak** (Tecomella undulata) | Occasional accent | 2–3 | Sapling |
| **Dead acacia / snag** | Prop, scare silhouettes | 4–6 | `Tree It` (free) or Sapling + bark PBR |
| **Ber / Ziziphus** (small thorny) | Courtyard edges | 4 | Sapling |

Leaf cards: generate one 1024² atlas per species (albedo + alpha + normal + translucency mask) via Blender render or ComfyUI; 2–4 cards crossed per branch cluster. Wind via shader (section 7).

### 5.2 Shrubs & thorny scrub
| Species | Look | Source |
|---|---|---|
| **Aak** (Calotropis procera) — grey-green, thick leaves, purple-white flower | Shrub hero, ruins cracks | Sapling/bmesh + leaf cards |
| **Ker** (Capparis decidua) — leafless tangled thorny bush | Dry scrub | Blender curves + alpha cards |
| **Kheemp** (Leptadenia pyrotechnica) — broom-like leafless bush | Sand washes | Blender |
| **Reunjha**? avoid; local dry thorn scrub mix | Dune edges | CC0 flower/bush from ambientCG `3D Models → Plants` |
| **Wild tulsi / Justicia** | Near wells (greener) | ambientCG plants + tweak |
| **Dried thistle / dry shrub clumps** | Everywhere | alpha cards |

### 5.3 Grasses & ground cover
| Layer | Species / look | Density |
|---|---|---|
| **Hero grass clumps** | **Sevan grass** (Lasiurus sindicus, tall golden desert grass), **Kans** (Saccharum spontaneum, tall white plumes near water/wells) | MultiMesh 200–400 clumps in washes |
| **Mid grass** | Golden dry grass tufts (3 variants, 0.3–0.6 m), short scrub grass | 3000–6000 instances, LOD/fade at 40 m |
| **Ground cover** | Dry leaves, twigs, pebbles, fallen bark, small stones | decals + 1500 scatter |
| **Moss/lichen patches** | Gate crevices, well rims, north rock faces | decals + shader layer on rock |
| **Creepers** | Dry vines over walls, bougainvillea-like dry climber at gate | Blender curves + leaf cards |

**Grass tech:** MultiMeshInstance3D chunked (16×16 m cells), camera-distance visibility ranges (0–18 m full, 18–45 m reduced, beyond = terrain color), wind vertex shader, no shadows on grass beyond 8 m, alpha-scissor (not alpha-blend) to keep Mobile cheap.

---

## 6. Lighting & Mood

### 6.1 Beat-driven lighting states (blend via WorldEnvironment + Tween)
| Beat | Time / sky | Key (DirectionalLight3D) | Fill / practicals | Palette | Fog / atmosphere |
|---|---|---|---|---|---|
| **A — Arrival (Z0–Z1)** | Late afternoon, low sun, dusty golden hour | Sun 3300–3700 K, energy 1.8–2.2, elevation 18–25°, long shadows, volumetric light shafts through gate | Weak sky fill (sky blue-grey), torches 2400 K at gate | Sandstone amber, warm bounce on cliffs, grey-blue shadows | Depth fog 0.006–0.012, warm dust tint, sun glow |
| **B — Unease (Z1–Z2)** | Sun sinking, sky turns pale ochre → grey; clouds of dust thin the sun | Sun 3800 K dropping energy 1.2→0.7, elevation 10°; shadows lengthen | Interior: diya/lamp 2200–2600 K practicals; single window shaft | Amber→grey; cool shadow fill | Fog 0.01–0.02, dust motes in shafts, interior haze 0.03 |
| **C — Terror / Fight (Z3)** | Dust storm blotting sun; turbulent dark ochre sky | Sun drops to 0.35 energy, soft 4200 K; skylight dim | 4 braziers + 2 torches (2000–2400 K flicker); guardian chest runes emissive amber; barrier slab glow (pendant) teal-gold | Low-key, amber/grey with emissive accents | Fog 0.02–0.035, blowing dust particles, wind audio |
| **D — Archive / Dharanath (Z4)** | Interior, sun shafts through jali + ceiling cracks | No direct sun inside; 2 SpotLight3D shafts (warm 3600 K, volumetric energy), bounce from floor | Braziers + inscription glow (Prithvi Astra: **gold-green #C8A24A / #7A9B5E** emissive runes, pulsing) | Deep shadow grey, amber shafts, gold-green runes | Volumetric shafts 0.04, floating dust 600 particles, fog on floor fractures |
| **E — False Devan passage (Z5)** | Near-dark, single rim light from far end | Backlight rim 5000 K low; lights cut to 0 on beat | Hand torch / pendant glow only | Black + thin warm rim | Fog 0.03, light dies on cue |
| **F — Exit vista (Z6)** | Twilight blue-gold, lake shimmer | Pale cool directional 5200 K 0.5 | Distant lake specular, sky glow | Cool blue-grey with amber horizon | Fog 0.012, depth reveal |

### 6.2 Godot settings (Mobile renderer)
- **WorldEnvironment:** Filmic/AgX tonemap (verify Mobile support — fall back to Filmic), exposure ~1.0, white 6; Glow on (bloom 0.05–0.1, threshold ~1.0, only emissives + sun rim); SSAO not on Mobile → baked AO in textures/vertex + contact decals; Fog (depth) always; volumetric fog only if Mobile build supports it (else fake with fog cards + light shaft quads).
- **DirectionalLight3D:** 1 shadow-casting max, shadow distance 60–90 m, 2 splits (mobile), 2048 atlas, PSSM 2-split.
- **Omni/Spot:** ≤ 8 visible, only 2–3 shadowed; flicker via script (Perlin noise 8–12 Hz) on energy + slight position jitter; range tight (6–10 m).
- **Reflection:** Sky reflection + minimal probes in archive.
- **Post (`shaders/postfx.gdshader` exists from earlier build):** light grain 0.03–0.05, vignette 0.2–0.3, mild chromatic aberration 0.0008 on terror beats only, warm lift in highlights / teal-grey in shadows, occasional dust-lens overlay during storm.
- **Camera:** 75–85 FOV (first-person), head-bob subtle, speed-line shake on guardian steps (trauma 0.15).
- **Color lock:** ensure sandstone never goes orange-neon; clamp albedo saturation, rely on light color.

---

## 7. Wind & Weather System (free, shader + particles)

### 7.1 Global `Wind.gd` autoload
```gdscript
# parameters broadcast to all shaders + particles
wind_dir: Vector3      # XZ direction, rotates slowly
wind_strength: float   # 0..1 (calm 0.15, breeze 0.35, dust front 0.7, storm 1.0)
gust: float            # 0..1 noise-driven gust envelope
weather: enum {CALM, DUSTY, STORM}
```
- Gust envelope: sum of 2 Perlin noises (0.05 Hz slow + 0.6 Hz flutter) → smoothstep; drives shader globals (`wind_time`, `wind_vec`, `gust`).
- Weather state machine tied to beats: A Calm → B Dusty → C Storm (fight) → D indoor/dust motes → E dead calm → F Calm twilight. Transitions 8–15 s cross-fades.

### 7.2 Shaders
| Shader | Technique | Params |
|---|---|---|
| **Grass/foliage wind** (`foliage_wind.gdshader`) | Vertex: bend by `UV.y` height mask × sin(worldPos·dir·k + t·f) + gust pulse traveling along wind dir; per-instance phase from `INSTANCE_CUSTOM`/world pos | strength, gust, bend, flutter, speed |
| **Tree wind** | Trunk static; branches sway via bone/skeleton or vertex weight; leaf cards flutter + alpha; leaf translucency via backlight | per-tree phase, sway angle 1–3° |
| **Cloth wind** | BoneDry/Godot cloth sim baked to vertex anim or 8-bone spring chain; hanging cloth pushes with gusts | 0.4–0.9 strength |
| **Rock/dust accumulation** | terrain shader: dust overlay = windward slope × noise × weather | storm raises dust film |
| **Sand streamers** | world-space flow noise on a ground ribbon mesh (transparent scrolling), 2–3 layers | storm only |
| **Rune emissive pulse** | sin pulse + proximity boost when player holds pendant | calm amber → gold-green |

### 7.3 Particles & FX (GPUParticles3D, Mobile-friendly counts)
- **Airborne dust motes** in light shafts (Z0, Z3, Z4): 200–600 particles, tiny additive quads, slow drift + wind push.
- **Blowing dust / storm:** 1500–2500 GPU particles (or 2 large scrolling noise cards) + fog density ramp + tint; wind streaks 60–120 elongated quads.
- **Dust devil (distant, Z1 backdrop):** animated cone mesh with scrolling noise shader + particle skirt, 1–2 at a time.
- **Ground dust puffs:** on footstep (small sprite, 0.5 s), guardian stomp (ring burst + camera shake), stone guardian emerging (debris particles + rubble decals + crack decal).
- **Falling sand/pebbles** from ledge lips during wind gusts.
- **Leaves / dry twigs:** 40–80 particles,tumble quads, storm only.
- **Heat shimmer?** no (not hot season) — skip.
- **Interior:** dust motes, lamp smoke wisp, cloth sway.
- **Audio hooks:** wind loops layered (low desert wind, sand hiss, whistle through gate), crossfade with `wind_strength`; creaks, bell, distant crow, stone grinding on guardian turn; storm muffles footsteps.

### 7.4 Weather ↔ gameplay
- Storm wind **masks footsteps and voices**, pushes hanging cloth (scare timing), and hides the moving statue (player sees it in a photo after).
- Wind strength modulates grass bend + cloth + particles + fog + audio from **one** value — cheap and consistent.
- Lightning? No — Earth kingdom uses **dust storm**, not rain. No raindrop FX in Dharagarh (save water for Jalmandal).

---

## 8. Free Asset Sources — Quick Reference

| Category | Source | License | Notes |
|---|---|---|---|
| PBR textures, HDRIs, some models | **polyhaven.com** | CC0 | Sand, rock, wood, metal, fabric; 1–4K |
| PBR textures, models, decals | **ambientcg.com** | CC0 | Huge ground/rock library + plants/rocks 3D |
| PBR textures | **sharetextures.com** | CC0 | Stones, plaster, wood |
| 3D models | **sketchfab.com** (filter CC0/CC-BY) | CC0/CC-BY | Ruins, pots, carts, statues — credit CC-BY |
| Procedural trees | **Sapling Tree Gen** (Blender built-in, free) | GPL (tool) | Banyan, khejri, acacia |
| Tree generator | **Tree It** (evolved-software.com) | free | Dead trees, branching |
| Terrain height | **Copernicus DEM** / **SRTM** / **ISRO Bhuvan** | free w/ attribution / PD | Real Rajasthan mountains |
| Terrain in-engine | **TokisanGames/Terrain3D** | MIT | Splat, foliage, collisions |
| Image→3D | **Tencent/Hunyuan3D-2**, **microsoft/TRELLIS**, **Stability TripoSR** on HF Spaces / Colab T4 | open source (check each model card) | Use repo `pipeline/img_to_3d.py` + `colab_notebooks/` |
| AI PBR generation | **Comfy-Org/Comfy-Tatami** (Colab) or local `pbr-texture-studio/` | Apache 2.0 | Tileable 8-map sets |
| Optimization | **wrong-nebula/hullyeah** (decimate/UV/bake) | check repo | Decimate to mobile budgets |
| Cloth/rig | **wrong-nebula/bonedry**, Blender | check repo / GPL | Hanging cloth, guardian rig |
| Fonts/icons | Google Fonts (OFL) | OFL | Not world-critical |
| Audio (if needed) | Freesound CC0, TangoFlux (existing Colab) | CC0 / Apache-2.0 | Wind, creaks, stone, bell |

> **Avoid for this project:** Quixel Megascans via Fab is free for Unreal only — not for Godot. Prefer Poly Haven/ambientCG CC0. Never use untrusted `.ckpt`/`.pt` pickles; `.safetensors` only.

---

## 9. Build Order (free-first, mobile-targeted)

**Phase 0 — Setup (0.5 day)**
- [ ] Create `CHHAYA/game/worlds/dharagarh/` (or keep in repo `worlds/dharagarh/`) with `assets/{textures,models,vegetation,fx,audio}`, `scenes/`, `shaders/`.
- [ ] Download CC0 layer set (L1–L7), normalise naming, ORM pack, downscale to 2K/1K.
- [ ] Download DEM crop & build Terrain3D heightmap (Blender/Python), blockout zones Z0–Z6.

**Phase 1 — Greybox & movement (1–2 days)**
- [ ] Blockout all zones with primitives to exact sizes in §1; test flow with first-person controller.
- [ ] Splat terrain with L1–L7; sky + arrival lighting state A; single wind autoload + grass wind shader on placeholder quads.

**Phase 2 — Hero kit & landmarks (3–5 days)**
- [ ] Build Mountain Gate, Archive pillars, rock-cut façade kit, statue/Dharanath from existing base + Colab generation; bake AO/normals.
- [ ] Place Z0–Z4 greybox→kit; Z2/Z5 interiors.
- [ ] First pass wind/weather: dust particles, fog states A–F.

**Phase 3 — Vegetation & life (2–3 days)**
- [ ] Sapling banyan/khejri/acacia/neem set + leaf atlas; scatter trees, shrubs, grass MultiMesh; moss decals.
- [ ] Props pass: market, wells, courtyards, shelter, steles, braziers.

**Phase 4 — FX, audio, polish (2–3 days)**
- [ ] Guardian emerge/stone FX, inscription emissive puzzle, barrier slab, footstep dust, camera shake.
- [ ] Lighting beat blend + postfx tuning; wind audio; LODs/occlusion/draw-call check (target 60 fps, < 150 draw calls in Z4, < 250k tris visible).
- [ ] Final look-dev stills per zone (Blender/Jolteon) + in-engine screenshots.

---

## 10. Already Done / Reusable in This Repo

| Item | Path | Use in Dharagarh |
|---|---|---|
| Dharagarh sandstone-moss PBR (8 maps, 1K) | `assets/textures_pbr/dharagarh_sandstone_moss/` | Hero gate trim, archive columns, statue |
| Dharagarh statue base GLB | `assets/legacy_game_models/dharagarh_statue_base.glb` | Street statue, guardian base, Dharanath proxy |
| Village house GLB | `assets/legacy_game_models/village_house.glb` | Z1 mid-distance houses |
| Birds GLB | `assets/legacy_game_models/birds.glb` | Gate fly-bys |
| Kingdom temple bronze PBR | `assets/textures_pbr/temple_aged_bronze/` | Lamps, bells, astra altar trim |
| Image→3D pipeline (`img_to_3d.py` TRELLIS 2 / Hunyuan3D-2.1) | `pipeline/` | New props/statues from refs |
| Pure-Python PBR generator (8 maps) | `pipeline/generate_pbr_maps.py` | Rune emissive, extra surfaces |
| Colab T4 full build notebook | `colab_notebooks/` | Guardian refs + models |
| Turntable QA renderer | `pipeline/build_turntable_qa.py` | Prop QA sheets |

**Next concrete step after plan approval:** Phase 0 — download the CC0 splat set + DEM crop, pack ORM, and write the Terrain3D import + splat config.
