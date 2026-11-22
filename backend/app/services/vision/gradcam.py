"""PlantDoc AI — Vision Grad-CAM Service

Generates and persists visual attention artifacts (heatmap and overlay)
using authentic convolutional activations from the active MobileNetV2 model.
"""

import uuid
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np
import torch

from app.core.logging import logger
from app.services.storage_service import StorageService
from app.services.vision.model_loader import get_vision_model_loader
from ml.explainability.gradcam import GradCAM


class VisionGradCAMService:
    """Service generating and saving Grad-CAM visual explanation artifacts."""

    def __init__(self):
        self.storage = StorageService()
        self.loader = get_vision_model_loader()

    def generate_and_save(
        self,
        image_bgr: np.ndarray,
        input_tensor: torch.Tensor,
        target_class_idx: int,
    ) -> Tuple[str, str]:
        """
        Generate Grad-CAM heatmap and blended overlay, save to storage,
        and return (heatmap_filename, overlay_filename).
        """
        model = self.loader.get_model()
        gradcam = GradCAM(model)

        try:
            heatmap_gray, overlay_bgr, _, _ = gradcam.generate_overlay(
                original_bgr=image_bgr,
                input_tensor=input_tensor,
                target_class_idx=target_class_idx,
                alpha=0.55,
                colormap=cv2.COLORMAP_JET,
            )

            # Encode and save overlay
            _, overlay_buf = cv2.imencode(".png", overlay_bgr)
            overlay_filename = self.storage.save_artifact(overlay_buf.tobytes(), "gradcam", ".png")

            # Encode and save heatmap
            _, heatmap_buf = cv2.imencode(".png", heatmap_gray)
            heatmap_filename = self.storage.save_artifact(heatmap_buf.tobytes(), "gradcam_heatmap", ".png")

            logger.info(f"Grad-CAM generated: overlay={overlay_filename}, heatmap={heatmap_filename}")
            return heatmap_filename, overlay_filename

        finally:
            gradcam.remove_hooks()
