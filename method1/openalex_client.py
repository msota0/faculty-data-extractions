# openalex_client.py
import logging
from typing import Dict, List, Optional
import requests

from config import (
    OPENALEX_BASE_URL,
    REQUEST_TIMEOUT,
    OPENALEX_PER_PAGE,
    MAX_OPENALEX_WORKS,
)

logger = logging.getLogger(__name__)


def _openalex_params(extra: Dict = None) -> Dict:
    params: Dict[str, str] = {}
    if extra:
        params.update(extra)
    return params


def find_openalex_author_by_orcid(orcid_id: str) -> Optional[Dict]:
    url = f"{OPENALEX_BASE_URL}/authors"
    params = _openalex_params(
        {
            "filter": f"orcid:{orcid_id}",
            "per-page": 1,
        }
    )
    try:
        resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            logger.warning(
                "OpenAlex author lookup for %s: HTTP %s", orcid_id, resp.status_code
            )
            return None
        data = resp.json()
        results = data.get("results", [])
        if not results:
            return None
        return results[0]
    except requests.RequestException as e:
        logger.error("OpenAlex author lookup for %s failed: %s", orcid_id, e)
        return None


def fetch_openalex_works_for_orcid(orcid_id: str) -> List[Dict]:
    """
    (You may no longer need this for topics, but we leave it for flexibility.)
    """
    works: List[Dict] = []
    cursor = "*"
    url = f"{OPENALEX_BASE_URL}/works"

    while True:
        if len(works) >= MAX_OPENALEX_WORKS:
            logger.info(
                "Reached MAX_OPENALEX_WORKS (%d) for %s", MAX_OPENALEX_WORKS, orcid_id
            )
            break

        params = _openalex_params(
            {
                "filter": f"author.orcid:{orcid_id}",
                "per-page": OPENALEX_PER_PAGE,
                "cursor": cursor,
            }
        )

        try:
            resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if resp.status_code != 200:
                logger.warning(
                    "OpenAlex works lookup for %s: HTTP %s",
                    orcid_id,
                    resp.status_code,
                )
                break
            data = resp.json()
        except requests.RequestException as e:
            logger.error("OpenAlex works lookup for %s failed: %s", orcid_id, e)
            break

        batch = data.get("results", [])
        if not batch:
            break

        works.extend(batch)

        meta = data.get("meta", {})
        next_cursor = meta.get("next_cursor")
        if not next_cursor:
            break

        cursor = next_cursor

    return works


def fetch_openalex_work_by_doi(doi: str) -> Optional[Dict]:
    """
    Fetch a single OpenAlex work using a DOI.
    DOI may be like '10.1234/abcd.5678' or already 'https://doi.org/...'.
    """
    if not doi:
        return None

    doi_clean = doi.strip()
    if doi_clean.lower().startswith("https://doi.org/"):
        doi_clean = doi_clean[len("https://doi.org/") :]

    # OpenAlex expects: /works/https://doi.org/{doi}
    url = f"{OPENALEX_BASE_URL}/works/https://doi.org/{doi_clean}"

    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            logger.warning(
                "OpenAlex work lookup for DOI %s: HTTP %s",
                doi_clean,
                resp.status_code,
            )
            return None
        return resp.json()
    except requests.RequestException as e:
        logger.error("OpenAlex work lookup for DOI %s failed: %s", doi_clean, e)
        return None
