from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Paper:
    canonical_id: str
    doi: Optional[str]
    title: str
    abstract: Optional[str]
    year: Optional[int]
    source_ids: Dict[str, str] = field(default_factory=dict)
    meta: Dict[str, object] = field(default_factory=dict)


@dataclass
class Faculty:
    name: str
    orcid_id: str
    papers: List[Paper] = field(default_factory=list)
    native_keywords: List[str] = field(default_factory=list)
    mined_keywords: List[str] = field(default_factory=list)
    final_keywords: List[str] = field(default_factory=list)

    # NEW: temporal topics + (optional) theme clusters
    temporal_topics: Dict[str, Dict[str, List[str]]] = field(default_factory=dict)
    theme_clusters: List[Dict[str, object]] = field(default_factory=list)



@dataclass
class Corpus:
    faculty_list: List[Faculty] = field(default_factory=list)

    phrase_counts: Dict[str, int] = field(default_factory=dict)
    token_counts: Dict[str, int] = field(default_factory=dict)
