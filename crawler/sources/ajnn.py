"""Crawler berita Aceh dari AJNN."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from crawler.filters import document_in_corpus
from crawler.models import Document
from crawler.sources.base import SourceAdapter
from crawler.sources.news_common import parse_news_article

SITEMAPS = (
    "https://www.ajnn.net/sitemap/news-latest.xml",
    "https://www.ajnn.net/sitemap/npost-latest.xml",
    "https://www.ajnn.net/sitemap/posts-kota-banda-aceh.xml",
    "https://www.ajnn.net/sitemap/posts-destinasi.xml",
    "https://www.ajnn.net/sitemap/posts-khas.xml",
    "https://www.ajnn.net/sitemap/posts-umum.xml",
)

URL_KEYWORDS = (
    "festival",
    "budaya",
    "seni",
    "tari",
    "musik",
    "konser",
    "pameran",
    "karnaval",
    "pagelaran",
    "pertunjukan",
    "acara",
    "event",
    "ramadan",
    "ramadhan",
    "maulid",
    "pawai",
    "bazar",
    "teater",
    "film",
    "sastra",
    "lomba",
    "workshop",
    "kreatif",
    "wisata",
)


def _locs(xml: str) -> list[str]:
    return re.findall(
        r"<loc>\s*(?:<!\[CDATA\[)?([^<\]]+?)(?:\]\]>)?\s*</loc>", xml
    )


class AJNNAdapter(SourceAdapter):
    name = "AJNN"
    slug = "ajnn"
    source_type = "news"

    def _urls(self) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for sitemap in SITEMAPS:
            try:
                response = self.client.get(sitemap, refresh=self.refresh)
            except Exception as exc:
                print(f"  [ajnn] sitemap gagal {sitemap}: {type(exc).__name__}: {exc}")
                continue
            for url in _locs(response.text):
                if not url.startswith("http"):
                    continue
                if "/news/" not in url:
                    continue
                slug = url.lower()
                if not any(keyword in slug for keyword in URL_KEYWORDS):
                    continue
                if url in seen:
                    continue
                seen.add(url)
                urls.append(url)
        return urls

    def crawl(self) -> list[Document]:
        urls = self._urls()
        print(f"  [ajnn] {len(urls)} kandidat artikel")
        documents: list[Document] = []
        max_docs = self.limit or 35

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(
                    parse_news_article,
                    self.client,
                    url,
                    source=self.name,
                    source_slug=self.slug,
                    source_type=self.source_type,
                    refresh=self.refresh,
                    source_tags=("AJNN", "Aceh", "Berita"),
                ): url
                for url in urls[:180]
            }
            for future in as_completed(futures):
                try:
                    document = future.result()
                except Exception as exc:
                    print(
                        f"  [ajnn] lewati {futures[future]}: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    continue
                if document is not None:
                    documents.append(document)
                    if len(documents) >= max_docs:
                        # Biarkan futures yang sudah berjalan selesai; hasil dibatasi.
                        pass

        documents.sort(key=lambda doc: doc.event_start or "")
        print(f"  [ajnn] {len(documents)} dokumen relevan")
        documents = [doc for doc in documents if document_in_corpus(doc)]
        documents.sort(key=lambda doc: doc.published_at or doc.event_start or "", reverse=True)
        print(f"  [ajnn] {len(documents)} dokumen dalam rentang korpus")
        return documents[:max_docs]
