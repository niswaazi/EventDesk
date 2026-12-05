"""Pencarian EventDesk dari terminal.

Contoh:
    python scripts/search.py "festival musik di aceh"
    python scripts/search.py "agenda tari desember 2026" --algo tfidf --top 5
    python scripts/search.py "pameran seni" --aceh
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.search import SearchEngine  # noqa: E402


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "")


def main() -> int:
    parser = argparse.ArgumentParser(description="Cari event di korpus EventDesk")
    parser.add_argument("query", help="Query pencarian")
    parser.add_argument("--algo", choices=["bm25", "tfidf"], default="bm25")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--category", default=None)
    parser.add_argument("--province", default=None)
    parser.add_argument("--city", default=None)
    parser.add_argument("--status", choices=["upcoming", "ongoing", "past"], default=None)
    parser.add_argument("--source", default=None)
    parser.add_argument("--aceh", action="store_true", help="Hanya dokumen Aceh")
    parser.add_argument("--date-from", default=None, help="YYYY-MM-DD")
    parser.add_argument("--date-to", default=None, help="YYYY-MM-DD")
    args = parser.parse_args()

    engine = SearchEngine()
    response = engine.search(
        args.query,
        algorithm=args.algo,
        top_k=args.top,
        category=args.category,
        province=args.province,
        city=args.city,
        status=args.status,
        source=args.source,
        aceh_only=args.aceh,
        date_from=parse_date(args.date_from),
        date_to=parse_date(args.date_to),
    )

    print(
        f"Query: {args.query!r} | algoritma: {response.algorithm} | "
        f"hasil: {response.total} | waktu: {response.elapsed_ms:.1f} ms"
    )
    print(
        "Istilah teranalisis:", ", ".join(response.parsed.terms) or "(kosong)"
    )
    if response.parsed.date_from or response.parsed.date_to:
        print(
            "Filter tanggal:",
            response.parsed.date_from,
            "s.d.",
            response.parsed.date_to,
        )

    for rank, hit in enumerate(response.hits, start=1):
        document = hit.document
        print(f"\n{rank}. [{hit.score:.4f}] {document['title']}")
        print(
            f"   {document.get('event_start') or '?'} s.d. "
            f"{document.get('event_end') or '?'} | "
            f"{document.get('city') or document.get('province') or '?'} | "
            f"{document.get('category')} | {document.get('source')}"
        )
        print("   " + strip_html(hit.snippet))
        print(f"   {document.get('url')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
