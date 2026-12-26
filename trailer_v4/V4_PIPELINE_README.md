# CHHAYA — The Forgotten Truth | V4 Real 3D CGI Pipeline (Zero Google Flow)

**Style:** **Style B** — Epic Mythological 3D Feature (UE5 / *Mahavatar Narsimha* cinematic CGI, **Blender 4.2.3 LTS `EEVEE_NEXT` + AgX Punchy**).  
**Audio:** **`ai4bharat/indic-parler-tts`** (multi-take emotional Hindi acting) + **`declare-lab/TangoFlux`** (44.1 kHz stereo cinematic foley).  
**Runtime:** Tight **86.0s** Theatrical Teaser Trailer (`1920×1080 @ 24fps` + `1080×1920 @ 24fps` vertical teaser).  
**Google Flow usage:** **0% — 100% Real 3D Renders + Free Open-Source Audio.**

---

## Asset Audit (Read-Only Copy — `/storage/emulated/0/Documents/game/` Untouched)
All usable `.glb` models were copied read-only into `assets/` and zipped into `chhaya_v4_3d_assets.zip`:
- `krishna_3.glb` (8,593 tris, **rigged**) → Hero Krishna reveal (Akashlok void)
- `trishul.glb` (20,200 tris) → Hero weapon shrine prop (Dharagarh)
- `the_gada.glb` (97,965 tris) → Hero forged-bronze shrine prop (Dharagarh)
- `agnikund_guardian_base.glb` (18,596 tris, copied from `cronos_titan_-_greek_mythology.glb`) → Re-shaded with molten magma emission cracks (Agnikund)
- `dharagarh_statue_base.glb` (19,822 tris, copied from `monster_orc (1).glb`) → Dark flashlight jumpscare deity/guardian reveal
- `orange_fish.glb` (10,602 tris), `green_fish.glb` (9,842 tris), `fish.glb` (3,926 tris) → Swimming underwater schools (Jalmandal)
- `birds.glb` (810 tris, **rigged + animated**) → High-altitude flock (Vayushikhar)
- `village_house.glb` (1,119 tris, copied from `old_village_house_-_indian_game_asset.glb`) → Rain-soaked night village hook

> **Important Full-Movie Character Note:** `/storage/emulated/0/Documents/game/` does not yet contain rigged human models for **Arin, Maya, Devan, or Ferryman**. For the V4 teaser, the Blender scenes use pure 3D cinematic environments, hero props, `krishna_3.glb`, the `.glb` guardians/creatures, and expressive backlit silhouettes. Whenever you drop rigged `arin.glb`, `maya.glb`, `devan.glb`, and `ferryman.glb` (e.g., from Mixamo / Ready Player Me / Sketchfab CC-BY / Character Creator) into `assets/characters/`, the exact same Blender pipeline scales directly into the full movie.

---

## 3-Step Execution Guide (100% Free Colab T4 GPU + Local FFmpeg)

### Step 1 — Generate Emotional Hindi Voices + Real Foley (Colab T4 GPU, ~5–8 min)
1. Accept gated terms once on Hugging Face: https://huggingface.co/ai4bharat/indic-parler-tts
2. Open [`CHHAYA_V4_Audio_Colab.ipynb`](CHHAYA_V4_Audio_Colab.ipynb) in Google Colab → `Runtime → Change runtime type → T4 GPU`.
3. Add `HF_TOKEN` in Colab Secrets (key icon on left).
4. Upload `v4_shotlist_86s.json` into the Colab files pane and run **All Cells**.
5. Download **`chhaya_v4_audio_pack.zip`** → save to:
   `/data/user/0/ai.antigem/files/home/chhaya_movie/v4_3d_pipeline/imports/chhaya_v4_audio_pack.zip`

### Step 2 — Render Real 3D CGI Scenes in Blender 4.2 (Colab T4 GPU, ~12–20 min)
1. Open [`CHHAYA_V4_Blender3D_Colab.ipynb`](CHHAYA_V4_Blender3D_Colab.ipynb) in Google Colab → `Runtime → Change runtime type → T4 GPU`.
2. Upload **`chhaya_v4_3d_assets.zip`** (from this folder) into the Colab files pane and run **All Cells**.
   - First renders **`glb_turntable_qa.png`** so you can visually verify every `.glb` asset's silhouette & PBR shader!
   - Then renders all **10 animated Style-B 3D scene MP4s** (`1920×1080 @ 24fps`, `EEVEE_NEXT` + AgX Punchy + volumetrics + real `.glb` animations).
3. Download **`chhaya_v4_blender_renders.zip`** → save to:
   `/data/user/0/ai.antigem/files/home/chhaya_movie/v4_3d_pipeline/imports/chhaya_v4_blender_renders.zip`

### Step 3 — Assemble Final V4 Theatrical Trailer Locally (One Command!)
```bash
python3 /data/user/0/ai.antigem/files/home/chhaya_movie/v4_3d_pipeline/assemble_v4_3d_trailer.py
```
Outputs both broadcast-mastered `-14 LUFS` MP4s to `v4_3d_pipeline/final/` (and `/storage/emulated/0/chhaya_movie/trailer/final/`):
- `CHHAYA_V4_3D_Official_Trailer_16x9.mp4` (`1920×1080 @ 24fps`, 2.24:1 cinemascope)
- `CHHAYA_V4_3D_Teaser_9x16.mp4` (`1080×1920 @ 24fps`, Reels/Shorts vertical)
