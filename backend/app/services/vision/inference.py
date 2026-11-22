"""PlantDoc AI — PlantDoc Vision Engine

Central inference orchestrator implementing the full vision pipeline:
Image -> Validation -> Plant Gate -> Plant ID -> Disease Capability ->
MobileNetV2 Classification -> Confidence/Uncertainty Evaluation -> Grad-CAM -> Severity/Segmentation.
"""

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ImageValidationError
from app.core.logging import logger
from app.cv.image_validator import validate_image_quality
from app.cv.plant_region import PlantRegionEngine
from app.ml.capability_resolver import DiseaseCapabilityResolver
from app.ml.plant_identifier import PlantIdentifier
from app.ml.uncertainty import DiagnosticUncertaintyEngine
from app.services.storage_service import StorageService
from app.services.vision.gradcam import VisionGradCAMService
from app.services.vision.model_loader import get_vision_model_loader
from app.services.vision.preprocessing import decode_image_bytes, preprocess_for_mobilenet
from app.services.vision.validation import PlantValidationService
from ml.config import (
    CLASS_NAMES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    parse_class_label,
)


@dataclass
class VisionAnalysisResult:
    """Complete structured output from PlantDoc Vision Engine."""
    status: str  # "completed" | "uncertain" | "no_plant" | "unsupported_plant"
    plant_detected: bool
    plant_confidence: float
    subject_type: str
    rejection_reason: Optional[str] = None

    # Plant Identification
    plant_identified: bool = False
    plant_common_name: Optional[str] = None
    plant_scientific_name: Optional[str] = None
    plant_family: Optional[str] = None
    plant_type: Optional[str] = None
    plant_id_confidence: float = 0.0
    plant_id_method: str = "botanical_taxonomy"

    # Disease Capability
    disease_supported: bool = False
    crop_name: Optional[str] = None
    disease_name: Optional[str] = None
    class_label: Optional[str] = None
    disease_confidence: Optional[float] = None
    alternatives: List[Dict[str, Any]] = field(default_factory=list)

    # Uncertainty & Quality
    confidence_level: str = "LOW"
    confidence_message: str = ""
    image_quality_score: float = 1.0
    image_quality_issues: Optional[str] = None
    image_quality_details: Optional[str] = None

    # Severity & Segmentation
    severity_category: Optional[str] = None
    severity_score: Optional[float] = None
    affected_area_percentage: Optional[float] = None

    # Evidence Artifacts (filenames in StorageService)
    original_filename: Optional[str] = None
    gradcam_overlay_filename: Optional[str] = None
    gradcam_heatmap_filename: Optional[str] = None
    segmentation_filename: Optional[str] = None
    plant_region_filename: Optional[str] = None

    # Diagnostics Telemetry
    model_name: str = "PlantDoc MobileNetV2"
    model_version: str = "1.0.0"
    inference_duration_ms: int = 0
    diagnostic_trace: List[Dict[str, Any]] = field(default_factory=list)


