"""Crawler event Indonesia.travel (Kemenparekraf).

Halaman event menyimpan schema.org/Event di JSON-LD, sehingga tanggal dan
lokasi bisa diambil tanpa menebak dari teks.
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

SITEMAP_URL = "https://www.indonesia.travel/sitemap.events.xml"
BASE_URL = "https://www.indonesia.travel"

# Halaman event Indonesia.travel juga memuat kegiatan olahraga. Itu bukan
# fokus EventDesk (seni & budaya), jadi disaring berdasarkan judul.
NON_CULTURAL_RE = re.compile(
    r"\b(trail run|fun run|road race|marathon|maraton|half marathon|"
    r"cycling|sepeda gunung|futsal|turnamen|kejuaraan|yoga)\b",
    re.IGNORECASE,
)

CULTURAL_KEYWORDS = (
    "aceh",
    "budaya",
    "seni",
    "festival",
    "tari",
    "musik",
    "teater",
    "pameran",
    "karnaval",
    "ramadan",
    "maulid",
    "film",
    "sastra",
)

BOILERPLATE = (
    "maiA",
    "Powered by Google Gemini",
    "Jelajahi Indonesia bersama",
    "Situs web ini menggunakan cookie",
    "Informasi Umum",
    "Buku & Brosur Elektronik",
    "Peraturan Bali",
    "Panduan Brand",
    "Kesempatan Kemitraan",
    "Berita Terbaru Indonesia",
)

# Di bawah detail event, halaman menampilkan kartu acara lain. Teks itu
# bukan bagian dokumen dan pernah membuat kategori salah (mis. event lari
# terbaca "Musik" karena kartu terkait menyebut musik).
RELATED_MARKERS = (
    "acara mendatang",
    "segera hadir",
    "artikel terkait",
    "berita terkait",
    "berita terbaru",
    "baca juga",
    "rekomendasi",
    "destinasi terkait",
    "wisata terkait",
)

_CARD_CLASS_RE = re.compile(r"(gallery-item|event-card|card-event|related)", re.IGNORECASE)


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
        parent_classes = " ".join(
            " ".join(parent.get("class") or [])
            for parent in element.parents
            if getattr(parent, "get", None)
        )
        if _CARD_CLASS_RE.search(parent_classes):
            continue
        text = normalize_whitespace(element.get_text(" ", strip=True))
        if len(text) < 35:
            continue
        lower = text.lower()
        if any(marker.lower() in lower for marker in BOILERPLATE):
            continue
        if any(marker in lower for marker in RELATED_MARKERS):
            continue
        if text not in chunks:
            chunks.append(text)
    text = "\n".join(chunks)
    if len(text) < 80:
        text = normalize_whitespace(container.get_text(" ", strip=True))
    return text


class IndonesiaTravelAdapter(SourceAdapter):
    name = "Indonesia Travel"
    slug = "indonesia-travel"
    source_type = "government"

    def _event_urls(self) -> list[str]:
        response = self.client.get(SITEMAP_URL, refresh=self.refresh)
        locs = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", response.text)
        urls = []
        seen = set()
        for url in locs:
            if "/id/id/events/event-detail/" not in url:
                continue
            slug = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
            if not slug:
                continue
            if url in seen:
                continue
            seen.add(url)
            urls.append(url)

        def priority(url: str) -> tuple[int, str]:
            lower = url.lower()
            score = 0
            if "aceh" in lower:
                score += 4
            if "2026" in lower or "2027" in lower:
                score += 3
            if any(keyword in lower for keyword in CULTURAL_KEYWORDS):
                score += 2
            return (-score, lower)

        return sorted(urls, key=priority)

    def _parse_page(self, url: str) -> Document | None:
        response = self.client.get(url, refresh=self.refresh)
        soup = BeautifulSoup(response.text, "lxml")
        event = _find_event_jsonld(soup)

        name = ""
        description = ""
        start = end = None
        location: dict[str, Any] | None = None
        published = None
        event_status = ""
        organizer = ""

        if event:
            name = str(event.get("name") or "")
            description = strip_html(str(event.get("description") or ""))
            start = parse_iso_date(str(event.get("startDate") or ""))
            end = parse_iso_date(str(event.get("endDate") or "")) or start
            location = event.get("location") if isinstance(event.get("location"), dict) else None
            event_status = str(event.get("eventStatus") or "")
            org = event.get("organizer")
            if isinstance(org, dict):
                organizer = str(org.get("name") or "")
            published = parse_published_date(str(event.get("datePublished") or ""))

        if not published:
            meta = soup.find("meta", attrs={"property": "article:published_time"})
            if meta:
                published = parse_published_date(str(meta.get("content") or ""))

        if not name:
            heading = soup.find("h1")
            name = heading.get_text(" ", strip=True) if heading else ""
        if not name and soup.title:
            name = soup.title.get_text(" ", strip=True)

        if NON_CULTURAL_RE.search(name):
            return None

        body = _extract_main_text(soup)
        if not description:
            description = truncate(body, 300)

        if not start:
            start, end = extract_date_range(
                f"{name}. {body[:2000]}",
                default_year=published.year if published else date.today().year,
            )
        if start and not end:
            end = start

        if not start or not end:
            return None
        if not intersects_range(start, end, CORPUS_START, CORPUS_END):
            return None

        document = finalize_document(
            source=self.name,
            source_slug=self.slug,
            source_type=self.source_type,
            url=url,
            title=name,
            body=body,
            description=description,
            published_at=published,
            event_start=start,
            event_end=end,
            location_raw=str((location or {}).get("name") or ""),
            structured_location=location,
            source_tags=["Indonesia Travel", "Event Nasional"],
            raw_path=response.path,
            extra={
                "source_kind": "schema_event",
                "event_status": event_status,
                "organizer": organizer,
            },
        )
        return document

    def crawl(self) -> list[Document]:
        urls = self._event_urls()
        # Batasi pemindaian agar tidak mengambil seluruh arsip lama.
        urls = urls[:400]
        documents: list[Document] = []
        max_docs = self.limit or 80

        with ThreadPoolExecutor(max_workers=4) as executor:
            for batch_start in range(0, len(urls), 24):
                batch = urls[batch_start : batch_start + 24]
                futures = {executor.submit(self._parse_page, url): url for url in batch}
                for future in as_completed(futures):
                    try:
                        document = future.result()
                    except Exception as exc:
                        print(
                            f"  [indonesia-travel] lewati {futures[future]}: "
                            f"{type(exc).__name__}: {exc}"
                        )
                        continue
                    if document is not None:
                        documents.append(document)
                print(
                    f"  [indonesia-travel] {min(batch_start + len(batch), len(urls))}/"
                    f"{len(urls)} URL dipindai, {len(documents)} event masuk rentang"
                )
                if len(documents) >= max_docs:
                    break

        documents.sort(key=lambda doc: doc.event_start or "")
        return documents[:max_docs]
