import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.literature.http import request_json

logger = logging.getLogger(__name__)
settings = get_settings()
S2_SEARCH = "https://api.semanticscholar.org/graph/v1/paper/search"
SOURCE = "semantic_scholar"
FIELDS = ",".join(
    [
        "title",
        "abstract",
        "year",
        "authors",
        "citationCount",
        "externalIds",
        "venue",
        "publicationDate",
        "isOpenAccess",
        "openAccessPdf",
        "url",
        "publicationTypes",
        "publicationVenue",
    ]
)


def parse_semantic_scholar_paper(item: dict[str, Any]) -> dict[str, Any] | None:
    title = (item.get("title") or "").strip()
    if not title:
        return None
    ext = item.get("externalIds") or {}
    doi = ext.get("DOI")
    pmid = ext.get("PubMed") or ext.get("PMID")
    pmcid = ext.get("PubMedCentral")
    if pmcid and not str(pmcid).upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"
    authors = [a.get("name") for a in (item.get("authors") or []) if a.get("name")]
    venue = item.get("venue")
    if not venue and isinstance(item.get("publicationVenue"), dict):
        venue = item["publicationVenue"].get("name")
    is_oa = bool(item.get("isOpenAccess"))
    oa_pdf = item.get("openAccessPdf") or {}
    pdf_url = oa_pdf.get("url") if is_oa else None
    pub_types = item.get("publicationTypes") or []
    url = item.get("url")
    if not url and item.get("paperId"):
        url = f"https://www.semanticscholar.org/paper/{item['paperId']}"
    if not url and doi:
        url = f"https://doi.org/{doi}"
    year = item.get("year")
    try:
        year = int(year) if year is not None else None
    except (TypeError, ValueError):
        year = None
    return {
        "pmid": str(pmid) if pmid else None,
        "pmcid": pmcid,
        "doi": doi,
        "title": title,
        "abstract": item.get("abstract") or "",
        "authors": authors,
        "journal": venue,
        "publication_year": year,
        "publication_date": item.get("publicationDate"),
        "publication_type": pub_types[0] if pub_types else None,
        "citation_count": int(item.get("citationCount") or 0),
        "source": SOURCE,
        "url": url,
        "pdf_url": pdf_url,
        "is_open_access": is_oa,
        "has_full_text": bool(pdf_url),
    }


class SemanticScholarService:
    name = SOURCE

    async def search(
        self,
        client: httpx.AsyncClient,
        query: str,
        *,
        limit: int = 20,
        year_from: int | None = None,
        year_to: int | None = None,
        open_access: bool = False,
        publication_type: str | None = None,
        sort: str = "relevance",
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "query": query,
            "limit": min(limit, 100),
            "fields": FIELDS,
        }
        if year_from or year_to:
            start = year_from or 1900
            end = year_to or 2100
            params["year"] = f"{start}-{end}"
        if open_access:
            params["openAccessPdf"] = ""
        headers = {}
        if settings.semantic_scholar_api_key:
            headers["x-api-key"] = settings.semantic_scholar_api_key
        data = await request_json(client, S2_SEARCH, params=params, headers=headers)
        items = data.get("data") or []
        total = int(data.get("total") or len(items))
        records = [r for r in (parse_semantic_scholar_paper(item) for item in items) if r]
        if publication_type:
            ptl = publication_type.lower()
            records = [r for r in records if ptl in (r.get("publication_type") or "").lower()]
        if sort == "citations":
            records.sort(key=lambda r: r.get("citation_count") or 0, reverse=True)
        elif sort in {"newest", "date"}:
            records.sort(key=lambda r: r.get("publication_year") or 0, reverse=True)
        return {"source": SOURCE, "ok": True, "total": total, "records": records}
