"""Antarmuka Streamlit EventDesk dengan gaya dari template Flask."""

from __future__ import annotations

import base64
import html
import json
import re
from pathlib import Path
from typing import Any, TypedDict
from urllib.parse import urlparse

import streamlit as st

from app import _decorate, corpus_stats
from config import EVALUATION_PATH, QRELS_PATH
from engine.search import SearchEngine


class SearchFilters(TypedDict):
    algorithm: str
    category: str | None
    province: str | None
    status: str | None
    aceh_only: bool


CSS_OVERRIDES = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@1,9..144,400;1,9..144,500&family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

[data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:
    radial-gradient(1100px 600px at 85% -10%, rgba(255,179,107,.14), transparent 60%),
    radial-gradient(900px 520px at 5% 5%, rgba(255,217,184,.16), transparent 55%),
    #fff9f3;
  color: #1c120d;
}
[data-testid="stHeader"], [data-testid="stToolbar"], footer { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu { visibility: hidden; }
[data-testid="stSidebar"] { display: none; }
.block-container { max-width: 1180px; padding-top: 1.15rem; padding-bottom: 0; }
.stApp, [data-testid="stAppViewContainer"] { font-family: Inter, "Segoe UI", sans-serif; }
.stMarkdown, .stMarkdown p { color: #4a352b; }
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
  color: #1c120d; font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
  letter-spacing: -.025em;
}
.stButton > button, [data-testid="stFormSubmitButton"] > button {
  min-height: 2.45rem; border: 1px solid #efe2d5; border-radius: 999px;
  background: #fff; color: #4a352b; font-family: "Plus Jakarta Sans", sans-serif;
  font-size: .82rem; font-weight: 650; transition: all .2s ease;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  border-color: #f57c00; color: #c2410c; background: #fff0e1;
}
[data-testid="stForm"] {
  border: 1px solid #efe2d5; border-radius: 24px; background: #fff;
  box-shadow: 0 10px 30px rgba(61,31,10,.06); padding: 1rem 1.25rem;
}
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] [role="combobox"] {
  border-color: #efe2d5; border-radius: 12px; background: #fff;
}
[data-testid="stTextInput"] input:focus, [data-testid="stSelectbox"] [role="combobox"]:focus {
  border-color: #f57c00; box-shadow: 0 0 0 2px rgba(245,124,0,.15);
}
[data-testid="stRadio"] label p, [data-testid="stSelectbox"] label p,
[data-testid="stTextInput"] label p, [data-testid="stCheckbox"] label p {
  color: #7c6a5e; font-size: .8rem;
}
.st-key-nav_page [role="radiogroup"] { gap: .35rem; justify-content: flex-end; }
.st-key-nav_page [role="radiogroup"] label {
  padding: .35rem .9rem; border: 1px solid rgba(255,255,255,.6); border-radius: 999px;
  background: rgba(255,255,255,.52); backdrop-filter: blur(10px); color: #2a1208;
}
.st-key-nav_page [role="radiogroup"] label:has(input:checked) {
  border-color: rgba(245,124,0,.35); background: rgba(255,255,255,.94); color: #c2410c;
  box-shadow: 0 4px 14px rgba(61,31,10,.08);
}
.st-key-nav_page [role="radiogroup"] label > div:first-child { display: none; }
.stApp [class*="st-key-agenda_detail_"] button,
.stApp [class*="st-key-result_detail_"] button {
  min-height: 1.8rem; padding: .15rem .75rem; background: #fff9f3;
  border-color: rgba(245,124,0,.28); color: #c2410c;
}
.stApp [class*="st-key-strip_event_"] button {
  width: 100%; min-height: 2.1rem; padding: .28rem .85rem;
  border: 1px solid rgba(255,255,255,.82); border-radius: 999px;
  background: rgba(255,255,255,.76); backdrop-filter: blur(12px);
  color: #1c120d; font-size: .78rem; font-weight: 600;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  box-shadow: 0 4px 14px rgba(61,31,10,.07);
}
.stApp [class*="st-key-strip_event_"] button:hover {
  border-color: #f57c00; background: rgba(255,255,255,.96); color: #c2410c;
}
.site-header {
  margin: 0 0 .5rem; border-bottom: 0; background: transparent;
}
.site-header .nav { min-height: 50px; }
.ed-home-stage { padding: clamp(4.2rem, 13vh, 8.2rem) 0 .6rem; text-align: center; }
.ed-home-title {
  margin: 0; font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
  font-size: clamp(2.85rem, 6vw, 4.35rem); font-weight: 800;
  letter-spacing: -.045em; line-height: 1; color: #1c120d;
  text-shadow: 0 2px 26px rgba(255,255,255,.45);
}
.ed-home-foot {
  margin-top: 3.5rem; text-align: center; color: rgba(28,18,13,.65);
  font-size: .75rem; font-weight: 500;
}
.st-key-home_search_form, .st-key-results_search_form, .st-key-compare_search_form {
  max-width: 740px; margin: 1.2rem auto .65rem;
}
.st-key-home_search_form [data-testid="stForm"],
.st-key-results_search_form [data-testid="stForm"],
.st-key-compare_search_form [data-testid="stForm"] {
  display: flex; align-items: center; gap: .8rem; padding: .55rem .65rem .55rem 1.2rem;
  border-radius: 999px; min-height: 66px; background: #fff;
  border: 1px solid rgba(255,255,255,.92);
  box-shadow: 0 18px 42px rgba(61,31,10,.14);
}
.st-key-home_search_form [data-testid="stTextInput"],
.st-key-results_search_form [data-testid="stTextInput"],
.st-key-compare_search_form [data-testid="stTextInput"] { flex: 1; min-width: 0; }
.st-key-home_search_form [data-testid="stTextInput"] label,
.st-key-results_search_form [data-testid="stTextInput"] label,
.st-key-compare_search_form [data-testid="stTextInput"] label { display: none; }
.st-key-home_search_form [data-testid="stTextInput"] input,
.st-key-results_search_form [data-testid="stTextInput"] input,
.st-key-compare_search_form [data-testid="stTextInput"] input {
  border: 0; box-shadow: none; background: transparent; font-size: .96rem;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] > button,
