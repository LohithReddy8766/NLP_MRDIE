from typing import Any, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str


class IngestRequest(BaseModel):
    query: str = Field(min_length=3)
    max_papers: int | None = Field(default=None, ge=1, le=200)
    source: Literal["pubmed", "europe_pmc", "all"] = "all"


class SearchFilters(BaseModel):
    year_from: int | None = None
    year_to: int | None = None
    author: str | None = None
    publication_type: str | None = None
    disease: str | None = None
    source: str | None = None
    scope: str | None = None
    full_text_availability: str | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    mode: Literal["keyword", "bm25", "tfidf", "semantic", "hybrid"] = "hybrid"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort: Literal["relevance", "date", "citations"] = "relevance"
    filters: SearchFilters | None = None


class AskRequest(BaseModel):
    question: str = Field(min_length=3)
    mode: Literal["keyword", "bm25", "tfidf", "semantic", "hybrid"] = "hybrid"
    top_k: int = Field(default=6, ge=1, le=20)


class CompareRequest(BaseModel):
    paper_ids: list[str] = Field(min_length=2, max_length=5)


class GapsRequest(BaseModel):
    topic: str | None = None
    k: int = Field(default=5, ge=2, le=12)


class BookmarkRequest(BaseModel):
    paper_id: str
    notes: str | None = None
    collection_name: str = "Default"


class ImageSearchRequest(BaseModel):
    concepts: list[str] = Field(min_length=1)
    mode: Literal["keyword", "bm25", "tfidf", "semantic", "hybrid"] = "hybrid"
    page: int = 1
    page_size: int = 20


class LiteratureAnalyzeRequest(BaseModel):
    query: str = Field(min_length=1)
    paper_ids: list[str] | None = None
    sources: list[str] | None = None
    year_from: int | None = None
    year_to: int | None = None
    year_preset: str | None = None
    open_access: bool = False
    publication_type: str | None = None


class PaperDetail(BaseModel):
    id: str
    title: str
    authors: list[str]
    abstract: str | None
    publication_year: int | None
    publication_date: str | None
    journal: str | None
    doi: str | None
    pmid: str | None
    url: str | None
    source: str | None
    publication_type: str | None
    keywords: list[str]
    mesh_terms: list[str]
    entities: dict[str, Any]
    has_full_text: bool
    similar_papers: list[dict[str, Any]] = []
    analysis: dict[str, Any] | None = None
