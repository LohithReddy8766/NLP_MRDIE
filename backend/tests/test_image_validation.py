import pytest

from app.services.vision.image_pipeline import ImageValidationError, validate_upload


def test_reject_large_file():
    with pytest.raises(ImageValidationError):
        validate_upload("scan.png", "image/png", size_bytes=20 * 1024 * 1024)


def test_reject_bad_extension():
    with pytest.raises(ImageValidationError):
        validate_upload("scan.exe", "application/octet-stream", size_bytes=100)
