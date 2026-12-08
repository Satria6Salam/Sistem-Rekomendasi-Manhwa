"""
Tampilan web (HTML) sistem rekomendasi manhwa.

Jalankan:
    python web.py
lalu buka http://127.0.0.1:8765 di browser (atau --port=NNNN) (terbuka otomatis).
Hanya memakai pustaka bawaan Python untuk server dan database-nya.
Akun pertama yang didaftarkan menjadi admin.
"""

import json
import sqlite3
import sys
import threading
import time
import webbrowser
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

from rekomendasi import database as db
from rekomendasi import halaman_web as hw
from rekomendasi.recommender import ManhwaRecommender
from rekomendasi.tampilan_html import halaman

HOST = "127.0.0.1"
PORT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--port=")), 8765))

print("Menyiapkan database dan membangun model...", flush=True)
db.siapkan()
MODEL = ManhwaRecommender(df=db.data_manhwa())
KUNCI = threading.Lock()
GAGAL: dict[str, list] = {}  # username -> [jumlah salah, waktu terakhir]
print(f"Model siap: {len(MODEL.df)} manhwa.", flush=True)


def bangun_ulang() -> None:
    """Hitung ulang vektor setelah data manhwa ditambah atau diubah."""
    global MODEL
    with KUNCI:
        MODEL = ManhwaRecommender(df=db.data_manhwa())


