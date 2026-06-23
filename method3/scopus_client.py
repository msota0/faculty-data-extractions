# scopus_client.py
import os
import requests

SCOPUS_API_KEY = "e8d174b4aeea712baf147715e4cc0a15"
SCOPUS_BASE = "https://api.elsevier.com/content"


def _scopus_get(path, params):
    if not SCOPUS_API_KEY:
        print("[SCOPUS] No API key set (SCOPUS_API_KEY).")
        return None

    headers = {
        "X-ELS-APIKey": SCOPUS_API_KEY,
        "Accept": "application/json",
    }
    try:
        resp = requests.get(
            SCOPUS_BASE + path, headers=headers, params=params, timeout=15
        )
    except requests.RequestException as e:
        print(f"[SCOPUS] Request error: {e}")
        return None

    if resp.status_code == 401:
        print("[SCOPUS] 401 Unauthorized – check your API key / account.")
        return None
    if resp.status_code == 403:
        print("[SCOPUS] 403 Forbidden – account might not have this access.")
        return None
    if not resp.ok:
        print(f"[SCOPUS] Error {resp.status_code}: {resp.text[:200]}")
        return None

    try:
        return resp.json()
    except ValueError:
        print("[SCOPUS] Failed to parse JSON.")
        return None


def fetch_scopus_documents_by_orcid(orcid_id: str, count: int = 25):
    """
    Use the Scopus Search API to retrieve documents for a given ORCID.
    Returns a list of dicts with at least: title, doi, year, eid, authkeywords.
    """
    # safety cap for your service level
    if count > 25:
        count = 25

    query = f"ORCID({orcid_id})"
    params = {
        "query": query,
        "view": "COMPLETE",
        "count": count,
    }

    data = _scopus_get("/search/scopus", params)
    if not data:
        return []

    entries = data.get("search-results", {}).get("entry", [])
    docs = []
    for e in entries:
        doi = e.get("prism:doi")
        title = e.get("dc:title")
        cover_date = e.get("prism:coverDate")
        year = None
        if cover_date and len(cover_date) >= 4 and cover_date[:4].isdigit():
            year = int(cover_date[:4])

        authkeywords = e.get("authkeywords")
        if isinstance(authkeywords, str):
            kws = [k.strip() for k in authkeywords.split("|") if k.strip()]
        elif isinstance(authkeywords, list):
            kws = authkeywords
        else:
            kws = []

        docs.append(
            {
                "eid": e.get("eid"),
                "title": title,
                "doi": doi,
                "year": year,
                "author_keywords": kws,
            }
        )
    return docs



def fetch_scopus_abstract_by_doi(doi: str):
    """
    Use the Abstract Retrieval API to get full abstract & extras.
    """
    if not doi:
        return None

    params = {
        "doi": doi,
        "view": "FULL",  # try to get as much as possible
    }
    data = _scopus_get("/abstract/doi/" + doi, {})
    # Some configs use params 'doi' vs path; adjust if needed
    if not data:
        return None

    try:
        core = data.get("abstracts-retrieval-response", {})
        abstract = core.get("coredata", {}).get("dc:description")
        subj_areas = core.get("subject-areas", {}).get("subject-area", [])
        subject_labels = [s.get("@abbrev") or s.get("$") for s in subj_areas]
        return {
            "abstract": abstract,
            "subject_areas": subject_labels,
            "raw": core,
        }
    except Exception as e:
        print(f"[SCOPUS] Error parsing abstract JSON for DOI {doi}: {e}")
        return None
