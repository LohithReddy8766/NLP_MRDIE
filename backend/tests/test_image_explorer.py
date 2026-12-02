import io
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.database.session import Base, SessionLocal, engine, init_db
from app.main import app
from app.models.db_models import Paper
from app.services.retrieval.index_manager import IndexManager
from app.services.vision.clip_service import get_clip_service
from app.services.vision.image_pipeline import (
    ImageValidationError,
    delete_temp_image,
    preprocess_image,
    save_temp_image,
    validate_upload,
)

client = TestClient(app)


def create_dummy_image(width: int = 128, height: int = 128, color: tuple[int, int, int] = (100, 150, 200)) -> bytes:
    img = Image.new("RGB", (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def setup_module():
    init_db()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(Paper).filter(Paper.id == "img-test-paper-1").count() == 0:
        db.add(
            Paper(
                id="img-test-paper-1",
                title="Chest Radiograph Findings in Viral Pneumonia and Pulmonary Opacity",
                title_normalized="chest radiograph findings in viral pneumonia and pulmonary opacity",
                abstract="Retrospective analysis of chest x-ray opacities, cardiomegaly, and consolidation patterns.",
                authors=["Dr. Radiologist", "Dr. Clinician"],
                publication_year=2023,
                source="pubmed",
                entities={"diseases": ["pneumonia", "cardiomegaly"]},
                citation_count=30,
            )
        )
        db.commit()
    IndexManager.get().rebuild(db)
    db.close()


def test_validate_upload_rules():
    # Valid files
    validate_upload("scan.png", "image/png", 1024)
    validate_upload("photo.jpg", "image/jpeg", 2048)
    validate_upload("slide.webp", "image/webp", 5000)

    # Empty file
    with pytest.raises(ImageValidationError, match="empty"):
        validate_upload("scan.png", "image/png", 0)

    # Bad extension
    with pytest.raises(ImageValidationError, match="Unsupported file extension"):
        validate_upload("scan.pdf", "application/pdf", 1024)

    # Bad MIME
    with pytest.raises(ImageValidationError, match="Unsupported MIME"):
        validate_upload("scan.png", "text/plain", 1024)

    # Oversized file (> 10MB)
    with pytest.raises(ImageValidationError, match="exceeds maximum allowed limit"):
        validate_upload("huge.png", "image/png", 12 * 1024 * 1024)


def test_save_temp_image_and_integrity():
    valid_bytes = create_dummy_image(64, 64)
    path = save_temp_image(valid_bytes, "test_scan.png")
    assert path.exists()

    try:
        arr, stats = preprocess_image(path)
        assert arr.shape == (64, 64, 3)
        assert stats["width"] == 64
        assert stats["height"] == 64
        assert stats["channels"] == 3
        assert stats["mean_intensity"] > 0
    finally:
        delete_temp_image(path)
    assert not path.exists()


def test_save_temp_image_corrupted_and_small():
    # Corrupted bytes disguised as PNG
    with pytest.raises(ImageValidationError, match="Invalid or corrupted"):
        save_temp_image(b"not a real image stream", "fake.png")

    # Image too small (< 16x16)
    tiny_bytes = create_dummy_image(8, 8)
    with pytest.raises(ImageValidationError, match="resolution too small"):
        save_temp_image(tiny_bytes, "tiny.png")


def test_preprocess_resizing():
    # Large image exceeding 1024 max dimension
    large_bytes = create_dummy_image(1200, 800)
    path = save_temp_image(large_bytes, "large.png")
    try:
        arr, stats = preprocess_image(path)
        assert max(stats["width"], stats["height"]) <= 1024
        assert stats["original_width"] == 1200
        assert stats["original_height"] == 800
    finally:
        delete_temp_image(path)


def test_vision_service_embeddings_and_prompts():
    clip_service = get_clip_service()
    dummy_arr = np.zeros((100, 100, 3), dtype=np.uint8)
    dummy_arr[:, :, 0] = 120
    dummy_arr[:, :, 1] = 80
    dummy_arr[:, :, 2] = 200

    emb = clip_service.embed_image(dummy_arr)
    assert isinstance(emb, np.ndarray)
    assert emb.shape == (512,)
    # Check L2 norm is ~1.0
    norm = float(np.linalg.norm(emb))
    assert abs(norm - 1.0) < 1e-4

    # Rank prompts with custom question
    concepts, model_status = clip_service.rank_prompts(
        dummy_arr,
        modality="chest_xray",
        custom_question="pneumonia and lung opacity",
    )
    assert len(concepts) > 0
    assert any(c["concept"] == "pneumonia and lung opacity" for c in concepts)
    # Check similarities sum to approximately 1.0 (softmax)
    sims = [c["similarity"] for c in concepts]
    assert 0.95 <= sum(sims) <= 1.05
    # Order should be descending
    assert sims == sorted(sims, reverse=True)


def test_api_analyze_and_search_endpoints():
    img_bytes = create_dummy_image(96, 96)

    # 1. Successful analyze call
    resp = client.post(
        "/api/images/analyze",
        files={"file": ("cxr.png", img_bytes, "image/png")},
        data={"modality": "chest_xray", "research_question": "pulmonary consolidation"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["embedding_dim"] == 512
    assert "candidate_concepts" in data
    assert len(data["candidate_concepts"]) >= 3
    assert "disclaimer" in data
    assert "limitations" in data

    # 2. Search related literature with concepts
    top_concepts = [c["concept"] for c in data["candidate_concepts"][:2]]
    search_resp = client.post(
        "/api/images/search",
        json={"concepts": top_concepts, "mode": "hybrid", "page": 1, "page_size": 5},
    )
    assert search_resp.status_code == 200, search_resp.text
    search_data = search_resp.json()
    assert "results" in search_data
    assert "total" in search_data
    assert search_data["mode"] == "hybrid"


def test_api_analyze_validation_errors():
    # Unsupported modality
    img_bytes = create_dummy_image(32, 32)
    resp = client.post(
        "/api/images/analyze",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"modality": "unknown_modality"},
    )
    assert resp.status_code == 400

    # Corrupt file
    resp_corrupt = client.post(
        "/api/images/analyze",
        files={"file": ("corrupt.png", b"corrupt data header", "image/png")},
        data={"modality": "chest_xray"},
    )
    assert resp_corrupt.status_code == 400

    # Search with empty concepts
    resp_empty = client.post(
        "/api/images/search",
        json={"concepts": ["   "], "mode": "hybrid"},
    )
    assert resp_empty.status_code == 400
