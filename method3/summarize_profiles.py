# summarize_profiles.py
import json
import glob
from summarizer import summarize_faculty_profile

IN_PATTERN = "faculty_profiles/*.json"

for path in glob.glob(IN_PATTERN):
    with open(path, encoding="utf-8") as f:
        profile = json.load(f)

    print(f"Summarizing {profile.get('name')}...")
    summary = summarize_faculty_profile(profile, model="mistral")

    profile["llm_summary"] = summary

    out_path = path  # overwrite, or choose a new folder
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
