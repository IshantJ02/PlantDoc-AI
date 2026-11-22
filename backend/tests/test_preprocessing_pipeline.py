"""PlantDoc AI — Preprocessing Pipeline Verification Test

Loads a specimen image and rigorously validates tensor properties against
MobileNetV2 specifications.
"""

import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
import torch
import pytest

from app.services.vision.preprocessing import preprocess_for_mobilenet, decode_image_bytes
from ml.config import IMAGE_MEAN, IMAGE_STD, IMAGE_SIZE



def test_preprocessing_tensor_specifications():
    """Verify original shape, processed shape, dtype, min, max, and mean."""
    # Find a sample image
    sample_candidates = list(Path("uploads").glob("*.jpg")) + list(Path("uploads").glob("*.png"))
    assert len(sample_candidates) > 0, "No sample images found in uploads directory"
    sample_path = sample_candidates[0]

    # Load original image with OpenCV (BGR format)
    original_bgr = cv2.imread(str(sample_path))
    assert original_bgr is not None, f"Failed to load image from {sample_path}"

    original_shape = original_bgr.shape

    # Run inference preprocessing
    tensor = preprocess_for_mobilenet(original_bgr, target_size=IMAGE_SIZE, device=torch.device("cpu"))

    processed_shape = tuple(tensor.shape)
    dtype = tensor.dtype
    min_val = float(tensor.min().item())
    max_val = float(tensor.max().item())
    mean_val = float(tensor.mean().item())

    print("\n" + "=" * 60)
    print("PREPROCESSING PIPELINE SPECIFICATION REPORT")
    print("=" * 60)
    print(f"Specimen file:    {sample_path.name}")
    print(f"Original shape:   {original_shape} (Height, Width, Channels - BGR)")
    print(f"Processed shape:  {processed_shape} (Batch=1, Channels=3, H=224, W=224 - RGB)")
    print(f"Dtype:            {dtype}")
    print(f"Minimum value:    {min_val:.4f}")
    print(f"Maximum value:    {max_val:.4f}")
    print(f"Mean value:       {mean_val:.4f}")
    print(f"ImageNet Mean:    {IMAGE_MEAN}")
    print(f"ImageNet Std:     {IMAGE_STD}")
    print("=" * 60 + "\n")

    # Assertions
    assert processed_shape == (1, 3, 224, 224), f"Expected (1, 3, 224, 224), got {processed_shape}"
    assert dtype == torch.float32, f"Expected torch.float32, got {dtype}"
    assert min_val < 0.0, f"Expected negative minimum after normalization, got {min_val}"
    assert max_val > min_val, f"Max value must be strictly greater than min value"
    assert -2.5 < mean_val < 2.5, f"Expected normalized mean in reasonable bounds, got {mean_val}"



if __name__ == "__main__":
    test_preprocessing_tensor_specifications()
