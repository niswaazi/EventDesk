"""Antarmuka Streamlit EventDesk — Inter, palet Diwali bold, rail kiri, kalender terpadu."""

from __future__ import annotations

import calendar
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import streamlit as st

from app import MONTH_LONG, _as_date, _decorate, corpus_stats
from config import CORPUS_END, CORPUS_START, EVALUATION_PATH, QRELS_PATH, TODAY
from engine.search import SearchEngine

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

NAV_ITEMS: list[tuple[str, str, str]] = [
    ("Jelajah", "Cari", ":material/search:"),
    ("Kalender", "Kalender", ":material/calendar_month:"),
    ("Perbandingan", "Bandingkan", ":material/compare_arrows:"),
    ("Tentang", "Tentang", ":material/info:"),
]


DESIGN_SYSTEM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  color-scheme: light !important;
  --ink: #2B0A00;
  --rust: #7A1F0B;
  --orange: #D9480F;
  --amber: #F4A300;
  --cream: #FFE8A3;
  --canvas: #FFFBF5;
  --surface: #FFFFFF;
  --line: #EEDFD3;
}

/* Sembunyikan header & chrome bawaan Streamlit */
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu,
[data-testid="stSidebar"], footer,
[data-testid="stHeader"], header.stAppHeader {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  pointer-events: none !important;
}

/* Latar belakang polos hangat dengan hint oranye halus (bukan pucat/ramai) */
[data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:
    radial-gradient(680px 420px at 56% 18%, rgba(244, 163, 0, .14), transparent 70%),
    radial-gradient(540px 360px at 88% 8%, rgba(217, 72, 15, .09), transparent 72%),
    #FFFBF5 !important;
  color: #2B0A00 !important;
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
}

.block-container {
  max-width: 1200px;
  padding: 1.35rem 1.75rem 1.5rem !important;
}

html, body, [class*="css"], .stApp, .stMarkdown, button, input, select, textarea {
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
}

