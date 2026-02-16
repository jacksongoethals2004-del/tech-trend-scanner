"""VADER-based sentiment scoring for topic clusters."""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from analysis.normalizer import TopicCluster


_analyzer = SentimentIntensityAnalyzer()


def compute_sentiment(cluster: TopicCluster) -> float:
    """
    Compute average compound sentiment score for a topic cluster.
    Returns a value from -1.0 (very negative) to +1.0 (very positive).
    """
    scores = []
    for signal in cluster.signals:
        text = f"{signal.title} {signal.text}"
        if not text.strip():
            continue
        compound = _analyzer.polarity_scores(text)["compound"]
        scores.append(compound)
    return sum(scores) / len(scores) if scores else 0.0
