from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


class Paper(Base):
    __tablename__ = "papers"

    id = Column(String(64), primary_key=True)
    pmid = Column(String(32), unique=True, nullable=True, index=True)
    pmcid = Column(String(32), nullable=True, index=True)
    doi = Column(String(128), unique=True, nullable=True, index=True)
    title = Column(Text, nullable=False)
    title_normalized = Column(String(512), index=True)
    abstract = Column(Text, nullable=True)
    authors = Column(JSON, default=list)
    journal = Column(String(512), nullable=True)
    publication_year = Column(Integer, nullable=True, index=True)
    publication_date = Column(String(32), nullable=True)
    publication_type = Column(String(128), nullable=True)
    source = Column(String(64), default="pubmed")
    sources = Column(JSON, default=list)
    url = Column(String(512), nullable=True)
    pdf_url = Column(String(1024), nullable=True)
    is_open_access = Column(Boolean, default=False)
    keywords = Column(JSON, default=list)
    mesh_terms = Column(JSON, default=list)
    citation_count = Column(Integer, default=0)
    has_full_text = Column(Boolean, default=False)
    entities = Column(JSON, default=dict)
    retrieved_at = Column(DateTime, default=lambda: datetime.now(UTC))
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    chunks = relationship("PaperChunk", back_populates="paper", cascade="all, delete-orphan")


class PaperChunk(Base):
    __tablename__ = "paper_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_id = Column(String(64), ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    chunk_index = Column(Integer, default=0)
    section = Column(String(128), nullable=True)
    text = Column(Text, nullable=False)

    paper = relationship("Paper", back_populates="chunks")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(String(128), primary_key=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("session_id", "paper_id", name="uq_bookmark_session_paper"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(128), ForeignKey("user_sessions.id"), index=True)
    paper_id = Column(String(64), ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    notes = Column(Text, nullable=True)
    collection_name = Column(String(256), default="Default")
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(128), ForeignKey("user_sessions.id"), index=True)
    query = Column(Text, nullable=False)
    mode = Column(String(32), default="hybrid")
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))


class PaperViewHistory(Base):
    __tablename__ = "paper_view_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(128), ForeignKey("user_sessions.id"), index=True)
    paper_id = Column(String(64), ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    viewed_at = Column(DateTime, default=lambda: datetime.now(UTC))


class KnowledgeEntity(Base):
    __tablename__ = "knowledge_entities"

    id = Column(String(128), primary_key=True)
    name = Column(String(512), nullable=False, index=True)
    entity_type = Column(String(64), index=True)
    paper_ids = Column(JSON, default=list)


class KnowledgeEdge(Base):
    __tablename__ = "knowledge_edges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(String(128), index=True)
    target_id = Column(String(128), index=True)
    relation = Column(String(128), default="co_occurrence")
    weight = Column(Float, default=1.0)
    evidence_paper_ids = Column(JSON, default=list)


class PaperSummary(Base):
    __tablename__ = "paper_summaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_id = Column(String(64), ForeignKey("papers.id", ondelete="CASCADE"), unique=True, index=True)
    coverage = Column(String(32), default="abstract_only")  # "full_text", "partial_text", "abstract_only"
    summary_data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
