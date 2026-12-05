"""Hitung evaluasi EventDesk: TF-IDF cosine vs Okapi BM25.

Untuk setiap query, kedua algoritma dijalankan pada indeks yang sama. Seluruh
peringkat dipakai untuk Average Precision (AP), sedangkan P@5, R@5, F1@5,
P@10, R@10, dan F1@10 dihitung pada potongan 5 dan 10 teratas.

Keluaran:
    results/evaluation.json
    results/evaluation.md

Jalankan:
    python scripts/evaluate.py
"""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import BM25_B, BM25_K1, DOCUMENTS_PATH, EVALUATION_PATH, QRELS_PATH, RESULTS_DIR  # noqa: E402
from engine.search import SearchEngine  # noqa: E402

MD_PATH = RESULTS_DIR / "evaluation.md"
ALGORITHMS = ("bm25", "tfidf")


def precision_at(ranked: list[str], relevant: set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    return sum(1 for doc_id in ranked[:k] if doc_id in relevant) / k


def recall_at(ranked: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return sum(1 for doc_id in ranked[:k] if doc_id in relevant) / len(relevant)


def f1_at(ranked: list[str], relevant: set[str], k: int) -> float:
    precision = precision_at(ranked, relevant, k)
    recall = recall_at(ranked, relevant, k)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def average_precision(ranked: list[str], relevant: set[str]) -> float:
    """AP penuh: jumlah presisi di setiap posisi relevan dibagi |relevan|."""
    if not relevant:
        return 0.0
    hits = 0
    total = 0.0
    for position, doc_id in enumerate(ranked, start=1):
        if doc_id in relevant:
            hits += 1
            total += hits / position
    return total / len(relevant)


def evaluate_query(
    engine: SearchEngine, query: str, relevant_ids: list[str]
) -> tuple[dict[str, dict[str, float]], dict[str, list[str]]]:
    relevant = set(relevant_ids)
    metrics: dict[str, dict[str, float]] = {}
    retrieved: dict[str, list[str]] = {}

    for algorithm in ALGORITHMS:
        response = engine.search(
            query,
            algorithm=algorithm,
            top_k=len(engine.documents),
            include_snippets=False,
        )
        ranked = [hit.document["doc_id"] for hit in response.hits]
        retrieved[algorithm] = ranked
        metrics[algorithm] = {
            "ap": round(average_precision(ranked, relevant), 4),
            "p@5": round(precision_at(ranked, relevant, 5), 4),
            "r@5": round(recall_at(ranked, relevant, 5), 4),
            "f1@5": round(f1_at(ranked, relevant, 5), 4),
            "p@10": round(precision_at(ranked, relevant, 10), 4),
            "r@10": round(recall_at(ranked, relevant, 10), 4),
            "f1@10": round(f1_at(ranked, relevant, 10), 4),
            "retrieved_total": float(len(ranked)),
            "relevant_retrieved": float(sum(1 for doc_id in ranked if doc_id in relevant)),
        }
    return metrics, retrieved


def main() -> int:
    qrels = json.loads(QRELS_PATH.read_text(encoding="utf-8"))
    queries = qrels["queries"]
    engine = SearchEngine()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    for item in queries:
        metrics, retrieved = evaluate_query(
            engine, item["query"], item["relevant"]
        )
        rows.append(
            {
                "qid": item["qid"],
                "query": item["query"],
                "criteria": item.get("criteria"),
                "relevant_total": len(item["relevant"]),
                "bm25": metrics["bm25"],
                "tfidf": metrics["tfidf"],
                "top10": {
                    algorithm: retrieved[algorithm][:10] for algorithm in ALGORITHMS
                },
            }
        )

    summary: dict[str, dict[str, float]] = {}
    for algorithm in ALGORITHMS:
        summary[algorithm] = {
            metric: round(
                statistics.mean(row[algorithm][metric] for row in rows), 4
            )
            for metric in ("ap", "p@5", "r@5", "f1@5", "p@10", "r@10", "f1@10")
        }
        summary[algorithm]["map"] = summary[algorithm]["ap"]

    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "corpus_size": len(engine.documents),
        "qrels_queries": len(queries),
        "algorithms": {
            "bm25": {"name": "Okapi BM25", "k1": BM25_K1, "b": BM25_B},
            "tfidf": {"name": "TF-IDF Cosine", "weighting": "tf * idf, cosine"},
        },
        "summary": summary,
        "queries": rows,
    }
    EVALUATION_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# Hasil evaluasi EventDesk",
        "",
        f"- Waktu: {payload['generated_at']}",
        f"- Korpus: {payload['corpus_size']} dokumen",
        f"- Query: {payload['qrels_queries']}",
        "- AP dihitung pada seluruh peringkat; P/R/F1 pada k=5 dan k=10.",
        "",
        "| Query | Rel. | AP B | AP T | P@5 B | P@5 T | R@5 B | R@5 T | F1@5 B | F1@5 T |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        b = row["bm25"]
        t = row["tfidf"]
        lines.append(
            "| {q} | {rel} | {ab:.3f} | {at:.3f} | {pb:.3f} | {pt:.3f} | "
            "{rb:.3f} | {rt:.3f} | {fb:.3f} | {ft:.3f} |".format(
                q=row["query"],
                rel=row["relevant_total"],
                ab=b["ap"],
                at=t["ap"],
                pb=b["p@5"],
                pt=t["p@5"],
                rb=b["r@5"],
                rt=t["r@5"],
                fb=b["f1@5"],
                ft=t["f1@5"],
            )
        )
    lines.append(
        "| **MAP** | | **{b:.3f}** | **{t:.3f}** | **{pb:.3f}** | **{pt:.3f}** | "
        "**{rb:.3f}** | **{rt:.3f}** | **{fb:.3f}** | **{ft:.3f}** |".format(
            b=summary["bm25"]["map"],
            t=summary["tfidf"]["map"],
            pb=summary["bm25"]["p@5"],
            pt=summary["tfidf"]["p@5"],
            rb=summary["bm25"]["r@5"],
            rt=summary["tfidf"]["r@5"],
            fb=summary["bm25"]["f1@5"],
            ft=summary["tfidf"]["f1@5"],
        )
    )
    lines.append("")
    lines.append("Dokumen relevan tiap query tercatat di `data/qrels.json`.")
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"[eval] {len(rows)} query · {len(engine.documents)} dokumen")
    for algorithm in ALGORITHMS:
        values = summary[algorithm]
        print(
            f"  {algorithm:6s} MAP={values['map']:.3f} "
            f"P@5={values['p@5']:.3f} R@5={values['r@5']:.3f} "
            f"F1@5={values['f1@5']:.3f} P@10={values['p@10']:.3f} "
            f"R@10={values['r@10']:.3f}"
        )
    print(f"[eval] {EVALUATION_PATH}")
    print(f"[eval] {MD_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
