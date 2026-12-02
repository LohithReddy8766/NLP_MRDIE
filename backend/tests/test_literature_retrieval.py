from app.services.literature.literature_retrieval import LiteratureRetrievalService
from app.services.literature.normalize import dedupe_key, normalize_record
from app.services.literature.openalex_service import parse_openalex_work, reconstruct_abstract
from app.services.literature.semantic_scholar_service import parse_semantic_scholar_paper


def test_normalize_and_dedupe_across_sources():
    pubmed = normalize_record(
        {
            "pmid": "111",
            "doi": "https://doi.org/10.1000/ABC",
            "title": "Diabetes Mellitus and Heart Failure",
            "abstract": "A study.",
            "source": "pubmed",
            "publication_year": 2023,
        }
    )
    openalex = normalize_record(
        {
            "doi": "10.1000/ABC",
            "title": "Diabetes mellitus and heart failure.",
            "abstract": "A longer study abstract about outcomes.",
            "source": "openalex",
            "citation_count": 12,
            "publication_year": 2023,
        }
    )
    assert dedupe_key(pubmed) == "pmid:111"
    assert pubmed["doi"] == "10.1000/ABC"
    fused = LiteratureRetrievalService()._fuse(pubmed, openalex)
    assert "openalex" in fused["sources"]
    assert fused["citation_count"] == 12
    assert "longer study" in fused["abstract"]


def test_openalex_abstract_reconstruction():
    text = reconstruct_abstract({"Diabetes": [0], "mellitus": [1], "outcomes": [2]})
    assert text == "Diabetes mellitus outcomes"
    work = parse_openalex_work(
        {
            "display_name": "Breast cancer screening",
            "doi": "https://doi.org/10.1000/bc",
            "publication_year": 2024,
            "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
            "primary_location": {"landing_page_url": "https://doi.org/10.1000/bc", "source": {"display_name": "Lancet"}},
            "open_access": {"is_oa": False},
            "cited_by_count": 3,
            "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/555"},
        }
    )
    assert work is not None
    assert work["pmid"] == "555"
    assert work["is_open_access"] is False
    assert work["pdf_url"] is None


def test_semantic_scholar_parser_no_fake_oa():
    rec = parse_semantic_scholar_paper(
        {
            "title": "Parkinson disease biomarkers",
            "abstract": "Abstract text",
            "year": 2022,
            "authors": [{"name": "A Researcher"}],
            "citationCount": 9,
            "externalIds": {"DOI": "10.1000/pd", "PubMed": "999"},
            "isOpenAccess": False,
            "openAccessPdf": {"url": "https://example.com/not-open.pdf"},
            "url": "https://www.semanticscholar.org/paper/abc",
        }
    )
    assert rec is not None
    assert rec["pdf_url"] is None
    assert rec["pmid"] == "999"


def test_filters_catalog():
    catalog = LiteratureRetrievalService().filters_catalog()
    assert "pubmed" in catalog["sources"]
    assert any(item["id"] == "last_5_years" for item in catalog["year_presets"])


def test_unavailable_source_still_returns_other_results():
    import asyncio

    svc = LiteratureRetrievalService()

    async def pubmed_ok(client, query, **kwargs):
        return {
            "source": "pubmed",
            "ok": True,
            "total": 1,
            "records": [
                {
                    "title": "Alzheimer disease trial",
                    "pmid": "222",
                    "source": "pubmed",
                    "publication_year": 2024,
                    "url": "https://pubmed.ncbi.nlm.nih.gov/222/",
                    "abstract": "A clinical trial abstract.",
                }
            ],
        }

    async def down(client, query, **kwargs):
        raise RuntimeError("source unavailable")

    svc.clients["pubmed"].search = pubmed_ok  # type: ignore[method-assign]
    svc.clients["europe_pmc"].search = down  # type: ignore[method-assign]
    svc.clients["openalex"].search = down  # type: ignore[method-assign]
    svc.clients["semantic_scholar"].search = down  # type: ignore[method-assign]
    result = asyncio.run(svc.search("Alzheimer's Disease", persist=False, refresh=True))
    assert result["total"] >= 1
    assert result["results"][0]["title"]
    assert result["results"][0]["url"]
    status = {row["source"]: row for row in result["source_status"]}
    assert status["pubmed"]["ok"] is True
    assert status["europe_pmc"]["ok"] is False
