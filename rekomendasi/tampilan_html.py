"""Membuat halaman HTML untuk hasil rekomendasi manhwa."""

from html import escape
from urllib.parse import quote_plus

from rekomendasi.recommender import ManhwaRecommender, case_folding, gabung_teks, preprocess, stopword_removal, tokenizing

CSS = """
:root{
  --bg:#f5f4fa;--surface:#ffffff;--surface-2:#f0eef8;--ink:#1d1b36;--muted:#62607e;--line:#e3e0f0;
  --brand:#4b44c9;--brand-ink:#ffffff;--brand-soft:#ecebfd;--accent:#e2574c;--accent-soft:#fdeceb;
  --good:#1f9d77;--good-soft:#e3f6ef;--warn:#c27c0e;--warn-soft:#fdf3df;--hero:#16142e;--hero-ink:#f3f2ff;
  --hero-muted:#b9b5e6;--shadow:0 1px 2px rgba(20,18,50,.06),0 8px 24px rgba(20,18,50,.06);
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0f0e1c;--surface:#1a1930;--surface-2:#23213d;--ink:#ecebf8;--muted:#a3a0c2;--line:#2e2c4c;
  --brand:#8f88ff;--brand-ink:#13122a;--brand-soft:#2a2850;--accent:#ff8378;--accent-soft:#3a2230;
  --good:#4fd1a5;--good-soft:#173a31;--warn:#f0b44c;--warn-soft:#3a2f17;--hero:#0a0915;--hero-ink:#f3f2ff;
  --hero-muted:#a9a5d8;--shadow:none;
}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.45}
a{color:var(--brand)}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
/* grafik */
.chartbox{display:grid;gap:28px;padding:18px;margin-bottom:18px}
.chartbox.two{grid-template-columns:1fr 1fr}
.chart h3{margin:0 0 2px;font-size:16px}
.chart .cap{margin:6px 0 0;font-size:13px;color:var(--muted)}
@media(max-width:760px){.chartbox.two{grid-template-columns:1fr}}
/* hero */
.hero{background:var(--hero);color:var(--hero-ink);padding:40px 0 88px}
.hero .eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--hero-muted);font-weight:700}
.hero h1{margin:8px 0 8px;font-size:clamp(26px,4vw,38px);line-height:1.15;font-weight:800;letter-spacing:-.01em}
.hero p{margin:0;color:var(--hero-muted);max-width:640px}
.stats{display:flex;flex-wrap:wrap;gap:22px;margin-top:22px}
.stat b{display:block;font-size:22px;color:#fff}
.stat span{font-size:12.5px;color:var(--hero-muted)}
/* search */
.search{background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);
  padding:18px;margin-top:-60px;position:relative}
.search form{display:grid;grid-template-columns:1fr 210px 90px auto;gap:12px;align-items:end}
label{display:block;font-size:12.5px;font-weight:700;color:var(--muted);margin-bottom:6px}
.field{position:relative}
.field svg{position:absolute;left:12px;top:50%;transform:translateY(-50%);color:var(--muted)}
input,select{font:inherit;color:var(--ink);background:var(--surface);border:1px solid var(--line);
  border-radius:10px;padding:11px 12px;width:100%;outline:none}
.field input{padding-left:38px}
input:focus,select:focus{border-color:var(--brand);box-shadow:0 0 0 3px var(--brand-soft)}
button{font:inherit;font-weight:700;background:var(--brand);color:var(--brand-ink);border:0;border-radius:10px;
  padding:12px 20px;cursor:pointer;white-space:nowrap}
button:hover{filter:brightness(1.08)}
button[disabled]{opacity:.7;cursor:wait}
.chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:14px;font-size:13px;color:var(--muted)}
.chip{display:inline-block;text-decoration:none;color:var(--ink);background:var(--surface-2);border:1px solid var(--line);
  border-radius:999px;padding:4px 11px;font-size:13px}
.chip:hover{border-color:var(--brand);color:var(--brand)}
/* sections */
.section-title{font-size:13px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:30px 0 12px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow)}
/* how it works */
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.step{padding:16px}
.step .n{width:30px;height:30px;border-radius:50%;background:var(--brand-soft);color:var(--brand);font-weight:800;
  display:flex;align-items:center;justify-content:center;margin-bottom:10px}
.step h3{margin:0 0 4px;font-size:16px}
.step p{margin:0;color:var(--muted);font-size:14px}
/* source manhwa */
.source{display:grid;grid-template-columns:96px 1fr;gap:18px;padding:18px}
.cover{width:96px;height:128px;border-radius:12px;display:flex;align-items:center;justify-content:center;
  font-size:30px;font-weight:800;color:#fff;letter-spacing:.02em}
.source h2{margin:2px 0 6px;font-size:24px;line-height:1.2}
.source p{margin:10px 0 0;color:var(--muted);font-size:14.5px}
.byline{color:var(--muted);font-size:13px;margin-top:6px}
.pills{display:flex;flex-wrap:wrap;gap:6px}
.pill{font-size:12px;font-weight:600;padding:2px 9px;border-radius:999px;background:var(--surface-2);color:var(--muted);border:1px solid var(--line)}
.pill.hit{background:var(--brand-soft);color:var(--brand);border-color:transparent}
.badge{font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:6px;white-space:nowrap}
.st-Finished{background:var(--good-soft);color:var(--good)}
.st-Publishing{background:var(--brand-soft);color:var(--brand)}
.st-other{background:var(--warn-soft);color:var(--warn)}
/* results */
.summary{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:18px 0 0;color:var(--muted);font-size:14px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:14px}
.cols.one{grid-template-columns:1fr}
.col-head{padding:16px 18px;border-bottom:1px solid var(--line)}
.col-head .tag{font-size:11.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase}
.col-head h3{margin:3px 0 2px;font-size:19px}
.col-head .rule{color:var(--muted);font-size:13px}
.cos .tag{color:var(--brand)} .euc .tag{color:var(--accent)}
.item{display:grid;grid-template-columns:34px 1fr auto;gap:12px;padding:14px 18px;border-bottom:1px solid var(--line)}
.item:last-child{border-bottom:0}
.rank{width:30px;height:30px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:14px}
.cos .rank{background:var(--brand-soft);color:var(--brand)} .euc .rank{background:var(--accent-soft);color:var(--accent)}
.item h4{margin:2px 0 6px;font-size:15.5px;line-height:1.3}
.item .row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.words{margin-top:8px;font-size:12.5px;color:var(--muted)}
.words code{font-family:inherit;background:var(--surface-2);border-radius:5px;padding:1px 6px;margin:0 2px;color:var(--ink)}
.score{text-align:right;min-width:92px}
.score b{display:block;font-size:20px;font-variant-numeric:tabular-nums;line-height:1.1}
.score small{color:var(--muted);font-size:11.5px}
.meter{height:6px;border-radius:3px;background:var(--surface-2);margin-top:6px;overflow:hidden}
.meter i{display:block;height:100%;border-radius:3px}
.cos .meter i{background:var(--brand)} .euc .meter i{background:var(--accent)}
.both{font-size:11px;font-weight:700;color:var(--good);background:var(--good-soft);border-radius:6px;padding:2px 7px}
.howto{margin-top:10px;font-size:13.5px;color:var(--muted);background:var(--surface-2);border-radius:10px;padding:10px 12px}
.why{margin-top:8px;font-size:13px;color:var(--muted)}
.why b{color:var(--ink);font-weight:700}
.why code,.legend code{font-family:inherit;background:var(--surface-2);border:1px solid var(--line);border-radius:5px;
  padding:0 6px;margin:0 1px;color:var(--ink);font-size:12.5px}
.legend{padding:14px 18px;font-size:14px}
.legend ul{margin:8px 0 0;padding-left:0;list-style:none;display:grid;gap:6px;color:var(--muted)}
.legend li{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.verdict{margin-top:18px;padding:16px 18px;border-left:0;background:var(--good-soft);border-color:transparent}
.verdict b:first-child{font-size:16px}
.verdict p{margin:8px 0 0;font-size:14.5px}
.note{font-weight:400;font-size:12.5px;color:var(--muted);margin-top:4px}
p.note{font-size:14px;margin:10px 0 0}
/* details */
details{margin-top:18px;padding:14px 18px}
summary{cursor:pointer;font-weight:700}
table{border-collapse:collapse;width:100%;margin-top:12px;font-size:14px}
th,td{border-top:1px solid var(--line);padding:10px;text-align:left;vertical-align:top}
th{width:190px;color:var(--muted);font-weight:700}
.kata{display:inline-block;background:var(--surface-2);border-radius:6px;padding:1px 7px;margin:2px;font-size:12.5px}
.err{margin-top:24px;padding:16px 18px;border-color:var(--accent);background:var(--accent-soft)}
.err b{color:var(--accent)}
footer{color:var(--muted);font-size:12.5px;text-align:center;padding:36px 0}
@media (max-width:860px){
  .search form{grid-template-columns:1fr 1fr}
  .search form .f-judul{grid-column:1/-1}
  .search form button{grid-column:1/-1}
  .cols{grid-template-columns:1fr}
  .steps{grid-template-columns:1fr 1fr}
}
@media (max-width:520px){
  .steps{grid-template-columns:1fr}
  .source{grid-template-columns:1fr}
  .cover{width:72px;height:96px;font-size:24px}
  .item{grid-template-columns:30px 1fr}
  .score{grid-column:2;text-align:left;display:flex;gap:10px;align-items:baseline}
  .score .meter{flex:1}
  th{width:auto}
}
"""

