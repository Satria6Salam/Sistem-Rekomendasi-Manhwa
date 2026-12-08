"""Halaman dan aksi tambahan web: akun, riwayat, favorit, detail, campuran, penilaian, admin."""

from html import escape
from urllib.parse import quote_plus

from rekomendasi import database as db
from rekomendasi.tampilan_html import (CSS, SKRIP, STATUS_ID, STATUS_URUT, _filter, _genres, _link, _pills,
                                       _status)

ISIAN = ["title", "genres", "synopsis", "authors", "status"]


def _angka(x) -> int:
    try:
        n = int(x)
    except (TypeError, ValueError):
        return 0
    return n if 0 <= n < 2**31 else 0


def _csrf(user) -> str:
    return f'<input type="hidden" name="csrf" value="{escape(user["csrf"])}">'


def menu(user) -> str:
    kiri = ('<a class="merek" href="/"><i>M</i>ManhwaRek</a><a href="/">Beranda</a>'
            '<a href="/campuran">Gabung judul</a>')
    if user:
        kiri += '<a href="/riwayat">Riwayat</a><a href="/favorit">Favorit</a>'
        if user["peran"] == "admin":
            kiri += '<a href="/admin">Kelola data</a>'
        kanan = (f'<span class="avatar" aria-hidden="true">{escape(user["username"][:1].upper())}</span>'
                 f'<span class="halo">Halo, {escape(user["username"])}</span><form method="post" action="/keluar">'
                 f'{_csrf(user)}<button>Keluar</button></form>')
    else:
        kanan = '<a href="/masuk">Masuk</a><a class="daftar" href="/daftar">Daftar</a>'
    return f'<nav class="menu"><div class="wrap">{kiri}<div class="kanan">{kanan}</div></div></nav>'


def _kosong(ikon: str, pesan_: str) -> str:
    return (f'<div class="kosong"><b>{ikon}</b><p>{pesan_}</p>'
            f'<a class="btn on" href="/">Cari manhwa</a></div>')


def _kerangka(user, judul: str, isi: str) -> str:
    return (f'<!doctype html><html lang="id"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(judul)}</title>'
            f'<style>{CSS}</style></head><body>{menu(user)}<main class="wrap">{isi}<footer></footer></main>'
            f'{SKRIP}</body></html>')


def pesan(user, teks: str) -> str:
    return _kerangka(user, "Informasi", f'<div class="card box"><b>{escape(teks)}</b></div>')


# ---------------------------------------------------------------- tombol per manhwa
def _tombol_favorit(user, mid: int, sudah: bool, kembali: str) -> str:
    if not user:
        return (f'<a class="btn" href="/masuk?lanjut={quote_plus(kembali)}" title="Masuk untuk menyimpan">'
                f'♡ Favorit</a>')
    return (f'<form method="post" action="/favorit">{_csrf(user)}<input type="hidden" name="id" value="{mid}">'
            f'<input type="hidden" name="kembali" value="{escape(kembali)}">'
            f'<button class="btn{" on" if sudah else ""}">{"♥ Difavoritkan" if sudah else "♡ Favorit"}</button></form>')


def pembuat_aksi(model, user, asal: str, kembali: str):
    """Kembalikan fungsi aksi(indeks, metode) berisi tombol di bawah tiap manhwa.

    metode kosong berarti kartu manhwa sumber (tanpa tombol suka/tidak suka).
    """
    fav, nilai = set(), {}
    if user:
        fav = {r["manhwa_id"] for r in db.jalankan("SELECT manhwa_id FROM favorit WHERE pengguna_id=?", (user["id"],))}
        nilai = {(r["manhwa_id"], r["metode"]): r["nilai"] for r in db.jalankan(
            "SELECT manhwa_id, metode, nilai FROM penilaian WHERE pengguna_id=? AND asal=?", (user["id"], asal))}

    def aksi(idx: int, metode: str) -> str:
        mid, judul = int(model.df.at[idx, "id"]), model.df.at[idx, "title"]
        html = f'<a class="btn" href="/manhwa?id={mid}">Detail</a>'
        if metode:
            html += f'<a class="btn" href="{escape(_link(judul, "keduanya", 5))}">Cari yang mirip</a>'
        html += _tombol_favorit(user, mid, mid in fav, kembali)
        if metode and user:
            for v, label in ((1, "👍 Suka"), (-1, "👎 Tidak suka")):
                html += (f'<form method="post" action="/nilai">{_csrf(user)}'
                         f'<input type="hidden" name="id" value="{mid}"><input type="hidden" name="metode" value="{metode}">'
                         f'<input type="hidden" name="asal" value="{escape(asal)}">'
                         f'<input type="hidden" name="nilai" value="{v}">'
                         f'<input type="hidden" name="kembali" value="{escape(kembali)}">'
                         f'<button class="btn{" on" if nilai.get((mid, metode)) == v else ""}">{label}</button></form>')
        return f'<div class="aksi">{html}</div>'

    return aksi


