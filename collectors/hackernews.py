"""Hacker News collector using the Algolia HN Search API."""

import requests
from datetime import datetime, timezone
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class HackerNewsCollector(BaseCollector):

    BASE_URL = "https://hn.algolia.com/api/v1"

    def collect(self) -> List[RawSignal]:
        signals = []
        signals.extend(self._fetch_recent_stories())
        for keyword in config.SEARCH_KEYWORDS:
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["hackernews"])
            signals.extend(self._search_stories(keyword))
        return signals

    def _fetch_recent_stories(self) -> List[RawSignal]:
        try:
            resp = requests.get(
                f"{self.BASE_URL}/search_by_date",
                params={"tags": "story", "hitsPerPage": 100},
                timeout=15,
            )
            resp.raise_for_status()
            return self._parse_hits(resp.json().get("hits", []))
        except requests.RequestException as e:
            print(f"    Warning: HN recent stories failed: {e}")
            return []

    def _search_stories(self, keyword: str) -> List[RawSignal]:
        try:
            resp = requests.get(
                f"{self.BASE_URL}/search",
                params={"query": keyword, "tags": "story", "hitsPerPage": 30},
                timeout=15,
            )
            resp.raise_for_status()
            return self._parse_hits(resp.json().get("hits", []))
        except requests.RequestException as e:
            print(f"    Warning: HN search '{keyword}' failed: {e}")
            return []

    def _parse_hits(self, hits: list) -> List[RawSignal]:
        signals = []
        for hit in hits:
            try:
                ts = datetime.fromisoformat(
                    hit.get("created_at", "2000-01-01T00:00:00Z").replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                ts = datetime.now(timezone.utc)

            signals.append(RawSignal(
                title=hit.get("title") or hit.get("story_title") or "",
                url=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
                source="hackernews",
                timestamp=ts,
                text=hit.get("story_text") or "",
                score=hit.get("points") or 0,
                metadata={
                    "num_comments": hit.get("num_comments") or 0,
                    "objectID": hit.get("objectID", ""),
                },
            ))
        return signals
