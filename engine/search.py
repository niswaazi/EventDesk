"""Mesin pencarian EventDesk: TF-IDF cosine dan Okapi BM25."""

from __future__ import annotations

import math
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Iterable

from config import ACEH_BOOST, BM25_B, BM25_K1, DEFAULT_ALGORITHM, INDEX_PATH
from engine.index import load_index
from engine.query import ParsedQuery, parse_query
from engine.snippet import make_snippet


def _to_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _intersects(
    doc_start: date | None,
    doc_end: date | None,
    query_start: date | None,
    query_end: date | None,
) -> bool:
    if not query_start and not query_end:
        return True
    start = doc_start or doc_end
    end = doc_end or doc_start
    if not start or not end:
        return False
    if query_start and end < query_start:
        return False
    if query_end and start > query_end:
        return False
    return True


@dataclass
class SearchHit:
    document: dict[str, Any]
    score: float
    snippet: str
    matched_terms: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = dict(self.document)
        data.pop("length", None)
        data["score"] = round(self.score, 6)
        data["snippet"] = self.snippet
        data["matched_terms"] = self.matched_terms
        return data


@dataclass
class SearchResponse:
    hits: list[SearchHit]
    total: int
    parsed: ParsedQuery
    algorithm: str
    elapsed_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "total": self.total,
            "elapsed_ms": round(self.elapsed_ms, 2),
            "query": {
                "raw": self.parsed.raw,
                "terms": self.parsed.terms,
                "date_from": self.parsed.date_from.isoformat()
                if self.parsed.date_from
                else None,
                "date_to": self.parsed.date_to.isoformat()
                if self.parsed.date_to
                else None,
                "category_hint": self.parsed.category_hint,
                "status_hint": self.parsed.status_hint,
                "aceh_hint": self.parsed.aceh_hint,
            },
            "hits": [hit.to_dict() for hit in self.hits],
        }


