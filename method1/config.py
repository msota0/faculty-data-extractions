# config.py
import os

# ORCID public API (JSON)
ORCID_BASE_URL = "https://pub.orcid.org/v3.0"

# # Optional: ORCID token for higher rate limits (store in env var)
ORCID_TOKEN = ""  

# OpenAlex
OPENALEX_BASE_URL = "https://api.openalex.org"

# # Optional: your email for OpenAlex polite usage
OPENALEX_MAILTO = ''

# IO paths
INPUT_CSV = "faculty.csv"
OUTPUT_JSON = "faculty_enriched.json"

# Networking
REQUEST_TIMEOUT = 20  # seconds
MAX_OPENALEX_WORKS = 300  # safety cap so you don't pull thousands per author
OPENALEX_PER_PAGE = 200   # per-page limit
