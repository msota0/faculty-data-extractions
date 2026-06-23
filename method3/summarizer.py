# summarizer.py
import json
import textwrap
import ollama

def summarize_faculty_profile(profile: dict, model: str = "mistral") -> dict:
    """
    profile = the dict you already export in faculty_profiles/*.json
    Returns a dict with fields:
      high_level_overview, primary_domains, subthemes,
      temporal_evolution, notable_trends
    """
    name = profile.get("name", "")
    orcid = profile.get("orcid_id", "")

    final_keywords = profile.get("final_keywords", [])
    clusters = profile.get("theme_clusters", [])
    temporal = profile.get("temporal_topics", {})

    # Build a compact, but structured prompt
    cluster_lines = []
    for c in clusters:
        cid = c.get("cluster_id")
        label = c.get("label", f"Cluster {cid}")
        phrases = ", ".join(c.get("top_phrases", [])[:10])
        cluster_lines.append(f"- {label}: {phrases}")

    temporal_lines = []
    for bucket, info in temporal.items():
        top_k = ", ".join(info.get("top_keywords", [])[:20])
        emerging = ", ".join(info.get("emerging", [])[:10])
        declining = ", ".join(info.get("declining", [])[:10])
        line = f"[{bucket}] top={top_k}"
        if emerging:
            line += f"; emerging={emerging}"
        if declining:
            line += f"; declining={declining}"
        temporal_lines.append(line)

    prompt = textwrap.dedent(f"""
    You are generating a concise, factual research profile for an academic.

    ONLY use the information provided below. Do NOT invent topics, methods, or domains
    that are not clearly suggested by the keywords and themes.

    Return your answer as valid JSON with the following keys:
      - "high_level_overview": 2-3 sentences summarizing their research focus.
      - "primary_domains": list of 3-6 short domain phrases (e.g. "information literacy", "engineering education").
      - "subthemes": list of 3-10 more specific recurring topics or problem areas.
      - "temporal_evolution": 2-4 sentences describing how their focus has shifted over time (pre_2015 vs 2015_2019 vs 2020_plus).
      - "notable_trends": list of 3-6 bullet-style strings describing important shifts (e.g. "recent move toward X", "decline in Y").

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

    resp = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )

    content = resp["message"]["content"]

    # Try to parse JSON; if it fails, wrap it
    try:
        summary = json.loads(content)
    except json.JSONDecodeError:
        # fallback: shove as free text
        summary = {
            "high_level_overview": content.strip(),
            "primary_domains": [],
            "subthemes": [],
            "temporal_evolution": "",
            "notable_trends": [],
        }

    return summary
