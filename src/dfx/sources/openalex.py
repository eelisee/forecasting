"""OpenAlex API client with an on-disk cache, a request ledger, retries and a hard spending limit.

Design rules:
- Every successful response is cached in SQLite before it is used, so no request is ever paid for twice
  and an interrupted harvest resumes from the last completed page.
- Every live request is written to a ledger with its cost. Spending is checked *before* each request.
- The API key is read from the environment, added only at send time, and never logged or stored.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator

import httpx

from dfx.config import SourceCfg
from dfx.errors import BudgetExhausted, SourceError

_KEY_RE = re.compile(r"api_key=[^&\s'\"]+")
_BUDGET_WORDS = ("budget", "credit", "daily", "quota", "insufficient", "exceeded your")


def to_int_id(value: Any) -> int | None:
    """'https://openalex.org/W123', 'W123', 'subfields/2604' or 2604 -> 123 / 2604."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    tail = str(value).rstrip("/").rsplit("/", 1)[-1].lstrip("WASITFPCDwasitfpcd")
    return int(tail) if tail.isdigit() else None


def canonical_params(params: dict[str, Any] | None) -> dict[str, str]:
    return {k: str(v) for k, v in (params or {}).items()}


def cache_key(path: str, params: dict[str, Any] | None) -> str:
    """Key of a response in the cache: the request without the API key. Shared with the audit plan."""
    canon = json.dumps(sorted(canonical_params(params).items()))
    return hashlib.sha256(f"{path}?{canon}".encode()).hexdigest()


