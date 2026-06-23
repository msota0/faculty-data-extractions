# collect_data.py
from typing import List

from objects import Faculty, Paper, Corpus
from orcid_client import fetch_orcid_record, parse_orcid_works_with_doi
from openalex_client import (
    fetch_openalex_work_by_doi,
    reconstruct_openalex_abstract,
    extract_openalex_topics,
    extract_openalex_keywords,
    normalize_doi,
)
from keyword_miner import (
    collect_native_topics_only,
    extract_mined_keywords_for_faculty,
    hybrid_score_topics,
)
from scopus_client import fetch_scopus_documents_by_orcid, fetch_scopus_abstract_by_doi

import json
import os
from embeddings import compute_paper_embeddings
from clustering import cluster_papers_for_faculty
from temporal import compute_temporal_topics
from crossref_client import fetch_crossref_by_doi
import textwrap

try:
    import ollama
except ImportError:
    ollama = None

# ---------- PHASE 1: ORCID HARVEST ----------

def build_faculty_from_orcid(name: str, orcid_id: str) -> Faculty:
    f = Faculty(name=name, orcid_id=orcid_id)

    record = fetch_orcid_record(orcid_id)
    if not record:
        return f

    orcid_works = parse_orcid_works_with_doi(record)
    seen_ids = set()

    for w in orcid_works:
        doi_raw = w.get("doi")
        doi = normalize_doi(doi_raw)
        if not doi:
            continue
        if doi in seen_ids:
            continue
        seen_ids.add(doi)

        paper = Paper(
            canonical_id=doi,
            doi=doi,
            title=w.get("title") or "",
            abstract=None,
            year=w.get("year"),
            source_ids={"orcid": w.get("orcid_work_id", "")},
            meta={},
        )
        f.papers.append(paper)

    return f


# ---------- PHASE 2: ENRICHMENT ----------

def enrich_with_openalex(f: Faculty) -> Faculty:
    for paper in f.papers:
        if not paper.doi:
            continue

        oa = fetch_openalex_work_by_doi(paper.doi)
        if not oa:
            continue

        paper.source_ids["openalex"] = oa.get("id", "")

        if not paper.title:
            paper.title = oa.get("title", "") or paper.title
        if not paper.year:
            paper.year = oa.get("publication_year")

        if not paper.abstract and oa.get("abstract_inverted_index"):
            paper.abstract = reconstruct_openalex_abstract(
                oa["abstract_inverted_index"]
            )

        paper.meta["openalex_topics"] = extract_openalex_topics(oa)
        paper.meta["openalex_keywords"] = extract_openalex_keywords(oa)

        # Optional: cited_by_count / concepts if you want them later
        # paper.meta["openalex_cited_by_count"] = oa.get("cited_by_count")
        # paper.meta["openalex_concepts"] = [
        #     c.get("display_name") for c in oa.get("concepts", [])
        # ]

    return f


def enrich_with_crossref(f: Faculty) -> Faculty:
    for p in f.papers:
        if not p.doi:
            continue

        cr = fetch_crossref_by_doi(p.doi)
        if not cr:
            continue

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
        crossref_meta["is_sage"] = "sage" in publisher  # simple SAGE flag

    return f


def enrich_with_scopus(f: Faculty) -> Faculty:
    """
    Use Scopus to:
      - add missing papers (by ORCID)
      - enrich existing papers with author keywords / subject areas
    """
    docs = fetch_scopus_documents_by_orcid(f.orcid_id, count=25)
    if not docs:
        return f

    existing_by_doi = {p.doi: p for p in f.papers if p.doi}

    for d in docs:
        doi = normalize_doi(d.get("doi"))
        if not doi:
            continue

        paper = existing_by_doi.get(doi)
        if not paper:
            # new paper discovered via Scopus
            paper = Paper(
                canonical_id=doi,
                doi=doi,
                title=d.get("title") or "",
                abstract=None,
                year=d.get("year"),
                source_ids={"scopus": d.get("eid", "")},
                meta={},
            )
            f.papers.append(paper)
            existing_by_doi[doi] = paper
        else:
            # already exists; just tag scopus ID
            paper.source_ids["scopus"] = d.get("eid", "")

        # Attach Scopus metadata
        sc_meta = paper.meta.setdefault("scopus", {})
        sc_meta["author_keywords"] = d.get("author_keywords", [])

        # Optionally fetch abstract & subject areas if you want
        # Be careful with API quota!
        abs_data = fetch_scopus_abstract_by_doi(doi)
        if abs_data:
            if not paper.abstract and abs_data.get("abstract"):
                paper.abstract = abs_data["abstract"]
            sc_meta["subject_areas"] = abs_data.get("subject_areas", [])

    return f



# ---------- PHASE 3 & 4: KEYWORD EXTRACTION + SCORING ----------

