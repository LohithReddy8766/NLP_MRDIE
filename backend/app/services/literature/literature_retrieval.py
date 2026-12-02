from __future__ import annotations

import asyncio
import logging
import math
import re
import time
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import Paper, PaperChunk
from app.services.literature.europe_pmc_service import EuropePMCService
from app.services.literature.normalize import dedupe_key, normalize_record
from app.services.literature.openalex_service import OpenAlexService
from app.services.literature.pubmed_service import PubMedService
from app.services.literature.semantic_scholar_service import SemanticScholarService
from app.services.nlp.entities import extract_entities
from app.utils.text_utils import chunk_text, highlight_terms, normalize_title

logger = logging.getLogger(__name__)
settings = get_settings()

ALL_SOURCES = ("pubmed", "europe_pmc", "openalex", "semantic_scholar")
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}

YEAR_PRESETS = {
    "last_year": 1,
    "last_5_years": 5,
    "last_10_years": 10,
}


def resolve_year_range(
    year_from: int | None,
    year_to: int | None,
    year_preset: str | None,
) -> tuple[int | None, int | None]:
    if year_preset and year_preset in YEAR_PRESETS:
        current = datetime.now(UTC).year
        return current - YEAR_PRESETS[year_preset] + 1, current
    return year_from, year_to


def run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    result: dict[str, Any] = {}

    def _runner() -> None:
        result["value"] = asyncio.run(coro)

    import threading

    thread = threading.Thread(target=_runner, daemon=True)
    thread.start()
    thread.join()
    return result["value"]


