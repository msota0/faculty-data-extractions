from collections import Counter
from keyword_miner import normalize_phrase   # you already have this
from config import BROAD_NOISY_TERMS         # wherever you store noisy terms


def topic_text_frequency(faculty) -> Counter:
    """
    Approximate 'text evidence' for topics based on overlap with mined phrases.
    """
    freq = Counter()
    mined = [normalize_phrase(m) for m in faculty.mined_keywords]

    for topic in faculty.native_keywords:  # assume these are normalized
        t = normalize_phrase(topic)
        for phrase in mined:
            if t in phrase or phrase in t:
                freq[t] += 1

    return freq



def hybrid_score_topics(
        faculty,
        alpha=1.0,
        beta=1.0,
        gamma=0.5,
        recent_year_threshold=2018):

    # 1) metadata frequency: how many papers have this topic
    meta_counter = Counter()
    for p in faculty.papers:
        topics = [normalize_phrase(t) for t in p.meta.get("openalex_topics", [])]
        for t in topics:
            if t in BROAD_NOISY_TERMS:
                continue
            meta_counter[t] += 1

    # 2) text evidence from mined phrases
    text_counter = topic_text_frequency(faculty)

    # 3) recency weighting
    recent_counter = Counter()
    for p in faculty.papers:
        if not p.year or p.year < recent_year_threshold:
            continue
        for t in p.meta.get("openalex_topics", []):
            t = normalize_phrase(t)
            if t in BROAD_NOISY_TERMS:
                continue
            recent_counter[t] += 1

    # final scores
    scores = {}
    for topic in set(meta_counter.keys()) | set(text_counter.keys()):
        m = meta_counter[topic]        # metadata frequency
        t = text_counter[topic]        # text overlap
        r = 1 if recent_counter[topic] > 0 else 0   # recency boost
        scores[topic] = alpha*m + beta*t + gamma*r

    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
