"""Antarmuka Streamlit EventDesk — bersih, kontras tinggi, dan terstruktur."""

from __future__ import annotations

import base64
import calendar
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, TypedDict
from urllib.parse import urlparse

import streamlit as st

from app import MONTH_LONG, MONTH_SHORT, _as_date, _decorate, corpus_stats
from config import EVALUATION_PATH, QRELS_PATH, TODAY
from engine.search import SearchEngine


class SearchFilters(TypedDict):
    algorithm: str
    category: str | None
    province: str | None
    status: str | None
    aceh_only: bool


CATEGORY_DOT: dict[str, tuple[str, str]] = {
    "Musik": ("🟠", "#f57c00"),
    "Festival": ("🟡", "#eab308"),
    "Tari": ("🔴", "#e11d48"),
    "Teater": ("🟣", "#7c3aed"),
    "Kuliner": ("🟢", "#16a34a"),
    "Workshop": ("🟢", "#059669"),
    "Pameran": ("🔵", "#2563eb"),
    "Film": ("🔵", "#0284c7"),
    "Budaya": ("🟤", "#9a3412"),
}

DAY_NAMES_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
WEEKDAY_LONG_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
CORPUS_MONTHS: list[tuple[int, int]] = [
    (2026, 9),
    (2026, 10),
    (2026, 11),
    (2026, 12),
    (2027, 1),
    (2027, 2),
    (2027, 3),
]


CSS_OVERRIDES = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu,
[data-testid="stSidebar"], footer { display: none !important; }
[data-testid="stHeader"] { background: transparent !important; height: 0 !important; }

.block-container {
  max-width: 1080px;
  padding: 1rem 1.5rem 2.2rem;
}
.stApp, [data-testid="stAppViewContainer"] {
  font-family: Inter, "Segoe UI", system-ui, sans-serif;
  color: #1c120d;
}
.stMarkdown p { color: #3d2c22; }
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
  color: #1c120d;
  font-family: "Plus Jakarta Sans", "Segoe UI", system-ui, sans-serif;
  letter-spacing: -.025em;
}

/* Tombol umum: kontras tinggi, garis tegas, hover bersih */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
  min-height: 2.35rem;
  border: 1.5px solid #e2d2c3;
  border-radius: 999px;
  background: #ffffff;
  color: #1c120d;
  font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
  font-size: .84rem;
  font-weight: 700;
  transition: border-color .16s ease, background-color .16s ease, color .16s ease, transform .16s ease, box-shadow .16s ease;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  border-color: #e26700;
  background: #fff4ea;
  color: #c2410c;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(28, 18, 13, .08);
}

/* Navbar */
.st-key-brand_home_btn button {
  border: 0 !important;
  background: transparent !important;
  padding: .2rem 0 !important;
  box-shadow: none !important;
  font-size: 1.15rem !important;
  font-weight: 800 !important;
  color: #1c120d !important;
  justify-content: flex-start !important;
}
.st-key-brand_home_btn button:hover {
  background: transparent !important;
  color: #c2410c !important;
  transform: none !important;
}
.st-key-nav_page [role="radiogroup"] {
  display: flex;
  justify-content: flex-end;
  gap: .4rem;
}
.st-key-nav_page [role="radiogroup"] label {
  padding: .38rem 1rem;
  border: 1.5px solid #e7d8ca;
  border-radius: 999px;
  background: #ffffff;
  color: #4a352b;
  font-weight: 600;
  font-size: .84rem;
  transition: all .15s ease;
}
.st-key-nav_page [role="radiogroup"] label:hover {
  border-color: #f57c00;
  color: #c2410c;
}
.st-key-nav_page [role="radiogroup"] label:has(input:checked) {
  border-color: #1c120d;
  background: #1c120d;
  color: #ffffff !important;
}
.st-key-nav_page [role="radiogroup"] label:has(input:checked) p {
  color: #ffffff !important;
}
.st-key-nav_page [role="radiogroup"] label > div:first-child { display: none; }

/* Search Bar (Beranda, Hasil, Perbandingan) */
.st-key-home_search_form, .st-key-results_search_form, .st-key-compare_search_form {
  max-width: 740px;
  margin: 0 auto;
}
.st-key-home_search_form [data-testid="stForm"],
.st-key-results_search_form [data-testid="stForm"],
.st-key-compare_search_form [data-testid="stForm"] {
  display: flex;
  align-items: center;
  gap: .75rem;
  padding: .48rem .55rem .48rem 1.25rem;
  border: 2px solid #e4d4c5;
  border-radius: 999px;
  min-height: 62px;
  background: #ffffff;
  box-shadow: 0 12px 32px rgba(28, 18, 13, .08);
  transition: border-color .18s ease, box-shadow .18s ease;
}
.st-key-home_search_form [data-testid="stForm"]:focus-within,
.st-key-results_search_form [data-testid="stForm"]:focus-within,
.st-key-compare_search_form [data-testid="stForm"]:focus-within {
  border-color: #e26700;
  box-shadow: 0 14px 36px rgba(226, 103, 0, .14);
}
.st-key-home_search_form [data-testid="stTextInput"],
.st-key-results_search_form [data-testid="stTextInput"],
.st-key-compare_search_form [data-testid="stTextInput"] {
  flex: 1;
  min-width: 0;
}
.st-key-home_search_form [data-testid="stTextInput"] label,
.st-key-results_search_form [data-testid="stTextInput"] label,
.st-key-compare_search_form [data-testid="stTextInput"] label { display: none; }
.st-key-home_search_form [data-testid="stTextInput"] input,
.st-key-results_search_form [data-testid="stTextInput"] input,
.st-key-compare_search_form [data-testid="stTextInput"] input {
  border: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
  font-size: .98rem;
  color: #1c120d;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] > button,
.st-key-results_search_form [data-testid="stFormSubmitButton"] > button,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] > button {
  border: 0;
  min-height: 2.85rem;
  padding-inline: 1.65rem;
  background: #e26700;
  color: #ffffff;
  font-weight: 700;
  box-shadow: 0 6px 16px rgba(226, 103, 0, .26);
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] > button:hover,
.st-key-results_search_form [data-testid="stFormSubmitButton"] > button:hover,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] > button:hover {
  background: #c2410c;
  color: #ffffff;
}

