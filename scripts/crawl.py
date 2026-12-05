"""CLI crawling EventDesk.

Contoh:
    python scripts/crawl.py --sources disbudpar,humas,infokonser
    python scripts/crawl.py --refresh --target 400
    python scripts/crawl.py --limit infokonser=120,iccn=40
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import TARGET_DOCS  # noqa: E402
from crawler.pipeline import DEFAULT_LIMITS, SOURCE_REGISTRY, run_crawl  # noqa: E402


def parse_limits(values: list[str] | None) -> dict[str, int]:
    limits: dict[str, int] = {}
    for value in values or []:
        if "=" not in value:
            raise argparse.ArgumentTypeError(
                f"Format limit harus sumber=angka, bukan {value!r}"
            )
        source, number = value.split("=", 1)
        source = source.strip()
        if source not in SOURCE_REGISTRY:
            raise argparse.ArgumentTypeError(f"Sumber tidak dikenal: {source}")
        limits[source] = int(number)
    return limits


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl korpus EventDesk")
    parser.add_argument(
        "--sources",
        default="all",
        help="Daftar sumber dipisah koma, atau 'all'. Pilihan: "
        + ", ".join(SOURCE_REGISTRY),
    )
    parser.add_argument("--target", type=int, default=TARGET_DOCS)
    parser.add_argument("--refresh", action="store_true", help="Abaikan cache mentah")
    parser.add_argument(
        "--append",
        action="store_true",
        help="Gabungkan dengan korpus lama, bukan menimpa",
    )
    parser.add_argument(
        "--limit",
        action="append",
        default=[],
        help="Batas per sumber, mis. infokonser=120 (boleh berulang)",
    )
    args = parser.parse_args()

    if args.sources.strip().lower() == "all":
        sources = list(SOURCE_REGISTRY)
    else:
        sources = [s.strip() for s in args.sources.split(",") if s.strip()]

    limits = {**DEFAULT_LIMITS, **parse_limits(args.limit)}
    run_crawl(
        sources,
        target=args.target,
        refresh=args.refresh,
        append=args.append,
        limits=limits,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
