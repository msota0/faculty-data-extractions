# citation_summary.py
from collections import defaultdict
from objects import Faculty, Paper


def compute_citation_summary(f: Faculty) -> Faculty:
    """
    Build a lightweight citation graph summary for a faculty member, using
    OpenAlex metadata already attached to each Paper:

      - p.meta["openalex_referenced_works"]: list of OpenAlex IDs cited by this paper
      - p.meta["openalex_cited_by_count"]: number of works that cite this paper

    The result is stored on the Faculty as f.citation_graph, with structure:
      {
        "total_references": int,
        "total_cited_by": int,
        "per_year": [
          {"year": 2014, "references": 12, "cited_by": 5},
          ...
        ]
      }
    """
    per_year = defaultdict(lambda: {"references": 0, "cited_by": 0})
    total_references = 0
    total_cited_by = 0

    for p in f.papers:
        year = p.year if isinstance(p.year, int) else None

        refs = len(p.meta.get("openalex_referenced_works", []))
        cited = p.meta.get("openalex_cited_by_count", 0) or 0

        total_references += refs
        total_cited_by += cited

        if year is not None:
            per_year[year]["references"] += refs
            per_year[year]["cited_by"] += cited

    f.citation_graph = {
        "total_references": total_references,
        "total_cited_by": total_cited_by,
        "per_year": [
            {
                "year": year,
                "references": vals["references"],
                "cited_by": vals["cited_by"],
            }
            for year, vals in sorted(per_year.items())
        ],
    }

    return f
