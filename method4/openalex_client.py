# openalex_client.py
import requests
from typing import Any, Dict, List, Optional


OPENALEX_BASE = "https://api.openalex.org"


def normalize_doi(doi: Optional[str]) -> Optional[str]:
    if not doi:
        return None
    doi = doi.strip()
    doi = doi.replace("https://doi.org/", "").replace("http://doi.org/", "")
    return doi.lower()


def fetch_openalex_work_by_doi(doi: str) -> Optional[Dict[str, Any]]:
    """
    Fetch an OpenAlex work record by DOI.
    """
    norm = normalize_doi(doi)
    if not norm:
        return None

    url = f"{OPENALEX_BASE}/works/doi:{norm}"
    resp = requests.get(url, timeout=15)
    if resp.status_code == 404:
        return None
    if not resp.ok:
        print(f"[OpenAlex] Failed for DOI {doi}: {resp.status_code}")
        return None
    return resp.json()


def reconstruct_openalex_abstract(abstract_inverted_index: Dict[str, List[int]]) -> str:
    """
    Reconstruct an abstract from OpenAlex's abstract_inverted_index structure.
    """
    if not abstract_inverted_index:
        return ""

    # Find max position
    max_pos = 0
    for positions in abstract_inverted_index.values():
        if positions:
            max_pos = max(max_pos, max(positions))

    # Create array
    abstract_tokens = [""] * (max_pos + 1)
    for word, positions in abstract_inverted_index.items():
        for pos in positions:
            abstract_tokens[pos] = word

    return " ".join(t for t in abstract_tokens if t)


def extract_openalex_topics(work: Dict[str, Any]) -> List[str]:
    """
    Extract topic / concept names from a work.
    This can be adapted depending on how you prefer to use OpenAlex topics.
    """
    topics: List[str] = []

    # The new 'topics' field (if present)
    for t in work.get("topics", []):
        name = t.get("display_name")
        if name:
            topics.append(name)

    # Fallback to 'concepts'
    for c in work.get("concepts", []):
        name = c.get("display_name")
        if name:
            topics.append(name)

    return topics


def extract_openalex_keywords(work: Dict[str, Any]) -> List[str]:
    """
    Extract AI-generated keywords if present.
    OpenAlex doesn't have a single consistent field for this yet,
    so this is a placeholder to adapt as needed.
    """
    keywords: List[str] = []

    # Some works have 'keywords' or 'host_venue' etc. – adjust to your data.
    for kw in work.get("keywords", []):
        if isinstance(kw, str):
            keywords.append(kw)
        elif isinstance(kw, dict):
            label = kw.get("keyword") or kw.get("display_name")
            if label:
                keywords.append(label)

    return keywords
