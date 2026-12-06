"""Antarmuka Streamlit EventDesk — UCD High-Contrast, 3D Pill, Top-Right Hover Nav."""

from __future__ import annotations

import base64
import calendar
import html
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import streamlit as st

from app import MONTH_LONG, MONTH_SHORT, _as_date, _decorate, corpus_stats
from config import CORPUS_END, CORPUS_START, EVALUATION_PATH
from engine.search import SearchEngine

WIB_TZ = timezone(timedelta(hours=7))


def _today_wib() -> date:
    return datetime.now(WIB_TZ).date()

DAY_NAMES_ID = ["SEN", "SEL", "RAB", "KAM", "JUM", "SAB", "MIN"]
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
  --ink: #160703;
  --orange: #FF5D00;
  --amber: #F4A300;
  --cream: #FFE8A3;
  --white: #FFFFFF;
}

/* Sembunyikan chrome bawaan Streamlit */
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu,
[data-testid="stSidebar"], footer,
[data-testid="stHeader"], header.stAppHeader,
[data-testid="InputInstructions"] {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  pointer-events: none !important;
}

.block-container,
[data-testid="stMainBlockContainer"] {
  max-width: 1120px !important;
  padding: 1.5rem 2rem 1.5rem !important;
  overflow: visible !important;
}

html, body, [class*="css"], .stApp, .stMarkdown, button, input, select, textarea {
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
}

h1:not(.ed-wordmark), h2, h3, h4 {
  color: #FFFFFF !important;
  font-weight: 800 !important;
  letter-spacing: -.035em !important;
  text-wrap: balance;
}
.tabular { font-variant-numeric: tabular-nums; }

