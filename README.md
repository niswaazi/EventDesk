# EventDesk

Mesin pencarian agenda budaya Indonesia. EventDesk mengumpulkan liputan dan
pengumuman event dari sumber daring, membersihkan dan mengindeksnya, lalu
menyediakan pencarian teks bebas dengan dua algoritma Information Retrieval:
**Okapi BM25** dan **TF-IDF Cosine**.

Korpus dipusatkan pada event **1 September 2026 – 31 Maret 2027**, dengan
prioritas kurasi Aceh, lalu panggung nasional dan internasional. Setiap
dokumen mewakili satu halaman sumber dan menyimpan URL aslinya.

## Struktur proyek

```text
EventDesk/
├── app.py                  # aplikasi Flask (beranda, pencarian, detail, banding)
├── config.py               # path, rentang korpus, parameter retrieval
├── crawler/                # adapter per sumber + aturan penyaringan
├── engine/                 # preprocessing, indeks, query, TF-IDF, BM25, snippet
├── scripts/                # crawl, bersihkan korpus, indeks, qrels, evaluasi, CLI
├── data/                   # documents.jsonl, qrels.json, laporan crawl
├── indexes/                # index.json + documents.json (hasil build)
├── results/                # evaluation.json/.md, qrels_review.md, corpus_cleanup.md
├── templates/              # Jinja: base, index, detail, compare, about, 404
└── static/                 # CSS dan JS antarmuka
```

## Menjalankan aplikasi

```powershell
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Buka URL lokal yang ditampilkan Streamlit. Untuk Streamlit Community Cloud,
atur **Main file path** ke `streamlit_app.py`, lalu deploy ulang.
Antarmuka Streamlit memakai stylesheet dan pola visual EventDesk yang sama
dengan versi Flask, termasuk jelajah, pencarian, detail agenda, dan perbandingan.

Versi Flask lama tetap dapat dijalankan secara lokal dengan `python app.py`
dan dibuka di <http://127.0.0.1:5000>. Halaman Flask yang tersedia:

| Rute | Isi |
|---|---|
| `/` | beranda + kurasi Desember 2026, pencarian, filter |
| `/?q=...` | hasil pencarian dengan TF-IDF atau BM25 |
| `/dokumen/<doc_id>` | detail dokumen dan tautan sumber asli |
| `/bandingkan` | perbandingan langsung + tabel evaluasi |
| `/tentang` | metodologi, sumber, parameter, tim |
| `/api/search?q=...` | JSON hasil pencarian |

## Pipeline dari nol

Jalankan berurutan dari akar proyek:

```powershell
# 1. Ambil dokumen dari sembilan sumber (butuh koneksi internet)
python scripts/crawl.py

# 2. Bersihkan berita pemerintahan yang bukan event budaya
python scripts/clean_corpus.py

# 3. Buang event Eventbanget yang jelas non-budaya (kecantikan, olahraga, ...)
python scripts/clean_offtopic.py

# 4. Bangun indeks terbalik (Sastrawi; sekitar 6–8 menit)
python scripts/build_index.py

# 5. Susun ground truth relevansi (9 query)
python scripts/build_qrels.py

# 6. Hitung P@k, R@k, F1@k, AP, dan MAP
python scripts/evaluate.py
```

Langkah 1–3 menghasilkan `data/documents.jsonl`; langkah 4 menghasilkan
`indexes/index.json`; langkah 5–6 menghasilkan `data/qrels.json` dan
`results/evaluation.*`.

## Pencarian dari terminal

```powershell
python scripts/search.py "festival tari aceh" --algo bm25 --top 10
python scripts/search.py "konser januari 2027 di jakarta" --algo tfidf
python scripts/search.py "agenda budaya" --aceh --status upcoming
```

## Preprocessing dan indeks

Teks judul, deskripsi, dan isi melewati tahap yang sama untuk kedua algoritma:

1. **Cleaning** — hapus tag HTML, entitas, dan spasi berlebih.
2. **Case folding** — ubah ke huruf kecil.
3. **Tokenization** — pisahkan kata dan angka.
4. **Stopword removal** — buang kata umum bahasa Indonesia.
5. **Stemming** — Sastrawi, mis. `pertunjukan` → `tunjuk`.
6. **Indexing** — inverted index berisi `df`, `tf` per dokumen, panjang
   dokumen, dan rata-rata panjang (`avgdl`).

Kedua algoritma memakai indeks, preprocessing, dan bobot judul yang sama.
Perbedaan hasil murni berasal dari rumus pembobotan dan normalisasi panjang.

## Algoritma

- **TF-IDF Cosine** — bobot `tf × idf`, kemiripan diukur dengan kosinus sudut
  antara vektor query dan dokumen.
- **Okapi BM25** — `k1 = 1.5`, `b = 0.75`; frekuensi kata mengalami saturasi
  dan panjang dokumen dinormalkan.

Query alami juga dipetakan ke filter tanggal dan kategori, misalnya
`Desember 2026`, `tahun baru 2027`, `Januari 2027`, atau `film pendek`.

## Evaluasi

Ground truth disusun dari metadata (kategori, tanggal, kota) dengan daftar
pengecualian yang didokumentasikan, sehingga dapat diaudit ulang. Metrik yang
dihitung: AP dan MAP, P@5, R@5, F1@5, P@10, R@10, F1@10.

Hasil terbaru ada di [`results/evaluation.md`](results/evaluation.md) dan
dirender di halaman `/bandingkan`.

## Etika crawling

- Memeriksa `robots.txt` sebelum mengambil halaman.
- Membatasi laju permintaan per domain.
- Menyimpan cache halaman mentah di `data/raw/`.
- Menautkan kembali ke URL sumber asli; EventDesk tidak mengklaim tulisan
  sebagai miliknya dan tidak membuat ringkasan dengan model bahasa.

## Tim

Kelompok 9 — Penelusuran Informasi 2026

- Dhivanissa Putri Mela — crawling dan korpus
- Niswatul 'Azimah — preprocessing, indeks, TF-IDF/BM25, evaluasi
- Ahmad Zikri Pasya — antarmuka Flask, visualisasi, laporan dan presentasi
