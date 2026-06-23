# profile_export.py
import os
import json
import textwrap
from typing import Dict, Any

from objects import Faculty

try:
    import ollama
except ImportError:
    ollama = None  # type: ignore


# ----------------- DEBUG EXPORT -----------------


def export_debug_json(fac: Faculty, out_dir: str = "debug_reports") -> None:
    os.makedirs(out_dir, exist_ok=True)

    export = {
        "faculty_name": fac.name,
        "orcid_id": fac.orcid_id,
        "num_papers": len(fac.papers),
        "papers": [],
        "native_keywords": getattr(fac, "native_keywords", []),
        "mined_keywords": getattr(fac, "mined_keywords", []),
        "final_keywords": getattr(fac, "final_keywords", []),
        "temporal_topics": getattr(fac, "temporal_topics", {}),
        "theme_clusters": getattr(fac, "theme_clusters", []),
    }

    for p in fac.papers:
        export["papers"].append(
            {
                "title": p.title,
                "doi": p.doi,
                "year": p.year,
                "sources": p.source_ids,
                "openalex_topics": p.meta.get("openalex_topics", []),
                "openalex_keywords": p.meta.get("openalex_keywords", []),
                "abstract_exists": bool(p.abstract),
            }
        )

    filename = fac.name.replace(" ", "_").lower() + "_debug.json"
    path = os.path.join(out_dir, filename)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(export, f, indent=4)

    print(f"[DEBUG] JSON debug report saved to: {path}")


# ----------------- LLM SUMMARY -----------------


def build_llm_summary(f: Faculty, model: str = "mistral") -> Dict[str, Any]:
    """
    Use a local Ollama model to create a concise research profile summary.
    If Ollama is unavailable, or if we have no real data for this faculty,
    return a minimal, non-hallucinatory summary.
    """
    if ollama is None:
        return {}

    # Grab all the signals we have
    final_keywords = getattr(f, "final_keywords", []) or []
    clusters = getattr(f, "theme_clusters", []) or []
    temporal = getattr(f, "temporal_topics", {}) or {}
    papers = getattr(f, "papers", []) or []

    # ---------- NO-DATA GUARD (Harley case) ----------
    # If we have no papers AND no mined structure, don't ask the LLM to guess.
    if not papers and not final_keywords and not clusters and not temporal:
        return {
            "high_level_overview": (
                "No publications were found for this researcher in the current "
                "pipeline (ORCID, OpenAlex, Crossref, or preprint sources). "
                "A research profile cannot be inferred from available data."
            ),
            "primary_domains": [],
            "subthemes": [],
            "temporal_evolution": (
                "Not enough publication data is available to describe temporal "
                "evolution of research topics."
            ),
            "notable_trends": [],
        }
    # -------------------------------------------------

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

    prompt = textwrap.dedent(
        f"""
        You are generating a concise, factual research profile for an academic.

        ONLY use the information provided below. Do NOT invent topics or domains
        that are not clearly suggested by the keywords and themes. If the
        information is sparse, keep the profile conservative.

        Return your answer as valid JSON with the following keys:
        - "high_level_overview": 2-3 sentences summarizing their research focus.
        - "primary_domains": list of 3-6 short domain phrases.
        - "subthemes": list of 3-10 more specific recurring topics.
        - "temporal_evolution": 2-4 sentences describing how their focus has shifted over time.
        - "notable_trends": list of 3-6 bullet-style strings describing important shifts.

        INFORMATION:
        Name: {f.name}
        ORCID: {f.orcid_id}

        Final keywords:
        {", ".join(final_keywords)}

        Theme clusters (embedding-based):
        {chr(10).join(cluster_lines)}

        Temporal topics:
        {chr(10).join(temporal_lines)}
        """
    )

    try:
        resp = ollama.chat(model=model, messages=[{"role": "user", "content": prompt}])
    except Exception as e:
        print(f"[LLM SUMMARY] Ollama error for {f.name}: {e}")
        return {}

    content = resp.get("message", {}).get("content", "").strip()
    if not content:
        return {}

    try:
        parsed = json.loads(content)
        return parsed
    except json.JSONDecodeError:
        # Fallback: keep text as overview
        return {
            "high_level_overview": content,
            "primary_domains": [],
            "subthemes": [],
            "temporal_evolution": "",
            "notable_trends": [],
        }

# ----------------- FACULTY PROFILE EXPORT -----------------


def export_faculty_profile(f: Faculty, out_dir: str = "faculty_profiles") -> None:
    os.makedirs(out_dir, exist_ok=True)

    data = {
        "name": f.name,
        "orcid_id": f.orcid_id,
        "final_keywords": getattr(f, "final_keywords", []),
        "native_keywords": getattr(f, "native_keywords", []),
        "mined_keywords": getattr(f, "mined_keywords", []),

        "temporal_topics": getattr(f, "temporal_topics", {}),
        "theme_clusters": getattr(f, "theme_clusters", []),

        "citation_graph": getattr(f, "citation_graph", {}),  # NEW

        "papers": [
            {
                "title": p.title,
                "doi": p.doi,
                "year": p.year,
                "sources": p.source_ids,
                "openalex_topics": p.meta.get("openalex_topics", []),
                "openalex_keywords": p.meta.get("openalex_keywords", []),
                "openalex_cited_by_count": p.meta.get("openalex_cited_by_count", 0),
            }
            for p in f.papers
        ],
    }


    # Attach LLM summary if possible
    try:
        summary = build_llm_summary(f)
    except Exception as e:
        print(f"[LLM SUMMARY] Failed for {f.name}: {e}")
        summary = {}

    if summary:
        data["llm_summary"] = summary

    filename = f"{f.orcid_id}_profile.json"
    path = os.path.join(out_dir, filename)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)

    print(f"[EXPORT] Faculty profile saved to: {path}")
