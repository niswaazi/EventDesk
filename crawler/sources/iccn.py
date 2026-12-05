"""Crawler Indonesia Creative Cities Network (ICCN).

ICCN menyediakan halaman event dan berita festival/ekonomi kreatif.
Halaman event memakai schema.org/Event; berita dipakai sebagai liputan
event yang sudah berlangsung.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from typing import Any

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

SITEMAP_URL = "https://iccn.or.id/sitemap.xml"
BASE_URL = "https://iccn.or.id"

NEWS_KEYWORDS = (
    "festival",
    "budaya",
    "seni",
    "kreatif",
    "pameran",
    "musik",
    "tari",
    "teater",
    "karnaval",
    "event",
    "peringatan",
    "hut",
    "ramadan",
    "lebaran",
    "maulid",
    "bazar",
    "workshop",
    "diskusi",
    "film",
    "sastra",
)

BOILERPLATE = (
    "Sempurnakan profil Anda",
    "Musik Dinonaktifkan",
    "Beranda",
    "Semua Event",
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


def _find_jsonld(soup: BeautifulSoup, kind_name: str) -> dict[str, Any] | None:
    for item in _iter_jsonld(soup):
        kind = item.get("@type")
        if isinstance(kind, list):
            kind = " ".join(str(k) for k in kind)
        if kind_name in str(kind):
            return item
    return None


def _extract_main_text(soup: BeautifulSoup) -> str:
    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form"]
    ):
        tag.decompose()
    container = soup.find("main") or soup.find("article") or soup.body or soup
    chunks: list[str] = []
    for element in container.find_all(["p", "li", "h2", "h3"]):
        text = normalize_whitespace(element.get_text(" ", strip=True))
        if len(text) < 35:
            continue
        if any(marker.lower() in text.lower() for marker in BOILERPLATE):
            continue
        if text not in chunks:
            chunks.append(text)
    text = "\n".join(chunks)
    if len(text) < 80:
        text = normalize_whitespace(container.get_text(" ", strip=True))
    return text


class ICCNAdapter(SourceAdapter):
    name = "ICCN"
    slug = "iccn"
    source_type = "organization"

    def _sitemap_urls(self) -> tuple[list[str], list[str]]:
        response = self.client.get(SITEMAP_URL, refresh=self.refresh)
        locs = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", response.text)
        events = [url for url in locs if "/events/" in url]
        news = [url for url in locs if "/news/" in url]
        return events, news

    def _parse_event(self, url: str) -> Document | None:
        response = self.client.get(url, refresh=self.refresh)
        soup = BeautifulSoup(response.text, "lxml")
        event = _find_jsonld(soup, "Event")
        if not event:
            return None
        title = str(event.get("name") or "").strip()
        description = strip_html(str(event.get("description") or ""))
        start = parse_iso_date(str(event.get("startDate") or ""))
        end = parse_iso_date(str(event.get("endDate") or "")) or start
        location = event.get("location") if isinstance(event.get("location"), dict) else None
        body = _extract_main_text(soup)
        if not title:
            return None
        if not start or not end:
            start, end = extract_date_range(f"{title}. {body[:1500]}")
        if not start or not end:
            return None
        if not intersects_range(start, end, CORPUS_START, CORPUS_END):
            return None
        return finalize_document(
            source=self.name,
            source_slug=self.slug,
            source_type=self.source_type,
            url=url,
            title=title,
            body=body,
            description=description or truncate(body, 300),
            event_start=start,
            event_end=end,
            location_raw=str((location or {}).get("name") or ""),
            structured_location=location,
            source_tags=["ICCN", "Event", "Ekonomi Kreatif"],
            raw_path=response.path,
            extra={"source_kind": "schema_event"},
        )

    def _parse_news(self, url: str) -> Document | None:
        response = self.client.get(url, refresh=self.refresh)
        soup = BeautifulSoup(response.text, "lxml")
        article = _find_jsonld(soup, "Article") or _find_jsonld(soup, "NewsArticle")
        published = None
        title = ""
        description = ""
        if article:
            title = str(article.get("headline") or article.get("name") or "").strip()
            description = strip_html(str(article.get("description") or ""))
            published = parse_published_date(str(article.get("datePublished") or ""))
        if not title:
            heading = soup.find("h1")
            title = heading.get_text(" ", strip=True) if heading else ""
        if not title and soup.title:
            title = soup.title.get_text(" ", strip=True).replace(" | ICCN", "").strip()
        if not title:
            return None
        body = _extract_main_text(soup)
        if not published:
            meta = soup.find("meta", attrs={"property": "article:published_time"})
            if meta:
                published = parse_published_date(str(meta.get("content") or ""))
        start, end = extract_date_range(
            f"{title}. {body[:1800]}",
            default_year=published.year if published else date.today().year,
        )
        if not start and published:
            start, end = published, published
        if not start or not end:
            return None
        if not intersects_range(start, end, CORPUS_START, CORPUS_END):
            return None
        return finalize_document(
            source=self.name,
            source_slug=self.slug,
            source_type=self.source_type,
            url=url,
            title=title,
            body=body,
            description=description or truncate(body, 300),
            published_at=published,
            event_start=start,
            event_end=end,
            source_tags=["ICCN", "Liputan", "Ekonomi Kreatif"],
            raw_path=response.path,
            extra={"source_kind": "news_article"},
        )

    def crawl(self) -> list[Document]:
        event_urls, news_urls = self._sitemap_urls()
        news_urls = [
            url
            for url in news_urls
            if any(keyword in url.lower() for keyword in NEWS_KEYWORDS)
        ]
        # Event dulu, lalu berita; batasi agar tidak kebanyakan liputan.
        jobs = [(url, "event") for url in event_urls]
        jobs += [(url, "news") for url in news_urls[:120]]

        documents: list[Document] = []
        max_docs = self.limit or 60
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {}
            for url, kind in jobs:
                parser = self._parse_event if kind == "event" else self._parse_news
                futures[executor.submit(parser, url)] = (url, kind)
            for future in as_completed(futures):
                url, kind = futures[future]
                try:
                    document = future.result()
                except Exception as exc:
                    print(f"  [iccn] lewati {url}: {type(exc).__name__}: {exc}")
                    continue
                if document is not None:
                    documents.append(document)

        documents.sort(key=lambda doc: doc.event_start or "")
        print(
            f"  [iccn] {len(documents)} dokumen masuk rentang "
            f"(event={len(event_urls)}, berita kandidat={len(news_urls)})"
        )
        return documents[:max_docs]