def ubah_favorit(user, mid) -> None:
    kunci = (user["id"], _angka(mid))
    if db.jalankan("SELECT 1 FROM favorit WHERE pengguna_id=? AND manhwa_id=?", kunci):
        db.jalankan("DELETE FROM favorit WHERE pengguna_id=? AND manhwa_id=?", kunci)
    elif db.jalankan("SELECT 1 FROM manhwa WHERE id=?", kunci[1:]):
        db.jalankan("INSERT OR IGNORE INTO favorit VALUES(?,?)", kunci)


def ubah_nilai(user, asal: str, mid, metode: str, nilai: str) -> None:
    if nilai not in ("1", "-1") or metode not in ("cosine", "euclidean") or not asal:
        return
    kunci = (user["id"], asal[:600], _angka(mid), metode)
    syarat = "pengguna_id=? AND asal=? AND manhwa_id=? AND metode=?"
    lama = db.jalankan(f"SELECT nilai FROM penilaian WHERE {syarat}", kunci)
    if lama and lama[0]["nilai"] == int(nilai):  # klik lagi = batal
        db.jalankan(f"DELETE FROM penilaian WHERE {syarat}", kunci)
    else:
        db.jalankan("INSERT OR REPLACE INTO penilaian VALUES(?,?,?,?,?)", (*kunci, int(nilai)))


# ---------------------------------------------------------------- saran, detail, campuran
def saran(model, q: str) -> list[str]:
    q = q.strip().lower()
    if len(q) < 2:
        return []
    judul = model.df["title"].tolist()
    cocok = [t for t in judul if q in t.lower()]
    cocok.sort(key=lambda t: (not t.lower().startswith(q), len(t)))
    return cocok[:8] or model.saran_judul(q)


def detail(model, user, mid, kembali: str) -> tuple[str, int]:
    baris = model.df.index[model.df["id"] == _angka(mid)]
    if not len(baris):
        return pesan(user, "Manhwa tidak ditemukan."), 404
    idx = int(baris[0])
    r = model.df.iloc[idx]
    isi = (f'<div class="card box"><h2>{escape(r["title"])}</h2>'
           f'<div class="pills">{_status(r["status"])}{_pills(_genres(r["genres"]))}</div>'
           f'<p><b>Penulis:</b> {escape(r["authors"] or "-")}</p>'
           f'<p style="white-space:pre-line">{escape(r["synopsis"] or "Belum ada sinopsis.")}</p>'
           f'<div class="aksi"><a class="btn on" href="{escape(_link(r["title"], "keduanya", 5))}">Cari yang mirip</a>'
           f'<a class="btn" href="/campuran?judul={quote_plus(r["title"])}">Gabungkan dengan judul lain</a>'
           f'{_tombol_favorit(user, int(r["id"]), _difavoritkan(user, int(r["id"])), kembali)}</div></div>')
    return _kerangka(user, r["title"], isi), 200


def _difavoritkan(user, mid: int) -> bool:
    return bool(user and db.jalankan("SELECT 1 FROM favorit WHERE pengguna_id=? AND manhwa_id=?", (user["id"], mid)))


