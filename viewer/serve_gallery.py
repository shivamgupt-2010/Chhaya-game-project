#!/usr/bin/env python3
"""Read-only local 3D GLB Gallery server for CHHAYA models on Android/Termux."""
import http.server
import json
import mimetypes
import os
import urllib.parse

HOST = "127.0.0.1"
PORT = 8788

HOME = "/data/user/0/ai.antigem/files/home"
VIEWER_DIR = os.path.join(HOME, "Chhaya-game-project/viewer")
CARDS_DIR = os.path.join(VIEWER_DIR, "cards")
LIBS_DIR = "/storage/emulated/0/DHARAGARH/preview/libs"
GAME_DIR = "/storage/emulated/0/Documents/game"
DHARA_DIR = "/storage/emulated/0/DHARAGARH/assets"
PROPS_DIR = os.path.join(HOME, "lemo-opuscar/core/assets/polyhaven")
REPO_ASSETS = os.path.join(HOME, "Chhaya-game-project/assets")
CHHAYA_CHARS_DIR = os.path.join(REPO_ASSETS, "characters")

ROOTS = {
    "/libs/": LIBS_DIR,
    "/m/game/": GAME_DIR,
    "/m/dharagarh/": DHARA_DIR,
    "/m/props/": PROPS_DIR,
    "/m/chhaya/": CHHAYA_CHARS_DIR,
    "/r/": REPO_ASSETS,
    "/c/": CARDS_DIR,
}

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("application/javascript", ".js")


