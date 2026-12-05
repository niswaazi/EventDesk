"""Buang event Eventbanget yang jelas bukan agenda budaya/seni.

Daftar istilah ada di `crawler/filters.py` dan dipakai juga oleh adapter
Eventbanget, sehingga crawl berikutnya otomatis melewati judul yang sama.

Jalankan:
    python scripts/clean_offtopic.py
"""

from __future__ import annotations

import json
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import DATA_DIR, DOCUMENTS_PATH, RESULTS_DIR  # noqa: E402
from crawler.filters import EVENTBANGET_OFF_TOPIC_TERMS  # noqa: E402

BACKUP_PATH = DATA_DIR / "documents.pre-offtopic.jsonl"
REPORT_PATH = RESULTS_DIR / "offtopic_cleanup.md"


def load_documents() -> list[dict]:
    documents = []
    with DOCUMENTS_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                documents.append(json.loads(line))
    return documents


def is_off_topic(document: dict) -> bool:
    if document.get("source") != "Eventbanget":
        return False
    title = (document.get("title") or "").lower()
    return any(term in title for term in EVENTBANGET_OFF_TOPIC_TERMS)


def main() -> int:
    documents = load_documents()
    kept = [document for document in documents if not is_off_topic(document)]
    dropped = [document for document in documents if is_off_topic(document)]

    if not dropped:
        print("[offtopic] tidak ada dokumen yang perlu dibuang")
        return 0

    if not BACKUP_PATH.exists():
        shutil.copyfile(DOCUMENTS_PATH, BACKUP_PATH)

    with DOCUMENTS_PATH.open("w", encoding="utf-8") as handle:
        for document in kept:
            handle.write(json.dumps(document, ensure_ascii=False) + "\n")

    sources = Counter(document.get("source") for document in kept)
    categories = Counter(document.get("category") for document in kept)
    lines = [
        "# Pembersihan event non-budaya",
        "",
        f"- Sebelum: {len(documents)} dokumen",
        f"- Dibuang: {len(dropped)} dokumen",
        f"- Sesudah: {len(kept)} dokumen",
        f"- Cadangan: `{BACKUP_PATH.name}`",
        "",
        "## Aturan",
        "",
        "Hanya dokumen Eventbanget yang judulnya memuat salah satu istilah "
        "berikut yang dibuang:",
        "",
        ", ".join(f"`{term}`" for term in EVENTBANGET_OFF_TOPIC_TERMS),
        "",
        "Istilah yang sama dipakai `crawler/sources/eventbanget.py`, sehingga "
        "crawl berikutnya tidak mengambil ulang event tersebut.",
        "",
        "## Dokumen yang dibuang",
        "",
        "| doc_id | tanggal | kategori | judul |",
        "|---|---|---|---|",
    ]
    for document in sorted(dropped, key=lambda item: item.get("event_start") or ""):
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
    print(f"[offtopic] {len(documents)} -> {len(kept)} dokumen (buang {len(dropped)})")
    print(f"[offtopic] {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