.st-key-results_search_form [data-testid="stFormSubmitButton"] > button,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] > button {
  border: 0; background: linear-gradient(135deg,#f78a17,#f57c00 60%,#e26700);
  color: white; padding-inline: 1.5rem; box-shadow: 0 8px 20px rgba(245,124,0,.24);
}
.st-key-results_search_form [data-testid="stForm"],
.st-key-compare_search_form [data-testid="stForm"] { min-height: 58px; }
.event-list { margin-bottom: 2rem; }
.eventdesk-row { display: grid; grid-template-columns: 58px minmax(0,1fr) auto; align-items: center; gap: 18px;
  margin-bottom: .55rem; border: 1px solid #efe2d5; border-radius: 18px; background: #fff;
  box-shadow: 0 4px 14px rgba(61,31,10,.03); }
.eventdesk-row .row-meta { margin-top: 5px; }
.eventdesk-row .row-side { align-items: flex-end; }
.eventdesk-row-content { min-width: 0; }
.eventdesk-action { align-self: center; min-width: 104px; }
.eventdesk-result { margin-bottom: .8rem; }
.eventdesk-result .result-foot { flex-wrap: wrap; }
.eventdesk-mini { background:#fff; border:1px solid #efe2d5; border-radius:12px; margin:.35rem 0; }
.ed-footer { border-top: 1px solid #efe2d5; margin-top: 3rem; padding: 2rem 0 1.2rem; background: rgba(255,255,255,.5); }
.ed-footer-grid { display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 1.5rem; }
.ed-footer h3 { color: #7c6a5e; font-size: .7rem; letter-spacing: .12em; text-transform: uppercase; }
.ed-footer p { margin-top: .35rem; color: #7c6a5e; font-size: .8rem; }
.ed-footer-bottom { display:flex; justify-content:space-between; gap:1rem; margin-top:1.4rem; padding-top:1rem; border-top:1px solid #efe2d5; color:#a08c7d; font-size:.7rem; }
.ed-detail-actions { margin-top: .75rem; }
.ed-safe-url { overflow-wrap: anywhere; }
@media (max-width: 680px) {
  .block-container { padding: .7rem 1rem 0; }
  .st-key-home_search_form [data-testid="stForm"],
    .st-key-results_search_form [data-testid="stForm"],
    .st-key-compare_search_form [data-testid="stForm"] { min-height: 60px; padding-left: .8rem; }
  .eventdesk-row { grid-template-columns: 48px minmax(0,1fr); gap: 12px; }
  .eventdesk-row .row-side { display: none; }
  .eventdesk-action { grid-column: 2; justify-self: start; }
  .ed-footer-grid { grid-template-columns: 1fr; }
  .ed-footer-bottom { flex-direction: column; }
}
"""


@st.cache_resource
def load_engine() -> SearchEngine:
    return SearchEngine()


def _safe(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _category_class(value: Any) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", str(value or "budaya").lower()).strip("-")
    return f"cat-{slug or 'budaya'}"


def _location(document: dict[str, Any]) -> str:
    return (
        document.get("city")
        or document.get("province")
        or document.get("country")
        or "Lokasi menyusul"
    )


def _source_url(document: dict[str, Any]) -> str | None:
    value = document.get("url") or ""
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return value
    return None


def _source_link(document: dict[str, Any], label: str = "Sumber asli ↗") -> str:
    url = _source_url(document)
    if not url:
        return ""
    return (
        f'<a class="source-link" href="{_safe(url)}" target="_blank" '
        f'rel="noopener noreferrer">{_safe(label)}</a>'
    )


def _set_navigation(page: str) -> None:
    st.session_state["nav_page"] = page
    st.session_state.pop("selected_doc_id", None)
    if page != "Jelajah":
        st.session_state["active_search"] = False


def _open_detail(doc_id: str) -> None:
    st.session_state["selected_doc_id"] = doc_id
    st.session_state["nav_page"] = "Jelajah"


def _set_query(query: str, aceh_only: bool = False, navigate: bool = False) -> None:
    st.session_state["active_query"] = query
    st.session_state["active_search"] = True
    st.session_state["active_aceh"] = aceh_only
    st.session_state["results_page"] = 1
    st.session_state.pop("selected_doc_id", None)
    if navigate:
        st.session_state["nav_page"] = "Jelajah"


@st.cache_data
def _bg_data_uri() -> str:
    bg_path = Path(__file__).parent / "static" / "img" / "bg-gradient.jpg"
    if not bg_path.exists():
        return ""
    encoded = base64.b64encode(bg_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _render_styles(is_clean_home: bool) -> None:
    stylesheet = Path(__file__).parent / "static" / "css" / "style.css"
    css = stylesheet.read_text(encoding="utf-8")
    bg_uri = _bg_data_uri()
    if bg_uri:
        if is_clean_home:
            bg_css = (
                '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
                "background: radial-gradient(900px 460px at 50% 42%, rgba(255,255,255,.18), transparent 70%), "
                f'url("{bg_uri}") center / cover no-repeat fixed, #fff9f3;'
                "}"
            )
        else:
            bg_css = (
                '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
                "background: linear-gradient(180deg, rgba(255,249,243,.62) 0%, rgba(255,249,243,.93) 300px, #fff9f3 560px), "
                f'url("{bg_uri}") top center / cover no-repeat fixed, #fff9f3;'
                "}"
            )
    else:
        bg_css = ""
    st.markdown(f"<style>{CSS_OVERRIDES}\n{css}\n{bg_css}</style>", unsafe_allow_html=True)


def _on_nav_change() -> None:
    st.session_state.pop("selected_doc_id", None)
    if st.session_state.get("nav_page") == "Jelajah":
        st.session_state["active_search"] = False


def _render_header() -> str:
    brand, nav = st.columns([1.2, 2.8], vertical_alignment="center")
    with brand:
        st.markdown(
            '<div class="brand" style="padding:.2rem 0;"><span class="brand-mark"></span><span>EventDesk</span></div>',
            unsafe_allow_html=True,
        )
    with nav:
        st.radio(
            "Navigasi",
            ["Jelajah", "Perbandingan", "Tentang"],
            horizontal=True,
            label_visibility="collapsed",
            key="nav_page",
            on_change=_on_nav_change,
        )
    return st.session_state.get("nav_page", "Jelajah")


def _render_footer(stats: dict[str, Any], is_clean_home: bool) -> None:
    if is_clean_home:
        st.markdown(
            '<p class="ed-home-foot">EventDesk · Penelusuran Informasi 2026</p>',
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        f"""
        <footer class="ed-footer">
          <div class="ed-footer-grid shell">
            <div><div class="brand brand-small"><span class="brand-mark"></span><span>EventDesk</span></div>
              <p>Agenda budaya Indonesia dari sumber aslinya.</p></div>
            <div><h3>Korpus</h3><p>{stats['total']} dokumen · {stats['aceh']} Aceh</p>
              <p>Sep 2026 – Mar 2027</p></div>
            <div><h3>Proyek</h3><p>Penelusuran Informasi 2026</p><p>Kelompok 9</p></div>
          </div>
          <div class="ed-footer-bottom shell"><span>EventDesk bukan situs tiket.</span>
            <span>Streamlit · Sastrawi · Inverted Index</span></div>
        </footer>
        """,
        unsafe_allow_html=True,
    )


def _render_search_form(
    key: str, initial_query: str = "", target: str = "search"
) -> None:
    with st.form(key, clear_on_submit=False):
        query = st.text_input(
            "Cari event budaya",
            value=initial_query,
            placeholder="Cari festival, tari, kota, atau suasana…",
            label_visibility="collapsed",
            key=f"{key}_query",
        )
        submitted = st.form_submit_button("Cari")
    if submitted:
        if target == "compare":
            st.session_state["compare_query"] = query.strip()
        else:
            _set_query(query.strip())
            st.rerun()


def _event_row(document: dict[str, Any]) -> str:
    item = _decorate(document)
    status = _safe(item.get("status"))
    aceh = '<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else ""
    past = '<span class="pill pill-muted">Selesai</span>' if status == "past" else ""
    description = item.get("description") or item.get("body") or ""
    return f"""
    <div class="event-row eventdesk-row">
      <div class="row-date {_category_class(item.get('category'))}" aria-hidden="true">
        <strong>{_safe(item.get('day_label'))}</strong><span>{_safe(item.get('month_label'))}</span>
      </div>
      <div class="row-main eventdesk-row-content">
        <div class="row-title-line"><h3>{_safe(item.get('title') or 'Tanpa judul')}</h3>{aceh}{past}</div>
        <p class="row-meta"><span>{_safe(_location(item))}</span><span class="dot">·</span>
          <span class="cat-name"><i class="cat-dot {_category_class(item.get('category'))}"></i>{_safe(item.get('category'))}</span>
          <span class="dot">·</span><span>{_safe(item.get('source'))}</span></p>
        <p class="row-desc">{_safe(description[:157] + ('…' if len(description) > 157 else ''))}</p>
      </div>
      <div class="row-side"><span class="row-status status-{status}">{_safe(item.get('status_label'))}</span>
        <span class="row-arrow" aria-hidden="true">→</span></div>
    </div>
    """


def _render_event_row(document: dict[str, Any]) -> None:
    content, action = st.columns([.86, .14], vertical_alignment="center")
    with content:
        st.markdown(_event_row(document), unsafe_allow_html=True)
    with action:
        st.button(
            "Detail →",
            key=f"agenda_detail_{document.get('doc_id')}",
            on_click=_open_detail,
            args=(document.get("doc_id"),),
        )


def _render_result(hit: Any) -> None:
    document = hit.document
    item = _decorate(document)
    aceh = '<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else ""
    source_label = "Baca liputan asli ↗" if item.get("status") == "past" else "Sumber asli ↗"
    snippet = hit.snippet or ""
    html_card = f"""
    <article class="result-item eventdesk-result">
      <div class="result-title-line"><span class="result-title">{_safe(item.get('title') or 'Tanpa judul')}</span>{aceh}</div>
      <p class="result-meta"><span>{_safe(item.get('date_label'))}</span><span class="dot">·</span>
        <span>{_safe(_location(item))}</span><span class="dot">·</span>
        <span class="cat-name"><i class="cat-dot {_category_class(item.get('category'))}"></i>{_safe(item.get('category'))}</span>
        <span class="dot">·</span><span>{_safe(item.get('source'))}</span></p>
      <p class="result-snippet">{snippet}</p>
      <div class="result-foot"><span class="status-pill status-{_safe(item.get('status'))}">{_safe(item.get('status_label'))}</span>
        {_source_link(item, source_label)}<span class="result-score">Skor · {hit.score:.3f}</span></div>
    </article>
    """
    card_column, action = st.columns([.86, .14], vertical_alignment="center")
    with card_column:
        st.markdown(html_card, unsafe_allow_html=True)
    with action:
        st.button(
            "Detail →",
            key=f"result_detail_{document.get('doc_id')}",
            on_click=_open_detail,
            args=(document.get("doc_id"),),
        )


def _date_strip_events(documents: list[dict[str, Any]], limit: int = 4) -> list[dict[str, Any]]:
    candidates = [
        doc for doc in documents
        if doc.get("event_start") and doc.get("status") in {"upcoming", "ongoing"}
    ]
    if not candidates:
        candidates = [doc for doc in documents if doc.get("event_start")]
    candidates.sort(
        key=lambda doc: (
            0 if doc.get("is_aceh") else 1,
            0 if doc.get("status") == "upcoming" else 1,
            doc.get("event_start") or "9999-12-31",
        )
    )
    return candidates[:limit]


def _strip_label(document: dict[str, Any]) -> str:
    item = _decorate(document)
    date_part = f"{item.get('day_label')} {item.get('month_label')}".strip()
    title = str(item.get("title") or "Agenda").strip()
    short_title = title[:20].rstrip() + ("…" if len(title) > 20 else "")
    return f"{date_part} · {short_title}"


def _render_home(search_engine: SearchEngine) -> None:
    st.markdown(
        '<div class="ed-home-stage"><h1 class="ed-home-title">EventDesk</h1></div>',
        unsafe_allow_html=True,
    )
    _render_search_form("home_search_form")

    strip_events = _date_strip_events(search_engine.documents, limit=4)
    if strip_events:
        _, center_col, _ = st.columns([0.45, 5.1, 0.45])
        with center_col:
            strip_cols = st.columns(len(strip_events))
            for col, doc in zip(strip_cols, strip_events):
                with col:
                    st.button(
                        _strip_label(doc),
                        key=f"strip_event_{doc.get('doc_id')}",
                        help=str(doc.get("title") or ""),
                        on_click=_open_detail,
                        args=(doc.get("doc_id"),),
                    )


def _render_search(search_engine: SearchEngine) -> None:
    filters: SearchFilters
    facets = search_engine.facets()
    _render_search_form(
        "results_search_form",
        initial_query=st.session_state.get("active_query", ""),
    )
    controls = st.columns([1, 1, 1, 1, 1])
    with controls[0]:
        algorithm = st.selectbox(
            "Algoritma",
            ["bm25", "tfidf"],
            format_func=lambda value: "BM25" if value == "bm25" else "TF-IDF",
            key="results_algorithm",
        )
    with controls[1]:
        category = st.selectbox("Kategori", ["Semua", *facets["categories"]], key="results_category")
    with controls[2]:
        province = st.selectbox("Provinsi", ["Semua", *facets["provinces"]], key="results_province")
    with controls[3]:
        status = st.selectbox(
            "Status",
            ["Semua", "upcoming", "ongoing", "past"],
            format_func=lambda value: {
                "Semua": "Semua",
                "upcoming": "Akan datang",
                "ongoing": "Sedang berlangsung",
                "past": "Telah berlangsung",
            }[value],
            key="results_status",
        )
    with controls[4]:
        aceh_only = st.checkbox(
            "Hanya Aceh",
            value=st.session_state.get("active_aceh", False),
            key="results_aceh",
        )

    filters = {
        "algorithm": algorithm,
        "category": None if category == "Semua" else category,
        "province": None if province == "Semua" else province,
        "status": None if status == "Semua" else status,
        "aceh_only": aceh_only,
    }
    query = st.session_state.get("active_query", "")
    if not st.session_state.get("active_search") and not query:
        st.markdown(
            '<div class="empty-state"><p class="empty-mark">⌕</p><h3>Mulai jelajah agenda.</h3>'
            '<p>Masukkan kata kunci atau pilih filter untuk mencari korpus.</p></div>',
            unsafe_allow_html=True,
        )
        return

    page_size = st.selectbox("Hasil per halaman", [12, 24, 50], key="results_page_size")
    page_number = st.session_state.get("results_page", 1)
    response = search_engine.search(
        query,
        algorithm=filters["algorithm"],
        top_k=page_size,
        offset=(page_number - 1) * page_size,
        category=filters["category"],
        province=filters["province"],
        status=filters["status"],
        aceh_only=filters["aceh_only"],
    )
    total_pages = max(1, (response.total + page_size - 1) // page_size)
    st.markdown(
        f'<section class="results-shell shell"><div class="results-head"><div class="results-heading">'
        f'<p class="kicker">Hasil pencarian</p><h2>{_safe(query or category or "Jelajah")}</h2>'
        f'<p class="results-sub"><strong>{response.total}</strong> kegiatan · {response.elapsed_ms:.1f} ms · '
        f'{"Okapi BM25" if algorithm == "bm25" else "TF-IDF Cosine"}</p></div></div></section>',
        unsafe_allow_html=True,
    )
    if response.parsed.terms:
        terms = " ".join(f"<span>{_safe(term)}</span>" for term in response.parsed.terms)
        st.markdown(f'<p class="parsed-terms">Istilah teranalisis: {terms}</p>', unsafe_allow_html=True)
    if not response.hits:
        st.markdown(
            '<div class="empty-state"><p class="empty-mark">◌</p><h3>Belum ada yang cocok.</h3>'
            '<p>Coba kata yang lebih umum atau hapus sebagian filter.</p></div>',
            unsafe_allow_html=True,
        )
        return
    for hit in response.hits:
        _render_result(hit)
    if total_pages > 1:
        previous, current, following = st.columns([1, 1, 1])
        with previous:
            if st.button("← Sebelumnya", disabled=page_number <= 1, key="results_previous"):
                st.session_state["results_page"] = page_number - 1
                st.rerun()
        with current:
            st.caption(f"Halaman {page_number} dari {total_pages}")
        with following:
            if st.button("Berikutnya →", disabled=page_number >= total_pages, key="results_next"):
                st.session_state["results_page"] = page_number + 1
                st.rerun()


def _render_detail(search_engine: SearchEngine, document: dict[str, Any]) -> None:
    item = _decorate(document)
    status = _safe(item.get("status"))
    category = _safe(item.get("category") or "Budaya")
    badges = (
        f'<span class="cat-pill {_category_class(category)}">{category}</span>'
        + ('<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else "")
        + f'<span class="status-pill status-{status}">{_safe(item.get("status_label"))}</span>'
    )
    body = (item.get("body") or "").strip()
    paragraphs = [part.strip() for part in body.split("\n") if len(part.strip()) >= 40]
    if not paragraphs:
        paragraphs = [part.strip() for part in body.split(". ") if len(part.strip()) >= 40]
    description = (item.get("description") or "").strip()
    lead = "" if paragraphs and description and paragraphs[0].startswith(description[:60]) else description
    lead_html = f'<p class="detail-lead">{_safe(lead)}</p>' if lead else ""
    paragraphs_html = "".join(f"<p>{_safe(part)}</p>" for part in paragraphs)
    tags_html = "".join(f'<span class="tag">{_safe(tag)}</span>' for tag in item.get("tags", []))
    url = _source_url(item)
    past_note = (
        '<div class="past-note"><span class="past-note-mark">✓</span><div><strong>Acara ini sudah berlangsung.</strong>'
        '<p>Halaman ini dipertahankan sebagai arsip. Liputan dan detail aslinya tetap bisa dibuka di sumber.</p></div></div>'
        if status == "past"
        else ""
    )
    source_action = (
        f'<a class="button-orange" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Buka sumber ↗</a>'
        if url
        else ""
    )
    st.markdown(
        f"""
        <article class="detail-shell shell">
          <div class="detail-head"><div class="detail-badges">{badges}</div>
            <h1>{_safe(item.get('title'))}</h1>
            <p class="detail-meta"><span>{_safe(item.get('date_label'))}</span><span class="dot">·</span>
              <span>{_safe(_location(item))}</span><span class="dot">·</span><span>{_safe(item.get('source'))}</span></p>
          </div><div class="detail-rule"></div>
          <div class="detail-body">{lead_html}{paragraphs_html or '<p class="detail-empty">Dokumen ini tidak menyertakan uraian panjang. Silakan buka sumber aslinya untuk detail acara.</p>'}</div>
          <div class="detail-tags">{tags_html}</div>{past_note}
          <aside class="source-card"><div class="source-card-main"><p class="kicker">Sumber asli</p>
            <h2>{_safe(item.get('source'))}</h2><p class="source-url ed-safe-url">{_safe(url or 'URL sumber tidak tersedia')}</p>
            <p class="source-note">Teks di halaman ini berasal dari dokumen hasil crawl. EventDesk tidak menambahkan ringkasan.</p>
          </div><div class="source-card-actions">{source_action}</div></aside>
        </article>
        """,
        unsafe_allow_html=True,
    )
    if st.button("← Kembali ke jelajah", key="detail_back"):
        st.session_state.pop("selected_doc_id", None)
        st.session_state["nav_page"] = "Jelajah"
        st.rerun()

    related = [
        candidate
        for candidate in search_engine.documents
        if candidate.get("doc_id") != item.get("doc_id")
        and (
            candidate.get("category") == item.get("category")
            or (
                item.get("is_aceh")
                and candidate.get("is_aceh")
                and candidate.get("city") == item.get("city")
            )
        )
    ]
    related.sort(key=lambda candidate: candidate.get("event_start") or "9999-12-31")
    if related:
        st.markdown('<section class="related-shell shell"><div class="section-head"><div><h2>Agenda lain yang mirip</h2>'
                    '<p>Kategori atau kota yang sama.</p></div></div></section>', unsafe_allow_html=True)
        for candidate in related[:3]:
            _render_event_row(candidate)


def _render_evaluation() -> None:
    st.markdown('<section class="evaluation-shell shell"><div class="section-head"><div>'
                '<p class="kicker">Evaluasi</p><h2>Ukuran relevansi</h2></div></div></section>',
                unsafe_allow_html=True)
    evaluation_path = Path(EVALUATION_PATH)
    if not evaluation_path.exists():
        st.markdown('<div class="eval-missing"><p><strong>Evaluasi belum dijalankan.</strong></p>'
                    '<p>Setelah qrels disusun, jalankan <code>python scripts/evaluate.py</code>.</p></div>',
                    unsafe_allow_html=True)
        return

    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    summary = evaluation["summary"]
    metric_names = [("map", "MAP"), ("p@5", "P@5"), ("r@5", "R@5"), ("f1@5", "F1@5")]
    cards = []
    for key, label in metric_names:
        cards.append(
            f'<div class="eval-card"><p class="eval-label">{label}</p>'
            f'<div class="eval-row"><span class="eval-algo algo-bm25">BM25</span>'
            f'<strong>{summary["bm25"][key]:.3f}</strong></div>'
            f'<div class="eval-row"><span class="eval-algo algo-tfidf">TF-IDF</span>'
            f'<strong>{summary["tfidf"][key]:.3f}</strong></div></div>'
        )
    st.markdown(f'<div class="eval-cards">{"".join(cards)}</div>', unsafe_allow_html=True)
    rows = []
    for row in evaluation.get("queries", []):
        rows.append(
            {
                "Query": row["query"],
                "Rel.": row["relevant_total"],
                "AP BM25": row["bm25"]["ap"],
                "AP TF-IDF": row["tfidf"]["ap"],
                "P@5 BM25": row["bm25"]["p@5"],
                "P@5 TF-IDF": row["tfidf"]["p@5"],
                "R@5 BM25": row["bm25"]["r@5"],
                "R@5 TF-IDF": row["tfidf"]["r@5"],
            }
        )
    st.dataframe(rows, hide_index=True)
    qrels_count = 0
    qrels_path = Path(QRELS_PATH)
    if qrels_path.exists():
        qrels = json.loads(qrels_path.read_text(encoding="utf-8"))
        qrels_count = len(qrels.get("queries") or [])
    st.caption(
        f"MAP dan metrik pada {qrels_count} query · korpus "
        f"{evaluation.get('corpus_size', 0)} dokumen."
    )


def _render_comparison(search_engine: SearchEngine) -> None:
    st.markdown(
        '<section class="compare-hero"><div class="hero-orbs"><span class="orb orb-a"></span>'
        '<span class="orb orb-b"></span></div><div class="shell compare-hero-inner">'
        '<p class="eyebrow"><span class="dot"></span>Laboratorium pencarian</p>'
        '<h1 class="compare-title">Dua algoritma,<br><em>satu korpus.</em></h1>'
        '<p class="compare-sub">Bandingkan peringkat Okapi BM25 dan TF-IDF Cosine pada query yang sama. '
        'Skor tidak bisa dibandingkan langsung, tetapi urutan dan pilihannya bisa.</p></div></section>',
        unsafe_allow_html=True,
    )
    _render_search_form(
        "compare_search_form",
        initial_query=st.session_state.get("compare_query", ""),
        target="compare",
    )

    presets = [
        ("Musik", "event yang banyak agenda musik nya"),
        ("Festival tari Aceh", "festival tari tradisional aceh"),
        ("Pameran seni", "pameran seni desember 2026"),
    ]
    preset_columns = st.columns(3)
    for column, (label, query) in zip(preset_columns, presets):
        with column:
            st.button(
                label,
                key=f"compare_preset_{label}",
                on_click=lambda value=query: st.session_state.update(compare_query=value),
            )

    query = st.session_state.get("compare_query", "")
    category_values = search_engine.facets()["categories"]
    category = st.selectbox("Kategori untuk dibandingkan", ["Semua", *category_values], key="compare_category")
    aceh_only = st.checkbox("Hanya agenda Aceh", key="compare_aceh")
    if query:
        responses = search_engine.compare(
            query,
            top_k=8,
            category=None if category == "Semua" else category,
            aceh_only=aceh_only,
        )
        bm25_ids = {hit.document["doc_id"] for hit in responses["bm25"].hits}
        tfidf_ids = {hit.document["doc_id"] for hit in responses["tfidf"].hits}
        union, shared = bm25_ids | tfidf_ids, bm25_ids & tfidf_ids
        percent = 100 * len(shared) / len(union) if union else 0
        st.markdown(
            f'<div class="overlap-card"><div class="overlap-numbers"><strong>{len(shared)} / {len(union)}</strong>'
            f'<span>dokumen unik sama di 8 teratas ({percent:.1f}%)</span></div>'
            f'<div class="overlap-bar"><span class="bar-same" style="width:{percent:.1f}%"></span></div>'
            f'<div class="overlap-legend"><span>{len(shared)} sama</span>'
            f'<span>{len(bm25_ids-shared)} hanya BM25</span><span>{len(tfidf_ids-shared)} hanya TF-IDF</span></div></div>',
            unsafe_allow_html=True,
        )
        result_columns = st.columns(2)
        for column, algorithm, label in (
            (result_columns[0], "bm25", "Okapi BM25"),
            (result_columns[1], "tfidf", "TF-IDF Cosine"),
        ):
            with column:
                response = responses[algorithm]
                st.markdown(
                    f'<section class="algo-panel"><header class="algo-head"><div>'
                    f'<span class="algo-tag algo-{algorithm}">{_safe(algorithm)}</span>'
                    f'<h3>{label}</h3></div><span class="algo-param">'
                    f'{"k1 = 1.5 · b = 0.75" if algorithm == "bm25" else "cosine · tf·idf"}</span></header></section>',
                    unsafe_allow_html=True,
                )
                if not response.hits:
                    st.info("Tidak ada hasil.")
                for rank, hit in enumerate(response.hits, start=1):
                    item = _decorate(hit.document)
                    st.markdown(
                        f'<div class="mini-item eventdesk-mini"><span class="mini-rank-no">{rank}</span>'
                        f'<div class="mini-main"><strong>{_safe(item.get("title"))}</strong>'
                        f'<p>{_safe(item.get("date_label"))} · {_safe(_location(item))} · {_safe(item.get("category"))}</p>'
                        f'</div><span class="mini-score">{hit.score:.3f}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(_source_link(item), unsafe_allow_html=True)
                    st.button(
                        "Detail",
                        key=f"compare_detail_{algorithm}_{item.get('doc_id')}",
                        on_click=_open_detail,
                        args=(item.get("doc_id"),),
                    )
    else:
        st.markdown(
            '<div class="compare-empty shell"><p class="empty-mark">⌕</p>'
            '<h2>Masukkan query untuk membandingkan.</h2>'
            '<p>Kedua algoritma dijalankan pada indeks yang sama, lalu delapan hasil teratas ditampilkan.</p></div>',
            unsafe_allow_html=True,
        )
    _render_evaluation()
    st.markdown(
        '<section class="algo-notes shell"><div class="algo-note"><span class="algo-tag algo-bm25">BM25</span>'
        '<h3>Okapi BM25</h3><p>Menimbang frekuensi kata dengan titik jenuh, lalu menormalkan panjang dokumen.</p></div>'
        '<div class="algo-note"><span class="algo-tag algo-tfidf">TF-IDF</span><h3>TF-IDF Cosine</h3>'
        '<p>Mengubah dokumen dan query menjadi vektor bobot, lalu mengukur sudut antar-vektor.</p></div>'
        '<div class="algo-note"><span class="algo-tag algo-neutral">Adil</span><h3>Perlakuan sama</h3>'
        '<p>Keduanya memakai indeks, preprocessing, bobot judul, dan filter yang sama.</p></div></section>',
        unsafe_allow_html=True,
    )


def _render_about(search_engine: SearchEngine, stats: dict[str, Any]) -> None:
    meta = search_engine.meta
    st.markdown(
        '<section class="about-hero shell"><p class="eyebrow"><span class="dot"></span>Tentang EventDesk</p>'
        '<h1>Mesin pencari kecil<br>untuk <em>agenda budaya.</em></h1>'
        '<p class="about-sub">EventDesk adalah proyek Penelusuran Informasi 2026. Korpusnya dikumpulkan '
        'sendiri lewat crawling, lalu diolah dengan pipeline information retrieval yang bisa ditelusuri.</p></section>',
        unsafe_allow_html=True,
    )
    metrics = [
        (stats["total"], "dokumen", "satu halaman = satu dokumen"),
        (stats["aceh"], "dokumen Aceh", "prioritas kurasi beranda"),
        (len(stats["sources"]), "sumber", "pemerintah, media, portal event"),
        (meta.get("vocabulary", "—"), "istilah indeks", "setelah stemming Sastrawi"),
    ]
    metric_html = "".join(
        f'<div class="metric-card"><strong>{_safe(value)}</strong><span>{_safe(label)}</span>'
        f'<p>{_safe(note)}</p></div>'
        for value, label, note in metrics
    )
    st.markdown(f'<div class="about-stats shell">{metric_html}</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <section class="about-grid shell">
          <article class="about-card about-card-wide"><p class="kicker">Pipeline</p><h2>Dari halaman mentah ke indeks</h2>
            <ol class="pipeline">
              <li><span class="step-no">01</span><div><h3>Crawling</h3><p>Sembilan adapter mengambil halaman event dan berita budaya,
                memeriksa robots.txt, dan membatasi laju permintaan.</p></div></li>
              <li><span class="step-no">02</span><div><h3>Ekstraksi &amp; pembersihan</h3><p>Tanggal, lokasi, kategori, dan isi
                diambil dari halaman sumber. HTML dan spasi berlebih dibuang.</p></div></li>
              <li><span class="step-no">03</span><div><h3>Preprocessing teks</h3><p>Case folding, tokenisasi, stopword removal,
                lalu stemming Sastrawi.</p></div></li>
              <li><span class="step-no">04</span><div><h3>Indeks terbalik</h3><p>Posting list menyimpan nomor dokumen dan
                frekuensi terboboti.</p></div></li>
              <li><span class="step-no">05</span><div><h3>Peringkat &amp; evaluasi</h3><p>TF-IDF cosine dan Okapi BM25 berjalan
                pada indeks yang sama dan diuji dengan query relevansi.</p></div></li>
            </ol>
          </article>
          <aside class="about-card"><p class="kicker">Parameter</p><h2>Konfigurasi retrieval</h2>
            <dl class="spec-list"><div><dt>Algoritma</dt><dd>TF-IDF &amp; BM25</dd></div>
              <div><dt>BM25 k1</dt><dd>{_safe(meta.get('k1'))}</dd></div>
              <div><dt>BM25 b</dt><dd>{_safe(meta.get('b'))}</dd></div>
              <div><dt>Rata-rata panjang</dt><dd>{float(meta.get('avgdl',0)):.1f} token</dd></div>
              <div><dt>Rentang korpus</dt><dd>1 Sep 2026 – 31 Mar 2027</dd></div>
              <div><dt>Bahasa</dt><dd>Indonesia</dd></div>
            </dl>
          </aside>
        </section>
        <section class="about-grid shell">
          <article class="about-card"><p class="kicker">Korpus</p><h2>Sebaran sumber</h2>
            <ul class="source-list">{''.join(f'<li><span>{_safe(name)}</span><span class="source-count">{count}</span></li>' for name,count in stats['sources'])}</ul>
          </article>
          <article class="about-card"><p class="kicker">Korpus</p><h2>Sebaran kategori</h2>
            <ul class="category-list">{''.join(f'<li><span class="cat-name"><i class="cat-dot {_category_class(name)}"></i>{_safe(name)}</span><span class="category-bar"><i style="width:{100*count/max(stats["total"],1):.1f}%"></i></span><span class="source-count">{count}</span></li>' for name,count in stats['categories'])}</ul>
          </article>
        </section>
        <section class="about-grid shell"><article class="about-card about-card-wide">
          <p class="kicker">Batasan</p><h2>Yang perlu diketahui</h2>
          <ul class="limit-list"><li><strong>Bukan situs tiket.</strong> Jadwal bisa berubah; sumber asli tetap yang berlaku.</li>
          <li><strong>Korpus terbatas.</strong> Fokus pada September 2026–Maret 2027 dan sumber yang mengizinkan crawling.</li>
          <li><strong>Kategori otomatis.</strong> Ditentukan dari judul dan isi, sehingga sesekali bisa meleset.</li>
          <li><strong>Tanpa ringkasan AI.</strong> Teks detail diambil apa adanya dari dokumen hasil crawl.</li>
          <li><strong>Evaluasi kecil.</strong> Ground truth disusun manual pada sampel query.</li></ul></article>
          <aside class="about-card"><p class="kicker">Tim</p><h2>Kelompok 9</h2>
            <ul class="team-list"><li><strong>Dhivanissa Putri Mela</strong><span>Crawling &amp; korpus</span></li>
            <li><strong>Niswatul 'Azimah</strong><span>Preprocessing, indeks, TF-IDF &amp; BM25, evaluasi</span></li>
            <li><strong>Ahmad Zikri Pasya</strong><span>Antarmuka, visualisasi, laporan</span></li></ul>
            <p class="team-note">Mata kuliah Penelusuran Informasi · 2026</p>
          </aside>
        </section>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="EventDesk — Agenda budaya Indonesia", page_icon="🎭", layout="wide")
    search_engine = load_engine()
    stats = corpus_stats(search_engine.documents)
    page = _render_header()
    selected_id = st.session_state.get("selected_doc_id")
    is_clean_home = (
        not selected_id
        and page == "Jelajah"
        and not st.session_state.get("active_search")
    )
    _render_styles(is_clean_home)

    if selected_id:
        document = next(
            (item for item in search_engine.documents if item.get("doc_id") == selected_id),
            None,
        )
        if document is None:
            st.session_state.pop("selected_doc_id", None)
            st.error("Dokumen yang dipilih tidak ditemukan di indeks.")
        else:
            _render_detail(search_engine, document)
    elif page == "Jelajah":
        if st.session_state.get("active_search"):
            _render_search(search_engine)
        else:
            _render_home(search_engine)
    elif page == "Perbandingan":
        _render_comparison(search_engine)
    else:
        _render_about(search_engine, stats)

    _render_footer(stats, is_clean_home)


if __name__ == "__main__":
    main()
