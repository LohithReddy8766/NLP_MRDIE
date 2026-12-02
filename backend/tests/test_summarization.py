from app.services.nlp.summarization import structured_paper_summary


def test_structured_summary_abstract_based():
    abstract = "Objective: Study diabetes. Methods: Cohort study. Results: Increased risk. Conclusion: Monitoring needed."
    out = structured_paper_summary("Diabetes Paper", abstract)
    assert out["is_abstract_based"] is True
    assert out["sections"]["main_findings"]
