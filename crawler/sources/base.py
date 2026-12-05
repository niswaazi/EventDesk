"""Kelas dasar dan helper pembentuk dokumen."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Iterable

from crawler.http import HttpClient
from crawler.models import Document
from crawler.utils import (
    classify_category,
    date_to_iso,
    extract_date_range,
    extract_location,
    extract_tags,
    is_aceh_location,
    make_doc_id,
    normalize_whitespace,
    status_for,
    strip_html,
    truncate,
)


def finalize_document(
    *,
    source: str,
    source_slug: str,
    source_type: str,
    url: str,
    title: str,
    body: str = "",
    description: str = "",
    published_at: date | None = None,
    event_start: date | None = None,
    event_end: date | None = None,
    location_raw: str = "",
    structured_location: dict[str, Any] | None = None,
    source_tags: Iterable[str] = (),
    raw_path: str = "",
    fallback_event_date: bool = False,
    extra: dict[str, Any] | None = None,
) -> Document:
    title = normalize_whitespace(title)
    # Sumber kadang memberi HTML mentah (mis. API Disbudpar). Bersihkan di
    # satu titik agar semua dokumen menyimpan teks, bukan markup.
    if "<" in body and ">" in body:
        body = strip_html(body)
    body = normalize_whitespace(body)
    description = normalize_whitespace(description)

    # Tanggal event dari data terstruktur lebih dipercaya. Kalau tidak ada,
    # ambil dari judul dan awal badan artikel.
    if not event_start and not event_end:
        default_year = published_at.year if published_at else date.today().year
        event_start, event_end = extract_date_range(
            f"{title}. {body[:1600]}", default_year=default_year
        )

    if fallback_event_date and not event_start and not event_end and published_at:
        event_start = published_at
        event_end = published_at

    city, province, country, detected_raw = extract_location(
        title,
        body[:1600],
        location_raw,
        structured=structured_location,
    )
    location_display = location_raw or detected_raw

    category = classify_category(title, body[:2000], source_tags)
    tags = extract_tags(title, body[:2000], source_tags, category=category)
    aceh = is_aceh_location(city, province, f"{title} {body[:800]}")

    if not description:
        description = truncate(body, 260)
    else:
        description = truncate(description, 320)

    return Document(
        doc_id=make_doc_id(source_slug, url),
        url=url,
        source=source,
        source_type=source_type,
        title=title,
        description=description,
        body=body,
        published_at=date_to_iso(published_at),
        event_start=date_to_iso(event_start),
        event_end=date_to_iso(event_end),
        location_raw=location_display,
        city=city,
        province=province,
        country=country,
        category=category,
        tags=tags,
        is_aceh=aceh,
        status=status_for(event_start, event_end),
        crawled_at=datetime.now(timezone.utc).isoformat(),
        raw_path=raw_path,
        extra=extra or {},
    )


class SourceAdapter:
    name = "Sumber"
    slug = "sumber"
    source_type = "web"

    def __init__(
        self,
        client: HttpClient,
        limit: int | None = None,
        refresh: bool = False,
    ) -> None:
        self.client = client
        self.limit = limit
        self.refresh = refresh

    def crawl(self) -> list[Document]:
        raise NotImplementedError

    def fetch_text(self, url: str) -> str:
        response = self.client.get(url, refresh=self.refresh)
        return response.text

    def fetch_json(self, url: str):
        response = self.client.get(url, refresh=self.refresh)
        return response.json()

    def fetch_html(self, url: str) -> tuple[str, str]:
        response = self.client.get(url, refresh=self.refresh)
        return response.text, response.path

    def parse_html_body(self, raw_html: str) -> str:
        return strip_html(raw_html)
