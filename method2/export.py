# export.py
import json, os
from objects import Faculty
from typing import List, Dict

def export_faculty_profile(f: Faculty, out_dir="faculty_profiles"):
    os.makedirs(out_dir, exist_ok=True)
    data = {
        "name": f.name,
        "orcid_id": f.orcid_id,
        "num_papers": len(f.papers),
        "final_keywords": f.final_keywords,
        "native_keywords": f.native_keywords,
        "mined_keywords": f.mined_keywords,
        "theme_clusters": f.theme_clusters,
        "temporal_topics": f.temporal_topics,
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

    path = os.path.join(out_dir, f"{f.orcid_id}_profile.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    print("Saved profile:", path)
