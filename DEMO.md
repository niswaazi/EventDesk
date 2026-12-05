# Panduan demo dan presentasi

Berkas ini menyiapkan demo 15 menit untuk Kelompok 9. Semua langkah hanya
memakai data yang sudah ada; tidak perlu crawl ulang saat presentasi.

## Sebelum presentasi

1. Pastikan indeks sudah dibangun: `indexes/index.json` ada dan diperbarui.
2. Jalankan aplikasi dari akar proyek:

   ```powershell
   python app.py
   ```

3. Buka <http://127.0.0.1:5000> di browser, lalu cek:
   - beranda menampilkan hero, pengumuman, dan lima baris kurasi;
   - pencarian `festival tari tradisional aceh` mengembalikan hasil;
   - `/bandingkan` menampilkan tabel evaluasi;
   - satu halaman detail terbuka dan tautan sumber asli bisa diklik.
4. Siapkan tab cadangan: `/bandingkan?q=konser+musik+tahun+baru+2027`.
5. Siapkan tangkapan layar cadangan bila internet mati.

## Alur 15 menit

| Waktu | Bagian | Pembicara |
|---|---|---|
| 0:00–1:30 | Masalah: agenda budaya tersebar, sulit dicari | Dhivanissa |
| 1:30–3:00 | Korpus dan metode crawling | Dhivanissa |
| 3:00–4:30 | Preprocessing dan struktur indeks | Niswatul |
| 4:30–6:00 | TF-IDF Cosine dan Okapi BM25 | Niswatul |
| 6:00–7:30 | Ground truth dan hasil evaluasi | Niswatul |
| 7:30–8:00 | Prinsip antarmuka EventDesk | Ahmad |
| 8:00–11:30 | Demo langsung | Ahmad, dibantu tim |
| 11:30–13:00 | Keterbatasan dan kesimpulan | Dhivanissa |
| 13:00–15:00 | Tanya jawab | Semua |

## Skenario demo

1. **Beranda** — tunjukkan pengumuman, hero, dan kurasi Aceh lebih dulu.
   Sebutkan bahwa setiap baris menampilkan tanggal, kota, kategori, sumber,
   dan status.
2. **Query alami** — cari `event yang banyak agenda musik nya`.
   Jelaskan bahwa kata `musik` dikenali sebagai petunjuk kategori dan
   memengaruhi peringkat, bukan memaksa filter.
3. **Tanggal** — cari `konser musik tahun baru 2027`.
   Tunjukkan filter tanggal 29 Des 2026 – 2 Jan 2027 pada ringkasan hasil.
4. **Aceh** — cari `festival tari tradisional aceh`, lalu klik `Hanya Aceh`.
5. **Kategori** — cari `film pendek festival`; tunjukkan chip Film aktif.
6. **Detail** — buka satu hasil; tunjukkan ringkasan dari dokumen asli,
   status, dan tombol sumber. Untuk event yang sudah lewat, tunjukkan label
   `Selesai` dan ajakan membaca liputan.
7. **Perbandingan** — buka `/bandingkan?q=konser+musik+tahun+baru+2027`.
   Tunjukkan dua kolom peringkat, irisan dokumen, dan tabel evaluasi.
8. **Ganti algoritma** — pada halaman hasil, klik `TF-IDF` lalu `BM25`.
   Tunjukkan urutan berubah dan skor tidak dibandingkan langsung.

## Pertanyaan yang sering muncul

- **Kenapa Aceh diutamakan?** Prioritas berupa kurasi beranda dan filter,
  bukan penguatan skor global. Pengguna tetap bisa mencari seluruh Indonesia.
- **Apakah ringkasan dibuat AI?** Tidak. Teks detail diambil dari dokumen
  hasil crawl; tautan sumber asli selalu disertakan.
- **Kenapa BM25 lebih baik?** Panjang dokumen tidak seragam. Saturasi BM25
  meredam dokumen sangat panjang, sedangkan TF-IDF lebih mudah jenuh.
- **Bagaimana ground truth disusun?** Dari metadata kategori, tanggal, dan
  kota, dengan daftar pengecualian yang ditulis di `scripts/build_qrels.py`
  dan ditinjau di `results/qrels_review.md`.
- **Mengapa hanya 395 dokumen?** Melebihi batas minimum 300, dengan rentang
  September 2026–Maret 2027 dan sembilan sumber yang mengizinkan crawling.
  Dua tahap pembersihan membuang 40 dokumen non-budaya dan mendokumentasikan
  alasannya di `results/`.

## Cadangan bila koneksi bermasalah

- Aplikasi berjalan lokal; hanya tautan sumber yang membutuhkan internet.
- Indeks dan korpus sudah tersimpan di `indexes/` dan `data/`.
- Tangkapan layar beranda, hasil, detail, dan perbandingan disiapkan di
  folder `results/screenshots/`.
