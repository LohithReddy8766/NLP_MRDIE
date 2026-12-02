import pytest
from fastapi.testclient import TestClient

from app.database.session import Base, SessionLocal, engine
from app.main import app
from app.models.db_models import Paper
from app.services.knowledge_graph.builder import get_graph, rebuild_knowledge_graph
from app.services.nlp.entities import entities_flat, extract_entities, normalize_entity_name
from app.services.nlp.summarization import extractive_summary, structured_paper_summary
from app.services.research.compare import compare_papers
from app.services.research.rag import ResearchAssistantService
from app.services.research_gaps.analyzer import analyze_gaps
from app.services.retrieval.index_manager import IndexManager

client = TestClient(app)


@pytest.fixture(scope="module")
def setup_test_papers():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed two consistent papers if missing
        p1 = db.query(Paper).filter(Paper.id == "intel-test-1").first()
        if not p1:
            p1 = Paper(
                id="intel-test-1",
                title="Metformin and cardiovascular outcomes in type 2 diabetes mellitus",
                title_normalized="metformin and cardiovascular outcomes in type 2 diabetes mellitus",
                abstract=(
                    "Objective: To evaluate metformin efficacy in type 2 diabetes with cardiovascular risk. "
                    "Methods: A randomized double-blind clinical trial of 500 patients was conducted. "
                    "Results: Metformin demonstrated significant improvement in cardiovascular mortality (p < 0.01). "
                    "Conclusion: Metformin reduces cardiovascular complications."
                ),
                authors=["Alice Smith", "Bob Jones"],
                publication_year=2023,
                source="pubmed",
                doi="10.1001/intel.2023.01",
                pmid="9900001",
            )
            db.add(p1)

        p2 = db.query(Paper).filter(Paper.id == "intel-test-2").first()
        if not p2:
            p2 = Paper(
                id="intel-test-2",
                title="Pembrolizumab immunotherapy resistance in recurrent glioblastoma",
                title_normalized="pembrolizumab immunotherapy resistance in recurrent glioblastoma",
                abstract=(
                    "Objective: To investigate mechanisms of pembrolizumab resistance in glioblastoma multiforme. "
                    "Methods: Cohort study of 120 patients evaluated using MRI and histopathology. "
                    "Results: Rapid relapse and therapeutic failure were observed with no significant difference in overall survival. "
                    "Limitations: Small cohort size and retrospective analysis limit generalizability."
                ),
                authors=["Carol White", "David Green"],
                publication_year=2024,
                source="europe_pmc",
                doi="10.1001/intel.2024.02",
                pmid="9900002",
            )
            db.add(p2)

        db.commit()
        IndexManager.get().rebuild(db)
        rebuild_knowledge_graph(db)
        yield
    finally:
        db.close()


def test_biomedical_entity_extraction():
    sample_text = (
        "Patients with Type 2 Diabetes and glioblastoma were treated with Metformin, Pembrolizumab, and Temozolomide. "
        "Genetic screening revealed EGFR mutations and TP53 alterations. Brain MRI and Chest X-ray were performed "
        "to evaluate apoptosis and angiogenesis."
    )
    entities = extract_entities(sample_text)

    # Validate categories
    assert "Type 2 Diabetes" in entities["diseases"] or any("diabetes" in d.lower() for d in entities["diseases"])
    assert any("glioblastoma" in d.lower() for d in entities["diseases"])
    assert "EGFR" in entities["genes"]
    assert "TP53" in entities["genes"]
    assert any("metformin" in d.lower() for d in entities["drugs"])
    assert any("pembrolizumab" in d.lower() for d in entities["drugs"])
    assert any("mri" in diag.lower() for diag in entities["diagnostics"])
    assert any("apoptosis" in p.lower() for p in entities["processes"])

    # Normalization tests
    assert normalize_entity_name("type 2 diabetes") == "Type 2 Diabetes"
    assert normalize_entity_name("mri") == "MRI"
    assert normalize_entity_name("chest x-ray") == "Chest X-ray"

    # Flattening test
    flat = entities_flat(entities)
    assert len(flat) > 0
    types = {etype for etype, name in flat}
    assert "disease" in types
    assert "drug" in types
    assert "gene" in types


