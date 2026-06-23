# keyword_miner.py
import re
from collections import Counter
from typing import List

# Very small stopword list; feel free to expand or use nltk if you want.
STOPWORDS = {
    "the", "and", "of", "to", "in", "for", "a", "an", "on", "by", "with",
    "from", "at", "this", "that", "these", "those", "is", "are", "was",
    "were", "be", "being", "been", "it", "its", "as", "or", "we", "our",
    "their", "they", "you", "your"
}


def simple_tokenize(text: str) -> List[str]:
    """
    Simple whitespace + punctuation-based tokenizer.
    """
    text = re.sub(r"[^A-Za-z]+", " ", text)
    tokens = text.strip().split()
    return tokens


def normalize_phrase(phrase: str) -> str:
    return re.sub(r"\s+", " ", phrase.strip().lower())


def mine_phrases(corpus: str, n_min: int = 1, n_max: int = 4, min_freq: int = 2) -> List[str]:
    """
    Very basic n-gram frequency miner.
    """
    tokens = simple_tokenize(corpus)
    tokens = [t.lower() for t in tokens if t.lower() not in STOPWORDS]

    counter = Counter()
    for n in range(n_min, n_max + 1):
        if len(tokens) < n:
            continue
        for i in range(len(tokens) - n + 1):
            phrase = " ".join(tokens[i : i + n])
            counter[phrase] += 1

    candidates = [p for p, c in counter.items() if c >= min_freq]
    candidates.sort(key=lambda p: counter[p], reverse=True)
    return candidates


def build_text_corpus(faculty) -> str:
    """
    Concatenate all titles + abstracts for a faculty into one text blob.
    """
    chunks = []
    for p in faculty.papers:
        if p.title:
            chunks.append(p.title)
        if p.abstract:
            chunks.append(p.abstract)
    return "\n".join(chunks)


BROAD_NOISY_TERMS = {
    "computer science",
    "state (computer science)",
    "operating system",
    "algorithm",
    # extend as you debug more
}


def collect_native_topics_only(faculty, min_freq: int = 1) -> List[str]:
    """
    Use only OpenAlex topics (optionally S2 fields later), with noise filtered out.
    """
    counter = Counter()

    for p in faculty.papers:
        for topic in p.meta.get("openalex_topics", []):
            norm = normalize_phrase(topic)
            if norm in BROAD_NOISY_TERMS:
                continue
            counter[norm] += 1

        # Optional: carefully filtered S2 fieldsOfStudy
        # for fos in p.meta.get("s2_fields_of_study", []):
        #     norm = normalize_phrase(fos)
        #     if norm in BROAD_NOISY_TERMS:
        #         continue
        #     counter[norm] += 1

    candidates = [
        k for k, c in counter.items()
        if c >= min_freq and 2 <= len(k) <= 80
    ]
    candidates.sort(key=lambda k: counter[k], reverse=True)
    return candidates


def extract_mined_keywords_for_faculty(faculty, min_freq: int = 2, top_k: int = 50) -> List[str]:
    corpus = build_text_corpus(faculty)
    phrases = mine_phrases(corpus, n_min=1, n_max=4, min_freq=min_freq)
    return phrases[:top_k]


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
    alpha: float = 1.0,
    beta: float = 1.0,
    gamma: float = 0.5,
    recent_year_threshold: int = 2018,
):
    """
    Score each native topic using:
    - alpha * metadata frequency
    - beta  * text frequency
    - gamma * recency weight
    """
    # 1) metadata frequency
    meta_counter = Counter()
    for p in faculty.papers:
        topics = [normalize_phrase(t) for t in p.meta.get("openalex_topics", [])]
        for t in topics:
            if t in BROAD_NOISY_TERMS:
                continue
            meta_counter[t] += 1

    # 2) text evidence
    text_counter = topic_text_frequency(faculty)

    # 3) recency
    recent_counter = Counter()
    for p in faculty.papers:
        if not p.year or p.year < recent_year_threshold:
            continue
        for t in p.meta.get("openalex_topics", []):
            t = normalize_phrase(t)
            if t in BROAD_NOISY_TERMS:
                continue
            recent_counter[t] += 1

    scores = {}
    for topic in set(meta_counter.keys()) | set(text_counter.keys()):
        m = meta_counter[topic]
        t = text_counter[topic]
        r = 1 if recent_counter[topic] > 0 else 0
        scores[topic] = alpha*m + beta*t + gamma*r

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return ranked
