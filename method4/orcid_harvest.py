# orcid_harvest.py
from typing import Set

from objects import Faculty, Paper
from orcid_client import fetch_orcid_record, parse_orcid_works_with_doi
from openalex_client import normalize_doi


def build_faculty_from_orcid(name: str, orcid_id: str) -> Faculty:
    """
    METHOD 1:
    Seed a Faculty object using ORCID works with DOIs.
    """
    fac = Faculty(name=name, orcid_id=orcid_id)

    record = fetch_orcid_record(orcid_id)
    if not record:
        return fac

    orcid_works = parse_orcid_works_with_doi(record)
    seen_dois: Set[str] = set()

    for w in orcid_works:
        doi_raw = w.get("doi")
        doi = normalize_doi(doi_raw)
        if not doi or doi in seen_dois:
            continue
        seen_dois.add(doi)

        paper = Paper(
            canonical_id=doi,
            doi=doi,
            title=w.get("title") or "",
            abstract=None,
            year=w.get("year"),
            source_ids={"orcid": w.get("orcid_work_id", "")},
            meta={},
        )
        fac.papers.append(paper)

    return fac
