# keyword_extraction.py
from collections import defaultdict
from typing import Dict, List, Tuple

from models import Topic


def aggregate_topics_from_works(works: List[Dict]) -> List[Topic]:
    """
    Aggregate OpenAlex concepts across all works.
    Each work typically has a "concepts" list:
      [{"id": ..., "display_name": ..., "level": 0/1/2, "score": ...}, ...]
    We sum scores per display_name.
    """
    topic_scores: Dict[str, float] = defaultdict(float)
    topic_levels: Dict[str, int] = {}

    for work in works:
        concepts = work.get("concepts", []) or []
        for c in concepts:
            name = c.get("display_name")
            score = c.get("score", 0.0) or 0.0
            level = c.get("level")

            if not name:
                continue

            topic_scores[name] += float(score)

            # Prefer the lowest level (more specific) if multiple levels appear
            if level is not None:
                if name not in topic_levels or level < topic_levels[name]:
                    topic_levels[name] = level

    topics: List[Topic] = []
    for name, score in topic_scores.items():
        level = topic_levels.get(name)
        topics.append(Topic(name=name, score=score, level=level))

    # Sort by total score descending
    topics.sort(key=lambda t: t.score, reverse=True)
    return topics


def split_primary_secondary_topics(
    topics: List[Topic], primary_n: int = 5, secondary_n: int = 10
) -> Tuple[List[str], List[str]]:
    """
    Turn a sorted topic list into primary + secondary topic name lists.
    """
    primary = [t.name for t in topics[:primary_n]]
    secondary = [t.name for t in topics[primary_n : primary_n + secondary_n]]
    return primary, secondary


def merge_keywords(
    orcid_keywords: List[str],
    primary_topics: List[str],
    secondary_topics: List[str],
) -> List[str]:
    """
    Combine ORCID keywords + topics into one deduplicated keyword list.
    You can tweak the order/priority as you like.
    """
    combined: List[str] = []

    def add_list(items: List[str]):
        seen_lower = {x.lower() for x in combined}
        for item in items:
            if not item:
                continue
            key = item.lower()
            if key not in seen_lower:
                combined.append(item)
                seen_lower.add(key)

    # You can change the priority order here.
    add_list(orcid_keywords)
    add_list(primary_topics)
    add_list(secondary_topics)

    return combined
