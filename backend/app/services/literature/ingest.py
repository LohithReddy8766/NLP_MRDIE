import logging
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import Paper, PaperChunk
from app.services.literature.europe_pmc_client import EuropePMCClient
from app.services.literature.normalize import dedupe_key, normalize_record
from app.services.literature.pubmed_client import PubMedClient
from app.services.nlp.entities import extract_entities
from app.utils.text_utils import chunk_text

logger = logging.getLogger(__name__)
settings = get_settings()


class LiteratureIngestService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.pubmed_client = PubMedClient()
        self.europe_pmc_client = EuropePMCClient()

    def ingest_query(
        self,
        query: str,
        max_papers: int | None = None,
        source: str = "all",
    ) -> dict[str, Any]:
        limit = max_papers or settings.max_papers_per_ingest_query
        records: list[dict[str, Any]] = []

        if source in ("pubmed", "all"):
            try:
                pmids = self.pubmed_client.search_pmids(query, retmax=limit)
                records.extend(self.pubmed_client.fetch_records(pmids))
            except Exception as e:
                logger.warning("PubMed fetch failed: %s", e)
                if source == "pubmed":
                    raise

        if source in ("europe_pmc", "all"):
            try:
                epmc_limit = limit if source == "europe_pmc" else max(10, limit // 2)
                epmc_records = self.europe_pmc_client.search_articles(query, limit=epmc_limit)
                records.extend(epmc_records)
            except Exception as e:
                logger.warning("Europe PMC fetch failed: %s", e)
                if source == "europe_pmc":
                    raise

        return self.ingest_records(records)

    def ingest_records(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        added, updated, skipped = 0, 0, 0
        paper_ids: list[str] = []
        seen_keys: set[str] = set()
        for raw in records:
            norm = normalize_record(raw)
            key = dedupe_key(norm)
            if not key or key in seen_keys:
                skipped += 1
                continue
            seen_keys.add(key)
            existing = self._find_duplicate(norm)
            if existing:
                self._update_paper(existing, norm)
                updated += 1
                paper_ids.append(existing.id)
            else:
                paper = self._create_paper(norm)
                added += 1
                paper_ids.append(paper.id)
        self.db.commit()
        return {
            "added": added,
            "updated": updated,
            "skipped": skipped,
            "paper_ids": paper_ids,
            "total_processed": len(records),
        }

    def _find_duplicate(self, norm: dict[str, Any]) -> Paper | None:
        if norm.get("pmid"):
            p = self.db.query(Paper).filter(Paper.pmid == str(norm["pmid"])).first()
            if p:
                return p
        if norm.get("doi"):
            p = (
                self.db.query(Paper)
                .filter(func.lower(Paper.doi) == norm["doi"].lower())
                .first()
            )
            if p:
                return p
        return (
            self.db.query(Paper)
            .filter(Paper.title_normalized == norm["title_normalized"])
            .first()
        )

    def _create_paper(self, norm: dict[str, Any]) -> Paper:
        entities = extract_entities(f"{norm['title']} {norm['abstract']}")
        paper = Paper(
            id=norm["id"],
            pmid=norm.get("pmid"),
            pmcid=norm.get("pmcid"),
            doi=norm.get("doi"),
            title=norm["title"],
            title_normalized=norm["title_normalized"],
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
            has_full_text=norm.get("has_full_text") or False,
            entities=entities,
        )
        self.db.add(paper)
        self._store_chunks(paper, norm.get("abstract") or "")
        return paper

    def _update_paper(self, paper: Paper, norm: dict[str, Any]) -> None:
        if norm.get("abstract") and (not paper.abstract or len(norm["abstract"]) > len(paper.abstract or "")):
            paper.abstract = norm["abstract"]
        if norm.get("authors") and (not paper.authors or len(norm["authors"]) > len(paper.authors or [])):
            paper.authors = norm["authors"]
        if norm.get("doi") and not paper.doi:
            paper.doi = norm["doi"]
        if norm.get("pmid") and not paper.pmid:
            paper.pmid = str(norm["pmid"])
        if norm.get("keywords") and (not paper.keywords or len(norm["keywords"]) > len(paper.keywords or [])):
            paper.keywords = norm["keywords"]
        if norm.get("mesh_terms") and (not paper.mesh_terms or len(norm["mesh_terms"]) > len(paper.mesh_terms or [])):
            paper.mesh_terms = norm["mesh_terms"]
        paper.entities = extract_entities(f"{paper.title} {paper.abstract or ''}")
        self.db.query(PaperChunk).filter(PaperChunk.paper_id == paper.id).delete()
        self._store_chunks(paper, paper.abstract or "")

    def _store_chunks(self, paper: Paper, text: str) -> None:
        for idx, chunk in enumerate(chunk_text(text)):
            self.db.add(
                PaperChunk(
                    paper_id=paper.id,
                    chunk_index=idx,
                    section="abstract",
                    text=chunk,
                )
            )
