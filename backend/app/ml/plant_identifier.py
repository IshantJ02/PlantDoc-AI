"""PlantDoc AI — General Plant Identifier

Identifies plants broadly using image features and color analysis.
Maps common plant characteristics to a taxonomy database.

This does NOT use a pretrained ImageNet classifier directly (to avoid
the heavy timm download). Instead, it uses OpenCV feature analysis
combined with a curated plant feature database.

For a production system, this would be replaced with a proper
fine-tuned plant identification model (e.g., PlantNet, iNaturalist).
The current implementation provides honest, feature-based identification
and clearly states its confidence limitations.
"""

from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np

from app.knowledge.plant_taxonomy import PLANT_PROFILES, PlantTaxonomy


@dataclass
class PlantIdentification:
    """Result of general plant identification."""
    identified: bool = False
    status: str = "identified"  # identified | uncertain | unknown | unsupported
    common_name: str = "Unknown Plant"
    scientific_name: str | None = None
    plant_type: str | None = None  # leaf, flower, fruit, tree, shrub, herb
    family: str | None = None
    genus: str | None = None
    confidence: float = 0.0
    confidence_level: str = "low"  # high, medium, low
    confidence_gap: float = 0.0
    disease_model_supported: bool = True
    alternatives: list[dict] = field(default_factory=list)
    method: str = "feature_analysis"
    limitation: str | None = None


