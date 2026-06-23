# models.py
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class Topic:
    name: str
    score: float
    level: Optional[int] = None


@dataclass
class FacultyProfile:
    orcid_id: str
    name: str
    current_employment: str

    # From ORCID
    orcid_keywords: List[str] = field(default_factory=list)

    # From OpenAlex (author)
    openalex_author_id: Optional[str] = None
    openalex_author_display_name: Optional[str] = None
    openalex_last_known_institution: Optional[str] = None
    openalex_works_count: Optional[int] = None
    openalex_cited_by_count: Optional[int] = None

    # Author-level topics (from author["topics"])
    openalex_topics_raw: List[Dict] = field(default_factory=list)
    primary_topics: List[str] = field(default_factory=list)
    secondary_topics: List[str] = field(default_factory=list)

    # From ORCID works + DOIs
    publication_works: List[Dict] = field(default_factory=list)  # {title, year, doi}

    # From OpenAlex work-level metadata for those publications
    publication_keywords_concepts: List[str] = field(default_factory=list)
    publication_keywords_text: List[str] = field(default_factory=list)

    # Combined keywords (if you want one flat list)
    combined_keywords: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert to a plain dict suitable for JSON serialization."""
        return {
            "orcid_id": self.orcid_id,
            "name": self.name,
            "current_employment": self.current_employment,
            "orcid_keywords": self.orcid_keywords,
            "openalex_author_id": self.openalex_author_id,
            "openalex_author_display_name": self.openalex_author_display_name,
            "openalex_last_known_institution": self.openalex_last_known_institution,
            "openalex_works_count": self.openalex_works_count,
            "openalex_cited_by_count": self.openalex_cited_by_count,
            "openalex_topics_raw": self.openalex_topics_raw,
            "primary_topics": self.primary_topics,
            "secondary_topics": self.secondary_topics,
            "publication_works": self.publication_works,
            "publication_keywords_concepts": self.publication_keywords_concepts,
            "publication_keywords_text": self.publication_keywords_text,
            "combined_keywords": self.combined_keywords,
        }
