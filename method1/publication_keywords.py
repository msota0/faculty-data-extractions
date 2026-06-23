# publication_keywords.py
import re
from collections import Counter
from typing import Dict, List, Tuple

# Tiny stopword list to avoid extra dependencies
STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "about",
    "using", "into", "through", "their", "they", "them", "which", "have",
    "has", "had", "into", "over", "under", "between", "within", "upon",
    "to", "of", "in", "on", "by", "an", "a", "is", "are", "was", "were",
    "as", "at", "it", "its", "or", "be", "we", "our", "you", "your",
    "based", "approach", "study", "analysis", "effect", "effects",
    "using", "method", "methods", "results"
}

PROTECTED_PHRASES = [
    "mixed methods",
    "qualitative methods",
    "quantitative methods",
    "case study",
    "case studies",
    "systematic review",
    "randomized controlled trial",
    # add more as you find them in your faculty’s work
]


def reconstruct_abstract(abstract_index: Dict) -> str:
    """
    OpenAlex stores abstracts as an inverted index:
    { "word": [pos1, pos2, ...], ... }
    We reconstruct a simple text string from it.
    """
    if not abstract_index:
        return ""

    positions = []
    for word, inds in abstract_index.items():
        for pos in inds:
            positions.append((pos, word))

    if not positions:
        return ""

    positions.sort(key=lambda x: x[0])
    max_pos = positions[-1][0]
    tokens = [""] * (max_pos + 1)

    for pos, word in positions:
        tokens[pos] = word

    return " ".join(t for t in tokens if t)


def _tokenize(text: str) -> List[str]:
    text = text.lower()
    tokens = re.findall(r"[a-zA-Z][a-zA-Z\-]+", text)
    cleaned = [
        t for t in tokens
        if t not in STOPWORDS and len(t) >= 4
    ]
    return cleaned


def extract_text_keywords_from_works(
    orcid_works: List[Dict],
    openalex_works: List[Dict],
    max_keywords: int = 25,
) -> List[str]:
    """
    Build a big text corpus from:
      - ORCID titles
      - OpenAlex titles + abstracts
    Then extract frequent tokens as keywords.
    """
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
        abstract_text = reconstruct_abstract(abstract_idx)
        if abstract_text:
            pieces.append(abstract_text)

    full_text = " ".join(pieces)
    if not full_text.strip():
        return []

    tokens = _tokenize(full_text)
    if not tokens:
        return []

    counts = Counter(tokens)
    most_common = counts.most_common(max_keywords)
    return [t for t, _ in most_common]


def extract_concept_keywords_from_works(
    openalex_works: List[Dict],
    max_keywords: int = 20,
) -> List[str]:
    """
    Extract frequent concept names from OpenAlex works:
    each work has a list of 'concepts' with display_name.
    """
    counts = Counter()
    for w in openalex_works:
        concepts = w.get("concepts") or []
        for c in concepts:
            name = c.get("display_name")
            if not name:
                continue
            counts[name] += 1

    if not counts:
        return []

    most_common = counts.most_common(max_keywords)
    return [name for name, _ in most_common]


def derive_publication_keywords(
    orcid_works: List[Dict],
    openalex_works: List[Dict],
    max_concept_keywords: int = 15,
    max_text_keywords: int = 25,
) -> Tuple[List[str], List[str]]:
    concept_keywords = extract_concept_keywords_from_works(
        openalex_works, max_keywords=max_concept_keywords
    )
    text_keywords = extract_text_keywords_from_works(
        orcid_works, openalex_works, max_keywords=max_text_keywords
    )

    # --- NEW: protect important phrases like "mixed methods" ---
    protected_found: List[str] = []
    # Build a big text blob from titles + abstracts
    pieces: List[str] = []
    for w in orcid_works:
        title = w.get("title")
        if title:
            pieces.append(str(title))
    for w in openalex_works:
        title = w.get("title")
        if title:
            pieces.append(str(title))
        abstract_idx = w.get("abstract_inverted_index") or {}
        if abstract_idx:
            from publication_keywords import reconstruct_abstract  # or move this import to top
            pieces.append(reconstruct_abstract(abstract_idx))

    full_text = " ".join(pieces).lower()

    for phrase in PROTECTED_PHRASES:
        if phrase in full_text and phrase not in protected_found:
            protected_found.append(phrase)

    # Make sure protected phrases appear in text_keywords
    lower_existing = {k.lower() for k in text_keywords}
    for phrase in protected_found:
        if phrase.lower() not in lower_existing:
            text_keywords.insert(0, phrase)  # put them at the front
            lower_existing.add(phrase.lower())
    # --- end NEW ---

    return concept_keywords, text_keywords

