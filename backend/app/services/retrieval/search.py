import re
from typing import Any

import faiss
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import Paper
from app.services.retrieval.index_manager import IndexManager
from app.utils.text_utils import highlight_terms

settings = get_settings()


def reciprocal_rank_fusion(rank_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranks in rank_lists:
        for rank, pid in enumerate(ranks, start=1):
            scores[pid] = scores.get(pid, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)


class RetrievalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.index = IndexManager.get()

    def search(
        self,
        query: str,
        mode: str = "hybrid",
        page: int = 1,
        page_size: int = 20,
        filters: dict[str, Any] | None = None,
        sort: str = "relevance",
    ) -> dict[str, Any]:
        filters = filters or {}
        self.index.ensure_loaded(self.db)
        scope = (filters.get("scope") or "corpus").lower()
        live_scope = scope in {"all", "global", "live", "pubmed", "internet"}
        if not self.index.documents:
            if live_scope:
                return self._live_search(query, page=page, page_size=page_size, filters=filters, sort=sort)
            return {"total": 0, "page": page, "page_size": page_size, "results": [], "mode": mode}

        candidate_ids: list[str]
        scores_map: dict[str, float] = {}

        if mode == "bm25":
            ranked = self._bm25_search(query)
            candidate_ids = [pid for pid, _ in ranked]
            scores_map = dict(ranked)
        elif mode == "tfidf":
            ranked = self._tfidf_search(query)
            candidate_ids = [pid for pid, _ in ranked]
            scores_map = dict(ranked)
        elif mode == "keyword":
            ranked = self._keyword_search(query)
            candidate_ids = [pid for pid, _ in ranked]
            scores_map = dict(ranked)
        elif mode == "semantic":
            ranked = self._semantic_search(query)
            candidate_ids = [pid for pid, _ in ranked]
            scores_map = dict(ranked)
        else:  # hybrid or fallback
            ranked = self._hybrid_search(query)
            candidate_ids = [pid for pid, _ in ranked]
            scores_map = dict(ranked)

        papers = self.db.query(Paper).filter(Paper.id.in_(candidate_ids)).all()
        paper_map = {p.id: p for p in papers}
        results: list[dict[str, Any]] = []
        for pid in candidate_ids:
            p = paper_map.get(pid)
            if not p:
                continue
            if not self._passes_filters(p, filters):
                continue
            snippet = (p.abstract or p.title or "")[:320]
            results.append(
                {
                    "paper_id": p.id,
                    "title": p.title,
                    "authors": p.authors or [],
                    "year": p.publication_year,
                    "abstract_snippet": snippet,
                    "highlighted_snippet": highlight_terms(snippet, query),
                    "source": p.source,
                    "doi": p.doi,
                    "pmid": p.pmid,
                    "url": p.url,
                    "publication_type": p.publication_type,
                    "score": float(scores_map.get(pid, 0.0)),
                    "journal": p.journal,
                    "citation_count": p.citation_count or 0,
                }
            )

        if live_scope:
            live = self._live_search(query, page=1, page_size=40, filters=filters, sort=sort)
            existing_keys = {(r.get("doi") or "").lower() or r.get("pmid") or r.get("title", "").lower() for r in results}
            for item in live.get("results") or []:
                key = (item.get("doi") or "").lower() or item.get("pmid") or (item.get("title") or "").lower()
                if key in existing_keys:
                    continue
                results.append(item)
                existing_keys.add(key)
            if scope in {"pubmed", "global", "live", "internet"}:
                results = [r for r in results if r.get("is_live") or r.get("is_external")]

        if sort == "date":
            results.sort(key=lambda r: r.get("year") or 0, reverse=True)
        elif sort == "citations":
            results.sort(key=lambda r: r.get("citation_count") or 0, reverse=True)

        total = len(results)
        start = (page - 1) * page_size
        page_results = results[start : start + page_size]
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "mode": mode,
            "results": page_results,
        }

    def _live_search(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
        filters: dict[str, Any],
        sort: str,
    ) -> dict[str, Any]:
        from app.services.literature.literature_retrieval import LiteratureRetrievalService

        source = filters.get("source")
        sources = None
        if source and source not in {"all", "global"}:
            sources = [source]
        live_sort = "newest" if sort == "date" else sort
        return LiteratureRetrievalService(self.db).search_sync(
            query=query,
            page=page,
            page_size=page_size,
            sources=sources,
            year_from=filters.get("year_from"),
            year_to=filters.get("year_to"),
            open_access=bool(filters.get("open_access")),
            full_text_availability=filters.get("full_text_availability", "all"),
            publication_type=filters.get("publication_type"),
            sort=live_sort,
            persist=True,
        )

    def similar_papers(self, paper_id: str, limit: int = 8) -> list[dict[str, Any]]:
        self.index.ensure_loaded(self.db)
        if paper_id not in self.index.paper_ids or self.index.faiss_index is None:
            return []
        idx = self.index.paper_ids.index(paper_id)
        vec = self.index.embeddings[idx : idx + 1].copy()
        faiss.normalize_L2(vec)
        scores, indices = self.index.faiss_index.search(vec, min(limit + 1, len(self.index.paper_ids)))
        out = []
        for score, i in zip(scores[0], indices[0]):
            if i < 0 or i >= len(self.index.paper_ids):
                continue
            pid = self.index.paper_ids[i]
            if pid == paper_id:
                continue
            p = self.db.query(Paper).filter(Paper.id == pid).first()
            if p:
                out.append({"paper_id": p.id, "title": p.title, "score": float(score), "year": p.publication_year})
            if len(out) >= limit:
                break
        return out

    def _bm25_search(self, query: str) -> list[tuple[str, float]]:
        if not self.index.bm25:
            return []
        tokens = query.lower().split()
        if not tokens:
            return []
        bm25_scores = self.index.bm25.get_scores(tokens)
        order = np.argsort(bm25_scores)[::-1]
        return [(self.index.paper_ids[i], float(bm25_scores[i])) for i in order if bm25_scores[i] > 0][:200]

    def _tfidf_search(self, query: str) -> list[tuple[str, float]]:
        if self.index.tfidf_matrix is None or self.index.tfidf is None:
            return []
        if not query.strip():
            return []
        try:
            q_vec = self.index.tfidf.transform([query])
            tfidf_scores = (self.index.tfidf_matrix @ q_vec.T).toarray().ravel()
        except Exception:
            return []
        order = np.argsort(tfidf_scores)[::-1]
        return [(self.index.paper_ids[i], float(tfidf_scores[i])) for i in order if tfidf_scores[i] > 0][:200]

    def _keyword_search(self, query: str) -> list[tuple[str, float]]:
        if not self.index.bm25:
            return []
        tokens = query.lower().split()
        bm25_scores = self.index.bm25.get_scores(tokens) if tokens else np.zeros(len(self.index.paper_ids))
        tfidf_scores = np.zeros(len(self.index.paper_ids))
        if self.index.tfidf_matrix is not None and self.index.tfidf is not None and query.strip():
            try:
                q_vec = self.index.tfidf.transform([query])
                tfidf_scores = (self.index.tfidf_matrix @ q_vec.T).toarray().ravel()
            except Exception:
                pass
        combined = bm25_scores + tfidf_scores
        order = np.argsort(combined)[::-1]
        return [(self.index.paper_ids[i], float(combined[i])) for i in order if combined[i] > 0][:200]

    def _semantic_search(self, query: str) -> list[tuple[str, float]]:
        if self.index.faiss_index is None:
            return []
        if not query.strip():
            return []
        q = self.index.embedder.encode_query(query).reshape(1, -1)
        faiss.normalize_L2(q)
        scores, indices = self.index.faiss_index.search(q, min(200, len(self.index.paper_ids)))
        out: list[tuple[str, float]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            out.append((self.index.paper_ids[idx], float(score)))
        return out

    def _hybrid_search(self, query: str) -> list[tuple[str, float]]:
        bm = [pid for pid, _ in self._bm25_search(query)]
        tf = [pid for pid, _ in self._tfidf_search(query)]
        sem = [pid for pid, _ in self._semantic_search(query)]
        rank_lists = [r for r in [bm, tf, sem] if r]
        if not rank_lists:
            return []
        return reciprocal_rank_fusion(rank_lists, k=settings.hybrid_rrf_k)

    def _passes_filters(self, paper: Paper, filters: dict[str, Any]) -> bool:
        year_from = filters.get("year_from")
        year_to = filters.get("year_to")
        if year_from and (paper.publication_year or 0) < int(year_from):
            return False
        if year_to and (paper.publication_year or 9999) > int(year_to):
            return False
        author = filters.get("author")
        if author:
            joined = " ".join(paper.authors or []).lower()
            if author.lower() not in joined:
                return False
        disease = filters.get("disease")
        if disease:
            blob = f"{paper.title} {paper.abstract or ''}".lower()
            if disease.lower() not in blob:
                return False
        pub_type = filters.get("publication_type")
        if pub_type and (paper.publication_type or "").lower() != pub_type.lower():
            return False
        source = filters.get("source")
        if source and (paper.source or "").lower() != source.lower():
            return False
        avail = filters.get("full_text_availability")
        if avail == "free_full_text":
            has_free = bool(paper.pmcid or (paper.is_open_access and (paper.pdf_url or paper.has_full_text)))
            if not has_free:
                return False
        elif avail == "abstract_only":
            has_free = bool(paper.pmcid or (paper.is_open_access and (paper.pdf_url or paper.has_full_text)))
            if has_free or not paper.abstract:
                return False
        return True