SEARCH_ICON = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
               'aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>')

STATUS_ID = {"Finished": "Tamat", "Publishing": "Masih terbit", "On Hiatus": "Hiatus", "Discontinued": "Berhenti"}
COVER_COLORS = ["#4b44c9", "#e2574c", "#1f9d77", "#c27c0e", "#7a3fb8", "#2b7bbf", "#b83f78", "#3f8f3f"]


def _potong(teks: str, n: int) -> str:
    return teks if len(teks) <= n else teks[: n - 1].rstrip() + "…"


def _genres(g: str) -> list[str]:
    return [x.strip() for x in g.split(",") if x.strip()]


def _status(s: str) -> str:
    cls = f"st-{s}" if s in ("Finished", "Publishing") else "st-other"
    return f'<span class="badge {cls}">{escape(STATUS_ID.get(s, s or "-"))}</span>'


def _pills(genres: list[str], sorot: set[str] = frozenset()) -> str:
    return "".join(f'<span class="pill{" hit" if g in sorot else ""}">{escape(g)}</span>' for g in genres)


def _inisial(judul: str) -> str:
    kata = [k for k in judul.split() if k[:1].isalnum()]
    return "".join(k[0] for k in kata[:2]).upper() or "?"


def _link(judul: str, metode: str, top: int) -> str:
    return f"/?judul={quote_plus(judul)}&metode={metode}&top={top}"


