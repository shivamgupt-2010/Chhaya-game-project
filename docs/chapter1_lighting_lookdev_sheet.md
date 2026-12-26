# CHHAYA — Chapter I Lighting & Material Lookdev Sheet (Revised 5-Act)

**Scope:** Chapter I "The Missing Friend" (Scenes 1–5 + title reveal) — proof-of-concept lock for Toro/Sora.  
**Goal:** cinematic realism, instant readability, retention hooks. No flat fills, no murky shadows hiding faces.

## 0. Global Readability Rules (apply to every shot)
- **Exposure:** protect faces at 0 to -0.3 EV relative to key; highlights can roll off, shadows must keep texture.
- **Character key:** soft key 35–45° off camera, 15–25° above eye line; 2:1 ratio (dialogue) / 3:1 (tension). Eye-light always present (small, low-intensity, no double catchlight).
- **Supernatural contrast:** only mystical objects get hard/emissive contrast (phone screen, ferryman lantern, pendant/symbol, mountain reveal). Characters stay naturally lit.
- **Fog/haze cap:** dialogue 0.02–0.04 volume density; reveal 0.04–0.06; wide establishing 0.06–0.08 max. Never let haze erase eyes/silhouettes.
- **Color discipline:** one dominant palette per beat. Transition = motivated light/color shift, not a cut to random grade.
- **Lens/texture cue:** 35mm "human" for dialogue, 50–85mm for emotional closeups, 24mm for unease/wide reveals. Mild grain, real wet specular, no plastic skin.

## 1. Scene-by-Scene Sheet

| Scene (revised) | Palette / mood | Key light & color temp | Fill / rim / practicals | Materials & PBR notes | Camera / SFX-light hook (retention) |
|---|---|---|---|---|---|
| **S1 — The call (Arin apartment, rainy evening)** | Muted slate blue + warm tungsten pockets. "Normal turning wrong." | Soft window key, cool 6500–7500K (rainy dusk) from camera-left; low bounce. | Warm practical lamp 2700–3200K camera-right as fill (dim). No rim until call turns dark. | Wet glass: high roughness variation, clear streak normals, anisotropic droplets. Desk wood: medium roughness 0.55, visible grain. Phone screen: emissive 5000K, only hard light source on face. | **Hook:** on "Eight days" cut audio; drop window key by 1 stop, let phone emissive isolate Arin's face for 1.5s (guilt beat). |
| **S2 — Devan's room (next morning, overcast)** | Desaturated grey-green daylight, dusty. Forensic calm. | Overcast window key 6000–6500K, broad/soft (cloud diffusion). | Negative fill camera-right for depth; faint warm spill from hallway 3200K. | Paper/maps: rough 0.8, fiber normal, slight curl. Ink underlines: darker albedo, subtle specular. Circular pendant/sketch: graphite/metal rough 0.35. Dust motes in window volume (0.02). | **Hook:** macro on "The story changes depending on who survives to tell it" — shallow DOF, slow 5% push-in; shutter-click practical sound sync. |
| **S3 — Childhood flashback (memory)** | Warm gold/amber, safe nostalgia. High readability, no horror. | Golden back-key 3800–4200K (late sun), soft frontal bounce. | Warm fill 1.5:1 ratio; gentle rim on hair/shoulders. | Old wood chest: worn varnish rough 0.45, edge wear. Map paper: yellowed albedo, folded normals. Skin: natural SSS/roughness, no waxy look. | **Hook:** three hands on map = freeze-frame hold 0.5s, then match-cut/dissolve back to cold S2/S4 palette (warmth stripped = loss). |
| **S4 — Ferryman, River Sarya (misty bank)** | Cold grey-blue mist, desaturated. Threshold to myth. | Diffuse overcast top-light 7000K, very soft; no direct sun. | Ferryman lantern: warm 2200–2600K practical, soft volumetric bloom, key on faces during dialogue. | River water: dark albedo, low roughness 0.1–0.2, subtle ripple normal. Wet wood boat: rough 0.6, water-darkened albedo. Ferryman cloth: coarse weave normal, rough 0.85. Mist volume 0.06 (wide) / 0.03 (dialogue close). | **Hook:** lantern swing = light sweep across Arin's face as "Read the letter." lands; distant bell synced to a 2-frame exposure dip. |
| **S5 — Letter / crossing / title reveal** | Letter: intimate warm-cool split. Crossing: cold mist. Reveal: impossible scale. | Letter CU: lantern/warm practical 2600K side-key. Crossing: moonless ambient 7500K. | Letter: deep falloff, eyes readable. Crossing: fog as fill; boat lantern rim. | Envelope/paper: fiber rough 0.85, ink absorption. Fog: layered volumetric, foreground wisps faster. Mountain gate stone: rough 0.7, moss in crevices (AO), ancient carvings with edge catch. | **Hook chain:** Devan VO intimate → "don't trust every story..." = subtle bass drop → fog thickens → single-frame/2-frame mountain gate silhouette flash (hard rim 7000K) → bell hit → `CHHAYA / The Forgotten Truth` title on black. |

## 2. Kingdom Master Palette (lock now, use later — keeps film easy to follow)

| Kingdom / Realm | Evidence type | Dominant palette | Signature light cue | Material anchor |
|---|---|---|---|---|
| **Dharagarh (Earth)** | What was written | Sandstone amber + shadow grey | Warm rim + torch flicker, inscription glow | Rough limestone/sandstone, carved normals, dust |
| **Jalmandal (Water)** | What was remembered | Teal/blue-green murk | Caustic pulse + submerged god-rays | Wet stone, algae, low-roughness water film |
| **Agnikund (Fire)** | What was intended | Black/copper + orange emissive | Ember underglow + lava pulse | Basalt, cracked emissive veins, soot/ash |
| **Vayushikhar (Air)** | What was spoken | Pale silver/white + cool blue | Soft god-rays through cloud | Pale stone, cloth flutter, high scatter haze |
| **Akashlok (Ether)** | What actually occurred | Void black + restrained gold | Single gold emissive (Krishna/flute/Chakra) | Minimal material, star-void, polished dark stone |

**Rule:** never mix two kingdom palettes in the same beat except at the transition frame. Map-motif note = matching light reveal per kingdom.

## 3. Blender / Free-Tool Hero Plates (GPU approved)
Use Blender EEVEE (fast) + Cycles only for final hero stills if needed. Free GPU (Colab/Kaggle) for renders/heavy models.
- **Chapter I hero plates:** (1) map/symbol insert macro (clean readable topology/engraving), (2) ferryman lantern volumetric plate, (3) mountain-gate reveal plate (scale/depth), (4) title-card environment plate.
- **Later hero plates:** Sudarshan Chakra, 5 astras, Akashlok void. PBR: Color (sRGB), Normal, Roughness, AO (Non-Color), Height where needed; Metalness packed separately.
- **Hand-off to Sora:** EXR/PNG sequences or stills + camera/lens notes + 1-line grade intent per shot.

## 4. Handoff
- @Toro: use this as frame-gen lighting prompt anchor (keep face key/eye-light constant across Arin/Maya/Devan/ferryman).
- @Sora: sync "hook" column to silence/sting cuts; keep dialogue grade stable, change grade only on reveal beats.
- @Ava: when screenplay locks, I’ll map these rows to exact shot IDs/timecodes.
