"""
Tampilan web (HTML) sistem rekomendasi manhwa.

Jalankan:
    python web.py
lalu buka http://127.0.0.1:8765 di browser (atau --port=NNNN) (terbuka otomatis).
Hanya memakai pustaka bawaan Python untuk server-nya.
"""

import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from rekomendasi.recommender import ManhwaRecommender
from rekomendasi.tampilan_html import halaman

HOST = "127.0.0.1"
PORT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--port=")), 8765))

print("Memuat dataset dan membangun model...", flush=True)
MODEL = ManhwaRecommender()
print(f"Model siap: {len(MODEL.df)} manhwa.", flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/":
            self.send_error(404, "Halaman tidak ditemukan")
            return
        q = parse_qs(url.query)
        judul = q.get("judul", [""])[0]
        metode = q.get("metode", ["keduanya"])[0]
        if metode not in ("cosine", "euclidean", "keduanya"):
            metode = "keduanya"
        try:
            top = max(1, min(20, int(q.get("top", ["5"])[0])))
        except ValueError:
            top = 5
        body = halaman(MODEL, judul, metode, top).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # log singkat
        sys.stdout.write(f"{self.address_string()} {fmt % args}\n")


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    alamat = f"http://{HOST}:{PORT}"
    print(f"Buka {alamat} di browser. Tekan Ctrl+C untuk berhenti.")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(alamat)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
