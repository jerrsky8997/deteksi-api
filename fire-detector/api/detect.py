import json
import os
import sys
from http.server import BaseHTTPRequestHandler

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from _fire import run_all  # noqa: E402

MAX_BYTES = 4_400_000  # batas body Vercel Functions ~4,5 MB


class handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, {"ok": True, "opencv": cv2.__version__})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        if length <= 0:
            return self._send(400, {"error": "Tidak ada gambar yang dikirim."})
        if length > MAX_BYTES:
            return self._send(413, {"error": "Gambar terlalu besar (maks ±4 MB)."})

        data = self.rfile.read(length)
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return self._send(400, {"error": "File bukan gambar yang valid (pakai JPG/PNG/WEBP/BMP)."})

        try:
            self._send(200, run_all(img))
        except Exception as e:  # noqa: BLE001
            self._send(500, {"error": f"Gagal memproses gambar: {e}"})
