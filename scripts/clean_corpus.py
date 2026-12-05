"""Bersihkan korpus dari berita pemerintahan yang bukan event budaya.

Aturan yang dipakai sama dengan gerbang judul di `crawler/sources/humas.py`:
berita Humas Aceh hanya diterima bila judulnya menyebut kegiatan atau tradisi
budaya. Skrip ini menerapkan aturan tersebut pada korpus yang sudah terlanjur
dibangun, tanpa melakukan crawl ulang.

Jalankan:
    python scripts/clean_corpus.py
"""

from __future__ import annotations

import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DATA_DIR, DOCUMENTS_PATH, RESULTS_DIR  # noqa: E402
from crawler.filters import HUMAS_CULTURAL_TITLE_TERMS  # noqa: E402
from crawler.utils import phrase_in  # noqa: E402

BACKUP_PATH = DATA_DIR / "documents.pre-clean.jsonl"
REPORT_PATH = RESULTS_DIR / "corpus_cleanup.md"


def load_documents() -> list[dict]:
    documents = []
    with DOCUMENTS_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                documents.append(json.loads(line))
    return documents


def main() -> int:
    documents = load_documents()
    kept: list[dict] = []
    dropped: list[dict] = []

    for document in documents:
        if document.get("source") != "Humas Aceh":
            kept.append(document)
            continue
        title = document.get("title") or ""
        if any(phrase_in(title, keyword) for keyword in HUMAS_CULTURAL_TITLE_TERMS):
            kept.append(document)
        else:
            dropped.append(document)

    if not dropped:
        print("[clean] tidak ada dokumen yang perlu dibuang")
        return 0

    if not BACKUP_PATH.exists():
        shutil.copyfile(DOCUMENTS_PATH, BACKUP_PATH)

    with DOCUMENTS_PATH.open("w", encoding="utf-8") as handle:
        for document in kept:
            handle.write(json.dumps(document, ensure_ascii=False) + "\n")

    categories = Counter(document.get("category") for document in kept)
    sources = Counter(document.get("source") for document in kept)
    lines = [
        "# Pembersihan korpus",
        "",
        f"- Sebelum: {len(documents)} dokumen",
        f"- Dibuang: {len(dropped)} dokumen",
        f"- Sesudah: {len(kept)} dokumen",
        f"- Cadangan: `{BACKUP_PATH.name}`",
        "",
        "## Aturan",
        "",
        "Berita Humas Aceh dipertahankan hanya bila judulnya menyebut salah satu "
        "istilah budaya:",
        "",
        ", ".join(f"`{term}`" for term in HUMAS_CULTURAL_TITLE_TERMS),
        "",
        "## Dokumen yang dibuang",
        "",
        "| doc_id | tanggal | kategori | judul |",
        "|---|---|---|---|",
    ]
    for document in sorted(
        dropped, key=lambda item: item.get("event_start") or ""
    ):
        title = (document.get("title") or "").replace("|", "/")
        lines.append(
            f"| `{document.get('doc_id')}` | {document.get('event_start') or '-'} "
            f"| {document.get('category') or '-'} | {title} |"
        )
    lines.extend(
        [
            "",
            "## Komposisi setelah pembersihan",
            "",
            "| Sumber | Dokumen |",
            "|---|---|",
        ]
    )
    for name, count in sources.most_common():
        lines.append(f"| {name} | {count} |")
    lines.append("")
    lines.append("| Kategori | Dokumen |")
    lines.append("|---|---|")
    for name, count in categories.most_common():
        lines.append(f"| {name} | {count} |")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"[clean] {len(documents)} -> {len(kept)} dokumen (buang {len(dropped)})")
    print(f"[clean] {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