/* Beranda terpusat & bersih */
.ed-home-wrap {
  padding: clamp(5.5rem, 17vh, 10.5rem) 0 1.4rem;
  text-align: center;
}
.ed-home-logo {
  display: inline-flex;
  align-items: center;
  gap: .55rem;
  margin: 0 auto;
  font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
  font-size: clamp(2.8rem, 6vw, 4.3rem);
  font-weight: 800;
  letter-spacing: -.045em;
  line-height: 1;
  color: #1c120d;
}
.ed-home-dot {
  width: 14px;
  height: 14px;
  border-radius: 999px;
  background: #e26700;
  display: inline-block;
  margin-top: .45rem;
}

/* Filter & selectbox */
[data-testid="stSelectbox"] [role="combobox"] {
  border: 1.5px solid #e4d4c5;
  border-radius: 12px;
  background: #ffffff;
}
[data-testid="stSelectbox"] label p, [data-testid="stCheckbox"] label p {
  color: #4a352b;
  font-size: .8rem;
  font-weight: 600;
}

/* Header hasil pencarian rata tengah */
.ed-results-center {
  text-align: center;
  margin: 1rem auto 1.25rem;
  max-width: 780px;
}
.ed-results-center .ed-kicker {
  font-size: .72rem;
  font-weight: 700;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: #c2410c;
  margin-bottom: .25rem;
}
.ed-results-center h2 {
  font-size: clamp(1.35rem, 2.6vw, 1.85rem);
  font-weight: 800;
  margin: 0;
  color: #1c120d;
}
.ed-results-center .ed-sub {
  margin-top: .3rem;
  font-size: .86rem;
  color: #5d473a;
}
.ed-terms-center {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: .4rem;
  margin-top: .55rem;
}
.ed-term-chip {
  padding: .16rem .65rem;
  border-radius: 999px;
  background: #fff2e6;
  border: 1px solid #f4cfb0;
  color: #9a3412;
  font-size: .75rem;
  font-weight: 600;
}

/* Kartu hasil & container ber-border (hover bold & bersih) */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #ffffff;
  border: 1.5px solid #e8d9cb !important;
  border-radius: 18px !important;
  box-shadow: 0 4px 16px rgba(28, 18, 13, .04);
  transition: border-color .16s ease, box-shadow .16s ease, transform .16s ease;
}
.ed-result-card-wrap [data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: #e26700 !important;
  box-shadow: 0 12px 28px rgba(28, 18, 13, .09);
  transform: translateY(-2px);
}

/* Thumbnail foto */
.ed-thumb-box {
  width: 100%;
  aspect-ratio: 4 / 3;
  border-radius: 12px;
  overflow: hidden;
  background: linear-gradient(135deg, #fff1e4, #ffe1c7);
  border: 1px solid #efe2d5;
  position: relative;
}
.ed-thumb-box img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.ed-thumb-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: .6rem;
  text-align: center;
  color: #9a3412;
  font-family: "Plus Jakarta Sans", sans-serif;
}
.ed-thumb-fallback strong { font-size: .88rem; font-weight: 800; }
.ed-thumb-fallback span { font-size: .72rem; color: #7c6a5e; margin-top: .15rem; }

/* Isi kartu hasil */
.ed-card-title {
  font-family: "Plus Jakarta Sans", sans-serif;
  font-size: 1.04rem;
  font-weight: 750;
  color: #1c120d;
  line-height: 1.3;
  margin-bottom: .28rem;
}
.ed-card-meta {
  font-size: .79rem;
  color: #6b5649;
  margin-bottom: .4rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .35rem;
}
.ed-card-snippet {
  font-size: .86rem;
  color: #3d2c22;
  line-height: 1.5;
  margin-bottom: .45rem;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ed-card-snippet mark {
  background: #ffe3c4;
  color: #9a3412;
  padding: 0 .2rem;
  border-radius: 4px;
  font-weight: 600;
}
.ed-card-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .55rem;
  font-size: .76rem;
}
.ed-score-badge {
  padding: .14rem .55rem;
  border-radius: 999px;
  background: #f8f2ec;
  border: 1px solid #e7d8ca;
  color: #4a352b;
  font-weight: 700;
  font-size: .74rem;
}
.ed-ext-link {
  display: inline-block;
  width: 100%;
  text-align: center;
  margin-top: .35rem;
  padding: .34rem .7rem;
  border-radius: 999px;
  border: 1.5px solid #e7d8ca;
  background: #fff9f3;
  color: #9a3412 !important;
  font-size: .78rem;
  font-weight: 700;
  text-decoration: none !important;
  transition: all .15s ease;
}
.ed-ext-link:hover {
  border-color: #e26700;
  background: #e26700;
  color: #ffffff !important;
}

/* Detail event 1 layar tanpa scroll */
.ed-detail-badges {
  display: flex;
  flex-wrap: wrap;
  gap: .4rem;
  margin-bottom: .6rem;
}
.ed-detail-title {
  font-family: "Plus Jakarta Sans", sans-serif;
  font-size: clamp(1.45rem, 2.6vw, 1.95rem);
  font-weight: 800;
  line-height: 1.18;
  color: #1c120d;
  margin: 0 0 .5rem;
}
.ed-detail-meta {
  font-size: .85rem;
  font-weight: 600;
  color: #5d473a;
  margin-bottom: .85rem;
}
.ed-detail-para {
  font-size: .92rem;
  line-height: 1.62;
  color: #2f2017;
  margin: 0 0 .7rem;
}
.ed-detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
  margin: .6rem 0 1rem;
}
.ed-detail-tag {
  padding: .18rem .6rem;
  border-radius: 999px;
  background: #f8f2ec;
  border: 1px solid #e8d9cb;
  color: #5d473a;
  font-size: .74rem;
  font-weight: 600;
}
.ed-cta-primary {
  display: inline-flex;
  align-items: center;
  gap: .45rem;
  padding: .68rem 1.35rem;
  border-radius: 999px;
  background: #e26700;
  color: #ffffff !important;
  font-family: "Plus Jakarta Sans", sans-serif;
  font-size: .9rem;
  font-weight: 700;
  text-decoration: none !important;
  box-shadow: 0 8px 20px rgba(226, 103, 0, .25);
  transition: background-color .16s ease, transform .16s ease;
}
.ed-cta-primary:hover {
  background: #c2410c;
  transform: translateY(-1px);
}
.ed-hero-photo {
  width: 100%;
  aspect-ratio: 4 / 3;
  max-height: 365px;
  border-radius: 16px;
  overflow: hidden;
  border: 1.5px solid #e8d9cb;
  background: linear-gradient(135deg, #fff1e4, #ffd8b5);
  box-shadow: 0 12px 30px rgba(28, 18, 13, .08);
}
.ed-hero-photo img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

/* Kalender interaktif ala Google Calendar */
.ed-cal-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: .35rem;
  text-align: center;
  font-size: .73rem;
  font-weight: 700;
  color: #7c6a5e;
  text-transform: uppercase;
  letter-spacing: .06em;
  margin-bottom: .35rem;
}
.stApp [class*="st-key-cal_day_"] button {
  width: 100%;
  min-height: 3.15rem;
  padding: .25rem .15rem !important;
  border-radius: 12px !important;
  border: 1.5px solid #eadcd0 !important;
  background: #ffffff !important;
  color: #1c120d !important;
  font-size: .78rem !important;
  font-weight: 700 !important;
  line-height: 1.25 !important;
  white-space: pre-line !important;
}
.stApp [class*="st-key-cal_day_"] button:hover:not(:disabled) {
  border-color: #e26700 !important;
  background: #fff5eb !important;
  color: #c2410c !important;
}
.stApp [class*="st-key-cal_day_"] button:disabled {
  background: #fbf7f3 !important;
  border-color: #f2e8df !important;
  color: #baa99b !important;
  opacity: .75 !important;
}
.stApp [class*="st-key-cal_day_sel_"] button {
  border: 2px solid #c2410c !important;
  background: #fff1e2 !important;
  color: #9a3412 !important;
  box-shadow: 0 4px 12px rgba(226, 103, 0, .14) !important;
}
.stApp [class*="st-key-cal_day_today_"] button {
  border: 2px solid #1c120d !important;
}
.ed-cal-legend {
  display: flex;
  flex-wrap: wrap;
  gap: .55rem .9rem;
  margin-top: .75rem;
  font-size: .75rem;
  color: #5d473a;
  font-weight: 600;
}

