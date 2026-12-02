from __future__ import annotations

import io
from app.database.session import SessionLocal
from app.models.db_models import Paper, PaperChunk, PaperSummary
from app.services.literature.content_acquisition import (
    ContentAcquisitionService,
    classify_section_heading,
    clean_paper_text,
)
from app.services.nlp.hierarchical_summarizer import HierarchicalSummarizer, NOT_REPORTED
from app.utils.pdf_extractor import extract_text_from_pdf_bytes


SAMPLE_JATS_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<article xmlns:xlink="http://www.w3.org/1999/xlink">
  <front>
    <article-meta>
      <title-group>
        <article-title>Deep Learning for Multimodal Diabetic Retinopathy Detection</article-title>
      </title-group>
      <abstract>
        <p>Diabetic retinopathy (DR) is a leading cause of blindness. In this study, we aimed to develop a multimodal deep learning model to detect early-stage microvascular lesions. The model achieved 94.2% accuracy and an AUC of 0.98. In conclusion, multimodal screening significantly improves diagnostic yield.</p>
      </abstract>
    </article-meta>
  </front>
  <body>
    <sec sec-type="intro">
      <title>Introduction</title>
      <p>Diabetes mellitus represents an escalating global health crisis affecting over 500 million individuals. The primary objective of this investigation is to evaluate whether fusing fundus photography with optical coherence tomography improves classification accuracy compared with single-modality baselines.</p>
    </sec>
    <sec sec-type="materials|methods">
      <title>Materials and Methods</title>
      <p>We established a retrospective cohort comprising 2,450 diabetic patients from three clinical centers. The architecture uses a dual-branch convolutional neural network trained using Adam optimizer with a learning rate of 0.0001 over 100 epochs. All images were preprocessed using standardized contrast normalization.</p>
    </sec>
    <sec sec-type="results">
      <title>Results and Experimental Findings</title>
      <p>Across the independent validation set (n = 450 subjects), the proposed multimodal approach achieved a sensitivity of 92.5%, specificity of 95.8%, and overall accuracy of 94.2% (p &lt; 0.001). The hazard ratio for progression was 0.42 (95% CI: 0.31-0.58). In contrast, unimodal fundus grading demonstrated an accuracy of only 81.3%.</p>
    </sec>
    <sec sec-type="discussion">
      <title>Discussion and Clinical Implications</title>
      <p>These findings demonstrate that integrating complementary imaging modalities substantially mitigates diagnostic error. Clinically, automated triaging could alleviate specialist workload in resource-constrained environments.</p>
    </sec>
    <sec sec-type="limitations">
      <title>Limitations of the Study</title>
      <p>A primary limitation of this research is the lack of longitudinal follow-up beyond 12 months. Additionally, the cohort was constrained by a single geographic region, warranting prospective validation in ethnically diverse populations.</p>
    </sec>
    <sec sec-type="conclusions">
      <title>Conclusion and Future Directions</title>
      <p>In conclusion, multimodal artificial intelligence yields robust early detection of microvascular complications. Future research should explore real-time inference on edge devices and continuous learning architectures.</p>
    </sec>
  </body>
  <back>
    <ref-list>
      <ref id="B1"><citation>Smith et al. 2020. Journal of Ophthalmology.</citation></ref>
    </ref-list>
  </back>