def campuran(model, user, judul: list[str], metode: str, top: str, genre: str, status: str, kembali: str) -> str:
    """Rekomendasi dari beberapa judul sekaligus (maksimal 5)."""
    metode = metode if metode in ("cosine", "euclidean") else "cosine"
    top = max(1, min(20, _angka(top) or 5))
    judul = [j.strip() for j in judul if j.strip()][:5]
    idx, gagal = [], []
    for j in judul:
        i = model.cari_judul(j)
        if i is None:
            gagal.append(j)
        elif i not in idx:
            idx.append(i)

    nama = [model.df.at[i, "title"] for i in idx]
    isian = "".join(
        f'<div class="field"><input type="text" name="judul" data-saran autocomplete="off" '
        f'placeholder="Judul ke-{n + 1}{"" if n < 2 else " (boleh kosong)"}" style="padding-left:12px" '
        f'value="{escape(judul[n] if n < len(judul) else "")}"></div>' for n in range(5))
    opsi = "".join(f'<option value="{k}"{" selected" if k == metode else ""}>{v}</option>'
                   for k, v in (("cosine", "Cosine Similarity"), ("euclidean", "Euclidean Distance")))
    isi = (f'<div class="card box"><h2>Rekomendasi dari beberapa judul</h2>'
           f'<p class="note">Isi 2 sampai 5 manhwa kesukaanmu. Hasilnya mengikuti gabungan selera dari semuanya.</p>'
           f'<form class="form" method="get" action="/campuran">{isian}'
           f'<div><label>Metode</label><select name="metode">{opsi}</select></div>'
           f'<div><label>Jumlah</label><input type="number" name="top" min="1" max="20" value="{top}"></div>'
           f'{_filter(model, genre, status)}<button>Cari rekomendasi</button></form></div>')
    if gagal:
        isi += f'<div class="card err"><b>Tidak ditemukan: {escape(", ".join(gagal))}</b></div>'
    if len(idx) >= 2:
        asal = " + ".join(nama)
        if user:
            for n in nama:
                catat_riwayat(user, n)
        aksi = pembuat_aksi(model, user, asal, kembali)
        genre_pilihan = {g for i in idx for g in _genres(model.df.at[i, "genres"])}
        hasil = model.rekomendasi_dari(idx, metode, top, genre, status)
        baris = ""
        for r in hasil:
            skor = (f"kemiripan {r.skor * 100:.1f}%" if metode == "cosine" else f"jarak {r.skor:.2f}").replace(".", ",")
            baris += (f'<div class="baris"><div><b>{r.peringkat}. {escape(r.judul)}</b> · {skor}'
                      f'<div class="pills">{_status(r.status)}{_pills(_genres(r.genre), genre_pilihan)}</div>'
                      f'{aksi(r.indeks, metode)}</div></div>')
        isi += (f'<div class="card box list"><h2>Cocok untuk selera: {escape(asal)}</h2>'
                f'{baris or "<p>Tidak ada manhwa yang cocok dengan filter ini.</p>"}</div>')
    elif judul:
        isi += '<div class="card box">Isi minimal 2 judul yang berbeda.</div>'
    return _kerangka(user, "Gabung beberapa judul", isi)


# ---------------------------------------------------------------- akun, riwayat, favorit
def form_akun(user, jenis: str, galat: str = "", nama: str = "", lanjut: str = "") -> str:
    daftar = jenis == "daftar"
    q = f"?lanjut={quote_plus(lanjut)}" if lanjut else ""
    tab = "".join(f'<a href="/{k}{escape(q)}"{" class=aktif" if k == jenis else ""}>{v}</a>'
                  for k, v in (("masuk", "Masuk"), ("daftar", "Daftar")))

    def sandi(nama_, id_, label, isi_otomatis):
        return (f'<div><label for="{id_}">{label}</label><div class="sandi">'
                f'<input type="password" id="{id_}" name="{nama_}" required autocomplete="{isi_otomatis}"'
                f'{" minlength=6" if daftar else ""}><button type="button">Lihat</button></div>')

    form = (f'<form class="form" method="post" action="/{jenis}">'
            f'<input type="hidden" name="lanjut" value="{escape(lanjut)}">'
            f'<div><label for="username">Username</label><input type="text" id="username" name="username" required '
            f'maxlength="30" autocomplete="username" value="{escape(nama)}"{"" if nama else " autofocus"}'
            f'{" minlength=3" if daftar else ""}>'
            + ('<div class="petunjuk">3 sampai 30 karakter.</div>' if daftar else "") + "</div>"
            + sandi("sandi", "sandi", "Password", "new-password" if daftar else "current-password"))
    if daftar:
        form += ('<div class="kuat"><i></i></div><div class="petunjuk" id="ket-sandi">Minimal 6 karakter.</div></div>'
                 + sandi("sandi2", "sandi2", "Ulangi password", "new-password")
                 + '<div class="petunjuk" id="ket-sama"></div></div>')
    else:
        form += "</div>"
    form += ('<label class="cek"><input type="checkbox" name="ingat" value="1">Tetap masuk selama 30 hari</label>'
             f'<button>{"Buat akun" if daftar else "Masuk"}</button></form>')
    isi = ('<div class="card auth"><div class="info">'
           f'<h2>{"Buat akun gratis" if daftar else "Selamat datang kembali"}</h2>'
           '<p>Simpan bacaan favorit dan temukan manhwa berikutnya.</p><ul>'
           '<li>Simpan manhwa ke favorit</li><li>Lihat riwayat pencarian</li>'
           '<li>Nilai hasil rekomendasi</li></ul></div>'
           f'<div class="isi"><div class="tab">{tab}</div>'
           + (f'<p class="galat" role="alert">{escape(galat)}</p>' if galat else "") + form
           + ('<p class="note">Akun pertama yang dibuat otomatis menjadi admin.</p>' if daftar else "")
           + '<p class="note"><a href="/">Lanjut tanpa akun</a></p></div></div>')
    return _kerangka(user, "Daftar akun" if daftar else "Masuk", isi)