class PlantIdentifier:
    """
    General plant identification using OpenCV feature analysis.

    Analyzes color distribution, leaf shape features, and texture
    to match against known plant profiles. Clearly distinguishes
    between confident and uncertain identifications.
    """

    # Confidence thresholds
    HIGH_CONFIDENCE = 0.75
    MEDIUM_CONFIDENCE = 0.50
    MIN_SEPARATION_GAP = 0.06  # Minimum gap to prevent false identification on generic green leaves

    def identify(
        self,
        image: np.ndarray,
        subject_type: str = "plant",
        crop_hint: str | None = None,
    ) -> PlantIdentification:
        """
        Identify the plant in the image.

        If crop_hint is provided and matches a known plant,
        use that with boosted confidence.
        """
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        # If user provided a crop hint, check it first
        if crop_hint:
            matched = self._match_by_name(crop_hint)
            if matched:
                return PlantIdentification(
                    identified=True,
                    status="identified" if matched.disease_model_supported else "unsupported",
                    common_name=matched.common_name,
                    scientific_name=matched.scientific_name,
                    plant_type=matched.plant_type,
                    family=matched.family,
                    genus=matched.genus,
                    confidence=0.92,
                    confidence_level="high",
                    confidence_gap=0.50,
                    disease_model_supported=matched.disease_model_supported,
                    method="user_hint",
                    limitation="Identification confirmed based on user-provided botanical context.",
                )

        # Extract features
        features = self._extract_features(image)

        # Defense-in-depth: Never force crop classification on non-plant subjects
        if subject_type == "non_plant" or (features["green_ratio"] < 0.04 and not crop_hint):
            return PlantIdentification(
                identified=False,
                status="unknown",
                common_name="Unknown Subject",
                confidence=0.0,
                confidence_level="low",
                confidence_gap=0.0,
                disease_model_supported=False,
                limitation="Image does not exhibit recognizable botanical or foliar characteristics.",
            )

        # Score against each known plant profile
        candidates = []
        for profile in PLANT_PROFILES:
            score = self._score_match(features, profile, subject_type)
            candidates.append((profile, score))

        # Sort by score
        candidates.sort(key=lambda x: x[1], reverse=True)

        if not candidates or candidates[0][1] < 0.20:
            return PlantIdentification(
                identified=False,
                status="unknown",
                common_name="Unknown Plant",
                confidence=float(candidates[0][1]) if candidates else 0.0,
                confidence_level="low",
                confidence_gap=0.0,
                disease_model_supported=False,
                limitation="Unable to identify the plant reliably from available botanical features.",
            )

        best_profile, best_score = candidates[0]
        second_score = candidates[1][1] if len(candidates) > 1 else 0.0
        confidence_gap = max(0.0, best_score - second_score)

        # Build alternatives
        alternatives = []
        for profile, score in candidates[1:4]:
            if score >= 0.20:
                alternatives.append({
                    "common_name": profile.common_name,
                    "scientific_name": profile.scientific_name,
                    "confidence": round(float(score), 4),
                })

        # Rigorous identification status resolution
        # A generic green leaf without distinguishing morphological features produces close scores
        if best_score < 0.40:
            status = "unknown"
            identified = False
            confidence_level = "low"
            limitation = "Plant features do not sufficiently match any cataloged species."
            name = "Unknown Plant"
        elif confidence_gap < self.MIN_SEPARATION_GAP and best_score < 0.85:
            # Ambiguous/competing candidates
            status = "uncertain"
            identified = False
            confidence_level = "low"
            limitation = (
                f"Botanical identity uncertain: visual features are shared across multiple species "
                f"({best_profile.common_name} {best_score:.0%} vs {candidates[1][0].common_name} {second_score:.0%})."
            )
            name = best_profile.common_name
        elif not best_profile.disease_model_supported:
            status = "unsupported"
            identified = True
            confidence_level = "high" if best_score >= self.HIGH_CONFIDENCE else "medium"
            limitation = f"Plant identified as {best_profile.common_name}. Disease classification is not trained for this species."
            name = best_profile.common_name
        else:
            status = "identified"
            identified = True
            confidence_level = "high" if best_score >= self.HIGH_CONFIDENCE else "medium"
            limitation = None
            name = best_profile.common_name

        return PlantIdentification(
            identified=identified,
            status=status,
            common_name=name,
            scientific_name=best_profile.scientific_name if name != "Unknown Plant" else None,
            plant_type=best_profile.plant_type,
            family=best_profile.family,
            genus=best_profile.genus,
            confidence=round(float(best_score), 4),
            confidence_level=confidence_level,
            confidence_gap=round(float(confidence_gap), 4),
            disease_model_supported=best_profile.disease_model_supported,
            alternatives=alternatives,
            method="feature_analysis",
            limitation=limitation,
        )

    def _match_by_name(self, name: str) -> Optional[PlantTaxonomy]:
        """Try to match a plant by common name."""
        name_lower = name.lower().strip()
        for profile in PLANT_PROFILES:
            if profile.common_name.lower() == name_lower:
                return profile
            for alias in profile.aliases:
                if alias.lower() == name_lower:
                    return profile
        return None

    def _extract_features(self, image: np.ndarray) -> dict:
        """Extract plant-relevant visual features from the image."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        h, w = image.shape[:2]

        # Color features
        mean_hue = float(np.mean(hsv[:, :, 0]))
        mean_sat = float(np.mean(hsv[:, :, 1]))
        mean_val = float(np.mean(hsv[:, :, 2]))
        std_hue = float(np.std(hsv[:, :, 0]))

        # Green ratio
        green_mask = cv2.inRange(hsv, np.array([25, 25, 25]), np.array([95, 255, 255]))
        green_ratio = float(np.sum(green_mask > 0)) / (h * w)

        # Brown/yellow ratio
        brown_mask = cv2.inRange(hsv, np.array([8, 30, 30]), np.array([30, 255, 220]))
        brown_ratio = float(np.sum(brown_mask > 0)) / (h * w)

        # Red ratio (flowers, fruits)
        red_mask1 = cv2.inRange(hsv, np.array([0, 60, 60]), np.array([10, 255, 255]))
        red_mask2 = cv2.inRange(hsv, np.array([160, 60, 60]), np.array([180, 255, 255]))
        red_ratio = float(np.sum(red_mask1 > 0) + np.sum(red_mask2 > 0)) / (h * w)

        # Texture features
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        edges = cv2.Canny(gray, 50, 150)
        edge_density = float(np.sum(edges > 0)) / (h * w)

        # Shape features (from contours in green mask)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        clean_mask = cv2.morphologyEx(green_mask, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        aspect_ratio = 1.0
        circularity = 0.5
        if contours:
            largest = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest)
            if area > 100:
                x, y, cw, ch = cv2.boundingRect(largest)
                aspect_ratio = float(cw) / float(ch) if ch > 0 else 1.0
                perimeter = cv2.arcLength(largest, True)
                circularity = (4 * np.pi * area / (perimeter ** 2)) if perimeter > 0 else 0

        return {
            "mean_hue": mean_hue,
            "mean_sat": mean_sat,
            "mean_val": mean_val,
            "std_hue": std_hue,
            "green_ratio": green_ratio,
            "brown_ratio": brown_ratio,
            "red_ratio": red_ratio,
            "laplacian_var": laplacian_var,
            "edge_density": edge_density,
            "aspect_ratio": aspect_ratio,
            "circularity": circularity,
        }

    def _score_match(
        self,
        features: dict,
        profile: PlantTaxonomy,
        subject_type: str,
    ) -> float:
        """Score how well image features match a plant profile."""
        score = 0.0

        # Color match
        if profile.dominant_color == "green":
            score += features["green_ratio"] * 0.3
        elif profile.dominant_color == "brown":
            score += features["brown_ratio"] * 0.3
        elif profile.dominant_color == "red":
            score += features["red_ratio"] * 0.3

        # Subject type match
        if subject_type == profile.plant_type:
            score += 0.15
        elif subject_type in ("plant", "unknown"):
            score += 0.05

        # Texture match
        if profile.has_visible_veins:
            # Plants with visible veins should have higher edge density
            vein_match = min(features["edge_density"] / 0.08, 1.0)
            score += vein_match * 0.15

        # Shape match
        if profile.typical_aspect_ratio:
            ar_diff = abs(features["aspect_ratio"] - profile.typical_aspect_ratio)
            ar_score = max(0, 1.0 - ar_diff / 2.0)
            score += ar_score * 0.10

        # Saturation match
        if profile.typical_saturation:
            sat_diff = abs(features["mean_sat"] - profile.typical_saturation)
            sat_score = max(0, 1.0 - sat_diff / 80.0)
            score += sat_score * 0.10

        # Base score for being a plant at all
        total_plant = features["green_ratio"] + features["brown_ratio"]
        if total_plant > 0.1:
            score += 0.15

        # Normalize
        return min(score, 1.0)
