"""PlantDoc AI — Vision Preprocessing Pipeline

Centralizes all image decoding, validation, color space conversions,
and MobileNetV2 tensor preparation.
"""

from typing import Tuple

import cv2
import numpy as np
import torch
from PIL import Image

from app.core.exceptions import ImageValidationError
from ml.config import IMAGE_MEAN, IMAGE_SIZE, IMAGE_STD


def decode_image_bytes(image_bytes: bytes) -> np.ndarray:
    """Decode raw image bytes into OpenCV BGR numpy array."""
    if not image_bytes:
        raise ImageValidationError("Uploaded image byte buffer is empty.")

    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise ImageValidationError("Failed to decode image. Ensure format is valid JPEG, PNG, or WebP.")

    h, w = image.shape[:2]
    if h < 32 or w < 32:
        raise ImageValidationError(f"Image resolution {w}x{h} is too small for diagnostic analysis (min 32x32).")

    return image


def preprocess_for_mobilenet(
    image_bgr: np.ndarray,
    target_size: int = IMAGE_SIZE,
    device: torch.device | None = None,
) -> torch.Tensor:
    """
    Transform OpenCV BGR image into MobileNetV2 input tensor (1, 3, 224, 224).
    Applies RGB conversion, bilinear resizing, ImageNet standardization, and batching.
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # BGR -> RGB
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    # Resize to model input dimension
    resized = cv2.resize(image_rgb, (target_size, target_size), interpolation=cv2.INTER_LINEAR)

    # Scale to [0.0, 1.0]
    tensor = resized.astype(np.float32) / 255.0

    # ImageNet Standardization: (x - mean) / std
    mean = np.array(IMAGE_MEAN, dtype=np.float32)
    std = np.array(IMAGE_STD, dtype=np.float32)
    normalized = (tensor - mean) / std

    # HWC -> CHW
    transposed = np.transpose(normalized, (2, 0, 1))

    # Add batch dimension -> (1, 3, 224, 224)
    input_tensor = torch.from_numpy(transposed).unsqueeze(0).to(device)
    return input_tensor


def prepare_image(
    image_bytes: bytes,
) -> Tuple[np.ndarray, torch.Tensor]:
    """Complete image decoding and tensor preparation pipeline."""
    bgr = decode_image_bytes(image_bytes)
    tensor = preprocess_for_mobilenet(bgr)
    return bgr, tensor
