"""
Early-Stage Tech Trend Scanner — Streamlit Web App
===================================================
Run locally:  streamlit run app.py
Deploy:       Push to GitHub, connect to Streamlit Community Cloud
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd

from collectors.hackernews import HackerNewsCollector
from collectors.google_news import GoogleNewsCollector
from collectors.reddit import RedditCollector
from collectors.github_trending import GitHubTrendingCollector
from collectors.yahoo_finance import YahooFinanceCollector
from collectors.coingecko import CoinGeckoCollector
from analysis.normalizer import normalize_signals
from analysis.scorer import score_topics
import config

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Early-Stage Tech Trend Scanner",
    page_icon="◆",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS for dark terminal aesthetic
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .stApp { background-color: #0d1117; }
    .score-high { color: #3fb950; font-weight: 700; }
    .score-mid  { color: #d29922; font-weight: 700; }
    .score-low  { color: #8b949e; font-weight: 700; }
    .cat-badge {
        display: inline-block; padding: 1px 8px; border-radius: 10px;
        font-size: 12px; margin: 1px 2px;
    }
    .cat-ai      { background: rgba(88,166,255,0.15); color: #58a6ff; }
    .cat-crypto  { background: rgba(219,109,40,0.15); color: #db6d28; }
    .cat-biotech { background: rgba(63,185,80,0.15);  color: #3fb950; }
    .cat-energy  { background: rgba(240,230,140,0.15); color: #f0e68c; }
    .cat-space   { background: rgba(188,140,255,0.15); color: #bc8cff; }
    .cat-robot   { background: rgba(248,81,73,0.15);   color: #f85149; }
    .cat-fintech { background: rgba(121,192,255,0.15); color: #79c0ff; }
    .cat-other   { background: rgba(139,148,158,0.15); color: #8b949e; }
    div[data-testid="stMetric"] {
        background: #161b22; border: 1px solid #30363d;
        border-radius: 8px; padding: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data fetching (cached for 1 hour)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def run_scan():
    """Collect data from all sources, analyze, score, and return results."""
    start = time.time()
    all_signals = []
    source_status = {}

    collectors = [
        ("Hacker News",     HackerNewsCollector()),
        ("Google News",     GoogleNewsCollector()),
        ("Reddit",          RedditCollector()),
        ("GitHub Trending", GitHubTrendingCollector()),
        ("CoinGecko",       CoinGeckoCollector()),
    ]

    for name, collector in collectors:
        try:
            signals = collector.collect()
            all_signals.extend(signals)
            source_status[name] = f"{len(signals)} signals"
        except Exception as e:
            source_status[name] = f"Failed: {e}"

    # Enrich with financial data
    try:
        yf_collector = YahooFinanceCollector()
        yf_signals = yf_collector.collect()
        all_signals.extend(yf_signals)
        source_status["Yahoo Finance"] = f"{len(yf_signals)} signals"
    except Exception as e:
        source_status["Yahoo Finance"] = f"Failed: {e}"

    clusters = normalize_signals(all_signals)
    scored = score_topics(clusters)
    elapsed = time.time() - start

    return scored, len(all_signals), len(clusters), elapsed, source_status


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def score_class(score):
    if score >= 60:
        return "score-high"
    elif score >= 35:
        return "score-mid"
    return "score-low"


def cat_class(cat):
    if "AI" in cat:
        return "cat-ai"
    elif "Crypto" in cat:
        return "cat-crypto"
    elif "Biotech" in cat:
        return "cat-biotech"
    elif "Energy" in cat:
        return "cat-energy"
    elif "Space" in cat:
        return "cat-space"
    elif "Robot" in cat:
        return "cat-robot"
    elif "Fintech" in cat:
        return "cat-fintech"
    return "cat-other"


def format_market_cap(mc):
    if mc >= 1_000_000_000:
        return f"${mc / 1_000_000_000:.1f}B"
    elif mc >= 1_000_000:
        return f"${mc / 1_000_000:.0f}M"
    elif mc > 0:
        return f"${mc:,.0f}"
    return "N/A"


def build_watchlist(scored_topics):
    watchlist = []
    seen = set()
    for topic in scored_topics:
        for s in topic.cluster.signals:
            ticker = s.metadata.get("ticker") or s.metadata.get("symbol", "")
            if not ticker or ticker in seen:
                continue
            if s.source not in ("yfinance", "coingecko"):
                continue
            seen.add(ticker)
            watchlist.append({
                "Ticker": ticker,
                "Name": s.metadata.get("name") or topic.cluster.name,
                "Price": s.metadata.get("price", 0),
                "Change (%)": s.metadata.get("price_change_30d") or s.metadata.get("change_24h", 0),
                "Period": "30d" if s.metadata.get("price_change_30d") is not None else "24h",
                "Market Cap": s.metadata.get("market_cap", 0),
                "Score": topic.composite_score,
                "Source": s.source,
                "URL": s.url,
            })
    return sorted(watchlist, key=lambda x: x["Score"], reverse=True)[:20]


# ---------------------------------------------------------------------------
# Main UI
# ---------------------------------------------------------------------------
st.markdown("# ◆ Early-Stage Tech Trend Scanner")
st.caption("Identifies emerging technologies and investments using signals from 6 data sources")

# Scan controls
col_btn, col_info = st.columns([1, 4])
with col_btn:
    scan_clicked = st.button("🔄 Scan Now", type="primary", use_container_width=True)

if scan_clicked:
    st.cache_data.clear()

# Run the scan
with st.spinner("Scanning 6 data sources... this takes ~2 minutes on first load"):
    scored, signal_count, cluster_count, elapsed, source_status = run_scan()

# ---------------------------------------------------------------------------
# Header metrics
# ---------------------------------------------------------------------------
m1, m2, m3, m4 = st.columns(4)
m1.metric("Signals Collected", f"{signal_count:,}")
m2.metric("Topics Found", f"{cluster_count:,}")
m3.metric("Top Score", f"{scored[0].composite_score}" if scored else "0")
m4.metric("Scan Time", f"{elapsed:.0f}s")

# Source status
with st.expander("Data Source Status"):
    for name, status in source_status.items():
        icon = "✅" if "signals" in status else "❌"
        st.text(f"  {icon}  {name}: {status}")

# ---------------------------------------------------------------------------
# Methodology
# ---------------------------------------------------------------------------
with st.expander("📊 How Topics Are Scored"):
    st.markdown("""
