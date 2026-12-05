"""Preprocessing teks EventDesk.

Tahapan mengikuti kebutuhan tugas: cleaning, tokenization, stopword
removal, dan stemming (Sastrawi). Semua fungsi deterministik dan bisa
diperiksa ulang; tidak ada ringkasan atau label dari AI.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

# ---------------------------------------------------------------------------
# Pembersihan dan tokenisasi
# ---------------------------------------------------------------------------

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_TAG_RE = re.compile(r"<[^>]+>")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def clean_text(text: str) -> str:
    """Lowercase, buang URL/email/tag HTML, dan rapikan spasi."""
    if not text:
        return ""
    value = unicodedata.normalize("NFKC", str(text)).lower()
    value = _TAG_RE.sub(" ", value)
    value = _URL_RE.sub(" ", value)
    value = _EMAIL_RE.sub(" ", value)
    value = _NON_ALNUM_RE.sub(" ", value)
    return " ".join(value.split())


def tokenize(text: str) -> list[str]:
    """Ambil token alfanumerik dari teks yang sudah dibersihkan."""
    return _TOKEN_RE.findall(clean_text(text))


# ---------------------------------------------------------------------------
# Stopword
# ---------------------------------------------------------------------------

_SASTRAWI_STOPWORDS = set(
    StopWordRemoverFactory().get_stop_words()
)

# Tambahan kata fungsi yang lolos dari daftar Sastrawi, plus noise tata
# letak situs. Kata domain seperti "event", "acara", "musik", "tari",
# "budaya", dan "festival" sengaja TIDAK dimasukkan.
_EXTRA_STOPWORDS = {
    "ada",
    "adalah",
    "agar",
    "akan",
    "aku",
    "anda",
    "antara",
    "apa",
    "apabila",
    "apakah",
    "atas",
    "atau",
    "bagaimana",
    "bagi",
    "bahwa",
    "banyak",
    "baru",
    "beberapa",
    "begitu",
    "belum",
    "bisa",
    "boleh",
    "dalam",
    "dapat",
    "dari",
    "daripada",
    "dekat",
    "demi",
    "demikian",
    "dengar",
    "dia",
    "diantara",
    "diantaranya",
    "dimana",
    "dong",
    "dulu",
    "ialah",
    "jadi",
    "jika",
    "juga",
    "kalau",
    "kami",
    "kamu",
    "karena",
    "kata",
    "kepadanya",
    "ketika",
    "khususnya",
    "kini",
    "kita",
    "lalu",
    "lain",
    "lainnya",
    "maka",
    "manakala",
    "masih",
    "masing",
    "mau",
    "melainkan",
    "melalui",
    "memang",
    "mengapa",
    "mereka",
    "merupakan",
    "meski",
    "mungkin",
    "nya",
    "oleh",
    "para",
    "pernah",
    "pun",
    "saja",
    "sangat",
    "sebagai",
    "sebagainya",
    "sebaliknya",
    "secara",
    "sedang",
    "segera",
    "sejak",
    "sekali",
    "selain",
    "selama",
    "seluruh",
    "semua",
    "seolah",
    "seperti",
    "sepertinya",
    "sering",
    "serta",
    "siapa",
    "sini",
    "situ",
    "suatu",
    "sudah",
    "supaya",
    "tadi",
    "tak",
    "tanpa",
    "tapi",
    "telah",
    "tentang",
    "terhadap",
    "termasuk",
    "tersebut",
    "terus",
    "tetapi",
    "tiap",
    "tidak",
    "tiada",
    "yaitu",
    "ya",
    # noise tata letak / berita
    "baca",
    "simak",
    "editor",
    "penulis",
    "foto",
    "artikel",
    "berita",
    "halaman",
    "share",
    "bagikan",
    "copyright",
    "sumber",
    "gambar",
    "dok",
    "selengkapnya",
    "komentar",
    "iklan",
    "scroll",
    "bawah",
    "klik",
    "link",
    "unduh",
    "aplikasi",
}

STOPWORDS = frozenset(_SASTRAWI_STOPWORDS | _EXTRA_STOPWORDS)


# ---------------------------------------------------------------------------
# Stemming
# ---------------------------------------------------------------------------

_STEMMER = StemmerFactory().create_stemmer()
_stem_cache: dict[str, str] = {}


def stem(token: str) -> str:
    """Stem satu token dengan cache agar indeks cepat dibangun."""
    cached = _stem_cache.get(token)
    if cached is not None:
        return cached
    result = _STEMMER.stem(token)
    result = result.strip() or token
    _stem_cache[token] = result
    return result


def normalize_token(token: str) -> str:
    """Buang token yang tidak informatif sebelum stemming."""
    if len(token) < 2:
        return ""
    if token.isdigit():
        # Pertahankan tahun (2026, 2027). Angka lain biasanya harga/jam.
        return token if len(token) == 4 and token[:2] in {"19", "20"} else ""
    return token


@lru_cache(maxsize=4096)
def analyze(text: str) -> tuple[str, ...]:
    """Cleaning -> tokenization -> stopword -> stemming.

    Mengembalikan tuple agar aman dipakai sebagai cache key / nilai tetap.
    """
    result: list[str] = []
    for token in tokenize(text):
        token = normalize_token(token)
        if not token or token in STOPWORDS:
            continue
        stemmed = stem(token)
        if stemmed and stemmed not in STOPWORDS:
            result.append(stemmed)
    return tuple(result)


def analyze_list(text: str) -> list[str]:
    return list(analyze(text))


def surface_terms(text: str) -> list[str]:
    """Kata asli (tanpa stemming) untuk sorotan cuplikan."""
    terms: list[str] = []
    for token in tokenize(text):
        token = normalize_token(token)
        if not token or token in STOPWORDS:
            continue
        if token not in terms:
            terms.append(token)
    return terms