def catat_riwayat(user, judul: str) -> None:
    akhir = db.jalankan("SELECT judul FROM riwayat WHERE pengguna_id=? ORDER BY id DESC LIMIT 1", (user["id"],))
    if not akhir or akhir[0]["judul"] != judul:  # muat ulang halaman tidak dicatat dua kali
        db.jalankan("INSERT INTO riwayat(pengguna_id, judul) VALUES(?,?)", (user["id"], judul))


def riwayat(user) -> str:
    data = db.jalankan("SELECT judul, waktu FROM riwayat WHERE pengguna_id=? ORDER BY id DESC LIMIT 50", (user["id"],))
    baris = "".join(f'<div class="baris"><a href="{escape(_link(r["judul"], "keduanya", 5))}">{escape(r["judul"])}</a>'
                    f'<span class="note">{escape(r["waktu"][:16])}</span></div>' for r in data)
    hapus = (f'<form method="post" action="/riwayat/hapus" onsubmit="return confirm(\'Hapus semua riwayat?\')">'
             f'{_csrf(user)}<button>Hapus riwayat</button></form>') if data else ""
    return _kerangka(user, "Riwayat", f'<div class="card box list"><h2>Riwayat pencarian</h2>'
                                      f'{baris or _kosong("🕘", "Belum ada pencarian.")}{hapus}</div>')


def favorit(model, user) -> str:
    data = db.jalankan("SELECT m.id, m.title, m.genres, m.status FROM favorit f JOIN manhwa m ON m.id=f.manhwa_id "
                       "WHERE f.pengguna_id=? ORDER BY m.title", (user["id"],))
    baris = "".join(
        f'<div class="baris"><div><a href="/manhwa?id={r["id"]}"><b>{escape(r["title"])}</b></a>'
        f'<div class="pills">{_status(r["status"])}{_pills(_genres(r["genres"]))}</div></div>'
        f'<div class="aksi"><a class="btn" href="{escape(_link(r["title"], "keduanya", 5))}">Cari yang mirip</a>'
        f'{_tombol_favorit(user, r["id"], True, "/favorit")}</div></div>' for r in data)
    gabung = ""
    if len(data) >= 2:
        q = "&".join(f"judul={quote_plus(r['title'])}" for r in data[:5])
        gabung = f'<p><a class="btn on" href="/campuran?{escape(q)}">Rekomendasi dari favoritku</a></p>'
    return _kerangka(user, "Favorit", f'<div class="card box list"><h2>Favorit saya</h2>{gabung}'
                                      f'{baris or _kosong("♡", "Belum ada favorit. Tekan tombol Favorit pada manhwa yang kamu suka.")}</div>')


