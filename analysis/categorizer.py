"""Categorize topic clusters into technology domains."""

from typing import List

from analysis.normalizer import TopicCluster
import config


def categorize_cluster(cluster: TopicCluster) -> List[str]:
    """Assign one or more categories to a topic cluster based on keyword matching."""
    combined_text = ""
    for signal in cluster.signals:
        combined_text += f" {signal.title} {signal.text}"
    combined_lower = combined_text.lower()

    # Also check the cluster name itself
    combined_lower += f" {cluster.name.lower()}"

    categories = []
    for cat_name, keywords in config.CATEGORIES.items():
        for kw in keywords:
            if kw in combined_lower:
                categories.append(cat_name)
                break

    return categories if categories else ["Other"]
