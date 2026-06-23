# crossref_client.py
import html
import re
from typing import Any, Dict, Optional
from urllib.parse import quote

import requests


CROSSREF_BASE = "https://api.crossref.org/works"


def clean_crossref_abstract(raw: str) -> str:
    """
    Crossref often returns JATS/XML-ish abstracts, like:
    <jats:p>Some text...</jats:p>

    This strips tags and normalizes whitespace.
    """
    if not raw:
        return ""

    # Unescape HTML entities: &lt;, &amp;, etc.
    text = html.unescape(raw)

    # Remove all XML/HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Collapse whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def fetch_crossref_by_doi(doi: str) -> Optional[Dict[str, Any]]:
    """
    Fetch a Crossref work by DOI.

    Returns a small dict:
    {
        "title": str | "",
        "abstract": str | "",
        "raw": {... full Crossref message ...}
    }
    or None if not found / error.
    """
    if not doi:
        return None

    doi = doi.strip()
    url = f"{CROSSREF_BASE}/{quote(doi)}"

    try:
        resp = requests.get(url, timeout=15)
    except Exception as e:
        print(f"[Crossref] Error for DOI {doi}: {e}")
        return None

    if not resp.ok:
        print(f"[Crossref] Failed for DOI {doi}: {resp.status_code}")
        return None

    msg = resp.json().get("message", {})

    # Title is usually a list
    title = ""
    titles = msg.get("title") or []
    if isinstance(titles, list) and titles:
        title = titles[0]

    abstract = clean_crossref_abstract(msg.get("abstract") or "")

    return {
        "title": title,
        "abstract": abstract,
        "raw": msg,
    }
