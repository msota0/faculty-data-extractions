# main.py
import csv
import json
import logging
from typing import List

from config import INPUT_CSV, OUTPUT_JSON
from models import FacultyProfile, Topic
from orcid_client import (
    fetch_orcid_record,
    parse_orcid_keywords,
    parse_orcid_works_with_doi,
)
from openalex_client import (
    find_openalex_author_by_orcid,
    fetch_openalex_work_by_doi,
)
from keyword_extraction import (
    split_primary_secondary_topics,
    merge_keywords,
)
from publication_keywords import derive_publication_keywords

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def load_faculty_rows(path: str) -> List[dict]:
    """Read faculty.csv and return a list of rows with orcid_id, name, current_employment."""
    rows: List[dict] = []

    # NOTE: utf-8-sig strips the BOM (\ufeff) that was causing your earlier issue
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            orcid_id = (row.get("orcid_id") or "").strip()
            name = (row.get("name") or "").strip()
            current_employment = (row.get("current_employment") or "").strip()

            if not orcid_id or not name:
                logger.warning("Skipping row with missing ORCID or name: %s", row)
                continue

            rows.append(
                {
                    "orcid_id": orcid_id,
                    "name": name,
                    "current_employment": current_employment,
                }
            )

    return rows


def process_faculty_row(orcid_id: str, name: str, current_employment: str) -> FacultyProfile:
    profile = FacultyProfile(
        orcid_id=orcid_id.strip(),
        name=name.strip(),
        current_employment=current_employment.strip(),
    )

    logger.info("Processing ORCID %s (%s)", profile.orcid_id, profile.name)

    # 1. ORCID record
    record = fetch_orcid_record(profile.orcid_id)
    orcid_works = []
    if record:
        # ORCID profile keywords
        profile.orcid_keywords = parse_orcid_keywords(record)
        logger.info(
            "ORCID %s: extracted %d profile keywords",
            profile.orcid_id,
            len(profile.orcid_keywords),
        )

        # ORCID works + DOIs
        orcid_works = parse_orcid_works_with_doi(record)
        profile.publication_works = orcid_works
        logger.info(
            "ORCID %s: extracted %d works with DOIs",
            profile.orcid_id,
            len(orcid_works),
        )
    else:
        logger.warning("ORCID %s: record not found or failed", profile.orcid_id)

    # 2. OpenAlex author topics (profile-level)
    author = find_openalex_author_by_orcid(profile.orcid_id)
    topics: List[Topic] = []
    if author:
        profile.openalex_author_id = author.get("id")
        profile.openalex_author_display_name = author.get("display_name")

        # last_known_institutions may be empty; affiliations has the history
        last_known = author.get("last_known_institutions") or []
        if last_known:
            profile.openalex_last_known_institution = last_known[0].get("display_name")

        profile.openalex_works_count = author.get("works_count")
        profile.openalex_cited_by_count = author.get("cited_by_count")

        logger.info(
            "OpenAlex author: %s works, %s citations",
            profile.openalex_works_count,
            profile.openalex_cited_by_count,
        )

        # Author-level "topics" from author profile
        author_topics = author.get("topics") or []
        for t in author_topics:
            name_t = t.get("display_name")
            if not name_t:
                continue
            score = float(t.get("score", 0.0) or 0.0)
            topics.append(Topic(name=name_t, score=score, level=None))

        profile.openalex_topics_raw = [
            {"name": tp.name, "score": tp.score, "level": tp.level}
            for tp in topics
        ]

        primary, secondary = split_primary_secondary_topics(topics)
        profile.primary_topics = primary
        profile.secondary_topics = secondary

    else:
        logger.warning("OpenAlex: no author found for ORCID %s", profile.orcid_id)

    # 3. Publication-level keywords via DOIs → OpenAlex works
    openalex_pub_works = []
    for w in orcid_works:
        doi = w.get("doi")
        work_meta = fetch_openalex_work_by_doi(doi)
        if work_meta:
            openalex_pub_works.append(work_meta)

    if openalex_pub_works:
        concept_keywords, text_keywords = derive_publication_keywords(
            orcid_works,
            openalex_pub_works,
        )
        profile.publication_keywords_concepts = concept_keywords
        profile.publication_keywords_text = text_keywords
        logger.info(
            "OpenAlex: derived %d concept keywords, %d text keywords for publications",
            len(concept_keywords),
            len(text_keywords),
        )

    # 4. Combined keywords (profile topics + ORCID profile keywords)
    profile.combined_keywords = merge_keywords(
        profile.orcid_keywords,
        profile.primary_topics,
        profile.secondary_topics,
    )
    # If you also want to blend in publication keywords, you can extend merge_keywords later.

    return profile


def main():
    logger.info("Loading faculty from %s", INPUT_CSV)
    rows = load_faculty_rows(INPUT_CSV)
    logger.info("Loaded %d faculty rows", len(rows))

    profiles: List[FacultyProfile] = []

    for row in rows:
        try:
            profile = process_faculty_row(
                row["orcid_id"],
                row["name"],
                row["current_employment"],
            )
            profiles.append(profile)
        except Exception as e:
            logger.exception(
                "Failed to process ORCID %s (%s): %s",
                row.get("orcid_id"),
                row.get("name"),
                e,
            )

    logger.info("Processed %d profiles, writing to %s", len(profiles), OUTPUT_JSON)

    out_data = [p.to_dict() for p in profiles]
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out_data, f, ensure_ascii=False, indent=2)

    logger.info("Done.")


if __name__ == "__main__":
    main()
