"""Konfigurasi pusat EventDesk.

Semua path dan parameter korpus diletakkan di sini supaya crawler,
indexer, dan aplikasi web memakai sumber kebenaran yang sama.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Path
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DOCUMENTS_PATH = DATA_DIR / "documents.jsonl"
CRAWL_REPORT_PATH = DATA_DIR / "crawl_report.json"
INDEX_DIR = BASE_DIR / "indexes"
INDEX_PATH = INDEX_DIR / "index.json"
INDEX_DOCS_PATH = INDEX_DIR / "documents.json"
RESULTS_DIR = BASE_DIR / "results"
QRELS_PATH = DATA_DIR / "qrels.json"
EVALUATION_PATH = RESULTS_DIR / "evaluation.json"

for _p in (DATA_DIR, RAW_DIR, INDEX_DIR, RESULTS_DIR):
    _p.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Korpus
# ---------------------------------------------------------------------------
# Event yang dicari pengguna: Desember 2026, awal 2027, dan dua bulan ke belakang.
CORPUS_START = date(2026, 9, 1)
CORPUS_END = date(2027, 3, 31)

# Batas penerbitan untuk berita/artikel yang tidak menyebut tanggal event.
PUBLICATION_START = date(2026, 9, 1)
PUBLICATION_END = date(2027, 3, 31)

TARGET_DOCS = 400
TODAY = date.today()  # dipakai untuk status upcoming/ongoing/past

# ---------------------------------------------------------------------------
# Crawler
# ---------------------------------------------------------------------------
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 "
    "EventDesk/1.0 (+proyek akademik Penelusuran Informasi; penggunaan wajar)"
)
REQUEST_TIMEOUT = 45
MIN_REQUEST_INTERVAL = 0.35  # detik antar-request ke domain yang sama
MAX_WORKERS = 4

# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------
DEFAULT_ALGORITHM = "bm25"
BM25_K1 = 1.5
BM25_B = 0.75
ACEH_BOOST = 0.12  # penguatan kecil, bukan pengganti relevansi