# ---------------------------------------------------------------- admin
def admin(user, cari: str, ok: str) -> str:
    data = db.jalankan("SELECT id, title FROM manhwa WHERE instr(lower(title), lower(?)) > 0 ORDER BY id DESC LIMIT 30",
                       (cari,)) if cari else db.jalankan("SELECT id, title FROM manhwa ORDER BY id DESC LIMIT 15")
    baris = "".join(f'<div class="baris"><a href="/manhwa?id={r["id"]}">{escape(r["title"])}</a>'
                    f'<a class="btn" href="/admin/manhwa?id={r["id"]}">Ubah</a></div>' for r in data)
    rekap = {r["metode"]: r for r in db.jalankan(
        "SELECT metode, SUM(nilai=1) AS suka, SUM(nilai=-1) AS tidak FROM penilaian GROUP BY metode")}
    tabel = ""
    for kode, nama in (("cosine", "Cosine Similarity"), ("euclidean", "Euclidean Distance")):
        s, t = (rekap[kode]["suka"], rekap[kode]["tidak"]) if kode in rekap else (0, 0)
        persen = f"{s / (s + t) * 100:.0f}%" if s + t else "-"
        tabel += f"<tr><th>{nama}</th><td>👍 {s}</td><td>👎 {t}</td><td>disukai: {persen}</td></tr>"
    isi = ((f'<div class="card box">Data tersimpan dan vektor sudah dihitung ulang.</div>' if ok else "")
           + f'<div class="card box"><h2>Penilaian pengguna</h2><table>{tabel}</table></div>'
             f'<div class="card box list"><h2>Data manhwa</h2><p><a class="btn on" href="/admin/manhwa">+ Tambah manhwa</a></p>'
             f'<form class="form" method="get" action="/admin"><input type="text" name="cari" placeholder="Cari judul untuk diubah" '
             f'value="{escape(cari)}"><button>Cari</button></form>{baris or "<p>Tidak ada.</p>"}</div>')
    return _kerangka(user, "Kelola data", isi)


def form_manhwa(user, mid: str, galat: str = "", nilai: dict | None = None) -> str:
    mid = _angka(mid)
    if nilai is None:
        lama = db.jalankan("SELECT * FROM manhwa WHERE id=?", (mid,))
        nilai = dict(lama[0]) if lama else {}
    v = {k: escape(nilai.get(k) or "") for k in ISIAN}
    status = "".join(f'<option value="{s}"{" selected" if s == nilai.get("status") else ""}>{STATUS_ID[s]}</option>'
                     for s in STATUS_URUT)
    judul = "Ubah manhwa" if mid else "Tambah manhwa"
    isi = (f'<div class="card box"><h2>{judul}</h2>' + (f'<p class="card err">{escape(galat)}</p>' if galat else "")
           + f'<form class="form" method="post" action="/admin/manhwa">{_csrf(user)}'
             f'<input type="hidden" name="id" value="{mid or ""}">'
             f'<div><label>Judul</label><input type="text" name="title" required value="{v["title"]}"></div>'
             f'<div><label>Genre (pisahkan dengan koma)</label><input type="text" name="genres" required value="{v["genres"]}"></div>'
             f'<div><label>Sinopsis (bahasa Inggris, seperti data lain)</label><textarea name="synopsis" required>{v["synopsis"]}</textarea></div>'
             f'<div><label>Penulis</label><input type="text" name="authors" value="{v["authors"]}"></div>'
             f'<div><label>Status</label><select name="status">{status}</select></div>'
             f'<button>Simpan</button></form></div>')
    return _kerangka(user, judul, isi)


def simpan_manhwa(f) -> str:
    """Simpan form admin. Kembalikan pesan galat, atau "" bila berhasil."""
    data = {k: f(k) for k in ISIAN}
    data["genres"] = ",".join(g.strip() for g in data["genres"].split(",") if g.strip())
    mid = _angka(f("id"))
    if not (data["title"] and data["genres"] and data["synopsis"]):
        return "Judul, genre, dan sinopsis wajib diisi."
    if data["status"] not in STATUS_URUT:
        return "Status tidak dikenal."
    if db.jalankan("SELECT 1 FROM manhwa WHERE lower(title)=lower(?) AND id<>?", (data["title"], mid)):
        return "Judul itu sudah ada."
    nilai = tuple(data[k] for k in ISIAN)
    if mid:
        db.jalankan("UPDATE manhwa SET title=?, genres=?, synopsis=?, authors=?, status=? WHERE id=?", (*nilai, mid))
    else:
        db.jalankan("INSERT INTO manhwa(title, genres, synopsis, authors, status, members) VALUES(?,?,?,?,?,'0')", nilai)
    return ""
