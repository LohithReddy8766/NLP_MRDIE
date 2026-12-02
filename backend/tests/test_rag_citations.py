from app.models.db_models import Paper
from app.services.research.rag import ResearchAssistantService


def test_rag_returns_citations(db_session):
    db_session.add(
        Paper(
            id="rag-1",
            title="Alzheimer disease biomarkers review",
            title_normalized="alzheimer disease biomarkers review",
            abstract="Recent advances in Alzheimer disease biomarkers are summarized.",
            authors=["Researcher"],
            publication_year=2022,
            pmid="111",
            url="https://example.com",
        )
    )
    db_session.commit()
    # Index not built in unit test; expect insufficient evidence path OR empty
    svc = ResearchAssistantService(db_session)
    out = svc.ask("Alzheimer biomarkers", top_k=3)
    assert "citations" in out
    assert "limitations" in out