class OpenAlexClient:
    def __init__(
        self,
        cfg: SourceCfg,
        data_root: Path,
        transport: httpx.BaseTransport | None = None,
        api_key: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.cfg = cfg
        self.stage = "misc"
        self._key = api_key if api_key is not None else os.environ.get("OPENALEX_API_KEY", "")
        self._sleep = sleep
        self._last_request = 0.0
        self.live = 0
        self.hits = 0
        self.group_mode = "cursor200"
        raw = Path(data_root) / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(raw / "http_cache.sqlite")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, stage TEXT, path TEXT, params TEXT,"
            " body BLOB, fetched_at TEXT)"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS ledger (id INTEGER PRIMARY KEY, ts TEXT, day TEXT, stage TEXT, path TEXT,"
            " params TEXT, kind TEXT, status INTEGER, cost_usd REAL, cost_source TEXT, n_results INTEGER,"
            " bytes INTEGER, elapsed_ms INTEGER)"
        )
        self.db.commit()
        self._spent = float(self.db.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ledger").fetchone()[0])
        self._day = self._today()
        self._spent_day = float(
            self.db.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ledger WHERE day = ?", (self._day,)).fetchone()[0]
        )
        self.http = httpx.Client(
            base_url=cfg.base_url, timeout=cfg.timeout_s, transport=transport,
            headers={"User-Agent": "dfx/0.1 research pipeline"},
        )

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def has_key(self) -> bool:
        return bool(self._key)

    @staticmethod
    def _jitter(seconds: float) -> float:
        """Wait time plus up to 50% at random, so that many retries do not hit the server in step."""
        import random
        return seconds * (1 + 0.5 * random.random())

    def _redact(self, text: str) -> str:
        if self._key:
            text = text.replace(self._key, "***")
        return _KEY_RE.sub("api_key=***", text)

    @property
    def spent(self) -> float:
        return self._spent

    def _check_budget(self, price: float) -> None:
        if self._today() != self._day:
            self._day, self._spent_day = self._today(), 0.0
        if self._spent + price > self.cfg.spend_limit_usd + 1e-9:
            raise BudgetExhausted(
                f"Spending limit reached: ${self._spent:.4f} of ${self.cfg.spend_limit_usd:.2f} recorded in this data root. "
                "Nothing was lost. To continue, raise source.spend_limit_usd in the profile and run the same command again."
            )
        if self._spent_day + price > self.cfg.daily_limit_usd + 1e-9:
            raise BudgetExhausted(
                f"Daily limit reached: ${self._spent_day:.4f} of ${self.cfg.daily_limit_usd:.2f} spent today (UTC). "
                "Nothing was lost. Run the same command again after midnight UTC, or raise source.daily_limit_usd "
                "if you have added prepaid credits."
            )

    def _throttle(self) -> None:
        gap = 1.0 / max(self.cfg.max_requests_per_second, 0.1)
        wait = self._last_request + gap - time.monotonic()
        if wait > 0:
            self._sleep(wait)
        self._last_request = time.monotonic()

    # ------------------------------------------------------------------ core request
    def _fetch(self, path: str, params: dict[str, str]) -> tuple[bytes, int]:
        delay = 1.0
        send = {**params, **({"api_key": self._key} if self._key else {})}
        for attempt in range(1, self.cfg.max_retries + 1):
            self._throttle()
            t0 = time.monotonic()
            try:
                r = self.http.get(path, params=send)
            except httpx.HTTPError as exc:
                if attempt == self.cfg.max_retries:
                    raise SourceError(
                        f"Network error after {attempt} attempts for {path}: {self._redact(str(exc))}. "
                        "Completed requests are cached; run the same command again to resume."
                    ) from None
                self._sleep(self._jitter(delay))
                delay = min(delay * 2, self.cfg.max_backoff_s)
                continue
            elapsed = int((time.monotonic() - t0) * 1000)
            if r.status_code == 200:
                return r.content, elapsed
            text = self._redact(r.text[:400])
            if r.status_code == 429:
                retry_after = float(r.headers.get("retry-after") or 0)
                if any(w in text.lower() for w in _BUDGET_WORDS) or retry_after > 300:
                    raise BudgetExhausted(
                        "OpenAlex reports that the API budget is used up. Nothing was lost. Run the same command "
                        f"again after the budget resets (midnight UTC) or after adding credits. Server said: {text[:200]}"
                    )
                wait = retry_after or delay
            elif r.status_code >= 500:
                wait = delay
            else:
                hint = " Is OPENALEX_API_KEY set in this terminal?" if r.status_code in (401, 403) and not self._key else ""
                raise SourceError(f"OpenAlex rejected the request (HTTP {r.status_code}) for {path} {params}: {text}.{hint}")
            if attempt == self.cfg.max_retries:
                raise SourceError(
                    f"OpenAlex kept answering HTTP {r.status_code} after {attempt} attempts for {path}: {text}. "
                    "Completed requests are cached; run the same command again to resume."
                )
            self._sleep(self._jitter(min(wait, self.cfg.max_backoff_s)))
            delay = min(delay * 2, self.cfg.max_backoff_s)
        raise SourceError("unreachable")

    def get(self, path: str, params: dict[str, Any] | None = None, kind: str = "list") -> dict[str, Any]:
        """One request, served from cache when possible. `kind` is list, search or singleton."""
        p = canonical_params(params)
        canon = json.dumps(sorted(p.items()))
        key = cache_key(path, p)
        row = self.db.execute("SELECT body FROM cache WHERE key = ?", (key,)).fetchone()
        if row is not None:
            self.hits += 1
            return json.loads(zlib.decompress(row[0]))
        if os.environ.get("DFX_OFFLINE") == "1":
            raise SourceError(
                f"Offline mode (DFX_OFFLINE=1): {path} is not in the cache, so it would need a live request. "
                "Nothing was sent. Feature building, training and evaluation never need the network.")
        price = 0.0 if kind == "singleton" else (self.cfg.price_search_usd if kind == "search" else self.cfg.price_list_usd)
        self._check_budget(price)
        body, elapsed = self._fetch(path, p)
        data = json.loads(body)
        meta = data.get("meta") if isinstance(data, dict) else None
        reported = meta.get("cost_usd") if isinstance(meta, dict) else None
        cost, source = (float(reported), "api") if isinstance(reported, (int, float)) else (price, "estimate")
        n = len(data.get("results") or data.get("group_by") or []) if isinstance(data, dict) else 0
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO cache VALUES (?, ?, ?, ?, ?, ?)",
                (key, self.stage, path, canon, zlib.compress(body, 6), now),
            )
            self.db.execute(
                "INSERT INTO ledger (ts, day, stage, path, params, kind, status, cost_usd, cost_source, n_results,"
                " bytes, elapsed_ms) VALUES (?, ?, ?, ?, ?, ?, 200, ?, ?, ?, ?, ?)",
                (now, self._day, self.stage, path, canon, kind, cost, source, n, len(body), elapsed),
            )
        self.live += 1
        self._spent += cost
        self._spent_day += cost
        if getattr(self.cfg, "require_reported_cost", False) and price > 0 and source != "api":
            raise BudgetExhausted(
                f"The API did not report the cost of a paid request to {path}; it was recorded at the list price "
                f"(${price}). Stopped because this profile requires reported costs (source.require_reported_cost).")
        return data

    # ------------------------------------------------------------------ conveniences
    def pages(self, path: str, params: dict[str, Any]) -> Iterator[dict[str, Any]]:
        cursor: str | None = "*"
        while cursor:
            page = self.get(path, {**params, "per_page": self.cfg.per_page, "cursor": cursor})
            yield page
            if not page.get("results"):
                break
            cursor = (page.get("meta") or {}).get("next_cursor")

    def results(self, path: str, params: dict[str, Any]) -> Iterator[dict[str, Any]]:
        for page in self.pages(path, params):
            yield from page.get("results") or []

    def count(self, path: str, params: dict[str, Any]) -> int:
        page = self.get(path, {**params, "per_page": 1, "select": "id"})
        return int((page.get("meta") or {}).get("count") or 0)

    def group_by(self, path: str, params: dict[str, Any], key: str) -> dict[str, int]:
        """Grouped counts. Tries cursor paging over groups first and falls back if the API refuses it."""
        modes = {"cursor200": (200, True), "cursor100": (100, True), "single": (200, False)}
        order = [self.group_mode] + [m for m in modes if m != self.group_mode]
        last: Exception | None = None
        for mode in order:
            per_page, use_cursor = modes[mode]
            out: dict[str, int] = {}
            try:
                cursor: str | None = "*"
                while cursor:
                    q = {**params, "group_by": key, "per_page": per_page}
                    if use_cursor:
                        q["cursor"] = cursor
                    page = self.get(path, q)
                    groups = page.get("group_by") or []
                    for g in groups:
                        out[str(g.get("key"))] = int(g.get("count") or 0)
                    cursor = (page.get("meta") or {}).get("next_cursor") if use_cursor and groups else None
                self.group_mode = mode
                return out
            except SourceError as exc:
                last = exc
        raise SourceError(f"group_by failed in every mode: {last}")

    def stage_summary(self) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT stage, COUNT(*), COALESCE(SUM(cost_usd), 0), COALESCE(SUM(bytes), 0), COALESCE(SUM(elapsed_ms), 0),"
            " SUM(cost_source = 'api') FROM ledger GROUP BY stage ORDER BY MIN(id)"
        ).fetchall()
        return [
            {"stage": s, "requests": n, "cost_usd": round(c, 6), "megabytes": round(b / 1e6, 2),
             "seconds": round(ms / 1000, 1), "cost_reported_by_api": int(a or 0)}
            for s, n, c, b, ms, a in rows
        ]

    def close(self) -> None:
        self.http.close()
        self.db.close()
