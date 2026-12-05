# Hasil evaluasi EventDesk

- Waktu: 2026-12-05 12:32
- Korpus: 400 dokumen
- Query: 9
- AP dihitung pada seluruh peringkat; P/R/F1 pada k=5 dan k=10.

| Query | Rel. | AP B | AP T | P@5 B | P@5 T | R@5 B | R@5 T | F1@5 B | F1@5 T |
|---|---|---|---|---|---|---|---|---|---|
| tari tradisional aceh | 4 | 0.804 | 0.538 | 0.800 | 0.600 | 1.000 | 0.750 | 0.889 | 0.667 |
| pameran seni desember 2026 | 1 | 1.000 | 1.000 | 0.200 | 0.200 | 1.000 | 1.000 | 0.333 | 0.333 |
| konser januari 2027 di jakarta | 15 | 1.000 | 1.000 | 1.000 | 1.000 | 0.333 | 0.333 | 0.500 | 0.500 |
| agenda budaya banda aceh | 9 | 0.507 | 0.494 | 0.400 | 0.600 | 0.222 | 0.333 | 0.286 | 0.429 |
| kuliner khas aceh | 6 | 0.948 | 0.875 | 0.800 | 1.000 | 0.667 | 0.833 | 0.727 | 0.909 |
| pertunjukan teater dan wayang | 3 | 1.000 | 0.778 | 0.600 | 0.400 | 1.000 | 0.667 | 0.750 | 0.500 |
| film pendek festival | 4 | 0.950 | 1.000 | 0.800 | 0.800 | 1.000 | 1.000 | 0.889 | 0.889 |
| workshop dan kelas kreatif | 3 | 0.833 | 0.767 | 0.400 | 0.400 | 0.667 | 0.667 | 0.500 | 0.500 |
| konser musik tahun baru 2027 | 11 | 1.000 | 0.886 | 1.000 | 0.800 | 0.455 | 0.364 | 0.625 | 0.500 |
| **MAP** | | **0.894** | **0.815** | **0.667** | **0.644** | **0.705** | **0.661** | **0.611** | **0.581** |

Dokumen relevan tiap query tercatat di `data/qrels.json`.