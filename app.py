"""Aplikasi web EventDesk.

Antarmuka Flask untuk mesin pencarian EventDesk. Halaman utama menampilkan
kurasi bulan ini (Aceh lebih dulu), pencarian teks bebas, halaman detail
dokumen, serta halaman perbandingan TF-IDF dan BM25.

Jalankan:
    python app.py
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

from config import EVALUATION_PATH, QRELS_PATH, TODAY
from engine.search import SearchEngine

app = Flask(__name__)

_ENGINE: SearchEngine | None = None

MONTH_SHORT = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}

MONTH_LONG = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}

STATUS_LABEL = {
    "upcoming": "Akan datang",
    "ongoing": "Sedang berlangsung",
    "past": "Telah berlangsung",
}

ALGO_LABEL = {"bm25": "Okapi BM25", "tfidf": "TF-IDF Cosine"}


# ---------------------------------------------------------------------------
# Bantuan umum
# ---------------------------------------------------------------------------
def engine() -> SearchEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = SearchEngine()
    return _ENGINE


def _as_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except (TypeError, ValueError):
        return None


def _format_date(value: str | None) -> str:
    parsed = _as_date(value)
    if not parsed:
        return "Tanggal menyusul"
    return f"{parsed.day} {MONTH_SHORT[parsed.month]} {parsed.year}"


def _format_range(start: str | None, end: str | None) -> str:
    first = _as_date(start)
    last = _as_date(end) or first
    if not first:
        return "Tanggal menyusul"
    if not last or first == last:
        return _format_date(start)
    if first.year == last.year and first.month == last.month:
        return f"{first.day}–{last.day} {MONTH_SHORT[first.month]} {first.year}"
    return f"{_format_date(start)} – {_format_date(end)}"


def _overlaps(document: dict, start: date, end: date) -> bool:
    doc_start = _as_date(document.get("event_start"))
    doc_end = _as_date(document.get("event_end")) or doc_start
    if not doc_start or not doc_end:
        return False
    return doc_start <= end and doc_end >= start


def _by_start(document: dict) -> tuple[str, str]:
    return (document.get("event_start") or "9999-12-31", document.get("title") or "")


def _decorate(document: dict) -> dict:
    """Tambahkan label yang hanya dipakai tampilan."""
    item = dict(document)
    item["date_label"] = _format_range(
        document.get("event_start"), document.get("event_end")
    )
    item["status_label"] = STATUS_LABEL.get(document.get("status") or "", "Agenda")
    item["category_slug"] = (
        (document.get("category") or "budaya").lower().replace(" ", "-")
    )
    parsed = _as_date(document.get("event_start"))
    item["day_label"] = parsed.day if parsed else "—"
    item["month_label"] = MONTH_SHORT[parsed.month] if parsed else ""
    item["year_label"] = parsed.year if parsed else ""
    return item


def _unique(documents: list[dict]) -> list[dict]:
    seen: set[str] = set()
    result: list[dict] = []
    for document in documents:
        doc_id = document.get("doc_id")
        if not doc_id or doc_id in seen:
            continue
        seen.add(doc_id)
        result.append(document)
    return result


def _take(
    documents: list[dict],
    used: set[str],
    predicate,
    limit: int,
    sort_key=_by_start,
) -> list[dict]:
    picked = [
        document
        for document in documents
        if document.get("doc_id") not in used and predicate(document)
    ]
    picked.sort(key=sort_key)
    picked = picked[:limit]
    for document in picked:
        used.add(document["doc_id"])
    return picked


def build_sections(documents: list[dict]) -> list[dict]:
    used: set[str] = set()
    december_start = date(2026, 12, 1)
    december_end = date(2026, 12, 31)

    def aceh_events(document: dict) -> bool:
        return bool(document.get("is_aceh"))

    def december_other(document: dict) -> bool:
        return (
            not document.get("is_aceh")
            and document.get("status") != "past"
            and _overlaps(document, december_start, december_end)
        )

    def early_2027(document: dict) -> bool:
        return document.get("status") != "past" and _overlaps(
            document, date(2027, 1, 1), date(2027, 3, 31)
        )

    def recent_past(document: dict) -> bool:
        start = _as_date(document.get("event_start"))
        return (
            document.get("status") == "past"
            and start is not None
            and date(2026, 10, 1) <= start < december_end
        )

    status_rank = {"ongoing": 0, "upcoming": 1, "past": 2}

    def aceh_order(document: dict) -> tuple:
        rank = status_rank.get(document.get("status") or "", 3)
        start = _as_date(document.get("event_start"))
        if rank == 2:  # liputan terbaru lebih dulu
            return (rank, -(start.toordinal() if start else 0))
        return (rank, start.toordinal() if start else 99_999_999)

    def past_order(document: dict) -> int:
        start = _as_date(document.get("event_start"))
        return -(start.toordinal() if start else 0)

    sections = [
        {
            "id": "aceh",
            "title": "Aceh, panggung utama",
            "subtitle": "Agenda terdekat dan liputan terbaru dari tanah rencong.",
            "link": "/?aceh=1",
            "events": _take(documents, used, aceh_events, 6, sort_key=aceh_order),
        },
        {
            "id": "berlangsung",
            "title": "Sedang berlangsung",
            "subtitle": "Yang bisa kamu datangi hari ini.",
            "link": "/?status=ongoing",
            "events": _take(
                documents,
                used,
                lambda document: document.get("status") == "ongoing",
                4,
            ),
        },
        {
            "id": "desember",
            "title": "Desember 2026 di seluruh Indonesia",
            "subtitle": "Pilihan pertunjukan, festival, dan pameran.",
            "link": "/?q=Desember%202026",
            "events": _take(documents, used, december_other, 6),
        },
        {
            "id": "awal-2027",
            "title": "Menyambut awal 2027",
            "subtitle": "Agenda budaya Januari–Maret 2027.",
            "link": "/?q=Januari%202027",
            "events": _take(documents, used, early_2027, 6),
        },
        {
            "id": "lewat",
            "title": "Baru saja berlangsung",
            "subtitle": "Sudah selesai, tapi liputannya masih layak dibaca.",
            "link": "/?status=past",
            "events": _take(
                documents, used, recent_past, 5, sort_key=past_order
            ),
        },
    ]
    for section in sections:
        section["events"] = [_decorate(item) for item in section["events"]]
    return [section for section in sections if section["events"]]


def corpus_stats(documents: list[dict]) -> dict:
    categories = Counter(
        document.get("category") for document in documents if document.get("category")
    )
    sources = Counter(
        document.get("source") for document in documents if document.get("source")
    )
    return {
        "total": len(documents),
        "aceh": sum(1 for document in documents if document.get("is_aceh")),
        "categories": categories.most_common(),
        "sources": sources.most_common(),
        "upcoming": sum(
            1 for document in documents if document.get("status") == "upcoming"
        ),
        "ongoing": sum(
            1 for document in documents if document.get("status") == "ongoing"
        ),
        "past": sum(1 for document in documents if document.get("status") == "past"),
    }


# ---------------------------------------------------------------------------
# Filter tampilan
# ---------------------------------------------------------------------------
@app.template_filter("tanggal")
def filter_tanggal(value: str | None) -> str:
    return _format_date(value)


@app.template_filter("rentang")
def filter_rentang(pair) -> str:
    start, end = pair
    return _format_range(start, end)


@app.context_processor
def inject_globals() -> dict:
    return {
        "today": TODAY,
        "status_label": STATUS_LABEL,
        "algo_label": ALGO_LABEL,
    }


# ---------------------------------------------------------------------------
# Rute
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    search_engine = engine()
    documents = search_engine.documents

    query = (request.args.get("q") or "").strip()
    algorithm = (request.args.get("algo") or "bm25").lower()
    if algorithm not in {"bm25", "tfidf"}:
        algorithm = "bm25"
    category = (request.args.get("kategori") or "").strip() or None
    status = (request.args.get("status") or "").strip() or None
    province = (request.args.get("provinsi") or "").strip() or None
    aceh_only = request.args.get("aceh") == "1"
    try:
        page_number = max(1, int(request.args.get("halaman") or 1))
    except ValueError:
        page_number = 1
    per_page = 12

    browsing = bool(query or category or status or province or aceh_only)

    if browsing:
        response = search_engine.search(
            query,
            algorithm=algorithm,
            top_k=per_page,
            offset=(page_number - 1) * per_page,
            category=category,
            province=province,
            status=status,
            aceh_only=aceh_only,
        )
        total_pages = max(1, (response.total + per_page - 1) // per_page)
        hits = [
            {
                "document": _decorate(hit.document),
                "snippet": hit.snippet,
                "score": hit.score,
                "matched_terms": hit.matched_terms,
            }
            for hit in response.hits
        ]
    else:
        response = None
        total_pages = 1
        hits = []

    stats = corpus_stats(documents)
    context = {
        "query": query,
        "algorithm": algorithm,
        "category": category,
        "status": status,
        "province": province,
        "aceh_only": aceh_only,
        "processing": browsing,
        "hits": hits,
        "total": response.total if response else 0,
        "elapsed_ms": round(response.elapsed_ms, 1) if response else 0,
        "parsed": response.parsed if response else None,
        "page_number": page_number,
        "total_pages": total_pages,
        "stats": stats,
        "sections": [] if browsing else build_sections(documents),
        "facets": search_engine.facets(),
    }
    return render_template("index.html", **context)


@app.route("/event/<doc_id>")
def detail(doc_id: str):
    search_engine = engine()
    document = next(
        (item for item in search_engine.documents if item.get("doc_id") == doc_id),
        None,
    )
    if document is None:
        abort(404)

    related = [
        item
        for item in search_engine.documents
        if item.get("doc_id") != doc_id
        and (
            item.get("category") == document.get("category")
            or (
                document.get("is_aceh")
                and item.get("is_aceh")
                and item.get("city") == document.get("city")
            )
        )
    ]
    related.sort(
        key=lambda item: (
            0 if item.get("category") == document.get("category") else 1,
            item.get("event_start") or "9999-12-31",
        )
    )
    related = [_decorate(item) for item in related[:3]]

    body_paragraphs = [
        block.strip()
        for block in (document.get("body") or "").split("\n")
        if len(block.strip()) >= 40
    ]
    if not body_paragraphs:
        body_paragraphs = [
            block.strip()
            for block in (document.get("body") or "").split(". ")
            if len(block.strip()) >= 40
        ]

    description = (document.get("description") or "").strip()
    if body_paragraphs and description and body_paragraphs[0].startswith(description[:60]):
        lead = ""
    else:
        lead = description

    return render_template(
        "detail.html",
        document=_decorate(document),
        lead=lead,
        paragraphs=body_paragraphs,
        related=related,
        stats=corpus_stats(search_engine.documents),
    )


@app.route("/bandingkan")
def compare():
    search_engine = engine()
    query = (request.args.get("q") or "").strip()
    algorithm = (request.args.get("algo") or "bm25").lower()
    category = (request.args.get("kategori") or "").strip() or None
    aceh_only = request.args.get("aceh") == "1"

    live = None
    overlap = None
    if query:
        responses = search_engine.compare(
            query, top_k=8, category=category, aceh_only=aceh_only
        )
        live = {
            "bm25": [
                {"rank": rank, "hit": hit, "document": _decorate(hit.document)}
                for rank, hit in enumerate(responses["bm25"].hits, start=1)
            ],
            "tfidf": [
                {"rank": rank, "hit": hit, "document": _decorate(hit.document)}
                for rank, hit in enumerate(responses["tfidf"].hits, start=1)
            ],
            "total": {
                "bm25": responses["bm25"].total,
                "tfidf": responses["tfidf"].total,
            },
            "elapsed": {
                "bm25": round(responses["bm25"].elapsed_ms, 1),
                "tfidf": round(responses["tfidf"].elapsed_ms, 1),
            },
        }
        ids_bm25 = {hit.document["doc_id"] for hit in responses["bm25"].hits}
        ids_tfidf = {hit.document["doc_id"] for hit in responses["tfidf"].hits}
        union = ids_bm25 | ids_tfidf
        overlap = {
            "same": len(ids_bm25 & ids_tfidf),
            "union": len(union),
            "percent": round(100 * len(ids_bm25 & ids_tfidf) / len(union), 1)
            if union
            else 0.0,
            "only_bm25": len(ids_bm25 - ids_tfidf),
            "only_tfidf": len(ids_tfidf - ids_bm25),
        }

    evaluation = None
    if Path(EVALUATION_PATH).exists():
        try:
            evaluation = json.loads(
                Path(EVALUATION_PATH).read_text(encoding="utf-8")
            )
        except ValueError:
            evaluation = None

    qrels_count = 0
    if Path(QRELS_PATH).exists():
        try:
            qrels = json.loads(Path(QRELS_PATH).read_text(encoding="utf-8"))
            qrels_count = len(qrels.get("queries") or [])
        except ValueError:
            qrels_count = 0

    return render_template(
        "compare.html",
        query=query,
        algorithm=algorithm,
        category=category,
        aceh_only=aceh_only,
        live=live,
        overlap=overlap,
        evaluation=evaluation,
        qrels_count=qrels_count,
        stats=corpus_stats(search_engine.documents),
        facets=search_engine.facets(),
    )


@app.route("/tentang")
def about():
    search_engine = engine()
    stats = corpus_stats(search_engine.documents)
    meta = search_engine.meta
    return render_template(
        "about.html",
        stats=stats,
        meta=meta,
        stats_docs=search_engine.documents,
    )


@app.route("/api/search")
def api_search():
    search_engine = engine()
    query = (request.args.get("q") or "").strip()
    algorithm = (request.args.get("algo") or "bm25").lower()
    try:
        top_k = min(50, max(1, int(request.args.get("top") or 10)))
    except ValueError:
        top_k = 10
    response = search_engine.search(query, algorithm=algorithm, top_k=top_k)
    return jsonify(response.to_dict())


@app.errorhandler(404)
def not_found(error):
    return (
        render_template(
            "404.html",
            stats=corpus_stats(engine().documents),
        ),
        404,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