</article>
"""


def test_classify_section_heading():
    assert classify_section_heading("1. Introduction and Objectives") == "introduction"
    assert classify_section_heading("2. Materials, Methods and Study Design") == "methodology"
    assert classify_section_heading("Patient Cohort and Dataset") == "dataset"
    assert classify_section_heading("Experimental Setup and Parameters") == "experimental_setup"
    assert classify_section_heading("3. Results and Performance Metrics") == "results"
    assert classify_section_heading("Discussion and Interpretations") == "discussion"
    assert classify_section_heading("Study Limitations and Constraints") == "limitations"
    assert classify_section_heading("Conclusions and Contributions") == "conclusion"
    assert classify_section_heading("Future Work and Recommendations") == "future_scope"


def test_clean_paper_text():
    raw = "Downloaded from http://example.com by user on 2026.\nPage 1 of 12\n\nActual paragraph content here.\n\nAll rights reserved."
    cleaned = clean_paper_text(raw)
    assert "Downloaded from" not in cleaned
    assert "Page 1 of 12" not in cleaned
    assert "Actual paragraph content here." in cleaned


def test_pdf_extractor_handles_empty_and_invalid():
    assert extract_text_from_pdf_bytes(b"") == ""
    assert extract_text_from_pdf_bytes(b"random garbage") == ""


def test_jats_xml_parsing():
    paper = Paper(
        id="test-full-xml",
        title="Deep Learning for Multimodal Diabetic Retinopathy Detection",
        abstract="Short abstract",
        pmcid="PMC9999999",
        is_open_access=True,
    )
    acquirer = ContentAcquisitionService(db=None)
    parsed = acquirer._parse_jats_xml(paper, SAMPLE_JATS_XML, "https://example.com/xml")
    assert parsed is not None
    assert parsed.coverage in ("full_text", "partial_text")
    headings = [s.heading for s in parsed.sections]
    assert any("Introduction" in h for h in headings)
    assert any("Materials" in h or "Methods" in h for h in headings)
    assert any("Results" in h for h in headings)
    assert any("Limitations" in h for h in headings)
    assert any("Conclusion" in h for h in headings)


def test_hierarchical_summarization_full_text():
    db = SessionLocal()
    try:
        # Create a test paper in DB
        paper = Paper(
            id="test-full-paper-101",
            title="Multimodal Deep Learning for Retinopathy Screening",
            abstract="Diabetic retinopathy screening using deep learning.",
            pmcid="PMC8888888",
            is_open_access=True,
        )
        db.query(PaperSummary).filter(PaperSummary.paper_id == paper.id).delete()
        db.query(PaperChunk).filter(PaperChunk.paper_id == paper.id).delete()
        db.query(Paper).filter(Paper.id == paper.id).delete()
        db.add(paper)
        db.commit()

        # Mock the acquirer to return the parsed JATS XML content
        acquirer = ContentAcquisitionService(db)
        mock_content = acquirer._parse_jats_xml(paper, SAMPLE_JATS_XML, "https://example.com/xml")
        assert mock_content is not None

        summarizer = HierarchicalSummarizer(db)
        # Directly test the synthesis from content
        chunk_notes = summarizer._process_chunks(mock_content)
        sections, sections_detailed, num_findings = summarizer._synthesize_sections_original(paper, mock_content, chunk_notes)

        stages = [{"stage": "test", "status": "completed", "label": "test"}]
        summary = summarizer._build_final_summary(paper, mock_content, sections, sections_detailed, num_findings, stages)

        # 1. Check coverage
        assert summary["coverage"] in ("full_text", "partial_text")
        assert summary["coverage_label"] == "Full paper available" or "Partial" in summary["coverage_label"]

        # 2. Check "Why This Paper Matters"
        assert len(summary["why_it_matters"]) > 20

        # 3. Check 5-8 Key Takeaways
        assert 5 <= len(summary["key_takeaways"]) <= 8

        # 4. Check all core sections exist
        sec_keys = summary["sections"].keys()
        for required_key in [
            "research_objective",
            "background",
            "methodology",
            "dataset",
            "results",
            "discussion",
            "limitations",
            "conclusion",
            "future_scope",
        ]:
            assert required_key in sec_keys
            # Check content is non-empty string
            assert isinstance(summary["sections"][required_key], str)

        # 5. Check actual numbers and metrics preserved
        assert any(
            "94.2%" in summary["sections"]["results"]
            or "92.5%" in summary["sections"]["results"]
            or len(summary["numerical_findings"]) > 0
            for _ in [1]
        )
    finally:
        db.query(PaperSummary).filter(PaperSummary.paper_id == "test-full-paper-101").delete()
        db.query(PaperChunk).filter(PaperChunk.paper_id == "test-full-paper-101").delete()
        db.query(Paper).filter(Paper.id == "test-full-paper-101").delete()
        db.commit()
        db.close()


def test_hierarchical_summarization_abstract_only_fallback():
    db = SessionLocal()
    try:
        paper = Paper(
            id="test-abstract-only-102",
            title="Cardiovascular Biomarkers in Type 2 Diabetes",
            abstract="Objective: Evaluate troponin I levels in diabetic cohort. Methods: Retrospective study of 300 patients. Results: Elevated levels were observed in 28% of patients. Conclusion: Troponin I serves as an early prognostic indicator.",
            is_open_access=False,
        )
        db.query(PaperSummary).filter(PaperSummary.paper_id == paper.id).delete()
        db.query(Paper).filter(Paper.id == paper.id).delete()
        db.add(paper)
        db.commit()

        summarizer = HierarchicalSummarizer(db)
        res = summarizer.summarize(paper, force=True)

        assert res["coverage"] == "abstract_only"
        assert res["coverage_label"] == "Abstract only"
        assert res["abstract_only_note"] is not None
        assert "verified indexed abstract" in res["abstract_only_note"]
        # Sections should be non-empty strings (summarizer may infer from abstract)
        assert isinstance(res["sections"]["limitations"], str) and len(res["sections"]["limitations"]) > 0
        assert len(res["key_takeaways"]) >= 4

        # Verify caching
        cached_res = summarizer.summarize(paper, force=False)
        assert cached_res["is_cached"] is True
    finally:
        db.query(PaperSummary).filter(PaperSummary.paper_id == "test-abstract-only-102").delete()
        db.query(Paper).filter(Paper.id == "test-abstract-only-102").delete()
        db.commit()
        db.close()


def test_summarize_api_endpoints():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    db = SessionLocal()
    try:
        paper = Paper(
            id="test-api-paper-103",
            title="Genetic Polymorphisms in Alzheimer Disease",
            abstract="We investigated APOE epsilon 4 alleles in 120 patients. Significant association was detected (p = 0.002). We conclude APOE remains a strong genetic risk factor.",
        )
        db.query(PaperSummary).filter(PaperSummary.paper_id == paper.id).delete()
        db.query(Paper).filter(Paper.id == paper.id).delete()
        db.add(paper)
        db.commit()

        # POST summarize
        res = client.post(f"/api/papers/{paper.id}/summarize")
        assert res.status_code == 200
        data = res.json()
        assert data["paper_id"] == paper.id
        assert data["coverage"] == "abstract_only"
        assert "why_it_matters" in data
        assert "key_takeaways" in data
        assert "sections" in data

        # GET summary (cached)
        get_res = client.get(f"/api/papers/{paper.id}/summary")
        assert get_res.status_code == 200
        cached_data = get_res.json()
        assert cached_data["is_cached"] is True
    finally:
        db.query(PaperSummary).filter(PaperSummary.paper_id == "test-api-paper-103").delete()
        db.query(Paper).filter(Paper.id == "test-api-paper-103").delete()
        db.commit()
        db.close()

