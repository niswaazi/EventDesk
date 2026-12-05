"""Parser query alami berbahasa Indonesia.

Memisahkan tiga hal:
1. istilah teks yang dicari,
2. filter tanggal yang tersirat ("Desember 2026", "bulan ini"),
3. petunjuk kategori/status untuk penguatan skor.

Filter lokasi dan kategori eksplisit tetap disediakan di UI; kata lokasi
dalam query tidak dipaksa menjadi filter agar hasil tidak terlalu sempit.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from engine.text import analyze_list, surface_terms
from engine.text import clean_text

MONTHS = {
    "januari": 1,
    "februari": 2,
    "maret": 3,
    "april": 4,
    "mei": 5,
    "juni": 6,
    "juli": 7,
    "agustus": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "desember": 12,
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "jun": 6,
    "jul": 7,
    "agu": 8,
    "agt": 8,
    "sep": 9,
    "okt": 10,
    "nop": 11,
    "nov": 11,
    "des": 12,
}

_MONTH_ALT = "|".join(re.escape(name) for name in sorted(MONTHS, key=len, reverse=True))

_P_MONTH_YEAR = re.compile(
    rf"\b(?P<month>{_MONTH_ALT})\s+(?P<year>20\d{{2}})\b", re.IGNORECASE
)
_P_YEAR = re.compile(r"\b(?P<year>20\d{2})\b")
_P_MONTH_ONLY = re.compile(rf"\b(?P<month>{_MONTH_ALT})\b", re.IGNORECASE)

_RELATIVE = {
    "hari ini": "today",
    "besok": "tomorrow",
    "kemarin": "yesterday",
    "minggu ini": "this_week",
    "pekan ini": "this_week",
    "bulan ini": "this_month",
    "bulan depan": "next_month",
    "tahun ini": "this_year",
    "tahun depan": "next_year",
    "akhir pekan": "weekend",
}

CATEGORY_HINTS: dict[str, str] = {
    "festival": "Festival",
    "karnaval": "Festival",
    "karnival": "Festival",
    "pesta rakyat": "Festival",
    "tari": "Tari",
    "tarian": "Tari",
    "seudati": "Tari",
    "saman": "Tari",
    "ratoh": "Tari",
    "rapai": "Tari",
    "kecak": "Tari",
    "jaipong": "Tari",
    "teater": "Teater",
    "drama": "Teater",
    "musikal": "Teater",
    "wayang": "Teater",
    "pameran": "Pameran",
    "seni rupa": "Pameran",
    "lukisan": "Pameran",
    "galeri": "Pameran",
    "film": "Film",
    "sinema": "Film",
    "bioskop": "Film",
    "sastra": "Sastra",
    "puisi": "Sastra",
    "buku": "Sastra",
    "workshop": "Workshop",
    "lokakarya": "Workshop",
    "pelatihan": "Workshop",
    "seminar": "Workshop",
    "diskusi": "Workshop",
    "musik": "Musik",
    "konser": "Musik",
    "band": "Musik",
    "jazz": "Musik",
    "akustik": "Musik",
    "dangdut": "Musik",
    "orkestra": "Musik",
    "paduan suara": "Musik",
    "kuliner": "Kuliner",
    "makanan": "Kuliner",
    "gastronomi": "Kuliner",
    "kopi": "Kuliner",
    "bazar": "Kuliner",
}

_STATUS_HINTS: list[tuple[str, str]] = [
    ("sedang berlangsung", "ongoing"),
    ("masih berlangsung", "ongoing"),
    ("akan datang", "upcoming"),
    ("mendatang", "upcoming"),
    ("belum berlangsung", "upcoming"),
    ("sudah lewat", "past"),
    ("sudah selesai", "past"),
    ("telah berlangsung", "past"),
    ("telah selesai", "past"),
]


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    last = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last)


def _contains_phrase(haystack: str, phrase: str) -> bool:
    return f" {phrase} " in f" {haystack} "


def _extract_date(text: str, today: date) -> tuple[date | None, date | None, str]:
    """Kembalikan (start, end, teks tanpa frasa tanggal)."""
    remaining = text

    for phrase, key in sorted(_RELATIVE.items(), key=lambda pair: -len(pair[0])):
        if not _contains_phrase(text, phrase):
            continue
        remaining = remaining.replace(phrase, " ")
        if key == "today":
            return today, today, remaining
        if key == "tomorrow":
            value = today + timedelta(days=1)
            return value, value, remaining
        if key == "yesterday":
            value = today - timedelta(days=1)
            return value, value, remaining
        if key == "this_week":
            start = today - timedelta(days=today.weekday())
            return start, start + timedelta(days=6), remaining
        if key == "this_month":
            return (*_month_bounds(today.year, today.month), remaining)
        if key == "next_month":
            year = today.year + (1 if today.month == 12 else 0)
            month = 1 if today.month == 12 else today.month + 1
            return (*_month_bounds(year, month), remaining)
        if key == "this_year":
            return date(today.year, 1, 1), date(today.year, 12, 31), remaining
        if key == "next_year":
            return date(today.year + 1, 1, 1), date(today.year + 1, 12, 31), remaining
        if key == "weekend":
            days_until_saturday = (5 - today.weekday()) % 7
            start = today + timedelta(days=days_until_saturday)
            return start, start + timedelta(days=1), remaining

    match = _P_MONTH_YEAR.search(text)
    if match:
        month = MONTHS[match["month"].lower()]
        return (*_month_bounds(int(match["year"]), month), remaining.replace(match[0], " "))

    # "tahun baru 2027" mengacu pada malam pergantian tahun, bukan
    # sepanjang 2027. Jendela yang wajar: 29 Des 2026 – 2 Jan 2027.
    if _contains_phrase(text, "tahun baru"):
        match = _P_YEAR.search(text)
        year = int(match["year"]) if match else today.year + 1
        remaining = remaining.replace("tahun baru", " ")
        if match:
            remaining = remaining.replace(match[0], " ")
        return date(year - 1, 12, 29), date(year, 1, 2), remaining

    match = _P_YEAR.search(text)
    if match:
        year = int(match["year"])
        return date(year, 1, 1), date(year, 12, 31), remaining.replace(match[0], " ")

    match = _P_MONTH_ONLY.search(text)
    if match:
        month = MONTHS[match["month"].lower()]
        # Agustus-Desember masuk 2026, Januari-Juli masuk 2027.
        year = 2026 if month >= 8 else 2027
        return (*_month_bounds(year, month), remaining.replace(match[0], " "))

    return None, None, remaining


@dataclass
class ParsedQuery:
    raw: str
    terms: list[str] = field(default_factory=list)
    surface: list[str] = field(default_factory=list)
    date_from: date | None = None
    date_to: date | None = None
    category_hint: str | None = None
    status_hint: str | None = None
    aceh_hint: bool = False

    @property
    def is_empty(self) -> bool:
        return not self.terms


def parse_query(raw: str, today: date | None = None) -> ParsedQuery:
    today = today or date.today()
    text = clean_text(raw)

    date_from, date_to, without_date = _extract_date(text, today)

    category_hint = None
    padded = f" {without_date} "
    candidates: list[tuple[int, int, str]] = []
    for phrase, value in CATEGORY_HINTS.items():
        pos = padded.find(f" {phrase} ")
        if pos == -1:
            continue
        # Posisi lebih awal menang; bila sama, frasa lebih panjang menang.
        candidates.append((pos, -len(phrase), value))

    # "Festival" dan "karnaval" adalah format acara, bukan topik. Bila query
    # juga menyebut kategori yang lebih spesifik (tari, film, musik, ...),
    # petunjuk spesifik itulah yang dipakai.
    GENERIC_HINTS = {"Festival"}
    specific = [item for item in candidates if item[2] not in GENERIC_HINTS]
    pool = specific or candidates
    if pool:
        pool.sort()
        category_hint = pool[0][2]

    status_hint = None
    for phrase, value in _STATUS_HINTS:
        if _contains_phrase(text, phrase):
            status_hint = value
            break

    aceh_hint = _contains_phrase(text, "aceh")

    return ParsedQuery(
        raw=raw,
        terms=analyze_list(without_date),
        surface=surface_terms(without_date),
        date_from=date_from,
        date_to=date_to,
        category_hint=category_hint,
        status_hint=status_hint,
        aceh_hint=aceh_hint,
    )
