# CHHAYA — Trailer Lighting & Lookdev Sheet (1.5–4 min, full-film)

**Cut rule:** trailer ends on Krishna's choice (moral dilemma freeze). **No Ending A/B reveal, no outcome.**  
**Readability rule:** one kingdom = one palette + one signature light cue. Faces always readable.

## Trailer Beat Map (lighting/compositing cues)

| Beat | Story moment | Palette / temp | Light/material cue | Hook (edit/sound sync) |
|---|---|---|---|---|
| **0:00–0:05 Cold hook** | Rain on glass, phone buzz, "8 days" | Slate blue 7000K + phone emissive 5000K | Phone isolates Arin's face; window key drops 1 stop on "आठ दिन" | Hard silence 1.5s, then low drone |
| **0:05–0:25 Friendship anchor** | Devan's room clues, map, "wrong story" line, childhood flashback | Overcast 6500K → warm gold 4000K flashback | Dust motes in window volume; map macro gets clean top key + edge catch | Motif note 1 on map align; warm→cold match-cut on "Promise" |
| **0:25–0:45 Threshold** | River Sarya, ferryman, letter VO, mountain gate | Grey mist 7500K + lantern 2400K | Lantern volumetric sweep on faces; wet wood/cloth PBR; fog cap 0.06 wide / 0.03 CU | Ferryman bell + 2-frame exposure dip; gate silhouette hard rim flash |
| **0:45–1:15 Dharagarh (Earth)** | Carved city, moving statue, inverted inscriptions | Sandstone amber + shadow grey, 3200K torch | Warm rim, dusty volumetrics (0.04), inscription emissive glow on reveal | Stone grind sting; glow pulse = motif note 2 |
| **1:15–1:45 Jalmandal (Water)** | Drowned city, false Devan, truth remembered | Teal/blue-green murk, 8000K ambient | Caustic pulse, submerged god-rays, wet stone specular low-roughness 0.15 | Muffled drop + water snap; caustic pulse = motif note 3 |
| **1:45–2:20 Agnikund (Fire)** | Lava, flame mechanism, intended story | Black/copper + orange emissive 1800–2200K | Ember underglow on faces (readable), lava crack emissive, smoke volume 0.05 | Heat roar hit; ember flare = motif note 4 |
| **2:20–2:50 Vayushikhar (Air)** | Cloud city, wind archive, spoken memory | Pale silver/white, cool 7500K high-key scatter | Soft god-rays, cloth flutter rim, low-contrast haze 0.03 | Wind whoosh + chime; light lift = motif note 5 (complete) |
| **2:50–3:30 Akashlok (Ether) + choice** | Devan alive, Sudarshan Chakra, Krishna appears | Void black + restrained gold 3000K emissive | Single gold source (Chakra/flute aura) sculpts faces; everything else near-silhouette but eyes readable | Flute (restrained) enters; all 5 motif notes resolve |
| **3:30–3:45/4:00 Cliffhanger end** | Krishna asks the choice; Arin/Devan hold the weight | Gold-on-void holds, then slow fall to black | Gold emissive dims 20% on the question; no answer shown, no ending palette | Dialogue stops on choice line → 1.0s silence → single flute note → hard cut to black + title `CHHAYA` / "Your choice continues in the game" card (optional) |

## Hero Plates to prioritize (Blender/EEVEE, free Colab/Kaggle if needed)
1. **Map/symbol macro insert** (Chapter I) — readable engravings, clean top key.
2. **Ferryman lantern + mist volume plate** — volumetric bloom, wet materials.
3. **Dharagarh inscription glow plate** — stone PBR + emissive carve.
4. **Jalmandal caustic/water plate** — underwater light shafts.
5. **Agnikund lava/emissive crack plate** — controlled emissive, no blown highlights.
6. **Akashlok Sudarshan Chakra / gold-on-void plate** — hero supernatural asset, physically believable metal/emissive.
7. **Mountain gate scale reveal** — depth/fog/rim for threshold shot.

## Delivery notes
- Export EXR/PNG stills or short plates, 16:9 master (also safe-frame for 9:16 crop).
- PBR maps: Color sRGB, Normal/Roughness/AO Non-Color; pack Metalness separately.
- @Toro: keep Arin/Devan/Maya face key + eye-light consistent across all kingdom palettes.
- @Sora: grade shifts only at beat transitions; hold dialogue contrast stable inside beats.
- @Ava: once trailer script/VO is locked, I’ll tag each row with shot IDs and exact plate handoff.
