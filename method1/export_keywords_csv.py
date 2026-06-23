# export_keywords_csv.py
import json
import csv

INPUT_JSON = "faculty_enriched.json"
OUTPUT_CSV = "faculty_keywords.csv"


def main():
    # 1. Load JSON
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 2. Prepare CSV
    fieldnames = [
        "name",
        "orcid_id",
        "publication_keywords_concepts",
        "publication_keywords_text",
        "combined_keywords",
    ]

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for item in data:
            name = item.get("name", "")
            orcid_id = item.get("orcid_id", "")

            pub_concepts = item.get("publication_keywords_concepts", []) or []
            pub_text = item.get("publication_keywords_text", []) or []
            combined = item.get("combined_keywords", []) or []

            row = {
                "name": name,
                "orcid_id": orcid_id,
                # join lists with | so you can split later if needed
                "publication_keywords_concepts": " | ".join(pub_concepts),
                "publication_keywords_text": " | ".join(pub_text),
                "combined_keywords": " | ".join(combined),
            }
            writer.writerow(row)

    print(f"Wrote {len(data)} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
