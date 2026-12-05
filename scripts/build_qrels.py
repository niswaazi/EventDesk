"""Susun ground truth relevansi EventDesk.

Setiap query punya kriteria eksplisit yang bisa diperiksa ulang: kategori,
rentang tanggal, dan lokasi diambil dari metadata dokumen hasil crawl. Setelah
seleksi otomatis, sejumlah kecil dokumen yang lolos metadata tetapi isinya
tidak cocok dibuang lewat daftar EXCLUDE beserta alasannya.

Keluaran:
    data/qrels.json
    results/qrels_review.md
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DOCUMENTS_PATH, QRELS_PATH, RESULTS_DIR  # noqa: E402

REVIEW_PATH = RESULTS_DIR / "qrels_review.md"

CULTURAL_CATEGORIES = {
    "Festival",
    "Tari",
    "Teater",
    "Pameran",
    "Film",
    "Sastra",
    "Workshop",
    "Musik",
    "Kuliner",
}

# Dokumen yang lolos seleksi metadata tetapi tidak cocok dengan maksud query.
# Setiap entri menyertakan alasan agar keputusan bisa diaudit.
EXCLUDE: dict[int, dict[str, str]] = {
    1: {
        "disbudpar-44ba2361bb61": "berita penetapan warisan budaya, bukan pertunjukan tari",
        "tribun-aceh-86178d7a4b2c": "bimtek guru dan seniman, bukan pertunjukan tari",
    },
    2: {},
    3: {},
    4: {
        "humas-36d0b1a7ea15": "seminar proposal tesis, bukan agenda budaya publik",
    },
    5: {
        "humas-b3e4d08c4ad2": "tradisi kenduri maulid, bukan ulasan kuliner khas",
    },
    6: {
        "infokonser-fd1b56329f2c": "festival musik, bukan teater",
        "infokonser-eae69d1f81f6": "konser musik, bukan teater",
        "infokonser-b6916f650471": "konser musik, bukan teater",
    },
    7: {},
    8: {
        "humas-36d0b1a7ea15": "seminar proposal tesis, bukan kelas kreatif",
        "iccn-9761ae2556f2": "workshop afiliasi pemasaran, bukan kelas kreatif",
    },
    9: {},
}


def load_documents() -> list[dict]:
    documents = []
    with DOCUMENTS_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                documents.append(json.loads(line))
    return documents


def overlaps(document: dict, start: date, end: date) -> bool:
    """True bila rentang tanggal event beririsan dengan rentang query."""
    try:
        doc_start = date.fromisoformat(str(document.get("event_start"))[:10])
        doc_end = date.fromisoformat(
            str(document.get("event_end") or document.get("event_start"))[:10]
        )
    except (TypeError, ValueError):
        return False
    return doc_start <= end and doc_end >= start


def city_is(document: dict, name: str) -> bool:
    return (document.get("city") or "").strip().lower() == name.lower()


def city_contains(document: dict, name: str) -> bool:
    return name.lower() in (document.get("city") or "").lower()


def category_is(document: dict, name: str) -> bool:
    return (document.get("category") or "").strip().lower() == name.lower()


QUERIES = [
    {
        "qid": 1,
        "query": "tari tradisional aceh",
        "criteria": (
            "Dokumen Aceh berkategori Tari yang membahas tari tradisional. "
            "Berita penetapan warisan budaya dan bimbingan teknis tidak dihitung."
        ),
        "select": lambda d: bool(d.get("is_aceh")) and category_is(d, "Tari"),
    },
    {
        "qid": 2,
        "query": "pameran seni desember 2026",
        "criteria": (
            "Dokumen berkategori Pameran yang berlangsung pada Desember 2026."
        ),
        "select": lambda d: category_is(d, "Pameran")
        and overlaps(d, date(2026, 12, 1), date(2026, 12, 31)),
    },
    {
        "qid": 3,
        "query": "konser januari 2027 di jakarta",
        "criteria": (
            "Dokumen berkategori Musik yang berlangsung pada Januari 2027 "
            "dan berlokasi di Jakarta."
        ),
        "select": lambda d: category_is(d, "Musik")
        and overlaps(d, date(2027, 1, 1), date(2027, 1, 31))
        and city_contains(d, "jakarta"),
    },
    {
        "qid": 4,
        "query": "agenda budaya banda aceh",
        "criteria": (
            "Agenda budaya publik berkategori seni/budaya di Banda Aceh: "
            "festival, pameran, musik, tari, teater, kuliner, film, sastra, "
            "atau workshop. Rapat dan administrasi pemerintahan tidak dihitung."
        ),
        "select": lambda d: city_is(d, "Banda Aceh")
        and (d.get("category") or "") in CULTURAL_CATEGORIES,
    },
    {
        "qid": 5,
        "query": "kuliner khas aceh",
        "criteria": (
            "Dokumen Aceh berkategori Kuliner tentang makanan, kopi, atau "
            "tradisi gastronomi khas Aceh."
        ),
        "select": lambda d: bool(d.get("is_aceh")) and category_is(d, "Kuliner"),
    },
    {
        "qid": 6,
        "query": "pertunjukan teater dan wayang",
        "criteria": (
            "Dokumen berkategori Teater: pertunjukan teater, drama musikal, "
            "atau pementasan wayang."
        ),
        "select": lambda d: category_is(d, "Teater"),
    },
    {
        "qid": 7,
        "query": "film pendek festival",
        "criteria": (
            "Dokumen berkategori Film: festival, pemutaran, nobar, atau "
            "penghargaan film."
        ),
        "select": lambda d: category_is(d, "Film"),
    },
    {
        "qid": 8,
        "query": "workshop dan kelas kreatif",
        "criteria": (
            "Dokumen berkategori Workshop tentang lokakarya, kelas, atau "
            "diskusi pengembangan sektor kreatif."
        ),
        "select": lambda d: category_is(d, "Workshop"),
    },
    {
        "qid": 9,
        "query": "konser musik tahun baru 2027",
        "criteria": (
            "Dokumen berkategori Musik yang berlangsung pada 29 Desember 2026 "
            "sampai 2 Januari 2027."
        ),
        "select": lambda d: category_is(d, "Musik")
        and overlaps(d, date(2026, 12, 29), date(2027, 1, 2)),
    },
]


def main() -> int:
    documents = load_documents()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    qrels = {"k": 10, "queries": []}
    lines = [
        "# Review ground truth",
        "",
        "Setiap kandidat lolos kriteria metadata pada berkas `scripts/build_qrels.py`.",
        "Dokumen yang dibuang lewat daftar EXCLUDE ditandai ~~coret~~ beserta alasannya.",
        "",
    ]

    for item in QUERIES:
        qid = item["qid"]
        selected = [document for document in documents if item["select"](document)]
        selected.sort(
            key=lambda document: (
                document.get("event_start") or "9999-12-31",
                document.get("title") or "",
            )
        )

        excluded = EXCLUDE.get(qid, {})
        relevant = [
            document["doc_id"]
            for document in selected
            if document["doc_id"] not in excluded
        ]

        qrels["queries"].append(
            {
                "qid": qid,
                "query": item["query"],
                "criteria": item["criteria"],
                "relevant": relevant,
            }
        )

        lines.append(f"## Q{qid}. {item['query']} — {len(relevant)} relevan")
        lines.append("")
        lines.append(f"*Kriteria:* {item['criteria']}")
        lines.append("")
        lines.append("| # | doc_id | judul | kategori | kota | tanggal | status |")
        lines.append("|---|---|---|---|---|---|---|")
        for index, document in enumerate(selected, start=1):
            doc_id = document["doc_id"]
            title = (document.get("title") or "").replace("|", "/")
            if doc_id in excluded:
                title = f"~~{title}~~ — {excluded[doc_id]}"
            lines.append(
                "| {i} | `{doc}` | {title} | {category} | {city} | {date} | {status} |".format(
                    i=index,
                    doc=doc_id,
                    title=title,
                    category=document.get("category"),
                    city=document.get("city") or document.get("province") or "-",
                    date=document.get("event_start") or "-",
                    status=document.get("status"),
                )
            )
        lines.append("")

    QRELS_PATH.write_text(
        json.dumps(qrels, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    REVIEW_PATH.write_text("\n".join(lines), encoding="utf-8")

    total = sum(len(item["relevant"]) for item in qrels["queries"])
    print(f"[qrels] {len(qrels['queries'])} query, {total} dokumen relevan")
    print(f"[qrels] {QRELS_PATH}")
    print(f"[qrels] {REVIEW_PATH}")
    for item in qrels["queries"]:
        print(f"  Q{item['qid']}: {len(item['relevant'])} relevan — {item['query']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
