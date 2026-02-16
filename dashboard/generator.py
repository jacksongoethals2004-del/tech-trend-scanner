"""HTML dashboard generator using Jinja2."""

import os
import webbrowser
from datetime import datetime

from jinja2 import Environment, FileSystemLoader

import config


def generate_dashboard(scored_topics, raw_signal_count, run_duration):
    """Render the HTML dashboard and open it in the default browser."""
    dashboard_dir = os.path.join(os.path.dirname(__file__))
    env = Environment(loader=FileSystemLoader(dashboard_dir))
    template = env.get_template("template.html")

    # Separate financial signals for the watchlist
    watchlist = []
    for topic in scored_topics:
        for s in topic.cluster.signals:
            if s.source in ("yfinance", "coingecko") and s.metadata.get("ticker") or s.metadata.get("symbol"):
                watchlist.append({
                    "ticker": s.metadata.get("ticker") or s.metadata.get("symbol", ""),
                    "name": s.metadata.get("name") or topic.cluster.name,
                    "market_cap": s.metadata.get("market_cap", 0),
                    "price": s.metadata.get("price", 0),
                    "change": s.metadata.get("price_change_30d") or s.metadata.get("change_24h", 0),
                    "change_label": "30d" if s.metadata.get("price_change_30d") is not None else "24h",
                    "volume_ratio": s.metadata.get("volume_ratio", 0),
                    "score": topic.composite_score,
                    "source": s.source,
                    "url": s.url,
                    "categories": topic.categories,
                })

    # Deduplicate watchlist by ticker
    seen_tickers = set()
    unique_watchlist = []
    for item in sorted(watchlist, key=lambda x: x["score"], reverse=True):
        if item["ticker"] not in seen_tickers:
            seen_tickers.add(item["ticker"])
            unique_watchlist.append(item)

    # Recent news feed (most recent signals across all sources)
    all_signals = []
    for topic in scored_topics[:50]:
        for s in topic.cluster.signals:
            all_signals.append({
                "title": s.title[:120],
                "url": s.url,
                "source": s.source,
                "timestamp": s.timestamp.strftime("%b %d, %H:%M") if s.timestamp else "",
                "score": s.score,
            })
    all_signals.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    recent_feed = all_signals[:30]

    # Category breakdown
    category_topics = {}
    for topic in scored_topics:
        for cat in topic.categories:
            if cat not in category_topics:
                category_topics[cat] = []
            if len(category_topics[cat]) < 5:
                category_topics[cat].append({
                    "name": topic.cluster.name,
                    "score": topic.composite_score,
                    "sources": len(topic.cluster.sources),
                    "signals": len(topic.cluster.signals),
                })

    html = template.render(
        topics=scored_topics[:50],
        watchlist=unique_watchlist[:20],
        recent_feed=recent_feed,
        category_topics=category_topics,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        signal_count=raw_signal_count,
        topic_count=len(scored_topics),
        run_duration=round(run_duration),
        weights=config.WEIGHTS,
    )

    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"dashboard_{datetime.now():%Y%m%d_%H%M}.html")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    webbrowser.open(f"file:///{os.path.abspath(output_path)}")
    return output_path
