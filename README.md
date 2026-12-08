# Sistem Rekomendasi Manhwa (Content-Based Filtering)

Implementasi dari artikel:

> Maulana, M. F., Rahajoe, A. D., & Swari, M. H. P. (2024). *Utilization of Discord Bots in Providing Manhwa Recommendations Using Content-Based Filtering Method.* JUSIKOM PRIMA, 8(1), 85–97.

Dataset: [Manhwa dataset oleh crxxom (Kaggle)](https://www.kaggle.com/datasets/crxxom/manhwa-dataset), berkas `data/manhwa_mal.csv` (2.943 baris; 2.824 judul setelah judul ganda dibuang).

## Cara kerja

1. **Gabungkan fitur:** judul + genre + sinopsis + penulis jadi satu teks.
   Label `(Story)`/`(Art)` pada penulis dan keterangan sumber pada sinopsis dibuang dulu, karena bukan isi cerita (tambahan di luar artikel).
2. **Pra-pemrosesan:** case folding → tokenizing → stopword removal → stemming (Porter).
3. **Vektor kata:** setiap manhwa diubah jadi vektor frekuensi kata (bag of words).
4. **Hitung kemiripan:**
   - **Cosine Similarity** (metode utama): skor 0–1, makin besar makin mirip.
   - **Euclidean Distance** (pembanding): jarak, makin kecil makin mirip.
5. **Tampilkan 5 manhwa teratas**, tanpa menyertakan manhwa masukan.

## Isi folder

| Berkas | Fungsi |
| --- | --- |
| `rekomendasi/recommender.py` | Inti sistem: pra-pemrosesan, vektor, Cosine, Euclidean |
| `web.py` | Tampilan web (HTML) di browser |
| `rekomendasi/tampilan_html.py` | Pembuat halaman HTML hasil rekomendasi |
| `main.py` | Program terminal, bisa menyimpan hasil ke file HTML |
| `bot_discord.py` | Bot Discord seperti di artikel |
| `data/manhwa_mal.csv` | Dataset dari Kaggle |
| `requirements.txt` | Daftar pustaka Python |
| `.env.example` | Contoh tempat menaruh token bot |

## Instalasi

```bash
cd "D:\Sistem Rekomendasi Manhwa"
pip install -r requirements.txt
```

## Tampilan web (HTML)

```bash
python web.py
```

Browser terbuka otomatis di <http://127.0.0.1:8765>. Jika port 8765 dipakai aplikasi lain, jalankan `python web.py --port=9000` (angka bebas). Opsi `--no-browser` menjalankan server tanpa membuka browser. Ketik judul (ada saran otomatis dari daftar judul), pilih metode (Cosine, Euclidean, atau bandingkan keduanya), lalu klik **Cari rekomendasi**. Halaman menampilkan:

- manhwa yang disukai beserta sinopsisnya,
- daftar rekomendasi dengan skor dan batang pembanding untuk tiap metode,
- tahap pra-pemrosesan teks (klik "Lihat tahap pra-pemrosesan").

Tekan `Ctrl+C` di terminal untuk menghentikan server.

Untuk menyimpan hasil sebagai satu file HTML (tanpa server):

```bash
python main.py "Solo Leveling" --metode keduanya --html
```

File `hasil_rekomendasi.html` dibuat di folder ini dan langsung dibuka di browser. Nama file bisa diganti: `--html solo_leveling.html`.

## Menjalankan di terminal

```bash
python main.py
```

Mode interaktif: ketik judul untuk Cosine, awali dengan `e:` untuk Euclidean, atau `b:` untuk membandingkan keduanya.

```bash
python main.py "Solo Leveling"
python main.py "Solo Leveling" --metode euclidean
python main.py "Solo Leveling" --metode keduanya --top 10
python main.py "Solo Leveling" --pembobotan tfidf
python main.py --demo-praproses "Solo Leveling"
```

Judul tidak harus persis: huruf besar-kecil diabaikan, potongan judul diterima, dan salah ketik ringan dicocokkan ke judul terdekat.

## Menjalankan bot Discord

1. Buka <https://discord.com/developers/applications>, buat aplikasi baru, lalu buat **Bot**.
2. Di halaman Bot, aktifkan **Message Content Intent**, lalu salin **Token**.
3. Salin `.env.example` menjadi `.env`, lalu isi `DISCORD_TOKEN=token_anda`. Jangan bagikan file ini.
4. Undang bot ke server lewat **OAuth2 → URL Generator** (scope `bot`, izin *Send Messages* dan *Embed Links*).
5. Jalankan:

```bash
python bot_discord.py
```

Perintah di Discord:

| Perintah | Hasil |
| --- | --- |
| `!rekomendasi Solo Leveling` | 5 rekomendasi dengan Cosine Similarity |
| `!euclidean Solo Leveling` | 5 rekomendasi dengan Euclidean Distance |
| `!bandingkan Solo Leveling` | Hasil kedua metode |
| `!bantuan` | Daftar perintah |

## Contoh hasil (Solo Leveling)

| No | Cosine Similarity | Skor | Euclidean Distance | Jarak |
| --- | --- | --- | --- | --- |
| 1 | Murim Login | 0,358 | Parrot Blade | 12,21 |
| 2 | The Creator Is on Hiatus | 0,289 | The Golden Age | 12,41 |
| 3 | The Breaker | 0,282 | Ascalon | 12,53 |
| 4 | The Dungeon Cleaning Life of a Once Genius Hunter | 0,281 | Phalene | 12,57 |
| 5 | Parrot Blade | 0,279 | I Know What He Is | 12,61 |

Hasil Cosine didominasi manhwa action-fantasy bertema hunter dan dungeon. Euclidean memasukkan judul bergenre romance dan comedy karena terpengaruh panjang sinopsis. Ini sejalan dengan temuan artikel bahwa Cosine lebih disukai.

## Perbedaan dengan artikel

- Artikel memakai JavaScript (pustaka `natural` dan `stopword-json`). Program ini memakai Python (`nltk` PorterStemmer dan daftar stopword bahasa Inggris dari scikit-learn), jadi daftar kata hasil pra-pemrosesan bisa sedikit berbeda.
- Artikel tidak menjelaskan cara membentuk vektor. Program ini memakai frekuensi kata (default) dengan opsi TF-IDF.
- Judul ganda di dataset dibuang agar tidak muncul dua kali di rekomendasi.

## Susunan folder

```
Sistem Rekomendasi Manhwa/
├── main.py              antarmuka terminal
├── web.py               server web lokal (port 8765)
├── bot_discord.py       bot Discord
├── rekomendasi/         inti program
│   ├── recommender.py   pra-pemrosesan, Cosine, Euclidean
│   └── tampilan_html.py pembuat halaman HTML
├── data/                dataset manhwa_mal.csv
├── Dokumen/             dokumen spesifikasi program (.docx dan .pdf)
├── Presentasi/          PPT program
├── requirements.txt     daftar pustaka Python
└── .env.example         contoh pengaturan token bot
```
