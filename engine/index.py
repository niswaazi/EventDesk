"""Pembangun dan pemuat indeks terbalik EventDesk.

Indeks menyimpan:
- postings: term -> [[index_dokumen, frekuensi_terboboti], ...]
- panjang dokumen dan rata-rata panjang (untuk BM25)
- IDF untuk TF-IDF dan BM25
- metadata dokumen (tanpa badan penuh? badan tetap disimpan untuk cuplikan)

Bobot field: judul 2x, deskripsi/tag/kategori 1x, badan 1x. Skema ini
sederhana, mudah dijelaskan di laporan, dan sama untuk kedua algoritma
sehingga perbandingan TF-IDF vs BM25 adil.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from config import BM25_B, BM25_K1, INDEX_DOCS_PATH, INDEX_PATH
from engine.text import analyze_list

INDEX_VERSION = 1
TITLE_WEIGHT = 2
DESCRIPTION_WEIGHT = 1
TAGS_WEIGHT = 1
CATEGORY_WEIGHT = 1
BODY_WEIGHT = 1

DOC_FIELDS = (
    "doc_id",
    "url",
    "source",
    "source_type",
    "title",
    "description",
    "body",
    "published_at",
    "event_start",
    "event_end",
    "city",
    "province",
    "country",
    "category",
    "tags",
    "is_aceh",
    "status",
)


def _weighted_terms(document: dict[str, Any]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for term in analyze_list(document.get("title") or ""):
        counts[term] += TITLE_WEIGHT
    for term in analyze_list(document.get("description") or ""):
        counts[term] += DESCRIPTION_WEIGHT
    for term in analyze_list(" ".join(document.get("tags") or [])):
        counts[term] += TAGS_WEIGHT
    for term in analyze_list(document.get("category") or ""):
        counts[term] += CATEGORY_WEIGHT
    for term in analyze_list(document.get("body") or ""):
        counts[term] += BODY_WEIGHT
    return counts


def _record(document: dict[str, Any], length: int) -> dict[str, Any]:
    record = {field: document.get(field) for field in DOC_FIELDS}
    record["tags"] = list(document.get("tags") or [])
    record["length"] = length
    return record


def build_index(
    documents: Iterable[dict[str, Any]],
    *,
    index_path: Path = INDEX_PATH,
    docs_path: Path = INDEX_DOCS_PATH,
    k1: float = BM25_K1,
    b: float = BM25_B,
    progress: bool = True,
) -> dict[str, Any]:
    documents = list(documents)
    if not documents:
        raise ValueError("Tidak ada dokumen untuk diindeks")

    postings: dict[str, list[list[int]]] = {}
    doc_records: list[dict[str, Any]] = []
    tf_maps: list[Counter[str]] = []
    lengths: list[int] = []

    total = len(documents)
    for index, document in enumerate(documents):
        counts = _weighted_terms(document)
        length = sum(counts.values())
        tf_maps.append(counts)
        lengths.append(length)
        doc_records.append(_record(document, length))
        for term, frequency in counts.items():
            postings.setdefault(term, []).append([index, frequency])
        if progress and (index + 1) % 50 == 0:
            print(f"  [index] {index + 1}/{total} dokumen diproses")

    n_docs = len(doc_records)
    avgdl = sum(lengths) / n_docs if n_docs else 0.0

    df = {term: len(entries) for term, entries in postings.items()}
    idf_bm25 = {
        term: math.log(1 + (n_docs - freq + 0.5) / (freq + 0.5))
        for term, freq in df.items()
    }
    idf_tfidf = {
        term: math.log((n_docs + 1) / (freq + 1)) + 1.0
        for term, freq in df.items()
    }

    doc_norms: list[float] = []
    for counts in tf_maps:
        norm = math.sqrt(
            sum((frequency * idf_tfidf[term]) ** 2 for term, frequency in counts.items())
        )
        doc_norms.append(norm)

    payload = {
        "meta": {
            "version": INDEX_VERSION,
            "built_at": datetime.now(timezone.utc).isoformat(),
            "n_docs": n_docs,
            "vocabulary": len(postings),
            "avgdl": avgdl,
            "k1": k1,
            "b": b,
            "weights": {
                "title": TITLE_WEIGHT,
                "description": DESCRIPTION_WEIGHT,
                "tags": TAGS_WEIGHT,
                "category": CATEGORY_WEIGHT,
                "body": BODY_WEIGHT,
            },
        },
        "documents": doc_records,
        "postings": postings,
        "df": df,
        "idf_bm25": idf_bm25,
        "idf_tfidf": idf_tfidf,
        "doc_norms": doc_norms,
    }

    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    docs_path.write_text(
        json.dumps(doc_records, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload


def load_index(index_path: Path = INDEX_PATH) -> dict[str, Any]:
    if not index_path.exists():
        raise FileNotFoundError(
            f"Indeks belum ada: {index_path}. Jalankan scripts/build_index.py"
        )
    return json.loads(index_path.read_text(encoding="utf-8"))
