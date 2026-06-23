# orcid_client.py
import logging
from typing import Dict, List, Optional
import requests

from config import ORCID_BASE_URL, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)


def _orcid_headers() -> Dict[str, str]:
    return {
        "Accept": "application/json"
    }


def fetch_orcid_record(orcid_id: str) -> Optional[Dict]:
    url = f"{ORCID_BASE_URL}/{orcid_id}/record"
    try:
        resp = requests.get(url, headers=_orcid_headers(), timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            logger.warning("ORCID %s: HTTP %s", orcid_id, resp.status_code)
            return None
        return resp.json()
    except requests.RequestException as e:
        logger.error("ORCID %s: request failed: %s", orcid_id, e)
        return None


def parse_orcid_keywords(record: Dict) -> List[str]:
    keywords = []
    try:
        kw_section = (
            record.get("person", {})
            .get("keywords", {})
            .get("keyword", [])
        )
        for kw in kw_section:
            content = kw.get("content")
            if isinstance(content, str):
                cleaned = content.strip()
                if cleaned:
                    keywords.append(cleaned)
    except Exception as e:
        logger.error("Error parsing ORCID keywords: %s", e)

    seen = set()
    unique_keywords = []
    for kw in keywords:
        key = kw.lower()
        if key not in seen:
            seen.add(key)
            unique_keywords.append(kw)

    return unique_keywords


def parse_orcid_works_with_doi(record: Dict) -> List[Dict]:
    """
    Extract a lightweight list of works from the ORCID record:
      [{ "title": ..., "year": 2023, "doi": "10.xxxx/..." }, ...]
    Only returns works that have a DOI.
    """
    works: List[Dict] = []
    try:
        groups = (
            record.get("activities-summary", {})
            .get("works", {})
            .get("group", [])
        )
        for group in groups:
            summaries = group.get("work-summary", [])
            if not summaries:
                continue

            summary = summaries[0]

            title = (
                summary.get("title", {})
                .get("title", {})
                .get("value")
            )
            if not title:
                continue

            year = None
            pub_date = summary.get("publication-date") or {}
            year_obj = pub_date.get("year") or {}
            if isinstance(year_obj.get("value"), str):
                year = year_obj["value"]

            doi_value = None
            ext_ids = (
                summary.get("external-ids", {})
                .get("external-id", [])
            )
            for ext in ext_ids:
                if (ext.get("external-id-type") or "").lower() == "doi":
                    value = ext.get("external-id-value")
                    if isinstance(value, str) and value.strip():
                        doi_value = value.strip()
                        break

            if not doi_value:
                continue

            works.append(
                {
                    "title": title.strip(),
                    "year": year,
                    "doi": doi_value,
                }
            )
    except Exception as e:
        logger.error("Error parsing ORCID works: %s", e)

    return works
