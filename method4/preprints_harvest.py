# preprints_harvest.py
from typing import List, Dict, Any

from objects import Faculty, Paper
from openalex_client import normalize_doi

# Optional client imports – guard them so things still run without them
try:
    import arxiv_client  # you can define this
except ImportError:
    arxiv_client = None

try:
    import ssrn_client
except ImportError:
    ssrn_client = None

try:
    import hal_client
except ImportError:
    hal_client = None

try:
    import repec_client
except ImportError:
    repec_client = None

try:
    import osf_client
except ImportError:
    osf_client = None


def _paper_from_generic_record(rec: Dict[str, Any], source: str) -> Paper:
    """
    Minimal adapter to turn a generic preprint record into a Paper.
    Expected keys (you can adjust per client):
      - 'title'
      - 'doi' (optional; may be None / missing)
      - 'year'
      - 'id' or 'identifier'
      - 'abstract'
    """
    title = rec.get("title") or ""
    doi = normalize_doi(rec.get("doi"))
    year = rec.get("year")
    identifier = rec.get("id") or rec.get("identifier", "")

    p = Paper(
        canonical_id=doi or title,
        doi=doi,
        title=title,
        abstract=rec.get("abstract"),
        year=year,
        source_ids={source: identifier},
        meta={},
    )
    return p


def harvest_preprints_for_faculty(f: Faculty) -> List[Paper]:
    """
    METHOD 4:
    Given a Faculty, try to harvest preprints from multiple sources by name.

    This is intentionally conservative: it may return an empty list if
    no clients are configured. You can expand each block as you add real
    client implementations.
    """
    all_preprints: List[Paper] = []

    # ---- arXiv example (to be implemented in your arxiv_client) ----
    if arxiv_client is not None and hasattr(arxiv_client, "search_author"):
        try:
            arxiv_results = arxiv_client.search_author(f.name)
            for rec in arxiv_results or []:
                all_preprints.append(_paper_from_generic_record(rec, "arxiv"))
        except Exception as e:
            print(f"[PREPRINT] arXiv error for {f.name}: {e}")

    # ---- SSRN example ----
    if ssrn_client is not None and hasattr(ssrn_client, "search_author"):
        try:
            ssrn_results = ssrn_client.search_author(f.name)
            for rec in ssrn_results or []:
                all_preprints.append(_paper_from_generic_record(rec, "ssrn"))
        except Exception as e:
            print(f"[PREPRINT] SSRN error for {f.name}: {e}")

    # ---- HAL, RePEc, OSF: similar pattern ----
    # Fill in as you implement these clients

    return all_preprints


def enrich_faculty_with_preprints(f: Faculty) -> Faculty:
    """
    Append harvested preprints to f.papers (dedup comes later).
    """
    preprints = harvest_preprints_for_faculty(f)
    f.papers.extend(preprints)
    return f
