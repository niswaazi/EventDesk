"""Crawler Disbudpar Aceh.

Situs ini menyediakan API JSON internal:
- daftar: https://disbudpar.acehprov.go.id/json/berita.json
- detail: https://disbudpar.acehprov.go.id/json/<slug>.json

Dokumen yang diambil adalah berita/artikel yang relevan dengan event,
budaya, seni, atau agenda pariwisata Aceh.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from crawler.models import Document
from crawler.sources.base import SourceAdapter, finalize_document
from crawler.utils import parse_published_date, phrase_in

LIST_URL = "https://disbudpar.acehprov.go.id/json/berita.json"
BASE_URL = "https://disbudpar.acehprov.go.id"

EVENT_KEYWORDS = (
    "festival",
    "karnaval",
    "karnival",
    "pagelaran",
    "pertunjukan",
    "konser",
    "pameran",
    "lomba",
    "workshop",
    "lokakarya",
    "seminar",
    "diskusi",
    "acara",
    "agenda",
    "event",
    "pesta",
    "peringatan",
    "hut",
    "ramadan",
    "ramadhan",
    "maulid",
    "pawai",
    "bazar",
    "kompetisi",
    "pentas",
    "teater",
    "tari",
    "musik",
    "film",
    "sastra",
    "budaya",
)

STRONG_EVENT_KEYWORDS = (
    "festival",
    "karnaval",
    "karnival",
    "pagelaran",
    "pertunjukan",
    "konser",
    "pameran",
    "lomba",
    "workshop",
    "lokakarya",
    "acara",
    "agenda",
    "event",
    "pesta",
    "ramadan",
    "ramadhan",
    "maulid",
    "pawai",
    "bazar",
    "kompetisi",
    "pentas",
    "teater",
    "tari",
    "musik",
    "film",
    "sastra",
)

NON_EVENT_MARKERS = (
    "ppid",
    "sibudpar",
    "regulasi",
    "rapat",
    "bimtek",
    "sosialisasi",
    "kunjungan",
    "audiensi",
    "penghargaan",
    "apresiasi",
    "strategi",
    "kerja sama",
    "anggaran",
    "laporan",
    "evaluasi",
    "monitoring",
    "pembinaan",
    "koordinasi",
    "rekrutmen",
    "lelang",
    "tender",
)


def _text(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(key) or "")
        for key in ("judul", "deskripsi", "custom_deskripsi")
    )


def _is_candidate(item: dict[str, Any]) -> bool:
    text = _text(item)
    if not any(phrase_in(text, keyword) for keyword in EVENT_KEYWORDS):
        return False
    if any(phrase_in(text, marker) for marker in NON_EVENT_MARKERS):
        title = str(item.get("judul") or "")
        return any(phrase_in(title, keyword) for keyword in STRONG_EVENT_KEYWORDS)
    return True


class DisbudparAdapter(SourceAdapter):
    name = "Disbudpar Aceh"
    slug = "disbudpar"
    source_type = "government"

    def crawl(self) -> list[Document]:
        list_response = self.client.get(LIST_URL, refresh=self.refresh)
        payload = json.loads(list_response.text)
        items = payload.get("data", [])
        candidates = [item for item in items if _is_candidate(item)]

        # Yang lebih baru didahulukan; pipeline tetap menyaring rentang tanggal.
        # Urutkan dari tanggal hasil parse, bukan string pubDate yang dimulai
        # nama hari ("Tue, 01 Dec 2026 ...").
        candidates.sort(
            key=lambda item: parse_published_date(
                str(item.get("pubDate") or item.get("tanggal") or "")
            )
            or date.min,
            reverse=True,
        )
        if self.limit:
            candidates = candidates[: self.limit]

        documents: list[Document] = []
        for index, item in enumerate(candidates, start=1):
            slug = str(item.get("slug") or "").strip()
            if not slug:
                continue
            detail_url = BASE_URL + "/json" + slug + ".json"
            try:
                detail_response = self.client.get(detail_url, refresh=self.refresh)
                detail = json.loads(detail_response.text)
            except Exception as exc:  # satu detail gagal tidak menghentikan sumber
                print(f"  [disbudpar] lewati {slug}: {type(exc).__name__}: {exc}")
                continue

            title = str(detail.get("judul") or item.get("judul") or "").strip()
            body = str(detail.get("konten") or "")
            published = parse_published_date(
                str(item.get("pubDate") or item.get("tanggal") or "")
            )
            source_tags = [
                str(tag.get("nama") or "")
                for tag in (item.get("tags") or [])
                if isinstance(tag, dict)
            ]
            category = str((item.get("kategori") or {}).get("nama") or "")
            if category:
                source_tags.append(category)

            description = str(
                item.get("custom_deskripsi") or item.get("deskripsi") or ""
            )
            document = finalize_document(
                source=self.name,
                source_slug=self.slug,
                source_type=self.source_type,
                url=BASE_URL + slug,
                title=title,
                body=body,
                description=description,
                published_at=published,
                location_raw="Aceh",
                source_tags=source_tags,
                raw_path=detail_response.path,
                fallback_event_date=True,
                extra={
                    "source_kind": "government_json",
                    "author": item.get("author"),
                    "list_date": item.get("tanggal"),
                },
            )
            documents.append(document)
            if index % 10 == 0:
                print(f"  [disbudpar] {index}/{len(candidates)} diproses")

        return documents
