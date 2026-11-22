"""PlantDoc AI — Plant / Non-Plant Image Validation Service

Guards the diagnostic pipeline from non-plant imagery (people, vehicles, buildings, gadgets).
Evaluates biological vegetative signatures, textures, and color distribution.
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np

from app.cv.plant_vision_gate import PlantVisionGate


@dataclass
class PlantValidationResult:
    """Standardized result of plant validation."""
    is_plant: bool
    confidence: float
    subject_type: str
    status: str  # "accepted" | "rejected"
    reason: Optional[str] = None
    message: str = ""


class PlantValidationService:
    """Service validating whether an image contains botanical foliage."""

    def __init__(self):
        self.gate = PlantVisionGate()

    def validate(self, image_bgr: np.ndarray) -> PlantValidationResult:
        """Analyze image and determine if it should enter diagnostic classification."""
        detection = self.gate.detect(image_bgr)

        if not detection.plant_detected:
            return PlantValidationResult(
                is_plant=False,
                confidence=round(float(detection.plant_confidence), 4),
                subject_type=detection.subject_type,
                status="rejected",
                reason="non_plant_image",
                message=(
                    detection.rejection_reason
                    or "No plant could be reliably detected in this image. Please upload a clear photo of a plant leaf or specimen."
                ),
            )

        return PlantValidationResult(
            is_plant=True,
            confidence=round(float(detection.plant_confidence), 4),
            subject_type=detection.subject_type,
            status="accepted",
            reason=None,
            message="Valid plant subject detected.",
        )
