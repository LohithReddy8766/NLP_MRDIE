"""Seed a small PubMed corpus for local demos."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.database.session import SessionLocal, init_db
from app.services.knowledge_graph.builder import rebuild_knowledge_graph
from app.services.literature.ingest import LiteratureIngestService
from app.services.retrieval.index_manager import IndexManager

TOPIC_QUERIES = [
    "diabetes cardiovascular complications",
    "Alzheimer disease biomarkers",
    "lung cancer early detection imaging",
    "deep learning medical image analysis limitations",
    "chest x-ray pneumonia detection",
    "histopathology tumor classification",
]


def main() -> None:
    init_db()
    db = SessionLocal()
    ingest = LiteratureIngestService(db)
    totals = {"added": 0, "updated": 0, "skipped": 0}
    for q in TOPIC_QUERIES:
        print(f"Ingesting: {q}")
        result = ingest.ingest_query(q, max_papers=25)
        for k in totals:
            totals[k] += result.get(k, 0)
    index_stats = IndexManager.get().rebuild(db)
    kg_stats = rebuild_knowledge_graph(db)
    db.close()
    print("Done.", totals, index_stats, kg_stats)


if __name__ == "__main__":
    main()
