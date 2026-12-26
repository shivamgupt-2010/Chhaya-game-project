# Syncing the 5 Polished Hero `.glb`s from Colab / Google Drive

The 5 heroic Style B `.glb` models were sculpted & 2K UV-textured on Colab Tesla T4 (`1,327,802` raw tris → `240,000` game-ready tris, `18.86 MB` bundle):
- `arin.glb` (`3.90 MB`, `48,000` tris)
- `maya.glb` (`4.06 MB`, `48,000` tris)
- `devan.glb` (`4.10 MB`, `48,000` tris)
- `ferryman.glb` (`4.30 MB`, `48,000` tris)
- `krishna.glb` (`4.40 MB`, `48,000` tris)

Because AntiGem's in-app WebView ignores `blob:` downloads from Colab, run **Cell 1** in your hero Colab tab (`https://colab.research.google.com/drive/1_GhzLeHn681NWYCSNhWLb78je2PQ6hfr`) to copy them permanently into:
```
My Drive/CHHAYA_3D_Characters/
```
Then **`colab_notebooks/CHHAYA_Full_Rig_PBR_Face_Anim_Colab.ipynb` (Cell 1)** automatically pulls all 5 directly into `assets/characters/heroes/`, runs full PBR derivation, rigs them with 54 bones + skin weights + 14 expressions + 14 Hindi visemes + 9–12 animations, and saves the final `*_rigged.glb`s to `My Drive/CHHAYA_Game_Project_Output/rigged_glb/`.

If you also download the ZIP manually on Chrome, extract the 5 `.glb` files straight into `assets/characters/heroes/` and push to this repo.
