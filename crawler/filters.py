"""Penyaring dokumen terhadap rentang korpus EventDesk.

Modul ini dipakai crawler adapter dan pipeline agar aturan yang sama
diterapkan di kedua tempat: dokumen yang di luar rentang tidak boleh
menghabiskan kuota limit sumber.
"""

from __future__ import annotations

from datetime import date

from config import (
    CORPUS_END,
    CORPUS_START,
    PUBLICATION_END,
    PUBLICATION_START,
)
from crawler.models import Document
from crawler.utils import intersects_range

# Judul berita Humas Pemerintah Aceh hanya diterima bila menyebut kegiatan
# atau tradisi budaya. Berita rapat, anggaran, pelantikan, dan bantuan
# pemerintahan tidak termasuk korpus event budaya.
HUMAS_CULTURAL_TITLE_TERMS = (
    "festival",
    "pameran",
    "maulid",
    "peusijuek",
    "kenduri",
    "tari",
    "musik",
    "seni",
    "budaya",
    "mtq",
    "mqk",
    "adat",
    "tradisi",
    "lomba",
    "pentas",
    "bazar",
    "karnaval",
    "pertunjukan",
    "gema karsa",
    "bungong jaroe",
)

# Eventbanget memuat banyak jenis acara. Judul berikut jelas bukan agenda
# budaya/seni (kecantikan, farmasi, olahraga, pramuka), sehingga tidak
# dimasukkan ke korpus. Daftar ini sengaja pendek dan eksplisit agar mudah
# diaudit.
EVENTBANGET_OFF_TOPIC_TERMS = (
    "pharmanova",
    "jakarta x beauty",
    "rallycross",
    "scout competition",
    "jekate running",
)


def to_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def document_in_corpus(document: Document) -> bool:
    start = to_date(document.event_start)
    end = to_date(document.event_end)
    published = to_date(document.published_at)

    if start or end:
        return intersects_range(start, end, CORPUS_START, CORPUS_END)
    if published:
        return PUBLICATION_START <= published <= PUBLICATION_END
    return False
