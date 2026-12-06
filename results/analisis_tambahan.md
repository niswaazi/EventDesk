# Analisis tambahan EventDesk

- Korpus: 395 dokumen, 9 query
- Pengaturan bawaan: k1=1.5, b=0.75
- MAP bawaan: BM25 0.894, TF-IDF 0.815

## 1. Sensitivitas BM25 (MAP)

| k1 \ b | b=0.0 | b=0.25 | b=0.5 | b=0.75 | b=1.0 |
|---|---|---|---|---|---|
| 0.5 | 0.849 | 0.859 | 0.847 | 0.856 | 0.856 |
| 1.0 | 0.881 | 0.882 | 0.894 | 0.877 | 0.867 |
| 1.2 | 0.886 | 0.897 | 0.890 | 0.875 | 0.867 |
| 1.5 | 0.886 | 0.891 | 0.891 | 0.894 | 0.876 |
| 2.0 | 0.898 | 0.893 | 0.898 | 0.893 | 0.888 |
| 3.0 | 0.883 | 0.904 | 0.909 | 0.901 | 0.881 |

## 2. Ablasi penguatan skor dan filter tanggal

| Kondisi | MAP BM25 | MAP TF-IDF | P@5 BM25 | P@5 TF-IDF |
|---|---|---|---|---|
| Bawaan | 0.894 | 0.815 | 0.667 | 0.644 |
| Tanpa penguatan kategori/status/Aceh | 0.802 | 0.754 | 0.600 | 0.578 |
| Tanpa penguatan dan tanpa filter tanggal | 0.565 | 0.537 | 0.422 | 0.422 |

## 3. AP per query pada tiap kondisi (BM25 / TF-IDF)

| Query | Bawaan | Tanpa penguatan kategori/status/Aceh | Tanpa penguatan dan tanpa filter tanggal |
|---|---|---|---|
| tari tradisional aceh | 0.804 / 0.538 | 0.618 / 0.200 | 0.618 / 0.200 |
| pameran seni desember 2026 | 1.000 / 1.000 | 1.000 / 1.000 | 0.333 / 0.500 |
| konser januari 2027 di jakarta | 1.000 / 1.000 | 1.000 / 1.000 | 0.431 / 0.353 |
| agenda budaya banda aceh | 0.507 / 0.494 | 0.506 / 0.491 | 0.506 / 0.491 |
| kuliner khas aceh | 0.948 / 0.875 | 0.862 / 0.786 | 0.862 / 0.786 |
| pertunjukan teater dan wayang | 1.000 / 0.778 | 0.833 / 0.758 | 0.833 / 0.758 |
| film pendek festival | 0.950 / 1.000 | 0.804 / 1.000 | 0.804 / 1.000 |
| workshop dan kelas kreatif | 0.833 / 0.767 | 0.656 / 0.714 | 0.656 / 0.714 |
| konser musik tahun baru 2027 | 1.000 / 0.886 | 0.941 / 0.837 | 0.040 / 0.036 |