def _kolom(model, idx_asal, judul, metode, top, genre_asal, judul_lain) -> tuple[str, list[str]]:
    _, hasil = model.rekomendasi(judul, metode, top)
    cos = metode == "cosine"
    jml_genre = []
    if hasil:
        lo, hi = min(r.skor for r in hasil), max(r.skor for r in hasil)
    items = []
    for r in hasil:
        if cos:
            angka, satuan = f"{r.skor * 100:.1f}%".replace(".", ","), "kemiripan"
            lebar = max(3, r.skor * 100)
        else:
            angka, satuan = f"{r.skor:.2f}".replace(".", ","), "jarak"
            lebar = 100 if hi == lo else 35 + 65 * (hi - r.skor) / (hi - lo)
        kata = model.kata_sama(idx_asal, r.indeks, 6)
        kata_html = "".join(f"<code>{escape(k)}</code>" for k in kata) or "—"
        juga = (f'<span class="both">juga di {"Euclidean" if cos else "Cosine"}</span>'
                if r.judul in judul_lain else "")
        g_sama = [g for g in _genres(r.genre) if g in genre_asal]
        jml_genre.append(len(g_sama))
        if g_sama:
            alasan = f"Punya {len(g_sama)} genre yang sama ({escape(', '.join(g_sama))})"
        else:
            alasan = "Tidak punya genre yang sama; kemiripannya hanya dari kata di sinopsis"
        items.append(
            f'<div class="item"><div class="rank">{r.peringkat}</div>'
            f'<div><h4><a href="{escape(_link(r.judul, "keduanya", top))}" style="color:inherit;text-decoration:none">'
            f'{escape(r.judul)}</a></h4>'
            f'<div class="row">{_status(r.status)}{_pills(_genres(r.genre), genre_asal)}{juga}</div>'
            f'<div class="why"><b>Mengapa direkomendasikan?</b> {alasan}, dan sama-sama sering memakai kata: '
            f'{kata_html}</div></div>'
            f'<div class="score"><b>{angka}</b><small>{satuan}</small>'
            f'<div class="meter"><i style="width:{lebar:.0f}%"></i></div></div></div>'
        )
    nama = "Cosine Similarity" if cos else "Euclidean Distance"
    tag = "Metode utama di artikel" if cos else "Metode pembanding"
    if cos:
        aturan = "Makin BESAR persentasenya, makin mirip."
        baca = ("Cosine melihat <b>pola</b> kata: apakah dua manhwa membicarakan hal yang sama. "
                "100% berarti pola katanya persis sama, 0% berarti tidak ada satu kata pun yang sama. "
                "Panjang sinopsis tidak berpengaruh.")
    else:
        aturan = "Makin KECIL jaraknya, makin mirip."
        baca = ("Euclidean mengukur <b>selisih jumlah</b> setiap kata. 0 berarti identik. "
                "Karena menghitung selisih, manhwa bersinopsis pendek sering terlihat \"dekat\" "
                "walaupun topiknya berbeda.")
    html = (f'<section class="card {"cos" if cos else "euc"}"><div class="col-head"><div class="tag">{tag}</div>'
            f'<h3>{nama}</h3><div class="rule"><b>{aturan}</b></div>'
            f'<div class="howto">{baca}</div></div>{"".join(items)}</section>')
    return html, [r.judul for r in hasil], jml_genre


