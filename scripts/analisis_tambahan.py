"""Analisis tambahan EventDesk: sensitivitas BM25 dan ablasi penguatan skor.

Menjawab dua pertanyaan yang muncul saat membaca hasil evaluasi:

1. Apakah keunggulan BM25 atas TF-IDF bergantung pada pilihan k1 dan b?
2. Seberapa besar skor evaluasi dipengaruhi penguatan skor (kategori, status,
   Aceh) dan filter tanggal dari parser query, bukan oleh algoritma
   pemeringkatnya sendiri?

Letakkan berkas ini di folder scripts/ lalu jalankan dari akar proyek:

    python scripts/analisis_tambahan.py

Keluaran: results/analisis_tambahan.md
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import QRELS_PATH, RESULTS_DIR  # noqa: E402
from engine import search as search_module  # noqa: E402
from engine.search import SearchEngine  # noqa: E402
from scripts.evaluate import evaluate_query  # noqa: E402

K1_VALUES = (0.5, 1.0, 1.2, 1.5, 2.0, 3.0)
B_VALUES = (0.0, 0.25, 0.5, 0.75, 1.0)
OUT_PATH = RESULTS_DIR / "analisis_tambahan.md"

ENGINE = SearchEngine()
QUERIES = json.loads(QRELS_PATH.read_text(encoding="utf-8"))["queries"]
ORIGINAL_PARSE = search_module.parse_query


def run(k1: float | None = None, b: float | None = None) -> dict[int, dict]:
    """Evaluasi seluruh query dengan parameter BM25 tertentu."""
    if k1 is not None:
        ENGINE.k1 = k1
    if b is not None:
        ENGINE.b = b
    ENGINE._bm25_norm = [
        ENGINE.k1 * (1 - ENGINE.b + ENGINE.b * (doc["length"] / ENGINE.avgdl))
        for doc in ENGINE.documents
    ]
    results = {}
    for item in QUERIES:
        metrics, _ = evaluate_query(ENGINE, item["query"], item["relevant"])
        results[item["qid"]] = metrics
    return results


def mean_of(results: dict, algorithm: str, metric: str) -> float:
    return statistics.mean(r[algorithm][metric] for r in results.values())


def patched_parse(drop_hints: bool, drop_dates: bool):
    def parse(raw, today=None):
        parsed = ORIGINAL_PARSE(raw, today)
        if drop_hints:
            parsed.category_hint = None
            parsed.status_hint = None
            parsed.aceh_hint = False
        if drop_dates:
            parsed.date_from = None
            parsed.date_to = None
        return parsed

    return parse


def main() -> int:
    default_k1, default_b = ENGINE.k1, ENGINE.b
    base = run(default_k1, default_b)
    lines = [
        "# Analisis tambahan EventDesk",
        "",
        f"- Korpus: {len(ENGINE.documents)} dokumen, {len(QUERIES)} query",
        f"- Pengaturan bawaan: k1={default_k1}, b={default_b}",
        f"- MAP bawaan: BM25 {mean_of(base, 'bm25', 'ap'):.3f}, "
        f"TF-IDF {mean_of(base, 'tfidf', 'ap'):.3f}",
        "",
        "## 1. Sensitivitas BM25 (MAP)",
        "",
        "| k1 \\ b | " + " | ".join(f"b={b}" for b in B_VALUES) + " |",
        "|---|" + "---|" * len(B_VALUES),
    ]
    for k1 in K1_VALUES:
        cells = [f"{mean_of(run(k1, b), 'bm25', 'ap'):.3f}" for b in B_VALUES]
        lines.append(f"| {k1} | " + " | ".join(cells) + " |")
    run(default_k1, default_b)  # pulihkan parameter

    lines += [
        "",
        "## 2. Ablasi penguatan skor dan filter tanggal",
        "",
        "| Kondisi | MAP BM25 | MAP TF-IDF | P@5 BM25 | P@5 TF-IDF |",
        "|---|---|---|---|---|",
    ]
    conditions = (
        ("Bawaan", False, False),
        ("Tanpa penguatan kategori/status/Aceh", True, False),
        ("Tanpa penguatan dan tanpa filter tanggal", True, True),
    )
    per_query: dict[str, dict] = {}
    for label, drop_hints, drop_dates in conditions:
        search_module.parse_query = patched_parse(drop_hints, drop_dates)
        result = run(default_k1, default_b)
        per_query[label] = result
        lines.append(
            f"| {label} | {mean_of(result, 'bm25', 'ap'):.3f} "
            f"| {mean_of(result, 'tfidf', 'ap'):.3f} "
            f"| {mean_of(result, 'bm25', 'p@5'):.3f} "
            f"| {mean_of(result, 'tfidf', 'p@5'):.3f} |"
        )
    search_module.parse_query = ORIGINAL_PARSE

    lines += ["", "## 3. AP per query pada tiap kondisi (BM25 / TF-IDF)", ""]
    header = "| Query | " + " | ".join(label for label, _, _ in conditions) + " |"
    lines += [header, "|---|" + "---|" * len(conditions)]
    for item in QUERIES:
        cells = []
        for label, _, _ in conditions:
            r = per_query[label][item["qid"]]
            cells.append(f"{r['bm25']['ap']:.3f} / {r['tfidf']['ap']:.3f}")
        lines.append(f"| {item['query']} | " + " | ".join(cells) + " |")

    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\n[analisis] {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())