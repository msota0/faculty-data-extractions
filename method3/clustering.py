# clustering.py
from typing import List, Dict
import numpy as np
from sklearn.cluster import KMeans
from keyword_miner import mine_phrases, simple_tokenize, STOPWORDS

def cluster_papers_for_faculty(faculty, max_clusters=5, min_papers_for_clustering=3):
    """
    Cluster papers into themes using k-means on embeddings.
    """
    # gather embeddings
    paper_ids = []
    vectors = []
    for i, p in enumerate(faculty.papers):
        if p.embedding is None:
            continue
        paper_ids.append(i)
        vectors.append(np.array(p.embedding))
    if len(vectors) < min_papers_for_clustering:
        faculty.theme_clusters = []
        return faculty

    X = np.vstack(vectors)
    n_clusters = min(max_clusters, len(vectors))
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(X)

    clusters: Dict[int, Dict[str, object]] = {}
    for idx, label in zip(paper_ids, labels):
        clusters.setdefault(int(label), {"cluster_id": int(label), "paper_indices": [], "top_phrases": [], "label": ""})
        clusters[label]["paper_indices"].append(idx)

    # derive top phrases per cluster
    for cid, info in clusters.items():
        texts = []
        for idx in info["paper_indices"]:
            p = faculty.papers[idx]
            if p.title:
                texts.append(p.title)
            if p.abstract:
                texts.append(p.abstract)
        corpus = "\n".join(texts)
        phrases = mine_phrases(corpus, n_min=1, n_max=4, min_freq=2)
        info["top_phrases"] = phrases[:10]
        # simple cluster label = first 2–3 phrases joined
        info["label"] = ", ".join(phrases[:3]) if phrases else f"Theme {cid}"

    faculty.theme_clusters = list(clusters.values())
    return faculty
