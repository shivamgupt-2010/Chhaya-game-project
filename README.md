# CHHAYA — Game & 3D Movie Project (`Chhaya-game-project`)

Unified **Style B** (*Epic Mythological 3D Feature* — UE5 / *Mahavatar Narsimha* heroic proportions, carved temple PBR, volumetric lighting, zero chibi, zero Google Flow) asset repository and automated Blender 4.2 + Hunyuan3D-2 + Indic Parler-TTS pipeline for **CHHAYA — The Forgotten Truth** (Game + Theatrical Trailer/Movie).

> **Safety Rule:** `/storage/emulated/0/Documents/game/` remains **100% untouched** (read-only source).

---

## Repository Structure

```text
Chhaya-game-project/
├── assets/
│   ├── characters/
│   │   ├── heroes/              # Slot for the 5 Colab-built hero .glb models (see docs/DRIVE_HERO_GLB_SYNC.md)
│   │   ├── guardians/           # Slot for the 5 Style B kingdom guardians (built via Cell 3 in Colab)
│   │   └── npcs/                # Slot for the 3 key Indian NPCs (built via Cell 3 in Colab)
│   ├── legacy_game_models/      # 10 verified read-only game .glb assets (~28 MB, all <5 MB each)
│   ├── refs/
│   │   ├── heroes/              # 5 crisp Style B A-pose refs (Arin, Maya, Devan, Ferryman, Krishna)
│   │   ├── guardians/           # Guardian A-pose refs (auto-generated in Colab Cell 2B if missing)
│   │   └── npcs/                # archivist_npc_apose.jpg + NPC ref slots
│   ├── textures_pbr/            # 6 seamless 1024×1024 kingdom PBR sets × 8 maps = 48 real PNGs + manifest
│   ├── audio/
│   │   ├── manifest/            # VO manifest
│   │   └── lipsync_templates/   # 12 Hindi Devanagari viseme timeline specs from v4_shotlist_86s.json
│   └── qa/                      # 4-angle turnaround QA sheets, UV atlas preview, PBR contact sheet
├── pipeline/
│   ├── img_to_3d.py             # TRELLIS.2 primary + Hunyuan3D-2.1 fallback Image-to-3D CLI
│   ├── generate_pbr_maps.py     # Pure-Python 8-map PBR + ORM + Emissive fissure/rune generator
│   ├── lipsync_indic_parler.py  # Indic Parler-TTS Hindi WAV → 14-viseme Rhubarb-compatible JSON
│   ├── rig_face_anim_pipeline.py# Headless Blender 4.2: 54-bone rig + weights + PBR + 14 expr + 14 visemes + 12 anims
│   └── build_turntable_qa.py    # Pure-Python solid-triangle 4-angle GLB turnaround QA renderer
├── colab_notebooks/
│   ├── CHHAYA_Full_Rig_PBR_Face_Anim_Colab.ipynb  # Turnkey 1-click Colab T4/L4 build for ALL 13 rigged GLBs
│   ├── CHHAYA_V4_Audio_Colab.ipynb                # Indic Parler-TTS + TangoFlux 44.1kHz foley
│   └── CHHAYA_V4_Blender3D_Colab.ipynb            # V4 Blender scene builder
├── trailer_v4/                  # Shotlist JSON, Blender scene script, assembler, README
└── docs/                        # GDD PDFs, Character & Guardian Bible, Lookdev sheets, Drive sync guide
```

---

## Honest Asset Status

