# temporal.py
from collections import Counter, defaultdict
from typing import Dict, List
from keyword_miner import normalize_phrase
from objects import Faculty

def bucket_year(year: int) -> str:
    if year is None:
        return "unknown"
    if year < 2015:
        return "pre_2015"
    elif year <= 2019:
        return "2015_2019"
    else:
        return "2020_plus"

def compute_temporal_topics(fac: Faculty, min_freq=1) -> Dict[str, Dict[str, List[str]]]:
    """
    Returns:
    {
      "pre_2015": {"top_keywords": [...], "emerging": [...], "declining": [...]},
      ...
    }
    """
    # topics per bucket
    bucket_topics = defaultdict(list)
    for p in fac.papers:
        b = bucket_year(p.year)
        topics = [normalize_phrase(t) for t in p.meta.get("openalex_topics", [])]
        bucket_topics[b].extend(topics)

    bucket_counts = {b: Counter(ts) for b, ts in bucket_topics.items()}
    result: Dict[str, Dict[str, List[str]]] = {}

    # compute top_keywords for each bucket
    for b, counter in bucket_counts.items():
        tops = [k for k, c in counter.items() if c >= min_freq]
        tops.sort(key=lambda k: counter[k], reverse=True)
        result[b] = {"top_keywords": tops, "emerging": [], "declining": []}

    # emerging/declining:
    # emerging in 2020+ = appear there, not in older buckets
    older_topics = set(bucket_counts.get("pre_2015", [])) | set(bucket_counts.get("2015_2019", []))
    recent_topics = set(bucket_counts.get("2020_plus", []))
    emerging = sorted(list(recent_topics - older_topics))
    declining = sorted(list(older_topics - recent_topics))

    if "2020_plus" in result:
        result["2020_plus"]["emerging"] = emerging
    if "pre_2015" in result:
        result["pre_2015"]["declining"] = declining

    return result
