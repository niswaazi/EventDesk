"""Crawler berita budaya/seni dari RRI."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from crawler.filters import document_in_corpus
from crawler.models import Document
from crawler.sources.base import SourceAdapter
from crawler.sources.news_common import parse_news_article

SITEMAPS = (
    "https://rri.co.id/regional/sitemap_web.xml",
    "https://rri.co.id/regional/sitemap_news.xml",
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
    return re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml)


class RRIAdapter(SourceAdapter):
    name = "RRI"
    slug = "rri"
    source_type = "news"

    def _urls(self) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for sitemap in SITEMAPS:
            try:
                response = self.client.get(sitemap, refresh=self.refresh)
            except Exception as exc:
                print(f"  [rri] sitemap gagal {sitemap}: {type(exc).__name__}: {exc}")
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
        print(f"  [rri] {len(urls)} kandidat artikel")
        documents: list[Document] = []
        max_docs = self.limit or 25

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
                    source_tags=("RRI", "Berita"),
                ): url
                for url in urls[:100]
            }
            for future in as_completed(futures):
                try:
                    document = future.result()
                except Exception as exc:
                    print(
                        f"  [rri] lewati {futures[future]}: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    continue
                if document is not None:
                    documents.append(document)

        documents.sort(key=lambda doc: doc.event_start or "")
        print(f"  [rri] {len(documents)} dokumen relevan")
        documents = [doc for doc in documents if document_in_corpus(doc)]
        documents.sort(key=lambda doc: doc.published_at or doc.event_start or "", reverse=True)
        print(f"  [rri] {len(documents)} dokumen dalam rentang korpus")
        return documents[:max_docs]
