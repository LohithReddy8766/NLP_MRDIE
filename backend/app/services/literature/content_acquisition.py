from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass, field
from typing import Any

import httpx
try:
    from lxml import etree
except ImportError:
    import xml.etree.ElementTree as etree
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import Paper, PaperChunk
from app.utils.pdf_extractor import extract_text_from_pdf_bytes
from app.utils.text_utils import chunk_text

logger = logging.getLogger(__name__)
settings = get_settings()

EUROPE_PMC_XML_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
PMC_BIOC_URL = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json/{pmcid}/unicode"
EUROPE_PMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

STANDARD_SECTIONS = [
    "abstract",
    "introduction",
    "background",
    "methodology",
    "dataset",
    "experimental_setup",
    "results",
    "discussion",
    "limitations",
    "conclusion",
    "future_scope",
]


@dataclass
class PaperSection:
    heading: str
    standard_section: str
    text: str
    tables: list[dict[str, Any]] = field(default_factory=list)
    figures: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PaperContent:
    paper_id: str
    title: str
    coverage: str  # "full_text", "partial_text", "abstract_only"
    coverage_label: str  # "Full paper available", "Partial paper available", "Abstract only"
    sections: list[PaperSection] = field(default_factory=list)
    source_channel: str = "database"
    full_text_url: str | None = None
    char_count: int = 0
    word_count: int = 0
    # True if paper is known open-access but full-text fetch failed (network issue, not paywall)
    fetch_failed_for_known_oa: bool = False


def classify_section_heading(heading: str) -> str:
    """Map arbitrary paper heading to standard functional section category."""
    low = heading.lower().strip()
    low = re.sub(r"^\d+(\.\d+)*\s*", "", low)  # remove numbered prefixes like 1.2 or 3.

    if any(k in low for k in ["abstract", "summary", "overview"]):
        return "abstract"
    if any(k in low for k in ["limitation", "drawback", "constraint"]):
        return "limitations"
    if any(k in low for k in ["future", "next step", "perspective", "recommendation"]):
        return "future_scope"
    if any(k in low for k in ["conclusion", "concluding", "closing"]):
        return "conclusion"
    if any(k in low for k in ["dataset", "data set", "data collection", "cohort", "patient population", "benchmarks"]):
        return "dataset"
    if any(k in low for k in ["setup", "experimental design", "implementation details", "training detail", "hyperparameter", "evaluation metric"]):
        return "experimental_setup"
    if any(k in low for k in ["method", "material", "study design", "algorithm", "architecture", "model", "pipeline", "approach"]):
        return "methodology"
    if any(k in low for k in ["result", "finding", "experiment", "performance", "outcome", "ablation", "evaluation"]):
        return "results"
    if any(k in low for k in ["discuss", "interpretation", "clinical implication"]):
        return "discussion"
    if any(k in low for k in ["background", "related work", "prior work", "literature review"]):
        return "background"
    if any(k in low for k in ["intro", "motivation", "aim"]):
        return "introduction"

    return "other"


