# CHHAYA — v4 Real 3D Hero Character Models (Style B)

Built with a **real 3-gate iterative loop**:
1. **Gate 1 — Full-res 2D A-pose Reference Sheets (`896×1200`, Google Flow `Nano Banana 2.1`, 0 credits):** Symmetrical front A-pose on pure `#FFFFFF` background, flat neutral overcast lighting, zero props, heroic 7.5-head proportions (NO chibi).
2. **Gate 2 — High-Poly 3D Sculpt + 2K Multi-View UV Textures (`Tencent/Hunyuan3D-2` on Colab Tesla T4):**
   - Stage A (`hunyuan3d-dit-v2-0` fp16, `octree=320`, `steps=40`): **1,327,802** total sculpted raw faces.
   - Optimization (`FloaterRemover` + `DegenerateFaceRemover` + `pymeshlab` quadric edge collapse): clean silhouette-preserving **48,000 tris/character**.
   - Stage B (`hunyuan3d-paint-v2-0-turbo` fp16 `mmap` + `strict=True`, `9.50 GB` VRAM): **2048×2048** UV texture atlas baked per character + **Telea UV seam/gutter polish**.
3. **Gate 3 — 4-Angle Visual Turnaround QA (`FRONT | 3/4 | SIDE | BACK`):** Inspected locally via `ALL_5_POLISHED_QA.jpg` and `TEX_ATLAS_5.jpg`.

## Character Inventory (Verified on Colab T4)
| Character | Polished `.glb` Size | Raw Sculpt Faces | Final Game-Ready Tris | Embedded Texture | Gutters Polished |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`arin.glb`** | `3.90 MB` | `226,052` | `48,000` | `2048×2048` | `3.1%` |
| **`maya.glb`** | `4.06 MB` | `191,712` | `48,000` | `2048×2048` | `4.0%` |
| **`devan.glb`** | `4.10 MB` | `231,236` | `48,000` | `2048×2048` | `7.1%` |
| **`ferryman.glb`** | `4.30 MB` | `346,402` | `48,000` | `2048×2048` | `12.2%` |
| **`krishna.glb`** | `4.40 MB` | `322,400` | `48,000` | `2048×2048` | `3.0%` |
| **Bundle ZIP** | **`18.86 MB`** | **`1,327,802`** | **`240,000`** | **5× 2K Atlases** | Complete |

## Where Files Live Right Now
- **On Colab T4 (ready for 1-click Save to Drive / Chrome Download):**
  - Notebook: https://colab.research.google.com/drive/1_GhzLeHn681NWYCSNhWLb78je2PQ6hfr
  - Bundle ZIP: `/content/chhaya_v4_characters_5glb_polished.zip` (`18.86 MB`)
  - Individual polished `.glb`s: `/content/chhaya_chars/glb_polished/{arin,maya,devan,ferryman,krishna}.glb`
  - High-poly raw sculpts: `/content/chhaya_chars/raw/{arin,maya,devan,ferryman,krishna}_shape.glb`
- **On Phone Storage (already saved locally):**
  - A-pose Refs: `/storage/emulated/0/chhaya_movie/v4_3d_characters/refs/{arin,maya,devan,ferryman,krishna}_apose.png`
  - QA Turnaround Sheet: `/storage/emulated/0/chhaya_movie/v4_3d_characters/qa/ALL_5_POLISHED_QA.jpg`
  - Raw UV Atlas Preview: `/storage/emulated/0/chhaya_movie/v4_3d_characters/qa/TEX_ATLAS_5.jpg`

> **Download note:** AntiGem's in-app WebView ignores `blob:` downloads from Colab (`files.download`). To pull `chhaya_v4_characters_5glb_polished.zip` (`18.86 MB`) permanently without losing it when Colab disconnects: run the ready Cell 1 in the Colab tab to save all 5 `.glb`s straight to `My Drive/CHHAYA_3D_Characters/` (or open the Colab URL in Chrome to download directly into `/storage/emulated/0/chhaya_movie/v4_3d_characters/glb/`).

## Next Recommended Step (Game & Movie Ready)
- Auto-rig all 5 A-pose `.glb`s with **Mixamo** / **Blender Rigify** / **BoneDry** for walk/idle/combat/dialogue animations.
- Note: `/storage/emulated/0/Documents/game/` was left **100% untouched** (read-only).
