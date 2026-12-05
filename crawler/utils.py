"""Utilitas pembersihan teks, tanggal, lokasi, dan kategori.

Modul ini sengaja tidak memakai AI. Semua label diambil dari pola dan
kata kunci yang dapat diperiksa ulang oleh anggota kelompok.
"""

from __future__ import annotations

import calendar
import hashlib
import html
import re
import unicodedata
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any, Iterable
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Teks
# ---------------------------------------------------------------------------

_WHITESPACE_RE = re.compile(r"\s+")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_whitespace(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = _CONTROL_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def strip_html(raw_html: str) -> str:
    """Buang tag dan elemen non-konten, lalu kembalikan teks bersih."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "lxml")
    for tag in soup(
        [
            "script",
            "style",
            "noscript",
            "svg",
            "nav",
            "footer",
            "header",
            "aside",
            "form",
            "iframe",
            "button",
        ]
    ):
        tag.decompose()
    return normalize_whitespace(soup.get_text(" ", strip=True))


def truncate(text: str, max_chars: int = 240) -> str:
    text = normalize_whitespace(text)
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "…"


def canonical_url(url: str) -> str:
    parsed = urlparse(url.strip())
    query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not k.lower().startswith(("utm_", "fbclid", "gclid", "mc_", "ref"))
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower() or "https",
            parsed.netloc.lower(),
            path,
            "",
            urlencode(query),
            "",
        )
    )


def sha1_text(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8", errors="replace")).hexdigest()


def make_doc_id(source_slug: str, url: str) -> str:
    return f"{source_slug}-{sha1_text(canonical_url(url))[:12]}"


def url_slug(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    return path.rsplit("/", 1)[-1] if path else ""


def url_keyword_match(url: str, keywords: Iterable[str]) -> bool:
    slug = url_slug(url).lower()
    return any(k in slug for k in keywords)


# ---------------------------------------------------------------------------
# Tanggal Indonesia
# ---------------------------------------------------------------------------

MONTHS: dict[str, int] = {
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

_MONTH_ALT = "|".join(re.escape(k) for k in sorted(MONTHS, key=len, reverse=True))

# Nama hari sering muncul di antara dua tanggal, mis. "Kam, 10 Des 2026 –
# Min, 13 Des 2026". Dibuang agar pola rentang bisa membaca keduanya.
_WEEKDAY_RE = re.compile(
    r"\b(?:senin|selasa|rabu|kamis|jumat|sabtu|minggu|kam|sen|rab|jum|sab|min)\b[,.]?\s*",
    re.IGNORECASE,
)

# Rentang lintas bulan: 10 Desember 2026 – 3 Januari 2027
_P_CROSS = re.compile(
    rf"(?P<d1>\d{{1,2}})\s+(?P<m1>{_MONTH_ALT})\s+(?P<y1>\d{{4}})"
    rf"\s*(?:-|–|—|s\.?d\.?|sampai|hingga)\s*"
    rf"(?P<d2>\d{{1,2}})\s+(?P<m2>{_MONTH_ALT})\s+(?P<y2>\d{{4}})",
    re.IGNORECASE,
)

# Rentang dalam bulan yang sama: 10–13 Desember 2026
_P_SAME = re.compile(
    rf"(?P<d1>\d{{1,2}})\s*(?:-|–|—|s\.?d\.?|sampai|hingga)\s*"
    rf"(?P<d2>\d{{1,2}})\s+(?P<m>{_MONTH_ALT})\s+(?P<y>\d{{4}})",
    re.IGNORECASE,
)

# Tanggal tunggal: 11 September 2026
_P_SINGLE = re.compile(
    rf"(?P<d>\d{{1,2}})\s+(?P<m>{_MONTH_ALT})\s+(?P<y>\d{{4}})",
    re.IGNORECASE,
)

# Rentang tanpa tahun di awal: 28 Desember – 2 Januari 2027
_P_CROSS_NO_YEAR = re.compile(
    rf"(?P<d1>\d{{1,2}})\s+(?P<m1>{_MONTH_ALT})"
    rf"\s*(?:-|–|—|s\.?d\.?|sampai|hingga)\s*"
    rf"(?P<d2>\d{{1,2}})\s+(?P<m2>{_MONTH_ALT})\s+(?P<y2>\d{{4}})",
    re.IGNORECASE,
)

# Rentang tanpa tahun sama sekali: 10–13 Desember
_P_SAME_NO_YEAR = re.compile(
    rf"(?P<d1>\d{{1,2}})\s*(?:-|–|—|s\.?d\.?|sampai|hingga)\s*"
    rf"(?P<d2>\d{{1,2}})\s+(?P<m>{_MONTH_ALT})\b",
    re.IGNORECASE,
)

# Tanggal tunggal tanpa tahun: 11 September
_P_SINGLE_NO_YEAR = re.compile(
    rf"(?P<d>\d{{1,2}})\s+(?P<m>{_MONTH_ALT})\b",
    re.IGNORECASE,
)

# ISO: 2026-09-11 atau 2026-09-11T10:00:00
_P_ISO = re.compile(r"(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})")

# Numerik Indonesia: 11/9/2026 atau 11-09-2026
_P_NUMERIC = re.compile(r"(?P<d>\d{1,2})[/-](?P<m>\d{1,2})[/-](?P<y>\d{4})")

# Bulan dan tahun saja: Desember 2026
_P_MONTH_YEAR = re.compile(
    rf"\b(?P<m>{_MONTH_ALT})\s+(?P<y>\d{{4}})\b", re.IGNORECASE
)


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _month_number(token: str) -> int | None:
    return MONTHS.get(token.lower().strip(".,"))


def parse_date_text(value: str | None, default_year: int | None = None) -> date | None:
    """Ambil satu tanggal dari teks bebas."""
    if not value:
        return None
    text = normalize_whitespace(str(value))
    start, _ = extract_date_range(text, default_year=default_year)
    return start


def parse_iso_date(value: str | None) -> date | None:
    if not value:
        return None
    text = str(value).strip()
    match = _P_ISO.search(text)
    if match:
        return _safe_date(int(match["y"]), int(match["m"]), int(match["d"]))
    return None


def parse_published_date(value: str | None) -> date | None:
    """Tanggal terbit dari ISO, RFC 2822, atau teks Indonesia."""
    if not value:
        return None
    text = str(value).strip()
    iso = parse_iso_date(text)
    if iso:
        return iso
    try:
        return parsedate_to_datetime(text).date()
    except (TypeError, ValueError, OverflowError):
        pass
    return parse_date_text(text)


def month_bounds(year: int, month: int) -> tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def extract_date_range(
    text: str | None, default_year: int | None = None
) -> tuple[date | None, date | None]:
    """Ekstrak rentang tanggal event dari teks.

    Urutan pola: lintas bulan -> rentang bulan sama -> tanggal tunggal ->
    ISO -> numerik -> bulan/tahun. Ini sengaja mendahulukan rentang karena
    event budaya sering ditulis "10–13 Desember 2026".
    """
    if not text:
        return None, None
    text = normalize_whitespace(str(text))
    # Samakan variasi dash agar pola cukup menangani satu bentuk.
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    text = _WEEKDAY_RE.sub(" ", text)
    text = normalize_whitespace(text)
    fallback_year = default_year or date.today().year

    match = _P_CROSS.search(text)
    if match:
        start = _safe_date(
            int(match["y1"]), _month_number(match["m1"]) or 0, int(match["d1"])
        )
        end = _safe_date(
            int(match["y2"]), _month_number(match["m2"]) or 0, int(match["d2"])
        )
        if start and end:
            return start, end

    match = _P_SAME.search(text)
    if match:
        month = _month_number(match["m"]) or 0
        start = _safe_date(int(match["y"]), month, int(match["d1"]))
        end = _safe_date(int(match["y"]), month, int(match["d2"]))
        if start and end:
            return start, end

    match = _P_CROSS_NO_YEAR.search(text)
    if match:
        start = _safe_date(
            fallback_year, _month_number(match["m1"]) or 0, int(match["d1"])
        )
        end = _safe_date(
            int(match["y2"]), _month_number(match["m2"]) or 0, int(match["d2"])
        )
        if start and end:
            if end < start:
                # Rentang melewati tahun baru.
                start = _safe_date(
                    int(match["y2"]), _month_number(match["m1"]) or 0, int(match["d1"])
                )
            if start and end:
                return start, end

    match = _P_SAME_NO_YEAR.search(text)
    if match:
        month = _month_number(match["m"]) or 0
        start = _safe_date(fallback_year, month, int(match["d1"]))
        end = _safe_date(fallback_year, month, int(match["d2"]))
        if start and end:
            return start, end

    match = _P_SINGLE.search(text)
    if match:
        single = _safe_date(
            int(match["y"]), _month_number(match["m"]) or 0, int(match["d"])
        )
        if single:
            return single, single

    match = _P_SINGLE_NO_YEAR.search(text)
    if match:
        single = _safe_date(
            fallback_year, _month_number(match["m"]) or 0, int(match["d"])
        )
        if single:
            return single, single

    match = _P_ISO.search(text)
    if match:
        single = _safe_date(int(match["y"]), int(match["m"]), int(match["d"]))
        if single:
            return single, single

    match = _P_NUMERIC.search(text)
    if match:
        single = _safe_date(int(match["y"]), int(match["m"]), int(match["d"]))
        if single:
            return single, single

    match = _P_MONTH_YEAR.search(text)
    if match:
        month = _month_number(match["m"]) or 0
        if month:
            return month_bounds(int(match["y"]), month)

    return None, None


# ---------------------------------------------------------------------------
# Lokasi
# ---------------------------------------------------------------------------

# Kunci dicocokkan dari yang paling panjang agar "Aceh Besar" tidak menjadi "Aceh".
ACEH_PLACES: dict[str, tuple[str, str]] = {
    "banda aceh": ("Banda Aceh", "Aceh"),
    "lhokseumawe": ("Lhokseumawe", "Aceh"),
    "langsa": ("Langsa", "Aceh"),
    "sabang": ("Sabang", "Aceh"),
    "subulussalam": ("Subulussalam", "Aceh"),
    "aceh besar": ("Aceh Besar", "Aceh"),
    "pidie jaya": ("Pidie Jaya", "Aceh"),
    "pidie": ("Pidie", "Aceh"),
    "bireuen": ("Bireuen", "Aceh"),
    "aceh utara": ("Aceh Utara", "Aceh"),
    "aceh timur": ("Aceh Timur", "Aceh"),
    "aceh barat daya": ("Aceh Barat Daya", "Aceh"),
    "aceh barat": ("Aceh Barat", "Aceh"),
    "aceh selatan": ("Aceh Selatan", "Aceh"),
    "aceh singkil": ("Aceh Singkil", "Aceh"),
    "aceh tamiang": ("Aceh Tamiang", "Aceh"),
    "aceh tengah": ("Aceh Tengah", "Aceh"),
    "aceh tenggara": ("Aceh Tenggara", "Aceh"),
    "gayo lues": ("Gayo Lues", "Aceh"),
    "nagan raya": ("Nagan Raya", "Aceh"),
    "simeulue": ("Simeulue", "Aceh"),
    "bener meriah": ("Bener Meriah", "Aceh"),
    "aceh jaya": ("Aceh Jaya", "Aceh"),
    "meulaboh": ("Aceh Barat", "Aceh"),
    "takengon": ("Aceh Tengah", "Aceh"),
    "kutacane": ("Aceh Tenggara", "Aceh"),
    "calang": ("Aceh Jaya", "Aceh"),
    "aceh": ("Aceh", "Aceh"),
}

CITY_PROVINCES: dict[str, tuple[str, str]] = {
    "jakarta pusat": ("Jakarta Pusat", "DKI Jakarta"),
    "jakarta selatan": ("Jakarta Selatan", "DKI Jakarta"),
    "jakarta barat": ("Jakarta Barat", "DKI Jakarta"),
    "jakarta timur": ("Jakarta Timur", "DKI Jakarta"),
    "jakarta utara": ("Jakarta Utara", "DKI Jakarta"),
    "jakarta": ("Jakarta", "DKI Jakarta"),
    "bandung": ("Bandung", "Jawa Barat"),
    "bogor": ("Bogor", "Jawa Barat"),
    "depok": ("Depok", "Jawa Barat"),
    "bekasi": ("Bekasi", "Jawa Barat"),
    "tangerang": ("Tangerang", "Banten"),
    "serang": ("Serang", "Banten"),
    "yogyakarta": ("Yogyakarta", "DI Yogyakarta"),
    "jogjakarta": ("Yogyakarta", "DI Yogyakarta"),
    "jogja": ("Yogyakarta", "DI Yogyakarta"),
    "solo": ("Surakarta", "Jawa Tengah"),
    "surakarta": ("Surakarta", "Jawa Tengah"),
    "semarang": ("Semarang", "Jawa Tengah"),
    "magelang": ("Magelang", "Jawa Tengah"),
    "purwokerto": ("Purwokerto", "Jawa Tengah"),
    "surabaya": ("Surabaya", "Jawa Timur"),
    "malang": ("Malang", "Jawa Timur"),
    "batu": ("Batu", "Jawa Timur"),
    "sidoarjo": ("Sidoarjo", "Jawa Timur"),
    "gresik": ("Gresik", "Jawa Timur"),
    "jember": ("Jember", "Jawa Timur"),
    "banyuwangi": ("Banyuwangi", "Jawa Timur"),
    "kediri": ("Kediri", "Jawa Timur"),
    "madiun": ("Madiun", "Jawa Timur"),
    "blitar": ("Blitar", "Jawa Timur"),
    "tulungagung": ("Tulungagung", "Jawa Timur"),
    "denpasar": ("Denpasar", "Bali"),
    "badung": ("Badung", "Bali"),
    "gianyar": ("Gianyar", "Bali"),
    "bali": ("Bali", "Bali"),
    "mataram": ("Mataram", "Nusa Tenggara Barat"),
    "lombok": ("Lombok", "Nusa Tenggara Barat"),
    "kupang": ("Kupang", "Nusa Tenggara Timur"),
    "ende": ("Ende", "Nusa Tenggara Timur"),
    "labuan bajo": ("Labuan Bajo", "Nusa Tenggara Timur"),
    "medan": ("Medan", "Sumatera Utara"),
    "samosir": ("Samosir", "Sumatera Utara"),
    "padang": ("Padang", "Sumatera Barat"),
    "bukittinggi": ("Bukittinggi", "Sumatera Barat"),
    "pekanbaru": ("Pekanbaru", "Riau"),
    "batam": ("Batam", "Kepulauan Riau"),
    "palembang": ("Palembang", "Sumatera Selatan"),
    "bandar lampung": ("Bandar Lampung", "Lampung"),
    "bengkulu": ("Bengkulu", "Bengkulu"),
    "jambi": ("Jambi", "Jambi"),
    "pangkal pinang": ("Pangkal Pinang", "Bangka Belitung"),
    "balikpapan": ("Balikpapan", "Kalimantan Timur"),
    "samarinda": ("Samarinda", "Kalimantan Timur"),
    "banjarmasin": ("Banjarmasin", "Kalimantan Selatan"),
    "pontianak": ("Pontianak", "Kalimantan Barat"),
    "palangkaraya": ("Palangkaraya", "Kalimantan Tengah"),
    "tarakan": ("Tarakan", "Kalimantan Utara"),
    "makassar": ("Makassar", "Sulawesi Selatan"),
    "parepare": ("Parepare", "Sulawesi Selatan"),
    "palopo": ("Palopo", "Sulawesi Selatan"),
    "manado": ("Manado", "Sulawesi Utara"),
    "bitung": ("Bitung", "Sulawesi Utara"),
    "tomohon": ("Tomohon", "Sulawesi Utara"),
    "palu": ("Palu", "Sulawesi Tengah"),
    "poso": ("Poso", "Sulawesi Tengah"),
    "kendari": ("Kendari", "Sulawesi Tenggara"),
    "bau-bau": ("Bau-Bau", "Sulawesi Tenggara"),
    "gorontalo": ("Gorontalo", "Gorontalo"),
    "mamuju": ("Mamuju", "Sulawesi Barat"),
    "ambon": ("Ambon", "Maluku"),
    "ternate": ("Ternate", "Maluku Utara"),
    "tidore": ("Tidore", "Maluku Utara"),
    "jayapura": ("Jayapura", "Papua"),
    "sorong": ("Sorong", "Papua Barat"),
    "merauke": ("Merauke", "Papua"),
    "timika": ("Timika", "Papua"),
}

PROVINCES = {
    "aceh",
    "sumatera utara",
    "sumatera barat",
    "riau",
    "kepulauan riau",
    "jambi",
    "sumatera selatan",
    "bangka belitung",
    "bengkulu",
    "lampung",
    "dki jakarta",
    "jawa barat",
    "jawa tengah",
    "di yogyakarta",
    "jawa timur",
    "banten",
    "bali",
    "nusa tenggara barat",
    "nusa tenggara timur",
    "kalimantan barat",
    "kalimantan tengah",
    "kalimantan selatan",
    "kalimantan timur",
    "kalimantan utara",
    "sulawesi utara",
    "sulawesi tengah",
    "sulawesi selatan",
    "sulawesi tenggara",
    "gorontalo",
    "sulawesi barat",
    "maluku",
    "maluku utara",
    "papua",
    "papua barat",
}

COUNTRY_NAMES: dict[str, str] = {
    "malaysia": "Malaysia",
    "singapura": "Singapura",
    "singapore": "Singapura",
    "thailand": "Thailand",
    "australia": "Australia",
    "jepang": "Jepang",
    "japan": "Jepang",
    "korea selatan": "Korea Selatan",
    "south korea": "Korea Selatan",
    "korea": "Korea Selatan",
    "india": "India",
    "belanda": "Belanda",
    "netherlands": "Belanda",
    "amerika serikat": "Amerika Serikat",
    "united states": "Amerika Serikat",
    "inggris": "Inggris",
    "united kingdom": "Inggris",
    "prancis": "Prancis",
    "france": "Prancis",
    "jerman": "Jerman",
    "germany": "Jerman",
    "arab saudi": "Arab Saudi",
    "saudi arabia": "Arab Saudi",
    "mesir": "Mesir",
    "egypt": "Mesir",
    "turki": "Turki",
    "turkey": "Turki",
    "taiwan": "Taiwan",
    "hong kong": "Hong Kong",
    "china": "Tiongkok",
    "tiongkok": "Tiongkok",
}


def _sorted_keys(mapping: dict[str, Any]) -> list[str]:
    return sorted(mapping, key=len, reverse=True)


_ACEH_KEYS = _sorted_keys(ACEH_PLACES)
_CITY_KEYS = _sorted_keys(CITY_PROVINCES)
_COUNTRY_KEYS = _sorted_keys(COUNTRY_NAMES)

# Kata yang terlalu pendek/umum tidak dicari di badan teks, hanya di judul
# atau kolom lokasi. Contoh: "batu" (benda) vs Kota Batu, "solo" (bermain
# sendiri) vs Kota Surakarta, "ende" (kata umum) vs Kabupaten Ende.
_SHORT_CITY_BODY_ALLOW = {"bali"}

_NONWORD_RE = re.compile(r"[^a-z0-9]+")


def normalize_match_text(value: str) -> str:
    """Huruf kecil, tanda baca jadi spasi, satu spasi antar kata."""
    return " " + _NONWORD_RE.sub(" ", (value or "").lower()).strip() + " "


def phrase_in(text: str, phrase: str) -> bool:
    """Cek frasa sebagai kata utuh, bukan potongan kata.

    Mencegah "tari" cocok di "peserta"/"sejarah" dan "ende" di "kendala".
    """
    needle = normalize_match_text(phrase).strip()
    if not needle:
        return False
    return f" {needle} " in normalize_match_text(text)



def extract_location(
    *texts: str, structured: dict[str, Any] | None = None
) -> tuple[str, str, str, str]:
    """Kembalikan (city, province, country, raw)."""
    raw_parts: list[str] = []
    if structured:
        address = structured.get("address") if isinstance(structured.get("address"), dict) else {}
        raw_parts.extend(
            str(value)
            for value in (
                structured.get("name"),
                address.get("addressLocality"),
                address.get("addressRegion"),
                address.get("addressCountry"),
            )
            if value
        )
    raw_parts.extend(str(t) for t in texts if t)
    raw = truncate(" | ".join(raw_parts), 180)

    # Judul dan kolom lokasi boleh mencocokkan semua nama tempat. Badan teks
    # hanya untuk nama yang cukup khas agar tidak salah kota.
    title_text = str(texts[0]) if texts else ""
    body_text = str(texts[1]) if len(texts) > 1 else ""
    extra_text = " ".join(str(t) for t in texts[2:] if t)
    title_scope = f"{title_text} {extra_text}"
    body_scope = body_text

    if structured:
        address = structured.get("address") if isinstance(structured.get("address"), dict) else {}
        locality = str(address.get("addressLocality") or "").strip()
        region = str(address.get("addressRegion") or "").strip()
        country = str(address.get("addressCountry") or "").strip()
        name = str(structured.get("name") or "").strip()
        combined = f"{name} {locality} {region} {country}"

        if phrase_in(combined, "aceh"):
            for key in _ACEH_KEYS:
                if phrase_in(combined, key):
                    city, province = ACEH_PLACES[key]
                    return city, province, "Indonesia", raw
            return locality or "Aceh", "Aceh", "Indonesia", raw
        if locality:
            province = region
            for key in _CITY_KEYS:
                if phrase_in(locality, key):
                    mapped_city, mapped_province = CITY_PROVINCES[key]
                    return mapped_city, province or mapped_province, country or "Indonesia", raw
            return locality, province, country or "Indonesia", raw
        if region:
            return "", region, country or "Indonesia", raw
        if country and country.lower() not in {"indonesia", "id"}:
            return name, "", country, raw

    for key in _ACEH_KEYS:
        if phrase_in(f"{title_scope} {body_scope}", key):
            city, province = ACEH_PLACES[key]
            return city, province, "Indonesia", raw

    # Nama kota di judul/kolom lokasi lebih dipercaya.
    for key in _CITY_KEYS:
        if phrase_in(title_scope, key):
            city, province = CITY_PROVINCES[key]
            return city, province, "Indonesia", raw

    # Di badan teks, lewati nama pendek yang rawan salah makna.
    for key in _CITY_KEYS:
        if len(key) <= 4 and key not in _SHORT_CITY_BODY_ALLOW:
            continue
        if phrase_in(body_scope, key):
            city, province = CITY_PROVINCES[key]
            return city, province, "Indonesia", raw

    for key in _COUNTRY_KEYS:
        if phrase_in(f"{title_scope} {body_scope}", key):
            return "", "", COUNTRY_NAMES[key], raw

    for province in sorted(PROVINCES, key=len, reverse=True):
        if province != "aceh" and phrase_in(f"{title_scope} {body_scope}", province):
            return "", province.title(), "Indonesia", raw

    return "", "", "Indonesia", raw


def is_aceh_location(city: str, province: str, text: str = "") -> bool:
    return province.strip().lower() == "aceh" or phrase_in(
        f"{city} {province} {text}", "aceh"
    )


# ---------------------------------------------------------------------------
# Kategori dan tag
# ---------------------------------------------------------------------------

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Festival",
        (
            "festival",
            "karnaval",
            "karnival",
            "pesta rakyat",
            "pesta budaya",
            "perayaan",
            "fiesta",
            "fest ",
            "festivalisasi",
        ),
    ),
    (
        "Tari",
        (
            "tari",
            "tarian",
            "dance",
            "seudati",
            "saman",
            "likok",
            "ratoh",
            "rapai",
            "ranup",
            "kecak",
            "jaipong",
            "gambyong",
            "legong",
            "barong",
            "sanggar",
        ),
    ),
    (
        "Teater",
        (
            "teater",
            "theater",
            "drama",
            "musikal",
            "wayang",
            "pantomim",
            "lakon",
            "opera",
            "pertunjukan teater",
        ),
    ),
    (
        "Pameran",
        (
            "pameran",
            "exhibition",
            "expo",
            "galeri",
            "seni rupa",
            "lukisan",
            "instalasi",
            "museum",
            "arsip",
            "fotografi",
        ),
    ),
    (
        "Film",
        (
            "film",
            "layar",
            "sinema",
            "bioskop",
            "screening",
            "pemutaran",
            "festival film",
        ),
    ),
    (
        "Sastra",
        (
            "sastra",
            "buku",
            "puisi",
            "literasi",
            "dongeng",
            "cerpen",
            "novel",
            "peluncuran buku",
            "diskusi buku",
        ),
    ),
    (
        "Workshop",
        (
            "workshop",
            "lokakarya",
            "pelatihan",
            "bengkel",
            "kelas",
            "seminar",
            "talkshow",
            "simposium",
            "konferensi",
            "diskusi",
        ),
    ),
    (
        "Musik",
        (
            "musik",
            "konser",
            "concert",
            "band",
            "penyanyi",
            "orkestra",
            "orchestra",
            "jazz",
            "akustik",
            "dj",
            "rave",
            "gigs",
            "showcase",
            "album",
            "paduan suara",
            "nasyid",
            "dangdut",
            "rock",
            "pop",
            "indie",
            "choir",
            "symphony",
            "simfoni",
        ),
    ),
    (
        "Kuliner",
        (
            "kuliner",
            "makanan",
            "gastronomi",
            "kopi",
            "bazar",
            "umkm",
            "masakan",
            "pasar rakyat",
            "food festival",
        ),
    ),
]

TAG_TERMS = (
    "Aceh",
    "Budaya",
    "Seni",
    "Festival",
    "Musik",
    "Konser",
    "Tari",
    "Teater",
    "Pameran",
    "Film",
    "Sastra",
    "Kuliner",
    "Workshop",
    "Ramadan",
    "Maulid",
    "HUT",
    "Karnaval",
    "Tradisional",
    "Modern",
)


def classify_category(title: str, body: str = "", tags: Iterable[str] = ()) -> str:
    """Tentukan kategori dengan bukti dari judul lebih diutamakan.

    Badan artikel sering memuat teks daftar/artikel terkait, sehingga satu
    kata nyasar (mis. "musik" di daftar berita lain) tidak boleh langsung
    menentukan kategori. Bukti dari badan hanya dipakai bila judul/tag tidak
    memberi petunjuk dan muncul sedikitnya dua kata kunci berbeda.
    """
    title_text = f"{title} {' '.join(str(t) for t in tags)}"
    body_text = (body or "")[:1800]
    scores: dict[str, int] = {}

    for category, keywords in CATEGORY_RULES:
        title_hits = 0
        body_hits = 0
        for keyword in keywords:
            keyword = keyword.strip()
            if not keyword:
                continue
            if phrase_in(title_text, keyword):
                title_hits += 1
            elif phrase_in(body_text, keyword):
                body_hits += 1
        if title_hits:
            scores[category] = title_hits * 3 + body_hits
        elif body_hits >= 2:
            scores[category] = body_hits

    if not scores:
        return "Budaya"

    # Prioritaskan kategori yang lebih spesifik saat skor sama.
    order = {name: index for index, (name, _) in enumerate(CATEGORY_RULES)}
    return max(scores, key=lambda name: (scores[name], -order[name]))


def extract_tags(
    title: str,
    body: str = "",
    source_tags: Iterable[str] = (),
    category: str | None = None,
) -> list[str]:
    haystack = f"{title} {body}".lower()
    tags: list[str] = []

    if category:
        tags.append(category)

    for term in TAG_TERMS:
        if phrase_in(haystack, term) and term not in tags:
            tags.append(term)

    for raw in source_tags:
        value = normalize_whitespace(str(raw)).strip(" #")
        if value and len(value) <= 40 and value.lower() not in {t.lower() for t in tags}:
            tags.append(value)

    # Buang tag yang terlalu umum/duplikatif.
    cleaned: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        key = tag.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(tag)
    return cleaned[:10]


# ---------------------------------------------------------------------------
# Status dan filter
# ---------------------------------------------------------------------------


def status_for(
    event_start: date | None, event_end: date | None, today: date | None = None
) -> str:
    today = today or date.today()
    if not event_start and not event_end:
        return "unknown"
    start = event_start or event_end
    end = event_end or event_start
    assert start is not None and end is not None
    if today < start:
        return "upcoming"
    if start <= today <= end:
        return "ongoing"
    return "past"


def intersects_range(
    event_start: date | None,
    event_end: date | None,
    range_start: date,
    range_end: date,
) -> bool:
    if event_start and event_end:
        return event_start <= range_end and event_end >= range_start
    if event_start:
        return range_start <= event_start <= range_end
    if event_end:
        return range_start <= event_end <= range_end
    return False


def date_to_iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def target_range_years() -> tuple[int, int]:
    return 2026, 2027


def add_days(value: date, days: int) -> date:
    return value + timedelta(days=days)


# ---------------------------------------------------------------------------
# Snippet
# ---------------------------------------------------------------------------


def html_snippet(body: str, terms: Iterable[str], width: int = 260) -> str:
    """Sorot kata kunci pada cuplikan teks, aman untuk HTML."""
    body = normalize_whitespace(body)
    terms = [t for t in terms if t]
    if not body:
        return ""
    lower = body.lower()
    positions = [lower.find(term.lower()) for term in terms if term]
    positions = [p for p in positions if p >= 0]
    start = max(0, (min(positions) if positions else 0) - 70)
    snippet = body[start : start + width]
    escaped = html.escape(snippet)

    for term in sorted(set(terms), key=len, reverse=True):
        if not term:
            continue
        escaped = re.sub(
            re.escape(html.escape(term)),
            lambda m: f"<mark>{m.group(0)}</mark>",
            escaped,
            flags=re.IGNORECASE,
        )
    prefix = "…" if start > 0 else ""
    suffix = "…" if start + width < len(body) else ""
    return f"{prefix}{escaped}{suffix}"