class VisionEngine:
    """Production ML Inference Engine for PlantDoc AI."""

    def __init__(self, db: Session):
        self.db = db
        self.loader = get_vision_model_loader()
        self.validation_service = PlantValidationService()
        self.region_engine = PlantRegionEngine()
        self.plant_identifier = PlantIdentifier()
        self.capability_resolver = DiseaseCapabilityResolver(db)
        self.uncertainty_engine = DiagnosticUncertaintyEngine()
        self.gradcam_service = VisionGradCAMService()
        self.storage = StorageService()

        # Ensure model is resident in memory
        if not self.loader.is_loaded:
            self.loader.load_model()

    def analyze(
        self,
        image_bytes: bytes,
        filename: str,
        crop_hint: Optional[str] = None,
    ) -> VisionAnalysisResult:
        """Execute end-to-end computer vision and deep learning inference pipeline."""
        start_time = time.time()
        trace: List[Dict[str, Any]] = []

        def trace_event(event: str):
            elapsed = round((time.time() - start_time) * 1000)
            trace.append({
                "event": event,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "elapsed_ms": elapsed,
            })

        # =========================================================
        # 1. Save Original Image & Decode
        # =========================================================
        trace_event("Image received")
        stored_filename, mime_type = self.storage.save_upload(image_bytes, filename)
        image_bgr = decode_image_bytes(image_bytes)
        trace_event("Image decoded and stored")

        # =========================================================
        # 2. Image Quality Analysis
        # =========================================================
        quality = validate_image_quality(image_bgr)
        quality_issues = "; ".join(quality.issues + quality.warnings) if (quality.issues or quality.warnings) else None
        quality_details = json.dumps([
            {"name": d.name, "score": d.score, "label": d.label, "detail": d.detail}
            for d in quality.dimensions
        ])
        trace_event("Image quality analyzed")

        # =========================================================
        # 3. Plant vs Non-Plant Validation Gate
        # =========================================================
        val_result = self.validation_service.validate(image_bgr)
        trace_event("Plant validation completed")

        if not val_result.is_plant:
            duration_ms = int((time.time() - start_time) * 1000)
            trace_event("Pipeline stopped: Non-plant image rejected")
            return VisionAnalysisResult(
                status="no_plant",
                plant_detected=False,
                plant_confidence=val_result.confidence,
                subject_type=val_result.subject_type,
                rejection_reason=val_result.message,
                original_filename=stored_filename,
                image_quality_score=float(quality.overall_score),
                image_quality_issues=quality_issues,
                image_quality_details=quality_details,
                model_name=self.loader.metadata.get("model_name", "PlantDoc MobileNetV2"),
                model_version=self.loader.metadata.get("version", "1.0.0"),
                inference_duration_ms=duration_ms,
                diagnostic_trace=trace,
            )

        # =========================================================
        # 4. Plant Region Extraction
        # =========================================================
        region = self.region_engine.extract(image_bgr)
        trace_event("Plant region extracted")

        # Save region mask artifact
        plant_region_filename = None
        if region.mask is not None:
            _, r_buf = cv2.imencode(".png", region.mask)
            plant_region_filename = self.storage.save_artifact(r_buf.tobytes(), "plant_region", ".png")

        analysis_roi = region.roi if region.region_confidence > 0.4 else image_bgr

        # =========================================================
        # 5. General Plant Identification
        # =========================================================
        plant_id = self.plant_identifier.identify(
            analysis_roi,
            subject_type=val_result.subject_type,
            crop_hint=crop_hint,
        )
        trace_event("Plant identification completed")

        # =========================================================
        # 6. Disease Capability Check
        # =========================================================
        check_name = crop_hint if crop_hint else plant_id.common_name
        cap_result = self.capability_resolver.check(check_name)
        trace_event("Disease capability resolved")

        crop_name = cap_result.matched_crop_name if cap_result.is_supported else plant_id.common_name

        # If plant is not supported by disease model:
        if not cap_result.is_supported:
            duration_ms = int((time.time() - start_time) * 1000)
            trace_event("Pipeline resolved: Plant identified, disease analysis unsupported")
            return VisionAnalysisResult(
                status="unsupported_plant",
                plant_detected=True,
                plant_confidence=val_result.confidence,
                subject_type=val_result.subject_type,
                plant_identified=plant_id.identified,
                plant_common_name=plant_id.common_name,
                plant_scientific_name=plant_id.scientific_name,
                plant_family=plant_id.family,
                plant_type=plant_id.plant_type,
                plant_id_confidence=float(plant_id.confidence),
                plant_id_method=plant_id.method,
                disease_supported=False,
                crop_name=crop_name,
                original_filename=stored_filename,
                plant_region_filename=plant_region_filename,
                image_quality_score=float(quality.overall_score),
                image_quality_issues=quality_issues,
                image_quality_details=quality_details,
                model_name=self.loader.metadata.get("model_name", "PlantDoc MobileNetV2"),
                model_version=self.loader.metadata.get("version", "1.0.0"),
                inference_duration_ms=duration_ms,
                diagnostic_trace=trace,
            )

        # =========================================================
        # 7. MobileNetV2 Disease Classification
        # =========================================================
        input_tensor = preprocess_for_mobilenet(image_bgr, device=self.loader.device)

        if self.loader.is_loaded and self.loader.model is not None:
            model = self.loader.get_model()
            with torch.no_grad():
                logits = model(input_tensor)
                probabilities = F.softmax(logits, dim=1).squeeze().cpu().numpy()

            prob_sum = float(np.sum(probabilities))
            top_indices = np.argsort(probabilities)[::-1]

            logger.info("=" * 50)
            logger.info("TOP PREDICTIONS (VisionEngine MobileNetV2 Inference):")
            for rank, idx in enumerate(top_indices[:5], 1):
                c_n, d_n = parse_class_label(CLASS_NAMES[idx])
                logger.info(f"  {rank}. class_name = {CLASS_NAMES[idx]} | probability = {probabilities[idx]:.4f} ({c_n} - {d_n})")
            logger.info(f"Probabilities sum: {prob_sum:.4f}")
            logger.info("=" * 50)

            top1_idx = int(top_indices[0])
            top1_conf = float(probabilities[top1_idx])
            top1_class = CLASS_NAMES[top1_idx]

            # Build alternatives
            alternatives = []
            for idx in top_indices[1:5]:
                c_n, d_n = parse_class_label(CLASS_NAMES[idx])
                alternatives.append({
                    "class_name": CLASS_NAMES[idx],
                    "crop": c_n,
                    "disease": d_n,
                    "confidence": round(float(probabilities[idx]), 4),
                })

            pred_crop, pred_disease = parse_class_label(top1_class)
            trace_event("MobileNetV2 neural inference completed")


            # =====================================================
            # 8. Grad-CAM Visual Explainability
            # =====================================================
            gradcam_heatmap_file, gradcam_overlay_file = self.gradcam_service.generate_and_save(
                image_bgr=image_bgr,
                input_tensor=input_tensor,
                target_class_idx=top1_idx,
            )
            trace_event("Grad-CAM explainability generated")

        else:
            # Fallback if model weights failed to load
            logger.warning("MobileNetV2 not in memory. Using heuristic fallback.")
            from app.ml.providers.development import DevelopmentProvider
            dev = DevelopmentProvider()
            pred = dev.classify_disease(image_bgr, crop_name)
            pred_crop = crop_name
            pred_disease = pred.disease
            top1_conf = pred.confidence
            top1_class = pred.class_label
            alternatives = pred.alternatives
            gradcam_heatmap_file = None
            gradcam_overlay_file = None
            trace_event("Fallback heuristic inference executed")

        # =========================================================
        # 9. Uncertainty Assessment & Confidence Thresholding
        # =========================================================
        threshold = getattr(settings, "model_confidence_threshold", DEFAULT_CONFIDENCE_THRESHOLD)
        uncertainty = self.uncertainty_engine.assess(
            primary_confidence=top1_conf,
            alternatives=alternatives,
            task="disease",
        )
        trace_event("Uncertainty assessment completed")

        # Determine diagnostic status
        if top1_conf >= threshold and uncertainty.is_reliable:
            status = "completed"
            conf_msg = "The diagnostic model identified this condition with high statistical confidence."
        else:
            status = "uncertain"
            conf_msg = (
                "PlantDoc could not confidently confirm this specific condition. "
                "Consider capturing a clearer, well-lit image or consulting an agricultural extension specialist."
            )

        # =========================================================
        # 10. Severity & Lesion Segmentation Analysis
        # =========================================================
        hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        lower_brown = np.array([8, 30, 30])
        upper_brown = np.array([32, 255, 200])
        lesion_mask = cv2.inRange(hsv, lower_brown, upper_brown)

        total_pixels = lesion_mask.size
        affected_pixels = int(np.sum(lesion_mask > 0))
        affected_pct = min(round((affected_pixels / max(total_pixels, 1)) * 100 * 2.5, 1), 95.0)

        if affected_pct < 5.0 or "healthy" in pred_disease.lower():
            severity_cat = "healthy_very_mild"
            severity_score = 0.05
        elif affected_pct < 20.0:
            severity_cat = "mild"
            severity_score = 0.25
        elif affected_pct < 50.0:
            severity_cat = "moderate"
            severity_score = 0.55
        else:
            severity_cat = "severe"
            severity_score = 0.85

        # Save segmentation mask artifact
        seg_filename = None
        if lesion_mask is not None:
            _, s_buf = cv2.imencode(".png", lesion_mask)
            seg_filename = self.storage.save_artifact(s_buf.tobytes(), "segmentation", ".png")

        trace_event("Severity and segmentation completed")

        duration_ms = int((time.time() - start_time) * 1000)
        trace_event("Complete diagnosis assembled")

        return VisionAnalysisResult(
            status=status,
            plant_detected=True,
            plant_confidence=val_result.confidence,
            subject_type=val_result.subject_type,
            plant_identified=plant_id.identified,
            plant_common_name=plant_id.common_name,
            plant_scientific_name=plant_id.scientific_name,
            plant_family=plant_id.family,
            plant_type=plant_id.plant_type,
            plant_id_confidence=float(plant_id.confidence),
            plant_id_method=plant_id.method,
            disease_supported=True,
            crop_name=pred_crop,
            disease_name=pred_disease,
            class_label=top1_class,
            disease_confidence=round(top1_conf, 4),
            alternatives=alternatives,
            confidence_level=uncertainty.confidence_level,
            confidence_message=conf_msg,
            image_quality_score=float(quality.overall_score),
            image_quality_issues=quality_issues,
            image_quality_details=quality_details,
            severity_category=severity_cat,
            severity_score=severity_score,
            affected_area_percentage=affected_pct,
            original_filename=stored_filename,
            gradcam_overlay_filename=gradcam_overlay_file,
            gradcam_heatmap_filename=gradcam_heatmap_file,
            segmentation_filename=seg_filename,
            plant_region_filename=plant_region_filename,
            model_name=self.loader.metadata.get("model_name", "PlantDoc MobileNetV2"),
            model_version=self.loader.metadata.get("version", "1.0.0"),
            inference_duration_ms=duration_ms,
            diagnostic_trace=trace,
        )
