"""Bentuk kandidat penilaian relevansi (pooled relevance).

Untuk setiap query, ambil 10 teratas dari BM25 dan 10 teratas dari TF-IDF,
gabungkan, lalu tulis daftar kandidat agar bisa dinilai manual. Berkas
keluaran dipakai untuk menyusun data/qrels.json.

Jalankan:
    python scripts/pool_qrels.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DATA_DIR, RESULTS_DIR  # noqa: E402
from engine.search import SearchEngine  # noqa: E402

QUERIES_PATH = DATA_DIR / "queries.json"
POOL_JSON = RESULTS_DIR / "qrels_candidates.json"
POOL_MD = RESULTS_DIR / "qrels_candidates.md"


def main() -> int:
    queries = json.loads(QUERIES_PATH.read_text(encoding="utf-8"))["queries"]
    engine = SearchEngine()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    payload = []
    lines = [
        "# Kandidat penilaian relevansi",
        "",
        "Nilai 1 = relevan, 0 = tidak relevan. Kandidat berasal dari 10 teratas",
        "BM25 dan 10 teratas TF-IDF untuk tiap query.",
        "",
    ]

    for item in queries:
        qid = item["qid"]
        query = item["query"]
        bm25 = engine.search(query, algorithm="bm25", top_k=10)
        tfidf = engine.search(query, algorithm="tfidf", top_k=10)

        pool: dict[str, dict] = {}
        for rank, hit in enumerate(bm25.hits, start=1):
            pool.setdefault(
                hit.document["doc_id"],
                {
                    "doc_id": hit.document["doc_id"],
                    "title": hit.document["title"],
                    "category": hit.document.get("category"),
                    "city": hit.document.get("city"),
                    "province": hit.document.get("province"),
                    "event_start": hit.document.get("event_start"),
                    "status": hit.document.get("status"),
                    "source": hit.document.get("source"),
                    "snippet": hit.snippet.replace("<mark>", "").replace("</mark>", ""),
                    "bm25_rank": rank,
                    "tfidf_rank": None,
                },
            )
        for rank, hit in enumerate(tfidf.hits, start=1):
            entry = pool.setdefault(
                hit.document["doc_id"],
                {
                    "doc_id": hit.document["doc_id"],
                    "title": hit.document["title"],
                    "category": hit.document.get("category"),
                    "city": hit.document.get("city"),
                    "province": hit.document.get("province"),
                    "event_start": hit.document.get("event_start"),
                    "status": hit.document.get("status"),
                    "source": hit.document.get("source"),
                    "snippet": hit.snippet.replace("<mark>", "").replace("</mark>", ""),
                    "bm25_rank": None,
                    "tfidf_rank": rank,
                },
            )
            entry["tfidf_rank"] = rank

        candidates = list(pool.values())
        candidates.sort(
            key=lambda entry: (
                entry["bm25_rank"] if entry["bm25_rank"] is not None else 99,
                entry["tfidf_rank"] if entry["tfidf_rank"] is not None else 99,
            )
        )

        payload.append(
            {
                "qid": qid,
                "query": query,
                "candidates": candidates,
            }
        )

        lines.append(f"## Q{qid}. {query}")
        lines.append("")
        lines.append(
            "| # | doc_id | judul | kategori | kota | tanggal | BM25 | TF-IDF |"
        )
        lines.append("|---|---|---|---|---|---|---|---|")
        for index, entry in enumerate(candidates, start=1):
            lines.append(
                "| {i} | `{doc}` | {title} | {category} | {city} | {date} | {b} | {t} |".format(
                    i=index,
                    doc=entry["doc_id"],
                    title=entry["title"].replace("|", "/"),
                    category=entry["category"],
                    city=entry["city"] or entry["province"] or "-",
                    date=entry["event_start"] or "-",
                    b=entry["bm25_rank"] or "-",
                    t=entry["tfidf_rank"] or "-",
                )
            )
        lines.append("")

    POOL_JSON.write_text(
        json.dumps({"queries": payload}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    POOL_MD.write_text("\n".join(lines), encoding="utf-8")

    total = sum(len(item["candidates"]) for item in payload)
    print(f"[qrels] {len(payload)} query, {total} kandidat unik")
    print(f"[qrels] {POOL_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
