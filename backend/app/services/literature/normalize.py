from typing import Any

from app.utils.ids import paper_id_fallback, paper_id_from_doi, paper_id_from_pmid
from app.utils.text_utils import clean_abstract, normalize_title


def dedupe_key(record: dict[str, Any]) -> str | None:
    if record.get("pmid"):
        return f"pmid:{record['pmid']}"
    if record.get("doi"):
        return f"doi:{str(record['doi']).lower()}"
    if record.get("pmcid"):
        return f"pmcid:{str(record['pmcid']).upper()}"
    title = record.get("title")
    if title:
        return f"title:{normalize_title(title)}"
    return None


def _clean_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    value = str(doi).strip()
    value = value.replace("https://doi.org/", "").replace("http://doi.org/", "")
    value = value.replace("https://dx.doi.org/", "").strip().rstrip(".")
    return value or None


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    pmid = record.get("pmid")
    pmcid = record.get("pmcid")
    doi = _clean_doi(record.get("doi"))
    title = (record.get("title") or "").strip()
    if pmid:
        pid = paper_id_from_pmid(str(pmid))
    elif pmcid:
        pid = f"pmcid-{str(pmcid).upper().replace('PMC', 'PMC')}"
    elif doi:
        pid = paper_id_from_doi(str(doi))
    else:
        pid = paper_id_fallback(title or "untitled")
    source = record.get("source") or "pubmed"
    sources = list(record.get("sources") or [])
    if source and source not in sources:
        sources.append(source)
    oa = bool(record.get("is_open_access") or record.get("has_full_text"))
    pdf_url = record.get("pdf_url") if oa else None
    return {
        "id": pid,
        "pmid": str(pmid) if pmid else None,
        "pmcid": str(pmcid) if pmcid else None,
        "doi": doi,
        "title": title,
        "title_normalized": normalize_title(title),
        "abstract": clean_abstract(record.get("abstract")),
        "authors": record.get("authors") or [],
        "journal": record.get("journal"),
        "publication_year": record.get("publication_year"),
        "publication_date": record.get("publication_date"),
        "publication_type": record.get("publication_type"),
        "source": source,
        "sources": sources,
        "url": record.get("url"),
        "pdf_url": pdf_url,
        "is_open_access": oa,
        "keywords": record.get("keywords") or [],
        "mesh_terms": record.get("mesh_terms") or [],
        "citation_count": int(record.get("citation_count") or 0),
        "has_full_text": bool(record.get("has_full_text") and oa),
    }
