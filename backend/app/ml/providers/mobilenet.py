"""PlantDoc AI — MobileNetV2 Model Provider

Implements the ModelProvider abstraction using the trained MobileNetV2 neural network.
Provides deep learning inference, Grad-CAM attention heatmaps, and segmentation.
"""

from typing import Optional

import cv2
import numpy as np
import torch
import torch.nn.functional as F

from app.core.logging import logger
from app.ml.providers.base import (
    DiseasePrediction,
    GradCAMResult,
    ModelProvider,
    PlantPrediction,
    SegmentationResult,
    SeverityResult,
)
from app.services.vision.model_loader import get_vision_model_loader
from app.services.vision.preprocessing import preprocess_for_mobilenet
from ml.config import CLASS_NAMES, parse_class_label
from ml.explainability.gradcam import GradCAM


class MobileNetV2Provider(ModelProvider):
    """Production ModelProvider using MobileNetV2 deep learning model."""

    def __init__(self):
        self.loader = get_vision_model_loader()
        if not self.loader.is_loaded:
            self.loader.load_model()

    @property
    def provider_name(self) -> str:
        return "MobileNetV2 Deep Learning Engine"

    @property
    def is_production(self) -> bool:
        return True

    @property
    def model_version(self) -> str:
        return self.loader.metadata.get("version", "2.1.0")

    def classify_plant(self, image: np.ndarray) -> PlantPrediction:
        """Identify crop from image using model forward pass."""
        if not self.loader.is_loaded or self.loader.model is None:
            from app.ml.providers.development import DevelopmentProvider
            return DevelopmentProvider().classify_plant(image)

        input_tensor = preprocess_for_mobilenet(image, device=self.loader.device)
        model = self.loader.get_model()

        with torch.no_grad():
            logits = model(input_tensor)
            probs = F.softmax(logits, dim=1).squeeze().cpu().numpy()

        # Aggregate probabilities by crop
        crop_scores: dict[str, float] = {}
        for idx, class_name in enumerate(CLASS_NAMES):
            c_name, _ = parse_class_label(class_name)
            crop_scores[c_name] = crop_scores.get(c_name, 0.0) + float(probs[idx])

        sorted_crops = sorted(crop_scores.items(), key=lambda x: x[1], reverse=True)
        primary_crop, primary_conf = sorted_crops[0]

        alternatives = [
            {"crop": c, "confidence": round(score, 4)}
            for c, score in sorted_crops[1:4]
        ]

        return PlantPrediction(
            crop=primary_crop,
            confidence=round(primary_conf, 4),
            alternatives=alternatives,
        )

    def classify_disease(self, image: np.ndarray, crop: str) -> DiseasePrediction:
        """
        Classify disease using fine-tuned MobileNetV2 with temperature calibration (T=1.35)
        and free energy score computation for Out-of-Distribution (OOD) detection.
        """
        if not self.loader.is_loaded or self.loader.model is None:
            from app.ml.providers.development import DevelopmentProvider
            return DevelopmentProvider().classify_disease(image, crop)

        input_tensor = preprocess_for_mobilenet(image, device=self.loader.device)
        model = self.loader.get_model()

        with torch.no_grad():
            logits = model(input_tensor)
            # Raw softmax probabilities
            probs_raw = F.softmax(logits, dim=1).squeeze().cpu().numpy()
            
            # Calibrated probabilities via temperature scaling (T=1.35)
            # Softens extreme softmax overconfidence on atypical/borderline inputs
            T = 1.35
            probs_calibrated = F.softmax(logits / T, dim=1).squeeze().cpu().numpy()
            
            # Free energy score E(x; T) = -T * log(sum(exp(logits / T)))
            energy_score = float(-T * torch.logsumexp(logits / T, dim=1).item())

        prob_sum = float(np.sum(probs_raw))
        sorted_indices = np.argsort(probs_calibrated)[::-1]

        # Log top 5 raw & calibrated model predictions
        logger.info("=" * 60)
        logger.info("TOP PREDICTIONS (MobileNetV2 Inference & Calibration):")
        top5_raw = []
        for rank, idx in enumerate(sorted_indices[:5], 1):
            class_name = CLASS_NAMES[idx]
            raw_p = float(probs_raw[idx])
            cal_p = float(probs_calibrated[idx])
            c_crop, c_dis = parse_class_label(class_name)
            top5_raw.append({
                "rank": rank,
                "class_name": class_name,
                "probability": raw_p,
                "calibrated_probability": cal_p,
                "crop": c_crop,
                "disease": c_dis,
            })
            logger.info(
                f"  {rank}. {class_name} | raw: {raw_p:.4f} | calibrated: {cal_p:.4f} ({c_crop} - {c_dis})"
            )
        logger.info(f"Raw Probabilities sum: {prob_sum:.4f} | Energy score: {energy_score:.4f}")
        logger.info("=" * 60)

        # Determine target prediction
        global_top_idx = int(sorted_indices[0])

        # Filter classes for identified crop if available
        crop_indices = [
            i for i, name in enumerate(CLASS_NAMES)
            if parse_class_label(name)[0].lower() == crop.lower()
        ]

        if crop_indices and global_top_idx not in crop_indices:
            # Crop constraint: check highest probability within candidate crop
            best_crop_local = int(np.argmax(probs_calibrated[crop_indices]))
            best_crop_idx = crop_indices[best_crop_local]
            best_crop_prob = float(probs_calibrated[best_crop_idx])

            # If crop-specific class is reasonably strong, prioritize it; otherwise respect global
            if best_crop_prob >= 0.40 * float(probs_calibrated[global_top_idx]):
                selected_idx = best_crop_idx
            else:
                selected_idx = global_top_idx
        else:
            selected_idx = global_top_idx

        top_class = CLASS_NAMES[selected_idx]
        top_raw_conf = float(probs_raw[selected_idx])
        top_cal_conf = float(probs_calibrated[selected_idx])
        pred_crop, pred_disease = parse_class_label(top_class)

        # Find runner-up prediction for top-1 vs top-2 gap calculation
        second_idx = None
        for idx in sorted_indices:
            if idx != selected_idx and probs_calibrated[idx] <= probs_calibrated[selected_idx]:
                second_idx = int(idx)
                break

        if second_idx is None:
            for idx in sorted_indices:
                if idx != selected_idx:
                    second_idx = int(idx)
                    break

        if second_idx is not None:
            second_class = CLASS_NAMES[second_idx]
            second_conf = float(probs_calibrated[second_idx])
            _, second_disease = parse_class_label(second_class)
            confidence_gap = max(0.0, float(top_cal_conf - second_conf))
        else:
            second_disease = None
            second_conf = 0.0
            confidence_gap = top_cal_conf

        # Build alternatives
        alternatives = []
        for idx in sorted_indices:
            if idx != selected_idx:
                _, alt_disease = parse_class_label(CLASS_NAMES[idx])
                alternatives.append({
                    "disease": alt_disease,
                    "confidence": round(float(probs_calibrated[idx]), 4),
                    "raw_confidence": round(float(probs_raw[idx]), 4),
                    "class_name": CLASS_NAMES[idx],
                })
                if len(alternatives) >= 4:
                    break

        return DiseasePrediction(
            disease=pred_disease,
            confidence=round(top_cal_conf, 4),
            crop=pred_crop,
            class_label=top_class,
            alternatives=alternatives,
            second_prediction=second_disease,
            second_confidence=round(second_conf, 4),
            confidence_gap=round(confidence_gap, 4),
            top5_raw=top5_raw,
            raw_confidence=round(top_raw_conf, 4),
            calibrated_confidence=round(top_cal_conf, 4),
            energy_score=round(energy_score, 4),
        )


    def analyze_severity(self, image: np.ndarray, disease: str) -> SeverityResult:
        """Estimate disease severity from affected area and color variance."""
        if disease.lower() == "healthy":
            return SeverityResult(
                category="healthy_very_mild",
                score=0.02,
                affected_area_percentage=0.5,
            )

        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV) if len(image.shape) == 3 else image
        lower_brown = np.array([8, 30, 30])
        upper_brown = np.array([32, 255, 200])
        lesion_mask = cv2.inRange(hsv, lower_brown, upper_brown)

        total_pixels = lesion_mask.size
        affected_pixels = int(np.sum(lesion_mask > 0))
        affected_pct = min(round((affected_pixels / max(total_pixels, 1)) * 100 * 2.5, 1), 95.0)

        if affected_pct < 5.0:
            category = "healthy_very_mild"
            score = 0.05
        elif affected_pct < 20.0:
            category = "mild"
            score = 0.25
        elif affected_pct < 50.0:
            category = "moderate"
            score = 0.55
        else:
            category = "severe"
            score = 0.85

        return SeverityResult(
            category=category,
            score=round(score, 4),
            affected_area_percentage=round(affected_pct, 1),
        )

    def generate_segmentation(self, image: np.ndarray) -> SegmentationResult:
        """Generate dual-color leaf and lesion segmentation mask."""
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        lower_green = np.array([25, 30, 30])
        upper_green = np.array([90, 255, 255])
        leaf_mask = cv2.inRange(hsv, lower_green, upper_green)

        lower_brown = np.array([8, 40, 40])
        upper_brown = np.array([30, 255, 200])
        disease_mask = cv2.inRange(hsv, lower_brown, upper_brown)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        leaf_mask = cv2.morphologyEx(leaf_mask, cv2.MORPH_CLOSE, kernel)
        disease_mask = cv2.bitwise_and(disease_mask, cv2.dilate(leaf_mask, kernel, iterations=2))

        leaf_pixels = int(np.sum(leaf_mask > 0)) or 1
        affected_pixels = int(np.sum(disease_mask > 0))
        affected_pct = (affected_pixels / leaf_pixels) * 100

        overlay = image.copy()
        green_overlay = np.zeros_like(image)
        green_overlay[leaf_mask > 0] = [0, 160, 0]
        overlay = cv2.addWeighted(overlay, 0.75, green_overlay, 0.25, 0)

        red_overlay = np.zeros_like(image)
        red_overlay[disease_mask > 0] = [0, 0, 220]
        overlay = cv2.addWeighted(overlay, 0.8, red_overlay, 0.45, 0)

        return SegmentationResult(
            mask=disease_mask,
            overlay=overlay,
            affected_area_percentage=round(affected_pct, 1),
            leaf_area_pixels=leaf_pixels,
            affected_area_pixels=affected_pixels,
        )

    def generate_gradcam(self, image: np.ndarray, crop: str, disease: str) -> GradCAMResult:
        """Generate Grad-CAM activation heatmap from MobileNetV2."""
        if not self.loader.is_loaded or self.loader.model is None:
            from app.ml.providers.development import DevelopmentProvider
            return DevelopmentProvider().generate_gradcam(image, crop, disease)

        input_tensor = preprocess_for_mobilenet(image, device=self.loader.device)
        model = self.loader.get_model()
        gradcam = GradCAM(model)

        try:
            target_idx = None
            for i, c_name in enumerate(CLASS_NAMES):
                c_c, c_d = parse_class_label(c_name)
                if c_d.lower() == disease.lower() and (not crop or c_c.lower() == crop.lower()):
                    target_idx = i
                    break

            heatmap_gray, overlay_bgr, pred_idx, _ = gradcam.generate_overlay(
                original_bgr=image,
                input_tensor=input_tensor,
                target_class_idx=target_idx,
            )


            return GradCAMResult(
                heatmap=heatmap_gray,
                overlay=overlay_bgr,
                target_class=CLASS_NAMES[pred_idx],
                target_layer="backbone.features[18]",
            )
        finally:
            gradcam.remove_hooks()
