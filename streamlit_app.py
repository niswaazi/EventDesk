"""Antarmuka Streamlit untuk mesin pencarian EventDesk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypedDict
from urllib.parse import urlparse

import streamlit as st

from app import _decorate, build_sections, corpus_stats
from config import EVALUATION_PATH, QRELS_PATH
from engine.search import SearchEngine


class SearchFilters(TypedDict):
    algorithm: str
    category: str | None
    province: str | None
    status: str | None
    aceh_only: bool


@st.cache_resource
def load_engine() -> SearchEngine:
    return SearchEngine()


def _location(document: dict[str, Any]) -> str:
    return (
        document.get("city")
        or document.get("province")
        or document.get("country")
        or "Lokasi menyusul"
    )


def _source_link(document: dict[str, Any]) -> None:
    url = document.get("url") or ""
    parsed_url = urlparse(url)
    if parsed_url.scheme in {"http", "https"} and parsed_url.netloc:
        st.link_button("Buka sumber asli ↗", url)


def _render_document(
    document: dict[str, Any],
    snippet: str | None = None,
    score: float | None = None,
) -> None:
    item = _decorate(document)
    with st.container(border=True):
        heading, score_column = st.columns([5, 1])
        heading.subheader(item.get("title") or "Tanpa judul")
        if score is not None:
            score_column.metric("Skor", f"{score:.3f}")

        labels = [
            item.get("date_label"),
            _location(item),
            item.get("category") or "Kategori belum tersedia",
            item.get("status_label"),
        ]
        if item.get("is_aceh"):
            labels.append("Aceh")
        st.caption(" · ".join(label for label in labels if label))

        if snippet:
            st.write(snippet)

        with st.expander("Detail dokumen"):
            description = (item.get("description") or "").strip()
            body = (item.get("body") or "").strip()
            if description:
                st.write(description)
            if body and body != description:
                st.write(body)
            tags = item.get("tags") or []
            if tags:
                st.caption("Tag: " + ", ".join(str(tag) for tag in tags))
            if item.get("source"):
                st.caption(f"Sumber: {item['source']}")
            _source_link(item)


def _render_home(search_engine: SearchEngine) -> None:
    stats = corpus_stats(search_engine.documents)
    st.title("EventDesk")
    st.subheader("Temukan agenda budaya yang layak kamu datangi.")
    st.write(
        "Jelajahi festival, pertunjukan, pameran, dan agenda budaya dari Aceh "
        "hingga panggung nasional."
    )

    metrics = st.columns(4)
    metrics[0].metric("Dokumen", stats["total"])
    metrics[1].metric("Agenda Aceh", stats["aceh"])
    metrics[2].metric("Akan datang", stats["upcoming"])
    metrics[3].metric("Sudah berlangsung", stats["past"])

    st.info(
        f"Aceh lebih dulu: {stats['aceh']} agenda terkurasi. "
        "Setiap detail merujuk ke sumber aslinya."
    )
    for section in build_sections(search_engine.documents):
        st.header(section["title"])
        st.caption(section["subtitle"])
        for document in section["events"]:
            _render_document(document)


def _render_search(search_engine: SearchEngine, filters: SearchFilters) -> None:
    st.title("Cari agenda")
    with st.form("search_form"):
        query_input = st.text_input(
            "Kata kunci atau pertanyaan",
            placeholder="Contoh: festival tari Aceh Desember 2026",
            key="search_input",
        )
        submitted = st.form_submit_button("Cari")
    if submitted:
        st.session_state["active_query"] = query_input.strip()

    query = st.session_state.get("active_query", "")
    page_size = st.selectbox("Jumlah hasil", [12, 24, 50], index=0)

    response = search_engine.search(
        query,
        algorithm=filters["algorithm"],
        top_k=page_size,
        category=filters["category"],
        province=filters["province"],
        status=filters["status"],
        aceh_only=filters["aceh_only"],
    )

    if not query and not any(
        (
            filters["category"],
            filters["province"],
            filters["status"],
            filters["aceh_only"],
        )
    ):
        st.caption("Masukkan kata kunci atau pilih filter untuk mulai mencari.")
        return

    st.caption(
        f"{response.total} hasil · {response.elapsed_ms:.1f} ms · "
        f"{'Okapi BM25' if filters['algorithm'] == 'bm25' else 'TF-IDF Cosine'}"
    )
    if response.parsed.terms:
        st.caption("Istilah teranalisis: " + ", ".join(response.parsed.terms))

    if not response.hits:
        st.info("Belum ada hasil yang cocok. Coba kata lain atau hapus sebagian filter.")
        return

    st.caption(f"Menampilkan {len(response.hits)} dari {response.total} hasil.")
    for hit in response.hits:
        _render_document(hit.document, hit.snippet, hit.score)


def _render_comparison(search_engine: SearchEngine, filters: SearchFilters) -> None:
    st.title("Bandingkan algoritma")
    st.write(
        "Okapi BM25 dan TF-IDF Cosine mencari pada indeks yang sama. "
        "Skornya tidak dibandingkan langsung; perhatikan urutan hasilnya."
    )
    with st.form("compare_form"):
        query_input = st.text_input(
            "Query perbandingan",
            placeholder="Contoh: festival tari tradisional Aceh",
            key="compare_input",
        )
        submitted = st.form_submit_button("Bandingkan")
    if submitted:
        st.session_state["active_compare_query"] = query_input.strip()

    query = st.session_state.get("active_compare_query", "")
    if not query:
        st.info("Masukkan query untuk melihat delapan hasil teratas dari tiap algoritma.")
    else:
        responses = search_engine.compare(
            query,
            top_k=8,
            category=filters["category"],
            province=filters["province"],
            status=filters["status"],
            aceh_only=filters["aceh_only"],
        )
        bm25_ids = {hit.document["doc_id"] for hit in responses["bm25"].hits}
        tfidf_ids = {hit.document["doc_id"] for hit in responses["tfidf"].hits}
        union = bm25_ids | tfidf_ids
        shared = bm25_ids & tfidf_ids
        percent = 100 * len(shared) / len(union) if union else 0
        st.metric(
            "Dokumen sama di hasil teratas",
            f"{len(shared)} / {len(union)} ({percent:.1f}%)",
        )

        bm25_column, tfidf_column = st.columns(2)
        for column, algorithm, label in (
            (bm25_column, "bm25", "Okapi BM25"),
            (tfidf_column, "tfidf", "TF-IDF Cosine"),
        ):
            with column:
                st.subheader(label)
                response = responses[algorithm]
                st.caption(
                    f"{response.total} hasil · {response.elapsed_ms:.1f} ms"
                )
                if not response.hits:
                    st.info("Tidak ada hasil.")
                for rank, hit in enumerate(response.hits, start=1):
                    st.markdown(f"**{rank}. {hit.document.get('title') or 'Tanpa judul'}**")
                    st.caption(
                        f"{_decorate(hit.document)['date_label']} · "
                        f"{_location(hit.document)} · "
                        f"{hit.document.get('category') or 'Kategori belum tersedia'}"
                    )
                    st.caption(f"Skor: {hit.score:.3f}")
                    _source_link(hit.document)

    _render_evaluation()


def _render_evaluation() -> None:
    st.header("Evaluasi relevansi")
    evaluation_path = Path(EVALUATION_PATH)
    if not evaluation_path.exists():
        st.info("Evaluasi belum dijalankan. Jalankan `python scripts/evaluate.py`.")
        return

    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    summary = evaluation["summary"]
    metric_names = [("map", "MAP"), ("p@5", "P@5"), ("r@5", "R@5"), ("f1@5", "F1@5")]
    rows = [
        {
            "Metrik": label,
            "BM25": summary["bm25"][key],
            "TF-IDF": summary["tfidf"][key],
        }
        for key, label in metric_names
    ]
    st.dataframe(rows, hide_index=True)
    st.caption(
        f"{evaluation.get('qrels_queries', 0)} query · "
        f"{evaluation.get('corpus_size', 0)} dokumen"
    )

    qrels_path = Path(QRELS_PATH)
    if qrels_path.exists():
        qrels = json.loads(qrels_path.read_text(encoding="utf-8"))
        st.caption(f"Ground truth tersedia untuk {len(qrels.get('queries') or [])} query.")


def _render_about(search_engine: SearchEngine) -> None:
    st.title("Tentang EventDesk")
    st.write(
        "EventDesk adalah proyek Penelusuran Informasi 2026. Korpus agenda "
        "budayanya dikumpulkan dari sumber daring, dibersihkan, lalu diindeks "
        "dengan pipeline information retrieval."
    )
    stats = corpus_stats(search_engine.documents)
    meta = search_engine.meta
    first_row = st.columns(4)
    first_row[0].metric("Dokumen", stats["total"])
    first_row[1].metric("Dokumen Aceh", stats["aceh"])
    first_row[2].metric("Sumber", len(stats["sources"]))
    first_row[3].metric("Istilah indeks", meta.get("vocabulary", "—"))

    st.subheader("Metode")
    st.markdown(
        """
        1. Crawling dan ekstraksi halaman sumber.
        2. Pembersihan teks, tokenisasi, penghapusan stopword, dan stemming Sastrawi.
        3. Pembuatan inverted index.
        4. Pemeringkatan dengan Okapi BM25 atau TF-IDF Cosine.
        """
    )
    st.subheader("Parameter pencarian")
    st.write(
        f"BM25 k1 = {meta.get('k1', '—')} · b = {meta.get('b', '—')} · "
        f"rata-rata panjang dokumen = {meta.get('avgdl', '—')} token"
    )
    st.subheader("Sebaran sumber")
    st.dataframe(
        [{"Sumber": name, "Dokumen": count} for name, count in stats["sources"]],
        hide_index=True,
    )
    st.subheader("Sebaran kategori")
    st.dataframe(
        [{"Kategori": name, "Dokumen": count} for name, count in stats["categories"]],
        hide_index=True,
    )


def main() -> None:
    st.set_page_config(page_title="EventDesk", page_icon="🎭", layout="wide")
    search_engine = load_engine()
    facets = search_engine.facets()

    st.sidebar.title("EventDesk")
    page = st.sidebar.radio(
        "Navigasi",
        ["Beranda", "Cari agenda", "Bandingkan", "Tentang"],
    )
    st.sidebar.divider()
    st.sidebar.subheader("Filter")
    algorithm = st.sidebar.selectbox(
        "Algoritma pencarian",
        ["bm25", "tfidf"],
        format_func=lambda value: "Okapi BM25" if value == "bm25" else "TF-IDF Cosine",
    )
    category_value = st.sidebar.selectbox(
        "Kategori",
        ["Semua kategori", *facets["categories"]],
    )
    province_value = st.sidebar.selectbox(
        "Provinsi",
        ["Semua provinsi", *facets["provinces"]],
    )
    status_value = st.sidebar.selectbox(
        "Status",
        ["Semua status", "upcoming", "ongoing", "past"],
        format_func=lambda value: {
            "Semua status": "Semua status",
            "upcoming": "Akan datang",
            "ongoing": "Sedang berlangsung",
            "past": "Telah berlangsung",
        }[value],
    )
    aceh_only = st.sidebar.checkbox("Hanya agenda Aceh")
    filters: SearchFilters = {
        "algorithm": algorithm,
        "category": None if category_value == "Semua kategori" else category_value,
        "province": None if province_value == "Semua provinsi" else province_value,
        "status": None if status_value == "Semua status" else status_value,
        "aceh_only": aceh_only,
    }

    if page == "Beranda":
        _render_home(search_engine)
    elif page == "Cari agenda":
        _render_search(search_engine, filters)
    elif page == "Bandingkan":
        _render_comparison(search_engine, filters)
    else:
        _render_about(search_engine)


if __name__ == "__main__":
    main()
