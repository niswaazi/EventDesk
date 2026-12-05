"""Crawler Infokonser.

Sumber ini dipakai untuk memenuhi volume event seni hiburan nasional.
Pengambilan dimulai dari halaman kalender bulanan, lalu masuk ke halaman
detail event yang menyimpan schema.org/Event.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from config import CORPUS_END, CORPUS_START
from crawler.models import Document
from crawler.sources.base import SourceAdapter, finalize_document
from crawler.utils import (
    extract_date_range,
    intersects_range,
    normalize_whitespace,
    parse_iso_date,
    parse_published_date,
    strip_html,
    truncate,
)

BASE_URL = "https://infokonser.id"
CALENDAR_MONTHS = [
    "2026/12",
    "2027/01",
    "2027/02",
    "2027/03",
    "2026/10",
    "2026/11",
]

CULTURAL_KEYWORDS = (
    "festival",
    "budaya",
    "seni",
    "tari",
    "teater",
    "drama",
    "musikal",
    "pameran",
    "workshop",
    "sastra",
    "film",
    "karnaval",
    "aceh",
)

BOILERPLATE = (
    "Lewati ke konten",
    "Segera berlangsung",
    "Belum ketemu",
    "Hasil belum berhasil dimuat",
    "Coba lagi",
    "Tandai harinya",
    "Daftar belum berhasil diperbarui",
    "Semua acara mendatang",
)


def _iter_jsonld(soup: BeautifulSoup):
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("@graph"), list):
                yield from (x for x in item["@graph"] if isinstance(x, dict))
            else:
                yield item


def _find_event_jsonld(soup: BeautifulSoup) -> dict[str, Any] | None:
    for item in _iter_jsonld(soup):
        kind = item.get("@type")
        if isinstance(kind, list):
            kind = " ".join(str(k) for k in kind)
        if "Event" in str(kind):
            return item
    return None


def _extract_main_text(soup: BeautifulSoup) -> str:
    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]
    ):
        tag.decompose()

    container = soup.find("main") or soup.find("article")
    if container is None:
        container = soup.body or soup

    chunks: list[str] = []
    for element in container.find_all(["p", "li", "h2", "h3"]):
        text = normalize_whitespace(element.get_text(" ", strip=True))
        if len(text) < 30:
            continue
        if any(marker.lower() in text.lower() for marker in BOILERPLATE):
            continue
        if text not in chunks:
            chunks.append(text)
    text = "\n".join(chunks)
    if len(text) < 80:
        text = normalize_whitespace(container.get_text(" ", strip=True))
    return text


class InfokonserAdapter(SourceAdapter):
    name = "Infokonser"
    slug = "infokonser"
    source_type = "event_platform"

    def _calendar_urls(self) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for month in CALENDAR_MONTHS:
            calendar_url = f"{BASE_URL}/kalender/{month}"
            try:
                response = self.client.get(calendar_url, refresh=self.refresh)
            except Exception as exc:
                print(f"  [infokonser] kalender {month} gagal: {type(exc).__name__}: {exc}")
                continue
            soup = BeautifulSoup(response.text, "lxml")
            for anchor in soup.find_all("a", href=True):
                href = str(anchor["href"])
                if not href.startswith("/konser/"):
                    continue
                if any(part in href for part in ("/kota/", "/artis/", "/penulis/")):
                    continue
                url = BASE_URL + href
                if url in seen:
                    continue
                seen.add(url)
                urls.append(url)
            print(f"  [infokonser] kalender {month}: {len(urls)} URL terkumpul")
        return urls

    def _parse_page(self, url: str) -> Document | None:
        response = self.client.get(url, refresh=self.refresh)
        soup = BeautifulSoup(response.text, "lxml")
        event = _find_event_jsonld(soup)
        if not event:
            return None

        title = str(event.get("name") or "").strip()
        description = strip_html(str(event.get("description") or ""))
        start = parse_iso_date(str(event.get("startDate") or ""))
        end = parse_iso_date(str(event.get("endDate") or "")) or start
        location = event.get("location") if isinstance(event.get("location"), dict) else None
        event_status = str(event.get("eventStatus") or "")
        published = parse_published_date(str(event.get("datePublished") or ""))

        body = _extract_main_text(soup)
        if not title:
            heading = soup.find("h1")
            title = heading.get_text(" ", strip=True) if heading else ""
        if not title:
            return None

        if not start:
            start, end = extract_date_range(
                f"{title}. {body[:1800]}",
                default_year=published.year if published else date.today().year,
            )
        if not start or not end:
            return None
        if not intersects_range(start, end, CORPUS_START, CORPUS_END):
            return None

        if not description:
            description = truncate(body, 300)

        source_tags = ["Infokonser", "Musik"]
        lower = f"{title} {description} {body[:800]}".lower()
        if "festival" in lower:
            source_tags.append("Festival")
        if "teater" in lower or "drama" in lower or "musikal" in lower:
            source_tags.append("Teater")
        if "seni" in lower or "budaya" in lower:
            source_tags.append("Seni Budaya")

        document = finalize_document(
            source=self.name,
            source_slug=self.slug,
            source_type=self.source_type,
            url=url,
            title=title,
            body=body,
            description=description,
            published_at=published,
            event_start=start,
            event_end=end,
            location_raw=str((location or {}).get("name") or ""),
            structured_location=location,
            source_tags=source_tags,
            raw_path=response.path,
            extra={
                "source_kind": "schema_music_event",
                "event_status": event_status,
            },
        )
        return document

    def crawl(self) -> list[Document]:
        urls = self._calendar_urls()

        def priority(url: str) -> tuple[int, str]:
            lower = url.lower()
            score = sum(1 for keyword in CULTURAL_KEYWORDS if keyword in lower)
            if "aceh" in lower:
                score += 5
            return (-score, lower)

        urls = sorted(urls, key=priority)
        max_docs = self.limit or 220
        documents: list[Document] = []

        with ThreadPoolExecutor(max_workers=4) as executor:
            for batch_start in range(0, len(urls), 24):
                if len(documents) >= max_docs:
                    break
                batch = urls[batch_start : batch_start + 24]
                futures = {executor.submit(self._parse_page, url): url for url in batch}
                for future in as_completed(futures):
                    try:
                        document = future.result()
                    except Exception as exc:
                        print(
                            f"  [infokonser] lewati {futures[future]}: "
                            f"{type(exc).__name__}: {exc}"
                        )
                        continue
                    if document is not None:
                        documents.append(document)
                print(
                    f"  [infokonser] {min(batch_start + len(batch), len(urls))}/"
                    f"{len(urls)} URL dipindai, {len(documents)} event masuk rentang"
                )

        documents.sort(key=lambda doc: doc.event_start or "")
        return documents[:max_docs]
