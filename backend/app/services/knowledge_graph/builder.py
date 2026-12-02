from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session

from app.models.db_models import KnowledgeEdge, KnowledgeEntity, Paper
from app.services.nlp.entities import entities_flat, extract_entities
from app.utils.ids import make_entity_id


def rebuild_knowledge_graph(db: Session, refresh_paper_entities: bool = True) -> dict[str, int]:
    """Rebuild the biomedical knowledge graph from indexed papers and extracted entities."""
    papers = db.query(Paper).all()

    if refresh_paper_entities:
        for p in papers:
            p.entities = extract_entities(f"{p.title}. {p.abstract or ''}")
        db.commit()

    db.query(KnowledgeEdge).delete()
    db.query(KnowledgeEntity).delete()

    entity_papers: dict[str, set[str]] = defaultdict(set)
    entity_meta: dict[str, tuple[str, str]] = {}

    for p in papers:
        flat = entities_flat(p.entities or {})
        for etype, name in flat:
            eid = make_entity_id(etype, name)
            entity_papers[eid].add(p.id)
            entity_meta[eid] = (etype, name)

    for eid, (etype, name) in entity_meta.items():
        db.add(
            KnowledgeEntity(
                id=eid,
                name=name,
                entity_type=etype,
                paper_ids=sorted(entity_papers[eid]),
            )
        )

    # co-occurrence edges within papers
    edge_acc: dict[tuple[str, str], set[str]] = defaultdict(set)
    for p in papers:
        flat = entities_flat(p.entities or {})
        seen_ids = sorted(list({make_entity_id(etype, name) for etype, name in flat}))
        for i in range(len(seen_ids)):
            for j in range(i + 1, len(seen_ids)):
                a, b = seen_ids[i], seen_ids[j]
                edge_acc[(a, b)].add(p.id)

    for (a, b), evidence in edge_acc.items():
        db.add(
            KnowledgeEdge(
                source_id=a,
                target_id=b,
                relation="co_occurrence",
                weight=float(len(evidence)),
                evidence_paper_ids=sorted(evidence),
            )
        )
    db.commit()
    return {"entities": len(entity_meta), "edges": len(edge_acc)}


def get_graph(db: Session, entity_type: str | None = None, q: str | None = None, limit: int = 150) -> dict[str, Any]:
    """Retrieve knowledge graph sub-network with 1-hop neighbor expansion for queries."""
    ent_q = db.query(KnowledgeEntity)
    if entity_type:
        ent_q = ent_q.filter(KnowledgeEntity.entity_type == entity_type)
    if q:
        ent_q = ent_q.filter(KnowledgeEntity.name.ilike(f"%{q}%"))

    if q or entity_type:
        seed_entities = ent_q.limit(80).all()
        seed_ids = {e.id for e in seed_entities}
        if not seed_ids:
            return {
                "nodes": [],
                "edges": [],
                "summary": {"total_nodes": 0, "total_edges": 0, "seed_count": 0, "density": 0.0},
            }

        # 1-hop neighbor expansion: find connected edges
        neighbor_edges = (
            db.query(KnowledgeEdge)
            .filter(
                (KnowledgeEdge.source_id.in_(seed_ids)) | (KnowledgeEdge.target_id.in_(seed_ids))
            )
            .order_by(KnowledgeEdge.weight.desc())
            .limit(limit)
            .all()
        )

        connected_ids = set(seed_ids)
        for ed in neighbor_edges:
            connected_ids.add(ed.source_id)
            connected_ids.add(ed.target_id)

        all_entities = (
            db.query(KnowledgeEntity)
            .filter(KnowledgeEntity.id.in_(connected_ids))
            .all()
        )
        all_ids = {e.id for e in all_entities}

        all_edges = (
            db.query(KnowledgeEdge)
            .filter(
                KnowledgeEdge.source_id.in_(all_ids),
                KnowledgeEdge.target_id.in_(all_ids),
            )
            .order_by(KnowledgeEdge.weight.desc())
            .limit(limit * 2)
            .all()
        )
        entities = all_entities
        edges = all_edges
    else:
        # Default view: top entities by literature occurrence count
        all_entities = db.query(KnowledgeEntity).all()
        sorted_entities = sorted(all_entities, key=lambda e: len(e.paper_ids or []), reverse=True)[:100]
        ids = {e.id for e in sorted_entities}
        edges = (
            db.query(KnowledgeEdge)
            .filter(KnowledgeEdge.source_id.in_(ids), KnowledgeEdge.target_id.in_(ids))
            .order_by(KnowledgeEdge.weight.desc())
            .limit(limit * 2)
            .all()
        )
        entities = sorted_entities

    nodes = [
        {
            "id": e.id,
            "label": e.name,
            "type": e.entity_type,
            "paper_ids": e.paper_ids or [],
            "relationship_note": "Extracted biomedical concept via pattern-based NER; statistical co-occurrence.",
        }
        for e in entities
    ]
    edges_out = [
        {
            "source": ed.source_id,
            "target": ed.target_id,
            "relation": ed.relation,
            "weight": ed.weight,
            "evidence_paper_ids": ed.evidence_paper_ids or [],
        }
        for ed in edges
    ]

    total_n = len(nodes)
    total_e = len(edges_out)
    density = round(2.0 * total_e / (total_n * (total_n - 1)), 4) if total_n > 1 else 0.0

    return {
        "nodes": nodes,
        "edges": edges_out,
        "summary": {
            "total_nodes": total_n,
            "total_edges": total_e,
            "density": density,
        },
    }
