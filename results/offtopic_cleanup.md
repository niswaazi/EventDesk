# Pembersihan event non-budaya

- Sebelum: 400 dokumen
- Dibuang: 5 dokumen
- Sesudah: 395 dokumen
- Cadangan: `documents.pre-offtopic.jsonl`

## Aturan

Hanya dokumen Eventbanget yang judulnya memuat salah satu istilah berikut yang dibuang:

`pharmanova`, `jakarta x beauty`, `rallycross`, `scout competition`, `jekate running`

Istilah yang sama dipakai `crawler/sources/eventbanget.py`, sehingga crawl berikutnya tidak mengambil ulang event tersebut.

## Dokumen yang dibuang

| doc_id | tanggal | kategori | judul |
|---|---|---|---|
| `eventbanget-6b85170e654d` | 2026-11-05 | Budaya | Pharmanova ITB 2026/2027 |
| `eventbanget-46bffb833c0c` | 2026-12-03 | Musik | Jakarta X Beauty 2026 |
| `eventbanget-80de151d9590` | 2026-12-05 | Budaya | FIA Rallycross World Cup Indonesia 2026 |
| `eventbanget-f4e53683f87f` | 2026-12-12 | Budaya | Wijaya Scout Competition Season 4 |
| `eventbanget-1489fb13a184` | 2026-12-13 | Budaya | JEKATE Running 2026 by PAM JAYA |

## Komposisi setelah pembersihan

| Sumber | Dokumen |
|---|---|
| Infokonser | 218 |
| Indonesia Travel | 60 |
| ICCN | 56 |
| Eventbanget | 25 |
| Disbudpar Aceh | 18 |
| Humas Aceh | 13 |
| AJNN | 2 |
| Tribun Aceh | 2 |
| RRI | 1 |

| Kategori | Dokumen |
|---|---|
| Musik | 206 |
| Festival | 90 |
| Budaya | 56 |
| Kuliner | 12 |
| Pameran | 10 |
| Tari | 7 |
| Teater | 6 |
| Film | 4 |
| Workshop | 4 |