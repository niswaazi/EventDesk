"""Model dokumen korpus EventDesk."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Document:
    doc_id: str
    url: str
    source: str
    source_type: str
    title: str
    description: str
    body: str
    published_at: str | None = None
    event_start: str | None = None
    event_end: str | None = None
    location_raw: str = ""
    city: str = ""
    province: str = ""
    country: str = "Indonesia"
    category: str = "Budaya"
    tags: list[str] = field(default_factory=list)
    is_aceh: bool = False
    status: str = "unknown"
    crawled_at: str = ""
    raw_path: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Document":
        allowed = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in allowed})
