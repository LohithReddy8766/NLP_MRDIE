import logging
import time
import xml.etree.ElementTree as ET
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


class PubMedClient:
    def __init__(self) -> None:
        self._last_request = 0.0

    def _rate_limit(self) -> None:
        elapsed = time.time() - self._last_request
        delay = settings.pubmed_rate_limit_delay
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self._last_request = time.time()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def search_pmids(self, query: str, retmax: int = 50) -> list[str]:
        self._rate_limit()
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": retmax,
            "retmode": "json",
            "tool": settings.ncbi_tool,
            "email": settings.ncbi_email,
        }
        with httpx.Client(timeout=settings.literature_request_timeout) as client:
            resp = client.get(ESEARCH, params=params)
            resp.raise_for_status()
            data = resp.json()
        ids = data.get("esearchresult", {}).get("idlist", [])
        return [str(i) for i in ids]

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def fetch_records(self, pmids: list[str]) -> list[dict[str, Any]]:
        if not pmids:
            return []
        self._rate_limit()
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
            "tool": settings.ncbi_tool,
            "email": settings.ncbi_email,
        }
        with httpx.Client(timeout=settings.literature_request_timeout) as client:
            resp = client.get(EFETCH, params=params)
            resp.raise_for_status()
            xml_text = resp.text
        return parse_pubmed_xml(xml_text)


def parse_pubmed_xml(xml_text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    records: list[dict[str, Any]] = []
    for article in root.findall(".//PubmedArticle"):
        medline = article.find("MedlineCitation")
        if medline is None:
            continue
        pmid_el = medline.find("PMID")
        pmid = pmid_el.text if pmid_el is not None else None
        art = medline.find("Article")
        if art is None:
            continue
        title_el = art.find("ArticleTitle")
        title = "".join(title_el.itertext()) if title_el is not None else ""
        abstract_parts = []
        for abst in art.findall(".//AbstractText"):
            label = abst.get("Label")
            text = "".join(abst.itertext())
            if label:
                abstract_parts.append(f"{label}: {text}")
            else:
                abstract_parts.append(text)
        abstract = " ".join(abstract_parts)
        authors = []
        for author in art.findall(".//Author"):
            last = author.findtext("LastName") or ""
            fore = author.findtext("ForeName") or ""
            name = f"{fore} {last}".strip() or author.findtext("CollectiveName") or ""
            if name:
                authors.append(name)
        journal = art.findtext(".//Journal/Title") or art.findtext(".//ISOAbbreviation")
        pub_date = art.find(".//Journal/JournalIssue/PubDate")
        year = None
        date_str = None
        if pub_date is not None:
            year_text = pub_date.findtext("Year")
            if year_text and year_text.isdigit():
                year = int(year_text)
            month = pub_date.findtext("Month") or ""
            day = pub_date.findtext("Day") or ""
            date_str = " ".join(x for x in [year_text, month, day] if x)
        pub_types = [
            pt.text for pt in art.findall(".//PublicationType") if pt.text
        ]
        mesh = [
            mh.findtext("DescriptorName")
            for mh in medline.findall(".//MeshHeading")
            if mh.findtext("DescriptorName")
        ]
        doi = None
        pmcid = None
        for id_el in article.findall(".//ArticleId"):
            id_type = (id_el.get("IdType") or "").lower()
            if id_type == "doi" and id_el.text and not doi:
                doi = id_el.text
            if id_type == "pmc" and id_el.text and not pmcid:
                pmcid = id_el.text if id_el.text.upper().startswith("PMC") else f"PMC{id_el.text}"
        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None
        records.append(
            {
                "pmid": pmid,
                "pmcid": pmcid,
                "doi": doi,
                "title": title.strip(),
                "abstract": abstract.strip(),
                "authors": authors,
                "journal": journal,
                "publication_year": year,
                "publication_date": date_str,
                "publication_type": pub_types[0] if pub_types else "Journal Article",
                "mesh_terms": mesh,
                "source": "pubmed",
                "url": url,
                "is_open_access": bool(pmcid),
                "pdf_url": f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmcid}/pdf/" if pmcid else None,
                "has_full_text": bool(pmcid),
            }
        )
    return records
