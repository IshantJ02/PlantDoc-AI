"""PlantDoc AI — Storage Service

Handles file uploads securely. Abstracts storage so local/cloud can be swapped.
"""

import uuid
import mimetypes
from pathlib import Path

from PIL import Image

from app.core.config import settings
from app.core.exceptions import ImageValidationError
from app.core.logging import logger


ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class StorageService:
    def __init__(self):
        self.base_path = settings.upload_path

    def save_upload(self, file_bytes: bytes, original_filename: str) -> tuple[str, str]:
        """
        Validate and save an uploaded image.
        Returns: (stored_filename, mime_type)
        """
        # Validate extension
        ext = Path(original_filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ImageValidationError(
                f"Unsupported file type: {ext}",
                {"allowed": list(ALLOWED_EXTENSIONS)},
            )

        # Validate file size
        if len(file_bytes) > settings.max_upload_bytes:
            raise ImageValidationError(
                f"File exceeds maximum size of {settings.max_upload_size_mb}MB",
                {"size_bytes": len(file_bytes), "max_bytes": settings.max_upload_bytes},
            )

        # Determine MIME type — fall back to extension mapping if guess_type fails
        mime_type = mimetypes.guess_type(original_filename)[0]
        if mime_type is None:
            ext_to_mime = {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".webp": "image/webp",
            }
            mime_type = ext_to_mime.get(ext, None)

        if mime_type not in ALLOWED_MIME_TYPES:
            raise ImageValidationError(
                f"Unsupported MIME type: {mime_type}",
                {"allowed": list(ALLOWED_MIME_TYPES)},
            )

        # Validate image can be decoded
        try:
            import io
            img = Image.open(io.BytesIO(file_bytes))
            img.verify()
        except Exception:
            raise ImageValidationError("The uploaded file could not be decoded as a valid image")

        # Generate safe filename
        stored_filename = f"{uuid.uuid4().hex}{ext}"
        file_path = self.base_path / stored_filename

        # Write file
        file_path.write_bytes(file_bytes)
        logger.info(f"Stored upload: {stored_filename} ({len(file_bytes)} bytes)")

        return stored_filename, mime_type or "image/jpeg"

    def save_artifact(self, image_bytes: bytes, artifact_type: str, ext: str = ".png") -> str:
        """Save a generated artifact (segmentation mask, gradcam, etc)."""
        filename = f"{artifact_type}_{uuid.uuid4().hex}{ext}"
        file_path = self.base_path / filename
        file_path.write_bytes(image_bytes)
        return filename

    def get_file_path(self, filename: str) -> Path:
        """Get absolute path for a stored file. Prevents path traversal."""
        safe_name = Path(filename).name  # Strip any directory components
        path = self.base_path / safe_name
        if not path.exists():
            raise FileNotFoundError(f"File not found: {safe_name}")
        return path

    def delete_file(self, filename: str) -> None:
        """Delete a stored file."""
        safe_name = Path(filename).name
        path = self.base_path / safe_name
        if path.exists():
            path.unlink()
