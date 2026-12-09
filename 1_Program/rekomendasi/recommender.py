"""
Sistem rekomendasi manhwa dengan Content-Based Filtering.

Mengikuti artikel:
  Maulana, Rahajoe & Swari (2024). "Utilization of Discord Bots in Providing
  Manhwa Recommendations Using Content-Based Filtering Method".
  JUSIKOM PRIMA 8(1), 85-97.

Alur:
  1. Gabungkan judul + genre + sinopsis + penulis jadi satu teks, tanpa label
     "(Story)/(Art)" dan keterangan sumber (tambahan di luar artikel).
  2. Pra-pemrosesan: case folding -> tokenizing -> stopword removal -> stemming.
  3. Ubah daftar kata jadi vektor frekuensi kata (bag of words).
  4. Hitung kemiripan dengan Cosine Similarity (metode utama)
     atau Euclidean Distance (pembanding).
  5. Ambil 5 manhwa teratas.
"""

from __future__ import annotations

import difflib
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances
from sklearn.preprocessing import normalize

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "manhwa_mal.csv"
FEATURES = ["title", "genres", "synopsis", "authors"]

_stemmer = PorterStemmer()
_STOPWORDS = frozenset(ENGLISH_STOP_WORDS)


# --------------------------------------------------------------------------- #
# Pra-pemrosesan
# --------------------------------------------------------------------------- #
def case_folding(text: str) -> str:
    """Huruf kecil semua dan hanya menyisakan huruf (simbol/angka dibuang)."""
    return re.sub(r"[^a-z]+", " ", str(text).lower()).strip()


def tokenizing(text: str) -> list[str]:
    """Pecah teks menjadi daftar kata."""
    return text.split()


def stopword_removal(tokens: list[str]) -> list[str]:
    """Buang kata umum yang tidak bermakna (and, in, the, ...)."""
    return [t for t in tokens if t not in _STOPWORDS and len(t) > 1]


def stemming(tokens: list[str]) -> list[str]:
    """Kembalikan kata ke bentuk dasar dengan Porter Stemmer (reading -> read)."""
    return [_stemmer.stem(t) for t in tokens]


# Label yang bukan isi cerita. Hampir semua manhwa memilikinya, sehingga kalau
# ikut dihitung dua manhwa tampak mirip padahal ceritanya tidak berhubungan.
_LABEL_PENULIS = re.compile(r"\((?:story\s*&\s*art|story|art)\)", re.I)   # "Chugong (Story)"
_LABEL_SUMBER = re.compile(
    r"[(\[]\s*(?:source|written by)\b[^)\]]*[)\]]"      # "(Source: ...)", "[Written by MAL Rewrite]"
    r"|^\s*source\s*:.*$",                                 # baris "Source: ..."
    re.I | re.M)


def gabung_teks(row) -> str:
    """Gabungkan judul, genre, sinopsis, dan penulis tanpa label non-cerita."""
    sinopsis = _LABEL_SUMBER.sub(" ", str(row["synopsis"]))
    penulis = _LABEL_PENULIS.sub(" ", str(row["authors"]))
    return " ".join([str(row["title"]), str(row["genres"]), sinopsis, penulis])


def preprocess(text: str) -> list[str]:
    """Jalankan keempat tahap pra-pemrosesan secara berurutan."""
    return stemming(stopword_removal(tokenizing(case_folding(text))))


# --------------------------------------------------------------------------- #
# Model
# --------------------------------------------------------------------------- #
@dataclass
class Rekomendasi:
    peringkat: int
    judul: str
    skor: float
    genre: str
    status: str
    penulis: str
    indeks: int = -1


