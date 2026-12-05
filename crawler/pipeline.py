"""Orkestrasi crawling: jalankan adapter, saring, deduplikasi, simpan."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterable

from config import (
    CRAWL_REPORT_PATH,
    DOCUMENTS_PATH,
    TARGET_DOCS,
)
from crawler.filters import document_in_corpus, to_date
from crawler.http import HttpClient
from crawler.models import Document
from crawler.sources.ajnn import AJNNAdapter
from crawler.sources.disbudpar import DisbudparAdapter
from crawler.sources.eventbanget import EventbangetAdapter
from crawler.sources.humas import HumasAdapter
from crawler.sources.iccn import ICCNAdapter
from crawler.sources.indonesia_travel import IndonesiaTravelAdapter
from crawler.sources.infokonser import InfokonserAdapter
from crawler.sources.rri import RRIAdapter
from crawler.sources.tribun import TribunAdapter
from crawler.utils import (
    canonical_url,
    normalize_whitespace,
    sha1_text,
)

SOURCE_REGISTRY = {
    "disbudpar": DisbudparAdapter,
    "humas": HumasAdapter,
    "indonesia-travel": IndonesiaTravelAdapter,
    "eventbanget": EventbangetAdapter,
    "infokonser": InfokonserAdapter,
    "iccn": ICCNAdapter,
    "ajnn": AJNNAdapter,
    "tribun": TribunAdapter,
    "rri": RRIAdapter,
}

DEFAULT_LIMITS = {
    "disbudpar": 70,
    "humas": 50,
    "indonesia-travel": 60,
    "eventbanget": 40,
    "infokonser": 220,
    "iccn": 60,
    "ajnn": 35,
    "tribun": 30,
    "rri": 25,
}


def _dedupe_key(document: Document) -> str:
    title = normalize_whitespace(document.title).lower()
    return sha1_text(f"{title}|{document.event_start or ''}")


def _body_fingerprint(document: Document) -> str:
    return sha1_text(normalize_whitespace(document.body[:500]).lower())


def deduplicate(documents: Iterable[Document]) -> list[Document]:
    """Deduplikasi URL, judul+tanggal, dan isi yang hampir sama."""
    by_url: dict[str, Document] = {}
    by_title: dict[str, Document] = {}
    by_body: dict[str, Document] = {}

    for document in documents:
        url_key = canonical_url(document.url)
        title_key = _dedupe_key(document)
        body_key = _body_fingerprint(document)

        existing = by_url.get(url_key) or by_title.get(title_key) or by_body.get(body_key)
        if existing is not None:
            if len(document.body) > len(existing.body) * 1.15:
                by_url[url_key] = document
                by_title[title_key] = document
                by_body[body_key] = document
            continue

        by_url[url_key] = document
        by_title[title_key] = document
        by_body[body_key] = document

    # Nilai unik dari by_url sudah mewakili hasil akhir.
    return list(by_url.values())


def load_documents(path: Path = DOCUMENTS_PATH) -> list[Document]:
    if not path.exists():
        return []
    documents: list[Document] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                documents.append(Document.from_dict(json.loads(line)))
            except (ValueError, TypeError):
                continue
    return documents


def save_documents(documents: list[Document], path: Path = DOCUMENTS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for document in documents:
            handle.write(json.dumps(document.to_dict(), ensure_ascii=False) + "\n")


def build_report(documents: list[Document], started_at: str) -> dict:
    by_source = Counter(document.source for document in documents)
    by_category = Counter(document.category for document in documents)
    by_status = Counter(document.status for document in documents)
    by_city = Counter(document.city or "(tidak terdeteksi)" for document in documents)
    aceh = sum(1 for document in documents if document.is_aceh)
    starts = sorted(d for d in (to_date(doc.event_start) for doc in documents) if d)
    ends = sorted(d for d in (to_date(doc.event_end) for doc in documents) if d)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "started_at": started_at,
        "target": TARGET_DOCS,
        "total": len(documents),
        "aceh_documents": aceh,
        "non_aceh_documents": len(documents) - aceh,
        "by_source": dict(by_source.most_common()),
        "by_category": dict(by_category.most_common()),
        "by_status": dict(by_status.most_common()),
        "top_cities": dict(by_city.most_common(15)),
        "event_start_min": starts[0].isoformat() if starts else None,
        "event_start_max": starts[-1].isoformat() if starts else None,
        "event_end_max": ends[-1].isoformat() if ends else None,
    }


def run_crawl(
    sources: Iterable[str] | None = None,
    *,
    target: int = TARGET_DOCS,
    refresh: bool = False,
    append: bool = False,
    limits: dict[str, int] | None = None,
) -> list[Document]:
    selected = list(sources) if sources else list(SOURCE_REGISTRY)
    unknown = [source for source in selected if source not in SOURCE_REGISTRY]
    if unknown:
        raise ValueError(f"Sumber tidak dikenal: {', '.join(unknown)}")

    limits = {**DEFAULT_LIMITS, **(limits or {})}
    client = HttpClient()
    started_at = datetime.now(timezone.utc).isoformat()
    collected: list[Document] = []

    if append:
        collected.extend(load_documents())
        print(f"[pipeline] memuat {len(collected)} dokumen lama")

    for source in selected:
        adapter_class = SOURCE_REGISTRY[source]
        limit = limits.get(source)
        print(f"\n[pipeline] crawling {source} (limit {limit})")
        try:
            adapter = adapter_class(client, limit=limit, refresh=refresh)
            documents = adapter.crawl()
        except Exception as exc:
            print(f"[pipeline] GAGAL {source}: {type(exc).__name__}: {exc}")
            continue
        before = len(documents)
        documents = [doc for doc in documents if document_in_corpus(doc)]
        collected.extend(documents)
        print(
            f"[pipeline] {source}: {before} dokumen diambil, "
            f"{len(documents)} masuk rentang korpus"
        )

    collected = deduplicate(collected)
    collected.sort(
        key=lambda doc: (
            doc.event_start or "9999-12-31",
            not doc.is_aceh,
            doc.source,
            doc.title.lower(),
        )
    )

    save_documents(collected)
    report = build_report(collected, started_at)
    CRAWL_REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n[pipeline] selesai")
    print(f"[pipeline] total dokumen unik: {len(collected)}")
    print(f"[pipeline] dokumen Aceh: {report['aceh_documents']}")
    print(f"[pipeline] laporan: {CRAWL_REPORT_PATH}")
    print(f"[pipeline] korpus: {DOCUMENTS_PATH}")
    return collected