def collect_catalog():
    models = []
    # 0. Any newly placed CHHAYA character GLBs
    for root, _, files in os.walk(CHHAYA_CHARS_DIR):
        for fn in sorted(files):
            if fn.lower().endswith((".glb", ".gltf")):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, CHHAYA_CHARS_DIR).replace(os.sep, "/")
                models.append({
                    "name": fn,
                    "cat": "chhaya",
                    "size_mb": f"{os.path.getsize(fp)/1048576:.2f}",
                    "url": "/m/chhaya/" + urllib.parse.quote(rel),
                })
    # 1. Legacy Game GLBs
    for root, _, files in os.walk(GAME_DIR):
        for fn in sorted(files):
            if fn.lower().endswith((".glb", ".gltf")):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, GAME_DIR).replace(os.sep, "/")
                models.append({
                    "name": rel,
                    "cat": "game",
                    "size_mb": f"{os.path.getsize(fp)/1048576:.2f}",
                    "url": "/m/game/" + urllib.parse.quote(rel),
                })
    # 2. DHARAGARH GLBs
    for root, _, files in os.walk(DHARA_DIR):
        for fn in sorted(files):
            if fn.lower().endswith((".glb", ".gltf")):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, DHARA_DIR).replace(os.sep, "/")
                models.append({
                    "name": os.path.basename(rel),
                    "cat": "dharagarh",
                    "size_mb": f"{os.path.getsize(fp)/1048576:.2f}",
                    "url": "/m/dharagarh/" + urllib.parse.quote(rel),
                })
    # 3. PolyHaven Props
    for root, _, files in os.walk(PROPS_DIR):
        for fn in sorted(files):
            if fn.lower().endswith((".glb", ".gltf")):
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, PROPS_DIR).replace(os.sep, "/")
                models.append({
                    "name": fn,
                    "cat": "props",
                    "size_mb": f"{os.path.getsize(fp)/1048576:.2f}",
                    "url": "/m/props/" + urllib.parse.quote(rel),
                })

    characters = [
        {
            "name": "Agnikund Guardian",
            "role": "Fire Kingdom Boss / Villain · 2.45 m · Volcanic Basalt + Bronze",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "2K PBR · 22 Bones · 10 Morphs · 9 Anims · 8.92 MB",
            "badge": "built",
            "apose": "/r/refs/guardians/agnikund_guardian_apose.png",
            "turnaround": "/r/qa/NEW_agnikund_guardian_QA.jpg",
            "glb_match": "agnikund_guardian.glb",
            "legacy_label": "Spin & Animate (2K PBR)",
        },
        {
            "name": "Dharagarh Guardian",
            "role": "Earth Kingdom Boss / Villain · 2.45 m · Sandstone + Bronze",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "Rigged · 22 Bones · 10 Morphs · 9 Anims · 7.32 MB",
            "badge": "built",
            "apose": "/r/refs/guardians/dharagarh_guardian_apose.png",
            "turnaround": "/r/qa/NEW_dharagarh_guardian_QA.jpg",
            "glb_match": "dharagarh_guardian.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Arin",
            "role": "Main Hero · 1.78 m",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "V5 Face-Fixed · 22 Bones · 10 Morphs · 9 Anims",
            "badge": "built",
            "apose": "/r/refs/heroes/arin_apose.png",
            "turnaround": "/c/arin_3d_turnaround.jpg",
            "glb_match": "arin.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Maya",
            "role": "Main Hero · 1.72 m",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "V5 Face-Fixed · 22 Bones · 10 Morphs · 9 Anims",
            "badge": "built",
            "apose": "/r/refs/heroes/maya_apose.png",
            "turnaround": "/c/maya_3d_turnaround.jpg",
            "glb_match": "maya.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Devan",
            "role": "Main Hero · 1.80 m",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "V5 Face-Fixed · 22 Bones · 10 Morphs · 9 Anims",
            "badge": "built",
            "apose": "/r/refs/heroes/devan_apose.png",
            "turnaround": "/c/devan_3d_turnaround.jpg",
            "glb_match": "devan.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Ferryman",
            "role": "Side Character / NPC · 1.74 m",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "Rigged · 22 Bones · 10 Morphs · 9 Anims · 8.65 MB",
            "badge": "built",
            "apose": "/r/refs/heroes/ferryman_apose.png",
            "turnaround": "/c/ferryman_3d_turnaround.jpg",
            "glb_match": "ferryman.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Krishna",
            "role": "Divine Cast / Guide · Akashlok · 1.92 m",
            "group": "Rigged & Animated 3D Cast (Ready to Spin & Play on Phone)",
            "status": "Rigged · 22 Bones · 10 Morphs · 9 Anims · 7.13 MB",
            "badge": "built",
            "apose": "/r/refs/heroes/krishna_apose.png",
            "turnaround": "/c/krishna_3d_turnaround.jpg",
            "glb_match": "krishna.glb",
            "legacy_label": "Spin & Animate in 3D",
        },
        {
            "name": "Archivist NPC",
            "role": "Elder Researcher · Pune / Library / Dharagarh",
            "group": "Queued (Quota Reset Needed for Sculpting)",
            "status": "A-Pose Ref Ready · ZeroGPU quota resets in ~23h",
            "badge": "ref",
            "apose": "/r/refs/npcs/archivist_npc_apose.jpg",
        },
    ]

    refs = [
        {"title": "5 Heroes — 2K UV Texture Atlases", "sub": "Embedded textures from Colab Hunyuan3D-2", "url": "/r/qa/TEX_ATLAS_5.jpg", "wide": True, "dark": True},
        {"title": "6 Kingdom PBR Sets (48 Maps)", "sub": "1024x1024 Albedo/Normal/Rough/AO/ORM/Emissive", "url": "/r/qa/PBR_6_KINGDOMS_SHEET.jpg", "wide": True, "dark": True},
        {"title": "All 5 Heroes Comparison QA", "sub": "Baseline turnaround check", "url": "/r/qa/ALL_5_TURNAROUND_QA.jpg", "wide": True, "dark": True},
    ]
    def _exists(url):
        if url.startswith("/r/"):
            return os.path.exists(os.path.join(REPO_ASSETS, url[3:]))
        if url.startswith("/c/"):
            return os.path.exists(os.path.join(CARDS_DIR, url[3:]))
        return False
    for ch in characters:
        if ch.get("turnaround") and not _exists(ch["turnaround"]):
            ch.pop("turnaround", None)
    characters = [ch for ch in characters if _exists(ch["apose"])]
    refs = [r for r in refs if _exists(r["url"])]
    return {"models": models, "characters": characters, "refs": refs}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_file(self, full_path, base_dir):
        real_base = os.path.realpath(base_dir)
        real_target = os.path.realpath(full_path)
        if not (real_target == real_base or real_target.startswith(real_base + os.sep)):
            self.send_error(403, "Forbidden")
            return
        if not os.path.isfile(real_target):
            self.send_error(404, "Not found")
            return
        ctype = mimetypes.guess_type(real_target)[0] or "application/octet-stream"
        data = open(real_target, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        if path in ("/", "/index.html"):
            self._send_file(os.path.join(VIEWER_DIR, "index.html"), VIEWER_DIR)
            return
        if path == "/api/catalog":
            payload = json.dumps(collect_catalog()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)
            return
        for prefix, base in ROOTS.items():
            if path.startswith(prefix):
                rel = path[len(prefix):]
                self._send_file(os.path.join(base, rel), base)
                return
        self.send_error(404, "Not found")


if __name__ == "__main__":
    httpd = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"CHHAYA 3D Gallery serving at http://{HOST}:{PORT}/", flush=True)
    httpd.serve_forever()
