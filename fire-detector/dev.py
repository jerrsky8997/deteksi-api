"""Jalankan lokal: python dev.py  →  buka http://localhost:3000
(Di Vercel file ini tidak dipakai; cuma untuk tes di laptop.)"""
import os, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "api"))
from detect import handler as ApiHandler

class Dev(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=os.path.join(os.path.dirname(__file__), "public"), **k)
    def do_POST(self):
        if self.path.startswith("/api/detect"):
            return ApiHandler.do_POST(self)
        self.send_error(404)
    _send = ApiHandler._send

if __name__ == "__main__":
    print("http://localhost:3000")
    ThreadingHTTPServer(("", 3000), Dev).serve_forever()
