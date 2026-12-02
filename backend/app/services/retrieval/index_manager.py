import json
import logging
import pickle
from pathlib import Path
from threading import Lock

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import Paper, PaperChunk
from app.services.retrieval.embeddings import EmbeddingService

logger = logging.getLogger(__name__)
settings = get_settings()


class IndexManager:
    _instance = None
    _lock = Lock()

    def __init__(self) -> None:
        self.embedder = EmbeddingService()
        self.paper_ids: list[str] = []
        self.documents: list[str] = []
        self.chunk_paper_map: list[str] = []
        self.bm25: BM25Okapi | None = None
        self.tfidf: TfidfVectorizer | None = None
        self.tfidf_matrix = None
        self.faiss_index: faiss.IndexFlatIP | None = None
        self.embeddings: np.ndarray | None = None
        self._meta_path = settings.index_dir / "index_meta.json"
        self._state_path = settings.index_dir / "retrieval_state.pkl"

    @classmethod
    def get(cls) -> "IndexManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = IndexManager()
        return cls._instance

    def rebuild(self, db: Session) -> dict[str, int]:
        papers = db.query(Paper).all()
        self.paper_ids = []
        self.documents = []
        self.chunk_paper_map = []
        for p in papers:
            doc = " ".join(
                filter(
                    None,
                    [p.title, p.abstract or "", " ".join(p.mesh_terms or []), " ".join(p.authors or [])],
                )
            ).strip()
            if not doc:
                continue
            self.paper_ids.append(p.id)
            self.documents.append(doc)
            chunks = db.query(PaperChunk).filter(PaperChunk.paper_id == p.id).all()
            for c in chunks:
                self.chunk_paper_map.append(p.id)
        tokenized = [d.lower().split() for d in self.documents]
        self.bm25 = BM25Okapi(tokenized) if tokenized else None
        self.tfidf = TfidfVectorizer(max_features=50000, ngram_range=(1, 2)) if self.documents else None
        self.tfidf_matrix = self.tfidf.fit_transform(self.documents) if self.tfidf else None
        if self.documents:
            emb = self.embedder.encode(self.documents)
            faiss.normalize_L2(emb)
            dim = emb.shape[1]
            self.faiss_index = faiss.IndexFlatIP(dim)
            self.faiss_index.add(emb)
            self.embeddings = emb
        else:
            self.faiss_index = None
            self.embeddings = None
        self._persist_meta(len(papers))
        return {"papers_indexed": len(self.paper_ids), "chunks": len(self.chunk_paper_map)}

    def ensure_loaded(self, db: Session) -> None:
        if self.documents:
            return
        if self._meta_path.exists():
            meta = json.loads(self._meta_path.read_text(encoding="utf-8"))
            if meta.get("papers_indexed", 0) > 0:
                self.rebuild(db)
                return
        count = db.query(Paper).count()
        if count > 0:
            self.rebuild(db)

    def _persist_meta(self, total_papers: int) -> None:
        meta = {"papers_indexed": len(self.paper_ids), "total_papers": total_papers}
        self._meta_path.write_text(json.dumps(meta), encoding="utf-8")
        state = {
            "paper_ids": self.paper_ids,
            "documents": self.documents,
        }
        with open(self._state_path, "wb") as f:
            pickle.dump(state, f)

    def load_state_if_needed(self) -> None:
        if self.documents:
            return
        if self._state_path.exists():
            with open(self._state_path, "rb") as f:
                state = pickle.load(f)
            self.paper_ids = state.get("paper_ids", [])
            self.documents = state.get("documents", [])