Each topic receives a **composite score (0–100)** based on 5 weighted factors
designed to surface early-stage technologies with high growth potential:
""")
    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        st.markdown("**Mention Velocity**")
        st.caption(f"Weight: {int(config.WEIGHTS['mention_velocity']*100)}%")
        st.markdown("How fast mentions are growing. Compares last 24h vs prior 24h. New topics get a bonus.")
    with f2:
        st.markdown("**Cross-Source Validation**")
        st.caption(f"Weight: {int(config.WEIGHTS['cross_source']*100)}%")
        st.markdown("Topics on multiple independent sources are more real. Primary anti-noise filter.")
    with f3:
        st.markdown("**Engagement Strength**")
        st.caption(f"Weight: {int(config.WEIGHTS['engagement_strength']*100)}%")
        st.markdown("Upvotes, stars, volume normalized per source. High engagement = people care.")
    with f4:
        st.markdown("**Sentiment Positivity**")
        st.caption(f"Weight: {int(config.WEIGHTS['sentiment_positivity']*100)}%")
        st.markdown("VADER sentiment analysis. Positive buzz scores higher. Filters out 'X is failing' noise.")
    with f5:
        st.markdown("**Early Stage Signal**")
        st.caption(f"Weight: {int(config.WEIGHTS['early_stage_signal']*100)}%")
        st.markdown("Low market cap (<$500M=100), few GitHub stars (<1K=90). Mature = low score here.")

# ---------------------------------------------------------------------------
# Category filter
# ---------------------------------------------------------------------------
all_categories = set()
for t in scored:
    all_categories.update(t.categories)
all_categories = sorted(all_categories)

selected_cat = st.selectbox(
    "Filter by category",
    ["All Categories"] + all_categories,
    index=0,
)

if selected_cat != "All Categories":
    filtered = [t for t in scored if selected_cat in t.categories]
else:
    filtered = scored

# ---------------------------------------------------------------------------
# Top Opportunities table
# ---------------------------------------------------------------------------
st.markdown("## Top Opportunities")

if not filtered:
    st.info("No topics match the selected filter.")
else:
    for topic in filtered[:50]:
        with st.container():
            cols = st.columns([0.5, 3, 1, 2, 1.5, 4])

            with cols[0]:
                sc = topic.composite_score
                color = "#3fb950" if sc >= 60 else "#d29922" if sc >= 35 else "#8b949e"
                st.markdown(f"<h2 style='color:{color}; margin:0;'>{sc}</h2>", unsafe_allow_html=True)

            with cols[1]:
                first_url = topic.cluster.signals[0].url if topic.cluster.signals else "#"
                st.markdown(f"**[{topic.cluster.name}]({first_url})**")
                badges = " ".join(
                    f'<span class="cat-badge {cat_class(c)}">{c}</span>'
                    for c in topic.categories
                )
                st.markdown(badges, unsafe_allow_html=True)

            with cols[2]:
                sources_list = ", ".join(sorted(topic.cluster.sources))
                st.caption(f"{len(topic.cluster.sources)} sources")
                st.caption(f"{len(topic.cluster.signals)} signals")

            with cols[3]:
                factors = topic.factor_scores
                factor_data = pd.DataFrame({
                    "Factor": ["Velocity", "Cross-Src", "Engage", "Sentiment", "Early"],
                    "Score": [
                        factors["mention_velocity"],
                        factors["cross_source"],
                        factors["engagement_strength"],
                        factors["sentiment_positivity"],
                        factors["early_stage_signal"],
                    ],
                })
                st.bar_chart(factor_data.set_index("Factor"), height=80, use_container_width=True)

            with cols[4]:
                src_names = {
                    "hackernews": "HN", "reddit": "Reddit", "google_news": "News",
                    "github": "GitHub", "yfinance": "Finance", "coingecko": "Crypto",
                }
                for s in sorted(topic.cluster.sources):
                    st.caption(f"• {src_names.get(s, s)}")

            with cols[5]:
                st.caption(topic.rationale)

            st.divider()

# ---------------------------------------------------------------------------
# Stock & Crypto Watchlist
# ---------------------------------------------------------------------------
watchlist = build_watchlist(scored)
if watchlist:
    st.markdown("## Stock & Crypto Watchlist")
    wl_df = pd.DataFrame(watchlist)
    display_df = wl_df.copy()
    display_df["Market Cap"] = display_df["Market Cap"].apply(format_market_cap)
    display_df["Price"] = display_df["Price"].apply(lambda x: f"${x:,.2f}" if x else "N/A")
    display_df["Change (%)"] = display_df["Change (%)"].apply(lambda x: f"{x:+.1f}%")
    st.dataframe(
        display_df[["Ticker", "Name", "Price", "Change (%)", "Period", "Market Cap", "Score", "Source"]],
        use_container_width=True,
        hide_index=True,
    )

# ---------------------------------------------------------------------------
# Category Breakdown
# ---------------------------------------------------------------------------
st.markdown("## Category Breakdown")
cat_cols = st.columns(min(len(all_categories), 4))
for i, cat in enumerate(all_categories):
    with cat_cols[i % len(cat_cols)]:
        st.markdown(f"**{cat}**")
        cat_topics = [t for t in scored if cat in t.categories][:5]
        for t in cat_topics:
            st.caption(f"• {t.cluster.name} — {t.composite_score} pts")

# ---------------------------------------------------------------------------
# Recent Signal Feed
# ---------------------------------------------------------------------------
st.markdown("## Recent Signal Feed")
all_recent = []
for topic in scored[:50]:
    for s in topic.cluster.signals:
        all_recent.append({
            "Time": s.timestamp.strftime("%b %d, %H:%M") if s.timestamp else "",
            "Source": s.source,
            "Title": s.title[:120],
            "URL": s.url,
            "Score": s.score,
        })
all_recent.sort(key=lambda x: x["Time"], reverse=True)

if all_recent:
    feed_df = pd.DataFrame(all_recent[:30])
    st.dataframe(
        feed_df[["Time", "Source", "Title", "Score"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Title": st.column_config.TextColumn(width="large"),
        },
    )

# ---------------------------------------------------------------------------
# Disclaimer
# ---------------------------------------------------------------------------
st.divider()
st.warning(
    "**Disclaimer:** This tool identifies emerging technology trends for research and "
    "educational purposes only. It does not constitute financial advice, investment "
    "recommendations, or solicitation to buy/sell any securities or cryptocurrencies. "
    "Past trends do not predict future performance. Always conduct your own research "
    "and consult a qualified financial advisor before making investment decisions."
)
st.caption("Data sources: Hacker News, Google News, Reddit, GitHub Trending, Yahoo Finance, CoinGecko")
