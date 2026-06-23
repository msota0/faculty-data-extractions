# phrase_keywords.py
import re
from collections import Counter
from typing import Dict, List, Tuple

from publication_keywords import reconstruct_abstract

# Reuse / align stopwords with your other module
STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "about",
    "using", "their", "they", "them", "which", "have", "has", "had",
    "over", "under", "between", "within", "upon", "than", "these",
    "those", "what", "when", "where", "while", "during", "after",
    "before", "also", "such", "more", "most", "many", "much", "some",
    "any", "each", "other", "to", "of", "in", "on", "by", "an", "a",
    "is", "are", "was", "were", "as", "at", "it", "its", "or", "be",
    "we", "our", "you", "your",
    # generic academic filler
    "based", "approach", "study", "studies", "case", "cases", "analysis",
    "effect", "effects", "methods", "results", "paper", "article",
    "journal", "volume", "issue", "introduction", "conclusion",
    "discussion", "section", "sections",
}


def _tokenize(text: str) -> List[str]:
    text = text.lower()
    tokens = re.findall(r"[a-zA-Z][a-zA-Z\-]+", text)
    cleaned = [
        t for t in tokens
        if t not in STOPWORDS and len(t) >= 3
    ]
    return cleaned


def _build_corpus_text(orcid_works: List[Dict], openalex_works: List[Dict]) -> str:
    pieces: List[str] = []

    # ORCID titles
    for w in orcid_works:
        title = w.get("title")
        if title:
            pieces.append(str(title))

    # OpenAlex titles + abstracts
    for w in openalex_works:
        title = w.get("title")
        if title:
            pieces.append(str(title))
        abstract_idx = w.get("abstract_inverted_index") or {}
        if abstract_idx:
            pieces.append(reconstruct_abstract(abstract_idx))

    return " ".join(pieces)


def extract_core_phrases_for_faculty(
    orcid_works: List[Dict],
    openalex_works: List[Dict],
    min_bigram_freq: int = 2,
    min_bigram_pmi: float = 0.5,
    top_k: int = 20,
) -> List[str]:
    """
    For one faculty:
      - Build a corpus from titles + abstracts.
      - Tokenize with stopwords removed.
      - Build unigram + bigram counts.
      - Compute PMI for bigrams.
      - Return top_k bigrams that are frequent and have decent PMI.
    """
    corpus_text = _build_corpus_text(orcid_works, openalex_works)
    if not corpus_text.strip():
        return []

    tokens = _tokenize(corpus_text)
    if len(tokens) < 2:
        return []

    unigram_counts = Counter(tokens)
    bigram_counts = Counter()
    total_unigrams = len(tokens)
    total_bigrams = 0

    for i in range(len(tokens) - 1):
        bigram = (tokens[i], tokens[i + 1])
        bigram_counts[bigram] += 1
        total_bigrams += 1

    # Compute PMI for bigrams
    scored_phrases: List[Tuple[str, float]] = []
    for (w1, w2), bigram_freq in bigram_counts.items():
        if bigram_freq < min_bigram_freq:
            continue

        p_w1 = unigram_counts[w1] / total_unigrams
        p_w2 = unigram_counts[w2] / total_unigrams
        p_w1w2 = bigram_freq / total_bigrams

        # avoid division by zero
        if p_w1 <= 0 or p_w2 <= 0 or p_w1w2 <= 0:
            continue

        import math
        pmi = math.log(p_w1w2 / (p_w1 * p_w2), 2)  # log2 PMI

        if pmi >= min_bigram_pmi:
            phrase = f"{w1} {w2}"
            scored_phrases.append((phrase, pmi * bigram_freq))  # weight by freq too

    if not scored_phrases:
        return []

    # Sort by score (pmi * freq) descending
    scored_phrases.sort(key=lambda x: x[1], reverse=True)

    # Deduplicate and keep top_k
    seen = set()
    core_phrases: List[str] = []
    for phrase, _ in scored_phrases:
        if phrase not in seen:
            seen.add(phrase)
            core_phrases.append(phrase)
        if len(core_phrases) >= top_k:
            break

    return core_phrases
