"""PlantDoc AI — Image Validator

Pre-inference image quality analysis with detailed breakdown.
"""

from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class QualityDimension:
    """A single quality dimension with score and label."""
    name: str
    score: float  # 0.0 to 1.0
    label: str    # Good, Fair, Poor, etc.
    detail: str | None = None


@dataclass
class ImageQualityReport:
    """Results of comprehensive image quality analysis."""
    is_acceptable: bool = True
    overall_score: float = 1.0
    overall_score_100: int = 100
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    resolution: tuple[int, int] = (0, 0)
    blur_score: float = 0.0
    brightness: float = 0.0
    contrast: float = 0.0
    dimensions: list[QualityDimension] = field(default_factory=list)


# Thresholds
MIN_RESOLUTION = 64
MAX_RESOLUTION = 8000
MIN_BLUR_THRESHOLD = 30.0  # Laplacian variance
MIN_BRIGHTNESS = 30.0
MAX_BRIGHTNESS = 240.0
MIN_CONTRAST = 20.0


def _quality_label(score: float) -> str:
    """Convert 0-1 score to human label."""
    if score >= 0.8:
        return "Excellent"
    elif score >= 0.6:
        return "Good"
    elif score >= 0.4:
        return "Acceptable"
    elif score >= 0.2:
        return "Poor"
    return "Very Poor"


def validate_image_quality(image: np.ndarray) -> ImageQualityReport:
    """
    Perform comprehensive quality checks on an uploaded image.
    Returns a report with issues, warnings, and per-dimension scores.
    Does NOT reject outright unless the image is truly unusable.
    """
    report = ImageQualityReport()
    h, w = image.shape[:2]
    report.resolution = (w, h)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

    # --- Focus / Blur ---
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    report.blur_score = laplacian_var
    focus_score = min(laplacian_var / 200.0, 1.0)

    if laplacian_var < MIN_BLUR_THRESHOLD:
        report.warnings.append(
            "Image appears blurry. This may reduce diagnostic reliability."
        )

    report.dimensions.append(QualityDimension(
        name="Focus",
        score=round(float(focus_score), 3),
        label=_quality_label(focus_score),
        detail=f"Laplacian variance: {laplacian_var:.1f}",
    ))

    # --- Brightness ---
    mean_brightness = float(np.mean(gray))
    report.brightness = mean_brightness
    brightness_score = 1.0 - abs(mean_brightness - 128.0) / 128.0
    brightness_score = max(brightness_score, 0.0)

    if mean_brightness < MIN_BRIGHTNESS:
        report.warnings.append(
            "Image is very dark. Consider using better lighting for more reliable results."
        )
    elif mean_brightness > MAX_BRIGHTNESS:
        report.warnings.append(
            "Image is very bright or overexposed. This may affect analysis accuracy."
        )

    report.dimensions.append(QualityDimension(
        name="Lighting",
        score=round(float(brightness_score), 3),
        label=_quality_label(brightness_score),
        detail=f"Mean brightness: {mean_brightness:.0f}/255",
    ))

    # --- Contrast ---
    contrast_val = float(np.std(gray))
    report.contrast = contrast_val
    contrast_score = min(contrast_val / 60.0, 1.0)

    if contrast_val < MIN_CONTRAST:
        report.warnings.append(
            "Image has very low contrast. Details may be difficult to analyze."
        )

    report.dimensions.append(QualityDimension(
        name="Contrast",
        score=round(float(contrast_score), 3),
        label=_quality_label(contrast_score),
    ))

    # --- Plant visibility ---
    if len(image.shape) == 3:
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        green_mask = cv2.inRange(hsv, np.array([25, 20, 20]), np.array([95, 255, 255]))
        brown_mask = cv2.inRange(hsv, np.array([8, 30, 30]), np.array([30, 255, 220]))
        plant_mask = cv2.bitwise_or(green_mask, brown_mask)
        plant_ratio = float(np.sum(plant_mask > 0)) / plant_mask.size
        visibility_score = min(plant_ratio / 0.25, 1.0)
    else:
        visibility_score = 0.5

    report.dimensions.append(QualityDimension(
        name="Plant Visibility",
        score=round(float(visibility_score), 3),
        label=_quality_label(visibility_score),
        detail=f"Plant color ratio: {plant_ratio * 100:.0f}%" if len(image.shape) == 3 else None,
    ))

    # --- Resolution ---
    if w < MIN_RESOLUTION or h < MIN_RESOLUTION:
        report.issues.append(
            f"Resolution too low ({w}x{h}). Minimum {MIN_RESOLUTION}px recommended."
        )
        report.is_acceptable = False
    elif w > MAX_RESOLUTION or h > MAX_RESOLUTION:
        report.warnings.append(
            f"Very high resolution ({w}x{h}). Image will be resized for analysis."
        )

    res_score = min(min(w, h) / 300.0, 1.0)

    report.dimensions.append(QualityDimension(
        name="Resolution",
        score=round(float(res_score), 3),
        label=_quality_label(res_score),
        detail=f"{w}x{h}px",
    ))

    # --- Background ---
    # Estimate background interference by looking at how uniform
    # the non-plant areas are
    if len(image.shape) == 3:
        bg_mask = cv2.bitwise_not(plant_mask) if 'plant_mask' in dir() else np.ones_like(gray) * 255
        bg_pixels = image[bg_mask > 0] if np.sum(bg_mask > 0) > 0 else image.reshape(-1, 3)
        if len(bg_pixels) > 10:
            bg_std = float(np.mean(np.std(bg_pixels, axis=0)))
            bg_score = max(1.0 - bg_std / 80.0, 0.0)
        else:
            bg_score = 0.8
    else:
        bg_score = 0.5

    report.dimensions.append(QualityDimension(
        name="Background",
        score=round(float(bg_score), 3),
        label=_quality_label(bg_score),
    ))

    # --- Overall score ---
    dimension_scores = [d.score for d in report.dimensions]
    report.overall_score = round(float(sum(dimension_scores) / len(dimension_scores)), 3)
    report.overall_score_100 = int(report.overall_score * 100)

    return report