def test_extractive_summary_and_missing_information():
    abstract = (
        "Objective: To examine EGFR inhibitors in non-small cell lung cancer. "
        "Methods: In vitro cell cultures and mouse models were evaluated. "
        "Results: Apoptosis was induced significantly (p < 0.05). "
        "Conclusion: EGFR targeting is effective."
    )
    summary = structured_paper_summary("EGFR Inhibitor Study", abstract)

    assert summary["is_abstract_based"] is True
    assert "EGFR" in summary["sections"]["objective"]
    assert "Apoptosis" in summary["sections"]["main_findings"]
    # Limitations were not in the abstract; must be explicitly marked as missing
    assert "[Not explicitly reported in abstract]" in summary["sections"]["limitations"]
    assert summary["missing_information"] is not None
    assert len(summary["missing_information"]) > 0


def test_source_grounded_rag_with_verifiable_citations(setup_test_papers):
    db = SessionLocal()
    try:
        svc = ResearchAssistantService(db)
        res = svc.ask("Metformin in type 2 diabetes", mode="keyword", top_k=5)

        assert res["provider"] == "extractive_rag"
        assert len(res["citations"]) > 0

        # Verify that all citations exist in the database
        for cit in res["citations"]:
            assert cit["marker"].startswith("[") and cit["marker"].endswith("]")
            paper = db.query(Paper).filter(Paper.id == cit["paper_id"]).first()
            assert paper is not None, f"Cited paper {cit['paper_id']} must exist in database"
            assert cit["title"] == paper.title
            assert cit["year"] == paper.publication_year

        # Verify that each citation marker appears in the answer text
        for cit in res["citations"]:
            assert cit["marker"] in res["answer"], f"Marker {cit['marker']} must appear in answer text"

        # Verify missing information list is present
        assert "missing_information" in res
        assert isinstance(res["missing_information"], list)
        assert len(res["interpretations"]) > 0
    finally:
        db.close()


def test_rag_refuses_to_hallucinate_on_out_of_domain_query(setup_test_papers):
    db = SessionLocal()
    try:
        svc = ResearchAssistantService(db)
        # Nonsense/out-of-domain query
        res = svc.ask("extraterrestrial warp drive interstellar propulsion", mode="keyword")

        # Must not fabricate citations or facts
        assert res["citations"] == []
        assert "Insufficient indexed evidence" in res["answer"]
        assert len(res["missing_information"]) > 0
        assert any("local index" in m.lower() or "not found" in m.lower() for m in res["missing_information"])
    finally:
        db.close()


def test_paper_comparison_validation_and_missing_data(setup_test_papers):
    db = SessionLocal()
    try:
        # 1. Fewer than 2 papers -> rejected
        with pytest.raises(ValueError, match="between 2 and 5"):
            compare_papers(db, ["intel-test-1"])

        # 2. More than 5 papers -> rejected
        with pytest.raises(ValueError, match="between 2 and 5"):
            compare_papers(db, ["p1", "p2", "p3", "p4", "p5", "p6"])

        # 3. Non-existent paper ID -> rejected
        with pytest.raises(ValueError, match="not found in the index"):
            compare_papers(db, ["intel-test-1", "non-existent-id-999"])

        # 4. Valid comparison across 2 papers
        result = compare_papers(db, ["intel-test-1", "intel-test-2"])

        assert len(result["rows"]) == 2
        r1 = next(r for r in result["rows"] if r["paper_id"] == "intel-test-1")
        r2 = next(r for r in result["rows"] if r["paper_id"] == "intel-test-2")

        # Verify quantitative sample size extraction
        assert "500" in r1["dataset_sample_size"]
        assert "120" in r2["dataset_sample_size"]

        # Verify evaluation metrics extraction
        assert "p < 0.01" in r1["evaluation_metrics"] or "0.01" in r1["evaluation_metrics"]

        # Verify missing information is explicitly labeled
        assert "[Limitations not reported in abstract]" in r1["limitations"]
        assert "limit generalizability" in r2["limitations"].lower()

        # Synthesis
        assert "synthesis" in result
        assert "agreements" in result["synthesis"]
        assert "disagreements" in result["synthesis"]
        assert "missing_information_summary" in result["synthesis"]
        assert "disclaimer" in result
    finally:
        db.close()