/* Selectbox kontras tinggi dengan shadow lembut */
[data-baseweb="select"] > div {
  background-color: #FFFFFF !important;
  color: #160703 !important;
  border: 1.5px solid #EFE2D6 !important;
  border-radius: 14px !important;
  box-shadow: 0 6px 18px rgba(0, 0, 0, .25) !important;
}
[data-baseweb="select"] svg { fill: #7A1F0B !important; color: #7A1F0B !important; }
[data-baseweb="select"] span, [data-baseweb="select"] div { color: #160703 !important; }
[data-testid="stSelectbox"] label p {
  color: #FFE8A3 !important;
  font-size: .78rem !important;
  font-weight: 600 !important;
}
[data-testid="stAlert"] {
  background-color: #FFFFFF !important;
  color: #160703 !important;
  border: 1.5px solid #FF5D00 !important;
  border-radius: 16px !important;
  box-shadow: 0 10px 28px rgba(0, 0, 0, .3) !important;
}
[data-testid="stAlert"] p { color: #160703 !important; font-weight: 600 !important; }

/* Tombol umum bergaya bubble + shadow */
.stButton > button {
  min-height: 2.35rem;
  border: 1.5px solid rgba(255, 255, 255, .85);
  border-radius: 999px;
  background: #FFFFFF;
  color: #160703;
  font-size: .84rem;
  font-weight: 700;
  box-shadow: 0 6px 18px rgba(0, 0, 0, .24);
  transition: all .16s ease;
}
.stButton > button p { color: inherit !important; font-weight: 700 !important; }
.stButton > button:hover {
  border-color: #FF5D00;
  background: #FF5D00;
  color: #FFFFFF;
  transform: translateY(-1px);
  box-shadow: 0 10px 24px rgba(255, 93, 0, .42);
}

/* ==========================================================================
   Floating Top-Right Hover-Expandable Navbar (lebih besar, shadow jelas, menciut saat idle)
   ========================================================================== */
.st-key-right_hover_dock {
  position: fixed !important;
  right: 1.35rem !important;
  top: 1.25rem !important;
  z-index: 9999 !important;
  width: 64px !important;
  overflow: hidden !important;
  background: rgba(18, 5, 2, .94) !important;
  border: 1.5px solid rgba(255, 93, 0, .48) !important;
  border-radius: 32px !important;
  padding: 9px !important;
  box-shadow: 0 18px 44px rgba(0, 0, 0, .58), 0 0 28px rgba(255, 93, 0, .22) !important;
  transition: width .24s cubic-bezier(.22, 1, .36, 1), border-color .2s ease, box-shadow .2s ease !important;
}
.st-key-right_hover_dock:hover {
  width: 210px !important;
  border-color: #FF5D00 !important;
  box-shadow: 0 22px 52px rgba(0, 0, 0, .68), 0 0 36px rgba(255, 93, 0, .35) !important;
}
.st-key-right_hover_dock [data-testid="stVerticalBlock"] {
  gap: .4rem !important;
}
.st-key-right_hover_dock button {
  width: 100% !important;
  min-height: 2.85rem !important;
  padding: .4rem .72rem !important;
  border: 0 !important;
  border-radius: 23px !important;
  justify-content: flex-start !important;
  gap: .7rem !important;
  overflow: hidden !important;
  box-shadow: none !important;
  font-size: .9rem !important;
  transition: background-color .16s ease, color .16s ease, box-shadow .16s ease !important;
}
.st-key-right_hover_dock button span {
  font-size: 1.25rem !important;
}
.st-key-right_hover_dock button p {
  opacity: 0 !important;
  max-width: 0 !important;
  overflow: hidden !important;
  white-space: nowrap !important;
  margin: 0 !important;
  color: inherit !important;
  transition: opacity .16s ease, max-width .24s ease !important;
}
.st-key-right_hover_dock:hover button p {
  opacity: 1 !important;
  max-width: 135px !important;
}
.stApp [class*="st-key-nav_active_"] button {
  background: #FF5D00 !important;
  color: #FFFFFF !important;
  box-shadow: 0 8px 20px rgba(255, 93, 0, .48) !important;
}
.stApp [class*="st-key-nav_active_"] button:hover {
  background: #FF7124 !important;
  color: #FFFFFF !important;
  transform: none !important;
}
.stApp [class*="st-key-nav_idle_"] button {
  background: transparent !important;
  color: #FFE8A3 !important;
}
.stApp [class*="st-key-nav_idle_"] button:hover {
  background: rgba(255, 93, 0, .25) !important;
  color: #FFFFFF !important;
  box-shadow: 0 6px 16px rgba(255, 93, 0, .24) !important;
  transform: none !important;
}

/* ==========================================================================
   Beranda: Wordmark Besar EventDesk Animasi Gradient + 3D Search Pill (Actome-style)
   ========================================================================== */
@keyframes edTextGradient {
  0%   { background-position: 0% 50%; }
  100% { background-position: 300% 50%; }
}
.ed-home-stage {
  padding: clamp(5.5rem, 19vh, 10rem) 0 1.85rem;
  text-align: center;
  overflow: visible;
}
.ed-wordmark {
  margin: 0;
  padding: .15rem .35rem;
  display: inline-block;
  font-size: clamp(2.6rem, 8.5vw, 5.8rem) !important;
  font-weight: 800 !important;
  letter-spacing: -.05em !important;
  line-height: 1.02 !important;
  background-image: linear-gradient(90deg, #FFFFFF 0%, #FFE8A3 20%, #FF5D00 45%, #F4A300 68%, #FFE8A3 85%, #FFFFFF 100%) !important;
  background-size: 300% 100% !important;
  -webkit-background-clip: text !important;
  background-clip: text !important;
  color: transparent !important;
  -webkit-text-fill-color: transparent !important;
  filter: drop-shadow(0 8px 28px rgba(255, 93, 0, .35));
  animation: edTextGradient 3.6s linear infinite !important;
}

/* Target LANGSUNG [data-testid="stForm"] karena st-key berada di node yang sama! */
[data-testid="stForm"] {
  width: 100% !important;
  max-width: 680px !important;
  box-sizing: border-box !important;
  margin: 0 auto !important;
  padding: .42rem .5rem .42rem 1.35rem !important;
  border: 1.5px solid rgba(255, 255, 255, .95) !important;
  border-radius: 999px !important;
  background: linear-gradient(180deg, #FFFFFF 0%, #F7F2EE 100%) !important;
  box-shadow:
    0 24px 52px rgba(0, 0, 0, .55),
    0 12px 32px rgba(255, 110, 20, .48),
    inset 0 2px 1px #FFFFFF,
    inset 0 -4px 6px rgba(205, 188, 176, .65) !important;
  transition: transform .18s ease, box-shadow .18s ease !important;
}
[data-testid="stForm"]:focus-within {
  transform: translateY(-2px);
  box-shadow:
    0 28px 58px rgba(0, 0, 0, .62),
    0 14px 40px rgba(255, 93, 0, .64),
    inset 0 2px 1px #FFFFFF,
    inset 0 -4px 6px rgba(255, 180, 120, .55) !important;
}
[data-testid="stForm"] [data-testid="stTextInput"] label { display: none !important; }
[data-testid="stForm"] [data-testid="stTextInput"] > div,
[data-testid="stForm"] [data-testid="stTextInput"] > div > div,
[data-testid="stForm"] [data-baseweb="input"],
[data-testid="stForm"] [data-baseweb="base-input"] {
  border: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
}
[data-testid="stForm"] [data-testid="stTextInput"] input {
  border: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
  color: #160703 !important;
  -webkit-text-fill-color: #160703 !important;
  font-size: 1.02rem !important;
  font-weight: 500 !important;
  padding: .42rem .25rem !important;
}
[data-testid="stForm"] [data-testid="stTextInput"] input::placeholder {
  color: #7D6458 !important;
  -webkit-text-fill-color: #7D6458 !important;
  opacity: 1 !important;
}
[data-testid="stForm"] [data-testid="stFormSubmitButton"] button {
  width: 100% !important;
  border: 0 !important;
  min-height: 2.85rem !important;
  border-radius: 999px !important;
  background: linear-gradient(180deg, #FF701E 0%, #FF5D00 100%) !important;
  color: #FFFFFF !important;
  font-weight: 700 !important;
  box-shadow:
    0 8px 20px rgba(255, 93, 0, .42),
    inset 0 1px 0 rgba(255, 255, 255, .4),
    inset 0 -2px 0 rgba(122, 31, 11, .45) !important;
}
[data-testid="stForm"] [data-testid="stFormSubmitButton"] button:hover {
  background: #D9480F !important;
  color: #FFFFFF !important;
}

/* ==========================================================================
   Bubble Putih Kontras Tinggi untuk Kartu Hasil, Kalender, Detail, Perbandingan
   (Target langsung .st-key-* agar tahan di seluruh versi Streamlit)
   ========================================================================== */
.stApp [class*="st-key-res_card_"],
.stApp .st-key-cal_grid_card,
.stApp .st-key-cal_list_card,
.stApp .st-key-detail_hero_card,
.stApp [class*="st-key-cmp_panel_"] {
  background: #FFFFFF !important;
  border: 1.5px solid #F2E4D8 !important;
  border-radius: 24px !important;
  padding: 1.05rem 1.2rem !important;
  box-shadow:
    0 18px 42px rgba(0, 0, 0, .38),
    0 6px 18px rgba(255, 93, 0, .14) !important;
  transition: border-color .16s ease, transform .16s ease, box-shadow .16s ease;
}
.stApp [class*="st-key-res_card_"]:hover {
  border-color: #FF5D00 !important;
  box-shadow:
    0 22px 48px rgba(0, 0, 0, .44),
    0 10px 26px rgba(255, 93, 0, .28) !important;
  transform: translateY(-2px);
}
/* Kartu dalam daftar kanan kalender */
.stApp [class*="st-key-cal_ev_card_"] {
  background: #FFF9F4 !important;
  border: 1.5px solid #EBD7C5 !important;
  border-radius: 18px !important;
  padding: .7rem .85rem !important;
  box-shadow: 0 6px 16px rgba(22, 7, 3, .08) !important;
  transition: border-color .15s ease, background-color .15s ease, box-shadow .15s ease;
}
.stApp [class*="st-key-cal_ev_card_"]:hover {
  border-color: #FF5D00 !important;
  background: #FFFFFF !important;
  box-shadow: 0 10px 24px rgba(255, 93, 0, .18) !important;
}

.ed-search-heading {
  text-align: center;
  margin: .95rem auto 1.15rem;
  font-size: clamp(1.35rem, 2.3vw, 1.85rem);
  font-weight: 800;
  color: #FFFFFF !important;
  text-shadow: 0 2px 14px rgba(0, 0, 0, .45);
}

.ed-thumb {
  width: 100%;
  aspect-ratio: 16 / 10;
  border-radius: 12px;
  overflow: hidden;
  background: #FFF3E8;
  border: 1px solid #EFE0D2;
}
.ed-thumb img { width: 100%; height: 100%; object-fit: contain; display: block; }
.ed-thumb-fallback {
  width: 100%; height: 100%;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: .5rem; text-align: center; color: #7A1F0B;
}
.ed-thumb-fallback strong { font-size: .84rem; font-weight: 700; }
.ed-thumb-fallback span { font-size: .72rem; color: #8A6B5C; margin-top: .15rem; }

/* Highlight teks kegiatan jelas & kontras pada kartu putih */
.ed-card-title {
  font-size: 1.05rem;
  font-weight: 800;
  color: #160703;
  line-height: 1.3;
  margin-bottom: .3rem;
}
.ed-card-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .35rem;
  margin-bottom: .4rem;
}
.ed-cat-chip {
  display: inline-block;
  padding: .14rem .58rem;
  border-radius: 999px;
  background: #FFF0E3;
  border: 1px solid #FFD2AE;
  color: #C2410C;
  font-size: .73rem;
  font-weight: 700;
}
.ed-card-meta {
  font-size: .79rem;
  color: #5C4338;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.ed-card-snippet {
  font-size: .87rem;
  color: #2D1810;
  line-height: 1.52;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.ed-ext-link {
  display: block;
  width: 100%;
  text-align: center;
  margin-top: .4rem;
  padding: .42rem .65rem;
  border-radius: 999px;
  border: 1.5px solid #E8D5C5;
  background: #FFF9F4;
  color: #7A1F0B !important;
  font-size: .8rem;
  font-weight: 700;
  text-decoration: none !important;
  box-shadow: 0 4px 10px rgba(22, 7, 3, .08);
  transition: all .15s ease;
}
.ed-ext-link:hover {
  border-color: #FF5D00;
  background: #FF5D00;
  color: #FFFFFF !important;
  box-shadow: 0 8px 18px rgba(255, 93, 0, .32);
}

/* ==========================================================================
   Detail Event 1 Layar (Bubble Putih Solid + Highlight Teks Kegiatan)
   ========================================================================== */
.ed-detail-cat {
  display: inline-block; padding: .24rem .8rem; border-radius: 999px;
  background: #FF5D00; color: #FFFFFF; font-size: .76rem; font-weight: 700;
  margin-bottom: .55rem; box-shadow: 0 6px 14px rgba(255, 93, 0, .28);
}
.ed-detail-title {
  font-size: clamp(1.38rem, 2.3vw, 1.85rem);
  font-weight: 800; line-height: 1.18; color: #160703 !important; margin: 0 0 .45rem;
}
.ed-detail-meta {
  display: inline-block; padding: .28rem .75rem; border-radius: 10px;
  background: #FFF2E6; color: #7A1F0B; font-size: .82rem; font-weight: 700;
  margin-bottom: .8rem; font-variant-numeric: tabular-nums;
}
.ed-detail-para { font-size: .92rem; line-height: 1.62; color: #26120B; margin: 0 0 .65rem; }
.ed-cta-primary {
  display: inline-flex; align-items: center; gap: .45rem; margin-top: .4rem;
  padding: .66rem 1.5rem; border-radius: 999px;
  background: #FF5D00; color: #FFFFFF !important; font-size: .9rem; font-weight: 700;
  text-decoration: none !important;
  box-shadow: 0 10px 24px rgba(255, 93, 0, .38);
  transition: background-color .15s ease, transform .15s ease;
}
.ed-cta-primary:hover { background: #160703; color: #FFFFFF !important; transform: translateY(-1px); }
.ed-hero-photo {
  width: 100%; aspect-ratio: 16 / 10; max-height: 330px;
  border-radius: 14px; overflow: hidden;
  border: 1.5px solid #EFE0D2; background: #FFF3E8;
  box-shadow: 0 8px 22px rgba(22, 7, 3, .12);
}
.ed-hero-photo img { width: 100%; height: 100%; object-fit: contain; display: block; }

/* ==========================================================================
   Kalender Ala Referensi (Solid Putih, Header < Bulan Tahun >, Lingkaran Oranye)
   ========================================================================== */
.stApp [class*="st-key-cal_nav_"] button {
  width: 38px !important; height: 38px !important; min-height: 38px !important;
  padding: 0 !important; border-radius: 999px !important;
  border: 1.5px solid #EBD7C5 !important; background: #FFF9F4 !important; color: #160703 !important;
  font-size: 1.05rem !important; box-shadow: 0 4px 10px rgba(22, 7, 3, .08) !important;
}
.stApp [class*="st-key-cal_nav_"] button:hover:not(:disabled) {
  border-color: #FF5D00 !important; background: #FF5D00 !important; color: #FFFFFF !important;
}
.stApp [class*="st-key-cal_nav_"] button:disabled {
  opacity: .35 !important; box-shadow: none !important;
}

.ed-cal-weekdays {
  display: grid; grid-template-columns: repeat(7, 1fr); gap: .35rem;
  text-align: center; font-size: .74rem; font-weight: 700; color: #8F7668;
  letter-spacing: .06em; margin: 1.05rem 0 .65rem;
}
.stApp [class*="st-key-cal_day_"] button {
  width: 46px !important; height: 46px !important; min-height: 46px !important;
  margin: .18rem auto !important; padding: 0 !important;
  border-radius: 999px !important; border: 0 !important;
  background: transparent !important; color: #160703 !important;
  font-size: .94rem !important; font-weight: 700 !important;
  font-variant-numeric: tabular-nums !important; box-shadow: none !important;
}
.stApp [class*="st-key-cal_day_"] button:hover:not(:disabled) {
  background: #FFF0E3 !important; color: #D9480F !important;
  box-shadow: 0 4px 12px rgba(255, 93, 0, .20) !important;
  transform: none !important;
}
.stApp [class*="st-key-cal_day_"] button:disabled {
  background: transparent !important; color: #C7B9AE !important; font-weight: 500 !important;
}
/* Hari ini lingkaran kuning hangat berbeda */
.stApp [class*="st-key-cal_day_today_"] button {
  background: #FFE8A3 !important; color: #160703 !important;
  box-shadow: 0 4px 12px rgba(244, 163, 0, .35) !important;
}
/* Tanggal terpilih lingkaran oranye glowing */
.stApp [class*="st-key-cal_day_sel_"] button {
  background: #FF5D00 !important; color: #FFFFFF !important;
  box-shadow: 0 8px 20px rgba(255, 93, 0, .48) !important;
}

/* ==========================================================================
   Perbandingan & Bento Tentang
   ========================================================================== */
.ed-section-title {
  text-align: center; font-size: clamp(1.35rem, 2.3vw, 1.85rem);
  font-weight: 800; color: #FFFFFF !important; margin: 0 0 .9rem;
  text-shadow: 0 2px 14px rgba(0, 0, 0, .45);
}
.ed-overlap-box {
  background: #FFFFFF; border: 1.5px solid #F2E4D8; border-radius: 18px;
  padding: .95rem 1.2rem; margin: .9rem 0; font-variant-numeric: tabular-nums;
  box-shadow: 0 14px 32px rgba(0, 0, 0, .3);
}
.ed-overlap-bar { height: 8px; border-radius: 999px; background: #F5E6D9; overflow: hidden; margin: .5rem 0; }
.ed-overlap-fill { display: block; height: 100%; background: linear-gradient(90deg, #FF5D00, #F4A300); border-radius: 999px; }

.ed-metric-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: .85rem;
  margin: .75rem 0 1rem; font-variant-numeric: tabular-nums;
}
.ed-bento-stat {
  border-radius: 22px; padding: 1.1rem 1.2rem;
  box-shadow: 0 16px 34px rgba(0, 0, 0, .34);
}
.ed-bento-dark   { background: #180704; border: 1.5px solid rgba(255, 93, 0, .32); color: #FFFFFF; }
.ed-bento-orange { background: #FF5D00; border: 1.5px solid #FF5D00; color: #FFFFFF; }
.ed-bento-white  { background: #FFFFFF; border: 1.5px solid #FFFFFF; color: #160703; }

.ed-bento-stat .lbl { font-size: .74rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; opacity: .82; }
.ed-bento-stat .val { font-size: 2rem; font-weight: 800; line-height: 1.1; margin-top: .3rem; letter-spacing: -.04em; }
.ed-bento-stat .sub { font-size: .78rem; margin-top: .25rem; opacity: .86; }

.ed-metric-card {
  background: #FFFFFF; border: 1.5px solid #F2E4D8; border-radius: 18px;
  padding: .9rem 1.05rem; box-shadow: 0 12px 26px rgba(0, 0, 0, .28);
}
.ed-metric-label { font-size: .74rem; font-weight: 700; color: #C2410C; text-transform: uppercase; letter-spacing: .06em; margin-bottom: .45rem; }
.ed-metric-row { display: flex; justify-content: space-between; align-items: baseline; font-size: .86rem; color: #4A2E22; margin-top: .22rem; }
.ed-metric-row strong { font-size: 1.08rem; font-weight: 800; color: #160703; }

.ed-bento-panel {
  border-radius: 24px; padding: 1.45rem 1.55rem; height: 295px;
  display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 18px 40px rgba(0, 0, 0, .38);
}
.ed-bento-panel h3 { margin: 0 0 .7rem; font-size: 1.25rem; }
.ed-bento-panel ul { margin: 0; padding-left: 1.1rem; line-height: 1.68; font-size: .9rem; }
.ed-bento-panel.ed-bento-white h3,
.ed-bento-panel.ed-bento-white li { color: #160703 !important; }
.ed-bento-panel.ed-bento-orange h3 { color: #FFFFFF !important; }
.ed-team-item {
  padding: .78rem 1rem; border-radius: 14px; background: rgba(22, 7, 3, .22); margin-bottom: .6rem;
}
.ed-team-item strong { display: block; font-size: 1rem; color: #FFFFFF; }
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


def _set_query(query: str, sync_results: bool = False) -> None:
    st.session_state["active_query"] = query
    st.session_state["active_search"] = True
    st.session_state["results_page"] = 1
    if sync_results:
        st.session_state["results_search_form_query"] = query
    st.session_state.pop("selected_doc_id", None)


def _render_styles() -> None:
    bg_uri = _bg_data_uri()
    if bg_uri:
        bg_css = (
            '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
            "background: linear-gradient(180deg, rgba(13, 1, 1, .36) 0%, rgba(13, 1, 1, .28) 55%, rgba(13, 1, 1, .58) 100%), "
            f'url("{bg_uri}") center bottom / cover no-repeat fixed, #0D0101 !important;'
            "}"
        )
    else:
        bg_css = (
            '[data-testid="stAppViewContainer"], [data-testid="stMain"] {'
            "background: radial-gradient(900px 460px at 50% 100%, rgba(255, 93, 0, .38), transparent 70%), #0D0101 !important;"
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
        q_col, btn_col = st.columns([5.6, 1.2], vertical_alignment="center")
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
        '<div class="ed-home-stage"><div class="ed-wordmark">EventDesk</div></div>',
        unsafe_allow_html=True,
    )
    _render_search_form("home_search_form")


def _render_result_card(hit: Any, images: dict[str, str]) -> None:
    document = hit.document
    item = _decorate(document)
    doc_id = str(item.get("doc_id") or "")
    url = _source_url(item)
    snippet_clean = _clean_snippet(hit.snippet or "")

    with st.container(border=True, key=f"res_card_{doc_id}"):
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
                f'<div class="ed-card-meta-row">'
                f'<span class="ed-cat-chip">{_safe(item.get("category"))}</span>'
                f'<span class="ed-card-meta">{_safe(item.get("date_label"))} · '
                f'{_safe(_location(item))} · {_safe(item.get("source"))}{score_part}</span>'
                f"</div>"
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


def _render_search(search_engine: SearchEngine, images: dict[str, str]) -> None:
    facets = search_engine.facets()
    _render_search_form("results_search_form", initial_query=st.session_state.get("active_query", ""))

    st.markdown("<div style='height:.7rem'></div>", unsafe_allow_html=True)
    controls = st.columns(4, vertical_alignment="bottom")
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

    query = st.session_state.get("active_query", "").strip()
    has_manual_filter = any((category != "Semua", province != "Semua", status != "Semua"))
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
                f'<p class="tabular" style="text-align:center;font-size:.86rem;font-weight:700;color:#FFFFFF;margin:0;">'
                f"{page_number} / {total_pages}</p>",
                unsafe_allow_html=True,
            )
        with next_col:
            if st.button("Berikutnya →", disabled=page_number >= total_pages, key="results_next", use_container_width=True):
                st.session_state["results_page"] = page_number + 1
                st.rerun()


def _events_by_day_for_month(documents: list[dict[str, Any]], year: int, month: int) -> dict[date, list[dict[str, Any]]]:
    month_start = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    month_end = date(year, month, last_day)
    by_day: dict[date, list[dict[str, Any]]] = {}

    for doc in documents:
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
        day_docs.sort(key=lambda d: d.get("title") or "")
    return by_day


def _render_calendar(search_engine: SearchEngine, images: dict[str, str]) -> None:
    today = _today_wib()
    if "cal_month_idx" not in st.session_state:
        if (today.year, today.month) in CORPUS_MONTHS:
            st.session_state["cal_month_idx"] = CORPUS_MONTHS.index((today.year, today.month))
        else:
            st.session_state["cal_month_idx"] = CORPUS_MONTHS.index((2026, 12))

    idx = st.session_state["cal_month_idx"]
    year, month = CORPUS_MONTHS[idx]

    by_day = _events_by_day_for_month(search_engine.documents, year, month)
    selected_date: date | None = st.session_state.get("cal_selected_date")
    if not selected_date or selected_date.year != year or selected_date.month != month:
        if today.year == year and today.month == month:
            selected_date = today
        elif by_day:
            selected_date = sorted(by_day)[0]
        else:
            selected_date = date(year, month, 1)
        st.session_state["cal_selected_date"] = selected_date

    # Jaga posisi kalender terpusat secara vertikal di tengah viewport tanpa ruang kosong berlebih
    st.markdown('<div style="height: clamp(0.5rem, 6vh, 3.2rem);"></div>', unsafe_allow_html=True)

    # Dua bubble putih solid sejajar (tinggi 560px), header < Bulan Tahun > langsung di dalam kalender
    cal_col, list_col = st.columns([1.0, 1.15], gap="large")
    with cal_col:
        with st.container(height=560, border=True, key="cal_grid_card"):
            h_prev, h_title, h_next = st.columns([0.65, 2.4, 0.65], vertical_alignment="center")
            with h_prev:
                if st.button("‹", disabled=idx <= 0, key="cal_nav_prev"):
                    st.session_state["cal_month_idx"] = idx - 1
                    st.session_state.pop("cal_selected_date", None)
                    st.rerun()
            with h_title:
                st.markdown(
                    f'<div style="text-align:center;font-size:1.2rem;font-weight:800;color:#160703;">'
                    f"{MONTH_SHORT[month]} {year}</div>",
                    unsafe_allow_html=True,
                )
            with h_next:
                if st.button("›", disabled=idx >= len(CORPUS_MONTHS) - 1, key="cal_nav_next"):
                    st.session_state["cal_month_idx"] = idx + 1
                    st.session_state.pop("cal_selected_date", None)
                    st.rerun()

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
                            st.markdown(
                                f'<div style="height:50px;display:flex;align-items:center;justify-content:center;'
                                f'color:#D2C6BC;font-size:.88rem;font-weight:500;">{day_obj.day}</div>',
                                unsafe_allow_html=True,
                            )
                            continue
                        day_events = by_day.get(day_obj, [])
                        if day_obj == selected_date:
                            prefix = "cal_day_sel_"
                        elif day_obj == today:
                            prefix = "cal_day_today_"
                        else:
                            prefix = "cal_day_"
                        if st.button(
                            str(day_obj.day),
                            key=f"{prefix}{day_obj.isoformat()}",
                            disabled=(not day_events and day_obj != today),
                        ):
                            st.session_state["cal_selected_date"] = day_obj
                            st.rerun()

    with list_col:
        day_events = by_day.get(selected_date, [])
        day_heading = f"{WEEKDAY_LONG_ID[selected_date.weekday()]}, {selected_date.day} {MONTH_LONG[selected_date.month]} {selected_date.year}"
        with st.container(height=560, border=True, key="cal_list_card"):
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:.75rem;">'
                f'<div class="tabular" style="font-size:1.15rem;font-weight:800;color:#160703;">{day_heading}</div>'
                f'<span class="ed-cat-chip tabular">{len(day_events)} agenda</span></div>',
                unsafe_allow_html=True,
            )
            if not day_events:
                st.info("Tidak ada agenda pada tanggal ini.")
            for ev in day_events:
                item = _decorate(ev)
                doc_id = str(item.get("doc_id") or "")
                url = _source_url(item)
                with st.container(border=True, key=f"cal_ev_card_{doc_id}"):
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
                            f'<div style="font-weight:800;font-size:.92rem;color:#160703;line-height:1.28;margin-bottom:.22rem;">'
                            f'{_safe(item.get("title"))}</div>'
                            f'<span class="ed-cat-chip">{_safe(item.get("category"))}</span> '
                            f'<span style="font-size:.76rem;color:#5C4338;font-weight:600;">{_safe(_location(item))}</span>',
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

    with st.container(border=True, key="detail_hero_card"):
        left_col, right_col = st.columns([1.3, 1.0], gap="large", vertical_alignment="center")
        with left_col:
            st.markdown(
                f'<span class="ed-detail-cat">{category}</span>'
                f'<div class="ed-detail-title">{_safe(item.get("title"))}</div>'
                f'<div class="ed-detail-meta">{_safe(item.get("date_label"))} · {_safe(_location(item))} · {_safe(item.get("source"))}</div>'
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
        '<h3 style="text-align:center;margin:1.75rem 0 .6rem;font-size:1.25rem;color:#FFFFFF;">Evaluasi Kinerja Retrieval</h3>',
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

    st.markdown("<div style='height:.65rem'></div>", unsafe_allow_html=True)
    presets = [
        ("Musik", "event yang banyak agenda musik nya"),
        ("Tari Aceh", "festival tari tradisional aceh"),
        ("Pameran Seni", "pameran seni desember 2026"),
    ]
    c_cols = st.columns([1, 1, 1, 1.4], vertical_alignment="bottom")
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

    query = st.session_state.get("compare_query", "").strip()
    if query:
        with st.spinner("Membandingkan peringkat…"):
            responses = search_engine.compare(
                query,
                top_k=8,
                category=None if category == "Semua" else category,
            )
        bm25_ids = {hit.document["doc_id"] for hit in responses["bm25"].hits}
        tfidf_ids = {hit.document["doc_id"] for hit in responses["tfidf"].hits}
        union, shared = bm25_ids | tfidf_ids, bm25_ids & tfidf_ids
        percent = 100 * len(shared) / len(union) if union else 0
        st.markdown(
            f'<div class="ed-overlap-box">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;">'
            f'<strong style="color:#160703;">Irisan Hasil Top-8</strong>'
            f'<span style="color:#C2410C;font-weight:800;">{len(shared)} / {len(union)} dokumen sama ({percent:.1f}%)</span></div>'
            f'<div class="ed-overlap-bar"><span class="ed-overlap-fill" style="width:{percent:.1f}%"></span></div>'
            f'<div style="display:flex;gap:1rem;font-size:.78rem;color:#5C4338;font-weight:700;">'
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
                with st.container(border=True, key=f"cmp_panel_{algorithm}"):
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem;">'
                        f'<strong style="font-size:1.05rem;color:#160703;">{label}</strong>'
                        f'<span class="ed-cat-chip tabular">{param_txt} · {response.elapsed_ms:.1f} ms</span></div>',
                        unsafe_allow_html=True,
                    )
                    if not response.hits:
                        st.info("Tidak ada dokumen yang cocok.")
                    for rank, hit in enumerate(response.hits, start=1):
                        item = _decorate(hit.document)
                        doc_id = str(item.get("doc_id") or "")
                        r_txt, r_btn = st.columns([3.8, 1.2], vertical_alignment="center")
                        with r_txt:
                            st.markdown(
                                f'<div class="tabular" style="padding:.35rem 0;border-bottom:1px solid #F0E1D3;">'
                                f'<strong style="font-size:.86rem;color:#160703;">#{rank} {_safe(item.get("title"))}</strong><br>'
                                f'<span style="font-size:.75rem;color:#5C4338;">{_safe(item.get("date_label"))} · {_safe(_location(item))} · Skor {hit.score:.3f}</span></div>',
                                unsafe_allow_html=True,
                            )
                        with r_btn:
                            st.button("Detail", key=f"cmp_{algorithm}_{doc_id}", use_container_width=True, on_click=_open_detail, args=(doc_id,))

    _render_evaluation()


def _render_about(search_engine: SearchEngine, stats: dict[str, Any]) -> None:
    meta = search_engine.meta
    st.markdown('<div style="height: clamp(0.5rem, 5vh, 2.8rem);"></div>', unsafe_allow_html=True)
    st.markdown('<h2 class="ed-section-title">Tentang EventDesk</h2>', unsafe_allow_html=True)

    bento_stats = [
        (stats["total"], "Dokumen", "1 halaman web = 1 dokumen", "ed-bento-dark"),
        (len(stats["sources"]), "Sumber Web", "Portal event & media resmi", "ed-bento-orange"),
        (meta.get("vocabulary", "—"), "Istilah Indeks", "Setelah stemming Sastrawi", "ed-bento-white"),
        ("2 Model", "Algoritma IR", "Okapi BM25 & TF-IDF Cosine", "ed-bento-dark"),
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
            f'<div class="ed-bento-panel ed-bento-white">'
            f'<div><h3>Arsitektur Mesin Pencari</h3>'
            f'<ul>'
            f'<li><strong>Pengindeksan:</strong> Cleaning, case folding, tokenisasi, stopword removal, stemming Sastrawi</li>'
            f'<li><strong>Struktur Data:</strong> Inverted index (<code>term → postings</code>, bobot judul 2×)</li>'
            f'<li><strong>Retrieval:</strong> Okapi BM25 (k1={_safe(meta.get("k1"))}, b={_safe(meta.get("b"))}) &amp; TF-IDF Cosine</li>'
            f'<li><strong>Rentang Korpus:</strong> 1 Sep 2026 – 31 Mar 2027</li>'
            f'</ul></div>'
            f'<div class="tabular" style="font-size:.82rem;color:#C2410C;font-weight:700;">Rata-rata panjang dokumen: {float(meta.get("avgdl", 0)):.1f} token</div>'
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