class SearchEngine:
    def __init__(self, index_path=INDEX_PATH) -> None:
        payload = load_index(index_path)
        meta = payload["meta"]
        self.documents: list[dict[str, Any]] = payload["documents"]
        self.postings: dict[str, list[list[int]]] = payload["postings"]
        self.idf_bm25: dict[str, float] = payload["idf_bm25"]
        self.idf_tfidf: dict[str, float] = payload["idf_tfidf"]
        self.doc_norms: list[float] = payload["doc_norms"]
        self.n_docs: int = int(meta["n_docs"])
        self.avgdl: float = float(meta["avgdl"]) or 1.0
        self.k1: float = float(meta.get("k1", BM25_K1))
        self.b: float = float(meta.get("b", BM25_B))
        self.meta = meta

        # Faktor normalisasi panjang dokumen BM25, dihitung sekali.
        self._bm25_norm = [
            self.k1 * (1 - self.b + self.b * (doc["length"] / self.avgdl))
            for doc in self.documents
        ]

    # ------------------------------------------------------------------
    # Skor
    # ------------------------------------------------------------------
    def _bm25_scores(
        self, terms: list[str]
    ) -> tuple[dict[int, float], dict[int, list[str]]]:
        scores: dict[int, float] = defaultdict(float)
        matched: dict[int, list[str]] = defaultdict(list)
        for term, query_tf in Counter(terms).items():
            idf = self.idf_bm25.get(term)
            if not idf:
                continue
            for doc_index, frequency in self.postings.get(term, ()):  # type: ignore[arg-type]
                denominator = frequency + self._bm25_norm[doc_index]
                if denominator <= 0:
                    continue
                scores[doc_index] += (
                    query_tf * idf * (frequency * (self.k1 + 1) / denominator)
                )
                if term not in matched[doc_index]:
                    matched[doc_index].append(term)
        return scores, matched

    def _tfidf_scores(
        self, terms: list[str]
    ) -> tuple[dict[int, float], dict[int, list[str]]]:
        scores: dict[int, float] = defaultdict(float)
        matched: dict[int, list[str]] = defaultdict(list)

        query_weights: dict[str, float] = {}
        for term, count in Counter(terms).items():
            idf = self.idf_tfidf.get(term)
            if not idf:
                continue
            query_weights[term] = (1 + math.log(count)) * idf
        query_norm = math.sqrt(sum(weight * weight for weight in query_weights.values()))
        if query_norm == 0:
            return scores, matched

        for term, query_weight in query_weights.items():
            idf = self.idf_tfidf[term]
            for doc_index, frequency in self.postings.get(term, ()):  # type: ignore[arg-type]
                scores[doc_index] += query_weight * (frequency * idf)
                if term not in matched[doc_index]:
                    matched[doc_index].append(term)

        for doc_index in list(scores):
            denom = self.doc_norms[doc_index] * query_norm
            if denom <= 0:
                del scores[doc_index]
                matched.pop(doc_index, None)
            else:
                scores[doc_index] /= denom
        return scores, matched

    # ------------------------------------------------------------------
    # Filter
    # ------------------------------------------------------------------
    @staticmethod
    def _passes_filters(
        document: dict[str, Any],
        *,
        category: str | None,
        province: str | None,
        city: str | None,
        source: str | None,
        status: str | None,
        aceh_only: bool,
        date_from: date | None,
        date_to: date | None,
    ) -> bool:
        if category and document.get("category", "").lower() != category.lower():
            return False
        if province and document.get("province", "").lower() != province.lower():
            return False
        if city and document.get("city", "").lower() != city.lower():
            return False
        if source and document.get("source", "").lower() != source.lower():
            return False
        if status and document.get("status", "").lower() != status.lower():
            return False
        if aceh_only and not document.get("is_aceh"):
            return False
        if date_from or date_to:
            start = _to_date(document.get("event_start"))
            end = _to_date(document.get("event_end"))
            if not _intersects(start, end, date_from, date_to):
                return False
        return True

    # ------------------------------------------------------------------
    # Pencarian
    # ------------------------------------------------------------------
    def search(
        self,
        query: str,
        *,
        algorithm: str = DEFAULT_ALGORITHM,
        top_k: int = 10,
        offset: int = 0,
        category: str | None = None,
        province: str | None = None,
        city: str | None = None,
        source: str | None = None,
        status: str | None = None,
        aceh_only: bool = False,
        date_from: date | None = None,
        date_to: date | None = None,
        boost_aceh: bool = False,
        include_snippets: bool = True,
    ) -> SearchResponse:
        started = time.perf_counter()
        algorithm = (algorithm or DEFAULT_ALGORITHM).lower()
        if algorithm not in {"bm25", "tfidf"}:
            raise ValueError("Algoritma harus 'bm25' atau 'tfidf'")

        parsed = parse_query(query)
        effective_from = date_from or parsed.date_from
        effective_to = date_to or parsed.date_to

        # Query yang hanya berisi tanggal (mis. "Desember 2026") diperlakukan
        # sebagai jelajah kronologis, bukan pencarian kosong.
        if not parsed.terms:
            has_filter = any(
                (category, province, city, source, status, aceh_only)
            ) or bool(effective_from or effective_to)
            if not has_filter:
                return SearchResponse(
                    hits=[],
                    total=0,
                    parsed=parsed,
                    algorithm=algorithm,
                    elapsed_ms=(time.perf_counter() - started) * 1000,
                )
            ranked = [
                (index, 0.0)
                for index, document in enumerate(self.documents)
                if self._passes_filters(
                    document,
                    category=category,
                    province=province,
                    city=city,
                    source=source,
                    status=status,
                    aceh_only=aceh_only,
                    date_from=effective_from,
                    date_to=effective_to,
                )
            ]
            ranked.sort(
                key=lambda pair: (
                    self.documents[pair[0]].get("event_start") or "9999-12-31",
                    self.documents[pair[0]].get("title") or "",
                )
            )
            total = len(ranked)
            page = ranked[offset : offset + top_k]
            hits = [
                SearchHit(
                    document=self.documents[index],
                    score=0.0,
                    snippet=make_snippet(
                        self.documents[index].get("description")
                        or self.documents[index].get("body")
                        or "",
                        [],
                        width=220,
                    )
                    if include_snippets
                    else "",
                )
                for index, _ in page
            ]
            return SearchResponse(
                hits=hits,
                total=total,
                parsed=parsed,
                algorithm=algorithm,
                elapsed_ms=(time.perf_counter() - started) * 1000,
            )

        if algorithm == "bm25":
            scores, matched = self._bm25_scores(parsed.terms)
        else:
            scores, matched = self._tfidf_scores(parsed.terms)

        ranked: list[tuple[int, float]] = []
        for doc_index, score in scores.items():
            document = self.documents[doc_index]
            if not self._passes_filters(
                document,
                category=category,
                province=province,
                city=city,
                source=source,
                status=status,
                aceh_only=aceh_only,
                date_from=effective_from,
                date_to=effective_to,
            ):
                continue
            if category is None and parsed.category_hint:
                if document.get("category", "").lower() == parsed.category_hint.lower():
                    score *= 1.3
            if status is None and parsed.status_hint:
                if document.get("status", "").lower() == parsed.status_hint:
                    score *= 1.05
            if boost_aceh or parsed.aceh_hint:
                if document.get("is_aceh"):
                    score *= 1 + ACEH_BOOST
            if score > 0:
                ranked.append((doc_index, score))

        ranked.sort(
            key=lambda pair: (
                -pair[1],
                self.documents[pair[0]].get("event_start") or "9999-12-31",
            )
        )
        total = len(ranked)
        page = ranked[offset : offset + top_k]

        highlight_terms = parsed.surface or parsed.terms
        hits: list[SearchHit] = []
        for doc_index, score in page:
            document = self.documents[doc_index]
            body = document.get("body") or document.get("description") or ""
            hits.append(
                SearchHit(
                    document=document,
                    score=score,
                    snippet=make_snippet(body, highlight_terms)
                    if include_snippets
                    else "",
                    matched_terms=matched.get(doc_index, []),
                )
            )

        return SearchResponse(
            hits=hits,
            total=total,
            parsed=parsed,
            algorithm=algorithm,
            elapsed_ms=(time.perf_counter() - started) * 1000,
        )

    def compare(self, query: str, top_k: int = 10, **kwargs) -> dict[str, SearchResponse]:
        """Jalankan kedua algoritma untuk halaman evaluasi/perbandingan."""
        return {
            "bm25": self.search(query, algorithm="bm25", top_k=top_k, **kwargs),
            "tfidf": self.search(query, algorithm="tfidf", top_k=top_k, **kwargs),
        }

    def facets(self) -> dict[str, list[str]]:
        categories = sorted({d.get("category") for d in self.documents if d.get("category")})
        provinces = sorted({d.get("province") for d in self.documents if d.get("province")})
        sources = sorted({d.get("source") for d in self.documents if d.get("source")})
        return {
            "categories": categories,
            "provinces": provinces,
            "sources": sources,
        }
