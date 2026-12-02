from sqlalchemy import func

from app.database.session import Base, SessionLocal, engine
from app.models.db_models import Paper
from app.services.literature.ingest import LiteratureIngestService
from app.services.literature.normalize import dedupe_key, normalize_record


def test_dedupe_key_pmid():
    assert dedupe_key({"pmid": "123"}) == "pmid:123"


def test_dedupe_key_doi():
    assert dedupe_key({"doi": "10.1016/J.JACC.2020"}) == "doi:10.1016/j.jacc.2020"


def test_dedupe_key_title_fallback():
    assert dedupe_key({"title": "A Novel Discovery!"}) == "title:a novel discovery"
    assert dedupe_key({}) is None


def test_normalize_record_assigns_id():
    rec = normalize_record({"pmid": "999", "title": "Sample Paper", "abstract": "Test"})
    assert rec["id"] == "pmid-999"
    assert rec["title_normalized"] == "sample paper"


def test_ingest_service_deduplication_and_update():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    test_doi = "10.1016/j.dedupe.test.2024"
    db.query(Paper).filter(
        (Paper.pmid == "8888001") | (func.lower(Paper.doi) == test_doi.lower())
    ).delete()
    db.commit()

    service = LiteratureIngestService(db)

    # First record from PubMed with UPPERCASE DOI
    record1 = {
        "pmid": "8888001",
        "doi": test_doi.upper(),
        "title": "Initial Clinical Trial on Immunotherapy",
        "abstract": "Short initial abstract.",
        "authors": ["Dr. Smith"],
        "source": "pubmed",
    }
    res1 = service.ingest_records([record1])
    assert res1["added"] == 1
    assert res1["updated"] == 0

    # Second record from Europe PMC with lowercase DOI and richer abstract
    record2 = {
        "pmid": "8888001",
        "doi": test_doi.lower(),
        "title": "Initial Clinical Trial on Immunotherapy",
        "abstract": "Much longer comprehensive updated abstract with complete trial outcomes and metrics.",
        "authors": ["Dr. Smith", "Dr. Johnson"],
        "source": "europe_pmc",
    }
    res2 = service.ingest_records([record2])
    assert res2["added"] == 0
    assert res2["updated"] == 1
    assert res2["skipped"] == 0

    # Third identical record in the same batch -> should update existing
    res3 = service.ingest_records([record2])
    assert res3["added"] == 0
    assert res3["updated"] == 1

    # Verify database state has exactly 1 paper with the updated longer abstract and both authors
    paper = db.query(Paper).filter(Paper.pmid == "8888001").first()
    assert paper is not None
    assert "Much longer comprehensive" in (paper.abstract or "")
    assert len(paper.authors or []) == 2

    # Clean up test row
    db.delete(paper)
    db.commit()
    db.close()
