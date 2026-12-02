import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.literature.http import request_json

logger = logging.getLogger(__name__)
settings = get_settings()
OPENALEX_WORKS = "https://api.openalex.org/works"
SOURCE = "openalex"


def reconstruct_abstract(inverted: dict[str, list[int]] | None) -> str:
    if not inverted:
        return ""
    positions: list[tuple[int, str]] = []
    for word, idxs in inverted.items():
        for i in idxs or []:
            positions.append((int(i), word))
    positions.sort()
    return " ".join(word for _, word in positions)


def parse_openalex_work(item: dict[str, Any]) -> dict[str, Any] | None:
    title = (item.get("display_name") or item.get("title") or "").strip()
    if not title:
        return None
    ids = item.get("ids") or {}
    doi = item.get("doi") or ids.get("doi")
    if isinstance(doi, str) and doi.startswith("https://doi.org/"):
        doi = doi.replace("https://doi.org/", "")
    pmid = None
    pmid_url = ids.get("pmid")
    if isinstance(pmid_url, str) and pmid_url:
        pmid = pmid_url.rstrip("/").split("/")[-1]
    pmcid = None
    pmc_url = ids.get("pmcid")
    if isinstance(pmc_url, str) and pmc_url:
        pmcid = pmc_url.rstrip("/").split("/")[-1]
        if pmcid and not pmcid.upper().startswith("PMC"):
            pmcid = f"PMC{pmcid}"

    authors: list[str] = []
    for authorship in item.get("authorships") or []:
        author = authorship.get("author") or {}
        name = author.get("display_name")
        if name:
            authors.append(name)

    loc = item.get("primary_location") or {}
    source = loc.get("source") or {}
    journal = source.get("display_name")
    landing = loc.get("landing_page_url")
    oa = item.get("open_access") or {}
    is_oa = bool(oa.get("is_oa") or loc.get("is_oa"))
    pdf_url = oa.get("oa_url") or loc.get("pdf_url")
    if pdf_url and not is_oa:
        pdf_url = None
    url = landing or (f"https://doi.org/{doi}" if doi else item.get("id"))
    year = item.get("publication_year")
    try:
        year = int(year) if year is not None else None
    except (TypeError, ValueError):
        year = None
    return {
        "pmid": pmid,
        "pmcid": pmcid,
        "doi": doi,
        "title": title,
        "abstract": reconstruct_abstract(item.get("abstract_inverted_index")),
        "authors": authors,
        "journal": journal,
        "publication_year": year,
        "publication_date": item.get("publication_date"),
        "publication_type": item.get("type"),
        "citation_count": int(item.get("cited_by_count") or 0),
        "source": SOURCE,
        "url": url,
        "pdf_url": pdf_url if is_oa else None,
        "is_open_access": is_oa,
        "has_full_text": bool(is_oa and pdf_url),
    }


class OpenAlexService:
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
        filters: list[str] = ["has_abstract:true"]
        if year_from:
            filters.append(f"from_publication_date:{year_from}-01-01")
        if year_to:
            filters.append(f"to_publication_date:{year_to}-12-31")
        if open_access:
            filters.append("is_oa:true")
        if publication_type:
            filters.append(f"type:{publication_type.replace(' ', '-')}")
        sort_param = "cited_by_count:desc" if sort == "citations" else ("publication_date:desc" if sort in {"newest", "date"} else "relevance_score:desc")
        params = {
            "search": query,
            "per_page": min(limit, 50),
            "filter": ",".join(filters),
            "sort": sort_param,
            "mailto": settings.openalex_mailto or settings.ncbi_email,
        }
        data = await request_json(client, OPENALEX_WORKS, params=params)
        items = data.get("results") or []
        total = int((data.get("meta") or {}).get("count") or len(items))
        records = [r for r in (parse_openalex_work(item) for item in items) if r]
        return {"source": SOURCE, "ok": True, "total": total, "records": records}
