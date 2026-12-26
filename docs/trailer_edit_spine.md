# CHHAYA — Full-Film Trailer Edit & Audio Spine (3:00 Locked Target)

**Sources:** `chhaya_storyline_revised.md` + `trailer_lighting_lookdev_sheet.md` (`@kael`)  
**Master Format:** 1920x1080 (16:9, 24fps, safe-centered for 9:16 Reels/Shorts teaser crop)  
**Hard Cut Rule:** Trailer stops cold at Krishna's choice in Akashlok. **Zero Ending A/B footage or outcome spoilers.**

---

## 1. Trailer Beat-by-Beat Pacing, Horror-Comedy Timing & Audio Map

| Timecode | Beat & Visual Anchor | Grade & Transition Rule | Audio Stem & 10ms Onset Sync |
| :--- | :--- | :--- | :--- |
| **0:00–0:07** | **Cold Hook:** Rain on glass → phone buzz (`Devan's Mother`) → *"आठ दिन"* | Slate blue 7000K; window key drops 1 stop on *"आठ दिन"* | Rain + 1Hz tick + phone buzz → **1.5s hard silence** on *"आठ दिन"* → low sub-drone (`55 Hz`). |
| **0:07–0:28** | **Friendship Anchor + Comedy Beat #1:** Devan's room clues → warm 4000K childhood chest & dry map banter (Arin/Devan/Maya) → *"Promise"* | Overcast 6500K → 4000K gold flashback → hard match-cut back to cold | Light banter breath (2–3s) → **Motif Note 1** (`D4`) on map align → cut warmth cleanly on Maya's *"तुम हमेशा काम में व्यस्त थे।"* |
| **0:28–0:50** | **Threshold + Comedy Beat #2 (Whip-Cut):** River Sarya mist → Ferryman deadpan *"₹800"* beat → letter VO (*"शायद किसी ने उन्हें बदल दिया"*) → Mountain Gate flash | Grey mist 7500K + 2400K lantern sweep; 2.5s deadpan hold → **2-frame exposure dip** on bell → Blender gate flash | Brief dry laugh/pause on *"₹800"* → **slam cut** via sub-drop + **ferryman bell** into haunted letter VO. |
| **0:50–1:12** | **Dharagarh (Earth):** Living rock city, turning statue, glowing inscription | Sandstone amber + shadow grey (`@kael` Plate #3) | Low stone grind + **Motif Notes 1–2** (`D4–F4`) with deep taiko/rock thud on statue turn. |
| **1:12–1:34** | **Jalmandal (Water):** Submerged city, false Devan echo, warped reflection | Teal/blue-green murk (`@kael` Plate #4) | Muffled low-pass drop (`<350 Hz` underwater filter) + caustic snap + **Motif Notes 1–3** (`D4–F4–A4`). |
| **1:34–1:58** | **Agnikund (Fire):** Volcanic cavern, copper flame mechanism, rising pace | Black/copper + 2000K ember (`@kael` Plate #5) | Rising metallic tension + fire roar hit + **Motif Notes 1–4** (`D4–F4–A4–Bb4`) + faster 12-frame montage cuts. |
| **1:58–2:20** | **Vayushikhar (Air):** Cloud bridges, wind archive, overlapping whispers | Pale silver/white 7500K high-key | Wind whoosh + whispered history fragments (`vo_06_whisper_air`) + **Full 5-Note Motif** (`D4–F4–A4–Bb4–E5`) peaking into silence. |
| **2:20–2:45** | **Akashlok (Ether) & Choice:** Devan reunited, Sudarshan Chakra, Krishna emerges | Void black + restrained 3000K gold (`@kael` Plate #6) | All percussion/drones drop out → clean Hindi dialogue (`vo_07_tagline`, `vo_08_krishna_choice`) with zero competing BGM. |
| **2:45–2:54** | **Cliffhanger Hold:** Krishna poses the choice → gold dims 20% → black | Hold on Arin/Devan eyes → **hard cut to black** | Dialogue stops on Krishna's question → **1.0s complete silence** → **single bansuri flute note** (`flute_krishna_sting.wav`). |
| **2:54–3:00** | **Title & Game Card:** `CHHAYA — The Forgotten Truth` | Minimal gold-on-black serif + subtle grain | Tail resonance decays into clean silence + *"Your choice continues in the game"* end card. |

---

## 2. Prepared Audio Spine & Assembly Pipeline

- **Audio Stems (`trailer/audio_spine/`):** `motif_stage1_earth.wav` → `motif_stage4_air_complete.wav`, `sfx_ferryman_bell.wav`, `sfx_sub_drop.wav`, `flute_krishna_sting.wav`, and scratch VO (`vo_01..03`).
- **GPU Mastering (`voice_pipeline/master_gpu_audio.py`):** Ingests `chhaya_trailer_audio_gpu_pack.zip` (Indic Parler-TTS + TangoFlux) into 48 kHz broadcast stems (`audio_spine/mastered/`).
- **Video Assembly (`assemble_trailer.py`):** Builds the 16:9 `1920x1080 @ 24fps` master and `1080x1920` 9:16 teaser crop, auto-prioritizing `@Toro`'s `hero_frames/`, `@kael`'s `blender_plates/renders/`, and `audio_spine/mastered/` while supporting `--scratch` animatic builds from procedural palette plates + scratch stems.
