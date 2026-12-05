# Kerangka laporan Kelompok 9 — EventDesk

Dokumen ini adalah kerangka isi untuk `Kelompok_9.pdf`. Angka final diambil
dari `results/evaluation.md` setelah `python scripts/evaluate.py` dijalankan
ulang pada korpus final.

## Halaman judul

- Judul: **EventDesk: Mesin Pencarian Agenda Budaya Indonesia dengan
  Perbandingan TF-IDF Cosine dan Okapi BM25**
- Mata kuliah: Penelusuran Informasi 2026
- Kelompok 9:
  - Dhivanissa Putri Mela
  - Niswatul 'Azimah (2408107010003)
  - Ahmad Zikri Pasya
- Tanggal: Desember 2026

## 1. Pendahuluan

- Latar belakang: agenda budaya tersebar di banyak situs, portal pariwisata,
  dan media daerah; informasi sering terpisah dari tanggal dan lokasi.
- Rumusan masalah: bagaimana mengumpulkan, menyeragamkan, dan mengambil
  kembali dokumen event budaya Indonesia secara relevan.
- Tujuan:
  1. membangun korpus event budaya Indonesia melalui crawling;
  2. menerapkan preprocessing dan indeks terbalik;
  3. membandingkan TF-IDF Cosine dan Okapi BM25;
  4. mengevaluasi dengan ground truth dan metrik IR;
  5. menyajikan antarmuka pencarian yang bersih.
- Batasan: korpus 1 September 2026–31 Maret 2027; sembilan sumber; fokus
  bahasa Indonesia; prioritas kurasi Aceh.

## 2. Tinjauan pustaka

- Information Retrieval dan model ruang vektor.
- TF-IDF dan cosine similarity.
- Okapi BM25: saturasi frekuensi (`k1`) dan normalisasi panjang (`b`).
- Evaluasi: precision, recall, F1, average precision, MAP.
- Preprocessing bahasa Indonesia: case folding, tokenisasi, stopword, Sastrawi.

## 3. Metodologi

### 3.1 Arsitektur sistem

Crawler → `documents.jsonl` → pembersihan → preprocessing → indeks terbalik →
mesin pencarian (TF-IDF/BM25) → Flask UI → evaluasi.

### 3.2 Crawling dan korpus

- Sembilan sumber: Infokonser, Indonesia Travel, ICCN, Eventbanget,
  Disbudpar Aceh, Humas Aceh, AJNN, Tribun Aceh, RRI.
- Satu halaman = satu dokumen.
- Cache halaman mentah, robots.txt, rate limit per domain, deduplikasi.
- Penyaringan judul agar berita pemerintahan non-event tidak masuk.
- Hasil akhir: **395 dokumen**, **39 dokumen Aceh**, rentang 2026–2027.
- Tabel sebaran sumber dan kategori dari `results/corpus_cleanup.md` dan
  `results/offtopic_cleanup.md`.

### 3.3 Preprocessing

- Cleaning HTML dan entitas.
- Case folding.
- Tokenisasi.
- Stopword removal.
- Stemming Sastrawi.
- Pembobotan field: judul 2×, deskripsi/tag/kategori 1×, isi 1×.

### 3.4 Indeks

- Inverted index: `term → [(doc_index, tf)]`.
- `df`, `idf_bm25`, `idf_tfidf`, panjang dokumen, `avgdl`.
- Metadata dokumen disimpan terpisah dari postings agar mudah diaudit.

### 3.5 Query

- Pemisahan istilah, filter tanggal, petunjuk kategori/status.
- Contoh: `tahun baru 2027` → 29 Des 2026–2 Jan 2027.
- Contoh: `film pendek festival` → petunjuk kategori Film.
- Filter UI: kategori, status, hanya Aceh, halaman.

### 3.6 Algoritma

- **TF-IDF Cosine**: bobot `tf × idf`, normalisasi L2, cosine.
- **Okapi BM25**: `k1 = 1.5`, `b = 0.75`.
- Keduanya memakai indeks dan preprocessing yang sama.

## 4. Implementasi

- Struktur folder dan peran modul.
- Flask routes: beranda, pencarian, detail, banding, tentang, API.
- Antarmuka: hero pencarian, warna sunkist, kartu baris, status event,
  filter, responsif, reduced motion.
- Penanganan event lampau: label selesai dan tautan liputan.

## 5. Evaluasi

### 5.1 Ground truth

- 9 query, 56 pasangan relevan.
- Disusun dari kriteria metadata (kategori, tanggal, kota) dan daftar
  pengecualian yang didokumentasikan.
- Tabel query dan jumlah dokumen relevan dari `data/qrels.json`.

### 5.2 Metrik

- AP dan MAP.
- P@5, R@5, F1@5.
- P@10, R@10, F1@10.

### 5.3 Hasil

- Tabel per query dari `results/evaluation.md`.
- Ringkasan MAP, P@5, R@5, F1@5, P@10, R@10.
- Pembahasan: BM25 sedikit unggul karena normalisasi panjang dokumen;
  TF-IDF kompetitif pada query dengan istilah yang sangat khas.
- Contoh query yang berubah peringkat antara kedua algoritma.

### 5.4 Analisis kesalahan

- Dokumen misklasifikasi kategori.
- Event dengan tanggal tidak eksplisit.
- Query ambigu dan sinonim.
- Dampak panjang dokumen terhadap TF-IDF.

## 6. Kesimpulan

- Korpus 400 dokumen berhasil dibangun dan diaudit.
- Preprocessing dan indeks terbalik berjalan konsisten untuk kedua algoritma.
- BM25 memberikan MAP lebih tinggi; TF-IDF tetap menjadi pembanding yang
  mudah dijelaskan.
- Antarmuka menyajikan hasil ringkas dengan tautan sumber asli.
- Saran: menambah sumber, memperluas qrels, dan menambahkan penilaian
  relevansi berjenjang.

## 7. Referensi

- Manning, Raghavan, Schütze. *Introduction to Information Retrieval*. 2008.
- Robertson & Zaragoza. *The Probabilistic Relevance Framework: BM25 and
  Beyond*. 2009.
- Sastrawi. Indonesian stemmer.
- Dokumentasi Flask, BeautifulSoup, Requests.

## 8. Kontribusi anggota

| Anggota | Kontribusi |
|---|---|
| Dhivanissa Putri Mela | Crawling, adapter sumber, pembersihan korpus, audit data |
| Niswatul 'Azimah | Preprocessing, indeks, TF-IDF/BM25, qrels, evaluasi |
| Ahmad Zikri Pasya | Flask, template/CSS/JS, visualisasi, laporan & slide |

## Lampiran

- Tangkapan layar: beranda, hasil pencarian, detail, perbandingan, tentang.
- Contoh query dan hasil.
- Tautan repositori dan cara menjalankan (`README.md`).
