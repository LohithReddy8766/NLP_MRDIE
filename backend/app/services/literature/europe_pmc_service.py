import logging
from typing import Any

import httpx

from app.services.literature.europe_pmc_client import parse_europe_pmc_result
from app.services.literature.http import request_json

logger = logging.getLogger(__name__)
EUROPE_PMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
SOURCE = "europe_pmc"


def _epmc_query(
    query: str,
    year_from: int | None,
    year_to: int | None,
    open_access: bool,
    publication_type: str | None,
) -> str:
    q = query.strip()
    if year_from or year_to:
        start = year_from or 1900
        end = year_to or 2100
        q = f"({q}) AND PUB_YEAR:[{start} TO {end}]"
    if open_access:
        q = f"({q}) AND OPEN_ACCESS:y"
    if publication_type:
        q = f"({q}) AND PUB_TYPE:\"{publication_type}\""
    return q


def _enrich(record: dict[str, Any], raw: dict[str, Any]) -> dict[str, Any]:
    pmcid = raw.get("pmcid")
    if pmcid and not str(pmcid).upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"
    record["pmcid"] = pmcid
    is_oa = raw.get("isOpenAccess") == "Y"
    record["is_open_access"] = is_oa
    if is_oa and pmcid:
        record["pdf_url"] = f"https://europepmc.org/articles/{pmcid}?pdf=render"
        record["has_full_text"] = True
    elif not record.get("url") and pmcid:
        record["url"] = f"https://europepmc.org/article/PMC/{pmcid}"
    return record


class EuropePMCService:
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
        params = {
            "query": _epmc_query(query, year_from, year_to, open_access, publication_type),
            "format": "json",
            "pageSize": min(limit, 100),
            "resultType": "core",
            "sort": "CITED desc" if sort == "citations" else ("DATE desc" if sort in {"newest", "date"} else "RELEVANCE desc"),
        }
        data = await request_json(client, EUROPE_PMC_SEARCH, params=params)
        items = data.get("resultList", {}).get("result", []) or []
        total = int(data.get("hitCount") or len(items))
        records = [_enrich(parse_europe_pmc_result(item), item) for item in items]
        return {"source": SOURCE, "ok": True, "total": total, "records": records}
