"""Bangun indeks terbalik dari korpus EventDesk.

Contoh:
    python scripts/build_index.py
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DOCUMENTS_PATH, INDEX_PATH  # noqa: E402
from engine.index import build_index  # noqa: E402


def load_corpus(path: Path) -> list[dict]:
    documents: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                documents.append(json.loads(line))
            except ValueError:
                continue
    return documents


def main() -> int:
    parser = argparse.ArgumentParser(description="Bangun indeks EventDesk")
    parser.add_argument("--corpus", default=str(DOCUMENTS_PATH))
    parser.add_argument("--index", default=str(INDEX_PATH))
    args = parser.parse_args()

    corpus_path = Path(args.corpus)
    if not corpus_path.exists():
        print(f"Korpus tidak ditemukan: {corpus_path}")
        return 1

    documents = load_corpus(corpus_path)
    print(f"[index] memuat {len(documents)} dokumen dari {corpus_path}")

    started = time.perf_counter()
    payload = build_index(documents, index_path=Path(args.index))
    elapsed = time.perf_counter() - started

    meta = payload["meta"]
    print("\n[index] selesai")
    print(f"  dokumen     : {meta['n_docs']}")
    print(f"  kosakata    : {meta['vocabulary']}")
    print(f"  avgdl       : {meta['avgdl']:.2f}")
    print(f"  waktu       : {elapsed:.1f} detik")
    print(f"  file indeks : {args.index}")

    # Tampilkan istilah paling sering untuk pemeriksaan cepat.
    top_terms = sorted(
        payload["df"].items(), key=lambda pair: pair[1], reverse=True
    )[:15]
    print("  istilah tersering:", ", ".join(f"{term}({df})" for term, df in top_terms))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
