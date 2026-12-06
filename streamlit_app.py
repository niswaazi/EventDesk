"""Antarmuka Streamlit EventDesk — Dark Obsidian, Orange Bold (#FF5D00), Inter."""

from __future__ import annotations

import base64
import calendar
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import streamlit as st

from app import MONTH_LONG, MONTH_SHORT, _as_date, _decorate, corpus_stats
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
  color-scheme: dark !important;
  --obsidian: #0D0101;
  --surface: #180704;
  --rust: #7A1F0B;
  --orange: #FF5D00;
  --amber: #F4A300;
  --cream: #FFE8A3;
  --white: #FFFAFA;
}

/* Sembunyikan chrome bawaan Streamlit */
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu,
[data-testid="stSidebar"], footer,
[data-testid="stHeader"], header.stAppHeader {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  pointer-events: none !important;
}

.block-container {
  max-width: 1140px;
  padding: 1.4rem 2.2rem 1.4rem !important;
}

html, body, [class*="css"], .stApp, .stMarkdown, button, input, select, textarea {
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
}

h1, h2, h3, h4 {
  color: #FFFAFA !important;
  font-weight: 800 !important;
  letter-spacing: -.035em !important;
  text-wrap: balance;
}
p { color: #E8D5C5; }
.tabular { font-variant-numeric: tabular-nums; }

/* Selectbox & Checkbox kontras tinggi pada tema gelap */
[data-baseweb="select"] > div {
  background-color: rgba(24, 7, 4, .92) !important;
  color: #FFFAFA !important;
  border: 1.5px solid rgba(255, 93, 0, .35) !important;
  border-radius: 12px !important;
}
[data-baseweb="select"] svg { fill: #FFE8A3 !important; color: #FFE8A3 !important; }
[data-testid="stSelectbox"] label p, [data-testid="stCheckbox"] label p {
  color: #FFE8A3 !important;
  font-size: .78rem !important;
  font-weight: 600 !important;
}
[data-testid="stAlert"] {
  background-color: rgba(24, 7, 4, .92) !important;
  color: #FFFAFA !important;
  border: 1.5px solid #FF5D00 !important;
  border-radius: 14px !important;
}
[data-testid="stAlert"] p { color: #FFFAFA !important; }

/* Tombol umum */
.stButton > button {
  min-height: 2.35rem;
  border: 1.5px solid rgba(255, 93, 0, .35);
  border-radius: 12px;
  background: rgba(24, 7, 4, .92);
  color: #FFFAFA;
  font-size: .84rem;
  font-weight: 600;
  transition: border-color .16s ease, background-color .16s ease, color .16s ease, transform .16s ease, box-shadow .16s ease;
}
.stButton > button p { color: inherit !important; font-weight: 600 !important; }
.stButton > button:hover {
  border-color: #FF5D00;
  background: #FF5D00;
  color: #FFFAFA;
  transform: translateY(-1px);
  box-shadow: 0 6px 18px rgba(255, 93, 0, .32);
}

/* ==========================================================================
   Floating Right Hover-Expandable Navbar (0% memakan lebar layout utama)
   ========================================================================== */
.st-key-right_hover_dock {
  position: fixed !important;
  right: 1.25rem !important;
  top: 50% !important;
  transform: translateY(-50%) !important;
  z-index: 9999 !important;
  width: 58px !important;
  overflow: hidden !important;
  background: rgba(13, 1, 1, .92) !important;
  border: 1.5px solid rgba(255, 93, 0, .38) !important;
  border-radius: 28px !important;
  padding: 8px !important;
  box-shadow: 0 18px 42px rgba(0, 0, 0, .55), 0 0 28px rgba(255, 93, 0, .20) !important;
  transition: width .24s cubic-bezier(.22, 1, .36, 1), border-color .2s ease !important;
}
.st-key-right_hover_dock:hover {
  width: 186px !important;
  border-color: #FF5D00 !important;
}
.st-key-right_hover_dock [data-testid="stVerticalBlock"] {
  gap: .35rem !important;
}
.st-key-right_hover_dock button {
  width: 100% !important;
  min-height: 2.65rem !important;
  padding: .35rem .62rem !important;
  border: 0 !important;
  border-radius: 20px !important;
  justify-content: flex-start !important;
  gap: .6rem !important;
  overflow: hidden !important;
  transition: background-color .16s ease, color .16s ease !important;
}
.st-key-right_hover_dock button p {
  opacity: 0 !important;
  max-width: 0 !important;
  overflow: hidden !important;
  white-space: nowrap !important;
  margin: 0 !important;
  transition: opacity .16s ease, max-width .24s ease !important;
}
.st-key-right_hover_dock:hover button p {
  opacity: 1 !important;
  max-width: 120px !important;
}
.stApp [class*="st-key-nav_active_"] button {
  background: #FF5D00 !important;
  color: #FFFAFA !important;
  box-shadow: 0 6px 18px rgba(255, 93, 0, .42) !important;
}
.stApp [class*="st-key-nav_active_"] button:hover {
  background: #FF7124 !important;
  color: #FFFAFA !important;
  transform: none !important;
}
.stApp [class*="st-key-nav_idle_"] button {
  background: transparent !important;
  color: #FFE8A3 !important;
  box-shadow: none !important;
}
.stApp [class*="st-key-nav_idle_"] button:hover {
  background: rgba(255, 93, 0, .18) !important;
  color: #FFFAFA !important;
  transform: none !important;
}

/* ==========================================================================
   Beranda: Wordmark EventDesk Besar + Animasi Gradient + 3D Search Pill
   ========================================================================== */
@keyframes edTextGradient {
  0%   { background-position: 0% 50%; }
  50%  { background-position: 100% 50%; }
  100% { background-position: 0% 50%; }
}
.ed-home-stage {
  padding: clamp(5.5rem, 20vh, 10.5rem) 0 1.85rem;
  text-align: center;
}
.ed-wordmark {
  margin: 0;
  display: inline-block;
  font-size: clamp(4.2rem, 9.2vw, 6.7rem);
  font-weight: 800;
  letter-spacing: -.05em;
  line-height: 1;
  background: linear-gradient(105deg, #FFFAFA 0%, #FFE8A3 26%, #FF5D00 50%, #F4A300 74%, #FFFAFA 100%);
  background-size: 260% 260%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  filter: drop-shadow(0 8px 30px rgba(255, 93, 0, .28));
  animation: edTextGradient 5.2s ease-in-out infinite;
}

/* 3D Search Pill dengan shadow taktil & glow oranye */
.st-key-home_search_form, .st-key-results_search_form, .st-key-compare_search_form {
  max-width: 720px;
  margin: 0 auto;
}
.st-key-home_search_form [data-testid="stForm"],
.st-key-results_search_form [data-testid="stForm"],
.st-key-compare_search_form [data-testid="stForm"] {
  padding: .42rem .48rem .42rem 1.35rem !important;
  border: 1.5px solid rgba(255, 250, 250, .92) !important;
  border-radius: 999px !important;
  background: #FFFAFA !important;
  box-shadow:
    0 24px 52px rgba(0, 0, 0, .58),
    0 10px 30px rgba(255, 93, 0, .44),
    inset 0 2px 0 #FFFFFF,
    inset 0 -3px 0 rgba(215, 195, 180, .65) !important;
  transition: transform .18s ease, box-shadow .18s ease !important;
}
.st-key-home_search_form [data-testid="stForm"]:focus-within,
.st-key-results_search_form [data-testid="stForm"]:focus-within,
.st-key-compare_search_form [data-testid="stForm"]:focus-within {
  transform: translateY(-2px);
  box-shadow:
    0 28px 58px rgba(0, 0, 0, .65),
    0 12px 38px rgba(255, 93, 0, .58),
    inset 0 2px 0 #FFFFFF,
    inset 0 -3px 0 rgba(255, 165, 100, .5) !important;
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
  background: #FFFAFA !important;
}
.st-key-home_search_form [data-testid="stTextInput"] input,
.st-key-results_search_form [data-testid="stTextInput"] input,
.st-key-compare_search_form [data-testid="stTextInput"] input {
  border: 0 !important;
  box-shadow: none !important;
  background: #FFFAFA !important;
  color: #0D0101 !important;
  -webkit-text-fill-color: #0D0101 !important;
  font-size: 1rem !important;
  font-weight: 500 !important;
  padding: .38rem .25rem !important;
}
.st-key-home_search_form [data-testid="stTextInput"] input::placeholder,
.st-key-results_search_form [data-testid="stTextInput"] input::placeholder,
.st-key-compare_search_form [data-testid="stTextInput"] input::placeholder {
  color: #7A5C4E !important;
  -webkit-text-fill-color: #7A5C4E !important;
  opacity: 1 !important;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] button,
.st-key-results_search_form [data-testid="stFormSubmitButton"] button,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] button {
  width: 100% !important;
  border: 0 !important;
  min-height: 2.85rem !important;
  border-radius: 999px !important;
  background: linear-gradient(180deg, #FF6D1A 0%, #FF5D00 100%) !important;
  color: #FFFAFA !important;
  font-weight: 700 !important;
  box-shadow:
    0 6px 18px rgba(255, 93, 0, .42),
    inset 0 1px 0 rgba(255, 255, 255, .35),
    inset 0 -2px 0 rgba(122, 31, 11, .45) !important;
}
.st-key-home_search_form [data-testid="stFormSubmitButton"] button:hover,
.st-key-results_search_form [data-testid="stFormSubmitButton"] button:hover,
.st-key-compare_search_form [data-testid="stFormSubmitButton"] button:hover {
  background: #D9480F !important;
  color: #FFFAFA !important;
}

/* ==========================================================================
   Kartu Dark-Obsidian & Hasil Pencarian
   ========================================================================== */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(20, 6, 3, .88) !important;
  border: 1.5px solid rgba(255, 93, 0, .24) !important;
  border-radius: 20px !important;
  box-shadow: 0 12px 30px rgba(0, 0, 0, .35) !important;
  transition: border-color .16s ease, transform .16s ease, box-shadow .16s ease;
}
.ed-result-card [data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: #FF5D00 !important;
  box-shadow: 0 16px 36px rgba(255, 93, 0, .20) !important;
  transform: translateY(-2px);
}

.ed-search-heading {
  text-align: center;
  margin: .85rem auto 1.1rem;
  font-size: clamp(1.35rem, 2.3vw, 1.8rem);
  font-weight: 800;
  color: #FFFAFA;
}

.ed-thumb {
  width: 100%;
  aspect-ratio: 16 / 10;
  border-radius: 10px;
  overflow: hidden;
  background: #240B05;
  border: 1px solid rgba(255, 93, 0, .24);
}
.ed-thumb img { width: 100%; height: 100%; object-fit: contain; display: block; }
.ed-thumb-fallback {
  width: 100%; height: 100%;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: .5rem; text-align: center; color: #FFE8A3;
}
.ed-thumb-fallback strong { font-size: .84rem; font-weight: 700; }
.ed-thumb-fallback span { font-size: .72rem; color: #D9B7A6; margin-top: .15rem; }

.ed-card-title { font-size: 1.03rem; font-weight: 700; color: #FFFAFA; line-height: 1.3; margin-bottom: .25rem; }
.ed-card-meta { font-size: .79rem; color: #FFE8A3; font-weight: 500; margin-bottom: .38rem; font-variant-numeric: tabular-nums; }
.ed-card-snippet {
  font-size: .86rem; color: #E4CFC2; line-height: 1.5;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.ed-ext-link {
  display: block; width: 100%; text-align: center; margin-top: .35rem;
  padding: .38rem .65rem; border-radius: 10px;
  border: 1.5px solid rgba(255, 93, 0, .38);
  background: transparent; color: #FFE8A3 !important;
  font-size: .8rem; font-weight: 700; text-decoration: none !important;
  transition: all .15s ease;
}
.ed-ext-link:hover { border-color: #FF5D00; background: #FF5D00; color: #FFFAFA !important; }

/* ==========================================================================
   Detail Event 1 Layar
   ========================================================================== */
.ed-detail-cat {
  display: inline-block; padding: .22rem .75rem; border-radius: 999px;
  background: #FF5D00; color: #FFFAFA; font-size: .76rem; font-weight: 700; margin-bottom: .55rem;
}
.ed-detail-title { font-size: clamp(1.35rem, 2.3vw, 1.85rem); font-weight: 800; line-height: 1.18; color: #FFFAFA; margin: 0 0 .45rem; }
.ed-detail-meta { font-size: .84rem; font-weight: 600; color: #FFE8A3; margin-bottom: .75rem; font-variant-numeric: tabular-nums; }
.ed-detail-para { font-size: .9rem; line-height: 1.6; color: #F2E2D8; margin: 0 0 .65rem; }
.ed-cta-primary {
  display: inline-flex; align-items: center; gap: .4rem; margin-top: .35rem;
  padding: .62rem 1.45rem; border-radius: 999px;
  background: #FF5D00; color: #FFFAFA !important; font-size: .88rem; font-weight: 700;
  text-decoration: none !important;
  box-shadow: 0 8px 22px rgba(255, 93, 0, .36);
  transition: background-color .15s ease, transform .15s ease;
}
.ed-cta-primary:hover { background: #F4A300; color: #0D0101 !important; transform: translateY(-1px); }
.ed-hero-photo {
  width: 100%; aspect-ratio: 16 / 10; max-height: 330px;
  border-radius: 12px; overflow: hidden;
  border: 1.5px solid rgba(255, 93, 0, .3); background: #240B05;
}
.ed-hero-photo img { width: 100%; height: 100%; object-fit: contain; display: block; }

/* ==========================================================================
   Kalender: Pill Bulan 1-Klik, Grid Gelap-Oranye, Scroll Hanya di Daftar Kanan
   ========================================================================== */
.stApp [class*="st-key-cal_m_active_"] button {
  background: #FF5D00 !important; border-color: #FF5D00 !important; color: #FFFAFA !important;
  border-radius: 999px !important; min-height: 2.1rem !important; font-size: .78rem !important; font-weight: 700 !important;
}
.stApp [class*="st-key-cal_m_idle_"] button {
  background: rgba(24, 7, 4, .88) !important; border-color: rgba(255, 93, 0, .28) !important; color: #FFE8A3 !important;
  border-radius: 999px !important; min-height: 2.1rem !important; font-size: .78rem !important;
}
.stApp [class*="st-key-cal_m_idle_"] button:hover {
  border-color: #FF5D00 !important; background: rgba(255, 93, 0, .22) !important; color: #FFFAFA !important;
}

.ed-cal-weekdays {
  display: grid; grid-template-columns: repeat(7, 1fr); gap: .35rem;
  text-align: center; font-size: .74rem; font-weight: 700; color: #FFE8A3;
  text-transform: uppercase; letter-spacing: .05em; margin: .25rem 0 .45rem;
}
.stApp [class*="st-key-cal_day_"] button {
  width: 100% !important; min-height: 2.85rem !important; padding: .2rem !important;
  border-radius: 10px !important; border: 1.5px solid rgba(255, 93, 0, .24) !important;
  background: rgba(28, 8, 4, .92) !important; color: #FFFAFA !important;
  font-size: .86rem !important; font-weight: 700 !important; font-variant-numeric: tabular-nums !important;
}
.stApp [class*="st-key-cal_day_"] button:hover:not(:disabled) {
  border-color: #FF5D00 !important; background: rgba(255, 93, 0, .28) !important; color: #FFFAFA !important;
}
.stApp [class*="st-key-cal_day_"] button:disabled {
  background: rgba(18, 4, 2, .55) !important; border-color: rgba(255, 255, 255, .06) !important;
  color: rgba(255, 232, 163, .26) !important; font-weight: 500 !important;
}
.stApp [class*="st-key-cal_day_today_"] button {
  background: #F4A300 !important; border: 2px solid #FFE8A3 !important; color: #0D0101 !important;
}
.stApp [class*="st-key-cal_day_sel_"] button {
  background: #FF5D00 !important; border: 2px solid #FFFAFA !important; color: #FFFAFA !important;
  box-shadow: 0 6px 16px rgba(255, 93, 0, .4) !important;
}

/* ==========================================================================
   Perbandingan & Bento Tentang (Dark + Orange + Crisp White)
   ========================================================================== */
.ed-section-title {
  text-align: center; font-size: clamp(1.35rem, 2.3vw, 1.85rem);
  font-weight: 800; color: #FFFAFA; margin: 0 0 .9rem;
}
.ed-overlap-box {
  background: rgba(20, 6, 3, .88); border: 1.5px solid rgba(255, 93, 0, .3);
  border-radius: 16px; padding: .9rem 1.15rem; margin: .9rem 0;
  font-variant-numeric: tabular-nums;
}
.ed-overlap-bar { height: 8px; border-radius: 999px; background: rgba(255, 255, 255, .12); overflow: hidden; margin: .5rem 0; }
.ed-overlap-fill { display: block; height: 100%; background: linear-gradient(90deg, #FF5D00, #F4A300); border-radius: 999px; }

.ed-metric-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: .85rem;
  margin: .75rem 0 1rem; font-variant-numeric: tabular-nums;
}
.ed-bento-stat {
  border-radius: 20px; padding: 1.05rem 1.15rem; border: 1.5px solid rgba(255, 93, 0, .28);
}
.ed-bento-dark   { background: rgba(18, 5, 2, .92); color: #FFFAFA; }
.ed-bento-orange { background: #FF5D00; border-color: #FF5D00; color: #FFFAFA; }
.ed-bento-white  { background: #FFFAFA; border-color: #FFFAFA; color: #0D0101; }

.ed-bento-stat .lbl { font-size: .74rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; opacity: .82; }
.ed-bento-stat .val { font-size: 1.95rem; font-weight: 800; line-height: 1.1; margin-top: .3rem; letter-spacing: -.04em; }
.ed-bento-stat .sub { font-size: .78rem; margin-top: .25rem; opacity: .85; }

.ed-metric-card {
  background: rgba(20, 6, 3, .88); border: 1.5px solid rgba(255, 93, 0, .28);
  border-radius: 16px; padding: .85rem 1rem;
}
.ed-metric-label { font-size: .74rem; font-weight: 700; color: #FFE8A3; text-transform: uppercase; letter-spacing: .06em; margin-bottom: .45rem; }
.ed-metric-row { display: flex; justify-content: space-between; align-items: baseline; font-size: .86rem; color: #E4CFC2; margin-top: .22rem; }
.ed-metric-row strong { font-size: 1.08rem; font-weight: 800; color: #FFFAFA; }

.ed-bento-panel {
  border-radius: 22px; padding: 1.4rem 1.5rem; height: 295px;
  display: flex; flex-direction: column; justify-content: space-between;
}
.ed-bento-panel h3 { margin: 0 0 .7rem; font-size: 1.25rem; }
.ed-bento-panel ul { margin: 0; padding-left: 1.1rem; line-height: 1.65; font-size: .9rem; }
.ed-bento-panel.ed-bento-dark { border: 1.5px solid rgba(255, 93, 0, .3); }
.ed-bento-panel.ed-bento-orange h3,
.ed-bento-panel.ed-bento-orange p,
.ed-bento-panel.ed-bento-orange li { color: #FFFAFA !important; }
.ed-team-item {
  padding: .75rem .95rem; border-radius: 14px; background: rgba(13, 1, 1, .22);
  margin-bottom: .6rem;
}
.ed-team-item strong { display: block; font-size: 1rem; color: #FFFAFA; }
.ed-team-item span { font-size: .82rem; color: #FFE8A3; }

@media (max-width: 820px) {
  .block-container { padding: .85rem .95rem 4.5rem !important; }
  .ed-metric-grid { grid-template-columns: repeat(2, 1fr); }
  .st-key-right_hover_dock {
    top: auto !important; bottom: .75rem !important; right: 50% !important;
    transform: translateX(50%) !important; width: auto !important;
  }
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
    bg_path = Path(__file__).parent / "static" / "img" / "bg-diwali.jpg"
    if not bg_path.exists():
        return ""
    encoded = base64.b64encode(bg_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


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


def _render_styles() -> None:
    bg_uri = _bg_data_uri()
    if bg_uri:
        bg_css = (
            '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
            "background: linear-gradient(180deg, rgba(13, 1, 1, .35) 0%, rgba(13, 1, 1, .18) 55%, rgba(13, 1, 1, .10) 100%), "
            f'url("{bg_uri}") center bottom / cover no-repeat fixed, #0D0101 !important;'
            "}"
        )
    else:
        bg_css = (
            '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
            "background: radial-gradient(900px 460px at 50% 100%, rgba(255, 93, 0, .45), transparent 70%), #0D0101 !important;"
            "}"
        )
    st.markdown(f"<style>{DESIGN_SYSTEM_CSS}\n{bg_css}</style>", unsafe_allow_html=True)


def _render_right_dock(current: str) -> None:
    with st.container(key="right_hover_dock"):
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
                f'<p class="tabular" style="text-align:center;font-size:.84rem;font-weight:700;color:#FFE8A3;margin:0;">'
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

    # Baris pilih bulan langsung (7 pill bulan 1-klik + filter Aceh) tanpa Lalu/Lanjut
    m_cols = st.columns([1, 1, 1, 1, 1, 1, 1, 1.35], vertical_alignment="center")
    for m_i, (m_col, (m_year, m_month)) in enumerate(zip(m_cols[:7], CORPUS_MONTHS)):
        with m_col:
            prefix = "cal_m_active_" if m_i == idx else "cal_m_idle_"
            label = f"{MONTH_SHORT[m_month]} {str(m_year)[2:]}"
            if st.button(label, key=f"{prefix}{m_year}_{m_month}", use_container_width=True):
                st.session_state["cal_month_idx"] = m_i
                st.session_state.pop("cal_selected_date", None)
                st.rerun()
    with m_cols[7]:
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

    # Dua panel tinggi identik (500px), sejajar tanpa ruang kosong; hanya daftar event kanan yang scroll
    cal_col, list_col = st.columns([1.05, 1.05], gap="medium")
    with cal_col:
        with st.container(height=500, border=True):
            st.markdown(
                f'<h3 style="margin:.1rem 0 .45rem;font-size:1.25rem;color:#FFFAFA;">'
                f"{MONTH_LONG[month]} {year}</h3>"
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
        with st.container(height=500, border=True):
            st.markdown(
                f'<h3 class="tabular" style="margin:.1rem 0 .2rem;font-size:1.18rem;color:#FFFAFA;">{day_heading}</h3>'
                f'<p class="tabular" style="font-size:.8rem;color:#FFE8A3;font-weight:600;margin:0 0 .75rem;">{len(day_events)} agenda</p>',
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
                            f'<div style="font-weight:700;font-size:.9rem;color:#FFFAFA;line-height:1.28;margin-bottom:.18rem;">'
                            f'{_safe(item.get("title"))}</div>'
                            f'<div style="font-size:.76rem;color:#FFE8A3;">{_safe(_location(item))} · {_safe(item.get("category"))}</div>',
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
        '<h3 style="text-align:center;margin:1.75rem 0 .6rem;font-size:1.25rem;color:#FFFAFA;">Evaluasi Kinerja Retrieval</h3>',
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
            f'<strong style="color:#FFFAFA;">Irisan Hasil Top-8</strong>'
            f'<span style="color:#FFE8A3;font-weight:700;">{len(shared)} / {len(union)} dokumen sama ({percent:.1f}%)</span></div>'
            f'<div class="ed-overlap-bar"><span class="ed-overlap-fill" style="width:{percent:.1f}%"></span></div>'
            f'<div style="display:flex;gap:1rem;font-size:.78rem;color:#FFE8A3;font-weight:600;">'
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
                        f'<strong style="font-size:1.05rem;color:#FFFAFA;">{label}</strong>'
                        f'<span class="tabular" style="font-size:.76rem;color:#FFE8A3;font-weight:600;">{param_txt} · {response.elapsed_ms:.1f} ms</span></div>',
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
                                f'<div class="tabular" style="padding:.35rem 0;border-bottom:1px solid rgba(255,93,0,.18);">'
                                f'<strong style="font-size:.86rem;color:#FFFAFA;">#{rank} {_safe(item.get("title"))}</strong><br>'
                                f'<span style="font-size:.75rem;color:#FFE8A3;">{_safe(item.get("date_label"))} · {_safe(_location(item))} · Skor {hit.score:.3f}</span></div>',
                                unsafe_allow_html=True,
                            )
                        with r_btn:
                            st.button("Detail", key=f"cmp_{algorithm}_{doc_id}", use_container_width=True, on_click=_open_detail, args=(doc_id,))

    _render_evaluation()


def _render_about(search_engine: SearchEngine, stats: dict[str, Any]) -> None:
    meta = search_engine.meta
    st.markdown('<h2 class="ed-section-title">Tentang EventDesk</h2>', unsafe_allow_html=True)

    bento_stats = [
        (stats["total"], "Dokumen", "1 halaman web = 1 dokumen", "ed-bento-dark"),
        (stats["aceh"], "Agenda Aceh", "Kurasi budaya wilayah Aceh", "ed-bento-orange"),
        (len(stats["sources"]), "Sumber Web", "Portal event & media resmi", "ed-bento-white"),
        (meta.get("vocabulary", "—"), "Istilah Indeks", "Setelah stemming Sastrawi", "ed-bento-dark"),
    ]
    st.markdown(
        '<div class="ed-metric-grid">'
        + "".join(
            f'<div class="ed-bento-stat {tone}">'
            f'<div class="lbl">{_safe(lbl)}</div>'
            f'<div class="val">{_safe(val)}</div>'
            f'<div class="sub">{_safe(sub)}</div></div>'
            for val, lbl, sub, tone in bento_stats
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown(
            f'<div class="ed-bento-panel ed-bento-dark">'
            f'<div><h3 style="color:#FFFAFA;">Arsitektur Mesin Pencari</h3>'
            f'<ul style="color:#F2E2D8;">'
            f'<li><strong>Pengindeksan:</strong> Cleaning, case folding, tokenisasi, stopword removal, stemming Sastrawi</li>'
            f'<li><strong>Struktur Data:</strong> Inverted index (<code>term → postings</code>, bobot judul 2×)</li>'
            f'<li><strong>Retrieval:</strong> Okapi BM25 (k1={_safe(meta.get("k1"))}, b={_safe(meta.get("b"))}) &amp; TF-IDF Cosine</li>'
            f'<li><strong>Rentang Korpus:</strong> 1 Sep 2026 – 31 Mar 2027</li>'
            f'</ul></div>'
            f'<div class="tabular" style="font-size:.8rem;color:#FFE8A3;font-weight:600;">Rata-rata panjang dokumen: {float(meta.get("avgdl", 0)):.1f} token</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="ed-bento-panel ed-bento-orange">'
            '<div><h3>Tim Pengembang</h3>'
            '<div class="ed-team-item"><strong>Niswatul \'Azimah</strong>'
            '<span>Preprocessing, indeks terbalik, BM25 &amp; TF-IDF, evaluasi</span></div>'
            '<div class="ed-team-item"><strong>Ahmad Zikri Pasya</strong>'
            '<span>Antarmuka pengguna, visualisasi, laporan</span></div>'
            '</div>'
            '<div style="font-size:.82rem;font-weight:700;color:#FFE8A3;">Penelusuran Informasi · 2026</div>'
            '</div>',
            unsafe_allow_html=True,
        )


def main() -> None:
    st.set_page_config(page_title="EventDesk", page_icon="🔍", layout="wide")
    _render_styles()

    search_engine = load_engine()
    images = load_images()
    stats = corpus_stats(search_engine.documents)
    current = st.session_state.get("nav_page", "Jelajah")

    _render_right_dock(current)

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
