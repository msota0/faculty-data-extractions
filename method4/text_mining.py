# text_mining.py
from objects import Faculty
from embeddings import compute_paper_embeddings
from clustering import cluster_papers_for_faculty
from temporal import compute_temporal_topics
from keyword_miner import (
    collect_native_topics_only,
    extract_mined_keywords_for_faculty,
    hybrid_score_topics,
)


def run_text_mining_pipeline(f: Faculty, top_k_keywords: int = 30) -> Faculty:
    """
    METHOD 5:
    Given a Faculty with papers/metadata, run:
      - embeddings
      - clustering
      - temporal topics
      - keyword mining
      - hybrid scoring

    Returns the same Faculty with fields:
      - f.theme_clusters
      - f.temporal_topics
      - f.mined_keywords
      - f.native_keywords
      - f.final_keywords
    """
    # 1) Embeddings + clustering
    f = compute_paper_embeddings(f)
    f = cluster_papers_for_faculty(f)

    # 2) Temporal topics
    f.temporal_topics = compute_temporal_topics(f)

    # 3) Keyword mining (titles + abstracts)
    f.mined_keywords = extract_mined_keywords_for_faculty(f)

    # 4) Native topics (OpenAlex topics only)
    f.native_keywords = collect_native_topics_only(f)

    # 5) Hybrid scoring
    ranked = hybrid_score_topics(f)
    f.final_keywords = [t for t, s in ranked[:top_k_keywords]]

    return f
