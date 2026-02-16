"""Reddit collector using public JSON endpoints (no auth required)."""

import requests
from datetime import datetime, timezone
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class RedditCollector(BaseCollector):

    HEADERS = {
        "User-Agent": "TrendScanner/1.0 (educational research project)",
    }

    def collect(self) -> List[RawSignal]:
        signals = []
        for subreddit in config.REDDIT_SUBREDDITS:
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["reddit"])
            signals.extend(self._fetch_subreddit(subreddit))
        return signals

    def _fetch_subreddit(self, subreddit: str) -> List[RawSignal]:
        url = f"https://www.reddit.com/r/{subreddit}/hot.json"
        try:
            resp = requests.get(
                url,
                params={"limit": 50, "t": "week"},
                headers=self.HEADERS,
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            posts = data.get("data", {}).get("children", [])
            return self._parse_posts(posts, subreddit)
        except requests.RequestException as e:
            print(f"    Warning: Reddit r/{subreddit} failed: {e}")
            return []

    def _parse_posts(self, posts: list, subreddit: str) -> List[RawSignal]:
        signals = []
        for post in posts:
            d = post.get("data", {})
            if d.get("stickied"):
                continue
            try:
                ts = datetime.fromtimestamp(d.get("created_utc", 0), tz=timezone.utc)
            except (ValueError, TypeError, OSError):
                ts = datetime.now(timezone.utc)

            signals.append(RawSignal(
                title=d.get("title", ""),
                url=f"https://reddit.com{d.get('permalink', '')}",
                source="reddit",
                timestamp=ts,
                text=d.get("selftext", "")[:500],
                score=d.get("ups", 0),
                metadata={
                    "subreddit": subreddit,
                    "num_comments": d.get("num_comments", 0),
                    "upvote_ratio": d.get("upvote_ratio", 0),
                },
            ))
        return signals
