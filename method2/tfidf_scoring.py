# tfidf_scoring.py
from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer
from objects import Corpus, Faculty


def phrases_for_faculty(f: Faculty, good_phrases: List[str]) -> List[str]:
    """
    For a given faculty, return which of the global good_phrases
    actually appear in their text.
    """
    text = (_faculty_text_for_tfidf(f)).lower()
    return [ph for ph in good_phrases if ph in text]


def _faculty_text_for_tfidf(f: Faculty) -> str:
    from phrase_mining import _faculty_text  # reuse
    # you can also append cleaned OpenAlex topics here
    base_text = _faculty_text(f)
    topics_text = " ".join(f.openalex_topics)
    return base_text + " " + topics_text


def compute_faculty_tfidf(corpus: Corpus, good_phrases: List[str], top_k: int = 15):
    """
    Represent each faculty as a 'document' and compute TF-IDF over phrases.
    Store top_k phrases back on faculty.core_phrases.
    """
    # Build docs: one per faculty, containing all text
    docs = []
    for f in corpus.faculty_list:
        docs.append(_faculty_text_for_tfidf(f).lower())

    # Use the phrases as vocabulary
    vectorizer = TfidfVectorizer(vocabulary=good_phrases, ngram_range=(2, 2))
    tfidf_matrix = vectorizer.fit_transform(docs)
    vocab = vectorizer.get_feature_names_out()

    for i, f in enumerate(corpus.faculty_list):
        row = tfidf_matrix[i].toarray()[0]
        # get top_k indices
        ranked_idx = row.argsort()[::-1]
        chosen = []
        for idx in ranked_idx:
            if row[idx] <= 0:
                continue
            phrase = vocab[idx]
            chosen.append(phrase)
            if len(chosen) >= top_k:
                break
        f.core_phrases = chosen
