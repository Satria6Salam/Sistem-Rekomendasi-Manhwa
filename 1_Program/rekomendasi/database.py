"""
Penyimpanan data web dengan SQLite (bawaan Python, tanpa server database).

Berkas database: data/manhwa.db (dibuat otomatis; isi awalnya dari CSV).
Lokasi bisa diganti dengan variabel lingkungan MANHWA_DB.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from rekomendasi.recommender import DATA_PATH

DB_PATH = Path(os.environ.get("MANHWA_DB") or DATA_PATH.parent / "manhwa.db")
KOLOM = ["title", "genres", "synopsis", "authors", "status", "members"]

SKEMA = """
CREATE TABLE IF NOT EXISTS pengguna(
  id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
  sandi TEXT NOT NULL, peran TEXT NOT NULL DEFAULT 'user');
CREATE TABLE IF NOT EXISTS sesi(
  token TEXT PRIMARY KEY, pengguna_id INTEGER NOT NULL, csrf TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS manhwa(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL UNIQUE, genres TEXT, synopsis TEXT,
  authors TEXT, status TEXT, members TEXT);
CREATE TABLE IF NOT EXISTS riwayat(
  id INTEGER PRIMARY KEY, pengguna_id INTEGER NOT NULL, judul TEXT NOT NULL,
  waktu TEXT NOT NULL DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS favorit(
  pengguna_id INTEGER NOT NULL, manhwa_id INTEGER NOT NULL,
  PRIMARY KEY(pengguna_id, manhwa_id));
CREATE TABLE IF NOT EXISTS penilaian(
  pengguna_id INTEGER NOT NULL, asal TEXT NOT NULL, manhwa_id INTEGER NOT NULL,
  metode TEXT NOT NULL, nilai INTEGER NOT NULL,
  PRIMARY KEY(pengguna_id, asal, manhwa_id, metode));
"""


def jalankan(sql: str, data: tuple = ()) -> list[sqlite3.Row]:
    """Jalankan satu perintah SQL (parameter selalu terpisah dari teks SQL)."""
    with closing(sqlite3.connect(DB_PATH, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        with db:
            return db.execute(sql, data).fetchall()


def siapkan() -> None:
    """Buat tabel, lalu salin dataset CSV ke tabel manhwa bila masih kosong."""
    with closing(sqlite3.connect(DB_PATH)) as db, db:
        db.executescript(SKEMA)
        if db.execute("SELECT COUNT(*) FROM manhwa").fetchone()[0]:
            return
        df = pd.read_csv(DATA_PATH).drop_duplicates(subset="title", keep="first")
        df = df[KOLOM].fillna("").astype(str)
        db.executemany(f"INSERT INTO manhwa({','.join(KOLOM)}) VALUES(?,?,?,?,?,?)",
                       df.itertuples(index=False, name=None))


def data_manhwa() -> pd.DataFrame:
    with closing(sqlite3.connect(DB_PATH)) as db:
        return pd.read_sql_query("SELECT * FROM manhwa ORDER BY id", db)


# ---------------------------------------------------------------- akun
def _acak(sandi: str, garam: bytes) -> str:
    return garam.hex() + ":" + hashlib.pbkdf2_hmac("sha256", sandi.encode(), garam, 200_000).hex()


def daftar_akun(username: str, sandi: str) -> int:
    """Buat akun. Akun pertama menjadi admin. IntegrityError bila nama sudah dipakai."""
    with closing(sqlite3.connect(DB_PATH, timeout=10)) as db, db:
        return db.execute(
            "INSERT INTO pengguna(username, sandi, peran) VALUES(?,?,"
            "CASE WHEN EXISTS(SELECT 1 FROM pengguna) THEN 'user' ELSE 'admin' END)",
            (username, _acak(sandi, os.urandom(16)))).lastrowid


def cek_akun(username: str, sandi: str) -> int | None:
    baris = jalankan("SELECT id, sandi FROM pengguna WHERE username=?", (username,))
    if baris:
        garam = bytes.fromhex(baris[0]["sandi"].split(":")[0])
        if hmac.compare_digest(_acak(sandi, garam), baris[0]["sandi"]):
            return baris[0]["id"]
    return None


def buat_sesi(pengguna_id: int) -> str:
    token = secrets.token_urlsafe(32)
    jalankan("INSERT INTO sesi VALUES(?,?,?)", (token, pengguna_id, secrets.token_urlsafe(24)))
    return token


def pengguna_sesi(token: str) -> dict | None:
    baris = jalankan("SELECT p.id, p.username, p.peran, s.csrf, s.token FROM sesi s "
                     "JOIN pengguna p ON p.id=s.pengguna_id WHERE s.token=?", (token,))
    return dict(baris[0]) if baris else None
