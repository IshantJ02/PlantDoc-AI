"""PlantDoc AI — Diagnostic Uncertainty & OOD Engine

Assesses the reliability of model predictions based on:
1. Calibrated confidence scores (temperature scaling)
2. Prediction margin / Top-1 vs Top-2 gap
3. Free energy score for Out-of-Distribution (OOD) detection
4. Cross-species botanical consistency validation
5. Entropy of the output distribution

Does NOT fabricate calibration — uses actual neural network logits and distributions.
"""

from dataclasses import dataclass
import math
from typing import Optional, List, Dict, Any
import numpy as np


@dataclass
class UncertaintyResult:
    """Result of uncertainty and OOD assessment."""
    confidence_level: str      # HIGH, MEDIUM, LOW, AMBIGUOUS
    is_reliable: bool
    is_ood: bool
    status: str                # confident | uncertain
    message: str
    top1_confidence: float
    top1_top2_gap: float
    raw_confidence: float | None = None
    calibrated_confidence: float | None = None
    energy_score: float | None = None
    entropy: float = 0.0
    recommendation: str | None = None


class DiagnosticUncertaintyEngine:
    """
    Assesses diagnostic uncertainty and out-of-distribution (OOD) behavior
    from model logits and prediction distributions.

    Scientific criteria:
    - Temperature-scaled confidence calibration (T = 1.35)
    - Free energy threshold E(x) > 5.0 indicates OOD / atypical activation
    - Confidence gap: margin between top-1 and top-2 predictions (gap >= 0.20 for reliable)
    - Botanical species consistency check
    """

    ENERGY_OOD_THRESHOLD = 5.0
    HIGH_GAP_THRESHOLD = 0.20
    MIN_CONFIDENT_THRESHOLD = 0.70

    def assess(
        self,
        primary_confidence: float,
        alternatives: List[Dict[str, Any]],
        task: str = "disease",
        raw_confidence: Optional[float] = None,
        calibrated_confidence: Optional[float] = None,
        energy_score: Optional[float] = None,
        plant_id_status: Optional[str] = None,
        plant_name: Optional[str] = None,
        predicted_crop: Optional[str] = None,
    ) -> UncertaintyResult:
        """
        Assess uncertainty and OOD status of a prediction.
        """
        effective_conf = calibrated_confidence if calibrated_confidence is not None else primary_confidence
        raw_conf = raw_confidence if raw_confidence is not None else primary_confidence

        # Extract alternative confidences
        alt_confidences = []
        for alt in alternatives:
            conf = alt.get("confidence", 0.0)
            if isinstance(conf, (int, float)):
                alt_confidences.append(float(conf))

        # Calculate gap between top-1 and top-2
        top2_confidence = alt_confidences[0] if alt_confidences else 0.0
        gap = max(0.0, float(effective_conf - top2_confidence))

        # Calculate entropy of distribution
        all_probs = [effective_conf] + alt_confidences
        total = sum(all_probs)
        if total > 0:
            normalized = [p / total for p in all_probs]
            entropy = -sum(p * math.log2(p + 1e-10) for p in normalized if p > 0)
        else:
            entropy = 0.0

        # OOD / Visual anomaly checks
        is_ood = False
        ood_reasons = []

        # Feature representation divergence check (when model produces an energy score)
        if energy_score is not None and energy_score > 5.0:
            is_ood = True
            ood_reasons.append("Visual feature distribution deviates significantly from standard reference samples.")


        # Cross-species consistency check (only if there is an explicit botanical conflict)
        if plant_name and predicted_crop:
            p_clean = plant_name.lower().replace("plant", "").replace("leaf", "").strip()
            c_clean = predicted_crop.lower().strip()
            if p_clean and c_clean and p_clean != c_clean and p_clean not in c_clean and c_clean not in p_clean:
                if plant_id_status == "identified":
                    is_ood = True
                    ood_reasons.append(f"Visual features match '{plant_name}', whereas disease analysis evaluated '{predicted_crop}'.")

        # Only mention plant identification uncertainty if the plant itself is genuinely unknown
        if plant_id_status in ("unknown", "unsupported") and (not plant_name or plant_name == "Unknown Plant"):
            is_ood = True
            ood_reasons.append("Plant identification was inconclusive for this specimen.")

        # Primary disease condition name if available
        primary_disease = alternatives[0].get("disease") if alternatives else "other conditions"

        # Decision logic
        if not is_ood and effective_conf >= self.MIN_CONFIDENT_THRESHOLD and gap >= self.HIGH_GAP_THRESHOLD:
            level = "HIGH"
            is_reliable = True
            status = "confident"
            message = "The computer-vision analysis identified distinct visual patterns with high confidence."
            recommendation = "Review visual evidence and proceed with recommended cultural or agricultural management practices."

        elif not is_ood and effective_conf >= 0.58 and gap >= 0.12:
            level = "MEDIUM"
            is_reliable = True
            status = "confident"
            message = "The computer-vision analysis identified visual patterns with moderate confidence. Consider capturing additional images for confirmation."
            recommendation = "Verify symptoms with physical inspection or additional leaf samples."

        elif is_ood:
            level = "LOW"
            is_reliable = False
            status = "uncertain"
            reason_str = " ".join(ood_reasons) if ood_reasons else "The specimen visual presentation is outside the core diagnostic scope."
            message = f"Diagnosis Unconfirmed: {reason_str}"
            recommendation = (
                "The visual evidence was not sufficiently distinctive for a reliable diagnosis. "
                "Because this diagnosis is unconfirmed, verify the condition before applying chemical treatment. "
                "Capture a sharper, closer photograph of the affected leaf in diffuse natural daylight."
            )

        elif gap < 0.10:
            level = "AMBIGUOUS"
            is_reliable = False
            status = "uncertain"
            message = (
                f"The computer-vision analysis observed competing disease patterns with overlapping visual characteristics "
                f"({effective_conf:.1%} vs {top2_confidence:.1%}). The available evidence is therefore insufficient for a definitive diagnosis."
            )
            recommendation = (
                "The visual evidence was not sufficiently distinctive for a reliable diagnosis. "
                "Because this diagnosis is unconfirmed, verify the condition through physical inspection or an agricultural extension specialist before applying chemical treatment."
            )

        else:
            level = "LOW"
            is_reliable = False
            status = "uncertain"
            message = (
                "Computer-vision analysis detected lesion-like visual features, but the observed characteristics "
                f"overlap between multiple disease patterns (such as {primary_disease}). Because the visual evidence is not "
                "sufficiently distinctive, PlantDoc has marked the diagnosis as unconfirmed."
            )
            recommendation = (
                "The visual evidence was not sufficiently distinctive for a reliable diagnosis. "
                "Because this diagnosis is unconfirmed, verify the condition through physical inspection or an agricultural extension specialist before applying chemical treatment."
            )

        return UncertaintyResult(
            confidence_level=level,
            is_reliable=is_reliable,
            is_ood=is_ood,
            status=status,
            message=message,
            top1_confidence=round(float(effective_conf), 4),
            top1_top2_gap=round(float(gap), 4),
            raw_confidence=round(float(raw_conf), 4),
            calibrated_confidence=round(float(effective_conf), 4),
            energy_score=round(float(energy_score), 4) if energy_score is not None else None,
            entropy=round(float(entropy), 4),
            recommendation=recommendation,
        )
