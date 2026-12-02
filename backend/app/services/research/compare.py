import re
from typing import Any

from sqlalchemy.orm import Session

from app.models.db_models import Paper
from app.utils.text_utils import split_sentences

NOT_REPORTED = "[Not reported in abstract]"


def _find_matching_sentence(text: str, keywords: list[str], fallback: str = NOT_REPORTED) -> str:
    """Find the first sentence containing any of the keywords, returning fallback if absent."""
    for s in split_sentences(text):
        low = s.lower()
        if any(re.search(r"\b" + re.escape(k) + r"\b", low) for k in keywords):
            return s.strip()
    return fallback


def _extract_sample_size(text: str) -> str:
    """Extract quantitative patient/cohort/sample count from text if present."""
    match = re.search(
        r"\b(?:n\s*=\s*(\d[\d,]*)|(\d[\d,]*)\s*(?:patients|participants|subjects|individuals|cases|samples|mice|rats|cohort))\b",
        text,
        re.I,
    )
    if match:
        val = match.group(1) or match.group(2)
        return f"{val} participants/samples (extracted from: '{match.group(0)}')"
    return "[Sample size not reported in abstract]"


def _extract_metrics(text: str) -> str:
    """Extract statistical and evaluation metrics if present."""
    metrics = []
    # p-values
    p_match = re.search(r"\b(p\s*[<=<>]\s*0?\.\d+)\b", text, re.I)
    if p_match:
        metrics.append(p_match.group(1))
    # AUC / C-index
    auc_match = re.search(r"\b(auc\s*(?:of|=)?\s*0?\.\d+)\b", text, re.I)
    if auc_match:
        metrics.append(auc_match.group(1).upper())
    # HR / OR
    hr_match = re.search(r"\b((?:hazard|odds)\s+ratio\s*[:=]?\s*\d+(?:\.\d+)?)\b", text, re.I)
    if hr_match:
        metrics.append(hr_match.group(1).title())
    # Sensitivity / Specificity
    sens_match = re.search(r"\b(sensitivity\s*[:=]?\s*\d+(?:\.\d+)?%?)\b", text, re.I)
    if sens_match:
        metrics.append(sens_match.group(1).title())

    if metrics:
        return "; ".join(metrics)
    return "[Quantitative metrics not reported in abstract]"


def compare_papers(db: Session, paper_ids: list[str]) -> dict[str, Any]:
    """Generate structured side-by-side comparison across 2–5 papers, explicitly identifying missing data."""
    if len(paper_ids) < 2 or len(paper_ids) > 5:
        raise ValueError(f"Comparison requires between 2 and 5 papers; received {len(paper_ids)}.")

    papers = db.query(Paper).filter(Paper.id.in_(paper_ids)).all()
    paper_map = {p.id: p for p in papers}

    missing_ids = [pid for pid in paper_ids if pid not in paper_map]
    if missing_ids:
        raise ValueError(f"The following paper IDs were not found in the index: {', '.join(missing_ids)}")

    rows: list[dict[str, Any]] = []
    all_missing_fields: list[str] = []

    for pid in paper_ids:
        p = paper_map[pid]
        text = f"{p.title}. {p.abstract or ''}"
        entities = p.entities or {}

        # Objective
        obj = _find_matching_sentence(
            text,
            ["aim", "aimed", "objective", "purpose", "investigate", "investigated", "evaluated", "examine"],
            fallback="[Objective not reported in abstract]",
        )
        if obj.startswith("["):
            all_missing_fields.append(f"'{p.title[:40]}...': Research objective not demarcated.")

        # Disease / Topic
        diseases = entities.get("diseases") or []
        disease_str = ", ".join(diseases) if diseases else "[Disease not specified in entities]"

        # Sample size
        sample_size = _extract_sample_size(text)
        if sample_size.startswith("["):
            all_missing_fields.append(f"'{p.title[:40]}...': Cohort / sample size not reported.")

        # Methodology
        methodology = _find_matching_sentence(
            text,
            ["randomized", "double-blind", "placebo", "retrospective", "prospective", "cohort", "in vitro", "in vivo", "trial", "meta-analysis"],
            fallback="[Methodology not reported in abstract]",
        )

        # Model / Intervention
        intervention = _find_matching_sentence(
            text,
            ["intervention", "treatment", "therapy", "administered", "dose", "inhibitor", "algorithm", "neural network", "deep learning", "model"],
            fallback="[Intervention / Model not reported in abstract]",
        )

        # Evaluation metrics
        metrics = _extract_metrics(text)

        # Main findings
        findings = _find_matching_sentence(
            text,
            ["result", "results", "found", "demonstrated", "showed", "observed", "concluded"],
            fallback="[Findings not reported in abstract]",
        )

        # Limitations
        limitations = _find_matching_sentence(
            text,
            ["limitation", "limitations", "small cohort", "limited by", "preliminary", "remains unclear"],
            fallback="[Limitations not reported in abstract]",
        )
        if limitations.startswith("["):
            all_missing_fields.append(f"'{p.title[:40]}...': Limitations not published in abstract.")

        rows.append(
            {
                "paper_id": p.id,
                "title": p.title,
                "authors": p.authors or [],
                "publication_year": p.publication_year or "[Year not reported]",
                "journal": p.journal or "[Journal not reported]",
                "source": p.source or "pubmed",
                "doi": p.doi,
                "pmid": p.pmid,
                "research_objective": obj,
                "disease_or_topic": disease_str,
                "dataset_sample_size": sample_size,
                "methodology": methodology,
                "model_or_intervention": intervention,
                "evaluation_metrics": metrics,
                "main_findings": findings,
                "limitations": limitations,
            }
        )

    # Synthesis & Cross-Paper Analysis
    shared_diseases = set()
    first_row_diseases = set((rows[0]["disease_or_topic"] or "").split(", "))
    for r in rows[1:]:
        cur_diseases = set((r["disease_or_topic"] or "").split(", "))
        overlap = first_row_diseases & cur_diseases
        if overlap and "[Disease not specified in entities]" not in overlap:
            shared_diseases.update(overlap)

    agreements: list[str] = []
    if shared_diseases:
        agreements.append(f"Shared target clinical condition across compared studies: {', '.join(sorted(shared_diseases))}.")
    else:
        agreements.append("Compared papers investigate distinct conditions or lack shared disease tags.")

    years = [int(r["publication_year"]) for r in rows if isinstance(r["publication_year"], int) or str(r["publication_year"]).isdigit()]
    if years:
        span = max(years) - min(years)
        if span > 3:
            agreements.append(f"Publication years span {min(years)} to {max(years)}, reflecting evolving evidence over time.")

    # Methodology differences
    methodologies = [r["methodology"] for r in rows if not r["methodology"].startswith("[")]
    disagreements: list[str] = []
    if len(methodologies) > 1 and len(set(methodologies)) > 1:
        disagreements.append("Study designs and cohort methodologies differ across the compared papers.")

    return {
        "rows": rows,
        "synthesis": {
            "agreements": agreements,
            "disagreements": disagreements or ["No conflicting conclusions explicitly stated in available abstract text."],
            "methodology_differences": [
                "Review sample sizes and evaluation metrics; automated extraction reflects abstract text only."
            ],
            "missing_information_summary": all_missing_fields[:8],
        },
        "disclaimer": "Structured comparison is based entirely on indexed abstract text. Unreported items are explicitly labeled.",
    }