/* Footer minimalis */
.ed-foot-line {
  margin-top: 2.5rem;
  padding-top: 1rem;
  border-top: 1px solid #eadcd0;
  text-align: center;
  font-size: .76rem;
  color: #7c6a5e;
}
.ed-home-foot {
  margin-top: 4rem;
  text-align: center;
  font-size: .76rem;
  color: #6b5649;
}

@media (max-width: 720px) {
  .block-container { padding: .75rem .9rem 1.8rem; }
  .st-key-nav_page [role="radiogroup"] { justify-content: flex-start; flex-wrap: wrap; }
}
"""


@st.cache_resource
def load_engine() -> SearchEngine:
    return SearchEngine()


@st.cache_data
def load_images() -> dict[str, str]:
    path = Path(__file__).parent / "data" / "images.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def _bg_data_uri() -> str:
    bg_path = Path(__file__).parent / "static" / "img" / "bg-gradient.jpg"
    if not bg_path.exists():
        return ""
    encoded = base64.b64encode(bg_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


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
        or "Indonesia"
    )


def _source_url(document: dict[str, Any]) -> str | None:
    value = document.get("url") or ""
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return value
    return None


def _clean_text_noise(text: str) -> str:
    """Bersihkan sisa tata letak Eventbanget agar cuplikan & detail tetap rapi."""
    value = (text or "").strip()
    if "Tentang Event " in value:
        value = value.split("Tentang Event ", 1)[1].strip()
    elif "| Eventbanget" in value:
        value = re.sub(r"^.*?\| Eventbanget.*?(?:Lokasi|Tiket|Kalender)\s*", "", value).strip()
    return value


def _detail_two_paragraphs(item: dict[str, Any]) -> list[str]:
    """Ringkas deskripsi/isi menjadi tepat maksimal 2 paragraf agar muat 1 layar."""
    raw_body = _clean_text_noise(item.get("body") or "")
    raw_desc = _clean_text_noise(item.get("description") or "")
    source_text = raw_body if len(raw_body) >= len(raw_desc) else raw_desc
    if not source_text:
        return ["Detail kegiatan belum tersedia pada ringkasan korpus. Silakan kunjungi situs resmi event."]

    raw_paras = [p.strip() for p in re.split(r"\n+", source_text) if len(p.strip()) >= 35]
    if len(raw_paras) >= 2:
        p1, p2 = raw_paras[0], raw_paras[1]
    else:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", source_text) if s.strip()]
        if len(sentences) <= 2:
            p1, p2 = " ".join(sentences), ""
        else:
            mid = min(3, max(1, len(sentences) // 2))
            p1 = " ".join(sentences[:mid])
            p2 = " ".join(sentences[mid : mid + 3])

    def _clip(paragraph: str, max_chars: int = 260) -> str:
        if len(paragraph) <= max_chars:
            return paragraph
        cut = paragraph[:max_chars].rsplit(" ", 1)[0].rstrip(",;:")
        return f"{cut}…"

    result = [_clip(p1, 250)]
    if p2:
        result.append(_clip(p2, 240))
    return result


def _photo_html(
    doc_id: str,
    title: str,
    category: str,
    date_label: str,
    images: dict[str, str],
    css_class: str = "ed-thumb-box",
) -> str:
    url = images.get(doc_id)
    fallback = (
        f'<div class="ed-thumb-fallback">'
        f"<strong>{_safe(category)}</strong><span>{_safe(date_label)}</span></div>"
    )
    if not url:
        return f'<div class="{css_class}">{fallback}</div>'
    escaped_fallback = html.escape(fallback, quote=True)
    return (
        f'<div class="{css_class}">'
        f'<img src="{_safe(url)}" alt="{_safe(title)}" loading="lazy" '
        f'onerror="this.parentElement.innerHTML=\'{escaped_fallback}\';" />'
        f"</div>"
    )


def _go_home() -> None:
    st.session_state["nav_page"] = "Jelajah"
    st.session_state["active_search"] = False
    st.session_state.pop("selected_doc_id", None)


def _on_nav_change() -> None:
    st.session_state.pop("selected_doc_id", None)
    if st.session_state.get("nav_page") == "Jelajah":
        st.session_state["active_search"] = False


def _open_detail(doc_id: str) -> None:
    st.session_state["selected_doc_id"] = doc_id


def _set_query(query: str, aceh_only: bool = False, sync_results: bool = False) -> None:
    st.session_state["active_query"] = query
    st.session_state["active_search"] = True
    st.session_state["active_aceh"] = aceh_only
    st.session_state["results_page"] = 1
    if sync_results:
        st.session_state["results_search_form_query"] = query
    st.session_state.pop("selected_doc_id", None)


def _render_styles(is_clean_home: bool) -> None:
    stylesheet = Path(__file__).parent / "static" / "css" / "style.css"
    css = stylesheet.read_text(encoding="utf-8")
    bg_uri = _bg_data_uri()
    if bg_uri:
        if is_clean_home:
            bg_css = (
                '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
                "background: linear-gradient(180deg, rgba(255,252,249,.08) 0%, "
                "rgba(255,252,249,.58) 52%, rgba(255,252,249,.94) 82%, #fffcf9 100%), "
                f'url("{bg_uri}") center top / cover no-repeat fixed, #fffcf9;'
                "}"
            )
        else:
            bg_css = (
                '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
                "background: linear-gradient(180deg, rgba(255,252,249,.62) 0%, "
                "rgba(255,252,249,.96) 240px, #fffcf9 420px), "
                f'url("{bg_uri}") top center / cover no-repeat fixed, #fffcf9;'
                "}"
            )
    else:
        bg_css = ""
    st.markdown(f"<style>{css}\n{CSS_OVERRIDES}\n{bg_css}</style>", unsafe_allow_html=True)


def _render_header() -> str:
    brand, nav = st.columns([1.2, 3.0], vertical_alignment="center")
    with brand:
        st.button("● EventDesk", key="brand_home_btn", on_click=_go_home)
    with nav:
        st.radio(
            "Navigasi",
            ["Jelajah", "Kalender", "Perbandingan", "Tentang"],
            horizontal=True,
            label_visibility="collapsed",
            key="nav_page",
            on_change=_on_nav_change,
        )
    return st.session_state.get("nav_page", "Jelajah")


def _render_footer(stats: dict[str, Any], is_clean_home: bool, is_detail: bool) -> None:
    if is_detail:
        return
    if is_clean_home:
        st.markdown(
            '<p class="ed-home-foot">EventDesk · Penelusuran Informasi 2026</p>',
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        f'<p class="ed-foot-line">EventDesk · {stats["total"]} dokumen budaya Indonesia · Kelompok 9</p>',
        unsafe_allow_html=True,
    )


def _render_search_form(key: str, initial_query: str = "", target: str = "search") -> None:
    input_key = f"{key}_query"
    if input_key not in st.session_state:
        st.session_state[input_key] = initial_query
    with st.form(key, clear_on_submit=False):
        query = st.text_input(
            "Cari event budaya",
            placeholder="Cari festival, konser, tari tradisional, kota, atau bulan…",
            label_visibility="collapsed",
            key=input_key,
        )
        submitted = st.form_submit_button("Cari")
    if submitted:
        if target == "compare":
            st.session_state["compare_query"] = query.strip()
        else:
            _set_query(query.strip(), sync_results=(key == "home_search_form"))
            st.rerun()


def _render_home() -> None:
    st.markdown(
        '<div class="ed-home-wrap">'
        '<div class="ed-home-logo"><span>EventDesk</span><span class="ed-home-dot"></span></div>'
        "</div>",
        unsafe_allow_html=True,
    )
    _render_search_form("home_search_form")


def _render_result_card(hit: Any, images: dict[str, str]) -> None:
    document = hit.document
    item = _decorate(document)
    doc_id = str(item.get("doc_id") or "")
    aceh = '<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else ""
    url = _source_url(item)
    snippet_clean = _clean_text_noise(hit.snippet or "")

    st.markdown('<div class="ed-result-card-wrap">', unsafe_allow_html=True)
    with st.container(border=True):
        thumb_col, body_col, action_col = st.columns([1.25, 4.15, 1.15], vertical_alignment="center")
        with thumb_col:
            st.markdown(
                _photo_html(
                    doc_id,
                    str(item.get("title") or ""),
                    str(item.get("category") or "Budaya"),
                    str(item.get("date_label") or ""),
                    images,
                ),
                unsafe_allow_html=True,
            )
        with body_col:
            st.markdown(
                f'<div class="ed-card-title">{_safe(item.get("title") or "Tanpa judul")} {aceh}</div>'
                f'<div class="ed-card-meta"><span>{_safe(item.get("date_label"))}</span><span>·</span>'
                f'<span>{_safe(_location(item))}</span><span>·</span>'
                f'<span class="cat-name"><i class="cat-dot {_category_class(item.get("category"))}"></i>'
                f'{_safe(item.get("category"))}</span><span>·</span><span>{_safe(item.get("source"))}</span></div>'
                f'<div class="ed-card-snippet">{snippet_clean}</div>'
                f'<div class="ed-card-foot">'
                f'<span class="status-pill status-{_safe(item.get("status"))}">{_safe(item.get("status_label"))}</span>'
                f'<span class="ed-score-badge">Skor {hit.score:.3f}</span></div>',
                unsafe_allow_html=True,
            )
        with action_col:
            st.button(
                "Detail →",
                key=f"result_detail_{doc_id}",
                use_container_width=True,
                on_click=_open_detail,
                args=(doc_id,),
            )
            if url:
                st.markdown(
                    f'<a class="ed-ext-link" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Situs ↗</a>',
                    unsafe_allow_html=True,
                )
    st.markdown("</div>", unsafe_allow_html=True)


def _render_search(search_engine: SearchEngine, images: dict[str, str]) -> None:
    facets = search_engine.facets()
    _render_search_form("results_search_form", initial_query=st.session_state.get("active_query", ""))

    st.markdown("<div style='height:.65rem'></div>", unsafe_allow_html=True)
    controls = st.columns([1, 1, 1, 1, 0.85], vertical_alignment="bottom")
    with controls[0]:
        algorithm = st.selectbox(
            "Algoritma",
            ["bm25", "tfidf"],
            format_func=lambda v: "Okapi BM25" if v == "bm25" else "TF-IDF Cosine",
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
            format_func=lambda v: {
                "Semua": "Semua",
                "upcoming": "Akan datang",
                "ongoing": "Sedang berlangsung",
                "past": "Telah berlangsung",
            }[v],
            key="results_status",
        )
    with controls[4]:
        aceh_only = st.checkbox("Hanya Aceh", value=st.session_state.get("active_aceh", False), key="results_aceh")

    query = st.session_state.get("active_query", "")
    page_size = 10
    page_number = st.session_state.get("results_page", 1)
    response = search_engine.search(
        query,
        algorithm=algorithm,
        top_k=page_size,
        offset=(page_number - 1) * page_size,
        category=None if category == "Semua" else category,
        province=None if province == "Semua" else province,
        status=None if status == "Semua" else status,
        aceh_only=aceh_only,
    )
    total_pages = max(1, (response.total + page_size - 1) // page_size)
    algo_name = "Okapi BM25" if algorithm == "bm25" else "TF-IDF Cosine"
    terms_html = "".join(f'<span class="ed-term-chip">{_safe(t)}</span>' for t in response.parsed.terms)
    terms_block = f'<div class="ed-terms-center">{terms_html}</div>' if terms_html else ""

    st.markdown(
        f'<div class="ed-results-center">'
        f'<p class="ed-kicker">Hasil Pencarian · {algo_name}</p>'
        f'<h2>“{_safe(query or category or "Semua Agenda")}”</h2>'
        f'<p class="ed-sub"><strong>{response.total}</strong> kegiatan ditemukan dalam {response.elapsed_ms:.1f} ms</p>'
        f"{terms_block}</div>",
        unsafe_allow_html=True,
    )

    if not response.hits:
        st.info("Tidak ada event yang cocok. Coba kata kunci lebih umum atau ubah filter.")
        return

    for hit in response.hits:
        _render_result_card(hit, images)

    if total_pages > 1:
        _, prev_col, info_col, next_col, _ = st.columns([1.2, 1, 1, 1, 1.2], vertical_alignment="center")
        with prev_col:
            if st.button("← Sebelumnya", disabled=page_number <= 1, key="results_previous", use_container_width=True):
                st.session_state["results_page"] = page_number - 1
                st.rerun()
        with info_col:
            st.markdown(
                f'<p style="text-align:center;font-size:.82rem;font-weight:600;color:#5d473a;margin:0;">'
                f"Halaman {page_number} / {total_pages}</p>",
                unsafe_allow_html=True,
            )
        with next_col:
            if st.button("Berikutnya →", disabled=page_number >= total_pages, key="results_next", use_container_width=True):
                st.session_state["results_page"] = page_number + 1
                st.rerun()


def _events_by_day_for_month(
    documents: list[dict[str, Any]], year: int, month: int, aceh_only: bool
) -> dict[date, list[dict[str, Any]]]:
    month_start = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    month_end = date(year, month, last_day)
    by_day: dict[date, list[dict[str, Any]]] = {}

    for doc in documents:
        if aceh_only and not doc.get("is_aceh"):
            continue
        start = _as_date(doc.get("event_start"))
        end = _as_date(doc.get("event_end")) or start
        if not start or not end:
            continue
        if end < month_start or start > month_end:
            continue
        cur = max(start, month_start)
        stop = min(end, month_end)
        # Batasi multi-bulan agar kalender tetap informatif pada hari mulai & aktifnya
        span = (stop - cur).days
        if span > 14:
            if start >= month_start:
                by_day.setdefault(start, []).append(doc)
            continue
        while cur <= stop:
            by_day.setdefault(cur, []).append(doc)
            cur += timedelta(days=1)

    for day_docs in by_day.values():
        day_docs.sort(key=lambda d: (0 if d.get("is_aceh") else 1, d.get("title") or ""))
    return by_day


def _render_calendar(search_engine: SearchEngine, images: dict[str, str]) -> None:
    if "cal_month_idx" not in st.session_state:
        st.session_state["cal_month_idx"] = CORPUS_MONTHS.index((2026, 12))

    idx = st.session_state["cal_month_idx"]
    year, month = CORPUS_MONTHS[idx]

    top_left, top_mid, top_right = st.columns([1.2, 2.2, 1.1], vertical_alignment="center")
    with top_left:
        c_prev, c_next = st.columns(2)
        with c_prev:
            if st.button("‹ Bulan lalu", disabled=idx <= 0, key="cal_prev", use_container_width=True):
                st.session_state["cal_month_idx"] = idx - 1
                st.session_state.pop("cal_selected_date", None)
                st.rerun()
        with c_next:
            if st.button("Berikutnya ›", disabled=idx >= len(CORPUS_MONTHS) - 1, key="cal_next", use_container_width=True):
                st.session_state["cal_month_idx"] = idx + 1
                st.session_state.pop("cal_selected_date", None)
                st.rerun()
    with top_mid:
        st.markdown(
            f'<h2 style="text-align:center;margin:0;font-size:1.55rem;font-weight:800;">'
            f'{MONTH_LONG[month]} {year}</h2>',
            unsafe_allow_html=True,
        )
    with top_right:
        aceh_only = st.checkbox("Khusus Aceh", key="cal_aceh_only")

    by_day = _events_by_day_for_month(search_engine.documents, year, month, aceh_only)
    selected_date: date | None = st.session_state.get("cal_selected_date")
    if not selected_date or selected_date.year != year or selected_date.month != month:
        if TODAY.year == year and TODAY.month == month and TODAY in by_day:
            selected_date = TODAY
        elif by_day:
            selected_date = sorted(by_day)[0]
        else:
            selected_date = date(year, month, 1)
        st.session_state["cal_selected_date"] = selected_date

    cal_col, list_col = st.columns([1.18, 1.0], gap="large")
    with cal_col:
        with st.container(border=True):
            st.markdown(
                '<div class="ed-cal-weekdays">'
                + "".join(f"<span>{d}</span>" for d in DAY_NAMES_ID)
                + "</div>",
                unsafe_allow_html=True,
            )
            weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
            for week in weeks:
                cols = st.columns(7)
                for col, day_obj in zip(cols, week):
                    with col:
                        if day_obj.month != month:
                            st.markdown('<div style="height:3.15rem;"></div>', unsafe_allow_html=True)
                            continue
                        day_events = by_day.get(day_obj, [])
                        seen_dots: list[str] = []
                        for ev in day_events:
                            dot = CATEGORY_DOT.get(str(ev.get("category") or "Budaya"), ("🟤", "#9a3412"))[0]
                            if dot not in seen_dots:
                                seen_dots.append(dot)
                        dots_line = "".join(seen_dots[:3]) if seen_dots else "·"
                        label = f"{day_obj.day}\n{dots_line}"
                        prefix = "cal_day_sel_" if day_obj == selected_date else ("cal_day_today_" if day_obj == TODAY else "cal_day_")
                        if st.button(
                            label,
                            key=f"{prefix}{day_obj.isoformat()}",
                            disabled=not day_events,
                            use_container_width=True,
                        ):
                            st.session_state["cal_selected_date"] = day_obj
                            st.rerun()

            st.markdown(
                '<div class="ed-cal-legend">'
                "<span>🟠 Musik</span><span>🟡 Festival</span><span>🔴 Tari</span>"
                "<span>🟣 Teater</span><span>🟢 Kuliner/Workshop</span><span>🔵 Pameran/Film</span><span>🟤 Budaya</span>"
                "</div>",
                unsafe_allow_html=True,
            )

    with list_col:
        day_events = by_day.get(selected_date, [])
        day_heading = f"{WEEKDAY_LONG_ID[selected_date.weekday()]}, {selected_date.day} {MONTH_LONG[selected_date.month]} {selected_date.year}"
        with st.container(border=True):
            st.markdown(
                f'<p style="font-size:.72rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#c2410c;margin:0;">Agenda Tanggal</p>'
                f'<h3 style="margin:.15rem 0 .25rem;font-size:1.25rem;">{day_heading}</h3>'
                f'<p style="font-size:.82rem;color:#6b5649;margin:0 0 .85rem;">{len(day_events)} event dijadwalkan</p>',
                unsafe_allow_html=True,
            )
            if not day_events:
                st.info("Tidak ada event tercatat pada tanggal ini.")
            for ev in day_events[:6]:
                item = _decorate(ev)
                doc_id = str(item.get("doc_id") or "")
                url = _source_url(item)
                with st.container(border=True):
                    c_img, c_txt, c_btn = st.columns([1.05, 2.7, 1.0], vertical_alignment="center")
                    with c_img:
                        st.markdown(
                            _photo_html(doc_id, str(item.get("title") or ""), str(item.get("category") or ""), str(item.get("date_label") or ""), images),
                            unsafe_allow_html=True,
                        )
                    with c_txt:
                        aceh_badge = '<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else ""
                        st.markdown(
                            f'<div style="font-weight:700;font-size:.92rem;color:#1c120d;line-height:1.28;margin-bottom:.2rem;">'
                            f'{_safe(item.get("title"))} {aceh_badge}</div>'
                            f'<div style="font-size:.76rem;color:#6b5649;">{_safe(_location(item))} · {_safe(item.get("category"))}</div>',
                            unsafe_allow_html=True,
                        )
                    with c_btn:
                        st.button("Detail", key=f"cal_detail_{doc_id}", use_container_width=True, on_click=_open_detail, args=(doc_id,))
                        if url:
                            st.markdown(f'<a class="ed-ext-link" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Situs ↗</a>', unsafe_allow_html=True)


def _render_detail(document: dict[str, Any], images: dict[str, str]) -> None:
    item = _decorate(document)
    doc_id = str(item.get("doc_id") or "")
    status = _safe(item.get("status"))
    category = _safe(item.get("category") or "Budaya")
    url = _source_url(item)
    paragraphs = _detail_two_paragraphs(item)

    top_back, top_src = st.columns([1, 3], vertical_alignment="center")
    with top_back:
        if st.button("← Kembali", key="detail_back"):
            st.session_state.pop("selected_doc_id", None)
            st.rerun()
    with top_src:
        st.markdown(
            f'<p style="text-align:right;font-size:.8rem;color:#6b5649;margin:0;">Sumber: <strong>{_safe(item.get("source"))}</strong></p>',
            unsafe_allow_html=True,
        )

    badges = (
        f'<span class="cat-pill {_category_class(category)}">{category}</span>'
        + ('<span class="pill pill-aceh">Aceh</span>' if item.get("is_aceh") else "")
        + f'<span class="status-pill status-{status}">{_safe(item.get("status_label"))}</span>'
    )
    paras_html = "".join(f'<p class="ed-detail-para">{_safe(p)}</p>' for p in paragraphs)
    tags_html = "".join(f'<span class="ed-detail-tag">{_safe(t)}</span>' for t in (item.get("tags") or [])[:4])
    cta_html = (
        f'<a class="ed-cta-primary" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Buka Situs Event ↗</a>'
        if url
        else '<span class="ed-score-badge">URL sumber tidak tersedia</span>'
    )

    with st.container(border=True):
        left_col, right_col = st.columns([1.32, 1.0], gap="large", vertical_alignment="center")
        with left_col:
            st.markdown(
                f'<div class="ed-detail-badges">{badges}</div>'
                f'<h1 class="ed-detail-title">{_safe(item.get("title"))}</h1>'
                f'<p class="ed-detail-meta">{_safe(item.get("date_label"))} &nbsp;·&nbsp; {_safe(_location(item))} &nbsp;·&nbsp; {_safe(item.get("source"))}</p>'
                f"{paras_html}"
                f'<div class="ed-detail-tags">{tags_html}</div>'
                f"<div>{cta_html}</div>",
                unsafe_allow_html=True,
            )
        with right_col:
            st.markdown(
                _photo_html(
                    doc_id,
                    str(item.get("title") or ""),
                    str(item.get("category") or "Budaya"),
                    str(item.get("date_label") or ""),
                    images,
                    css_class="ed-hero-photo",
                ),
                unsafe_allow_html=True,
            )


def _render_evaluation() -> None:
    st.markdown(
        '<div class="ed-results-center" style="margin-top:2rem;">'
        '<p class="ed-kicker">Evaluasi Benchmark</p>'
        "<h2>Ukuran Relevansi (BM25 vs TF-IDF)</h2></div>",
        unsafe_allow_html=True,
    )
    evaluation_path = Path(EVALUATION_PATH)
    if not evaluation_path.exists():
        st.warning("Evaluasi belum dijalankan (`python scripts/evaluate.py`).")
        return

    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    summary = evaluation["summary"]
    k_choice = st.radio("Cutoff Metrik", ["k = 5", "k = 10"], horizontal=True, key="eval_cutoff")
    suffix = "5" if k_choice == "k = 5" else "10"
    metric_names = [("map", "MAP"), (f"p@{suffix}", f"P@{suffix}"), (f"r@{suffix}", f"R@{suffix}"), (f"f1@{suffix}", f"F1@{suffix}")]

    cards = []
    for key, label in metric_names:
        cards.append(
            f'<div class="eval-card"><p class="eval-label">{label}</p>'
            f'<div class="eval-row"><span class="eval-algo algo-bm25">BM25</span><strong>{summary["bm25"][key]:.3f}</strong></div>'
            f'<div class="eval-row"><span class="eval-algo algo-tfidf">TF-IDF</span><strong>{summary["tfidf"][key]:.3f}</strong></div></div>'
        )
    st.markdown(f'<div class="eval-cards">{"".join(cards)}</div>', unsafe_allow_html=True)

    rows = [
        {
            "Query": row["query"],
            "Rel.": row["relevant_total"],
            "AP BM25": row["bm25"]["ap"],
            "AP TF-IDF": row["tfidf"]["ap"],
            f"P@{suffix} BM25": row["bm25"][f"p@{suffix}"],
            f"P@{suffix} TF-IDF": row["tfidf"][f"p@{suffix}"],
            f"R@{suffix} BM25": row["bm25"][f"r@{suffix}"],
            f"R@{suffix} TF-IDF": row["tfidf"][f"r@{suffix}"],
        }
        for row in evaluation.get("queries", [])
    ]
    st.dataframe(rows, hide_index=True, use_container_width=True)
    qrels_count = len(json.loads(Path(QRELS_PATH).read_text(encoding="utf-8")).get("queries") or []) if Path(QRELS_PATH).exists() else 0
    st.caption(f"Dihitung pada {qrels_count} query · korpus {evaluation.get('corpus_size', 0)} dokumen.")


def _render_comparison(search_engine: SearchEngine) -> None:
    st.markdown(
        '<div class="ed-results-center" style="margin-top:.5rem;">'
        '<p class="ed-kicker">Laboratorium Pencarian</p>'
        "<h2>Perbandingan Okapi BM25 vs TF-IDF Cosine</h2></div>",
        unsafe_allow_html=True,
    )
    _render_search_form("compare_search_form", initial_query=st.session_state.get("compare_query", ""), target="compare")

    st.markdown("<div style='height:.65rem'></div>", unsafe_allow_html=True)
    presets = [
        ("Musik", "event yang banyak agenda musik nya"),
        ("Tari Aceh", "festival tari tradisional aceh"),
        ("Pameran seni", "pameran seni desember 2026"),
    ]
    c_cols = st.columns([1, 1, 1, 1.3, 0.9], vertical_alignment="bottom")
    for col, (label, q_val) in zip(c_cols[:3], presets):
        with col:
            st.button(
                label,
                key=f"compare_preset_{label}",
                use_container_width=True,
                on_click=lambda v=q_val: st.session_state.update(
                    compare_query=v, compare_search_form_query=v
                ),
            )
    with c_cols[3]:
        category = st.selectbox("Kategori", ["Semua", *search_engine.facets()["categories"]], key="compare_category")
    with c_cols[4]:
        aceh_only = st.checkbox("Hanya Aceh", key="compare_aceh")

    query = st.session_state.get("compare_query", "")
    if query:
        responses = search_engine.compare(query, top_k=8, category=None if category == "Semua" else category, aceh_only=aceh_only)
        bm25_ids = {hit.document["doc_id"] for hit in responses["bm25"].hits}
        tfidf_ids = {hit.document["doc_id"] for hit in responses["tfidf"].hits}
        union, shared = bm25_ids | tfidf_ids, bm25_ids & tfidf_ids
        percent = 100 * len(shared) / len(union) if union else 0
        st.markdown(
            f'<div class="overlap-card"><div class="overlap-numbers"><strong>{len(shared)} / {len(union)}</strong>'
            f'<span>dokumen unik sama di 8 teratas ({percent:.1f}%)</span></div>'
            f'<div class="overlap-bar"><span class="bar-same" style="width:{percent:.1f}%"></span></div>'
            f'<div class="overlap-legend"><span>{len(shared)} sama</span>'
            f'<span>{len(bm25_ids - shared)} hanya BM25</span><span>{len(tfidf_ids - shared)} hanya TF-IDF</span></div></div>',
            unsafe_allow_html=True,
        )
        left, right = st.columns(2, gap="medium")
        for col, algorithm, label in ((left, "bm25", "Okapi BM25"), (right, "tfidf", "TF-IDF Cosine")):
            with col:
                response = responses[algorithm]
                with st.container(border=True):
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.6rem;">'
                        f'<h3 style="margin:0;">{label}</h3>'
                        f'<span class="ed-score-badge">{"k1=1.5 · b=0.75" if algorithm == "bm25" else "cosine · tf·idf"} · {response.elapsed_ms:.1f} ms</span></div>',
                        unsafe_allow_html=True,
                    )
                    if not response.hits:
                        st.info("Tidak ada hasil.")
                    for rank, hit in enumerate(response.hits, start=1):
                        item = _decorate(hit.document)
                        doc_id = str(item.get("doc_id") or "")
                        r_txt, r_btn = st.columns([3.8, 1.1], vertical_alignment="center")
                        with r_txt:
                            st.markdown(
                                f'<div style="padding:.35rem 0;border-bottom:1px solid #f2e8df;">'
                                f'<strong style="font-size:.86rem;color:#1c120d;">#{rank} {_safe(item.get("title"))}</strong><br>'
                                f'<span style="font-size:.75rem;color:#6b5649;">{_safe(item.get("date_label"))} · {_safe(_location(item))} · Skor {hit.score:.3f}</span></div>',
                                unsafe_allow_html=True,
                            )
                        with r_btn:
                            st.button("Detail", key=f"cmp_{algorithm}_{doc_id}", use_container_width=True, on_click=_open_detail, args=(doc_id,))

    _render_evaluation()


def _render_about(search_engine: SearchEngine, stats: dict[str, Any]) -> None:
    meta = search_engine.meta
    st.markdown(
        '<div class="ed-results-center" style="margin-top:.5rem;">'
        '<p class="ed-kicker">Tentang EventDesk</p>'
        "<h2>Mesin Pencari Agenda Budaya Indonesia</h2>"
        '<p class="ed-sub">Proyek Mata Kuliah Penelusuran Informasi 2026 · Kelompok 9</p></div>',
        unsafe_allow_html=True,
    )
    metrics = [
        (stats["total"], "dokumen", "1 halaman = 1 dokumen"),
        (stats["aceh"], "dokumen Aceh", "kurasi wilayah Aceh"),
        (len(stats["sources"]), "sumber", "pemerintah, media, portal event"),
        (meta.get("vocabulary", "—"), "istilah indeks", "setelah stemming Sastrawi"),
    ]
    st.markdown(
        '<div class="about-stats">'
        + "".join(
            f'<div class="metric-card"><strong>{_safe(v)}</strong><span>{_safe(l)}</span><p>{_safe(n)}</p></div>'
            for v, l, n in metrics
        )
        + "</div>",
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown(
                f"### Konfigurasi Retrieval\n"
                f"- **Algoritma:** Okapi BM25 (`k1={meta.get('k1')}`, `b={meta.get('b')}`) & TF-IDF Cosine\n"
                f"- **Preprocessing:** Cleaning, case folding, tokenisasi, stopword removal, stemming Sastrawi\n"
                f"- **Rata-rata panjang dokumen:** {float(meta.get('avgdl', 0)):.1f} token\n"
                f"- **Rentang korpus:** 1 Sep 2026 – 31 Mar 2027"
            )
    with c2:
        with st.container(border=True):
            st.markdown(
                "### Kelompok 9\n"
                "- **Dhivanissa Putri Mela** — Crawling & kurasi korpus\n"
                "- **Niswatul 'Azimah** — Preprocessing, indeks, TF-IDF/BM25, evaluasi\n"
                "- **Ahmad Zikri Pasya** — Antarmuka, visualisasi, laporan"
            )


def main() -> None:
    st.set_page_config(page_title="EventDesk — Mesin Pencari Agenda Budaya", page_icon="🎭", layout="wide")
    search_engine = load_engine()
    images = load_images()
    stats = corpus_stats(search_engine.documents)
    page = _render_header()

    selected_id = st.session_state.get("selected_doc_id")
    is_detail = bool(selected_id)
    is_clean_home = not is_detail and page == "Jelajah" and not st.session_state.get("active_search")
    _render_styles(is_clean_home)

    if selected_id:
        document = next((item for item in search_engine.documents if item.get("doc_id") == selected_id), None)
        if document is None:
            st.session_state.pop("selected_doc_id", None)
            st.error("Dokumen tidak ditemukan di indeks.")
        else:
            _render_detail(document, images)
    elif page == "Jelajah":
        if st.session_state.get("active_search"):
            _render_search(search_engine, images)
        else:
            _render_home()
    elif page == "Kalender":
        _render_calendar(search_engine, images)
    elif page == "Perbandingan":
        _render_comparison(search_engine)
    else:
        _render_about(search_engine, stats)

    _render_footer(stats, is_clean_home, is_detail)


if __name__ == "__main__":
    main()