def _k(x: float, n: int = 1) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def _grafik(model, judul, metodes, top) -> str:
    """Visualisasi geometris: sudut antar-vektor (Cosine) dan jarak titik (Euclidean)."""
    import math
    panel = []
    for m in metodes:
        nama_q, hasil = model.rekomendasi(judul, m, top)
        if not hasil:
            continue
        cos = m == "cosine"
        q = escape(_potong(nama_q, 30))
        g = []
        if cos:
            ox, oy = 50, 345
            sudut = [math.degrees(math.acos(max(-1.0, min(1.0, r.skor)))) for r in hasil]
            g.append(f'<line x1="{ox}" y1="{oy}" x2="{ox + 560}" y2="{oy}" stroke="var(--brand)" stroke-width="5" stroke-linecap="round"/>'
                     f'<circle cx="{ox}" cy="{oy}" r="6" fill="var(--ink)"/>'
                     f'<text x="{ox + 560}" y="{oy - 12}" text-anchor="end" font-size="15" font-weight="700" fill="var(--brand)">{q} (favoritmu)</text>')
            titik = []
            for i, (r, th) in enumerate(zip(hasil, sudut)):
                L = 80 + i * 58
                c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
                titik.append((r, th, ox + L * c, oy - L * sn))
            for r, th, ex, ey in titik:
                g.append(f'<line x1="{ox}" y1="{oy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="var(--accent)" stroke-width="3" stroke-linecap="round"/>')
            for r, th, ex, ey in titik:
                g.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="13" fill="var(--accent)" stroke="var(--surface)" stroke-width="2"/>'
                         f'<text x="{ex:.1f}" y="{ey + 5:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">{r.peringkat}</text>'
                         f'<text x="{ex + 22:.1f}" y="{ey - 1:.1f}" font-size="14" font-weight="700" fill="var(--ink)">{escape(_potong(r.judul, 28))}</text>'
                         f'<text x="{ex + 22:.1f}" y="{ey + 16:.1f}" font-size="13" fill="var(--muted)">sudut {_k(th)}° · kemiripan {_k(r.skor * 100)}%</text>')
            t0 = min(sudut)
            ar = 70
            g.append(f'<path d="M {ox + ar} {oy} A {ar} {ar} 0 0 0 {ox + ar * math.cos(math.radians(t0)):.1f} {oy - ar * math.sin(math.radians(t0)):.1f}" '
                     f'fill="none" stroke="var(--muted)" stroke-width="2" stroke-dasharray="4 4"/>'
                     f'<text x="{ox + ar + 10}" y="{oy - 26}" font-size="13" font-style="italic" fill="var(--muted)">sudut {_k(t0)}° (terkecil)</text>')
            ket = ("<b>Cara membaca:</b> setiap panah merah = satu manhwa rekomendasi, panah biru = manhwa favoritmu. "
                   "Yang dibandingkan hanya <b>arah</b> (topik kata): makin kecil sudut terhadap panah biru, makin mirip. "
                   "Panjang panah tidak berarti apa-apa; sengaja dibuat berbeda agar nomornya tidak bertumpuk.")
            judul_p = "Cosine Similarity: sudut antar-vektor"
            vb = "0 0 760 380"
        else:
            cx, cy, R = 230, 215, 190
            ds = [r.skor for r in hasil]
            dmin, dmax = min(ds), max(ds)
            rentang = (dmax - dmin) or 1.0
            def rad(d):
                return 60 + (d - dmin) / rentang * (R - 60)
            for i, r in enumerate(hasil):
                rr = rad(r.skor)
                g.append(f'<circle cx="{cx}" cy="{cy}" r="{rr:.1f}" fill="none" stroke="var(--line)" stroke-width="1.5" stroke-dasharray="4 5"/>')
            for i, r in enumerate(hasil):
                rr = rad(r.skor)
                ang = math.radians(-90 + 25 + i * 310 / max(1, len(hasil) - 1) * 0.0 + i * 62)
                ex, ey = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
                g.append(f'<line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="var(--muted)" stroke-width="2.5" stroke-dasharray="7 6"/>'
                         f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="13" fill="var(--accent)"/>'
                         f'<text x="{ex:.1f}" y="{ey + 5:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">{r.peringkat}</text>')
            g.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="var(--brand)"/>'
                     f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" font-size="14" font-weight="700" fill="var(--brand-ink)">A</text>')
            for i, r in enumerate(hasil):
                y = 90 + i * 54
                g.append(f'<circle cx="480" cy="{y - 5}" r="12" fill="var(--accent)"/>'
                         f'<text x="480" y="{y}" text-anchor="middle" font-size="13" font-weight="700" fill="#fff">{r.peringkat}</text>'
                         f'<text x="502" y="{y - 3}" font-size="14" font-weight="700" fill="var(--ink)">{escape(_potong(r.judul, 28))}</text>'
                         f'<text x="502" y="{y + 14}" font-size="13" fill="var(--muted)">jarak {_k(r.skor, 2)}</text>')
            g.append(f'<text x="480" y="60" font-size="13" font-weight="700" fill="var(--muted)">URUT DARI TERDEKAT</text>')
            ket = (f"<b>Cara membaca:</b> titik <b>A</b> = {escape(nama_q)} (favoritmu); titik merah = manhwa rekomendasi. "
                   f"Makin <b>dekat</b> ke A, makin mirip. <b>Skala diperbesar:</b> jarak aslinya hanya berbeda tipis "
                   f"({_k(dmin, 2)} sampai {_k(dmax, 2)}), jadi selisih itu diregangkan agar terlihat. Lingkaran putus-putus "
                   f"menandai jarak tiap titik; arah titik hanya untuk memisahkan agar tidak bertumpuk.")
            judul_p = "Euclidean Distance: jarak antar-titik"
            vb = "0 0 760 430"
        panel.append(
            f'<div class="chart"><h3>{judul_p}</h3>'
            f'<svg viewBox="{vb}" role="img" aria-label="{judul_p}" style="width:100%;height:auto;max-width:760px;display:block;margin:0 auto">'
            f'{"".join(g)}</svg><p class="cap">{ket}</p></div>')
    if not panel:
        return ""
    return (f'<div class="section-title">Grafik {top} rekomendasi teratas</div>'
            f'<div class="card chartbox">{"".join(panel)}</div>')