class ManhwaRecommender:
    """Content-Based Filtering untuk manhwa.

    weighting: "tf" (frekuensi kata, default) atau "tfidf".
    """

    def __init__(self, data_path: str | Path = DATA_PATH, weighting: str = "tf", df=None):
        df = pd.read_csv(data_path) if df is None else df.copy()
        df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
        # judul ganda dibuang supaya tidak muncul dua kali di rekomendasi
        df = df.drop_duplicates(subset="title", keep="first").reset_index(drop=True)
        for col in FEATURES + ["status"]:
            df[col] = df[col].fillna("").astype(str)
        self.df = df

        # 1. gabungkan fitur, 2. pra-pemrosesan
        gabungan = df[FEATURES].apply(gabung_teks, axis=1)
        self.tokens = [preprocess(t) for t in gabungan]

        # 3. vektor kata (token sudah diproses, jadi analyzer cukup meneruskan list)
        Vec = TfidfVectorizer if weighting == "tfidf" else CountVectorizer
        self.vectorizer = Vec(analyzer=lambda toks: toks)
        self.matrix = self.vectorizer.fit_transform(self.tokens)
        self.weighting = weighting
        self._lower_titles = df["title"].str.lower().tolist()

    # ------------------------------------------------------------------ #
    def cari_judul(self, query: str) -> int | None:
        """Cari indeks manhwa dari judul (persis, mengandung, atau paling mirip)."""
        q = query.strip().lower()
        if not q:
            return None
        if q in self._lower_titles:
            return self._lower_titles.index(q)
        mengandung = [i for i, t in enumerate(self._lower_titles) if q in t]
        if mengandung:
            return min(mengandung, key=lambda i: len(self._lower_titles[i]))
        mirip = difflib.get_close_matches(q, self._lower_titles, n=1, cutoff=0.6)
        return self._lower_titles.index(mirip[0]) if mirip else None

    def saran_judul(self, query: str, n: int = 5) -> list[str]:
        """Judul-judul yang mirip ejaannya, untuk pesan 'tidak ditemukan'."""
        hasil = difflib.get_close_matches(query.strip().lower(), self._lower_titles, n=n, cutoff=0.4)
        return [self.df.at[self._lower_titles.index(h), "title"] for h in hasil]

    # ------------------------------------------------------------------ #
    def kata_sama(self, idx_a: int, idx_b: int, n: int = 6) -> list[str]:
        """Kata (hasil stemming) yang paling banyak dipakai bersama oleh dua manhwa.

        Inilah kata-kata yang paling menyumbang skor kemiripan.
        """
        a, b = Counter(self.tokens[idx_a]), Counter(self.tokens[idx_b])
        bersama = {k: a[k] * b[k] for k in a.keys() & b.keys()}
        return [k for k, _ in sorted(bersama.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]

    def judul_populer(self, n: int = 8) -> list[str]:
        """Judul dengan jumlah anggota MyAnimeList terbanyak."""
        if "members" not in self.df:
            return self.df["title"].head(n).tolist()
        anggota = pd.to_numeric(self.df["members"].astype(str).str.replace(",", ""), errors="coerce")
        return self.df.loc[anggota.nlargest(n).index, "title"].tolist()

    def rekomendasi(self, judul: str, metode: str = "cosine", top_n: int = 5,
                    genre: str = "", status: str = ""):
        """Kembalikan (judul_masukan, daftar Rekomendasi) atau (None, []) jika tidak ketemu.

        metode: "cosine"    -> skor 0..1, makin BESAR makin mirip
                "euclidean" -> jarak >= 0, makin KECIL makin mirip
        """
        idx = self.cari_judul(judul)
        if idx is None:
            return None, []
        return self.df.at[idx, "title"], self.rekomendasi_dari([idx], metode, top_n, genre, status)

    def rekomendasi_dari(self, daftar_idx: list[int], metode: str = "cosine", top_n: int = 5,
                         genre: str = "", status: str = "") -> list[Rekomendasi]:
        """Rekomendasi dari satu atau beberapa manhwa sekaligus.

        Beberapa judul digabung menjadi satu "vektor selera" (rata-rata). Untuk
        Cosine, tiap vektor disamakan panjangnya dulu agar sinopsis panjang tidak
        mendominasi. genre/status menyaring hasil.
        """
        pilihan = self.matrix[daftar_idx].astype(float)
        if len(daftar_idx) == 1:
            vektor = pilihan
        else:
            if metode == "cosine":
                pilihan = normalize(pilihan)
            vektor = np.asarray(pilihan.mean(axis=0))

        if metode == "cosine":
            skor = cosine_similarity(vektor, self.matrix).ravel()
            # skor dibulatkan 12 desimal agar skor yang sama tidak dibedakan oleh galat pembulatan;
            # skor yang sama diurutkan sesuai urutan dataset
            urutan = np.argsort(-np.round(skor, 12), kind="stable")
        elif metode == "euclidean":
            skor = euclidean_distances(vektor, self.matrix).ravel()
            urutan = np.argsort(np.round(skor, 12), kind="stable")
        else:
            raise ValueError("metode harus 'cosine' atau 'euclidean'")

        hasil = []
        for i in urutan:
            if i in daftar_idx:
                continue  # manhwa masukan tidak direkomendasikan ke dirinya sendiri
            row = self.df.iloc[i]
            if genre and genre not in [g.strip() for g in row["genres"].split(",")]:
                continue
            if status and row["status"] != status:
                continue
            hasil.append(Rekomendasi(len(hasil) + 1, row["title"], float(skor[i]),
                                     row["genres"], row["status"], row["authors"], int(i)))
            if len(hasil) == top_n:
                break
        return hasil