def clean_paper_text(text: str) -> str:
    """Remove headers, footers, page numbers, duplicate text, and publisher boilerplate."""
    if not text:
        return ""
    # Strip common publisher headers and footers
    text = re.sub(r"(?i)downloaded from [^\n]+", "", text)
    text = re.sub(r"(?i)page \d+ of \d+", "", text)
    text = re.sub(r"(?i)all rights reserved\b.*?(?=\n|$)", "", text)
    text = re.sub(r"(?i)https?://[^\s]+", "", text)
    text = re.sub(r"(?i)doi:\s*10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", "", text)
    # Remove repeated page number lines
    text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)
    # Normalise whitespace
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class ContentAcquisitionService:
    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def acquire(self, paper: Paper, force_refresh: bool = False) -> PaperContent:
        """Acquire paper full text or fallback to abstract in prioritized order."""
        # 1. Check existing chunks in database
        if not force_refresh and self.db is not None:
            existing = self._from_database_chunks(paper)
            if existing and existing.coverage in ("full_text", "partial_text"):
                return existing

        # Track whether we know the paper *should* have free full text
        clean_pmc = self._resolve_pmcid(paper)
        known_open_access = bool(
            clean_pmc
            or paper.is_open_access
            or getattr(paper, "has_free_full_text", False)
            or paper.pdf_url
        )
        fetch_attempted = False

        # 2. Check Europe PMC Full-Text XML if PMCID is available
        if clean_pmc:
            fetch_attempted = True
            xml_content = self._fetch_europe_pmc_xml(paper, clean_pmc)
            if xml_content:
                self._persist_full_text(paper, xml_content)
                return xml_content

            # 3. Check PMC BioC API
            bioc_content = self._fetch_pmc_bioc(paper, clean_pmc)
            if bioc_content:
                self._persist_full_text(paper, bioc_content)
                return bioc_content

            # 4a. Try direct PMC HTML page as text extraction fallback
            html_content = self._fetch_pmc_html(paper, clean_pmc)
            if html_content:
                self._persist_full_text(paper, html_content)
                return html_content

        # 4b. Check Open-Access PDF if legitimate URL available
        if paper.is_open_access and (paper.pdf_url or clean_pmc):
            fetch_attempted = True
            candidate_pdf_urls: list[str] = []
            if clean_pmc:
                candidate_pdf_urls.append(f"https://europepmc.org/backend/ptpmcrender.fcgi?accid=PMC{clean_pmc}&blobtype=pdf")
                candidate_pdf_urls.append(f"https://www.ncbi.nlm.nih.gov/pmc/articles/PMC{clean_pmc}/pdf/")
                candidate_pdf_urls.append(f"https://europepmc.org/articles/PMC{clean_pmc}?pdf=render")
            if paper.pdf_url and paper.pdf_url not in candidate_pdf_urls:
                candidate_pdf_urls.append(paper.pdf_url)

            for pdf_url in candidate_pdf_urls:
                pdf_content = self._fetch_open_access_pdf(paper, pdf_url)
                if pdf_content:
                    self._persist_full_text(paper, pdf_content)
                    return pdf_content

        # 5. Fallback to abstract only — carry context about WHY
        return self._fallback_abstract(paper, known_open_access=known_open_access, fetch_attempted=fetch_attempted)

    def _from_database_chunks(self, paper: Paper) -> PaperContent | None:
        """Check if multi-section full text is already in the database."""
        assert self.db is not None
        chunks = (
            self.db.query(PaperChunk)
            .filter(PaperChunk.paper_id == paper.id)
            .order_by(PaperChunk.chunk_index)
            .all()
        )
        if not chunks:
            return None

        distinct_sections = {c.section for c in chunks if c.section}
        # If it has more than just abstract chunks and has substantial text
        non_abstract = distinct_sections - {"abstract", None}
        if non_abstract:
            sections_map: dict[str, list[str]] = {}
            for c in chunks:
                sec_name = c.section or "main"
                sections_map.setdefault(sec_name, []).append(c.text)

            sections: list[PaperSection] = []
            total_chars = 0
            for sec_name, texts in sections_map.items():
                joined = "\n\n".join(texts)
                total_chars += len(joined)
                sections.append(
                    PaperSection(
                        heading=sec_name.replace("_", " ").title(),
                        standard_section=classify_section_heading(sec_name),
                        text=joined,
                    )
                )

            cov = "full_text" if len(sections) >= 3 else "partial_text"
            label = "Full paper available" if cov == "full_text" else "Partial paper available"
            return PaperContent(
                paper_id=paper.id,
                title=paper.title,
                coverage=cov,
                coverage_label=label,
                sections=sections,
                source_channel="database_chunks",
                full_text_url=paper.pdf_url or paper.url,
                char_count=total_chars,
                word_count=sum(len(s.text.split()) for s in sections),
            )
        return None

    def _fetch_europe_pmc_xml(self, paper: Paper, clean_pmcid: str) -> PaperContent | None:
        """Fetch and parse JATS XML from Europe PMC REST API."""
        url = EUROPE_PMC_XML_URL.format(pmcid=f"PMC{clean_pmcid}")
        try:
            with httpx.Client(timeout=settings.literature_request_timeout, follow_redirects=True) as client:
                res = client.get(url)
                if res.status_code != 200 or not res.content or b"<article" not in res.content:
                    return None

            return self._parse_jats_xml(paper, res.content, url)
        except Exception as exc:
            logger.debug("Europe PMC XML fetch failed for PMC%s: %s", clean_pmcid, exc)
            return None

    def _parse_jats_xml(self, paper: Paper, xml_bytes: bytes, source_url: str) -> PaperContent | None:
        """Parse JATS XML into structured sections, excluding references and metadata boilerplate."""
        root = None
        try:
            if hasattr(etree, "XMLParser") and "lxml" in getattr(etree, "__file__", ""):
                parser = etree.XMLParser(recover=True, remove_comments=True)
                root = etree.fromstring(xml_bytes, parser=parser)
            else:
                root = etree.fromstring(xml_bytes)
        except Exception:
            try:
                root = etree.fromstring(xml_bytes)
            except Exception as exc:
                logger.warning("Failed to parse JATS XML: %s", exc)
                return None

        if root is None:
            return None

        sections: list[PaperSection] = []

        # 1. Abstract
        abstract_nodes = root.findall(".//abstract")
        if abstract_nodes:
            abs_text = " ".join("".join(node.itertext()) for node in abstract_nodes)
            cleaned_abs = clean_paper_text(abs_text)
            if cleaned_abs:
                sections.append(
                    PaperSection(
                        heading="Abstract",
                        standard_section="abstract",
                        text=cleaned_abs,
                    )
                )
        elif paper.abstract:
            sections.append(
                PaperSection(
                    heading="Abstract",
                    standard_section="abstract",
                    text=clean_paper_text(paper.abstract),
                )
            )

        # 2. Body sections
        body_node = root.find(".//body")
        if body_node is not None:
            sec_elements = body_node.findall(".//sec")
            for sec in sec_elements:
                title_node = sec.find("title")
                heading = "".join(title_node.itertext()).strip() if title_node is not None else "Section"
                # Skip reference or bibliography sections
                if any(k in heading.lower() for k in ["reference", "bibliography", "author contribution", "funding", "acknowledgement"]):
                    continue

                paragraphs = sec.findall(".//p")
                p_texts = ["".join(p.itertext()).strip() for p in paragraphs if "".join(p.itertext()).strip()]
                joined = clean_paper_text("\n\n".join(p_texts))
                if joined and len(joined) > 60:
                    sections.append(
                        PaperSection(
                            heading=heading,
                            standard_section=classify_section_heading(heading),
                            text=joined,
                        )
                    )

        if not sections or (len(sections) == 1 and sections[0].standard_section == "abstract"):
            return None

        total_words = sum(len(s.text.split()) for s in sections)
        cov = "full_text" if len(sections) >= 3 and total_words > 1200 else "partial_text"
        label = "Full paper available" if cov == "full_text" else "Partial paper available"

        return PaperContent(
            paper_id=paper.id,
            title=paper.title,
            coverage=cov,
            coverage_label=label,
            sections=sections,
            source_channel="europe_pmc_xml",
            full_text_url=source_url,
            char_count=sum(len(s.text) for s in sections),
            word_count=total_words,
        )

    def _fetch_pmc_bioc(self, paper: Paper, clean_pmcid: str) -> PaperContent | None:
        """Fetch BioC JSON representation from NCBI PMC."""
        url = PMC_BIOC_URL.format(pmcid=f"PMC{clean_pmcid}")
        try:
            with httpx.Client(timeout=settings.literature_request_timeout, follow_redirects=True) as client:
                res = client.get(url)
                if res.status_code != 200:
                    return None
                data = res.json()
        except Exception:
            return None

        documents = data.get("documents", [])
        if not documents:
            return None

        passages = documents[0].get("passages", [])
        sections_map: dict[str, list[str]] = {}

        for p in passages:
            infons = p.get("infons", {})
            sec_type = infons.get("section_type") or infons.get("type") or "BODY"
            if sec_type in ("REF", "AUTH_CONT", "ACK"):
                continue
            txt = (p.get("text") or "").strip()
            if txt:
                sections_map.setdefault(sec_type, []).append(txt)

        if not sections_map:
            return None

        sections: list[PaperSection] = []
        for sec_type, texts in sections_map.items():
            joined = clean_paper_text("\n\n".join(texts))
            if joined:
                sections.append(
                    PaperSection(
                        heading=sec_type.replace("_", " ").title(),
                        standard_section=classify_section_heading(sec_type),
                        text=joined,
                    )
                )

        if not sections:
            return None

        total_words = sum(len(s.text.split()) for s in sections)
        cov = "full_text" if len(sections) >= 3 else "partial_text"
        return PaperContent(
            paper_id=paper.id,
            title=paper.title,
            coverage=cov,
            coverage_label="Full paper available" if cov == "full_text" else "Partial paper available",
            sections=sections,
            source_channel="pmc_bioc_json",
            full_text_url=url,
            char_count=sum(len(s.text) for s in sections),
            word_count=total_words,
        )

    def _fetch_open_access_pdf(self, paper: Paper, pdf_url: str) -> PaperContent | None:
        """Retrieve legitimate open-access PDF and extract sectioned text."""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/pdf,*/*",
            }
            with httpx.Client(timeout=settings.literature_request_timeout, follow_redirects=True, headers=headers) as client:
                res = client.get(pdf_url)
                if res.status_code != 200 or not res.content or not res.content.startswith(b"%PDF"):
                    return None

            raw_text = extract_text_from_pdf_bytes(res.content)
            if not raw_text or len(raw_text.strip()) < 800:
                return None

            return self._parse_pdf_text_to_sections(paper, raw_text, pdf_url)
        except Exception as exc:
            logger.debug("PDF retrieval failed for %s: %s", pdf_url, exc)
            return None

    def _parse_pdf_text_to_sections(self, paper: Paper, raw_text: str, source_url: str) -> PaperContent:
        """Divide raw PDF text into sections based on detected heading patterns."""
        cleaned = clean_paper_text(raw_text)

        # Regex for common academic section headings (standalone lines)
        heading_pattern = re.compile(
            r"\n\s*(?:(?:\d+\.?\s+)?(ABSTRACT|INTRODUCTION|BACKGROUND|MATERIALS\s+AND\s+METHODS|METHODS?|METHODOLOGY|EXPERIMENTAL\s+SETUP|EXPERIMENTS?|RESULTS?|DISCUSSION|LIMITATIONS?|CONCLUSIONS?|FUTURE\s+WORK))\s*\n",
            re.IGNORECASE,
        )

        matches = list(heading_pattern.finditer(cleaned))
        sections: list[PaperSection] = []

        if matches:
            for i, match in enumerate(matches):
                heading = match.group(1).title()
                start = match.end()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(cleaned)
                sec_text = cleaned[start:end].strip()
                if sec_text and len(sec_text) > 40:
                    sections.append(
                        PaperSection(
                            heading=heading,
                            standard_section=classify_section_heading(heading),
                            text=sec_text,
                        )
                    )

        # If heading pattern didn't yield sections, fall back to paragraph block grouping
        if not sections:
            paragraphs = [p.strip() for p in cleaned.split("\n\n") if len(p.strip()) > 80]
            if len(paragraphs) > 4:
                # Divide paragraphs into 3 pseudo-sections: Introduction, Methodology & Findings, Discussion
                third = len(paragraphs) // 3
                sections = [
                    PaperSection(heading="Introduction & Background", standard_section="introduction", text="\n\n".join(paragraphs[:third])),
                    PaperSection(heading="Methodology & Results", standard_section="results", text="\n\n".join(paragraphs[third : 2 * third])),
                    PaperSection(heading="Discussion & Conclusions", standard_section="discussion", text="\n\n".join(paragraphs[2 * third :])),
                ]

        total_words = sum(len(s.text.split()) for s in sections) if sections else len(cleaned.split())
        cov = "full_text" if len(sections) >= 3 and total_words > 1200 else "partial_text"
        label = "Full paper available" if cov == "full_text" else "Partial paper available"

        return PaperContent(
            paper_id=paper.id,
            title=paper.title,
            coverage=cov,
            coverage_label=label,
            sections=sections,
            source_channel="open_access_pdf",
            full_text_url=source_url,
            char_count=len(cleaned),
            word_count=total_words,
        )

    def _fetch_pmc_html(self, paper: Paper, clean_pmcid: str) -> PaperContent | None:
        """Fetch PMC article HTML page and extract plain text as a last-resort full-text attempt."""
        url = f"https://www.ncbi.nlm.nih.gov/pmc/articles/PMC{clean_pmcid}/"
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
            with httpx.Client(
                timeout=settings.literature_request_timeout,
                follow_redirects=True,
                headers=headers,
            ) as client:
                res = client.get(url)
                if res.status_code != 200:
                    return None
                html_text = res.text

            # Rough extraction: strip tags, keep substantial text blocks
            # Remove script/style blocks
            html_text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html_text)
            # Strip all tags
            plain = re.sub(r"<[^>]+>", " ", html_text)
            plain = html.unescape(plain)
            plain = re.sub(r"[ \t]+", " ", plain)
            plain = re.sub(r"\n{3,}", "\n\n", plain).strip()

            if len(plain) < 1500:
                return None

            return self._parse_pdf_text_to_sections(paper, plain, url)
        except Exception as exc:
            logger.debug("PMC HTML fetch failed for PMC%s: %s", clean_pmcid, exc)
            return None

    def _fallback_abstract(self, paper: Paper, known_open_access: bool = False, fetch_attempted: bool = False) -> PaperContent:
        """Abstract-only fallback with transparent coverage labeling."""
        abs_text = clean_paper_text(paper.abstract or "")
        sections: list[PaperSection] = []
        if abs_text:
            sections.append(
                PaperSection(
                    heading="Abstract",
                    standard_section="abstract",
                    text=abs_text,
                )
            )

        return PaperContent(
            paper_id=paper.id,
            title=paper.title,
            coverage="abstract_only",
            coverage_label="Abstract only",
            sections=sections,
            source_channel="abstract_fallback",
            full_text_url=paper.url,
            char_count=len(abs_text),
            word_count=len(abs_text.split()),
            fetch_failed_for_known_oa=known_open_access and fetch_attempted,
        )

    def _persist_full_text(self, paper: Paper, content: PaperContent) -> None:
        """Store extracted full-text chunks in the database for indexing and future lookups."""
        if self.db is None or content.coverage == "abstract_only":
            return
        try:
            # Delete existing chunks and replace with full-text sections
            self.db.query(PaperChunk).filter(PaperChunk.paper_id == paper.id).delete()
            idx = 0
            for sec in content.sections:
                for chunk in chunk_text(sec.text):
                    self.db.add(
                        PaperChunk(
                            paper_id=paper.id,
                            chunk_index=idx,
                            section=sec.standard_section,
                            text=chunk,
                        )
                    )
                    idx += 1
            paper.has_full_text = True
            self.db.commit()
        except Exception as exc:
            logger.warning("Failed to persist full text chunks for paper %s: %s", paper.id, exc)
            self.db.rollback()

    def _clean_pmcid(self, pmcid: Any) -> str | None:
        """Strip 'PMC' prefix and sanitize PMCID."""
        if not pmcid:
            return None
        val = str(pmcid).strip().upper()
        val = re.sub(r"[^\d]", "", val)
        return val or None

    def _resolve_pmcid(self, paper: Paper) -> str | None:
        """Attempt to extract or resolve PMCID from paper fields, URLs, or Europe PMC search."""
        clean = self._clean_pmcid(getattr(paper, "pmcid", None))
        if clean:
            return clean

        for u in (getattr(paper, "url", None), getattr(paper, "pdf_url", None)):
            if u:
                m = re.search(r"PMC(\d+)", u, re.IGNORECASE)
                if m:
                    val = m.group(1)
                    if hasattr(paper, "pmcid") and not paper.pmcid:
                        paper.pmcid = f"PMC{val}"
                    return val

        # Try resolving via PMID or DOI from Europe PMC
        query = None
        if getattr(paper, "pmid", None):
            query = f"EXT_ID:{paper.pmid}"
        elif getattr(paper, "doi", None):
            query = f"DOI:\"{paper.doi}\""

        if query:
            try:
                with httpx.Client(timeout=8.0) as client:
                    res = client.get(
                        EUROPE_PMC_SEARCH,
                        params={"query": query, "format": "json", "pageSize": 1, "resultType": "core"},
                    )
                    if res.status_code == 200:
                        data = res.json()
                        results = data.get("resultList", {}).get("result", [])
                        if results:
                            raw_pmc = results[0].get("pmcid")
                            if raw_pmc:
                                clean = self._clean_pmcid(raw_pmc)
                                if clean:
                                    if hasattr(paper, "pmcid") and not paper.pmcid:
                                        paper.pmcid = f"PMC{clean}"
                                    return clean
            except Exception as exc:
                logger.debug("Failed to resolve PMCID for paper %s: %s", paper.id, exc)

        return None

