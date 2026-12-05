"""Crawler berita Humas Pemerintah Aceh melalui WordPress REST API."""

from __future__ import annotations

from datetime import date
from typing import Any

from crawler.filters import HUMAS_CULTURAL_TITLE_TERMS
from crawler.models import Document
from crawler.sources.base import SourceAdapter, finalize_document
from crawler.utils import (
    extract_date_range,
    parse_published_date,
    phrase_in,
    strip_html,
    truncate,
)

BASE_URL = "https://humas.acehprov.go.id"
POSTS_URL = BASE_URL + "/wp-json/wp/v2/posts"
CATEGORIES_URL = BASE_URL + "/wp-json/wp/v2/categories"

EVENT_KEYWORDS = (
    "festival",
    "karnaval",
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
    "pariwisata",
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
)

NON_EVENT_MARKERS = (
    "rapat",
    "bimtek",
    "sosialisasi",
    "kunjungan",
    "audiensi",
    "penghargaan",
    "apresiasi",
    "anggaran",
    "laporan",
    "evaluasi",
    "monitoring",
    "pembinaan",
    "koordinasi",
    "rekrutmen",
    "lelang",
    "tender",
    "banjir",
    "bencana",
    "korupsi",
    "kpk",
    "pilkada",
    "politik",
)


def _plain(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("rendered") or "")
    return str(value or "")


class HumasAdapter(SourceAdapter):
    name = "Humas Aceh"
    slug = "humas"
    source_type = "government"

    def _category_map(self) -> dict[int, str]:
        try:
            response = self.client.get(CATEGORIES_URL, refresh=self.refresh)
            data = response.json()
            return {
                int(item["id"]): str(item.get("name") or "")
                for item in data
                if isinstance(item, dict) and item.get("id")
            }
        except Exception:
            return {}

    def crawl(self) -> list[Document]:
        category_map = self._category_map()
        params = {
            "per_page": "100",
            "page": "1",
            "after": "2026-09-01T00:00:00",
            "before": "2027-04-01T00:00:00",
            "_fields": "id,date,link,title,excerpt,content,categories",
        }

        posts: list[tuple[dict[str, Any], str]] = []
        page = 1
        while True:
            params["page"] = str(page)
            try:
                response = self.client.get(
                    POSTS_URL + "?" + "&".join(f"{k}={v}" for k, v in params.items()),
                    refresh=self.refresh,
                )
                data = response.json()
            except Exception as exc:
                print(f"  [humas] halaman {page} gagal: {type(exc).__name__}: {exc}")
                break
            if not isinstance(data, list) or not data:
                break
            for post in data:
                if isinstance(post, dict):
                    posts.append((post, response.path))
            total_pages = int(response.headers.get("X-WP-TotalPages") or 1)
            if page >= total_pages or page >= 5:
                break
            page += 1

        candidates: list[tuple[dict[str, Any], str]] = []
        for post, raw_path in posts:
            title = _plain(post.get("title"))
            excerpt = _plain(post.get("excerpt"))
            content_html = _plain(post.get("content"))
            content = strip_html(content_html)
            haystack = f"{title} {excerpt} {content[:2500]}"
            if not any(phrase_in(haystack, keyword) for keyword in EVENT_KEYWORDS):
                continue
            if not any(
                phrase_in(title, keyword) for keyword in HUMAS_CULTURAL_TITLE_TERMS
            ):
                continue
            if any(phrase_in(title, marker) for marker in NON_EVENT_MARKERS):
                if not any(phrase_in(title, keyword) for keyword in STRONG_EVENT_KEYWORDS):
                    continue
            candidates.append((post, raw_path))

        candidates.sort(key=lambda pair: str(pair[0].get("date") or ""), reverse=True)
        if self.limit:
            candidates = candidates[: self.limit]

        documents: list[Document] = []
        for index, (post, raw_path) in enumerate(candidates, start=1):
            title = _plain(post.get("title"))
            content_html = _plain(post.get("content"))
            content = strip_html(content_html)
            excerpt = strip_html(_plain(post.get("excerpt")))
            published = parse_published_date(str(post.get("date") or ""))
            category_ids = post.get("categories") or []
            source_tags = [
                category_map.get(int(cid), "")
                for cid in category_ids
                if str(cid).isdigit()
            ]
            document = finalize_document(
                source=self.name,
                source_slug=self.slug,
                source_type=self.source_type,
                url=str(post.get("link") or BASE_URL),
                title=title,
                body=content,
                description=excerpt,
                published_at=published,
                location_raw="Aceh",
                source_tags=[tag for tag in source_tags if tag],
                raw_path=raw_path,
                fallback_event_date=True,
                extra={
                    "source_kind": "wordpress_api",
                    "post_id": post.get("id"),
                },
            )
            documents.append(document)
            if index % 10 == 0:
                print(f"  [humas] {index}/{len(candidates)} diproses")

        return documents
