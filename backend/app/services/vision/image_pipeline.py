import io
import logging
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

ALLOWED_MIME = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp"}


class ImageValidationError(ValueError):
    pass


def validate_upload(filename: str, content_type: str | None, size_bytes: int) -> None:
    """Validate file extension, MIME type, and size constraints."""
    if size_bytes <= 0:
        raise ImageValidationError("Uploaded image file is empty.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise ImageValidationError(
            f"Unsupported file extension '{ext}'. Supported formats: PNG, JPEG, WEBP."
        )

    if content_type and content_type.lower() not in ALLOWED_MIME:
        raise ImageValidationError(f"Unsupported MIME type: {content_type}")

    max_bytes = settings.max_image_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise ImageValidationError(
            f"File size ({size_bytes / (1024 * 1024):.1f} MB) exceeds maximum allowed limit of {settings.max_image_size_mb} MB."
        )


def save_temp_image(data: bytes, filename: str) -> Path:
    """Validate file structure and integrity, ensure valid image headers, and save to temp upload dir."""
    validate_upload(filename, None, len(data))

    # Verify actual image decode integrity with PIL
    try:
        with Image.open(io.BytesIO(data)) as img:
            w, h = img.size
            if w < 16 or h < 16:
                raise ImageValidationError(
                    f"Image resolution too small ({w}x{h}). Minimum 16x16 required."
                )
            img.verify()
    except ImageValidationError:
        raise
    except Exception as exc:
        raise ImageValidationError(f"Invalid or corrupted image content: {exc}") from exc

    safe_name = f"{uuid.uuid4().hex}{Path(filename).suffix.lower()}"
    path = settings.upload_dir / safe_name
    path.write_bytes(data)
    return path


def preprocess_image(path: Path) -> tuple[np.ndarray, dict[str, Any]]:
    """Decode, normalize, and resize image if necessary, returning numpy array and visual stats."""
    raw = path.read_bytes()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    orig_w, orig_h = img.size
    max_dim = settings.max_image_dimension

    if max(orig_w, orig_h) > max_dim:
        scale = max_dim / float(max(orig_w, orig_h))
        new_w, new_h = int(orig_w * scale), int(orig_h * scale)
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    arr = np.array(img, dtype=np.uint8)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

    stats = {
        "width": int(arr.shape[1]),
        "height": int(arr.shape[0]),
        "original_width": orig_w,
        "original_height": orig_h,
        "aspect_ratio": round(float(orig_w) / float(orig_h), 3) if orig_h > 0 else 1.0,
        "mean_intensity": round(float(gray.mean()), 2),
        "std_intensity": round(float(gray.std()), 2),
        "channels": int(arr.shape[2]),
        "format": "RGB",
    }
    return arr, stats


def delete_temp_image(path: Path) -> None:
    """Clean up uploaded temporary image file."""
    try:
        if path.exists():
            path.unlink()
    except OSError:
        logger.warning("Could not delete temp image %s", path)