def _praproses(model: ManhwaRecommender, idx: int) -> str:
    row = model.df.iloc[idx]
    teks = gabung_teks(row)
    cf = case_folding(teks)
    tok = tokenizing(cf)
    sw = stopword_removal(tok)
    st = preprocess(teks)

    def chips(xs):
        return "".join(f'<span class="kata">{escape(x)}</span>' for x in xs[:28]) + (" …" if len(xs) > 28 else "")

    baris = [
        ("Teks gabungan", "Judul, genre, sinopsis, dan penulis disatukan.", escape(_potong(teks, 360))),
        ("1. Case folding", "Semua huruf dijadikan kecil, tanda baca dan angka dibuang.", escape(_potong(cf, 360))),
        (f"2. Tokenizing · {len(tok)} kata", "Teks dipotong menjadi kata per kata.", chips(tok)),
        (f"3. Stopword removal · {len(sw)} kata", "Kata umum yang tidak bermakna dibuang (the, and, of, ...).", chips(sw)),
        (f"4. Stemming · {len(st)} kata", "Kata dikembalikan ke bentuk dasar (leveling → level, monsters → monster).",
         chips(st)),
    ]
    isi = "".join(f'<tr><th>{a}<div class="note">{n}</div></th><td>{b}</td></tr>' for a, n, b in baris)
    return (f'<details class="card"><summary>Lihat tahap pra-pemrosesan teks untuk {escape(row["title"])}</summary>'
            f'<p class="note">Sebelum dibandingkan, teks setiap manhwa dibersihkan dengan 4 langkah ini. '
            f'Hasil akhirnya berupa daftar kata dasar; jumlah kemunculan tiap kata menjadi "sidik jari" manhwa '
            f'yang dibandingkan dengan Cosine dan Euclidean.</p><table>{isi}</table></details>')


