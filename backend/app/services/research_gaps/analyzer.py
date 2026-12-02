from collections import Counter
import logging
import re
from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from app.models.db_models import KnowledgeEdge, KnowledgeEntity, Paper
from app.services.nlp.entities import entities_flat

logger = logging.getLogger(__name__)


def analyze_gaps(db: Session, topic: str | None = None, k: int = 5) -> dict[str, Any]:
    """Analyze research gaps, thematic clusters, under-represented topics, and conflicting evidence."""
    papers = db.query(Paper).all()
    t_clean = topic.strip().lower() if topic else None

    if t_clean:
        tokens = [
            w for w in re.findall(r"[a-zA-Z0-9]+", t_clean)
            if len(w) > 2 and w not in {"for", "and", "the", "with", "from", "in", "on", "of", "to", "into", "over", "between"}
        ]

        scored_papers: list[tuple[float, Paper]] = []
        for p in papers:
            text = f"{p.title} {p.abstract or ''}".lower()
            score = 0.0
            if t_clean in text:
                score += 15.0
            for tok in tokens:
                if tok in p.title.lower():
                    score += 4.0
                elif tok in text:
                    score += 1.5
            if score > 0:
                scored_papers.append((score, p))

        scored_papers.sort(key=lambda x: x[0], reverse=True)
        matching_papers = [p for _, p in scored_papers]

        if len(matching_papers) < 8:
            try:
                from app.services.literature.literature_retrieval import LiteratureRetrievalService

                live = LiteratureRetrievalService(db).search_sync(
                    query=topic,
                    page=1,
                    page_size=40,
                    persist=True,
                    sort="relevance",
                )
                live_ids = [r.get("paper_id") for r in live.get("results") or [] if r.get("paper_id")]
                if live_ids:
                    live_papers = db.query(Paper).filter(Paper.id.in_(live_ids)).all()
                    seen = {p.id for p in matching_papers}
                    matching_papers = matching_papers + [p for p in live_papers if p.id not in seen]
            except Exception as exc:
                logger.info("Live literature enrichment offline or bypassed: %s", exc)

        if matching_papers:
            papers = matching_papers[:60]
        elif t_clean:
            papers = []

    corpus_size = len(papers)
    disclaimer = (
        f"Synthesized research gaps and evidence clusters across {corpus_size} biomedical publications "
        "retrieved from live academic databases and any locally indexed records. "
        "Findings are extractive and limited to available titles/abstracts — not a claim of exhaustive global coverage."
    )

    if corpus_size == 0:
        if t_clean:
            try:
                from app.services.literature.literature_retrieval import LiteratureRetrievalService

                live = LiteratureRetrievalService(db).search_sync(
                    query=topic or "",
                    page=1,
                    page_size=30,
                    persist=True,
                )
                live_ids = [r.get("paper_id") for r in live.get("results") or [] if r.get("paper_id")]
                if live_ids:
                    papers = db.query(Paper).filter(Paper.id.in_(live_ids)).all()
                    corpus_size = len(papers)
                    docs_ready = corpus_size > 0
                else:
                    docs_ready = False
            except Exception as exc:
                logger.info("Gap analysis live fetch failed: %s", exc)
                docs_ready = False
        else:
            docs_ready = False
        if not docs_ready or corpus_size == 0:
            return {
                "corpus_size": 0,
                "themes": [],
                "underrepresented_topics": [],
                "limited_evidence_questions": [],
                "conflicts": [],
                "suggested_questions": [],
                "disclaimer": "No papers were retrieved for this topic from live databases or the local index.",
            }

    docs = [f"{p.title}. {p.abstract or ''}" for p in papers]
    vectorizer = TfidfVectorizer(max_features=2500, stop_words="english", ngram_range=(1, 2))
    X = vectorizer.fit_transform(docs)
    terms = vectorizer.get_feature_names_out()

    actual_k = min(k, max(1, corpus_size))
    if actual_k > 1:
        km = KMeans(n_clusters=actual_k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        cluster_counts = Counter(labels)
        centers = km.cluster_centers_
    else:
        labels = np.zeros(corpus_size, dtype=int)
        cluster_counts = Counter({0: corpus_size})
        centers = np.array([X.mean(axis=0).A1])

    themes: list[dict[str, Any]] = []
    for cluster_id in range(actual_k):
        idx = np.where(labels == cluster_id)[0]
        if len(idx) == 0:
            continue
        center = centers[cluster_id]
        top_term_idx = center.argsort()[::-1][:8]
        keywords = [terms[i] for i in top_term_idx if terms[i] not in {"et", "al", "study", "using", "based", "results", "patients", "clinical"}]
        if not keywords:
            keywords = [terms[i] for i in top_term_idx[:4]]

        cluster_papers = [papers[i] for i in idx]
        themes.append(
            {
                "theme_id": cluster_id,
                "keywords": keywords[:6],
                "paper_count": int(cluster_counts[cluster_id]),
                "supporting_paper_ids": [p.id for p in cluster_papers[:10]],
                "top_papers": [{"id": p.id, "title": p.title} for p in cluster_papers[:3]],
            }
        )

    # 1. Underrepresented topics from clusters
    underrepresented = sorted(themes, key=lambda t: t["paper_count"])[:3]
    limited_evidence: list[dict[str, Any]] = []
    for u in underrepresented:
        if u["keywords"]:
            primary_kw = u["keywords"][0]
            sec_kw = f" & {u['keywords'][1]}" if len(u["keywords"]) > 1 else ""
            limited_evidence.append(
                {
                    "question": f"What clinical or experimental evidence supports '{primary_kw}{sec_kw}'?",
                    "context": f"Represented in {u['paper_count']} analyzed publication(s) with sparse comparative clinical trials.",
                    "paper_count": u["paper_count"],
                    "supporting_paper_ids": u["supporting_paper_ids"],
                }
            )

    # 2. Disconnected biomedical entity gaps (e.g. disease with sparse/no drug connections)
    drug_ids = {
        row[0]
        for row in db.query(KnowledgeEntity.id)
        .filter(KnowledgeEntity.entity_type == "drug")
        .all()
    }
    disease_entities = (
        db.query(KnowledgeEntity)
        .filter(KnowledgeEntity.entity_type == "disease")
        .limit(30)
        .all()
    )
    for de in disease_entities:
        has_edges = (
            db.query(KnowledgeEdge)
            .filter(
                (KnowledgeEdge.source_id == de.id) | (KnowledgeEdge.target_id == de.id),
            )
            .all()
        )
        connected_drugs = [
            ed for ed in has_edges
            if (ed.source_id in drug_ids or ed.target_id in drug_ids)
        ]
        if len(connected_drugs) == 0 and len(de.paper_ids or []) >= 1:
            matching_ids = [pid for pid in (de.paper_ids or []) if any(p.id == pid for p in papers)]
            if matching_ids:
                limited_evidence.append(
                    {
                        "question": f"Therapeutic gap: Which pharmacological interventions are under-investigated for {de.name}?",
                        "context": f"'{de.name}' has no direct co-occurring drug relationships recorded in the literature index.",
                        "paper_count": len(matching_ids),
                        "supporting_paper_ids": matching_ids[:5],
                    }
                )
        if len(limited_evidence) >= 6:
            break

    # 3. Detect potential divergent or conflicting evidence
    pos_terms = ["significant improvement", "favorable", "effective", "efficacy", "superior", "beneficial", "improved survival"]
    neg_terms = ["no significant difference", "failure", "resistance", "adverse", "relapse", "ineffective", "limited efficacy", "poor prognosis"]

    conflicts: list[dict[str, Any]] = []
    for theme in themes[:4]:
        for kw in theme["keywords"][:2]:
            pos_papers: list[Paper] = []
            neg_papers: list[Paper] = []
            for p in papers:
                ab_low = (p.abstract or "").lower()
                if kw in ab_low:
                    if any(pt in ab_low for pt in pos_terms):
                        pos_papers.append(p)
                    elif any(nt in ab_low for nt in neg_terms):
                        neg_papers.append(p)

            if pos_papers and neg_papers:
                conflicts.append(
                    {
                        "topic": kw.title(),
                        "positive_paper_ids": [p.id for p in pos_papers[:5]],
                        "critical_paper_ids": [p.id for p in neg_papers[:5]],
                        "note": (
                            f"Contrasting outcomes detected for '{kw}': {len(pos_papers)} publication(s) report favorable "
                            f"or improved outcomes, while {len(neg_papers)} cite resistance, limitations, or lack of significance."
                        ),
                    }
                )
                break

    # 4. Synthesized suggested questions
    suggested: list[str] = []
    for u in underrepresented:
        if u.get("keywords"):
            kw = u["keywords"][0]
            suggested.append(f"How can clinical investigation into '{kw}' be expanded given current sparse findings?")
    for c in conflicts[:2]:
        suggested.append(f"What accounts for the divergent findings observed in studies evaluating '{c['topic']}'?")
    if not suggested:
        suggested = [
            "Which disease biomarkers demonstrate reproducible sensitivity across distinct patient cohorts?",
            "How do therapeutic responses vary between early-stage and advanced clinical presentations?",
        ]

    return {
        "corpus_size": corpus_size,
        "themes": themes,
        "underrepresented_topics": underrepresented,
        "limited_evidence_questions": limited_evidence,
        "conflicts": conflicts,
        "suggested_questions": suggested,
        "disclaimer": disclaimer,
    }