| Category | Status | Details |
| :--- | :---: | :--- |
| **5 Hero A-Pose Refs + QA** | **In Repo** | `arin`, `maya`, `devan`, `ferryman`, `krishna` + `ALL_5_POLISHED_QA.jpg` + `TEX_ATLAS_5.jpg` |
| **5 Hero `.glb` Models** | **In Repo** | Rebuilt via `Tencent/Hunyuan3D-2.1` (`26.7 MB` total): `arin.glb` (`5.26 MB`), `maya.glb` (`4.78 MB`), `devan.glb` (`5.73 MB`), `ferryman.glb` (`5.97 MB`), `krishna.glb` (`4.98 MB`). **`arin`, `devan`, and `maya` upgraded to V5**: spatial Z-shell face mapping (zero cracks across eyes/nose/lips), eye-socket UV alignment, 5-pass Taubin face smoothing + profile fix, clean synthesized clothing backs, and 3-map embedded PBR (`BaseColor` + `ORM` + `Normal`). |
| **New Guardian `.glb` Models** | **2 / 5 In Repo** | **`agnikund_guardian.glb`** (`8.23 MB`, native `2K` PBR albedo + metallic/roughness, `40k` tris) & **`dharagarh_guardian.glb`** (`5.08 MB`, `170k` tris, sandstone/bronze PBR atlas) in `assets/characters/guardians/`. |
| **Local Mobile 3D Gallery** | **In Repo** | `viewer/serve_gallery.py` + `viewer/index.html` — offline Three.js WebGL2 viewer (`http://127.0.0.1:8788/`) for spinning all local `.glb`s, inspecting PBR textures, and browsing the **CHHAYA Cast** showcase. |
| **Archivist NPC A-Pose Ref** | **In Repo** | `assets/refs/npcs/archivist_npc_apose.jpg` (Style B studio A-pose) |
| **New Guardian & NPC A-Pose Refs** | **2 / 7 In Repo** | **`agnikund_guardian_apose.png`** (`864×1152`) & **`dharagarh_guardian_apose.png`** (`1024×1024`) are QA-passed in `assets/refs/guardians/`. Remaining 5 (`jalmandal_avatar`, `vayushikhar_guardian`, `akashlok_sentinel`, `temple_priest_npc`, `heritage_guide_npc`) auto-generate in Colab Cell 2B if missing. |
| **10 Legacy Game `.glb`s** | **In Repo** | `the_gada`, `trishul`, `agnikund_guardian_base`, `dharagarh_statue_base`, `krishna_3`, `birds`, `orange_fish`, `green_fish`, `fish`, `village_house` (`~28 MB`) |
| **6 Kingdom PBR Sets (48 Maps)** | **In Repo** | Seamless `1024×1024` domain-warped organic stone/metal/emissive maps: `Albedo (sRGB)`, `Normal (OpenGL +Y)`, `Height`, `Roughness`, `AO`, `Metallic`, `ORM`, `Emissive` + `PBR_6_KINGDOMS_SHEET.jpg` |
| **12 Hindi Lip-Sync Viseme Specs** | **In Repo** | `assets/audio/lipsync_templates/` aligned with `v4_shotlist_86s.json` |
| **Rigging + PBR + Face + Visemes + Anims** | **Ready for Colab** | Complete headless Blender 4.2 pipeline (`pipeline/rig_face_anim_pipeline.py`) + turnkey notebook (`colab_notebooks/CHHAYA_Full_Rig_PBR_Face_Anim_Colab.ipynb`) |

---

## Quick Start (1-Click Full 3D Build on Colab T4 / L4)

1. Open **`colab_notebooks/CHHAYA_Full_Rig_PBR_Face_Anim_Colab.ipynb`** in Google Colab (select **T4 GPU** or better).
2. Add your **`HF_TOKEN`** in Colab Secrets (needed for gated/fast Hugging Face downloads).
3. Run **Cells 1 → 5**:
   - Pulls your 5 hero `.glb`s from `My Drive/CHHAYA_3D_Characters/`
   - Auto-generates any missing guardian/NPC A-pose refs (Cell 2B)
   - Sculpts & 2K UV-textures all 8 new guardians & NPCs with `Tencent/Hunyuan3D-2`
   - Derives 8-map PBR sets per character
   - Runs headless Blender 4.2 to output **all 13 rigged, weighted, PBR-shaded, expression- & viseme-ready, animated `*_rigged.glb` files** permanently to `My Drive/CHHAYA_Game_Project_Output/rigged_glb/`.

---

## Docs
- [Character, Guardian & NPC Production Bible](docs/CHARACTER_GUARDIAN_BIBLE.md)
- [Syncing the 5 Hero `.glb`s from Drive](docs/DRIVE_HERO_GLB_SYNC.md)
- [Lighting & Lookdev Sheet (Ch.1)](docs/chapter1_lighting_lookdev_sheet.md)
- [CHHAYA: The Lore of Ashes — Master GDD](docs/CHHAYA_The_Lore_of_Ashes_GDD.pdf)
