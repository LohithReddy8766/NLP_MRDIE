from collections import Counter
from typing import Any

from app.services.nlp.entities import extract_entities
from app.services.nlp.summarization import extractive_summary
from app.utils.text_utils import split_sentences

METHOD_TERMS = [
    "randomized",
    "cohort",
    "case-control",
    "meta-analysis",
    "systematic review",
    "machine learning",
    "deep learning",
    "convolutional",
    "transformer",
    "mri",
    "ct",
    "histopathology",
    "crispr",
    "rna-seq",
    "clinical trial",
    "in vitro",
    "in vivo",
    "retrospective",
    "prospective",
]


def _cite(paper: dict[str, Any]) -> dict[str, Any]:
    return {
        "paper_id": paper.get("paper_id") or paper.get("id"),
        "title": paper.get("title"),
        "url": paper.get("url"),
        "doi": paper.get("doi"),
        "pmid": paper.get("pmid"),
        "year": paper.get("year") or paper.get("publication_year"),
        "source": paper.get("source"),
    }


def analyze_literature(query: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    """Grounded extractive analysis over retrieved paper metadata/abstracts only."""
    usable = [p for p in papers if p.get("title")]
    if not usable:
        return {
            "query": query,
            "is_ai_generated_summary": True,
            "disclaimer": "No retrieved papers were available to analyze. Nothing was invented.",
            "literature_summary": [],
            "themes": [],
            "entities": {},
            "methodologies": [],
            "comparison": [],
            "research_gaps": [],
            "chronology": [],
            "supporting_papers": [],
        }

    summary_items: list[dict[str, Any]] = []
    entity_counter: dict[str, Counter] = {
        "diseases": Counter(),
        "genes": Counter(),
        "drugs": Counter(),
        "proteins": Counter(),
        "treatments": Counter(),
        "diagnostics": Counter(),
    }
    method_counter: Counter = Counter()
    chronology: list[dict[str, Any]] = []

    for paper in usable:
        text = f"{paper.get('title') or ''}. {paper.get('abstract') or ''}".strip()
        sentences = extractive_summary(text, max_sentences=2, query=query) if paper.get("abstract") else []
        if not sentences and paper.get("title"):
            sentences = [paper["title"]]
        summary_items.append(
            {
                "summary": " ".join(sentences),
                "is_abstract_based": bool(paper.get("abstract")),
                "is_ai_generated_summary": True,
                "citation": _cite(paper),
            }
        )
        ents = paper.get("entities") or extract_entities(text)
        for disease in ents.get("diseases") or []:
            entity_counter["diseases"][disease] += 1
        for gene in ents.get("genes") or []:
            entity_counter["genes"][gene] += 1
            entity_counter["proteins"][gene] += 1
        for drug in ents.get("drugs") or []:
            entity_counter["drugs"][drug] += 1
            entity_counter["treatments"][drug] += 1
        for diag in ents.get("diagnostics") or []:
            entity_counter["diagnostics"][diag] += 1
        low = text.lower()
        for method in METHOD_TERMS:
            if method in low:
                method_counter[method] += 1
        chronology.append(
            {
                "year": paper.get("year") or paper.get("publication_year"),
                "title": paper.get("title"),
                "url": paper.get("url"),
                "source": paper.get("source"),
                "paper_id": paper.get("paper_id") or paper.get("id"),
            }
        )

    themes: list[dict[str, Any]] = []
    top_diseases = entity_counter["diseases"].most_common(6)
    for name, count in top_diseases:
        supporting = [p for p in usable if name.lower() in f"{p.get('title')} {p.get('abstract') or ''}".lower()]
        themes.append(
            {
                "theme": name,
                "paper_count": count,
                "citations": [_cite(p) for p in supporting[:5]],
            }
        )
    if not themes:
        word_counts: Counter = Counter()
        stop = {"the", "and", "for", "with", "from", "that", "this", "study", "using", "based"}
        for paper in usable:
            for token in (paper.get("title") or "").lower().split():
                token = "".join(ch for ch in token if ch.isalnum())
                if len(token) > 4 and token not in stop:
                    word_counts[token] += 1
        for name, count in word_counts.most_common(5):
            supporting = [p for p in usable if name in (p.get("title") or "").lower()]
            themes.append({"theme": name, "paper_count": count, "citations": [_cite(p) for p in supporting[:5]]})

    comparison = []
    for paper in usable[:8]:
        sents = split_sentences(paper.get("abstract") or "")
        finding = sents[0] if sents else "[Abstract not available in retrieved metadata]"
        comparison.append(
            {
                "finding": finding,
                "citation": _cite(paper),
                "year": paper.get("year") or paper.get("publication_year"),
                "is_from_abstract": bool(paper.get("abstract")),
            }
        )

    sparse_themes = [t for t in themes if t["paper_count"] <= max(1, len(usable) // 5)] or themes[-2:]
    gaps = []
    for theme in sparse_themes[:4]:
        cite = theme["citations"][0] if theme["citations"] else None
        gaps.append(
            {
                "question": f"What additional evidence is needed for '{theme['theme']}' beyond the retrieved collection?",
                "context": f"Theme appears in {theme['paper_count']} retrieved paper(s).",
                "citation": cite,
            }
        )

    chronology = [c for c in chronology if c.get("year")]
    chronology.sort(key=lambda x: x["year"] or 0)

    return {
        "query": query,
        "is_ai_generated_summary": True,
        "disclaimer": (
            "AI-generated extractive summary of retrieved paper titles and abstracts only. "
            "This is not original research, a clinical recommendation, or a substitute for the full paper. "
            "Each claim is linked to the supporting retrieved record."
        ),
        "paper_count": len(usable),
        "literature_summary": summary_items[:12],
        "themes": themes,
        "entities": {k: [{"name": n, "count": c} for n, c in v.most_common(12)] for k, v in entity_counter.items()},
        "methodologies": [{"method": m, "count": c} for m, c in method_counter.most_common(12)],
        "comparison": comparison,
        "research_gaps": gaps,
        "chronology": chronology,
        "supporting_papers": [_cite(p) for p in usable[:20]],
    }
