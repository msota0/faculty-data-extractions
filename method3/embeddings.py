# embeddings.py
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from objects import Faculty

_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def compute_paper_embeddings(fac: Faculty) -> Faculty:
    """
    For each paper, compute an embedding from title + abstract.
    Also store a faculty-level embedding (mean of paper embeddings).
    """
    model = get_model()

    texts = []
    idxs = []
    for i, p in enumerate(fac.papers):
        parts = []
        if p.title:
            parts.append(p.title)
        if p.abstract:
            parts.append(p.abstract)
        if not parts:
            continue
        texts.append(" ".join(parts))
        idxs.append(i)

    if not texts:
        return fac  # nothing to embed

    embs = model.encode(texts, show_progress_bar=False)
    embs = np.array(embs)

    for idx, vec in zip(idxs, embs):
        fac.papers[idx].embedding = vec.tolist()

    fac.faculty_embedding = embs.mean(axis=0).tolist()
    return fac
