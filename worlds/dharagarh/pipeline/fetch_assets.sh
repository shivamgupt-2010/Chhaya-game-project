#!/usr/bin/env bash
# Dharagarh free-asset fetch: ambientCG CC0 PBR sets, SRTM DEM, Three.js (MIT)
set -u
ROOT=/storage/emulated/0/DHARAGARH
cd "$ROOT" || exit 1
fetch() { # id resolution
  id="$1"; res="$2"; out="assets/textures/_zips/${id}_${res}-JPG.zip"
  [ -s "$out" ] || curl -sL --max-time 240 -o "$out" "https://ambientcg.com/get?file=${id}_${res}-JPG.zip"
  echo "$id $res $(stat -c%s "$out" 2>/dev/null)"
}
fetch Ground093C 2K &
fetch Rock061 2K &
fetch PavingStones149 2K &
fetch Ground097 1K &
fetch Ground037 1K &
fetch Ground068 1K &
fetch Ground054 1K &
fetch PavingStones070 1K &
fetch Moss002 1K &
fetch Rock064 1K &
fetch Wood035 1K &
fetch Bark015 1K &
fetch Fabric085 1K &
wait
# SRTM 1-arcsec (public domain, AWS terrain tiles) N26E070 covers Kuldhara/Jaisalmer
[ -s assets/heightmaps/N26E070.hgt.gz ] || curl -sL --max-time 240 -o assets/heightmaps/N26E070.hgt.gz "https://s3.amazonaws.com/elevation-tiles-prod/skadi/N26/N26E070.hgt.gz"
ls -la assets/heightmaps/
# Three.js r170 (MIT)
for f in "build/three.module.js" "examples/jsm/loaders/GLTFLoader.js" "examples/jsm/utils/BufferGeometryUtils.js"; do
  out="preview/libs/$(basename $f)"
  [ -s "$out" ] || curl -sL --max-time 120 -o "$out" "https://cdn.jsdelivr.net/npm/three@0.170.0/$f"
done
ls -la preview/libs/
