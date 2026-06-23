# evaluation.py
from collections import Counter
from typing import Dict, Any

from objects import Faculty


def summarize_faculty_coverage(f: Faculty) -> Dict[str, Any]:
    """
    METHOD 7:
    Simple coverage/health summary for one faculty.
    """
    n_papers = len(f.papers)
    by_source = Counter()
    n_with_abstract = 0
    years = []

    for p in f.papers:
        if p.abstract:
            n_with_abstract += 1
        if p.year:
            years.append(p.year)

        for src in p.source_ids.keys():
            by_source[src] += 1

    coverage = {
        "num_papers": n_papers,
        "num_with_abstract": n_with_abstract,
        "abstract_coverage_ratio": (n_with_abstract / n_papers) if n_papers else 0.0,
        "sources_breakdown": dict(by_source),
        "years_min": min(years) if years else None,
        "years_max": max(years) if years else None,
    }
    return coverage


def print_coverage_report(f: Faculty) -> None:
    c = summarize_faculty_coverage(f)
    print(f"\n[Coverage] {f.name} ({f.orcid_id})")
    print(f"  Papers: {c['num_papers']}")
    print(f"  With abstract: {c['num_with_abstract']} "
          f"({c['abstract_coverage_ratio']:.1%})")
    print(f"  Years: {c['years_min']} – {c['years_max']}")
    print("  Sources:")
    for src, count in c["sources_breakdown"].items():
        print(f"    - {src}: {count}")
