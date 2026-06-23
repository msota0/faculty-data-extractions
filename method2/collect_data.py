# collect_data.py
from typing import List
from objects import Faculty, Paper, Corpus
from orcid_client import fetch_orcid_record, parse_orcid_works_with_doi
from openalex_client import find_openalex_author_by_orcid, fetch_openalex_work_by_doi


def build_faculty_from_orcid(name: str, orcid_id: str) -> Faculty:
    f = Faculty(name=name, orcid_id=orcid_id)

    # 1) ORCID – get works with DOIs
    record = fetch_orcid_record(orcid_id)
    if record:
        orcid_works = parse_orcid_works_with_doi(record)
        for w in orcid_works:
            f.papers.append(
                Paper(
                    doi=w.get("doi"),
                    title=w.get("title", ""),
                    year=w.get("year"),
                    source="orcid",
                )
            )

    # 2) OpenAlex – author topics + richer metadata per DOI
    author = find_openalex_author_by_orcid(orcid_id)
    if author:
        # author-level topics
        for t in author.get("topics") or []:
            disp = t.get("display_name")
            if disp:
                f.openalex_topics.append(disp)

        # per-DOI abstracts (optional)
        for p in f.papers:
            if not p.doi:
                continue
            meta = fetch_openalex_work_by_doi(p.doi)
            if not meta:
                continue
            # abstract_inverted_index -> plain text
            abstract_idx = meta.get("abstract_inverted_index") or {}
            if abstract_idx:
                from publication_keywords import reconstruct_abstract  # reuse
                p.abstract = reconstruct_abstract(abstract_idx)

    return f


def build_corpus(faculty_input: List[dict]) -> Corpus:
    """
    faculty_input: list of {"name": ..., "orcid_id": ...}
    """
    corpus = Corpus()
    for row in faculty_input:
        fac = build_faculty_from_orcid(row["name"], row["orcid_id"])
        corpus.faculty_list.append(fac)
    return corpus
