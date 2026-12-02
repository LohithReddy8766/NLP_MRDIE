import csv
import io
import logging
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse, StreamingResponse

from app.api.deps import DbDep, SessionDep
from app.models.db_models import Bookmark, Paper, PaperSummary, PaperViewHistory, SearchHistory
from app.schemas.api import (
    AskRequest,
    BookmarkRequest,
    CompareRequest,
    GapsRequest,
    HealthResponse,
    ImageSearchRequest,
    IngestRequest,
    LiteratureAnalyzeRequest,
    SearchRequest,
)
from app.services.dashboard.stats import dashboard_stats
from app.services.knowledge_graph.builder import get_graph, rebuild_knowledge_graph
from app.services.literature.analysis import analyze_literature
from app.services.literature.ingest import LiteratureIngestService
from app.services.literature.literature_retrieval import LiteratureRetrievalService
from app.services.nlp.hierarchical_summarizer import HierarchicalSummarizer
from app.services.nlp.summarization import structured_paper_summary
from app.services.research.compare import compare_papers
from app.services.research.rag import ResearchAssistantService
from app.services.research_gaps.analyzer import analyze_gaps
from app.services.retrieval.index_manager import IndexManager
from app.services.retrieval.search import RetrievalService
from app.services.vision.clip_service import MODALITY_SUPPORT, MODEL_LIMITATIONS, get_clip_service
from app.services.vision.image_pipeline import (
    ImageValidationError,
    delete_temp_image,
    preprocess_image,
    save_temp_image,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    from app.core.config import get_settings

    s = get_settings()
    return HealthResponse(status="ok", app=s.app_name, environment=s.environment)


@router.get("/dashboard/stats")
def stats(db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    return dashboard_stats(db, session_id)


@router.post("/papers/ingest")
def ingest_papers(body: IngestRequest, db: DbDep) -> dict[str, Any]:
    try:
        result = LiteratureIngestService(db).ingest_query(body.query, body.max_papers, source=body.source)
        index_stats = IndexManager.get().rebuild(db)
        kg_stats = rebuild_knowledge_graph(db)
        return {"ingest": result, "index": index_stats, "knowledge_graph": kg_stats}
    except Exception as exc:
        logger.exception("Ingest failed")
        raise HTTPException(status_code=502, detail=f"Literature ingestion failed: {exc}") from exc


@router.post("/index/rebuild")
def rebuild_index(db: DbDep) -> dict[str, Any]:
    try:
        index_stats = IndexManager.get().rebuild(db)
        kg_stats = rebuild_knowledge_graph(db)
        return {"status": "success", "index": index_stats, "knowledge_graph": kg_stats}
    except Exception as exc:
        logger.exception("Rebuild failed")
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {exc}") from exc


@router.post("/papers/search")
def search_papers(body: SearchRequest, db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    db.add(SearchHistory(session_id=session_id, query=body.query, mode=body.mode))
    db.commit()
    filters = body.filters.model_dump(exclude_none=True) if body.filters else {}
    return RetrievalService(db).search(
        body.query,
        mode=body.mode,
        page=body.page,
        page_size=body.page_size,
        filters=filters,
        sort=body.sort,
    )


@router.get("/literature/filters")
def literature_filters() -> dict[str, Any]:
    return LiteratureRetrievalService().filters_catalog()


@router.get("/literature/search")
def literature_search(
    db: DbDep,
    session_id: SessionDep,
    q: str,
    page: int = 1,
    page_size: int = 10,
    sources: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    year_preset: str | None = None,
    publication_type: str | None = None,
    open_access: bool = False,
    full_text_availability: str = "all",
    sort: str = "relevance",
    refresh: bool = False,
) -> dict[str, Any]:
    db.add(SearchHistory(session_id=session_id, query=q, mode="live_internet"))
    db.commit()
    source_list = [s.strip() for s in sources.split(",")] if sources else None
    return LiteratureRetrievalService(db).search_sync(
        query=q,
        page=page,
        page_size=page_size,
        sources=source_list,
        year_from=year_from,
        year_to=year_to,
        year_preset=year_preset,
        publication_type=publication_type,
        open_access=open_access,
        full_text_availability=full_text_availability,
        sort=sort,
        persist=True,
        refresh=refresh,
    )


@router.get("/literature/paper/{paper_id}")
def literature_paper(paper_id: str, db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    detail = LiteratureRetrievalService(db).get_paper(paper_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Paper not found")
    db.add(PaperViewHistory(session_id=session_id, paper_id=detail["id"]))
    db.commit()
    return detail


@router.post("/literature/analyze")
def literature_analyze(body: LiteratureAnalyzeRequest, db: DbDep) -> dict[str, Any]:
    service = LiteratureRetrievalService(db)
    papers: list[dict[str, Any]] = []
    if body.paper_ids:
        for pid in body.paper_ids:
            detail = service.get_paper(pid)
            if detail:
                papers.append(detail)
    if not papers:
        live = service.search_sync(
            query=body.query,
            page=1,
            page_size=25,
            sources=body.sources,
            year_from=body.year_from,
            year_to=body.year_to,
            year_preset=body.year_preset,
            open_access=body.open_access,
            publication_type=body.publication_type,
            persist=True,
        )
        papers = live.get("results") or []
    return analyze_literature(body.query, papers)


@router.get("/papers/{paper_id}")
def get_paper(paper_id: str, db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        detail = LiteratureRetrievalService(db).get_paper(paper_id)
        if not detail:
            raise HTTPException(status_code=404, detail="Paper not found")
        db.add(PaperViewHistory(session_id=session_id, paper_id=detail["id"]))
        db.commit()
        return detail
    db.add(PaperViewHistory(session_id=session_id, paper_id=paper_id))
    db.commit()
    similar = RetrievalService(db).similar_papers(paper_id)
    analysis = {
        "key_findings": structured_paper_summary(paper.title, paper.abstract).get("sections", {}).get("main_findings"),
        "methodology": structured_paper_summary(paper.title, paper.abstract).get("sections", {}).get("methodology"),
        "limitations": structured_paper_summary(paper.title, paper.abstract).get("sections", {}).get("limitations"),
        "entity_extraction_note": "Heuristic/pattern-based NER; not a certified biomedical NER model.",
    }
    return {
        "id": paper.id,
        "title": paper.title,
        "authors": paper.authors or [],
        "abstract": paper.abstract,
        "publication_year": paper.publication_year,
        "publication_date": paper.publication_date,
        "journal": paper.journal,
        "doi": paper.doi,
        "pmid": paper.pmid,
        "pmcid": getattr(paper, "pmcid", None),
        "url": paper.url,
        "pdf_url": paper.pdf_url if getattr(paper, "is_open_access", False) else None,
        "is_open_access": bool(getattr(paper, "is_open_access", False)),
        "source": paper.source,
        "sources": getattr(paper, "sources", None) or [paper.source],
        "publication_type": paper.publication_type,
        "keywords": paper.keywords or [],
        "mesh_terms": paper.mesh_terms or [],
        "entities": paper.entities or {},
        "has_full_text": paper.has_full_text,
        "similar_papers": similar,
        "analysis": analysis,
    }


@router.get("/papers/{paper_id}/summary")
def get_paper_summary(paper_id: str, db: DbDep) -> dict[str, Any]:
    cached = db.query(PaperSummary).filter(PaperSummary.paper_id == paper_id).first()
    if not cached or not cached.summary_data:
        raise HTTPException(status_code=404, detail="No summary generated yet for this paper")
    data = dict(cached.summary_data)
    # If cached summary contains stale "not reported" placeholders, automatically re-synthesize
    sections = data.get("sections") or {}
    has_not_reported = any("not reported in the available paper text" in str(v).lower() for v in sections.values())
    if has_not_reported:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if paper:
            try:
                return HierarchicalSummarizer(db).summarize(paper, force=True)
            except Exception:
                pass
    data["is_cached"] = True
    return data


@router.post("/papers/{paper_id}/summarize")
def summarize_paper(paper_id: str, db: DbDep, force: bool = False) -> dict[str, Any]:
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper and paper_id.startswith("ext-pmid-"):
        pmid = paper_id.replace("ext-pmid-", "")
        paper = db.query(Paper).filter(Paper.pmid == pmid).first()
    if not paper:
        detail = LiteratureRetrievalService(db).get_paper(paper_id)
        if detail:
            paper = db.query(Paper).filter(Paper.id == detail.get("id")).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return HierarchicalSummarizer(db).summarize(paper, force=force)


@router.post("/research/ask")
def research_ask(body: AskRequest, db: DbDep) -> dict[str, Any]:
    return ResearchAssistantService(db).ask(body.question, mode=body.mode, top_k=body.top_k)


@router.post("/research/compare")
def research_compare(body: CompareRequest, db: DbDep) -> dict[str, Any]:
    try:
        return compare_papers(db, body.paper_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/research/gaps")
def research_gaps(body: GapsRequest, db: DbDep) -> dict[str, Any]:
    return analyze_gaps(db, topic=body.topic, k=body.k)


@router.get("/knowledge-graph")
def knowledge_graph(db: DbDep, entity_type: str | None = None, q: str | None = None) -> dict[str, Any]:
    data = get_graph(db, entity_type=entity_type, q=q)
    if not data["nodes"]:
        rebuild_knowledge_graph(db)
        data = get_graph(db, entity_type=entity_type, q=q)
    return data


@router.post("/images/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    modality: str = Form("general_biomedical"),
    research_question: str | None = Form(None),
) -> dict[str, Any]:
    if modality not in MODALITY_SUPPORT:
        raise HTTPException(status_code=400, detail="Unsupported modality")
    content = await file.read()
    path = None
    try:
        path = save_temp_image(content, file.filename or "upload.jpg")
        arr, stats = preprocess_image(path)
        clip = get_clip_service()
        embedding_dim = int(clip.embed_image(arr).shape[0])
        concepts, model_status = clip.rank_prompts(arr, modality, custom_question=research_question)
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Image analysis failed")
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {exc}") from exc
    finally:
        if path is not None:
            delete_temp_image(path)

    return {
        "modality": modality,
        "modality_support_note": MODALITY_SUPPORT[modality],
        "preprocessing_stats": stats,
        "embedding_dim": embedding_dim,
        "candidate_concepts": concepts,
        "disclaimer": "Experimental model outputs for research and educational exploration only — not medical diagnoses or clinical recommendations.",
        "model_status": model_status,
        "biomedclip_status": model_status,
        "limitations": MODEL_LIMITATIONS,
    }


@router.post("/images/search")
def image_search(body: ImageSearchRequest, db: DbDep) -> dict[str, Any]:
    valid_concepts = [c.strip() for c in body.concepts if c.strip()]
    if not valid_concepts:
        raise HTTPException(status_code=400, detail="At least one concept or keyword must be provided.")
    query = "; ".join(valid_concepts)
    return RetrievalService(db).search(query, mode=body.mode, page=body.page, page_size=body.page_size)


@router.get("/library")
def get_library(db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    bookmarks = db.query(Bookmark, Paper).join(Paper, Paper.id == Bookmark.paper_id).filter(Bookmark.session_id == session_id).all()
    collections: dict[str, list[dict[str, Any]]] = {}
    for bm, paper in bookmarks:
        collections.setdefault(bm.collection_name, []).append(
            {
                "bookmark_id": bm.id,
                "paper_id": paper.id,
                "title": paper.title,
                "notes": bm.notes,
                "authors": paper.authors,
                "year": paper.publication_year,
                "doi": paper.doi,
                "pmid": paper.pmid,
            }
        )
    return {"collections": collections}


@router.post("/library/bookmarks")
def add_bookmark(body: BookmarkRequest, db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    paper = db.query(Paper).filter(Paper.id == body.paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    existing = (
        db.query(Bookmark)
        .filter(Bookmark.session_id == session_id, Bookmark.paper_id == body.paper_id)
        .first()
    )
    if existing:
        existing.notes = body.notes
        existing.collection_name = body.collection_name
    else:
        db.add(
            Bookmark(
                session_id=session_id,
                paper_id=body.paper_id,
                notes=body.notes,
                collection_name=body.collection_name,
            )
        )
    db.commit()
    return {"status": "saved", "paper_id": body.paper_id}


@router.delete("/library/bookmarks/{paper_id}")
def delete_bookmark(paper_id: str, db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    bm = (
        db.query(Bookmark)
        .filter(Bookmark.session_id == session_id, Bookmark.paper_id == paper_id)
        .first()
    )
    if bm:
        db.delete(bm)
        db.commit()
    return {"status": "deleted", "paper_id": paper_id}


@router.get("/history")
def history(db: DbDep, session_id: SessionDep) -> dict[str, Any]:
    searches = (
        db.query(SearchHistory)
        .filter(SearchHistory.session_id == session_id)
        .order_by(SearchHistory.created_at.desc())
        .limit(50)
        .all()
    )
    views = (
        db.query(PaperViewHistory, Paper)
        .join(Paper, Paper.id == PaperViewHistory.paper_id)
        .filter(PaperViewHistory.session_id == session_id)
        .order_by(PaperViewHistory.viewed_at.desc())
        .limit(50)
        .all()
    )
    return {
        "searches": [{"query": s.query, "mode": s.mode, "at": s.created_at.isoformat()} for s in searches],
        "views": [{"paper_id": p.id, "title": p.title, "at": v.viewed_at.isoformat()} for v, p in views],
    }


@router.get("/library/export")
def export_library(db: DbDep, session_id: SessionDep, format: str = "csv") -> StreamingResponse:
    bookmarks = db.query(Bookmark, Paper).join(Paper, Paper.id == Bookmark.paper_id).filter(Bookmark.session_id == session_id).all()
    if format == "bibtex":
        lines = []
        for _, p in bookmarks:
            key = (p.pmid or p.id).replace("-", "")
            authors = " and ".join(p.authors or ["Unknown"])
            lines.append(
                f"@article{{{key},\n  title={{{p.title}}},\n  author={{{authors}}},\n  year={{{p.publication_year or ''}}},\n  doi={{{p.doi or ''}}}\n}}"
            )
        content = "\n\n".join(lines)
        return PlainTextResponse(content, media_type="application/x-bibtex")  # type: ignore[return-value]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["title", "authors", "year", "doi", "pmid", "url"])
    for _, p in bookmarks:
        writer.writerow([p.title, "; ".join(p.authors or []), p.publication_year, p.doi, p.pmid, p.url])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv")
