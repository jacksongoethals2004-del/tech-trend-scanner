"""GitHub Trending page scraper."""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class GitHubTrendingCollector(BaseCollector):

    URLS = [
        "https://github.com/trending?since=daily",
        "https://github.com/trending?since=weekly",
    ]

    def collect(self) -> List[RawSignal]:
        signals = []
        for url in self.URLS:
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["github"])
            signals.extend(self._fetch_trending(url))
        return signals

    def _fetch_trending(self, url: str) -> List[RawSignal]:
        try:
            resp = requests.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (compatible; TrendScanner/1.0)",
            })
            resp.raise_for_status()
            return self._parse_page(resp.text, "daily" if "daily" in url else "weekly")
        except requests.RequestException as e:
            print(f"    Warning: GitHub trending failed: {e}")
            return []

    def _parse_page(self, html: str, period: str) -> List[RawSignal]:
        soup = BeautifulSoup(html, "html.parser")
        signals = []
        rows = soup.select("article.Box-row")
        for row in rows:
            try:
                name_tag = row.select_one("h2 a")
                if not name_tag:
                    continue
                repo_path = name_tag["href"].strip().lstrip("/")
                repo_name = repo_path.split("/")[-1] if "/" in repo_path else repo_path

                desc_tag = row.select_one("p")
                description = desc_tag.get_text(strip=True) if desc_tag else ""

                lang_tag = row.select_one("[itemprop='programmingLanguage']")
                language = lang_tag.get_text(strip=True) if lang_tag else ""

                stars_delta = 0
                stars_total = 0
                for span in row.select("a.Link--muted"):
                    text = span.get_text(strip=True).replace(",", "")
                    if text.isdigit():
                        stars_total = int(text)
                        break

                delta_tag = row.select_one("span.d-inline-block.float-sm-right")
                if delta_tag:
                    delta_text = delta_tag.get_text(strip=True).replace(",", "").split()[0]
                    if delta_text.isdigit():
                        stars_delta = int(delta_text)

                signals.append(RawSignal(
                    title=f"{repo_path}: {description[:100]}" if description else repo_path,
                    url=f"https://github.com/{repo_path}",
                    source="github",
                    timestamp=datetime.now(timezone.utc),
                    text=description,
                    score=stars_delta,
                    metadata={
                        "repo": repo_path,
                        "repo_name": repo_name,
                        "language": language,
                        "stars_total": stars_total,
                        "stars_delta": stars_delta,
                        "period": period,
                    },
                ))
            except Exception:
                continue
        return signals
