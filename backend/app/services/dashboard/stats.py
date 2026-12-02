from collections import Counter
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.db_models import Bookmark, KnowledgeEntity, Paper, PaperViewHistory, SearchHistory


def dashboard_stats(db: Session, session_id: str) -> dict[str, Any]:
    total_papers = db.query(Paper).count()
    entity_count = db.query(KnowledgeEntity).count()
    if entity_count == 0:
        # fallback count from paper entities
        papers = db.query(Paper.entities).all()
        names = set()
        for (ent,) in papers:
            if not ent:
                continue
            for vals in ent.values():
                for v in vals or []:
                    names.add(str(v).lower())
        entity_count = len(names)

    saved = db.query(Bookmark).filter(Bookmark.session_id == session_id).count()
    recent_searches = (
        db.query(SearchHistory)
        .filter(SearchHistory.session_id == session_id)
        .order_by(SearchHistory.created_at.desc())
        .limit(8)
        .all()
    )
    recent_views = (
        db.query(PaperViewHistory, Paper)
        .join(Paper, Paper.id == PaperViewHistory.paper_id)
        .filter(PaperViewHistory.session_id == session_id)
        .order_by(PaperViewHistory.viewed_at.desc())
        .limit(8)
        .all()
    )

    # popular topics from MeSH / entities
    mesh_counter: Counter[str] = Counter()
    disease_counter: Counter[str] = Counter()
    year_counter: Counter[int] = Counter()
    for p in db.query(Paper).all():
        for m in p.mesh_terms or []:
            mesh_counter[m] += 1
        for d in (p.entities or {}).get("diseases") or []:
            disease_counter[d] += 1
        if p.publication_year:
            year_counter[p.publication_year] += 1

    popular = [
        {"topic": k, "count": v}
        for k, v in (disease_counter.most_common(8) or mesh_counter.most_common(8))
    ]
    trends = [{"year": y, "count": c} for y, c in sorted(year_counter.items())]

    return {
        "total_papers": total_papers,
        "indexed_concepts": entity_count,
        "saved_papers": saved,
        "recent_searches": [{"query": s.query, "mode": s.mode, "at": s.created_at.isoformat()} for s in recent_searches],
        "recently_viewed": [
            {"paper_id": paper.id, "title": paper.title, "viewed_at": view.viewed_at.isoformat()}
            for view, paper in recent_views
        ],
        "popular_topics": popular,
        "publication_trends": trends,
    }
