"""CoinGecko collector for cryptocurrency data."""

import requests
from datetime import datetime, timezone
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class CoinGeckoCollector(BaseCollector):

    BASE_URL = "https://api.coingecko.com/api/v3"

    def collect(self) -> List[RawSignal]:
        signals = []
        signals.extend(self._fetch_trending())
        self._rate_limit_pause(config.RATE_LIMIT_SECONDS["coingecko"])
        signals.extend(self._fetch_top_gainers())
        return signals

    def _fetch_trending(self) -> List[RawSignal]:
        try:
            resp = requests.get(
                f"{self.BASE_URL}/search/trending",
                timeout=15,
                headers={"User-Agent": "TrendScanner/1.0"},
            )
            resp.raise_for_status()
            data = resp.json()
            signals = []
            for item in data.get("coins", []):
                coin = item.get("item", {})
                signals.append(RawSignal(
                    title=f"{coin.get('name', '')} ({coin.get('symbol', '').upper()})",
                    url=f"https://www.coingecko.com/en/coins/{coin.get('id', '')}",
                    source="coingecko",
                    timestamp=datetime.now(timezone.utc),
                    text=f"Trending on CoinGecko. Market cap rank: #{coin.get('market_cap_rank', 'N/A')}",
                    score=coin.get("score", 0),
                    metadata={
                        "coin_id": coin.get("id", ""),
                        "symbol": coin.get("symbol", "").upper(),
                        "market_cap_rank": coin.get("market_cap_rank"),
                        "price_btc": coin.get("price_btc", 0),
                    },
                ))
            return signals
        except Exception as e:
            print(f"    Warning: CoinGecko trending failed: {e}")
            return []

    def _fetch_top_gainers(self) -> List[RawSignal]:
        try:
            resp = requests.get(
                f"{self.BASE_URL}/coins/markets",
                params={
                    "vs_currency": "usd",
                    "order": "volume_desc",
                    "per_page": 100,
                    "page": 1,
                    "sparkline": "false",
                    "price_change_percentage": "24h,7d,30d",
                },
                timeout=15,
                headers={"User-Agent": "TrendScanner/1.0"},
            )
            resp.raise_for_status()
            coins = resp.json()
            signals = []
            for coin in coins:
                market_cap = coin.get("market_cap") or 0
                change_24h = coin.get("price_change_percentage_24h") or 0
                change_7d = coin.get("price_change_percentage_7d_in_currency") or 0
                change_30d = coin.get("price_change_percentage_30d_in_currency") or 0

                # Flag early-stage or momentum coins
                is_interesting = (
                    (market_cap < 1_000_000_000 and abs(change_24h) > 10)
                    or (market_cap < 5_000_000_000 and change_7d > 20)
                    or abs(change_24h) > 15
                )
                if not is_interesting:
                    continue

                signals.append(RawSignal(
                    title=f"{coin.get('name', '')} ({coin.get('symbol', '').upper()})",
                    url=f"https://www.coingecko.com/en/coins/{coin.get('id', '')}",
                    source="coingecko",
                    timestamp=datetime.now(timezone.utc),
                    text=f"24h: {change_24h:+.1f}%, 7d: {change_7d:+.1f}%, MCap: ${market_cap:,.0f}",
                    score=int(abs(change_24h)),
                    metadata={
                        "coin_id": coin.get("id", ""),
                        "symbol": coin.get("symbol", "").upper(),
                        "market_cap": market_cap,
                        "price": coin.get("current_price", 0),
                        "change_24h": round(change_24h, 2),
                        "change_7d": round(change_7d, 2) if change_7d else 0,
                        "change_30d": round(change_30d, 2) if change_30d else 0,
                        "volume_24h": coin.get("total_volume", 0),
                    },
                ))
            return signals
        except Exception as e:
            print(f"    Warning: CoinGecko markets failed: {e}")
            return []
