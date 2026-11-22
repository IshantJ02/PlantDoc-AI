"""PlantDoc AI — ML Model Provider Abstraction

Base class defining the contract for all model providers.
The architecture allows seamless switching between development, local, and production models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass
class PlantPrediction:
    """Result of plant/crop classification."""
    crop: str
    confidence: float
    alternatives: list[dict[str, float]] = field(default_factory=list)


@dataclass
class DiseasePrediction:
    """Result of disease classification."""
    disease: str
    confidence: float
    crop: str
    class_label: str = ""
    alternatives: list[dict] = field(default_factory=list)
    second_prediction: Optional[str] = None
    second_confidence: Optional[float] = None
    confidence_gap: Optional[float] = None
    top5_raw: list[dict] = field(default_factory=list)
    raw_confidence: Optional[float] = None
    calibrated_confidence: Optional[float] = None
    energy_score: Optional[float] = None



@dataclass
class SeverityResult:
    """Result of severity analysis."""
    category: str  # healthy_very_mild | mild | moderate | severe
    score: float  # 0.0 to 1.0
    affected_area_percentage: float


@dataclass
class SegmentationResult:
    """Result of leaf/disease segmentation."""
    mask: np.ndarray  # Binary mask of affected regions
    overlay: np.ndarray  # Original image with overlay
    affected_area_percentage: float
    leaf_area_pixels: int
    affected_area_pixels: int


@dataclass
class GradCAMResult:
    """Result of Grad-CAM explanation."""
    heatmap: np.ndarray  # Grayscale heatmap
    overlay: np.ndarray  # Overlay on original image
    target_class: str
    target_layer: str


class ModelProvider(ABC):
    """Abstract base for all model providers."""

    @abstractmethod
    def classify_plant(self, image: np.ndarray) -> PlantPrediction:
        """Identify the crop/plant in the image."""
        ...

    @abstractmethod
    def classify_disease(
        self, image: np.ndarray, crop: str
    ) -> DiseasePrediction:
        """Classify disease given the image and identified crop."""
        ...

    @abstractmethod
    def analyze_severity(
        self, image: np.ndarray, disease: str
    ) -> SeverityResult:
        """Estimate disease severity."""
        ...

    @abstractmethod
    def generate_segmentation(
        self, image: np.ndarray
    ) -> SegmentationResult:
        """Segment the leaf and affected regions."""
        ...

    @abstractmethod
    def generate_gradcam(
        self, image: np.ndarray, crop: str, disease: str
    ) -> GradCAMResult:
        """Generate Grad-CAM explanation for the prediction."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name."""
        ...

    @property
    @abstractmethod
    def is_production(self) -> bool:
        """Whether this provider uses real trained models."""
        ...

    @property
    @abstractmethod
    def model_version(self) -> str:
        """Current model version string."""
        ...