def _istilah() -> str:
    daftar = [
        ("Content-Based Filtering", "Cara merekomendasikan berdasarkan isi item. Jika kamu suka manhwa dengan "
                                    "ciri tertentu, sistem mencarikan manhwa lain dengan ciri yang mirip."),
        ("Cosine Similarity", "Mengukur seberapa mirip pola kata dua manhwa, dari 0% sampai 100%. "
                              "Dipakai sebagai metode utama di artikel."),
        ("Euclidean Distance", "Mengukur jarak antara jumlah kata dua manhwa. Makin kecil jaraknya, makin mirip. "
                               "Dipakai sebagai pembanding."),
        ("Stemming", "Mengubah kata ke bentuk dasarnya, misalnya hunters → hunter, sehingga kata sejenis dihitung sama."),
        ("Stopword", "Kata umum seperti the, and, of yang dibuang karena tidak membedakan satu cerita dengan yang lain."),
    ]
    isi = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in daftar)
    return (f'<details class="card"><summary>Daftar istilah</summary><table>{isi}</table></details>')


def _cara_kerja() -> str:
    langkah = [
        ("Ketik judul", "Masukkan manhwa yang kamu suka, misalnya Solo Leveling."),
        ("Bersihkan teks", "Judul, genre, sinopsis, dan penulis diproses jadi daftar kata dasar."),
        ("Hitung kemiripan", "Daftar kata dibandingkan dengan 2.824 manhwa lain."),
        ("Lihat hasil", "5 manhwa paling mirip ditampilkan beserta kata yang sama."),
    ]
    kartu = "".join(f'<div class="card step"><div class="n">{i}</div><h3>{a}</h3><p>{b}</p></div>'
                    for i, (a, b) in enumerate(langkah, 1))
    return f'<div class="section-title">Cara kerja</div><div class="steps">{kartu}</div>'