def build_faculty_profile(name: str, orcid_id: str) -> Faculty:
    """
    End-to-end pipeline for a single faculty member, with:
      - ORCID + OpenAlex + Crossref enrichment
      - Embeddings + clustering
      - Temporal topics
      - Hybrid keyword scoring
    """
    # 1) ORCID harvest
    fac = build_faculty_from_orcid(name, orcid_id)

    # 2) metadata enrichment
    fac = enrich_with_openalex(fac)
    fac = enrich_with_crossref(fac)
    fac = enrich_with_scopus(fac)
    # fac = enrich_with_lens(fac)  # if you ever add Lens later

    # 3) embeddings + clustering
    fac = compute_paper_embeddings(fac)      # fills p.embedding for each paper
    fac = cluster_papers_for_faculty(fac)    # sets fac.theme_clusters

    # 4) temporal topics (based on OpenAlex topics + years)
    fac.temporal_topics = compute_temporal_topics(fac)

    # 5) mined phrases from titles + abstracts
    fac.mined_keywords = extract_mined_keywords_for_faculty(fac)

    # 6) cleaned native topics (OpenAlex topics only, no noisy keywords)
    fac.native_keywords = collect_native_topics_only(fac)

    # 7) hybrid scoring: metadata + text evidence + recency
    ranked = hybrid_score_topics(fac)
    fac.final_keywords = [t for t, s in ranked[:30]]

    return fac


def build_corpus_for_faculty(fac: Faculty) -> Corpus:
    """
    Optional: build a Corpus object that can be used by other phrase-miner stages.
    """
    chunks: List[str] = []
    for p in fac.papers:
        if p.title:
            chunks.append(p.title)
        if p.abstract:
            chunks.append(p.abstract)
    text = "\n".join(chunks)
    return Corpus(faculty=fac, text=text)


def debug_print_papers(fac: Faculty):
    print("\n=== PAPER METADATA DEBUG ===")
    for p in fac.papers:
        print("\n--------------------------------------")
        print(f"Title: {p.title}")
        print(f"DOI: {p.doi}")
        print(f"Year: {p.year}")

        print("Sources:")
        for src, val in p.source_ids.items():
            print(f"  - {src}: {val}")

        if p.meta.get("openalex_topics"):
            print("OpenAlex Topics:")
            for t in p.meta["openalex_topics"]:
                print(f"   * {t}")

        if p.meta.get("openalex_keywords"):
            print("OpenAlex Keywords:")
            for k in p.meta["openalex_keywords"]:
                print(f"   * {k}")


def export_debug_json(fac: Faculty, out_dir="debug_reports"):
    os.makedirs(out_dir, exist_ok=True)

    export = {
        "faculty_name": fac.name,
        "orcid_id": fac.orcid_id,
        "num_papers": len(fac.papers),
        "papers": []
    }

    for p in fac.papers:
        entry = {
            "title": p.title,
            "doi": p.doi,
            "year": p.year,
            "sources": p.source_ids,
            "openalex_topics": p.meta.get("openalex_topics", []),
            "openalex_keywords": p.meta.get("openalex_keywords", []),
            "abstract_exists": bool(p.abstract),
        }
        export["papers"].append(entry)

    export["native_keywords"] = fac.native_keywords
    export["mined_keywords"] = fac.mined_keywords
    export["final_keywords"] = fac.final_keywords

    # Include temporal + clustering output as well
    export["temporal_topics"] = getattr(fac, "temporal_topics", {})
    export["theme_clusters"] = getattr(fac, "theme_clusters", [])

    filename = fac.name.replace(" ", "_").lower() + "_debug.json"
    path = os.path.join(out_dir, filename)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(export, f, indent=4)

    print(f"\nJSON debug report saved to: {path}")

