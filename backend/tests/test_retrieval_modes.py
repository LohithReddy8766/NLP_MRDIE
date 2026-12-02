from fastapi.testclient import TestClient

from app.database.session import Base, SessionLocal, engine, init_db
from app.main import app
from app.models.db_models import Paper
from app.services.retrieval.index_manager import IndexManager
from app.services.retrieval.search import RetrievalService

client = TestClient(app)


def setup_module():
    init_db()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(Paper).filter(Paper.id == "retrieval-test-1").count() == 0:
        db.add(
            Paper(
                id="retrieval-test-1",
                title="Cardiovascular Risk in Diabetic Patients",
                title_normalized="cardiovascular risk in diabetic patients",
                abstract="A detailed study on diabetic cardiomyopathy and myocardial infarction risk.",
                authors=["Jane Doe", "John Smith"],
                publication_year=2022,
                source="pubmed",
                entities={"diseases": ["diabetes", "cardiomyopathy"]},
                citation_count=55,
            )
        )
        db.add(
            Paper(
                id="retrieval-test-2",
                title="Glioblastoma Immunotherapy and Checkpoint Inhibition",
                title_normalized="glioblastoma immunotherapy and checkpoint inhibition",
                abstract="Overcoming resistance in recurrent glioblastoma through PD-1 and CTLA-4 blockers.",
                authors=["Alice Brown"],
                publication_year=2024,
                source="europe_pmc",
                entities={"diseases": ["glioblastoma"]},
                citation_count=12,
            )
        )
        db.commit()
    # Rebuild index to include test papers
    IndexManager.get().rebuild(db)
    db.close()


def test_retrieval_service_direct_bm25():
    db = SessionLocal()
    service = RetrievalService(db)
    res = service.search("cardiovascular diabetic", mode="bm25")
    db.close()
    assert res["mode"] == "bm25"
    assert res["total"] >= 1
    assert any("cardiovascular" in r["title"].lower() or "diabetic" in r["title"].lower() for r in res["results"])


def test_retrieval_service_direct_tfidf():
    db = SessionLocal()
    service = RetrievalService(db)
    res = service.search("cardiovascular diabetic", mode="tfidf")
    db.close()
    assert res["mode"] == "tfidf"
    assert res["total"] >= 1
    assert res["results"][0]["score"] > 0


def test_retrieval_service_direct_semantic():
    db = SessionLocal()
    service = RetrievalService(db)
    res = service.search("heart complications from high blood sugar", mode="semantic")
    db.close()
    assert res["mode"] == "semantic"
    assert res["total"] >= 1


def test_retrieval_service_direct_hybrid():
    db = SessionLocal()
    service = RetrievalService(db)
    res = service.search("glioblastoma immunotherapy resistance", mode="hybrid")
    db.close()
    assert res["mode"] == "hybrid"
    assert res["total"] >= 1
    assert any("glioblastoma" in r["title"].lower() for r in res["results"])


def test_search_api_modes():
    modes = ["bm25", "tfidf", "semantic", "keyword", "hybrid"]
    for mode in modes:
        resp = client.post(
            "/api/papers/search",
            json={"query": "cardiovascular diabetic", "mode": mode, "page": 1, "page_size": 5},
        )
        assert resp.status_code == 200, f"Failed for mode {mode}: {resp.text}"
        data = resp.json()
        assert data["mode"] == mode
        assert "results" in data
        assert "total" in data


def test_search_api_filters_and_sort():
    resp = client.post(
        "/api/papers/search",
        json={
            "query": "cardiovascular glioblastoma",
            "mode": "hybrid",
            "filters": {"year_from": 2023},
            "sort": "date",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    for item in data["results"]:
        assert item["year"] >= 2023