h1, h2, h3, h4 {
  color: #2B0A00 !important;
  font-weight: 800 !important;
  letter-spacing: -.03em !important;
  text-wrap: balance;
}
p { color: #4A2518; }

.tabular { font-variant-numeric: tabular-nums; }

/* Paksa semua input & selectbox selalu terang dan kontras tinggi */
[data-testid="stTextInput"] input,
[data-testid="stTextInput"] > div,
[data-testid="stTextInput"] > div > div,
[data-baseweb="input"],
[data-baseweb="base-input"] {
  background-color: #FFFFFF !important;
  color: #2B0A00 !important;
  -webkit-text-fill-color: #2B0A00 !important;
}
[data-testid="stTextInput"] input::placeholder {
  color: #8F7568 !important;
  -webkit-text-fill-color: #8F7568 !important;
  opacity: 1 !important;
}
[data-baseweb="select"] > div {
  background-color: #FFFFFF !important;
  color: #2B0A00 !important;
  border: 1.5px solid #E8D5C5 !important;
  border-radius: 12px !important;
}
[data-baseweb="select"] svg { fill: #7A1F0B !important; color: #7A1F0B !important; }
[data-testid="stSelectbox"] label p, [data-testid="stCheckbox"] label p {
  color: #7A1F0B !important;
  font-size: .78rem !important;
  font-weight: 600 !important;
}
[data-testid="stAlert"] {
  background-color: #FFF4DC !important;
  color: #2B0A00 !important;
  border: 1.5px solid #F4A300 !important;
  border-radius: 14px !important;
}
[data-testid="stAlert"] p { color: #2B0A00 !important; }

/* Tombol umum */
.stButton > button {
  min-height: 2.35rem;
  border: 1.5px solid #E8D5C5;
  border-radius: 12px;
  background: #FFFFFF;
  color: #2B0A00;
  font-size: .84rem;
  font-weight: 600;
  transition: border-color .15s ease, background-color .15s ease, color .15s ease, transform .15s ease, box-shadow .15s ease;
}
.stButton > button p { color: inherit !important; font-weight: 600 !important; }
.stButton > button:hover {
  border-color: #D9480F;
  background: #FFF6EB;
  color: #D9480F;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(43, 10, 0, .07);
}

/* ==========================================================================
   Left Vertical Navigation Rail (outer 24px, padding 8px -> inner 16px)
   ========================================================================== */
.st-key-left_nav_rail {
  position: sticky;
  top: 1.35rem;
  background: #2B0A00 !important;
  border-radius: 24px !important;
  padding: 10px 8px !important;
  box-shadow: 0 16px 36px rgba(43, 10, 0, .16) !important;
  border: 1px solid #4A1809 !important;
}
.st-key-left_nav_rail [data-testid="stVerticalBlock"] {
  gap: .35rem !important;
}
.st-key-left_nav_rail .ed-rail-brand {
  padding: .35rem .55rem .55rem;
  margin-bottom: .15rem;
  border-bottom: 1px solid rgba(255, 232, 163, .16);
  font-size: .92rem;
  font-weight: 800;
  letter-spacing: -.03em;
  color: #FFE8A3;
  text-align: center;
}
.stApp [class*="st-key-nav_active_"] button {
  width: 100% !important;
  justify-content: flex-start !important;
  border: 0 !important;
  border-radius: 16px !important;
  background: #D9480F !important;
  color: #FFFFFF !important;
  min-height: 2.6rem !important;
  padding: .4rem .8rem !important;
  font-size: .86rem !important;
  font-weight: 700 !important;
  box-shadow: 0 6px 16px rgba(217, 72, 15, .36) !important;
}
.stApp [class*="st-key-nav_active_"] button:hover {
  background: #E8591C !important;
  color: #FFFFFF !important;
  transform: none !important;
}
.stApp [class*="st-key-nav_idle_"] button {
  width: 100% !important;
  justify-content: flex-start !important;
  border: 0 !important;
  border-radius: 16px !important;
  background: transparent !important;
  color: #FFE8A3 !important;
  min-height: 2.6rem !important;
  padding: .4rem .8rem !important;
  font-size: .86rem !important;
  font-weight: 600 !important;
  box-shadow: none !important;
}
.stApp [class*="st-key-nav_idle_"] button:hover {
  background: rgba(255, 232, 163, .12) !important;
  color: #FFFFFF !important;
  transform: none !important;
}

/* ==========================================================================
   Beranda: Wordmark EventDesk Animasi Gradient + Search Pill Glow Oranye
   ========================================================================== */
@keyframes edGradientFlow {
  0%   { background-position: 0% 50%; }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}
.ed-home-stage {
  padding: clamp(6rem, 22vh, 11.5rem) 0 1.45rem;
  text-align: center;
}
.ed-wordmark {
  margin: 0;
  display: inline-block;
  font-family: 'Inter', system-ui, sans-serif;
  font-size: clamp(3.3rem, 7.2vw, 5.1rem);
  font-weight: 800;
  letter-spacing: -.05em;
  line-height: 1;
  background: linear-gradient(110deg, #2B0A00 0%, #7A1F0B 26%, #D9480F 52%, #F4A300 76%, #7A1F0B 100%);
  background-size: 240% 240%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: edGradientFlow 6.5s ease-in-out infinite;
}

/* Search Pill (Beranda, Hasil, Perbandingan) */
.st-key-home_search_form, .st-key-results_search_form, .st-key-compare_search_form {
  max-width: 680px;
  margin: 0 auto;
}
.st-key-home_search_form [data-testid="stForm"] {
  padding: .42rem .48rem .42rem 1.25rem !important;
  border: 1.5px solid rgba(217, 72, 15, .32) !important;
  border-radius: 999px !important;
  background: #FFFFFF !important;
  box-shadow:
    0 14px 40px rgba(217, 72, 15, .20),
    0 4px 14px rgba(43, 10, 0, .06) !important;
  transition: border-color .18s ease, box-shadow .18s ease;
}
.st-key-home_search_form [data-testid="stForm"]:focus-within {
  border-color: #D9480F !important;
  box-shadow:
    0 18px 46px rgba(217, 72, 15, .30),
    0 6px 18px rgba(244, 163, 0, .20) !important;
}
.st-key-results_search_form [data-testid="stForm"],
.st-key-compare_search_form [data-testid="stForm"] {
  padding: .38rem .45rem .38rem 1.15rem !important;
  border: 1.5px solid #E8D5C5 !important;
  border-radius: 999px !important;
  background: #FFFFFF !important;
  box-shadow: 0 8px 24px rgba(43, 10, 0, .06) !important;
}
.st-key-results_search_form [data-testid="stForm"]:focus-within,
.st-key-compare_search_form [data-testid="stForm"]:focus-within {
  border-color: #D9480F !important;
  box-shadow: 0 10px 28px rgba(217, 72, 15, .16) !important;
}
.st-key-home_search_form [data-testid="stTextInput"] label,
.st-key-results_search_form [data-testid="stTextInput"] label,
.st-key-compare_search_form [data-testid="stTextInput"] label { display: none !important; }
.st-key-home_search_form [data-testid="stTextInput"] > div,
.st-key-results_search_form [data-testid="stTextInput"] > div,
.st-key-compare_search_form [data-testid="stTextInput"] > div,
.st-key-home_search_form [data-testid="stTextInput"] > div > div,
.st-key-results_search_form [data-testid="stTextInput"] > div > div,
.st-key-compare_search_form [data-testid="stTextInput"] > div > div {
  border: 0 !important;
  box-shadow: none !important;
  background: #FFFFFF !important;
}
.st-key-home_search_form [data-testid="stTextInput"] input,
.st-key-results_search_form [data-testid="stTextInput"] input,
.st-key-compare_search_form [data-testid="stTextInput"] input {
  border: 0 !important;
  box-shadow: none !important;
  background: #FFFFFF !important;
  font-size: .98rem !important;
  font-weight: 500 !important;
  color: #2B0A00 !important;
  padding: .35rem .25rem !important;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] button,
.st-key-results_search_form [data-testid="stFormSubmitButton"] button,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] button {
  width: 100% !important;
  border: 0 !important;
  min-height: 2.75rem !important;
  border-radius: 999px !important;
  background: #D9480F !important;
  color: #FFFFFF !important;
  font-weight: 700 !important;
  box-shadow: 0 6px 16px rgba(217, 72, 15, .28) !important;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] button:hover,
.st-key-results_search_form [data-testid="stFormSubmitButton"] button:hover,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] button:hover {
  background: #7A1F0B !important;
  color: #FFFFFF !important;
}

/* ==========================================================================
   Container Kartu & Hasil Pencarian (Inner radius = outer 20px - padding 12px = 8..10px)
   ========================================================================== */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF !important;
  border: 1.5px solid #EAD8C9 !important;
  border-radius: 20px !important;
  box-shadow: 0 4px 16px rgba(43, 10, 0, .04);
  transition: border-color .15s ease, box-shadow .15s ease, transform .15s ease;
}
.ed-result-card [data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: #D9480F !important;
  box-shadow: 0 10px 26px rgba(43, 10, 0, .09);
  transform: translateY(-2px);
}

.ed-search-heading {
  text-align: center;
  margin: .9rem auto 1.1rem;
  font-size: clamp(1.3rem, 2.2vw, 1.7rem);
  font-weight: 800;
  color: #2B0A00;
}

.ed-thumb {
  width: 100%;
  aspect-ratio: 16 / 10;
  border-radius: 10px;
  overflow: hidden;
  background: #FFF6EB;
  border: 1px solid #F0E1D3;
}
.ed-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}
.ed-thumb-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: .5rem;
  text-align: center;
  color: #7A1F0B;
}
.ed-thumb-fallback strong { font-size: .84rem; font-weight: 700; }
.ed-thumb-fallback span { font-size: .72rem; color: #8F7568; margin-top: .15rem; }

.ed-card-title {
  font-size: 1.02rem;
  font-weight: 700;
  color: #2B0A00;
  line-height: 1.3;
  margin-bottom: .25rem;
}
.ed-card-meta {
  font-size: .79rem;
  color: #7A1F0B;
  font-weight: 500;
  margin-bottom: .38rem;
  font-variant-numeric: tabular-nums;
}
.ed-card-snippet {
  font-size: .86rem;
  color: #3D2016;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ed-ext-link {
  display: block;
  width: 100%;
  text-align: center;
  margin-top: .35rem;
  padding: .38rem .65rem;
  border-radius: 10px;
  border: 1.5px solid #E8D5C5;
  background: #FFFBF5;
  color: #7A1F0B !important;
  font-size: .8rem;
  font-weight: 700;
  text-decoration: none !important;
  transition: all .15s ease;
}
.ed-ext-link:hover {
  border-color: #D9480F;
  background: #D9480F;
  color: #FFFFFF !important;
}

/* ==========================================================================
   Detail Event 1 Layar
   ========================================================================== */
.ed-detail-cat {
  display: inline-block;
  padding: .2rem .7rem;
  border-radius: 999px;
  background: #FFE8A3;
  color: #2B0A00;
  font-size: .76rem;
  font-weight: 700;
  margin-bottom: .55rem;
}
.ed-detail-title {
  font-size: clamp(1.35rem, 2.3vw, 1.8rem);
  font-weight: 800;
  line-height: 1.18;
  color: #2B0A00;
  margin: 0 0 .45rem;
}
.ed-detail-meta {
  font-size: .84rem;
  font-weight: 600;
  color: #7A1F0B;
  margin-bottom: .75rem;
  font-variant-numeric: tabular-nums;
}
.ed-detail-para {
  font-size: .9rem;
  line-height: 1.6;
  color: #2B0A00;
  margin: 0 0 .65rem;
}
.ed-cta-primary {
  display: inline-flex;
  align-items: center;
  gap: .4rem;
  margin-top: .35rem;
  padding: .62rem 1.4rem;
  border-radius: 999px;
  background: #D9480F;
  color: #FFFFFF !important;
  font-size: .88rem;
  font-weight: 700;
  text-decoration: none !important;
  box-shadow: 0 8px 20px rgba(217, 72, 15, .28);
  transition: background-color .15s ease, transform .15s ease;
}
.ed-cta-primary:hover { background: #7A1F0B; transform: translateY(-1px); }
.ed-hero-photo {
  width: 100%;
  aspect-ratio: 16 / 10;
  max-height: 330px;
  border-radius: 12px;
  overflow: hidden;
  border: 1.5px solid #EAD8C9;
  background: #FFF6EB;
}
.ed-hero-photo img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

/* ==========================================================================
   Kalender: Tanpa Penanda Titik, Hanya Hari Ini Berbeda Warna, Scroll Internal
   ========================================================================== */
.ed-cal-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: .35rem;
  text-align: center;
  font-size: .74rem;
  font-weight: 700;
  color: #7A1F0B;
  text-transform: uppercase;
  letter-spacing: .05em;
  margin: .35rem 0 .45rem;
}
.stApp [class*="st-key-cal_day_"] button {
  width: 100% !important;
  min-height: 2.85rem !important;
  padding: .25rem !important;
  border-radius: 10px !important;
  border: 1.5px solid #EAD8C9 !important;
  background: #FFFFFF !important;
  color: #2B0A00 !important;
  font-size: .86rem !important;
  font-weight: 700 !important;
  font-variant-numeric: tabular-nums !important;
}
.stApp [class*="st-key-cal_day_"] button:hover:not(:disabled) {
  border-color: #D9480F !important;
  background: #FFF4DC !important;
  color: #D9480F !important;
}
.stApp [class*="st-key-cal_day_"] button:disabled {
  background: #FAF5F0 !important;
  border-color: #F2E7DD !important;
  color: #BAA698 !important;
  font-weight: 500 !important;
}
/* Hari ini warna emas hangat berbeda */
.stApp [class*="st-key-cal_day_today_"] button {
  background: #FFE8A3 !important;
  border: 2px solid #F4A300 !important;
  color: #2B0A00 !important;
}
/* Tanggal terpilih oranye tegas */
.stApp [class*="st-key-cal_day_sel_"] button {
  background: #D9480F !important;
  border: 2px solid #D9480F !important;
  color: #FFFFFF !important;
  box-shadow: 0 6px 14px rgba(217, 72, 15, .26) !important;
}

/* ==========================================================================
   Perbandingan & Evaluasi (Web Search, Tabular Nums)
   ========================================================================== */
.ed-section-title {
  text-align: center;
  font-size: clamp(1.3rem, 2.2vw, 1.75rem);
  font-weight: 800;
  color: #2B0A00;
  margin: 0 0 .9rem;
}
.ed-overlap-box {
  background: #FFFFFF;
  border: 1.5px solid #EAD8C9;
  border-radius: 16px;
  padding: .9rem 1.1rem;
  margin: .9rem 0;
  font-variant-numeric: tabular-nums;
}
.ed-overlap-bar {
  height: 8px;
  border-radius: 999px;
  background: #F4E6D8;
  overflow: hidden;
  margin: .5rem 0;
}
.ed-overlap-fill {
  display: block;
  height: 100%;
  background: #D9480F;
  border-radius: 999px;
}
.ed-metric-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: .8rem;
  margin: .75rem 0 1rem;
  font-variant-numeric: tabular-nums;
}
.ed-metric-card {
  background: #FFFFFF;
  border: 1.5px solid #EAD8C9;
  border-radius: 16px;
  padding: .85rem 1rem;
}
.ed-metric-label {
  font-size: .74rem;
  font-weight: 700;
  color: #7A1F0B;
  text-transform: uppercase;
  letter-spacing: .06em;
  margin-bottom: .45rem;
}
.ed-metric-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: .86rem;
  margin-top: .22rem;
}
.ed-metric-row strong { font-size: 1.08rem; font-weight: 800; color: #2B0A00; }

@media (max-width: 820px) {
  .block-container { padding: .85rem .95rem 1.5rem !important; }
  .ed-metric-grid { grid-template-columns: repeat(2, 1fr); }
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


def _safe(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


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


def _clean_snippet(snippet_html: str) -> str:
    plain = re.sub(r"</?mark>", "", snippet_html or "")
    return _safe(_clean_text_noise(plain))


def _detail_two_paragraphs(item: dict[str, Any]) -> list[str]:
    """Ringkas deskripsi menjadi tepat 2 paragraf kalimat utuh agar muat 1 layar."""
    raw_body = _clean_text_noise(item.get("body") or "")
    raw_desc = _clean_text_noise(item.get("description") or "")
    source_text = raw_body if len(raw_body) >= len(raw_desc) else raw_desc
    if not source_text:
        return ["Ringkasan kegiatan tidak tersedia. Buka situs resmi untuk informasi lengkap."]

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", source_text) if len(s.strip()) >= 12]
    if not sentences:
        return [source_text[:200]]

    def _build_para(start_idx: int, max_chars: int) -> tuple[str, int]:
        chosen: list[str] = []
        total = 0
        idx = start_idx
        while idx < len(sentences):
            sent = sentences[idx]
            if chosen and total + len(sent) + 1 > max_chars:
                break
            if not chosen and len(sent) > max_chars:
                cut = sent[:max_chars].rsplit(" ", 1)[0].rstrip(",;:")
                chosen.append(f"{cut}.")
                idx += 1
                break
            chosen.append(sent)
            total += len(sent) + 1
            idx += 1
            if len(chosen) >= 2:
                break
        return " ".join(chosen), idx

    p1, next_idx = _build_para(0, 195)
    result = [p1]
    if next_idx < len(sentences):
        p2, _ = _build_para(next_idx, 190)
        if p2:
            result.append(p2)
    return result


def _photo_html(
    doc_id: str,
    title: str,
    category: str,
    date_label: str,
    images: dict[str, str],
    css_class: str = "ed-thumb",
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


def _switch_tab(tab: str) -> None:
    st.session_state["nav_page"] = tab
    st.session_state.pop("selected_doc_id", None)
    if tab == "Jelajah":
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


def _render_left_rail(current: str) -> None:
    with st.container(key="left_nav_rail"):
        st.markdown('<div class="ed-rail-brand">EventDesk</div>', unsafe_allow_html=True)
        for tab_key, label, icon in NAV_ITEMS:
            prefix = "nav_active_" if current == tab_key else "nav_idle_"
            st.button(
                label,
                icon=icon,
                key=f"{prefix}{tab_key}",
                use_container_width=True,
                on_click=_switch_tab,
                args=(tab_key,),
            )


def _render_search_form(key: str, initial_query: str = "", target: str = "search") -> None:
    input_key = f"{key}_query"
    if input_key not in st.session_state:
        st.session_state[input_key] = initial_query
    with st.form(key, clear_on_submit=False):
        q_col, btn_col = st.columns([5.5, 1.25], vertical_alignment="center")
        with q_col:
            query = st.text_input(
                "Cari event budaya",
                placeholder="Cari festival, konser, tari, kota, atau bulan…",
                label_visibility="collapsed",
                key=input_key,
            )
        with btn_col:
            submitted = st.form_submit_button("Cari", icon=":material/search:", use_container_width=True)
    if submitted:
        if target == "compare":
            st.session_state["compare_query"] = query.strip()
        else:
            _set_query(query.strip(), sync_results=(key == "home_search_form"))
            st.rerun()


def _render_home() -> None:
    st.markdown(
        '<div class="ed-home-stage"><h1 class="ed-wordmark">EventDesk</h1></div>',
        unsafe_allow_html=True,
    )
    _render_search_form("home_search_form")


def _render_result_card(hit: Any, images: dict[str, str]) -> None:
    document = hit.document
    item = _decorate(document)
    doc_id = str(item.get("doc_id") or "")
    url = _source_url(item)
    snippet_clean = _clean_snippet(hit.snippet or "")

    st.markdown('<div class="ed-result-card">', unsafe_allow_html=True)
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
            score_part = f" · Skor {hit.score:.3f}" if hit.score > 0 else ""
            st.markdown(
                f'<div class="ed-card-title">{_safe(item.get("title") or "Tanpa judul")}</div>'
                f'<div class="ed-card-meta">{_safe(item.get("date_label"))} · '
                f'{_safe(_location(item))} · {_safe(item.get("category"))} · '
                f'{_safe(item.get("source"))}{score_part}</div>'
                f'<div class="ed-card-snippet">{snippet_clean}</div>',
                unsafe_allow_html=True,
            )
        with action_col:
            st.button(
                "Detail",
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
    controls = st.columns([1.05, 1, 1, 1, 0.75], vertical_alignment="bottom")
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

    query = st.session_state.get("active_query", "").strip()
    has_manual_filter = any((category != "Semua", province != "Semua", status != "Semua", aceh_only))
    page_size = 10
    page_number = st.session_state.get("results_page", 1)
    with st.spinner("Mencari…"):
        response = search_engine.search(
            query,
            algorithm=algorithm,
            top_k=page_size,
            offset=(page_number - 1) * page_size,
            category=None if category == "Semua" else category,
            province=None if province == "Semua" else province,
            status=None if status == "Semua" else status,
            aceh_only=aceh_only,
            date_from=CORPUS_START if not query and not has_manual_filter else None,
            date_to=CORPUS_END if not query and not has_manual_filter else None,
        )

    total_pages = max(1, (response.total + page_size - 1) // page_size)
    heading_text = _safe(query) if query else (_safe(category) if category != "Semua" else "Semua Agenda")
    st.markdown(f'<h2 class="ed-search-heading">{heading_text}</h2>', unsafe_allow_html=True)

    if not response.hits:
        st.info("Tidak ada agenda yang cocok dengan kata kunci atau filter tersebut.")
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
                f'<p class="tabular" style="text-align:center;font-size:.84rem;font-weight:700;color:#7A1F0B;margin:0;">'
                f"{page_number} / {total_pages}</p>",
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
        if (stop - cur).days > 14:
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

    top_left, top_mid, top_right = st.columns([1.15, 2.2, 0.9], vertical_alignment="center")
    with top_left:
        c_prev, c_next = st.columns(2)
        with c_prev:
            if st.button("‹ Lalu", disabled=idx <= 0, key="cal_prev", use_container_width=True):
                st.session_state["cal_month_idx"] = idx - 1
                st.session_state.pop("cal_selected_date", None)
                st.rerun()
        with c_next:
            if st.button("Lanjut ›", disabled=idx >= len(CORPUS_MONTHS) - 1, key="cal_next", use_container_width=True):
                st.session_state["cal_month_idx"] = idx + 1
                st.session_state.pop("cal_selected_date", None)
                st.rerun()
    with top_mid:
        st.markdown(
            f'<h2 style="text-align:center;margin:0;font-size:1.45rem;font-weight:800;">'
            f"{MONTH_LONG[month]} {year}</h2>",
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

    # Dua panel dengan tinggi IDENTIK (510px) agar sejajar sempurna & hanya isi kartu kanan yang scroll
    cal_col, list_col = st.columns([1.05, 1.05], gap="medium")
    with cal_col:
        with st.container(height=510, border=True):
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
                            st.markdown('<div style="height:2.85rem;"></div>', unsafe_allow_html=True)
                            continue
                        day_events = by_day.get(day_obj, [])
                        if day_obj == selected_date:
                            prefix = "cal_day_sel_"
                        elif day_obj == TODAY:
                            prefix = "cal_day_today_"
                        else:
                            prefix = "cal_day_"
                        if st.button(
                            str(day_obj.day),
                            key=f"{prefix}{day_obj.isoformat()}",
                            disabled=not day_events,
                            use_container_width=True,
                        ):
                            st.session_state["cal_selected_date"] = day_obj
                            st.rerun()

    with list_col:
        day_events = by_day.get(selected_date, [])
        day_heading = f"{WEEKDAY_LONG_ID[selected_date.weekday()]}, {selected_date.day} {MONTH_LONG[selected_date.month]} {selected_date.year}"
        with st.container(height=510, border=True):
            st.markdown(
                f'<h3 class="tabular" style="margin:.1rem 0 .2rem;font-size:1.18rem;color:#2B0A00;">{day_heading}</h3>'
                f'<p class="tabular" style="font-size:.8rem;color:#7A1F0B;font-weight:600;margin:0 0 .75rem;">{len(day_events)} agenda</p>',
                unsafe_allow_html=True,
            )
            if not day_events:
                st.info("Tidak ada agenda pada tanggal ini.")
            for ev in day_events:
                item = _decorate(ev)
                doc_id = str(item.get("doc_id") or "")
                url = _source_url(item)
                with st.container(border=True):
                    c_img, c_txt, c_btn = st.columns([1.05, 2.35, 1.15], vertical_alignment="center")
                    with c_img:
                        st.markdown(
                            _photo_html(
                                doc_id,
                                str(item.get("title") or ""),
                                str(item.get("category") or ""),
                                str(item.get("date_label") or ""),
                                images,
                            ),
                            unsafe_allow_html=True,
                        )
                    with c_txt:
                        st.markdown(
                            f'<div style="font-weight:700;font-size:.9rem;color:#2B0A00;line-height:1.28;margin-bottom:.18rem;">'
                            f'{_safe(item.get("title"))}</div>'
                            f'<div style="font-size:.76rem;color:#7A1F0B;">{_safe(_location(item))} · {_safe(item.get("category"))}</div>',
                            unsafe_allow_html=True,
                        )
                    with c_btn:
                        st.button(
                            "Detail",
                            key=f"cal_detail_{doc_id}",
                            use_container_width=True,
                            on_click=_open_detail,
                            args=(doc_id,),
                        )
                        if url:
                            st.markdown(
                                f'<a class="ed-ext-link" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Situs ↗</a>',
                                unsafe_allow_html=True,
                            )


def _render_detail(document: dict[str, Any], images: dict[str, str]) -> None:
    item = _decorate(document)
    doc_id = str(item.get("doc_id") or "")
    category = _safe(item.get("category") or "Budaya")
    url = _source_url(item)
    paragraphs = _detail_two_paragraphs(item)

    if st.button("← Kembali", key="detail_back"):
        st.session_state.pop("selected_doc_id", None)
        st.rerun()

    paras_html = "".join(f'<p class="ed-detail-para">{_safe(p)}</p>' for p in paragraphs)
    cta_html = (
        f'<a class="ed-cta-primary" href="{_safe(url)}" target="_blank" rel="noopener noreferrer">Buka Situs Event ↗</a>'
        if url
        else ""
    )

    with st.container(border=True):
        left_col, right_col = st.columns([1.3, 1.0], gap="large", vertical_alignment="center")
        with left_col:
            st.markdown(
                f'<span class="ed-detail-cat">{category}</span>'
                f'<h1 class="ed-detail-title">{_safe(item.get("title"))}</h1>'
                f'<p class="ed-detail-meta">{_safe(item.get("date_label"))} · {_safe(_location(item))} · {_safe(item.get("source"))}</p>'
                f"{paras_html}"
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
        '<h3 style="text-align:center;margin:1.75rem 0 .6rem;font-size:1.25rem;color:#2B0A00;">Evaluasi Kinerja Retrieval</h3>',
        unsafe_allow_html=True,
    )
    evaluation_path = Path(EVALUATION_PATH)
    if not evaluation_path.exists():
        st.warning("Data evaluasi belum tersedia (`python scripts/evaluate.py`).")
        return

    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    summary = evaluation["summary"]
    k_choice = st.radio("Batas Peringkat", ["k = 5", "k = 10"], horizontal=True, key="eval_cutoff")
    suffix = "5" if k_choice == "k = 5" else "10"
    metric_names = [("map", "MAP"), (f"p@{suffix}", f"Precision@{suffix}"), (f"r@{suffix}", f"Recall@{suffix}"), (f"f1@{suffix}", f"F1@{suffix}")]

    cards = [
        f'<div class="ed-metric-card"><div class="ed-metric-label">{label}</div>'
        f'<div class="ed-metric-row"><span>Okapi BM25</span><strong>{summary["bm25"][key]:.3f}</strong></div>'
        f'<div class="ed-metric-row"><span>TF-IDF Cosine</span><strong>{summary["tfidf"][key]:.3f}</strong></div></div>'
        for key, label in metric_names
    ]
    st.markdown(f'<div class="ed-metric-grid">{"".join(cards)}</div>', unsafe_allow_html=True)

    rows = [
        {
            "Query": row["query"],
            "Rel": row["relevant_total"],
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


def _render_comparison(search_engine: SearchEngine) -> None:
    st.markdown('<h2 class="ed-section-title">Perbandingan BM25 &amp; TF-IDF</h2>', unsafe_allow_html=True)
    _render_search_form("compare_search_form", initial_query=st.session_state.get("compare_query", ""), target="compare")

    st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
    presets = [
        ("Musik", "event yang banyak agenda musik nya"),
        ("Tari Aceh", "festival tari tradisional aceh"),
        ("Pameran Seni", "pameran seni desember 2026"),
    ]
    c_cols = st.columns([1, 1, 1, 1.3, 0.85], vertical_alignment="bottom")
    for col, (label, q_val) in zip(c_cols[:3], presets):
        with col:
            st.button(
                label,
                key=f"compare_preset_{label}",
                use_container_width=True,
                on_click=lambda v=q_val: st.session_state.update(compare_query=v, compare_search_form_query=v),
            )
    with c_cols[3]:
        category = st.selectbox("Kategori", ["Semua", *search_engine.facets()["categories"]], key="compare_category")
    with c_cols[4]:
        aceh_only = st.checkbox("Hanya Aceh", key="compare_aceh")

    query = st.session_state.get("compare_query", "").strip()
    if query:
        with st.spinner("Membandingkan peringkat…"):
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
            f'<div class="ed-overlap-box">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;">'
            f'<strong style="color:#2B0A00;">Irisan Hasil Top-8</strong>'
            f'<span style="color:#7A1F0B;font-weight:700;">{len(shared)} / {len(union)} dokumen sama ({percent:.1f}%)</span></div>'
            f'<div class="ed-overlap-bar"><span class="ed-overlap-fill" style="width:{percent:.1f}%"></span></div>'
            f'<div style="display:flex;gap:1rem;font-size:.78rem;color:#7A1F0B;font-weight:600;">'
            f'<span>Sama: {len(shared)}</span><span>Hanya BM25: {len(bm25_ids - shared)}</span>'
            f'<span>Hanya TF-IDF: {len(tfidf_ids - shared)}</span></div></div>',
            unsafe_allow_html=True,
        )
        left, right = st.columns(2, gap="medium")
        for col, algorithm, label, param_txt in (
            (left, "bm25", "Okapi BM25", "k1=1.5 · b=0.75"),
            (right, "tfidf", "TF-IDF Cosine", "l2-norm · cosine"),
        ):
            with col:
                response = responses[algorithm]
                with st.container(border=True):
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem;">'
                        f'<strong style="font-size:1.05rem;color:#2B0A00;">{label}</strong>'
                        f'<span class="tabular" style="font-size:.76rem;color:#7A1F0B;font-weight:600;">{param_txt} · {response.elapsed_ms:.1f} ms</span></div>',
                        unsafe_allow_html=True,
                    )
                    if not response.hits:
                        st.info("Tidak ada dokumen yang cocok.")
                    for rank, hit in enumerate(response.hits, start=1):
                        item = _decorate(hit.document)
                        doc_id = str(item.get("doc_id") or "")
                        r_txt, r_btn = st.columns([3.9, 1.1], vertical_alignment="center")
                        with r_txt:
                            st.markdown(
                                f'<div class="tabular" style="padding:.35rem 0;border-bottom:1px solid #F2E7DD;">'
                                f'<strong style="font-size:.86rem;color:#2B0A00;">#{rank} {_safe(item.get("title"))}</strong><br>'
                                f'<span style="font-size:.75rem;color:#7A1F0B;">{_safe(item.get("date_label"))} · {_safe(_location(item))} · Skor {hit.score:.3f}</span></div>',
                                unsafe_allow_html=True,
                            )
                        with r_btn:
                            st.button("Detail", key=f"cmp_{algorithm}_{doc_id}", use_container_width=True, on_click=_open_detail, args=(doc_id,))

    _render_evaluation()


def _render_about(search_engine: SearchEngine, stats: dict[str, Any]) -> None:
    meta = search_engine.meta
    st.markdown('<h2 class="ed-section-title">Tentang EventDesk</h2>', unsafe_allow_html=True)

    cards = [
        (stats["total"], "Dokumen Korpus"),
        (stats["aceh"], "Agenda Aceh"),
        (len(stats["sources"]), "Sumber Web"),
        (meta.get("vocabulary", "—"), "Istilah Indeks"),
    ]
    st.markdown(
        '<div class="ed-metric-grid">'
        + "".join(
            f'<div class="ed-metric-card"><div class="ed-metric-label">{_safe(l)}</div>'
            f'<div class="ed-metric-row"><strong>{_safe(v)}</strong></div></div>'
            for v, l in cards
        )
        + "</div>",
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown(
                f"### Arsitektur Mesin Pencari\n"
                f"- **Pengindeksan:** Cleaning, case folding, tokenisasi, stopword removal, stemming Sastrawi\n"
                f"- **Struktur Indeks:** Inverted index (`term → postings`, bobot judul 2×)\n"
                f"- **Algoritma Retrieval:** Okapi BM25 (`k1={meta.get('k1')}`, `b={meta.get('b')}`) & TF-IDF Cosine\n"
                f"- **Rentang Korpus:** 1 Sep 2026 – 31 Mar 2027"
            )
    with c2:
        with st.container(border=True):
            st.markdown(
                "### Tim Pengembang\n"
                "- **Niswatul 'Azimah** — Preprocessing, indeks, BM25 & TF-IDF, evaluasi\n"
                "- **Ahmad Zikri Pasya** — Antarmuka, visualisasi, laporan"
            )


def main() -> None:
    st.set_page_config(page_title="EventDesk", page_icon="🔍", layout="wide")
    st.markdown(f"<style>{DESIGN_SYSTEM_CSS}</style>", unsafe_allow_html=True)

    search_engine = load_engine()
    images = load_images()
    stats = corpus_stats(search_engine.documents)
    current = st.session_state.get("nav_page", "Jelajah")

    rail_col, main_col = st.columns([1.05, 5.45], gap="large")
    with rail_col:
        _render_left_rail(current)

    with main_col:
        selected_id = st.session_state.get("selected_doc_id")
        if selected_id:
            document = next((item for item in search_engine.documents if item.get("doc_id") == selected_id), None)
            if document is None:
                st.session_state.pop("selected_doc_id", None)
                st.error("Dokumen tidak ditemukan.")
            else:
                _render_detail(document, images)
        elif current == "Jelajah":
            if st.session_state.get("active_search"):
                _render_search(search_engine, images)
            else:
                _render_home()
        elif current == "Kalender":
            _render_calendar(search_engine, images)
        elif current == "Perbandingan":
            _render_comparison(search_engine)
        else:
            _render_about(search_engine, stats)


if __name__ == "__main__":
    main()
