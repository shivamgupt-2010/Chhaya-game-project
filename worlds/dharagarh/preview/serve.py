#!/usr/bin/env python3
"""Static server for the Dharagarh preview (repo root served at /)."""
import os, sys, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = "/storage/emulated/0/DHARAGARH"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)
    def do_POST(self):
        from urllib.parse import urlparse, parse_qs
        import base64
        u = urlparse(self.path)
        if u.path == "/save":
            q = parse_qs(u.query)
            name = os.path.basename(q.get("name", ["shot.jpg"])[0]) or "shot.jpg"
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            os.makedirs(os.path.join(ROOT, "preview/shots"), exist_ok=True)
            with open(os.path.join(ROOT, "preview/shots", name), "wb") as f:
                f.write(body)
            self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":true}')
        elif u.path == "/log":
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n).decode("utf-8", "replace")
            with open(os.path.join(ROOT, "preview/shots/browser.log"), "a") as f:
                f.write(body + "\n")
            self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":true}')
        else:
            self.send_error(404)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
