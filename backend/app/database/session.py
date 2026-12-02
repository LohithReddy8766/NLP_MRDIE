from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app.models import db_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def _ensure_sqlite_columns() -> None:
    """Add columns introduced after the original SQLite schema was created."""
    if not settings.database_url.startswith("sqlite"):
        return
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "papers" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("papers")}
    statements = {
        "pmcid": "ALTER TABLE papers ADD COLUMN pmcid VARCHAR(32)",
        "sources": "ALTER TABLE papers ADD COLUMN sources JSON",
        "pdf_url": "ALTER TABLE papers ADD COLUMN pdf_url VARCHAR(1024)",
        "is_open_access": "ALTER TABLE papers ADD COLUMN is_open_access BOOLEAN DEFAULT 0",
        "retrieved_at": "ALTER TABLE papers ADD COLUMN retrieved_at DATETIME",
    }
    with engine.begin() as conn:
        for name, sql in statements.items():
            if name not in existing:
                conn.execute(text(sql))


# Keep existing SQLite files compatible after model changes.
try:
    init_db()
except Exception:
    pass
