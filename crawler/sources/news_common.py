"""Parser umum untuk artikel berita Aceh (AJNN, Tribun, RRI)."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from bs4 import BeautifulSoup

from crawler.http import HttpClient
from crawler.models import Document
from crawler.sources.base import finalize_document
from crawler.utils import (
    extract_date_range,
    normalize_whitespace,
    parse_published_date,
    phrase_in,
    strip_html,
    truncate,
)

STRONG_EVENT_KEYWORDS = (
    "festival",
    "karnaval",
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
    "budaya",
    "seni",
)

# Kata yang menandakan judul memang membicarakan sebuah kegiatan, bukan
# sekadar menyebut tema. Dipakai agar berita non-acara tidak masuk korpus.
TITLE_EVENT_KEYWORDS = STRONG_EVENT_KEYWORDS + (
    "gelar",
    "menggelar",
    "digelar",
    "berlangsung",
    "diselenggarakan",
    "memeriahkan",
    "resital",
    "eksibisi",
    "seniman",
    "budayawan",
    "art",
    "karya seni",
    "panggung",
    "mtq",
    "mqk",
    "kenduri",
    "peusijuek",
)

NON_EVENT_MARKERS = (
    "korpri",
    "pgri",
    "persija",
    "pungli",
    "tarif krl",
    "tarif lrt",
    "transportasi umum",
    "pilkada",
    "kpk",
    "korupsi",
    "banjir",
    "bencana",
    "gempa",
    "kecelakaan",
    "kebakaran",
    "rokok",
    "cukai",
    "narkoba",
    "harga",
    "inflasi",
    "bansos",
    "vaksin",
    "listrik",
)

BOILERPLATE = (
    "baca juga",
    "simak juga",
    "editor:",
    "penulis:",
    "laporan wartawan",
    "serambinews.com",
    "rri.co.id",
    "ajnn.net",
    "iklan",
    "scroll ke bawah",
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
            if isinstance(item, dict):
                if isinstance(item.get("@graph"), list):
                    yield from (x for x in item["@graph"] if isinstance(x, dict))
                else:
                    yield item


def _article_jsonld(soup: BeautifulSoup) -> dict[str, Any] | None:
    for item in _iter_jsonld(soup):
        kind = item.get("@type")
        if isinstance(kind, list):
            kind = " ".join(str(k) for k in kind)
        if "Article" in str(kind):
            return item
    return None


def _body_container(soup: BeautifulSoup):
    """Pilih div/article dengan jumlah paragraf langsung terbanyak."""
    candidates = []
    for tag in soup.find_all(["div", "article", "section"]):
        paragraphs = tag.find_all("p", recursive=False)
        if len(paragraphs) >= 3:
            video = tag.find("video")
            if video:
                continue
            candidates.append((len(paragraphs), tag))
    if not candidates:
        return soup.find("article") or soup.body or soup
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return candidates[0][1]


def _extract_body(soup: BeautifulSoup) -> str:
    container = _body_container(soup)
    chunks: list[str] = []
    for paragraph in container.find_all("p"):
        text = normalize_whitespace(paragraph.get_text(" ", strip=True))
        if len(text) < 25:
            continue
        lower = text.lower()
        if any(marker in lower for marker in BOILERPLATE):
            continue
        if text not in chunks:
            chunks.append(text)
    if not chunks:
        return normalize_whitespace(container.get_text(" ", strip=True))
    return "\n".join(chunks)


def parse_news_article(
    client: HttpClient,
    url: str,
    *,
    source: str,
    source_slug: str,
    source_type: str = "news",
    refresh: bool = False,
    source_tags: tuple[str, ...] = (),
) -> Document | None:
    response = client.get(url, refresh=refresh)
    soup = BeautifulSoup(response.text, "lxml")
    article = _article_jsonld(soup)

    title = ""
    description = ""
    published = None
    if article:
        title = str(article.get("headline") or article.get("name") or "").strip()
        description = strip_html(str(article.get("description") or ""))
        published = parse_published_date(str(article.get("datePublished") or ""))

    if not title:
        heading = soup.find("h1")
        title = heading.get_text(" ", strip=True) if heading else ""
    if not title and soup.title:
        title = soup.title.get_text(" ", strip=True)
    if not title:
        return None

    if not published:
        for attrs in (
            {"property": "article:published_time"},
            {"name": "article:published_time"},
            {"name": "pubdate"},
        ):
            meta = soup.find("meta", attrs=attrs)
            if meta and meta.get("content"):
                published = parse_published_date(str(meta.get("content")))
                if published:
                    break
    if not published:
        time_tag = soup.find("time", datetime=True)
        if time_tag:
            published = parse_published_date(str(time_tag.get("datetime")))

    body = _extract_body(soup)
    if not description:
        meta = soup.find("meta", attrs={"name": "description"})
        if meta:
            description = str(meta.get("content") or "")
    description = truncate(description, 320)

    title_text = title.lower()
    body_text = body[:1200]

    # Judul harus menunjuk kegiatan/seni, bukan sekadar berita umum.
    if not any(phrase_in(title_text, keyword) for keyword in TITLE_EVENT_KEYWORDS):
        return None
    if any(phrase_in(title_text, marker) for marker in NON_EVENT_MARKERS):
        return None
    if not any(
        phrase_in(f"{title} {body_text}", keyword)
        for keyword in STRONG_EVENT_KEYWORDS
    ):
        return None

    start, end = extract_date_range(
        f"{title}. {body[:1800]}",
        default_year=published.year if published else date.today().year,
    )
    if not start and published:
        start, end = published, published
    if not start or not end:
        return None

    return finalize_document(
        source=source,
        source_slug=source_slug,
        source_type=source_type,
        url=url,
        title=title,
        body=body,
        description=description,
        published_at=published,
        event_start=start,
        event_end=end,
        source_tags=list(source_tags),
        raw_path=response.path,
        extra={"source_kind": "news_article"},
    )
