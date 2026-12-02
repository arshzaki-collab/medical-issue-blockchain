"""Strict medical image validation, sanitization, and protected storage service."""

import hashlib
import io
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings


ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/jpg"}
MIN_DIMENSION = 64
MAX_DIMENSION = 8192


def _has_valid_magic_bytes(data: bytes) -> str:
    """Verify file signature (PNG or JPEG) regardless of client-supplied filename/MIME."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Rejected file: content does not match a valid PNG or JPEG medical image signature.",
    )


async def validate_and_store_medical_image(file: UploadFile) -> dict:
    """Validate extension, MIME type, size, magic bytes, PIL decode, dimensions, and strip EXIF."""
    settings = get_settings()
    filename = Path(file.filename or "").name
    ext = Path(filename).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: PNG, JPG, JPEG.",
        )

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{content_type}'. Allowed: image/png, image/jpeg.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > settings.MAX_IMAGE_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum size limit ({settings.MAX_IMAGE_UPLOAD_BYTES} bytes).",
        )

    detected_format = _has_valid_magic_bytes(raw_bytes)

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img_read:
            width, height = img_read.size
            if (
                width < MIN_DIMENSION
                or height < MIN_DIMENSION
                or width > MAX_DIMENSION
                or height > MAX_DIMENSION
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Image dimensions {width}x{height} out of bounds "
                        f"({MIN_DIMENSION}..{MAX_DIMENSION}px)."
                    ),
                )
            # Re-encode cleanly to strip any embedded EXIF/metadata or trailing payloads
            clean_img = img_read.convert("RGB")
            out_buf = io.BytesIO()
            out_ext = ".png" if detected_format == "PNG" else ".jpg"
            save_fmt = "PNG" if detected_format == "PNG" else "JPEG"
            clean_img.save(out_buf, format=save_fmt, quality=95 if save_fmt == "JPEG" else None)
            sanitized_bytes = out_buf.getvalue()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or unreadable image file.",
        ) from exc

    images_dir = settings.storage_path / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{out_ext}"
    dest_path = images_dir / stored_filename
    dest_path.write_bytes(sanitized_bytes)

    sha256_hash = hashlib.sha256(sanitized_bytes).hexdigest()
    canonical_mime = "image/png" if detected_format == "PNG" else "image/jpeg"

    return {
        "original_filename": filename or f"scan{out_ext}",
        "stored_filename": stored_filename,
        "file_path": str(dest_path),
        "mime_type": canonical_mime,
        "file_size_bytes": len(sanitized_bytes),
        "width": width,
        "height": height,
        "sha256_hash": sha256_hash,
    }
