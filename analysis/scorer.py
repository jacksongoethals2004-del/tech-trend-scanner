"""Core scoring algorithm — 5-factor weighted composite score for topic clusters."""

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Dict, List

from analysis.normalizer import TopicCluster
from analysis.sentiment import compute_sentiment
from analysis.categorizer import categorize_cluster
import config


@dataclass
class ScoredTopic:
    cluster: TopicCluster
    composite_score: float
    factor_scores: Dict[str, float]
    rank: int = 0
    rationale: str = ""
    categories: List[str] = field(default_factory=list)


def score_topics(clusters: Dict[str, TopicCluster]) -> List[ScoredTopic]:
    """Score and rank all topic clusters. Returns sorted list (highest score first)."""
    scored = []
    for name, cluster in clusters.items():
        cluster.categories = categorize_cluster(cluster)

        factors = {
            "mention_velocity":     _velocity_score(cluster),
            "cross_source":         _cross_source_score(cluster),
            "engagement_strength":  _engagement_score(cluster),
            "sentiment_positivity": _sentiment_score(cluster),
            "early_stage_signal":   _early_stage_score(cluster),
        }

        composite = sum(
            factors[k] * config.WEIGHTS[k] for k in config.WEIGHTS
        )

        rationale = _build_rationale(cluster, factors, composite)

        scored.append(ScoredTopic(
            cluster=cluster,
            composite_score=round(composite, 1),
            factor_scores=factors,
            rationale=rationale,
            categories=cluster.categories,
        ))

    scored.sort(key=lambda t: t.composite_score, reverse=True)
    for i, topic in enumerate(scored):
        topic.rank = i + 1

    return scored


def _velocity_score(cluster: TopicCluster) -> float:
    """How fast are mentions increasing? (0-100)"""
    now = datetime.now(timezone.utc)
    cutoff_recent = now - timedelta(hours=24)
    cutoff_older = now - timedelta(hours=48)

    recent = sum(1 for s in cluster.signals
                 if s.timestamp and s.timestamp.tzinfo and s.timestamp >= cutoff_recent)
    older = sum(1 for s in cluster.signals
                if s.timestamp and s.timestamp.tzinfo and cutoff_older <= s.timestamp < cutoff_recent)

    if older == 0 and recent > 0:
        return 70.0  # New appearance bonus
    if older == 0:
        return 0.0

    ratio = recent / older
    if ratio >= 5.0:
        return 100.0
    elif ratio >= 3.0:
        return 80.0
    elif ratio >= 2.0:
        return 60.0
    elif ratio >= 1.5:
        return 40.0
    elif ratio >= 1.0:
        return 20.0
    return 0.0


def _cross_source_score(cluster: TopicCluster) -> float:
    """How many independent sources mention this? (0-100)"""
    n = len(cluster.sources)
    if n >= 5:
        return 100.0
    elif n == 4:
        return 80.0
    elif n == 3:
        return 60.0
    elif n == 2:
        return 35.0
    return 10.0


def _engagement_score(cluster: TopicCluster) -> float:
    """Normalized engagement across sources. (0-100)"""
    scores = []
    for s in cluster.signals:
        if s.source == "hackernews":
            scores.append(min(s.score / 100, 1.0))
        elif s.source == "reddit":
            scores.append(min(s.score / 500, 1.0))
        elif s.source == "github":
            delta = s.metadata.get("stars_delta", 0)
            scores.append(min(delta / 200, 1.0))
        elif s.source == "google_news":
            scores.append(0.5)
        elif s.source == "yfinance":
            vr = s.metadata.get("volume_ratio", 1.0)
            scores.append(min(vr / 2.0, 1.0))
        elif s.source == "coingecko":
            mc = s.metadata.get("market_cap", 1)
            vol = s.metadata.get("volume_24h", 0)
            scores.append(min(vol / max(mc, 1), 1.0))

    return (sum(scores) / len(scores) * 100) if scores else 0.0


def _sentiment_score(cluster: TopicCluster) -> float:
    """VADER sentiment mapped to 0-100. (0-100)"""
    raw = compute_sentiment(cluster)
    return (raw + 1.0) / 2.0 * 100


def _early_stage_score(cluster: TopicCluster) -> float:
    """Indicators of early-stage opportunity. (0-100)"""
    sub_scores = []

    # Financial market cap signal
    for s in cluster.signals:
        mc = s.metadata.get("market_cap", 0)
        if mc > 0:
            if mc < 500_000_000:
                sub_scores.append(100.0)
            elif mc < 2_000_000_000:
                sub_scores.append(75.0)
            elif mc < 10_000_000_000:
                sub_scores.append(50.0)
            elif mc < 50_000_000_000:
                sub_scores.append(25.0)
            else:
                sub_scores.append(5.0)

    # GitHub stars signal
    for s in cluster.signals:
        stars = s.metadata.get("stars_total", 0)
        if stars > 0:
            if stars < 1000:
                sub_scores.append(90.0)
            elif stars < 5000:
                sub_scores.append(70.0)
            elif stars < 20000:
                sub_scores.append(50.0)
            else:
                sub_scores.append(20.0)

    # Recency heuristic (if no financial/GitHub data)
    if not sub_scores:
        if cluster.earliest_mention:
            now = datetime.now(timezone.utc)
            age = now - cluster.earliest_mention
            if age < timedelta(days=7):
                sub_scores.append(80.0)
            elif age < timedelta(days=30):
                sub_scores.append(60.0)
            else:
                sub_scores.append(30.0)
        else:
            sub_scores.append(50.0)

    return sum(sub_scores) / len(sub_scores) if sub_scores else 50.0


def _build_rationale(cluster: TopicCluster, factors: Dict[str, float], composite: float) -> str:
    """Generate a human-readable explanation for why this topic scored as it did."""
    parts = []

    # Sources
    source_names = {
        "hackernews": "Hacker News",
        "reddit": "Reddit",
        "google_news": "Google News",
        "github": "GitHub",
        "yfinance": "Yahoo Finance",
        "coingecko": "CoinGecko",
    }
    sources_str = ", ".join(source_names.get(s, s) for s in sorted(cluster.sources))
    parts.append(f"Mentioned across {len(cluster.sources)} source(s): {sources_str}")

    # Velocity
    vel = factors["mention_velocity"]
    if vel >= 70:
        parts.append("Rapidly increasing mentions")
    elif vel >= 40:
        parts.append("Growing mention frequency")
    elif vel > 0:
        parts.append("Steady mentions")

    # Engagement
    eng = factors["engagement_strength"]
    if eng >= 70:
        parts.append("High community engagement")
    elif eng >= 40:
        parts.append("Moderate engagement")

    # Sentiment
    sent = factors["sentiment_positivity"]
    if sent >= 70:
        parts.append("Positive sentiment")
    elif sent <= 30:
        parts.append("Negative sentiment")

    # Early stage
    early = factors["early_stage_signal"]
    if early >= 70:
        parts.append("Strong early-stage indicators")
    elif early >= 50:
        parts.append("Moderate early-stage indicators")

    # Financial details if available
    for s in cluster.signals:
        mc = s.metadata.get("market_cap", 0)
        if mc > 0:
            if mc >= 1_000_000_000:
                parts.append(f"Market cap: ${mc / 1_000_000_000:.1f}B")
            else:
                parts.append(f"Market cap: ${mc / 1_000_000:.0f}M")
            break

    return ". ".join(parts) + "."
