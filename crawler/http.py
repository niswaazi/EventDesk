"""HTTP client crawler: cache mentah, rate limit, dan robots.txt."""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import MIN_REQUEST_INTERVAL, RAW_DIR, REQUEST_TIMEOUT, USER_AGENT


class RobotsDenied(RuntimeError):
    """URL dilarang oleh robots.txt."""


@dataclass
class CachedResponse:
    url: str
    final_url: str
    status_code: int
    headers: dict[str, str]
    content: bytes
    path: str
    from_cache: bool = False
    encoding: str = "utf-8"

    @property
    def text(self) -> str:
        return self.content.decode(self.encoding or "utf-8", errors="replace")

    def json(self):
        return json.loads(self.text)


class HttpClient:
    def __init__(
        self,
        raw_dir: Path = RAW_DIR,
        user_agent: str = USER_AGENT,
        timeout: int = REQUEST_TIMEOUT,
        min_interval: float = MIN_REQUEST_INTERVAL,
    ) -> None:
        self.raw_dir = Path(raw_dir)
        self.user_agent = user_agent
        self.timeout = timeout
        self.min_interval = min_interval

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
                "Accept": (
                    "text/html,application/xhtml+xml,application/xml;q=0.9,"
                    "application/json;q=0.8,*/*;q=0.7"
                ),
                "Accept-Language": "id-ID,id;q=0.9,en;q=0.6",
            }
        )
        retry = Retry(
            total=3,
            connect=3,
            read=3,
            backoff_factor=0.6,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=8, pool_maxsize=8)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

        self._last_request: dict[str, float] = {}
        self._domain_locks: dict[str, threading.Lock] = {}
        self._robots: dict[str, RobotFileParser | None] = {}
        self._robots_lock = threading.Lock()

    # ------------------------------------------------------------------
    # Cache
    # ------------------------------------------------------------------
    def _cache_paths(self, url: str) -> tuple[Path, Path]:
        domain = re.sub(r"[^a-zA-Z0-9._-]+", "_", urlparse(url).netloc or "unknown")
        key = __import__("hashlib").sha1(url.encode("utf-8")).hexdigest()
        folder = self.raw_dir / domain
        folder.mkdir(parents=True, exist_ok=True)
        return folder / key, folder / f"{key}.meta.json"

    def _read_cache(self, url: str) -> CachedResponse | None:
        content_base, meta_path = self._cache_paths(url)
        if not meta_path.exists():
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            content_path = Path(meta["path"])
            if not content_path.is_absolute():
                content_path = content_base.parent / content_path
            if not content_path.exists():
                return None
            return CachedResponse(
                url=url,
                final_url=meta.get("final_url", url),
                status_code=int(meta.get("status_code", 0)),
                headers=meta.get("headers", {}),
                content=content_path.read_bytes(),
                path=str(content_path),
                from_cache=True,
                encoding=meta.get("encoding", "utf-8"),
            )
        except (OSError, ValueError, KeyError):
            return None

    def _write_cache(
        self,
        url: str,
        response: requests.Response,
        encoding: str,
    ) -> CachedResponse:
        content_base, meta_path = self._cache_paths(url)
        content_type = response.headers.get("content-type", "").lower()
        if "json" in content_type:
            ext = ".json"
        elif "xml" in content_type or "rss" in content_type:
            ext = ".xml"
        elif "html" in content_type:
            ext = ".html"
        else:
            ext = ".txt"
        content_path = content_base.with_suffix(ext)
        content_path.write_bytes(response.content)
        meta = {
            "url": url,
            "final_url": response.url,
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "encoding": encoding,
            "path": str(content_path),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return CachedResponse(
            url=url,
            final_url=response.url,
            status_code=response.status_code,
            headers=dict(response.headers),
            content=response.content,
            path=str(content_path),
            from_cache=False,
            encoding=encoding,
        )

    # ------------------------------------------------------------------
    # Robots dan rate limit
    # ------------------------------------------------------------------
    def _robot_parser(self, url: str) -> RobotFileParser | None:
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        with self._robots_lock:
            if base in self._robots:
                return self._robots[base]

            parser: RobotFileParser | None = None
            try:
                # Jangan pakai RobotFileParser.read(): ia memakai urllib dengan
                # UA default sehingga beberapa situs mengembalikan halaman lain
                # (mis. proteksi bot) dan aturan robots menjadi salah baca.
                response = self.session.get(
                    base + "/robots.txt", timeout=self.timeout, allow_redirects=True
                )
                if response.status_code < 400:
                    parser = RobotFileParser()
                    parser.set_url(base + "/robots.txt")
                    parser.parse(response.text.splitlines())
            except Exception:
                parser = None

            self._robots[base] = parser
            return parser

    def allowed_by_robots(self, url: str) -> bool:
        parser = self._robot_parser(url)
        if parser is None:
            return True
        try:
            return parser.can_fetch(self.user_agent, url)
        except Exception:
            return True

    def _domain_lock(self, domain: str) -> threading.Lock:
        with self._robots_lock:
            if domain not in self._domain_locks:
                self._domain_locks[domain] = threading.Lock()
            return self._domain_locks[domain]

    def _rate_limit(self, domain: str) -> None:
        lock = self._domain_lock(domain)
        with lock:
            now = time.monotonic()
            previous = self._last_request.get(domain, 0.0)
            wait = self.min_interval - (now - previous)
            if wait > 0:
                time.sleep(wait)
            self._last_request[domain] = time.monotonic()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def get(self, url: str, refresh: bool = False, check_robots: bool = True) -> CachedResponse:
        if not refresh:
            cached = self._read_cache(url)
            if cached is not None:
                return cached

        if check_robots and not self.allowed_by_robots(url):
            raise RobotsDenied(url)

        domain = urlparse(url).netloc
        self._rate_limit(domain)
        response = self.session.get(url, timeout=self.timeout)
        encoding = response.encoding or response.apparent_encoding or "utf-8"
        return self._write_cache(url, response, encoding)
