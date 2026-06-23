# semanticscholar_client.py
import os
import requests
from typing import Any, Dict, Optional

S2_BASE = "https://api.semanticscholar.org/graph/v1"
S2_FIELDS = "title,abstract,year,fieldsOfStudy,citationCount"


def fetch_semanticscholar_by_doi(doi: str) -> Optional[Dict[str, Any]]:
    """
    Fetch a Semantic Scholar paper record by DOI.

    If you have an API key, set S2_API_KEY env var and it will be used.
    """
    headers = {}
    api_key = "XYhJnqZFyzezdkZIkjrp9JGAP25bfIf3bUGtGHdj"
    if api_key:
        headers["x-api-key"] = api_key

    url = f"{S2_BASE}/paper/DOI:{doi}"
    params = {"fields": S2_FIELDS}
    resp = requests.get(url, params=params, headers=headers, timeout=15)

    if resp.status_code == 404:
        return None
    if not resp.ok:
        print(f"[S2] Failed for DOI {doi}: {resp.status_code}")
        return None
    return resp.json()
