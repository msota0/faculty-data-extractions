# similarity.py
from typing import List, Dict, Tuple
import numpy as np
from objects import Faculty

def cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)

def build_faculty_similarity(faculties: List[Faculty], top_k: int = 5) -> Dict[str, List[Tuple[str, float]]]:
    """
    Build a similarity graph: for each faculty, top K most similar others.
    Assumes faculty.faculty_embedding is set.
    """
    ids = []
    vecs = []
    for f in faculties:
        if f.faculty_embedding is None:
            continue
        ids.append(f.orcid_id)
        vecs.append(np.array(f.faculty_embedding))
    vecs = np.vstack(vecs)

    result: Dict[str, List[Tuple[str, float]]] = {}
    for i, (fid, v) in enumerate(zip(ids, vecs)):
        sims = []
        for j, (fid2, v2) in enumerate(zip(ids, vecs)):
            if i == j:
                continue
            sims.append((fid2, cosine_sim(v, v2)))
        sims.sort(key=lambda x: x[1], reverse=True)
        result[fid] = sims[:top_k]
    return result