def test_knowledge_graph_neighbor_expansion(setup_test_papers):
    db = SessionLocal()
    try:
        # Query graph for "metformin"
        graph = get_graph(db, q="metformin")

        assert len(graph["nodes"]) > 0
        assert "edges" in graph
        assert "summary" in graph

        # Check that metformin node exists and connects to its 1-hop neighbors
        node_labels = [n["label"].lower() for n in graph["nodes"]]
        assert any("metformin" in label for label in node_labels)

        # Check edge verification: every edge links valid entities and cites real papers
        for edge in graph["edges"]:
            assert "source" in edge
            assert "target" in edge
            assert len(edge["evidence_paper_ids"]) > 0
            for pid in edge["evidence_paper_ids"]:
                paper = db.query(Paper).filter(Paper.id == pid).first()
                assert paper is not None, f"Edge evidence paper {pid} must exist in database"

        # Check empty search returns clean structure without crashing
        empty_graph = get_graph(db, q="nonexistentconcept123xyz")
        assert empty_graph["nodes"] == []
        assert empty_graph["edges"] == []
        assert empty_graph["summary"]["total_nodes"] == 0
    finally:
        db.close()


def test_research_gap_analysis(setup_test_papers):
    db = SessionLocal()
    try:
        gaps = analyze_gaps(db)

        assert gaps["corpus_size"] >= 2
        assert len(gaps["themes"]) > 0
        assert len(gaps["limited_evidence_questions"]) > 0
        assert len(gaps["suggested_questions"]) > 0
        assert "disclaimer" in gaps
        assert str(gaps["corpus_size"]) in gaps["disclaimer"]

        # Check theme structure
        theme = gaps["themes"][0]
        assert "keywords" in theme
        assert "paper_count" in theme
        assert "top_papers" in theme
        assert "supporting_paper_ids" in theme

        # Verify supporting paper IDs point to real papers
        for pid in theme["supporting_paper_ids"][:3]:
            paper = db.query(Paper).filter(Paper.id == pid).first()
            assert paper is not None, f"Theme supporting paper {pid} must exist in database"

        # Check limited evidence questions
        for item in gaps["limited_evidence_questions"][:3]:
            assert "question" in item
            assert "context" in item
            assert len(item["supporting_paper_ids"]) > 0
    finally:
        db.close()


def test_research_api_endpoints_integration(setup_test_papers):
    # 1. RAG ask endpoint
    ask_resp = client.post("/api/research/ask", json={"question": "Metformin and diabetes mortality", "mode": "keyword"})
    assert ask_resp.status_code == 200
    ask_data = ask_resp.json()
    assert "answer" in ask_data
    assert "citations" in ask_data
    assert "missing_information" in ask_data

    # 2. Compare endpoint
    comp_resp = client.post("/api/research/compare", json={"paper_ids": ["intel-test-1", "intel-test-2"]})
    assert comp_resp.status_code == 200
    comp_data = comp_resp.json()
    assert len(comp_data["rows"]) == 2
    assert "synthesis" in comp_data

    # 3. Compare rejection endpoint
    bad_comp = client.post("/api/research/compare", json={"paper_ids": ["intel-test-1"]})
    assert bad_comp.status_code == 422 or bad_comp.status_code == 400

    # 4. Gaps endpoint
    gaps_resp = client.post("/api/research/gaps", json={})
    assert gaps_resp.status_code == 200
    gaps_data = gaps_resp.json()
    assert "themes" in gaps_data
    assert "suggested_questions" in gaps_data

    # 5. Knowledge graph endpoint
    kg_resp = client.get("/api/knowledge-graph?q=metformin")
    assert kg_resp.status_code == 200
    kg_data = kg_resp.json()
    assert len(kg_data["nodes"]) > 0
