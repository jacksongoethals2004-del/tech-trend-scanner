"""Entity extraction and topic clustering from raw signals."""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Set

from collectors.base import RawSignal
import config


@dataclass
class TopicCluster:
    name: str
    aliases: List[str] = field(default_factory=list)
    signals: List[RawSignal] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    sources: Set[str] = field(default_factory=set)
    earliest_mention: datetime = field(default=None)
    latest_mention: datetime = field(default=None)
    financial_data: dict = field(default_factory=dict)


def normalize_signals(signals: List[RawSignal]) -> Dict[str, TopicCluster]:
    """Group raw signals into topic clusters by extracting and matching entities."""
    entity_signals: Dict[str, List[RawSignal]] = defaultdict(list)

    for signal in signals:
        entities = _extract_entities(signal)
        for entity in entities:
            entity_signals[entity].append(signal)

    # Merge similar entities
    merged = _merge_similar_entities(entity_signals)

    # Build TopicCluster objects
    clusters = {}
    for name, sigs in merged.items():
        if len(sigs) < 2:
            continue  # Drop singleton mentions (noise)

        sources = {s.source for s in sigs}
        timestamps = [s.timestamp for s in sigs if s.timestamp]

        clusters[name] = TopicCluster(
            name=name,
            signals=sigs,
            sources=sources,
            earliest_mention=min(timestamps) if timestamps else None,
            latest_mention=max(timestamps) if timestamps else None,
        )

    return clusters


def _extract_entities(signal: RawSignal) -> List[str]:
    """Extract entity names from a signal's title and text."""
    entities = []
    combined = f"{signal.title} {signal.text}"
    combined_lower = combined.lower()

    # Match known entities
    for entity in config.KNOWN_ENTITIES:
        if entity.lower() in combined_lower:
            entities.append(entity)

    # Match ticker symbols like $TSLA or $BTC
    tickers = re.findall(r'\$([A-Z]{1,5})\b', combined)
    for t in tickers:
        entities.append(f"${t}")

    # Extract capitalized multi-word phrases (likely proper nouns / company names)
    # e.g., "Quantum Computing Inc" or "Solid Power"
    phrases = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b', combined)
    for phrase in phrases:
        # Filter out common non-entity phrases
        if phrase.lower() not in _COMMON_PHRASES and len(phrase) > 4:
            entities.append(phrase)

    # For GitHub signals, use repo name
    if signal.source == "github":
        repo = signal.metadata.get("repo", "")
        if repo:
            entities.append(repo)

    # For crypto signals, use coin name
    if signal.source == "coingecko":
        coin_id = signal.metadata.get("coin_id", "")
        if coin_id:
            entities.append(signal.title.split("(")[0].strip())

    # For finance signals, use ticker
    if signal.source == "yfinance":
        ticker = signal.metadata.get("ticker", "")
        if ticker:
            entities.append(f"${ticker}")

    # Category keyword matching (to catch topics that aren't named entities)
    for cat_name, keywords in config.CATEGORIES.items():
        for kw in keywords:
            if len(kw) > 3 and kw in combined_lower:
                # Use the category keyword as a topic (e.g., "nuclear fusion")
                if kw not in [e.lower() for e in entities]:
                    entities.append(kw.title())
                break  # One match per category is enough

    return list(set(entities))


def _merge_similar_entities(
    entity_signals: Dict[str, List[RawSignal]]
) -> Dict[str, List[RawSignal]]:
    """Merge entities that refer to the same thing."""
    # Build a mapping of lowercase -> canonical name
    canonical: Dict[str, str] = {}
    for name in sorted(entity_signals.keys(), key=lambda x: len(x), reverse=True):
        lower = name.lower().strip()
        if lower not in canonical:
            canonical[lower] = name
        # Also check if this name is a substring of an existing canonical name
        # e.g., "OpenAI" and "Open AI" -> merge to "OpenAI"
        for existing_lower, existing_name in list(canonical.items()):
            if existing_lower != lower:
                if lower in existing_lower or existing_lower in lower:
                    # Merge the shorter one into the longer one
                    longer = existing_name if len(existing_lower) > len(lower) else name
                    shorter = name if len(existing_lower) > len(lower) else existing_name
                    canonical[lower] = longer
                    canonical[existing_lower] = longer
                    break

    # Rebuild with canonical names
    merged: Dict[str, List[RawSignal]] = defaultdict(list)
    for name, sigs in entity_signals.items():
        lower = name.lower().strip()
        canon = canonical.get(lower, name)
        merged[canon].extend(sigs)

    # Deduplicate signals within each cluster (same URL = same signal)
    for name in merged:
        seen_urls = set()
        deduped = []
        for sig in merged[name]:
            if sig.url not in seen_urls:
                seen_urls.add(sig.url)
                deduped.append(sig)
        merged[name] = deduped

    return dict(merged)


_COMMON_PHRASES = {
    "the new", "new york", "last week", "next year", "this week",
    "last year", "the first", "the most", "the best", "the top",
    "how to", "what is", "united states", "united kingdom",
    "press release", "read more", "sign up", "log in",
    "terms of", "privacy policy", "all rights",
}
