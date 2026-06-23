# dedupe_merge.py
from typing import Dict, Tuple

from objects import Faculty, Paper


def _paper_key(p: Paper) -> Tuple[str, str, int]:
    """
    Key for deduplication:
      - DOI if present (lowercased)
      - else title (stripped + lowercased)
      - plus year (or 0 if None)
    """
    doi = (p.doi or "").strip().lower()
    title = (p.title or "").strip().lower()
    year = p.year or 0
    return (doi, title, year)


def dedupe_and_merge_papers(f: Faculty) -> Faculty:
    """
    METHOD 3:
    Deduplicate f.papers by DOI + title + year.
    Merge source_ids and metadata where possible.
    """
    merged: Dict[Tuple[str, str, int], Paper] = {}

    for p in f.papers:
        key = _paper_key(p)
        if key not in merged:
            merged[key] = p
            continue

        existing = merged[key]

        # Merge sources
        existing.source_ids.update(p.source_ids)

        # Prefer non-empty title / abstract / year
        if not existing.title and p.title:
            existing.title = p.title
        if not existing.abstract and p.abstract:
            existing.abstract = p.abstract
        if not existing.year and p.year:
            existing.year = p.year

        # Merge metadata (shallow merge)
        for k, v in p.meta.items():
            if k not in existing.meta:
                existing.meta[k] = v

    f.papers = list(merged.values())
    return f
