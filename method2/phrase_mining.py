# phrase_mining.py
import re
from collections import Counter, defaultdict
from typing import List, Dict, Tuple
from objects import Faculty, Corpus

STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "about",
    "their", "they", "them", "which", "have", "has", "had",
    "over", "under", "between", "within", "upon", "than", "these",
    "those", "what", "when", "where", "while", "during", "after",
    "before", "also", "such", "more", "most", "many",
    "much", "some", "any", "each", "other",
    "to", "of", "in", "on", "by", "an", "a", "is", "are", "was", "were",
    "as", "at", "it", "its", "or", "be", "we", "our", "you", "your",
    "based", "study", "studies", "case", "cases", "analysis",
    "effect", "effects", "methods", "results", "introduction",
    "conclusion", "discussion", "section", "sections", "paper",
    "article", "journal", "volume", "issue", "abstract",
}


def _tokenize(text: str) -> List[str]:
    text = text.lower()
    tokens = re.findall(r"[a-zA-Z][a-zA-Z\-]+", text)
    return [t for t in tokens if t not in STOPWORDS and len(t) >= 3]


def _faculty_text(f: Faculty) -> str:
    # all titles + abstracts for that faculty
    parts = []
    for p in f.papers:
        if p.title:
            parts.append(p.title)
        if p.abstract:
            parts.append(p.abstract)
    return " ".join(parts)


def collect_global_counts(corpus: Corpus):
    token_counts = Counter()
    bigram_counts = Counter()
    doc_count = 0

    for f in corpus.faculty_list:
        text = _faculty_text(f)
        if not text.strip():
            continue
        doc_count += 1
        tokens = _tokenize(text)
        token_counts.update(tokens)

        for i in range(len(tokens) - 1):
            bigram = (tokens[i], tokens[i+1])
            bigram_counts[bigram] += 1

    corpus.token_counts = dict(token_counts)
    corpus.phrase_counts = {f"{w1} {w2}": c for (w1, w2), c in bigram_counts.items()}


def compute_pmi_for_bigrams(corpus: Corpus, min_freq: int = 3, min_pmi: float = 2.0) -> List[str]:
    """
    Compute PMI over bigrams across the whole corpus.
    Return a list of good phrase candidates like 'mixed methods', 'information literacy'.
    """
    token_counts = corpus.token_counts
    bigram_raw = corpus.phrase_counts

    total_tokens = sum(token_counts.values())
    total_bigrams = sum(bigram_raw.values())

    good_phrases = []

    for bigram_str, count in bigram_raw.items():
        if count < min_freq:
            continue

        w1, w2 = bigram_str.split()
        c1 = token_counts.get(w1, 1)
        c2 = token_counts.get(w2, 1)

        p_w1 = c1 / total_tokens
        p_w2 = c2 / total_tokens
        p_w1w2 = count / total_bigrams

        import math
        pmi = math.log(p_w1w2 / (p_w1 * p_w2) + 1e-10, 2)

        if pmi >= min_pmi:
            good_phrases.append(bigram_str)

    return good_phrases
