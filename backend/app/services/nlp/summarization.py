import re
from typing import Any

from app.utils.text_utils import split_sentences

NOT_REPORTED = "[Not explicitly reported in abstract]"


def _score_sentence(
    sent: str,
    index: int,
    total_sents: int,
    query_terms: set[str] | None = None,
) -> float:
    """Score sentence salience based on keyword density, numerical evidence, and abstract structure."""
    words = sent.lower().split()
    if not words:
        return 0.0

    score = min(len(words) * 0.08, 2.5)

    # 1. Query term overlap
    if query_terms:
        matches = sum(1 for w in words if w.strip(".,;:()") in query_terms)
        score += matches * 2.5

    # 2. Quantitative & empirical indicators (p-values, statistics, sample counts, percentages)
    if re.search(r"\b(p\s*[<=<>]|ci|hazard\s+ratio|odds\s+ratio|auc|\d+(?:\.\d+)?%|n\s*=\s*\d+)\b", sent, re.I):
        score += 2.0

    # 3. Key biomedical assertion words
    if re.search(r"\b(demonstrated|revealed|identified|concluded|associated|significant|observed)\b", sent, re.I):
        score += 1.5

    # 4. Structural position prior (first sentence = aim/background; last sentence = conclusion)
    if index == 0 or index == total_sents - 1:
        score += 1.0

    return score


def extractive_summary(text: str, max_sentences: int = 4, query: str | None = None) -> list[str]:
    """Extract top salient sentences from biomedical text without inventing or paraphrasing content."""
    sentences = split_sentences(text)
    if not sentences:
        return []

    query_terms = set(query.lower().split()) if query else None
    scored = [
        (_score_sentence(s, i, len(sentences), query_terms), i, s)
        for i, s in enumerate(sentences)
    ]
    # Sort by score descending, pick top max_sentences
    top = sorted(scored, key=lambda x: x[0], reverse=True)[:max_sentences]
    # Re-order according to original appearance in text for coherence
    top_in_order = sorted(top, key=lambda x: x[1])
    return [s for _, _, s in top_in_order]


def _extract_section_sentence(
    sentences: list[str],
    patterns: list[str],
    used_indices: set[int],
) -> tuple[str, int | None]:
    """Find the best matching sentence for a section pattern, avoiding reusing already assigned sentences."""
    for i, s in enumerate(sentences):
        if i in used_indices:
            continue
        low = s.lower()
        if any(re.search(r"\b" + re.escape(p) + r"\b", low) for p in patterns):
            return s, i
    return NOT_REPORTED, None


def structured_paper_summary(title: str, abstract: str | None) -> dict[str, Any]:
    """Extract structured paper sections from abstract text, strictly labeling missing information."""
    body = (abstract or "").strip()
    is_abstract_only = True
    disclaimer = (
        "Summary extracted directly from indexed abstract text only. Full-text sections were unavailable."
        if body
        else "No abstract text available for this indexed record."
    )

    if not body:
        return {
            "disclaimer": disclaimer,
            "is_abstract_based": True,
            "sections": {
                "research_objective": NOT_REPORTED,
                "objective": NOT_REPORTED,
                "background": NOT_REPORTED,
                "methodology": NOT_REPORTED,
                "main_findings": NOT_REPORTED,
                "conclusions": NOT_REPORTED,
                "limitations": NOT_REPORTED,
                "potential_future_research": NOT_REPORTED,
            },
            "missing_information": [
                "Complete abstract is absent in local index for this paper."
            ],
            "extracted_facts": [],
            "citations": [{"field": "title", "value": title}],
        }

    sents = split_sentences(body)
    used_indices: set[int] = set()
    missing_fields: list[str] = []

    # 1. Objective
    obj, idx = _extract_section_sentence(
        sents,
        ["aim", "aimed", "objective", "purpose", "investigate", "investigated", "evaluated", "we examined", "to assess"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        missing_fields.append("Explicit research objective not stated in abstract.")

    # 2. Methodology
    meth, idx = _extract_section_sentence(
        sents,
        ["cohort", "randomized", "patients", "participants", "retrospective", "prospective", "mice", "in vitro", "trial", "assay", "dataset"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        missing_fields.append("Methodology or sample size details not reported in abstract.")

    # 3. Main Findings
    find, idx = _extract_section_sentence(
        sents,
        ["result", "results", "found", "showed", "demonstrated", "observed", "significantly", "associated with", "correlated"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        # Fallback to highest scored sentence if not yet marked
        find = sents[min(len(sents) - 1, 1)] if sents else NOT_REPORTED
        missing_fields.append("Quantitative findings were extracted heuristically.")

    # 4. Conclusions
    conc, idx = _extract_section_sentence(
        sents,
        ["conclude", "conclusion", "concluded", "suggest", "suggests", "demonstrates that", "in summary", "these findings indicate"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        # Use last sentence if not already used
        if len(sents) > 1 and (len(sents) - 1) not in used_indices:
            conc = sents[-1]
            used_indices.add(len(sents) - 1)
        else:
            missing_fields.append("Formal conclusion section not demarcated in abstract.")

    # 5. Limitations
    lim, idx = _extract_section_sentence(
        sents,
        ["limitation", "limitations", "small sample", "limited by", "potential bias", "remains unclear"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        lim = NOT_REPORTED
        missing_fields.append("Study limitations were not disclosed in the published abstract.")

    # 6. Future Research
    fut, idx = _extract_section_sentence(
        sents,
        ["future", "further studies", "further research", "warrants", "needed to confirm", "should be explored"],
        used_indices,
    )
    if idx is not None:
        used_indices.add(idx)
    else:
        fut = NOT_REPORTED
        missing_fields.append("Future research directions were not discussed in the abstract.")

    # 7. Background (first sentence if not already used)
    bg = sents[0] if (0 not in used_indices and len(sents) > 1) else NOT_REPORTED

    sections = {
        "research_objective": obj,
        "objective": obj,
        "background": bg,
        "methodology": meth,
        "main_findings": find,
        "conclusions": conc,
        "limitations": lim,
        "potential_future_research": fut,
    }

    # Salient extracted facts
    top_facts = extractive_summary(body, max_sentences=3)

    return {
        "disclaimer": disclaimer,
        "is_abstract_based": is_abstract_only,
        "sections": sections,
        "missing_information": missing_fields,
        "extracted_facts": top_facts,
        "interpretations": [
            "Section labels are extractive extractions directly from abstract text.",
            "Verify all empirical claims against the published paper before clinical citation.",
        ],
        "citations": [{"type": "paper_title", "value": title}],
    }
