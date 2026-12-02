"""Run retrieval metrics on a small labeled query set."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.database.session import SessionLocal
from app.services.retrieval.search import RetrievalService

# Manually labeled relevance (paper title substrings) for demo corpus queries.
EVAL_SET = [
    {
        "query": "diabetes cardiovascular complications",
        "relevant_title_contains": ["diabetes", "cardiovascular"],
    },
    {
        "query": "Alzheimer biomarkers",
        "relevant_title_contains": ["alzheimer", "biomarker"],
    },
]


def precision_at_k(retrieved_titles: list[str], relevant_flags: list[bool], k: int) -> float:
    top = relevant_flags[:k]
    if not top:
        return 0.0
    return sum(1 for x in top if x) / len(top)


def main() -> None:
    db = SessionLocal()
    svc = RetrievalService(db)
    report = []
    for item in EVAL_SET:
        hits = svc.search(item["query"], mode="hybrid", page=1, page_size=20)
        titles = [h["title"].lower() for h in hits["results"]]
        rel = []
        for t in titles:
            rel.append(any(k in t for k in item["relevant_title_contains"]))
        p5 = precision_at_k(titles, rel, 5)
        report.append({"query": item["query"], "precision@5": p5, "retrieved": len(titles)})
    db.close()
    out = ROOT / "data" / "evaluation_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
