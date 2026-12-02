import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.literature.http import request_json, request_text
from app.services.literature.pubmed_client import parse_pubmed_xml

logger = logging.getLogger(__name__)
settings = get_settings()
ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
SOURCE = "pubmed"


def _pubmed_term(query: str, year_from: int | None, year_to: int | None, publication_type: str | None) -> str:
    term = query.strip()
    if year_from or year_to:
        start = str(year_from or 1900)
        end = str(year_to or 2100)
        term = f'({term}) AND ("{start}"[Date - Publication] : "{end}"[Date - Publication])'
    if publication_type:
        term = f'({term}) AND "{publication_type}"[Publication Type]'
    return term


class PubMedService:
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
        term = _pubmed_term(query, year_from, year_to, publication_type)
        if open_access:
            term = f"({term}) AND (ffrft[Filter] OR pmc[Filter])"
        params = {
            "db": "pubmed",
            "term": term,
            "retmax": min(limit, 100),
            "retmode": "json",
            "sort": "pub_date" if sort in {"newest", "date"} else "relevance",
            "tool": settings.ncbi_tool,
            "email": settings.ncbi_email,
        }
        data = await request_json(client, ESEARCH, params=params)
        ids = [str(i) for i in data.get("esearchresult", {}).get("idlist", [])]
        total = int(data.get("esearchresult", {}).get("count") or len(ids))
        if not ids:
            return {"source": SOURCE, "ok": True, "total": total, "records": []}
        xml_text = await request_text(
            client,
            EFETCH,
            params={
                "db": "pubmed",
                "id": ",".join(ids),
                "retmode": "xml",
                "tool": settings.ncbi_tool,
                "email": settings.ncbi_email,
            },
        )
        records = parse_pubmed_xml(xml_text)
        return {"source": SOURCE, "ok": True, "total": total, "records": records}
