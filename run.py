"""
Early-Stage Tech Trend Scanner
================================
Aggregates data from Hacker News, Google News, Reddit, GitHub Trending,
Yahoo Finance, and CoinGecko to identify early-stage technologies and
investment opportunities.

Run with:  python run.py
"""

import sys
import os
import time

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from collectors.hackernews import HackerNewsCollector
from collectors.google_news import GoogleNewsCollector
from collectors.reddit import RedditCollector
from collectors.github_trending import GitHubTrendingCollector
from collectors.yahoo_finance import YahooFinanceCollector
from collectors.coingecko import CoinGeckoCollector
from analysis.normalizer import normalize_signals
from analysis.scorer import score_topics
from dashboard.generator import generate_dashboard


def main():
    start = time.time()
    print("=" * 60)
    print("  Early-Stage Tech Trend Scanner")
    print("=" * 60)

    # Phase 1: Collect from all sources
    all_signals = []
    collectors = [
        ("Hacker News",     HackerNewsCollector()),
        ("Google News",     GoogleNewsCollector()),
        ("Reddit",          RedditCollector()),
        ("GitHub Trending", GitHubTrendingCollector()),
        ("CoinGecko",       CoinGeckoCollector()),
    ]

    for name, collector in collectors:
        print(f"\n  Collecting from {name}...", end=" ", flush=True)
        try:
            signals = collector.collect()
            all_signals.extend(signals)
            print(f"  {len(signals)} signals")
        except Exception as e:
            print(f"  FAILED: {e}")

    print(f"\n  Total raw signals: {len(all_signals)}")

    # Phase 2: Analyze
    print("\n  Normalizing and clustering...", flush=True)
    clusters = normalize_signals(all_signals)
    print(f"  Found {len(clusters)} topic clusters")

    # Enrich with financial data (runs after news collectors for ticker matching)
    print("  Enriching with financial data...", flush=True)
    try:
        yf_collector = YahooFinanceCollector()
        yf_signals = yf_collector.collect()
        # Add financial signals to the pool and re-cluster
        all_signals.extend(yf_signals)
        clusters = normalize_signals(all_signals)
        print(f"  {len(yf_signals)} financial signals added, {len(clusters)} clusters total")
    except Exception as e:
        print(f"  Financial enrichment failed: {e}")

    print("  Scoring and ranking...", flush=True)
    scored = score_topics(clusters)
    print(f"  Scored {len(scored)} topics")

    # Phase 3: Generate dashboard
    elapsed = time.time() - start
    print(f"\n  Generating dashboard...", flush=True)
    try:
        path = generate_dashboard(scored, len(all_signals), elapsed)
        print(f"\n{'=' * 60}")
        print(f"  Done in {elapsed:.0f}s")
        print(f"  Dashboard: {path}")
        print(f"  Opening in browser...")
        print(f"{'=' * 60}")
    except Exception as e:
        print(f"  Dashboard generation failed: {e}")
        import traceback
        traceback.print_exc()

        # Fallback: print top 20 to console
        print(f"\n  Top 20 Topics (console fallback):")
        print(f"  {'Rank':<5} {'Score':<7} {'Topic':<40} {'Sources':<10} {'Categories'}")
        print(f"  {'-'*5} {'-'*7} {'-'*40} {'-'*10} {'-'*20}")
        for topic in scored[:20]:
            cats = ", ".join(topic.categories)
            srcs = len(topic.cluster.sources)
            print(f"  {topic.rank:<5} {topic.composite_score:<7} {topic.cluster.name[:40]:<40} {srcs:<10} {cats}")


if __name__ == "__main__":
    main()
