import html
import logging
import re
import time
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

EUROPE_PMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


def clean_xml_tags(text: str | None) -> str:
    """Strip XML/HTML tags and decode entities commonly found in Europe PMC text."""
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = html.unescape(cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_europe_pmc_result(item: dict[str, Any]) -> dict[str, Any]:
    """Parse a single Europe PMC core result item into standard paper record format."""
    pmid = item.get("pmid")
    pmcid = item.get("pmcid")
    if pmcid and not str(pmcid).upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"
    doi = item.get("doi")
    title = clean_xml_tags(item.get("title") or "")
    abstract = clean_xml_tags(item.get("abstractText") or "")

    # Authors
    authors: list[str] = []
    author_string = item.get("authorString")
    if author_string:
        authors = [a.strip() for a in author_string.split(",") if a.strip()]
    elif "authorList" in item and isinstance(item["authorList"], dict):
        for a in item["authorList"].get("author", []):
            fn = a.get("fullName") or f"{a.get('firstName', '')} {a.get('lastName', '')}".strip()
            if fn:
                authors.append(fn)

    # Year & Date
    year = None
    pub_year = item.get("pubYear")
    if pub_year and str(pub_year).isdigit():
        year = int(pub_year)
    pub_date = item.get("firstPublicationDate") or (str(year) if year else None)

    # Journal
    journal = item.get("journalTitle")
    if not journal and "journalInfo" in item and isinstance(item["journalInfo"], dict):
        journal = item["journalInfo"].get("journal", {}).get("title")

    # MeSH terms
    mesh: list[str] = []
    if "meshHeadingList" in item and isinstance(item["meshHeadingList"], dict):
        headings = item["meshHeadingList"].get("meshHeading", [])
        if isinstance(headings, list):
            for m in headings:
                if isinstance(m, dict):
                    desc = m.get("descriptorName")
                    if desc:
                        mesh.append(desc)

    # Keywords
    keywords: list[str] = []
    if "keywordList" in item and isinstance(item["keywordList"], dict):
        klist = item["keywordList"].get("keyword", [])
        if isinstance(klist, list):
            for k in klist:
                if isinstance(k, str) and k.strip():
                    keywords.append(k.strip())

    # Citation count & full text
    citation_count = int(item.get("citedByCount") or 0)
    is_oa = item.get("isOpenAccess") == "Y"
    has_full_text = is_oa

    # Publication type
    pub_type = item.get("pubType")
    if isinstance(pub_type, list) and pub_type:
        pub_type_str = str(pub_type[0])
    elif isinstance(pub_type, str):
        pub_type_str = pub_type
    else:
        pub_type_str = "Journal Article"

    # URL
    epmc_id = item.get("id")
    epmc_src = item.get("source") or "MED"
    if pmid:
        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    elif doi:
        url = f"https://doi.org/{doi}"
    elif epmc_id:
        url = f"https://europepmc.org/article/{epmc_src}/{epmc_id}"
    else:
        url = None

    return {
        "pmid": str(pmid) if pmid else None,
        "pmcid": pmcid,
        "doi": doi,
        "title": title,
        "abstract": abstract,
        "authors": authors,
        "journal": journal,
        "publication_year": year,
        "publication_date": pub_date,
        "publication_type": pub_type_str,
        "mesh_terms": mesh,
        "keywords": keywords,
        "citation_count": citation_count,
        "source": "europe_pmc",
        "url": url,
        "is_open_access": is_oa,
        "pdf_url": f"https://europepmc.org/articles/{pmcid}?pdf=render" if is_oa and pmcid else None,
        "has_full_text": has_full_text,
    }


class EuropePMCClient:
    """Client for fetching scientific literature metadata and abstracts from Europe PMC REST API."""

    def __init__(self) -> None:
        self._last_request = 0.0
        self._delay = 0.2

    def _rate_limit(self) -> None:
        elapsed = time.time() - self._last_request
        if elapsed < self._delay:
            time.sleep(self._delay - elapsed)
        self._last_request = time.time()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def search_articles(self, query: str, limit: int = 50) -> list[dict[str, Any]]:
        self._rate_limit()
        params = {
            "query": query,
            "format": "json",
            "pageSize": min(limit, 100),
            "resultType": "core",
        }
        with httpx.Client(timeout=settings.literature_request_timeout) as client:
            resp = client.get(EUROPE_PMC_SEARCH, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = data.get("resultList", {}).get("result", [])
        return [parse_europe_pmc_result(item) for item in results]
