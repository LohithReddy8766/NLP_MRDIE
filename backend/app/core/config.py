from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]

_DEFAULT_DB_URL = f"sqlite:///{(ROOT_DIR / 'data' / 'explorer.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Multimodal Disease Research Explorer"
    environment: str = "development"
    debug: bool = True
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = _DEFAULT_DB_URL

    ncbi_email: str = "researcher@example.com"
    ncbi_tool: str = "multimodal_disease_explorer"
    pubmed_rate_limit_delay: float = 0.34
    literature_request_timeout: float = 30.0
    literature_cache_ttl_seconds: int = 600
    literature_per_source_limit: int = 20
    openalex_mailto: str = "researcher@example.com"
    semantic_scholar_api_key: str = ""

    max_papers_per_ingest_query: int = 50
    default_page_size: int = 20

    semantic_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_batch_size: int = 32
    hybrid_rrf_k: int = 60

    clip_model: str = "openai/clip-vit-base-patch32"
    max_image_size_mb: int = 10
    max_image_dimension: int = 1024

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    llm_provider: str = "extractive"

    default_session_id: str = "local-dev-session"

    data_dir: Path = ROOT_DIR / "data"
    index_dir: Path = ROOT_DIR / "data" / "index"
    upload_dir: Path = ROOT_DIR / "data" / "uploads"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.index_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings
