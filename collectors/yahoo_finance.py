"""Yahoo Finance collector using yfinance library."""

import yfinance as yf
from datetime import datetime, timezone, timedelta
from typing import List

from collectors.base import BaseCollector, RawSignal
import config


class YahooFinanceCollector(BaseCollector):

    def collect(self) -> List[RawSignal]:
        signals = []
        signals.extend(self._scan_sector_etfs())
        return signals

    def collect_for_tickers(self, tickers: List[str]) -> List[RawSignal]:
        """Scan specific tickers discovered from other sources."""
        signals = []
        for ticker in tickers[:20]:  # Limit to avoid long runtimes
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["yfinance"])
            signal = self._analyze_ticker(ticker)
            if signal:
                signals.append(signal)
        return signals

    def _scan_sector_etfs(self) -> List[RawSignal]:
        signals = []
        for ticker_sym in config.SECTOR_ETFS:
            self._rate_limit_pause(config.RATE_LIMIT_SECONDS["yfinance"])
            signal = self._analyze_ticker(ticker_sym)
            if signal:
                signals.append(signal)
        return signals

    def _analyze_ticker(self, ticker_sym: str) -> RawSignal | None:
        try:
            ticker = yf.Ticker(ticker_sym)
            hist = ticker.history(period="3mo")
            if hist.empty or len(hist) < 5:
                return None

            info = ticker.info or {}
            current_price = hist["Close"].iloc[-1]
            price_30d_ago = hist["Close"].iloc[-min(22, len(hist))]
            price_change_30d = ((current_price - price_30d_ago) / price_30d_ago) * 100

            avg_volume_90d = hist["Volume"].mean()
            recent_volume = hist["Volume"].iloc[-5:].mean()
            volume_ratio = recent_volume / avg_volume_90d if avg_volume_90d > 0 else 1.0

            high_52w = hist["Close"].max()
            low_52w = hist["Close"].min()
            range_position = 0
            if high_52w != low_52w:
                range_position = (current_price - low_52w) / (high_52w - low_52w)

            market_cap = info.get("marketCap", 0)
            name = info.get("shortName") or info.get("longName") or ticker_sym
            sector = info.get("sector", "")

            is_interesting = (
                abs(price_change_30d) > 10
                or volume_ratio > 1.5
                or range_position > 0.85
            )

            if not is_interesting:
                return None

            return RawSignal(
                title=f"{ticker_sym}: {name}",
                url=f"https://finance.yahoo.com/quote/{ticker_sym}",
                source="yfinance",
                timestamp=datetime.now(timezone.utc),
                text=f"30d change: {price_change_30d:+.1f}%, Volume ratio: {volume_ratio:.1f}x, 52w range: {range_position:.0%}",
                score=int(abs(price_change_30d)),
                metadata={
                    "ticker": ticker_sym,
                    "name": name,
                    "market_cap": market_cap,
                    "price": round(current_price, 2),
                    "price_change_30d": round(price_change_30d, 2),
                    "volume_ratio": round(volume_ratio, 2),
                    "range_position_52w": round(range_position, 3),
                    "sector": sector,
                },
            )
        except Exception as e:
            return None