def halaman(model: ManhwaRecommender, judul: str = "", metode: str = "keduanya",
            top: int = 5, dengan_form: bool = True) -> str:
    """Kembalikan satu halaman HTML lengkap."""
    pilihan = {"keduanya": "Bandingkan keduanya", "cosine": "Cosine Similarity",
               "euclidean": "Euclidean Distance"}

    pencarian = ""
    if dengan_form:
        opsi = "".join(f'<option value="{k}"{" selected" if k == metode else ""}>{v}</option>'
                       for k, v in pilihan.items())
        daftar = "".join(f'<option value="{escape(t)}">' for t in model.df["title"])
        populer = "".join(f'<a class="chip" href="{escape(_link(t, metode, top))}">{escape(t)}</a>'
                          for t in model.judul_populer(8))
        pencarian = (
            f'<div class="card search"><form method="get" action="/" onsubmit="this.querySelector(\'button\').disabled=true;'
            f'this.querySelector(\'button\').textContent=\'Mencari…\'">'
            f'<div class="f-judul"><label for="judul">Judul manhwa favorit</label><div class="field">{SEARCH_ICON}'
            f'<input type="text" id="judul" name="judul" list="daftar-judul" placeholder="Ketik judul, misalnya Solo Leveling" '
            f'value="{escape(judul)}" autocomplete="off" {"" if judul else "autofocus"}></div></div>'
            f'<div><label for="metode">Metode</label><select id="metode" name="metode">{opsi}</select></div>'
            f'<div><label for="top">Jumlah</label><input type="number" id="top" name="top" min="1" max="20" value="{top}"></div>'
            f'<button type="submit">Cari rekomendasi</button></form>'
            f'<datalist id="daftar-judul">{daftar}</datalist>'
            f'<div class="chips">Populer: {populer}</div></div>')

    isi = ""
    if not judul.strip():
        isi = _cara_kerja()
    else:
        idx = model.cari_judul(judul)
        if idx is None:
            saran = model.saran_judul(judul)
            link = " ".join(f'<a class="chip" href="{escape(_link(s, metode, top))}">{escape(s)}</a>' for s in saran)
            isi = (f'<div class="card err"><b>Judul "{escape(judul)}" tidak ditemukan.</b>'
                   + (f'<div class="chips">Mungkin maksud kamu: {link}</div>' if saran else
                      "<div>Coba periksa ejaannya.</div>") + "</div>")
        else:
            row = model.df.iloc[idx]
            g_asal = _genres(row["genres"])
            warna = COVER_COLORS[sum(map(ord, row["title"])) % len(COVER_COLORS)]
            isi = (f'<div class="section-title">Manhwa yang kamu suka</div>'
                   f'<div class="card source"><div class="cover" style="background:{warna}">{escape(_inisial(row["title"]))}</div>'
                   f'<div><h2>{escape(row["title"])}</h2><div class="row pills">{_status(row["status"])}{_pills(g_asal)}</div>'
                   f'<div class="byline">{escape(row["authors"])}</div>'
                   f'<p>{escape(_potong(row["synopsis"], 380))}</p></div></div>')

            metodes = ["cosine", "euclidean"] if metode == "keduanya" else [metode]
            legenda = ('<div class="legend card"><b>Cara membaca hasil</b><ul>'
                       '<li><span class="pill hit">Action</span> Genre berwarna = genre yang sama dengan manhwa favoritmu.</li>'
                       '<li><code>hunter</code> Kata yang sama = kata (bentuk dasar) yang sering muncul di kedua manhwa. '
                       'Kata inilah yang paling menaikkan kemiripan.</li>'
                       '<li>Batang di kanan = perbandingan skor antar-hasil; makin panjang makin mirip.</li>'
                       '</ul></div>')
            kesimpulan = ""
            if len(metodes) == 2:
                _, h_cos = model.rekomendasi(judul, "cosine", top)
                _, h_euc = model.rekomendasi(judul, "euclidean", top)
                t_cos, t_euc = {r.judul for r in h_cos}, {r.judul for r in h_euc}
                kol_cos, _, gc = _kolom(model, idx, judul, "cosine", top, set(g_asal), t_euc)
                kol_euc, _, ge = _kolom(model, idx, judul, "euclidean", top, set(g_asal), t_cos)
                kolom = kol_cos + kol_euc
                sama = [r.judul for r in h_cos if r.judul in t_euc]
                rc = sum(gc) / len(gc) if gc else 0
                re_ = sum(ge) / len(ge) if ge else 0
                fmt = lambda x: f"{x:.1f}".replace(".", ",")
                if abs(rc - re_) < 0.05:
                    banding = "Dilihat dari kesamaan genre, kedua metode sama relevannya untuk judul ini."
                else:
                    lebih = "Cosine" if rc > re_ else "Euclidean"
                    banding = f"Dilihat dari kesamaan genre, hasil <b>{lebih}</b> lebih sesuai dengan manhwa favoritmu."
                kesimpulan = (
                    f'<div class="card verdict"><b>Kesimpulan perbandingan</b>'
                    f'<p>Rata-rata genre yang sama dengan <i>{escape(row["title"])}</i> '
                    f'(punya {len(g_asal)} genre): Cosine <b>{fmt(rc)}</b>, Euclidean <b>{fmt(re_)}</b>. {banding}</p>'
                    f'<p>{len(sama)} dari {top} judul muncul di kedua metode'
                    + (f": {escape(', '.join(sama))}." if sama else ".")
                    + ' Artikel juga menemukan bahwa pengguna lebih menyukai hasil Cosine (82% responden).</p></div>')
            else:
                kolom, _, _ = _kolom(model, idx, judul, metodes[0], top, set(g_asal), set())
            isi += (f'<div class="section-title">Rekomendasi untuk kamu</div>{legenda}'
                    f'{_grafik(model, judul, metodes, top)}'
                    f'<div class="section-title">Penjelasan tiap rekomendasi</div>'
                    f'<div class="cols{" one" if len(metodes) == 1 else ""}">{kolom}</div>'
                    f"{kesimpulan}{_praproses(model, idx)}")

    kosakata = f"{len(model.vectorizer.vocabulary_):,}".replace(",", ".")
    jumlah = f"{len(model.df):,}".replace(",", ".")
    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rekomendasi Manhwa</title><style>{CSS}</style></head>
<body>
<header class="hero"><div class="wrap">
<div class="eyebrow">Sistem rekomendasi · Content-Based Filtering</div>
<h1>Temukan manhwa yang mirip dengan favoritmu</h1>
<p>Bandingkan hasil Cosine Similarity dan Euclidean Distance dari judul, genre, sinopsis, dan penulis.</p>
<div class="stats"><div class="stat"><b>{jumlah}</b><span>judul manhwa</span></div>
<div class="stat"><b>{kosakata}</b><span>kata unik</span></div>
<div class="stat"><b>2</b><span>metode kemiripan</span></div></div>
</div></header>
<main class="wrap">{pencarian}{isi}{_istilah()}
<footer>Berdasarkan artikel Maulana, Rahajoe &amp; Swari (2024), JUSIKOM PRIMA 8(1) · Dataset: crxxom, Kaggle (MyAnimeList)</footer>
</main></body></html>"""
