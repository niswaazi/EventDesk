"""Crawler berita Aceh dari Tribunnews Aceh."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from crawler.filters import document_in_corpus
from crawler.models import Document
from crawler.sources.base import SourceAdapter
from crawler.sources.news_common import parse_news_article

SITEMAPS = (
    "https://aceh.tribunnews.com/news/sitemap-web.xml",
    "https://aceh.tribunnews.com/nanggroe/sitemap-web.xml",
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


class TribunAdapter(SourceAdapter):
    name = "Tribun Aceh"
    slug = "tribun-aceh"
    source_type = "news"

    def _urls(self) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for sitemap in SITEMAPS:
            try:
                response = self.client.get(sitemap, refresh=self.refresh)
            except Exception as exc:
                print(f"  [tribun] sitemap gagal {sitemap}: {type(exc).__name__}: {exc}")
                continue
            for url in _locs(response.text):
                if not url.startswith("http"):
                    continue
                if not any(keyword in url.lower() for keyword in URL_KEYWORDS):
                    continue
                if url in seen:
                    continue
                seen.add(url)
                urls.append(url)
        return urls

    def crawl(self) -> list[Document]:
        urls = self._urls()
        print(f"  [tribun] {len(urls)} kandidat artikel")
        documents: list[Document] = []
        max_docs = self.limit or 30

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
                    source_tags=("Tribun Aceh", "Aceh", "Berita"),
                ): url
                for url in urls[:100]
            }
            for future in as_completed(futures):
                try:
                    document = future.result()
                except Exception as exc:
                    print(
                        f"  [tribun] lewati {futures[future]}: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    continue
                if document is not None:
                    documents.append(document)

        documents.sort(key=lambda doc: doc.event_start or "")
        print(f"  [tribun] {len(documents)} dokumen relevan")
        documents = [doc for doc in documents if document_in_corpus(doc)]
        documents.sort(key=lambda doc: doc.published_at or doc.event_start or "", reverse=True)
        print(f"  [tribun] {len(documents)} dokumen dalam rentang korpus")
        return documents[:max_docs]