def build_llm_summary(f: Faculty, model: str = "mistral") -> dict:
    """
    Use a local Ollama model to create a concise research profile summary
    for a Faculty object. If Ollama is not available, returns an empty dict.
    """
    if ollama is None:
        # ollama Python package not installed
        return {}

    name = f.name
    orcid = f.orcid_id

    final_keywords = getattr(f, "final_keywords", []) or []
    clusters = getattr(f, "theme_clusters", []) or []
    temporal = getattr(f, "temporal_topics", {}) or {}

    # Build compact text for clusters
    cluster_lines = []
    for c in clusters:
        cid = c.get("cluster_id")
        label = c.get("label", f"Cluster {cid}")
        phrases = ", ".join((c.get("top_phrases") or [])[:10])
        cluster_lines.append(f"- {label}: {phrases}")

    # Build compact text for temporal topics
    temporal_lines = []
    for bucket, info in temporal.items():
        top_k = ", ".join((info.get("top_keywords") or [])[:20])
        emerging = ", ".join((info.get("emerging") or [])[:10])
        declining = ", ".join((info.get("declining") or [])[:10])
        line = f"[{bucket}] top={top_k}"
        if emerging:
            line += f"; emerging={emerging}"
        if declining:
            line += f"; declining={declining}"
        temporal_lines.append(line)

    prompt = textwrap.dedent(f"""
    You are generating a concise, factual research profile for an academic.

    ONLY use the information provided below. Do NOT invent topics or domains
    that are not clearly suggested by the keywords and themes.

    Return your answer as valid JSON with the following keys:
    - "high_level_overview": 2-3 sentences summarizing their research focus.
    - "primary_domains": list of 3-6 short domain phrases.
    - "subthemes": list of 3-10 more specific recurring topics.
    - "temporal_evolution": 2-4 sentences describing how their focus has shifted over time.
    - "notable_trends": list of 3-6 bullet-style strings describing important shifts.

    INFORMATION:
    Name: {name}
    ORCID: {orcid}

    Final keywords:
    {", ".join(final_keywords)}

    Theme clusters (embedding-based):
    {chr(10).join(cluster_lines)}

    Temporal topics:
    {chr(10).join(temporal_lines)}
    """)

    try:
        resp = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        print(f"[LLM SUMMARY] Error calling Ollama for {name}: {e}")
        return {}

    content = resp.get("message", {}).get("content", "").strip()
    if not content:
        return {}

    # Try to parse JSON; if it fails, wrap as free text
    import json
    try:
        summary = json.loads(content)
    except json.JSONDecodeError:
        summary = {
            "high_level_overview": content,
            "primary_domains": [],
            "subthemes": [],
            "temporal_evolution": "",
            "notable_trends": [],
        }

    return summary


def export_faculty_profile(f: Faculty, out_dir="faculty_profiles"):
    os.makedirs(out_dir, exist_ok=True)

    # Build the core data structure as before
    data = {
        "name": f.name,
        "orcid_id": f.orcid_id,
        "final_keywords": getattr(f, "final_keywords", []),
        "native_keywords": getattr(f, "native_keywords", []),
        "mined_keywords": getattr(f, "mined_keywords", []),

        # temporal + clustering info
        "temporal_topics": getattr(f, "temporal_topics", {}),
        "theme_clusters": getattr(f, "theme_clusters", []),

        "papers": [
            {
                "title": p.title,
                "doi": p.doi,
                "year": p.year,
                "sources": p.source_ids,
                "openalex_topics": p.meta.get("openalex_topics", []),
                "s2_fields_of_study": p.meta.get("s2_fields_of_study", []),
            }
            for p in f.papers
        ],
    }

    # NEW: add LLM summary using Ollama (if available)
    try:
        llm_summary = build_llm_summary(f)
    except Exception as e:
        print(f"[LLM SUMMARY] Failed to build summary for {f.name}: {e}")
        llm_summary = {}

    if llm_summary:
        data["llm_summary"] = llm_summary

    filename = f"{f.orcid_id}_profile.json"
    path = os.path.join(out_dir, filename)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)

    print(f"Faculty profile saved to: {path}")



# ---------- Example CLI / script usage ----------

FACULTY_INPUTS = [
    ("Adam Clemons",  "0000-0002-9697-0057"),
    ("Shelby Watson", "0009-0008-4510-4985"),
    ("Savannah Kelly","0000-0003-3700-5756"),
    ("Brian Young",   "0000-0001-7292-7938"),
    ("Harley Rogers", "0009-0002-5688-9980"),
]

if __name__ == "__main__":
    all_profiles = []

    for name, orcid_id in FACULTY_INPUTS:
        print(f"\n=== Processing {name} ({orcid_id}) ===")
        fac_profile = build_faculty_profile(name, orcid_id)

        export_debug_json(fac_profile)
        export_faculty_profile(fac_profile)
        all_profiles.append(fac_profile)

        # --- PRINT FINAL KEYWORDS ---
        print("\nFinal keywords:")
        for kw in fac_profile.final_keywords:
            print(" -", kw)

        # --- PRINT CLUSTERING OUTPUT ---
        print("\nTheme clusters:")
        for cluster in getattr(fac_profile, "theme_clusters", []):
            cid = cluster.get("cluster_id")
            label = cluster.get("label", f"Cluster {cid}")
            paper_idxs = cluster.get("paper_indices", [])
            print(f"  Cluster {cid}: {label}")
            print(f"    Papers: {paper_idxs}")
            top_phrases = cluster.get("top_phrases", [])
            if top_phrases:
                print(f"    Top phrases: {', '.join(top_phrases)}")

        # --- PRINT TEMPORAL TOPICS ---
        print("\nTemporal topics:")
        for bucket, info in getattr(fac_profile, "temporal_topics", {}).items():
            print(f"  [{bucket}]")
            print(f"    top_keywords: {', '.join(info.get('top_keywords', []))}")
            emerging = info.get("emerging", [])
            declining = info.get("declining", [])
            if emerging:
                print(f"    emerging: {', '.join(emerging)}")
            if declining:
                print(f"    declining: {', '.join(declining)}")

    print("\nDone. Profiles written to faculty_profiles/*.json")
