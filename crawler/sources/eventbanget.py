"""Crawler Eventbanget.

Situs ini memakai Next.js, tetapi halaman detail tetap menyajikan teks event
yang bisa dibaca. Pengambilan dilakukan lewat sitemap agar tidak menebak URL.
"""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

from bs4 import BeautifulSoup

from config import CORPUS_END, CORPUS_START
from crawler.filters import EVENTBANGET_OFF_TOPIC_TERMS
from crawler.models import Document
from crawler.sources.base import SourceAdapter, finalize_document
from crawler.utils import (
    extract_date_range,
    extract_location,
    intersects_range,
    normalize_whitespace,
    truncate,
)

SITEMAP_URL = "https://eventbanget.com/sitemap.xml"
BASE_URL = "https://eventbanget.com"


def _visible_text(soup: BeautifulSoup) -> str:
    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]
    ):
        tag.decompose()
    return normalize_whitespace(soup.get_text(" ", strip=True))


def _section(text: str, start: str, ends: tuple[str, ...]) -> str:
    lower = text.lower()
    start_index = lower.find(start.lower())
    if start_index < 0:
        return ""
    content = text[start_index + len(start) :]
    lower_content = content.lower()
    cut = len(content)
    for end in ends:
        index = lower_content.find(end.lower())
        if index >= 0:
            cut = min(cut, index)
    return content[:cut].strip(" ·|")


class EventbangetAdapter(SourceAdapter):
    name = "Eventbanget"
    slug = "eventbanget"
    source_type = "event_platform"

    def _event_urls(self) -> list[str]:
        response = self.client.get(SITEMAP_URL, refresh=self.refresh)
        locs = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", response.text)
        urls = []
        seen = set()
        for url in locs:
            if "/events/" not in url:
                continue
            if url in seen:
                continue
            seen.add(url)
            urls.append(url)
        return urls

    def _parse_page(self, url: str) -> Document | None:
        response = self.client.get(url, refresh=self.refresh)
        soup = BeautifulSoup(response.text, "lxml")
        visible = _visible_text(soup)

        title = ""
        heading = soup.find("h1")
        if heading:
            title = normalize_whitespace(heading.get_text(" ", strip=True))
        if not title and soup.title:
            title = soup.title.get_text(" ", strip=True).replace("| Eventbanget", "").strip()
        if not title:
            return None
        lowered_title = title.lower()
        if any(term in lowered_title for term in EVENTBANGET_OFF_TOPIC_TERMS):
            return None
        # Teks utama sebelum bagian tag/related event.
        main_text = re.split(r"\bTag\b", visible, maxsplit=1, flags=re.IGNORECASE)[0]
        # Header halaman memuat tanggal acara utama. Bagian "Pendaftaran"
        # sering lebih dulu muncul dan bukan tanggal event, jadi header
        # diprioritaskan lalu baris pendaftaran dibuang.
        header = visible[:700]
        start, end = extract_date_range(header, default_year=date.today().year)
        if not start:
            without_registration = re.sub(
                r"(?is)pendaftaran\s*:?[^\n]{0,140}", " ", main_text
            )
            start, end = extract_date_range(
                without_registration, default_year=date.today().year
            )
        if not start:
            start, end = extract_date_range(visible, default_year=date.today().year)
        if not start or not end:
            return None
        if not intersects_range(start, end, CORPUS_START, CORPUS_END):
            return None

        description = _section(
            main_text,
            "Tentang Event",
            ("Informasi Tiket", "Lokasi", "Kontak Penyelenggara", "Tag"),
        )
        if not description:
            description = _section(main_text, title, ("Informasi Tiket", "Lokasi", "Tag"))
        if not description:
            description = truncate(main_text, 320)

        city, province, country, location_raw = extract_location(title, main_text)
        source_tags = ["Eventbanget", "Event"]
        if "konser" in main_text.lower() or "musik" in main_text.lower():
            source_tags.append("Musik")
        if "festival" in main_text.lower():
            source_tags.append("Festival")

        document = finalize_document(
            source=self.name,
            source_slug=self.slug,
            source_type=self.source_type,
            url=url,
            title=title,
            body=main_text,
            description=description,
            published_at=None,
            event_start=start,
            event_end=end,
            location_raw=location_raw,
            source_tags=source_tags,
            raw_path=response.path,
            extra={"source_kind": "event_platform"},
        )
        return document

    def crawl(self) -> list[Document]:
        urls = self._event_urls()
        documents: list[Document] = []
        max_docs = self.limit or 40

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(self._parse_page, url): url for url in urls}
            for future in as_completed(futures):
                try:
                    document = future.result()
                except Exception as exc:
                    print(
                        f"  [eventbanget] lewati {futures[future]}: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    continue
                if document is not None:
                    documents.append(document)

        documents.sort(key=lambda doc: doc.event_start or "")
        print(f"  [eventbanget] {len(documents)} event masuk rentang dari {len(urls)} URL")
        return documents[:max_docs]
