"""
Program rekomendasi manhwa lewat terminal.

Contoh:
    python main.py                       (mode interaktif)
    python main.py "Solo Leveling"       (Cosine, 5 hasil)
    python main.py "Solo Leveling" --metode euclidean
    python main.py "Solo Leveling" --metode keduanya --top 10
    python main.py --demo-praproses "Solo Leveling"
"""

import argparse
import sys

from rekomendasi.recommender import ManhwaRecommender, case_folding, gabung_teks, preprocess, stopword_removal, tokenizing

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def potong(teks: str, n: int) -> str:
    return teks if len(teks) <= n else teks[: n - 1] + "…"


def tampilkan(model: ManhwaRecommender, judul: str, metode: str, top: int) -> None:
    metode_list = ["cosine", "euclidean"] if metode == "keduanya" else [metode]
    for m in metode_list:
        asal, hasil = model.rekomendasi(judul, m, top)
        if asal is None:
            print(f'\nJudul "{judul}" tidak ditemukan.')
            saran = model.saran_judul(judul)
            if saran:
                print("Mungkin maksud Anda: " + "; ".join(saran))
            return
        label = "Cosine Similarity (makin besar makin mirip)" if m == "cosine" \
            else "Euclidean Distance (makin kecil makin mirip)"
        print(f"\nRekomendasi untuk: {asal}")
        print(f"Metode: {label}")
        print("-" * 92)
        print(f"{'No':<3} {'Judul':<42} {'Skor':>8}  {'Status':<11} Genre")
        print("-" * 92)
        for r in hasil:
            print(f"{r.peringkat:<3} {potong(r.judul, 42):<42} {r.skor:>8.4f}  "
                  f"{potong(r.status, 11):<11} {potong(r.genre, 24)}")


def demo_praproses(model: ManhwaRecommender, judul: str) -> None:
    idx = model.cari_judul(judul)
    if idx is None:
        print(f'Judul "{judul}" tidak ditemukan.')
        return
    row = model.df.iloc[idx]
    teks = gabung_teks(row)
    cf = case_folding(teks)
    tok = tokenizing(cf)
    sw = stopword_removal(tok)
    print(f"Pra-pemrosesan untuk: {row['title']}\n")
    print("1. Teks gabungan  :", potong(teks, 200))
    print("2. Case folding   :", potong(cf, 200))
    print("3. Tokenizing     :", tok[:20], "...")
    print("4. Stopword       :", sw[:20], "...")
    print("5. Stemming       :", preprocess(teks)[:20], "...")
    print(f"\nJumlah kata akhir: {len(model.tokens[idx])}, "
          f"ukuran kosakata seluruh dataset: {len(model.vectorizer.vocabulary_)}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Rekomendasi manhwa (Content-Based Filtering)")
    ap.add_argument("judul", nargs="?", help="judul manhwa yang disukai")
    ap.add_argument("--metode", choices=["cosine", "euclidean", "keduanya"], default="cosine")
    ap.add_argument("--top", type=int, default=5, help="jumlah rekomendasi (default 5)")
    ap.add_argument("--pembobotan", choices=["tf", "tfidf"], default="tf",
                    help="tf = frekuensi kata (default), tfidf = TF-IDF")
    ap.add_argument("--demo-praproses", metavar="JUDUL", help="tampilkan tahap pra-pemrosesan")
    ap.add_argument("--html", metavar="FILE", nargs="?", const="hasil_rekomendasi.html",
                    help="simpan hasil sebagai halaman HTML dan buka di browser")
    args = ap.parse_args()

    print("Memuat dataset dan membangun model...", flush=True)
    model = ManhwaRecommender(weighting=args.pembobotan)
    print(f"Siap: {len(model.df)} manhwa.")

    if args.demo_praproses:
        demo_praproses(model, args.demo_praproses)
        return
    if args.judul and args.html:
        from pathlib import Path
        import webbrowser
        from rekomendasi.tampilan_html import halaman
        out = Path(args.html).resolve()
        out.write_text(halaman(model, args.judul, args.metode, args.top, dengan_form=False), encoding="utf-8")
        print(f"Hasil disimpan ke {out}")
        webbrowser.open(out.as_uri())
        return
    if args.judul:
        tampilkan(model, args.judul, args.metode, args.top)
        return

    print('\nKetik judul manhwa favorit (kosongkan / ketik "keluar" untuk berhenti).')
    print('Awali dengan "e:" untuk Euclidean atau "b:" untuk membandingkan keduanya.')
    while True:
        try:
            q = input("\nJudul> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q or q.lower() == "keluar":
            break
        metode = "cosine"
        if q.lower().startswith("e:"):
            metode, q = "euclidean", q[2:]
        elif q.lower().startswith("b:"):
            metode, q = "keduanya", q[2:]
        tampilkan(model, q.strip(), metode, args.top)


if __name__ == "__main__":
    main()
