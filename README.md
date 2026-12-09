# Sistem Rekomendasi Manhwa (Content-Based Filtering)

Implementasi dari artikel:

> Maulana, M. F., Rahajoe, A. D., & Swari, M. H. P. (2024). *Utilization of Discord Bots in Providing Manhwa Recommendations Using Content-Based Filtering Method.* JUSIKOM PRIMA, 8(1), 85–97.

Dataset: [Manhwa dataset oleh crxxom (Kaggle)](https://www.kaggle.com/datasets/crxxom/manhwa-dataset), berkas `data/manhwa_mal.csv` (2.943 baris; 2.824 judul setelah judul ganda dibuang).

## Program HTML (versi utama)

Klik dua kali **`Sistem Rekomendasi Manhwa.html`** di folder ini. Program terbuka di browser (Chrome, Edge, atau Firefox) tanpa Python, server, atau internet. Tampilan ditulis dengan HTML dan CSS, perhitungan dengan JavaScript, dan dataset tersimpan di dalam berkas yang sama.

| Menu | Isi |
| --- | --- |
| Rekomendasi | Satu judul, beberapa judul, atau deskripsi cerita; Cosine dan Euclidean; saringan; grafik semua hasil; alasan; waktu perhitungan |
| Dataset | Keterangan dataset, kolom, grafik genre dan status, tabel seluruh data (cari, saring, urutkan, unduh CSV) |
| Metode | Content-Based Filtering, pra-pemrosesan, rumus, contoh perhitungan manual |
| Tahapan Sistem | Alur 9 langkah beserta hasil nyata tiap langkah untuk judul pilihan |
| Analisis Error | Precision@5 dan error rate, MAE dan RMSE, kasus gagal, error per genre, error data, perbandingan metode, frekuensi kata vs TF-IDF, error input, penilaian pengguna |
| Koleksi Saya | Favorit, riwayat, dan penilaian (tersimpan di browser) |
| Admin (khusus akun `admin`) | Jalankan uji error, simpan hasilnya di akun admin, bandingkan dengan uji sebelumnya, unduh CSV |
| Tentang | Identitas kelompok, teknologi, daftar istilah, daftar pustaka |

Versi HTML punya **Daftar** dan **Masuk**. Karena tidak memakai server, akun disimpan di browser itu saja (password diacak dengan SHA-256 dan garam), dan favorit, riwayat, serta penilaian tersimpan per akun. Daftarkan akun dengan username **admin** untuk membuka panel **Admin**: di sana uji error dijalankan dan hasilnya disimpan di akun admin. Hasil uji tim sudah tersimpan sebagai uji pertama (error rate Cosine 23,5%, Euclidean 34,1%; MAE 0,426 dan 0,451). Akun dengan server dan halaman tambah/ubah data ada di versi Python (`JALANKAN WEB.bat`). Hasil rekomendasi kedua versi sama persis.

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
| `rekomendasi/halaman_web.py` | Halaman akun, favorit, detail, gabung judul, admin |
| `rekomendasi/database.py` | Penyimpanan SQLite |
| `main.py` | Program terminal, bisa menyimpan hasil ke file HTML |
| `bot_discord.py` | Bot Discord seperti di artikel |
| `data/manhwa_mal.csv` | Dataset dari Kaggle |
| `requirements.txt` | Daftar pustaka Python |
| `.env.example` | Contoh tempat menaruh token bot |

Cara tercepat membuka web: klik dua kali **JALANKAN WEB.bat**. Perintah `python ...` di bawah dijalankan dari dalam folder `1_Program`; nama berkas di tabel juga mengacu ke folder itu.

## Instalasi

```bash
cd "D:\Sistem Rekomendasi Manhwa\1_Program"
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

## Fitur web

Fitur-fitur ini pengembangan tambahan di luar artikel.

1. Daftar, masuk, dan keluar (password diulang saat daftar, opsi tetap masuk 30 hari, 5 kali salah ditahan 1 menit). **Akun pertama yang didaftarkan menjadi admin**, jadi daftarkan akunmu sendiri lebih dulu.
2. Riwayat pencarian.
3. Favorit, termasuk rekomendasi dari daftar favorit.
4. Tambah dan ubah data manhwa (khusus admin, menu **Kelola data**). Vektor dihitung ulang otomatis.
5. Filter genre dan status.
6. Jumlah rekomendasi (1-20).
7. Saran judul saat mengetik.
8. Halaman detail manhwa.
9. Tombol **Cari yang mirip**.
10. Rekomendasi dari 2-5 judul sekaligus (rata-rata vektor).
11. Tombol suka / tidak suka; rekapnya per metode ada di **Kelola data**.

Data web disimpan di `data/manhwa.db` (SQLite, dibuat otomatis dari CSV). Menghapus berkas itu mengembalikan data ke awal, termasuk menghapus semua akun. Program terminal dan bot Discord tetap membaca CSV, sehingga manhwa yang ditambahkan lewat web hanya muncul di web.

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
| 1 | Murim Login | 0,343 | Parrot Blade | 12,04 |
| 2 | The Creator Is on Hiatus | 0,281 | The Golden Age | 12,25 |
| 3 | The Dungeon Cleaning Life of a Once Genius Hunter | 0,274 | Ascalon | 12,37 |
| 4 | Limit Breaker | 0,261 | Nine Tales | 12,37 |
| 5 | Auto Hunting With My Clones | 0,253 | Die or Like Me | 12,41 |

Jika dua manhwa punya skor yang sama persis, urutannya mengikuti urutan dataset. Pada contoh ini Die or Like Me, Phalene, I Can't Get!!, dan Ilya berjarak sama (12,41), sehingga yang muncul di peringkat 5 adalah Die or Like Me.

Pada 100 judul terpopuler, rekomendasi Cosine rata-rata memuat 54,8% genre judul favorit, Euclidean 42,2%. Angka ini hanya indikasi, karena genre juga menjadi fitur. Evaluasi lengkap ada di menu Analisis Error pada program HTML.

## Perbedaan dengan artikel

- Artikel memakai JavaScript (pustaka `natural` dan `stopword-json`). Program ini memakai Python (`nltk` PorterStemmer dan daftar stopword bahasa Inggris dari scikit-learn), jadi daftar kata hasil pra-pemrosesan bisa sedikit berbeda.
- Artikel tidak menjelaskan cara membentuk vektor. Program ini memakai frekuensi kata (default) dengan opsi TF-IDF.
- Judul ganda di dataset dibuang agar tidak muncul dua kali di rekomendasi.

## Susunan folder

```
Sistem Rekomendasi Manhwa/
├── Sistem Rekomendasi Manhwa.html   program HTML (klik dua kali)
├── JALANKAN WEB.bat      versi Python dengan akun dan admin
├── README.md             penjelasan ini
├── 1_Program/            semua kode
│   ├── web.py            web (port 8765)
│   ├── main.py           terminal
│   ├── bot_discord.py    bot Discord
│   ├── rekomendasi/      inti program
│   └── data/             dataset CSV dan database web
├── 2_Dokumen/
│   ├── PDF (untuk dikumpulkan)/
│   └── Word (bisa diedit)/
└── 3_Presentasi/         PPT program
```
