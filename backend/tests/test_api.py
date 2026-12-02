from fastapi.testclient import TestClient

from app.database.session import Base, SessionLocal, engine, init_db
from app.main import app
from app.models.db_models import Paper

client = TestClient(app)


def setup_module():
    init_db()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(Paper).count() == 0:
        db.add(
            Paper(
                id="test-1",
                title="Diabetes and cardiovascular complications in adults",
                title_normalized="diabetes and cardiovascular complications in adults",
                abstract="This study investigates diabetes and cardiovascular complications.",
                authors=["A Author"],
                publication_year=2023,
                source="pubmed",
                entities={"diseases": ["diabetes"]},
            )
        )
        db.commit()
    db.close()


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_literature_filters_endpoint():
    resp = client.get("/api/literature/filters")
    assert resp.status_code == 200
    data = resp.json()
    assert "pubmed" in data["sources"]
    assert "semantic_scholar" in data["sources"]
    assert any(s["id"] == "relevance" for s in data["sort"])


def test_search_validation():
    resp = client.post("/api/papers/search", json={"query": ""})
    assert resp.status_code == 422


def test_bookmarks_and_export():
    headers = {"X-Session-Id": "test-session-123"}
    # Add bookmark
    resp = client.post(
        "/api/library/bookmarks",
        json={"paper_id": "test-1", "notes": "Test notes", "collection_name": "Testing"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "saved"

    # Get library
    resp = client.get("/api/library", headers=headers)
    assert resp.status_code == 200
    collections = resp.json()["collections"]
    assert "Testing" in collections
    assert len(collections["Testing"]) == 1
    assert collections["Testing"][0]["paper_id"] == "test-1"

    # Export CSV
    resp = client.get("/api/library/export?format=csv", headers=headers)
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["content-type"]
    assert "Diabetes" in resp.text

    # Export BibTeX
    resp = client.get("/api/library/export?format=bibtex", headers=headers)
    assert resp.status_code == 200
    assert "@article{" in resp.text

    # Delete bookmark
    resp = client.delete("/api/library/bookmarks/test-1", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"

    # Verify deleted
    resp = client.get("/api/library", headers=headers)
    assert len(resp.json()["collections"]) == 0


def test_rebuild_index():
    resp = client.post("/api/index/rebuild")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert "index" in data
    assert "knowledge_graph" in data
