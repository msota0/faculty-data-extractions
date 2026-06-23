# collect_data_v2.py
from objects import Faculty

from orcid_harvest import build_faculty_from_orcid            # METHOD 1
from discovery_name_affiliation import enrich_faculty_with_discovered_papers  # METHOD 2
from dedupe_merge import dedupe_and_merge_papers              # METHOD 3
from preprints_harvest import enrich_faculty_with_preprints   # METHOD 4
from text_mining import run_text_mining_pipeline              # METHOD 5
from profile_export import export_debug_json, export_faculty_profile  # METHOD 6
from evaluation import print_coverage_report                  # METHOD 7

from openalex_client import fetch_openalex_work_by_doi, reconstruct_openalex_abstract, extract_openalex_topics, extract_openalex_keywords
from crossref_client import fetch_crossref_by_doi

from openalex_client import (
    fetch_openalex_work_by_doi,
    reconstruct_openalex_abstract,
    extract_openalex_topics,
    extract_openalex_keywords,
)
from citation_summary import compute_citation_summary   # NEW import


def enrich_with_openalex_and_crossref(f: Faculty) -> Faculty:
    """
    Shared enrichment step: OpenAlex + Crossref.
    Only filling in missing title/year/abstract + topics + citation info.
    """
    for p in f.papers:
        # ---- OpenAlex ----
        if p.doi:
            oa = fetch_openalex_work_by_doi(p.doi)
        else:
            oa = None

        if oa:
            p.source_ids.setdefault("openalex", oa.get("id", ""))

            if not p.title:
                p.title = oa.get("title", "") or p.title
            if not p.year:
                p.year = oa.get("publication_year")

            if not p.abstract and oa.get("abstract_inverted_index"):
                p.abstract = reconstruct_openalex_abstract(oa["abstract_inverted_index"])

            # Topics / keywords
            p.meta["openalex_topics"] = extract_openalex_topics(oa)
            p.meta["openalex_keywords"] = extract_openalex_keywords(oa)

            # NEW: citation graph info from OpenAlex
            p.meta["openalex_referenced_works"] = oa.get("referenced_works", []) or []
            p.meta["openalex_cited_by_count"] = oa.get("cited_by_count", 0) or 0

        # ---- Crossref ----
        if p.doi:
            cr = fetch_crossref_by_doi(p.doi)
        else:
            cr = None

        if cr:
            if not p.abstract and cr.get("abstract"):
                abs_text = cr["abstract"]
                abs_text = abs_text.replace("<jats:p>", "").replace("</jats:p>", "")
                abs_text = abs_text.replace("<p>", "").replace("</p>", "")
                p.abstract = abs_text

            if not p.title and cr.get("title"):
                p.title = cr["title"]

            crossref_meta = p.meta.setdefault("crossref", {})
            crossref_meta["has_abstract"] = bool(cr.get("abstract"))

            publisher = (cr.get("publisher") or "").lower()
            crossref_meta["publisher"] = cr.get("publisher")
            crossref_meta["is_sage"] = "sage" in publisher

    return f



FACULTY_INPUTS = [
    ("Adam Clemons",  "0000-0002-9697-0057"),
    ("Shelby Watson", "0009-0008-4510-4985"),
    ("Savannah Kelly","0000-0003-3700-5756"),
    ("Brian Young",   "0000-0001-7292-7938"),
    ("Harley Rogers", "0009-0002-5688-9980"),
]




def build_faculty_profile_v2(name: str, orcid_id: str) -> Faculty:
    # METHOD 1: ORCID
    fac = build_faculty_from_orcid(name, orcid_id)

    # METHOD 2: Name + affiliation discovery (OpenAlex search)
    fac = enrich_faculty_with_discovered_papers(
        fac, affiliation_hint="University of Mississippi"
    )

    # METHOD 4: Preprints
    fac = enrich_faculty_with_preprints(fac)

    # METHOD 3: dedupe & merge all harvested papers
    fac = dedupe_and_merge_papers(fac)

    # Shared enrichment: OpenAlex + Crossref (titles, abstracts, topics, citation info)
    fac = enrich_with_openalex_and_crossref(fac)

    # NEW: METHOD 6 — Citation graph summary
    fac = compute_citation_summary(fac)

    # METHOD 5: text mining (embeddings, clustering, temporal, hybrid keywords)
    fac = run_text_mining_pipeline(fac)

    return fac


if __name__ == "__main__":
    all_profiles = []

    for name, orcid_id in FACULTY_INPUTS:
        print(f"\n=== Processing {name} ({orcid_id}) ===")
        fac_profile = build_faculty_profile_v2(name, orcid_id)

        # Coverage report
        print_coverage_report(fac_profile)

        # Exports
        export_debug_json(fac_profile)
        export_faculty_profile(fac_profile)
        all_profiles.append(fac_profile)

        print("\nFinal keywords:")
        for kw in getattr(fac_profile, "final_keywords", []):
            print(" -", kw)

    print("\nDone. Profiles written to faculty_profiles/*.json")
