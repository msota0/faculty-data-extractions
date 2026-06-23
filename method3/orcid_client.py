# orcid_client.py
import requests
from typing import Any, Dict, List, Optional


ORCID_API_BASE = "https://pub.orcid.org/v3.0"


def fetch_orcid_record(orcid_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch a public ORCID record as JSON.
    """
    headers = {"Accept": "application/json"}
    url = f"{ORCID_API_BASE}/{orcid_id}/record"
    resp = requests.get(url, headers=headers, timeout=15)
    if not resp.ok:
        print(f"[ORCID] Failed for {orcid_id}: {resp.status_code}")
        return None
    return resp.json()


def parse_orcid_works_with_doi(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract works with DOIs from an ORCID record.

    Returns a list of dicts with keys like: doi, title, year, orcid_work_id.
    """
    works_out: List[Dict[str, Any]] = []
    if not record:
        return works_out

    activities = record.get("activities-summary", {})
    works = activities.get("works", {}).get("group", [])

    for group in works:
        # Each group might have multiple "work-summary" entries
        summaries = group.get("work-summary", [])
        for ws in summaries:
            work_id = ws.get("put-code")
            title_obj = ws.get("title", {})
            title = title_obj.get("title", {}).get("value", "") if title_obj else ""
            year = ws.get("publication-date", {}).get("year", {}).get("value")
            external_ids = ws.get("external-ids", {}).get("external-id", [])

            doi_val = None
            for eid in external_ids:
                if eid.get("external-id-type", "").lower() == "doi":
                    doi_val = eid.get("external-id-value")
                    break

            if not doi_val:
                continue

            works_out.append(
                {
                    "doi": doi_val,
                    "title": title,
                    "year": int(year) if year is not None else None,
                    "orcid_work_id": str(work_id) if work_id is not None else "",
                }
            )

    return works_out
