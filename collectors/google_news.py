"""Google News RSS feed collector."""

import feedparser
import requests
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class GoogleNewsCollector(BaseCollector):

    TECH_FEED = "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-US&gl=US&ceid=US:en"
    SEARCH_FEED = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"

    def collect(self) -> List[RawSignal]:
        signals = []
        signals.extend(self._fetch_feed(self.TECH_FEED))
        for keyword in config.SEARCH_KEYWORDS:
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["google_news"])
            url = self.SEARCH_FEED.format(query=keyword.replace(" ", "+"))
            signals.extend(self._fetch_feed(url))
        return signals

    def _fetch_feed(self, url: str) -> List[RawSignal]:
        try:
            resp = requests.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (compatible; TrendScanner/1.0)"
            })
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
            return self._parse_entries(feed.entries)
        except Exception as e:
            print(f"    Warning: Google News feed failed: {e}")
            return []

    def _parse_entries(self, entries: list) -> List[RawSignal]:
        signals = []
        for entry in entries:
            try:
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    ts = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                elif hasattr(entry, "published") and entry.published:
                    ts = parsedate_to_datetime(entry.published)
                else:
                    ts = datetime.now(timezone.utc)
            except Exception:
                ts = datetime.now(timezone.utc)

            signals.append(RawSignal(
                title=entry.get("title", ""),
                url=entry.get("link", ""),
                source="google_news",
                timestamp=ts,
                text=entry.get("summary", ""),
                score=0,
                metadata={"source_name": entry.get("source", {}).get("title", "")},
            ))
        return signals