class LiteratureRetrievalService:
    def __init__(self, db: Session | None = None) -> None:
        self.db = db
        self.clients = {
            "pubmed": PubMedService(),
            "europe_pmc": EuropePMCService(),
            "openalex": OpenAlexService(),
            "semantic_scholar": SemanticScholarService(),
        }

    def search_sync(self, **kwargs: Any) -> dict[str, Any]:
        return run_async(self.search(**kwargs))

    async def search(
        self,
        query: str,
        *,
        page: int = 1,
        page_size: int = 10,
        sources: list[str] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        year_preset: str | None = None,
        publication_type: str | None = None,
        open_access: bool = False,
        full_text_availability: str = "all",
        sort: str = "relevance",
        persist: bool = True,
        refresh: bool = False,
        per_source_limit: int | None = None,
    ) -> dict[str, Any]:
        query = (query or "").strip()
        if not query:
            return self._empty(page, page_size, query)
        year_from, year_to = resolve_year_range(year_from, year_to, year_preset)
        selected = self._normalize_sources(sources)
        limit = per_source_limit or settings.literature_per_source_limit
        cache_key = "|".join(
            [
                query.lower(),
                ",".join(selected),
                str(year_from),
                str(year_to),
                publication_type or "",
                str(open_access),
                full_text_availability,
                sort,
                str(limit),
            ]
        )
        if not refresh:
            cached = _CACHE.get(cache_key)
            if cached and time.time() - cached[0] < settings.literature_cache_ttl_seconds:
                payload = cached[1]
                return self._paginate(payload, page, page_size)

        source_results = await self._fetch_sources(
            query,
            selected=selected,
            limit=limit,
            year_from=year_from,
            year_to=year_to,
            open_access=open_access,
            publication_type=publication_type,
            sort=sort,
        )
        merged = self._merge_records(source_results, query=query, sort=sort, open_access=open_access, full_text_availability=full_text_availability, year_from=year_from, year_to=year_to, publication_type=publication_type)
        if persist and self.db is not None:
            self._persist(merged)

        source_status = []
        for name in selected:
            item = source_results.get(name) or {"ok": False, "error": "No response", "count": 0, "total": 0}
            source_status.append(
                {
                    "source": name,
                    "ok": item.get("ok", False),
                    "count": item.get("count", 0),
                    "reported_total": item.get("total", 0),
                    "error": item.get("error"),
                }
            )
        payload = {
            "query": query,
            "live": True,
            "results": merged,
            "total": len(merged),
            "source_status": source_status,
            "filters": {
                "sources": selected,
                "year_from": year_from,
                "year_to": year_to,
                "publication_type": publication_type,
                "open_access": open_access,
                "full_text_availability": full_text_availability,
                "sort": sort,
            },
            "disclaimer": (
                "Results are retrieved live from academic APIs (PubMed, Europe PMC, OpenAlex, Semantic Scholar). "
                "Abstracts are metadata, not full-text articles. AI summaries, when generated, are extractive and must be verified against the original publication."
            ),
        }
        _CACHE[cache_key] = (time.time(), payload)
        return self._paginate(payload, page, page_size)

    def get_paper(self, paper_id: str) -> dict[str, Any] | None:
        if self.db is None:
            return None
        paper = self.db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper and paper_id.startswith("ext-pmid-"):
            pmid = paper_id.replace("ext-pmid-", "")
            paper = self.db.query(Paper).filter(Paper.pmid == pmid).first()
        if not paper:
            return None
        return self._paper_to_detail(paper)

    def filters_catalog(self) -> dict[str, Any]:
        current = datetime.now(UTC).year
        return {
            "sources": list(ALL_SOURCES),
            "year_presets": [
                {"id": "last_year", "label": "Last year", "year_from": current, "year_to": current},
                {"id": "last_5_years", "label": "Last 5 years", "year_from": current - 4, "year_to": current},
                {"id": "last_10_years", "label": "Last 10 years", "year_from": current - 9, "year_to": current},
                {"id": "custom", "label": "Custom range"},
            ],
            "sort": [
                {"id": "relevance", "label": "Relevance"},
                {"id": "newest", "label": "Newest"},
                {"id": "citations", "label": "Citation count"},
            ],
            "publication_types": [
                "Journal Article",
                "Review",
                "Clinical Trial",
                "Meta-Analysis",
                "Case Reports",
            ],
            "open_access": [True, False],
            "full_text_availability": [
                {"id": "all", "label": "All Papers"},
                {"id": "free_full_text", "label": "Free Full Text Only"},
                {"id": "abstract_only", "label": "Abstract Available Only"},
            ],
        }

    async def _fetch_sources(
        self,
        query: str,
        *,
        selected: list[str],
        limit: int,
        year_from: int | None,
        year_to: int | None,
        open_access: bool,
        publication_type: str | None,
        sort: str,
    ) -> dict[str, dict[str, Any]]:
        timeout = httpx.Timeout(settings.literature_request_timeout)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            tasks = [
                self._safe_search(
                    self.clients[name],
                    client,
                    query,
                    limit=limit,
                    year_from=year_from,
                    year_to=year_to,
                    open_access=open_access,
                    publication_type=publication_type,
                    sort=sort,
                )
                for name in selected
                if name in self.clients
            ]
            gathered = await asyncio.gather(*tasks)
        return {item["source"]: item for item in gathered}

    async def _safe_search(self, service: Any, client: httpx.AsyncClient, query: str, **kwargs: Any) -> dict[str, Any]:
        try:
            result = await service.search(client, query, **kwargs)
            records = result.get("records") or []
            return {
                "source": service.name,
                "ok": True,
                "records": records,
                "count": len(records),
                "total": result.get("total", len(records)),
                "error": None,
            }
        except Exception as exc:
            logger.warning("%s search failed: %s", service.name, exc)
            return {
                "source": service.name,
                "ok": False,
                "records": [],
                "count": 0,
                "total": 0,
                "error": str(exc),
            }

    def _merge_records(
        self,
        source_results: dict[str, dict[str, Any]],
        *,
        query: str,
        sort: str,
        open_access: bool,
        full_text_availability: str = "all",
        year_from: int | None,
        year_to: int | None,
        publication_type: str | None,
    ) -> list[dict[str, Any]]:
        buckets: dict[str, dict[str, Any]] = {}
        for payload in source_results.values():
            for raw in payload.get("records") or []:
                norm = normalize_record(raw)
                if not norm.get("title"):
                    continue
                if year_from and (norm.get("publication_year") or 0) and norm["publication_year"] < year_from:
                    continue
                if year_to and (norm.get("publication_year") or 9999) and norm["publication_year"] > year_to:
                    continue
                if open_access and not norm.get("is_open_access"):
                    continue
                if publication_type and publication_type.lower() not in (norm.get("publication_type") or "").lower():
                    continue

                pmc = norm.get("pmcid")
                pdf = norm.get("pdf_url")
                oa = bool(norm.get("is_open_access"))
                has_ft = bool(norm.get("has_full_text"))
                has_free = bool(pmc or (oa and (pdf or has_ft)))
                has_abs = bool(norm.get("abstract")) or bool(norm.get("abstract_snippet"))

                if has_free:
                    norm["availability_status"] = "free_full_text"
                    norm["availability_label"] = "Free Full Text Available"
                    norm["full_text_url"] = (
                        f"https://europepmc.org/articles/{pmc}" if pmc else pdf if pdf else norm.get("url")
                    )
                elif has_abs:
                    norm["availability_status"] = "abstract_only"
                    norm["availability_label"] = "Abstract Only"
                    norm["full_text_url"] = None
                elif oa:
                    norm["availability_status"] = "unverified"
                    norm["availability_label"] = "Availability Unverified"
                    norm["full_text_url"] = None
                else:
                    norm["availability_status"] = "restricted"
                    norm["availability_label"] = "Access Restricted"
                    norm["full_text_url"] = None
                norm["has_free_full_text"] = has_free

                if full_text_availability == "free_full_text" and not has_free:
                    continue
                if full_text_availability == "abstract_only" and (has_free or not has_abs):
                    continue

                key = dedupe_key(norm)
                if not key:
                    continue
                if key in buckets:
                    buckets[key] = self._fuse(buckets[key], norm)
                else:
                    buckets[key] = norm
        ranked = list(buckets.values())
        for rec in ranked:
            rec["relevance_score"] = self._relevance(query, rec)
        if sort == "citations":
            ranked.sort(key=lambda r: (r.get("citation_count") or 0, r.get("relevance_score") or 0), reverse=True)
        elif sort in {"newest", "date"}:
            ranked.sort(key=lambda r: (r.get("publication_year") or 0, r.get("relevance_score") or 0), reverse=True)
        else:
            ranked.sort(key=lambda r: (r.get("relevance_score") or 0, r.get("publication_year") or 0, r.get("citation_count") or 0), reverse=True)
        return ranked

    def _fuse(self, existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
        merged = dict(existing)
        for field in ("abstract", "authors", "journal", "url", "pdf_url", "publication_type", "publication_date"):
            if (not merged.get(field) or (isinstance(merged.get(field), str) and len(merged.get(field) or "") < len(str(incoming.get(field) or "")))) and incoming.get(field):
                merged[field] = incoming[field]
        for ident in ("pmid", "pmcid", "doi"):
            if not merged.get(ident) and incoming.get(ident):
                merged[ident] = incoming[ident]
        merged["citation_count"] = max(int(merged.get("citation_count") or 0), int(incoming.get("citation_count") or 0))
        merged["is_open_access"] = bool(merged.get("is_open_access") or incoming.get("is_open_access"))
        merged["has_full_text"] = bool(merged.get("has_full_text") or incoming.get("has_full_text"))
        sources = list(merged.get("sources") or [])
        for src in incoming.get("sources") or [incoming.get("source")]:
            if src and src not in sources:
                sources.append(src)
        merged["sources"] = sources
        merged["source"] = sources[0] if sources else merged.get("source")
        if incoming.get("publication_year") and not merged.get("publication_year"):
            merged["publication_year"] = incoming["publication_year"]
        return merged

    def _relevance(self, query: str, rec: dict[str, Any]) -> float:
        tokens = [t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2]
        title = (rec.get("title") or "").lower()
        abstract = (rec.get("abstract") or "").lower()
        score = 0.0
        for tok in tokens:
            if tok in title:
                score += 4.0
            if tok in abstract:
                score += 1.0
        year = rec.get("publication_year") or 0
        if year:
            score += max(0.0, (year - 2000) / 20.0)
        cites = rec.get("citation_count") or 0
        if cites:
            score += min(4.0, math.log10(cites + 1))
        if rec.get("is_open_access"):
            score += 0.15
        return round(score, 4)

    def _persist(self, records: list[dict[str, Any]]) -> None:
        assert self.db is not None
        now = datetime.now(UTC)
        for norm in records:
            existing = self._find_duplicate(norm)
            if existing:
                self._update_paper(existing, norm, now)
                norm["id"] = existing.id
            else:
                paper = self._create_paper(norm, now)
                norm["id"] = paper.id
        self.db.commit()

    def _find_duplicate(self, norm: dict[str, Any]) -> Paper | None:
        assert self.db is not None
        if norm.get("pmid"):
            paper = self.db.query(Paper).filter(Paper.pmid == str(norm["pmid"])).first()
            if paper:
                return paper
        if norm.get("doi"):
            paper = self.db.query(Paper).filter(func.lower(Paper.doi) == norm["doi"].lower()).first()
            if paper:
                return paper
        if norm.get("pmcid") and hasattr(Paper, "pmcid"):
            paper = self.db.query(Paper).filter(Paper.pmcid == str(norm["pmcid"])).first()
            if paper:
                return paper
        title_norm = norm.get("title_normalized") or normalize_title(norm.get("title") or "")
        if title_norm:
            return self.db.query(Paper).filter(Paper.title_normalized == title_norm).first()
        return None

    def _create_paper(self, norm: dict[str, Any], now: datetime) -> Paper:
        assert self.db is not None
        entities = extract_entities(f"{norm['title']} {norm.get('abstract') or ''}")
        paper = Paper(
            id=norm["id"],
            pmid=norm.get("pmid"),
            pmcid=norm.get("pmcid"),
            doi=norm.get("doi"),
            title=norm["title"],
            title_normalized=norm.get("title_normalized") or normalize_title(norm["title"]),
            abstract=norm.get("abstract"),
            authors=norm.get("authors") or [],
            journal=norm.get("journal"),
            publication_year=norm.get("publication_year"),
            publication_date=norm.get("publication_date"),
            publication_type=norm.get("publication_type"),
            source=norm.get("source") or "pubmed",
            sources=norm.get("sources") or [norm.get("source") or "pubmed"],
            url=norm.get("url"),
            pdf_url=norm.get("pdf_url") if norm.get("is_open_access") else None,
            is_open_access=bool(norm.get("is_open_access")),
            keywords=norm.get("keywords") or [],
            mesh_terms=norm.get("mesh_terms") or [],
            citation_count=norm.get("citation_count") or 0,
            has_full_text=bool(norm.get("has_full_text") and norm.get("is_open_access")),
            entities=entities,
            retrieved_at=now,
        )
        self.db.add(paper)
        self._store_chunks(paper, norm.get("abstract") or "")
        return paper

    def _update_paper(self, paper: Paper, norm: dict[str, Any], now: datetime) -> None:
        if norm.get("abstract") and len(norm["abstract"] or "") > len(paper.abstract or ""):
            paper.abstract = norm["abstract"]
        if norm.get("authors") and len(norm["authors"] or []) > len(paper.authors or []):
            paper.authors = norm["authors"]
        if norm.get("doi") and not paper.doi:
            paper.doi = norm["doi"]
        if norm.get("pmid") and not paper.pmid:
            paper.pmid = str(norm["pmid"])
        if norm.get("pmcid") and not getattr(paper, "pmcid", None):
            paper.pmcid = norm["pmcid"]
        if norm.get("journal") and not paper.journal:
            paper.journal = norm["journal"]
        if norm.get("url") and not paper.url:
            paper.url = norm["url"]
        if norm.get("is_open_access"):
            paper.is_open_access = True
            if norm.get("pdf_url"):
                paper.pdf_url = norm["pdf_url"]
        paper.citation_count = max(int(paper.citation_count or 0), int(norm.get("citation_count") or 0))
        sources = list(getattr(paper, "sources", None) or [])
        for src in norm.get("sources") or [norm.get("source")]:
            if src and src not in sources:
                sources.append(src)
        paper.sources = sources
        paper.retrieved_at = now
        paper.entities = extract_entities(f"{paper.title} {paper.abstract or ''}")
        self.db.query(PaperChunk).filter(PaperChunk.paper_id == paper.id).delete()
        self._store_chunks(paper, paper.abstract or "")

    def _store_chunks(self, paper: Paper, text: str) -> None:
        assert self.db is not None
        for idx, chunk in enumerate(chunk_text(text)):
            self.db.add(PaperChunk(paper_id=paper.id, chunk_index=idx, section="abstract", text=chunk))

    def _paper_to_detail(self, paper: Paper) -> dict[str, Any]:
        content_kind = "full_text" if paper.has_full_text and paper.pdf_url else "abstract_metadata"
        return {
            "id": paper.id,
            "paper_id": paper.id,
            "title": paper.title,
            "authors": paper.authors or [],
            "abstract": paper.abstract,
            "publication_year": paper.publication_year,
            "year": paper.publication_year,
            "publication_date": paper.publication_date,
            "journal": paper.journal,
            "doi": paper.doi,
            "pmid": paper.pmid,
            "pmcid": getattr(paper, "pmcid", None),
            "url": paper.url,
            "pdf_url": paper.pdf_url if paper.is_open_access else None,
            "is_open_access": bool(getattr(paper, "is_open_access", False)),
            "source": paper.source,
            "sources": getattr(paper, "sources", None) or [paper.source],
            "publication_type": paper.publication_type,
            "keywords": paper.keywords or [],
            "mesh_terms": paper.mesh_terms or [],
            "entities": paper.entities or {},
            "citation_count": paper.citation_count or 0,
            "has_full_text": bool(paper.has_full_text),
            "content_kind": content_kind,
            "retrieved_at": paper.retrieved_at.isoformat() if getattr(paper, "retrieved_at", None) else None,
        }

    def to_card(self, rec: dict[str, Any], query: str) -> dict[str, Any]:
        snippet = (rec.get("abstract") or rec.get("title") or "")[:360]
        sources = rec.get("sources") or [rec.get("source")]
        pmc = rec.get("pmcid")
        pdf = rec.get("pdf_url")
        oa = bool(rec.get("is_open_access"))
        has_ft = bool(rec.get("has_full_text"))
        has_free = bool(rec.get("has_free_full_text", False) or pmc or (oa and (pdf or has_ft)))
        has_abs = bool(rec.get("abstract") or snippet.strip())

        if has_free:
            avail_status = "free_full_text"
            avail_label = "Free Full Text Available"
            ft_url = f"https://europepmc.org/articles/{pmc}" if pmc else (pdf if pdf else rec.get("url"))
        elif has_abs:
            avail_status = "abstract_only"
            avail_label = "Abstract Only"
            ft_url = None
        elif oa:
            avail_status = "unverified"
            avail_label = "Availability Unverified"
            ft_url = None
        else:
            avail_status = "restricted"
            avail_label = "Access Restricted"
            ft_url = None

        return {
            "paper_id": rec.get("id"),
            "title": rec.get("title"),
            "authors": rec.get("authors") or [],
            "year": rec.get("publication_year"),
            "journal": rec.get("journal"),
            "abstract_snippet": snippet,
            "highlighted_snippet": highlight_terms(snippet, query),
            "abstract": rec.get("abstract"),
            "doi": rec.get("doi"),
            "pmid": rec.get("pmid"),
            "pmcid": rec.get("pmcid"),
            "url": rec.get("url"),
            "pdf_url": rec.get("pdf_url") if oa else None,
            "is_open_access": oa,
            "has_free_full_text": has_free,
            "availability_status": rec.get("availability_status") or avail_status,
            "availability_label": rec.get("availability_label") or avail_label,
            "full_text_url": rec.get("full_text_url") or ft_url,
            "source": rec.get("source"),
            "sources": sources,
            "publication_type": rec.get("publication_type"),
            "citation_count": rec.get("citation_count") or 0,
            "score": rec.get("relevance_score"),
            "content_kind": "full_text" if has_free else ("abstract_metadata" if has_abs else "metadata_only"),
            "has_full_text": has_free,
            "is_live": True,
        }

    def _paginate(self, payload: dict[str, Any], page: int, page_size: int) -> dict[str, Any]:
        results = payload["results"]
        start = max(0, (page - 1) * page_size)
        cards = [self.to_card(r, payload["query"]) for r in results[start : start + page_size]]
        return {
            **{k: v for k, v in payload.items() if k != "results"},
            "page": page,
            "page_size": page_size,
            "total": payload["total"],
            "has_more": start + page_size < payload["total"],
            "results": cards,
            "mode": "live_internet",
        }

    def _normalize_sources(self, sources: list[str] | None) -> list[str]:
        if not sources:
            return list(ALL_SOURCES)
        cleaned = []
        for src in sources:
            name = (src or "").strip().lower().replace(" ", "_")
            if name in {"all", ""}:
                return list(ALL_SOURCES)
            if name in {"pubmed", "ncbi"}:
                name = "pubmed"
            if name in ALL_SOURCES and name not in cleaned:
                cleaned.append(name)
        return cleaned or list(ALL_SOURCES)

    def _empty(self, page: int, page_size: int, query: str) -> dict[str, Any]:
        return {
            "query": query,
            "live": True,
            "page": page,
            "page_size": page_size,
            "total": 0,
            "has_more": False,
            "results": [],
            "source_status": [],
            "mode": "live_internet",
            "filters": {},
            "disclaimer": "Enter a keyword to search live academic databases.",
        }
