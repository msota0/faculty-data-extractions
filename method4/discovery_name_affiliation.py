# discovery_name_affiliation.py
from typing import List, Dict, Any

from objects import Faculty, Paper
from openalex_client import normalize_doi
from affiliation_utils import is_um_affiliation

# Optional: only exists if you add it to openalex_client.py
try:
    from openalex_client import search_openalex_works_by_author_affiliation
except ImportError:
    search_openalex_works_by_author_affiliation = None  # type: ignore


def _make_paper_from_openalex_work(work: Dict[str, Any]) -> Paper:
    doi = normalize_doi(work.get("doi"))
    title = work.get("title") or ""
    year = work.get("publication_year")

    p = Paper(
        canonical_id=doi or title,
        doi=doi,
        title=title,
        abstract=None,  # will be filled in enrichment step
        year=year,
        source_ids={"openalex_search": work.get("id", "")},
        meta={},
    )
    return p


def discover_papers_by_name_affiliation(f: Faculty, affiliation_hint: str = "University of Mississippi") -> List[Paper]:
    """
    METHOD 2:
    Discover additional papers for this faculty using name + affiliation search.

    Currently uses OpenAlex (if `search_openalex_works_by_author_affiliation`
    is available). Filters results to affiliations that match UM using
    `is_um_affiliation(...)`.
    """
    if search_openalex_works_by_author_affiliation is None:
        # No implementation wired up yet; safe no-op.
        return []

    results = search_openalex_works_by_author_affiliation(
        author_name=f.name,
        affiliation_query=affiliation_hint,
    )

    extra_papers: List[Paper] = []
    for w in results or []:
        # Optional additional filtering using affiliation strings
        affs = w.get("authorships", [])
        keep = False
        for a in affs:
            inst = (a.get("institutions") or [])
            for inst_obj in inst:
                aff_str = inst_obj.get("display_name", "") or ""
                if is_um_affiliation(aff_str):
                    keep = True
                    break
            if keep:
                break
        if not keep:
            continue

        p = _make_paper_from_openalex_work(w)
        extra_papers.append(p)

    return extra_papers


def enrich_faculty_with_discovered_papers(f: Faculty, affiliation_hint: str = "University of Mississippi") -> Faculty:
    """
    Convenience wrapper: run discovery and append new papers to f.papers
    (dedup will happen later).
    """
    discovered = discover_papers_by_name_affiliation(f, affiliation_hint=affiliation_hint)
    f.papers.extend(discovered)
    return f
