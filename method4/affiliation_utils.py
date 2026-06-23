# affiliation_utils.py
from __future__ import annotations

import re
from typing import Iterable, List


UM_CANONICAL_NAME = "University of Mississippi"
UM_ZIP_CODE = "38677"


def _normalize(text: str) -> str:
    """
    Lowercase, strip and collapse whitespace.
    """
    if not text:
        return ""
    # Lowercase
    text = text.lower()
    # Replace common punctuation with spaces
    text = re.sub(r"[,;/]+", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_um_affiliation(raw_affiliation: str) -> bool:
    """
    True if an affiliation string clearly refers to
    the University of Mississippi.

    Rules:
    - Accept if 'university of mississippi' appears (formal name)
    - Accept if the ZIP code 38677 appears anywhere
    - Do NOT treat 'ole miss' alone as a match.
    """
    if not raw_affiliation:
        return False

    norm = _normalize(raw_affiliation)

    # 1) Formal name is always valid
    if "university of mississippi" in norm:
        return True

    # 2) ZIP code is a strong signal
    if UM_ZIP_CODE in raw_affiliation:
        return True

    # 3) Explicitly *not* using 'ole miss' as a standalone filter.
    #    If you ever want this, make it a separate flag and keep it off by default.
    # if "ole miss" in norm:
    #     return True

    return False


def filter_um_affiliations(affiliations: Iterable[str]) -> List[str]:
    """
    Return only those affiliation strings that match UM.
    """
    return [a for a in affiliations if is_um_affiliation(a)]


def has_um_affiliation(affiliations: Iterable[str]) -> bool:
    """
    True if ANY of the given affiliation strings belongs
    to University of Mississippi.
    """
    return any(is_um_affiliation(a) for a in affiliations if a)
