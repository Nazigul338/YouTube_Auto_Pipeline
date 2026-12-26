"""YouTube Data API v3 кардары: кэш, квота эсеби, ката башкаруу.

Ачкыч URL'ге эмес, `X-Goog-Api-Key` башына коюлат — логго, кэшке, ката текстине түшпөйт.
"""
import hashlib
import json
import time
from pathlib import Path

import requests

BASE = "https://www.googleapis.com/youtube/v3/"
CACHE_TTL = 24 * 3600          # API маалыматы 30 күндөн ашык сакталбашы керек; биз 24 саат
RETRY_STATUS = {429, 500, 502, 503, 504}
DAILY_QUOTA = {"quotaExceeded", "dailyLimitExceeded"}
BURST_LIMIT = {"rateLimitExceeded", "userRateLimitExceeded"}


class ApiError(Exception):
    """API катасы (колдонуучуга кыргызча көрсөтүлөт)."""


class QuotaError(ApiError):
    """Күнүмдүк квота бүттү (Тынч океан убактысы боюнча түн ортосунда жаңыланат)."""


class YouTube:
    def __init__(self, key, cache_dir=None, max_searches=40, session=None, sleep=time.sleep):
        if not key:
            raise ApiError("YOUTUBE_API_KEY орнотулган эмес. GitHub Secrets'ке кошуп, workflow аркылуу иштетиңиз.")
        self._key = key.strip()
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.max_searches = max_searches
        self.session = session or requests.Session()
        self.sleep = sleep
        self.calls = {}            # endpoint -> тармакка кеткен чакыруулар
        self.cache_hits = 0
        self.search_blocked = False
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            for f in self.cache_dir.glob("*.json"):
                if time.time() - f.stat().st_mtime > CACHE_TTL:
                    f.unlink()

    def _redact(self, text):
        return str(text).replace(self._key, "***")

    def get(self, endpoint, **params):
        params = {k: v for k, v in params.items() if v not in (None, "")}
        path = None
        if self.cache_dir:
            digest = hashlib.sha256(json.dumps([endpoint, params], sort_keys=True).encode()).hexdigest()
            path = self.cache_dir / f"{digest}.json"
            if path.exists() and time.time() - path.stat().st_mtime <= CACHE_TTL:
                self.cache_hits += 1
                return json.loads(path.read_text(encoding="utf-8"))
        if endpoint == "search":
            if self.search_blocked:
                raise QuotaError("search.list квотасы бүттү.")
            if self.calls.get("search", 0) >= self.max_searches:
                raise QuotaError(f"Бир иштетүүнүн издөө чеги ({self.max_searches}) жетти.")
        data = self._request(endpoint, params)
        if path:
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def _request(self, endpoint, params):
        for attempt in range(4):
            self.calls[endpoint] = self.calls.get(endpoint, 0) + 1
            try:
                r = self.session.get(BASE + endpoint, params=params, timeout=30,
                                     headers={"X-Goog-Api-Key": self._key})
            except requests.RequestException as e:
                if attempt == 3:
                    raise ApiError(f"Тармак катасы: {self._redact(e)}") from None
                self.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r.json()
            try:
                err = r.json().get("error", {})
            except ValueError:
                err = {}
            reasons = {e.get("reason") for e in err.get("errors", [])}
            message = self._redact(err.get("message", ""))[:300]
            if reasons & DAILY_QUOTA or (reasons & BURST_LIMIT and attempt == 3):
                if endpoint == "search":
                    self.search_blocked = True
                raise QuotaError(f"Квота бүттү ({endpoint}): {message}")
            if (r.status_code in RETRY_STATUS or reasons & BURST_LIMIT) and attempt < 3:
                self.sleep(2 ** attempt)
                continue
            raise ApiError(f"API катасы {r.status_code} ({endpoint}, {', '.join(sorted(filter(None, reasons)))}): {message}")

    # --- ыңгайлуу функциялар ---
    def search_ids(self, query, **params):
        """(video_id тизмеси). search.list: бир чакыруу = 50 натыйжага чейин."""
        data = self.get("search", part="id", type="video", q=query, maxResults=50, **params)
        return [i["id"]["videoId"] for i in data.get("items", []) if i.get("id", {}).get("videoId")]

    def _batched(self, endpoint, part, ids):
        ids = sorted(set(ids))
        items = []
        for n in range(0, len(ids), 50):
            items += self.get(endpoint, part=part, id=",".join(ids[n:n + 50]), maxResults=50).get("items", [])
        return items

    def videos(self, ids):
        return self._batched("videos", "snippet,statistics,contentDetails", ids)

    def channels(self, ids):
        return self._batched("channels", "snippet,statistics,contentDetails", ids)

    def playlist_video_ids(self, playlist_id, limit=10):
        data = self.get("playlistItems", part="contentDetails", playlistId=playlist_id, maxResults=limit)
        return [i["contentDetails"]["videoId"] for i in data.get("items", [])]

    def usage(self):
        search = self.calls.get("search", 0)
        other = sum(v for k, v in self.calls.items() if k != "search")
        return {"search_calls": search, "other_units": other, "cache_hits": self.cache_hits,
                "old_model_units": search * 100 + other}
