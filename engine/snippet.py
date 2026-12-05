"""Cuplikan hasil pencarian dengan sorotan kata kunci."""

from __future__ import annotations

import html
import re
from typing import Iterable

from engine.text import clean_text


def make_snippet(text: str, terms: Iterable[str], width: int = 280) -> str:
    """Ambil potongan di sekitar kata pertama yang cocok, lalu sorot.

    Aman untuk HTML karena teks di-escape lebih dulu.
    """
    body = (text or "").strip()
    terms = [term for term in terms if term and len(term) >= 3]
    if not body:
        return ""
    if not terms:
        return html.escape(body[:width].rstrip()) + ("…" if len(body) > width else "")

    lower = body.lower()
    positions = [lower.find(term.lower()) for term in terms]
    positions = [pos for pos in positions if pos >= 0]
    start = max(0, (min(positions) if positions else 0) - 80)
    snippet = body[start : start + width]
    escaped = html.escape(snippet)

    for term in sorted(set(terms), key=len, reverse=True):
        escaped = re.sub(
            re.escape(html.escape(term)),
            lambda match: f"<mark>{match.group(0)}</mark>",
            escaped,
            flags=re.IGNORECASE,
        )

    prefix = "…" if start > 0 else ""
    suffix = "…" if start + width < len(body) else ""
    return f"{prefix}{escaped}{suffix}"
