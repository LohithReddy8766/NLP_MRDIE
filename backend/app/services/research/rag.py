import re
from typing import Any

from sqlalchemy.orm import Session

from app.models.db_models import Paper
from app.services.nlp.summarization import extractive_summary
from app.services.retrieval.search import RetrievalService
from app.utils.text_utils import split_sentences


class ResearchAssistantService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.retrieval = RetrievalService(db)

    def ask(self, question: str, mode: str = "hybrid", top_k: int = 6) -> dict[str, Any]:
        """Generate a source-grounded extractive RAG answer backed strictly by verifiable indexed citations."""
        clean_q = question.strip()
        hits = self.retrieval.search(clean_q, mode=mode, page=1, page_size=top_k)
        results = hits.get("results") or []

        q_terms = set(re.findall(r"\w+", clean_q.lower()))

        # Filter out zero-score irrelevant papers and ensure query term match
        relevant_results = []
        for r in results:
            if (r.get("score") or 0) <= 0:
                continue
            text = f"{r.get('title', '')} {r.get('abstract_snippet', '')}".lower()
            if any(term in text for term in q_terms if len(term) > 2):
                relevant_results.append(r)

        if not relevant_results:
            return {
                "answer": "Insufficient indexed evidence to answer this question in the current corpus.",
                "citations": [],
                "evidence": [],
                "interpretations": [],
                "missing_information": [
                    "No relevant scientific papers matching this question were found in the local index.",
                    "The current database does not contain peer-reviewed publications addressing this specific query.",
                    "Use Settings to ingest relevant literature from PubMed or Europe PMC.",
                ],
                "limitations": [
                    "Answers are strictly bounded to the local corpus; un-ingested worldwide literature cannot be cited.",
                    "No citations or empirical findings are fabricated when evidence is absent.",
                ],
                "provider": "extractive_rag",
            }

        # Build verifiable citations directly from database papers
        paper_ids = [r["paper_id"] for r in relevant_results]
        db_papers = {p.id: p for p in self.db.query(Paper).filter(Paper.id.in_(paper_ids)).all()}

        citation_list: list[dict[str, Any]] = []
        evidence_blocks: list[dict[str, Any]] = []
        answer_claims: list[str] = []
        missing_info: list[str] = []

        q_terms = set(re.findall(r"\w+", clean_q.lower()))

        for i, r in enumerate(relevant_results, start=1):
            pid = r["paper_id"]
            p = db_papers.get(pid)
            if not p:
                continue

            marker = f"[{i}]"
            citation_list.append(
                {
                    "marker": marker,
                    "paper_id": p.id,
                    "title": p.title,
                    "authors": p.authors or [],
                    "year": p.publication_year,
                    "journal": p.journal,
                    "doi": p.doi,
                    "pmid": p.pmid,
                    "url": p.url,
                    "source": p.source,
                }
            )

            abstract = p.abstract or ""
            sents = split_sentences(abstract)
            best_sent = ""
            best_score = -1.0

            if sents:
                for s in sents:
                    words = set(re.findall(r"\w+", s.lower()))
                    overlap = len(words & q_terms)
                    # Score by overlap + length balance
                    score = overlap * 2.0 + min(len(words) * 0.05, 1.0)
                    if score > best_score:
                        best_score = score
                        best_sent = s
            else:
                best_sent = p.title
                missing_info.append(f"Paper {marker} ({p.title[:60]}...) lacks abstract text in the index.")

            if best_sent:
                clean_sent = best_sent.strip().rstrip(".")
                answer_claims.append(f"{clean_sent}. {marker}")

                evidence_blocks.append(
                    {
                        "marker": marker,
                        "paper_id": p.id,
                        "title": p.title,
                        "year": p.publication_year,
                        "snippet": best_sent,
                        "relevance_score": r.get("score"),
                    }
                )

        if not answer_claims:
            return {
                "answer": "Insufficient indexed evidence to answer this question in the current corpus.",
                "citations": [],
                "evidence": [],
                "interpretations": [],
                "missing_information": ["No verifiable claims could be extracted from indexed abstracts."],
                "limitations": ["Requires paper ingestion on this medical topic."],
                "provider": "extractive_rag",
            }

        # Compose structured grounded answer
        answer_paragraphs = [
            f"Based on {len(citation_list)} verified publications retrieved from your indexed corpus:",
            "",
        ]
        for claim in answer_claims:
            answer_paragraphs.append(f"• {claim}")

        # Check for common missing medical information
        combined_text = " ".join(e["snippet"] for e in evidence_blocks).lower()
        if not re.search(r"\b(randomized|clinical trial|placebo|cohort)\b", combined_text):
            missing_info.append("Study design details (e.g. randomized trial vs observational cohort) are not detailed in the retrieved abstracts.")
        if not re.search(r"\b(p\s*[<=<>]|confidence interval|hazard ratio|statistically significant)\b", combined_text):
            missing_info.append("Statistical effect sizes and p-values are not explicitly reported in these abstract snippets.")
        if not re.search(r"\b(dose|dosage|mg|daily|administration)\b", combined_text) and any(w in clean_q.lower() for w in ["drug", "treatment", "therapy", "dose"]):
            missing_info.append("Dosing regimens and therapeutic concentrations are not reported in the available abstract text.")

        answer = "\n".join(answer_paragraphs)

        return {
            "answer": answer,
            "citations": citation_list,
            "evidence": evidence_blocks,
            "missing_information": missing_info,
            "interpretations": [
                "All statements above are directly extracted from indexed abstracts without LLM hallucination.",
                "Every bracketed citation [i] corresponds to a verified paper stored in your database.",
            ],
            "limitations": [
                "Abstract-only scope: Findings are bounded to available abstracts without access to full study manuscripts.",
                "Corpus boundaries: The retrieved set reflects only your ingested papers, not global scientific consensus.",
            ],
            "provider": "extractive_rag",
        }