class Handler(BaseHTTPRequestHandler):
    # ------------------------------------------------------------ dasar
    def _pengguna(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        return db.pengguna_sesi(c["sesi"].value) if "sesi" in c else None

    def _kirim(self, isi: str, kode: int = 200, tipe: str = "text/html"):
        body = isi.encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", f"{tipe}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _ke(self, tujuan: str, cookie: str | None = None, info: str = ""):
        # hanya alamat di situs ini sendiri
        if not tujuan.startswith("/") or tujuan.startswith("//") or any(c in tujuan for c in "\\\r\n"):
            tujuan = "/"
        self.send_response(303)
        self.send_header("Location", quote(tujuan, safe="/?=&%+:,#"))
        if cookie is not None:
            self.send_header("Set-Cookie", cookie)
        if info:  # pemberitahuan singkat di halaman berikutnya
            self.send_header("Set-Cookie", f"info={info}; Path=/; Max-Age=30; SameSite=Strict")
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ------------------------------------------------------------ GET
    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        satu = lambda k, d="": q.get(k, [d])[0]
        model, user, jalur = MODEL, self._pengguna(), url.path

        if jalur == "/":
            metode = satu("metode", "keduanya")
            if metode not in ("cosine", "euclidean", "keduanya"):
                metode = "keduanya"
            try:
                top = max(1, min(20, int(satu("top", "5"))))
            except ValueError:
                top = 5
            judul = satu("judul")
            idx = model.cari_judul(judul)
            asal = model.df.at[idx, "title"] if idx is not None else ""
            if user and asal:
                hw.catat_riwayat(user, asal)
            aksi = hw.pembuat_aksi(model, user, asal, self.path)
            return self._kirim(halaman(model, judul, metode, top, genre=satu("genre"), status=satu("status"),
                                       nav=hw.menu(user), aksi=aksi))
        if jalur == "/api/saran":
            return self._kirim(json.dumps(hw.saran(model, satu("q"))), tipe="application/json")
        if jalur == "/manhwa":
            return self._kirim(*hw.detail(model, user, satu("id"), self.path))
        if jalur == "/campuran":
            return self._kirim(hw.campuran(model, user, q.get("judul", []), satu("metode", "cosine"),
                                           satu("top", "5"), satu("genre"), satu("status"), self.path))
        if jalur in ("/masuk", "/daftar"):
            if user:
                return self._ke("/")
            return self._kirim(hw.form_akun(user, jalur[1:], lanjut=satu("lanjut")))

        # halaman di bawah ini perlu login
        if jalur in ("/riwayat", "/favorit", "/admin", "/admin/manhwa"):
            if not user:
                return self._ke(f"/masuk?lanjut={jalur}")
            if jalur == "/riwayat":
                return self._kirim(hw.riwayat(user))
            if jalur == "/favorit":
                return self._kirim(hw.favorit(model, user))
            if user["peran"] != "admin":
                return self._kirim(hw.pesan(user, "Halaman ini hanya untuk admin."), 403)
            if jalur == "/admin":
                return self._kirim(hw.admin(user, satu("cari"), satu("ok")))
            return self._kirim(hw.form_manhwa(user, satu("id")))
        self._kirim(hw.pesan(user, "Halaman tidak ditemukan."), 404)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        jalur = urlparse(self.path).path
        try:
            panjang = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            panjang = -1
        if not 0 <= panjang <= 100_000:
            return self._kirim("Data terlalu besar.", 413, "text/plain")
        q = parse_qs(self.rfile.read(panjang).decode("utf-8", "replace"))
        f = lambda k: q.get(k, [""])[0].strip()
        user = self._pengguna()

        # tolak kiriman dari situs lain
        asal = self.headers.get("Origin")
        if asal and urlparse(asal).netloc != self.headers.get("Host"):
            return self._kirim("Permintaan ditolak.", 403, "text/plain")

        if jalur in ("/masuk", "/daftar"):
            nama, sandi, lanjut = f("username"), q.get("sandi", [""])[0], f("lanjut")

            def ulang(pesan):
                return self._kirim(hw.form_akun(None, jalur[1:], pesan, nama, lanjut))

            if jalur == "/daftar":
                if not 3 <= len(nama) <= 30:
                    return ulang("Username harus 3 sampai 30 karakter.")
                if len(sandi) < 6:
                    return ulang("Password minimal 6 karakter.")
                if sandi != q.get("sandi2", [""])[0]:
                    return ulang("Kedua password belum sama.")
                try:
                    uid = db.daftar_akun(nama, sandi)
                except sqlite3.IntegrityError:
                    return ulang("Username sudah dipakai. Pilih yang lain.")
            else:
                salah = GAGAL.get(nama.lower(), [0, 0])
                if salah[0] >= 5 and time.time() - salah[1] < 60:
                    return ulang("Terlalu banyak percobaan. Tunggu satu menit.")
                uid = db.cek_akun(nama, sandi)
                if uid is None:
                    GAGAL[nama.lower()] = [salah[0] + 1, time.time()]
                    return ulang("Username atau password salah.")
                GAGAL.pop(nama.lower(), None)
            lama = "; Max-Age=2592000" if f("ingat") else ""
            return self._ke(lanjut or "/", f"sesi={db.buat_sesi(uid)}; Path=/; HttpOnly; SameSite=Strict{lama}",
                            jalur[1:])

        if not user:
            return self._ke("/masuk")
        if f("csrf") != user["csrf"]:
            return self._kirim("Sesi tidak valid, muat ulang halaman.", 403, "text/plain")

        if jalur == "/keluar":
            db.jalankan("DELETE FROM sesi WHERE token=?", (user["token"],))
            return self._ke("/", "sesi=; Path=/; Max-Age=0", "keluar")
        if jalur == "/favorit":
            hw.ubah_favorit(user, f("id"))
            return self._ke(f("kembali"), info="favorit")
        if jalur == "/nilai":
            hw.ubah_nilai(user, f("asal"), f("id"), f("metode"), f("nilai"))
            return self._ke(f("kembali"), info="nilai")
        if jalur == "/riwayat/hapus":
            db.jalankan("DELETE FROM riwayat WHERE pengguna_id=?", (user["id"],))
            return self._ke("/riwayat", info="riwayat")
        if jalur == "/admin/manhwa" and user["peran"] == "admin":
            galat = hw.simpan_manhwa(f)
            if galat:
                return self._kirim(hw.form_manhwa(user, f("id"), galat, {k: f(k) for k in hw.ISIAN}))
            bangun_ulang()
            return self._ke("/admin?ok=1", info="data")
        self._kirim("Ditolak.", 403, "text/plain")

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
