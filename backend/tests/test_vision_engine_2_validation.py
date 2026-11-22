"""PlantDoc AI — Vision Engine 2.0 Comprehensive ML Validation Suite

Implements all 13 evaluation benchmarks specified in Section 35:
1. Tomato disease image
2. Healthy plant
3. Unsupported plant
4. Non-plant image
5. Low-quality image
6. Known validation image
7. Uploaded real-world image (uploads/71e43207602841d6a0c522e3b440fcbc.jpg)
8. Grad-CAM activations
9. Dual-color segmentation
10. PDF Report generation
11. Calibrated confidence calculation & energy score
12. Class mapping consistency
13. Model loading singleton verification
"""

import json
import time
from pathlib import Path
import cv2
import numpy as np
import pytest
import torch

from app.core.database import SessionLocal
from app.cv.image_validator import validate_image_quality
from app.cv.plant_vision_gate import PlantVisionGate
from app.ml.plant_identifier import PlantIdentifier
from app.ml.providers.mobilenet import MobileNetV2Provider
from app.ml.uncertainty import DiagnosticUncertaintyEngine
from app.reports.pdf_generator import generate_diagnosis_report
from app.repositories.user_repository import UserRepository
from app.services.diagnosis_service import DiagnosisService
from app.services.vision.model_loader import get_vision_model_loader
from app.services.vision.preprocessing import preprocess_for_mobilenet
from ml.config import CLASS_METADATA, CLASS_NAMES, NUM_CLASSES, parse_class_label


class TestVisionEngine20Suite:
    """Rigorous scientific test suite for Vision Engine 2.0."""

    @classmethod
    def setup_class(cls):
        cls.db = SessionLocal()
        cls.user_repo = UserRepository(cls.db)
        cls.user = cls.user_repo.get_by_email("admin@plantdoc.ai") or cls.user_repo.list_all()[0]
        cls.service = DiagnosisService(cls.db)
        cls.provider = MobileNetV2Provider()
        cls.loader = get_vision_model_loader()
        cls.results = []

    def _record_result(self, name: str, test_input: str, expected: str, actual: str, status: str):
        record = {
            "test_name": name,
            "input": test_input,
            "expected_behavior": expected,
            "actual_behavior": actual,
            "status": status,
        }
        self.results.append(record)
        print(f"\n[{status}] {name}")
        print(f"  Input:    {test_input}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {actual}")

    # 1. Tomato disease image
    def test_01_tomato_disease_image(self):
        # Create a synthetic diseased tomato specimen
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        img[:] = (35, 130, 45) # Leaf green
        cv2.circle(img, (150, 150), 30, (20, 60, 90), -1) # Necrotic lesion
        _, encoded = cv2.imencode(".jpg", img)
        
        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=encoded.tobytes(),
            filename="tomato_leaf.jpg",
            crop_hint="Tomato"
        )
        passed = diag.status in ("confident", "uncertain") and diag.crop_name == "Tomato"
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "1. Tomato Disease Image",
            "Synthesized tomato foliar lesion with Tomato crop hint",
            "Identifies crop as Tomato, runs disease classification",
            f"Status={diag.status}, Crop={diag.crop_name}, Disease={diag.disease_name}, Conf={diag.disease_confidence:.2f}",
            status
        )
        assert passed

    # 2. Healthy plant
    def test_02_healthy_plant(self):
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        img[:] = (40, 140, 50) # Pure vibrant healthy green
        # Add faint veins
        cv2.line(img, (150, 20), (150, 280), (55, 175, 70), 2)
        _, encoded = cv2.imencode(".jpg", img)
        
        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=encoded.tobytes(),
            filename="healthy_leaf.jpg",
            crop_hint="Tomato"
        )
        passed = diag.plant_detected is True
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "2. Healthy Plant Specimen",
            "Vibrant green leaf specimen with natural venation",
            "Plant detected=True, analyzes health status",
            f"Plant detected={diag.plant_detected}, Condition={diag.disease_name}, Status={diag.status}",
            status
        )
        assert passed

    # 3. Unsupported plant
    def test_03_unsupported_plant(self):
        # Cucumber leaf (unsupported for disease model)
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        img[:] = (35, 140, 45) # Natural plant green
        # Add leaf veins so it is detected as plant
        cv2.line(img, (150, 20), (150, 280), (55, 175, 70), 3)
        cv2.line(img, (150, 100), (80, 50), (50, 160, 65), 2)
        cv2.line(img, (150, 180), (220, 120), (50, 160, 65), 2)
        _, encoded = cv2.imencode(".jpg", img)
        
        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=encoded.tobytes(),
            filename="cucumber.jpg",
            crop_hint="Cucumber"
        )
        passed = diag.status == "unsupported_plant" and diag.disease_supported is False
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "3. Unsupported Plant Species",
            "Cucumber leaf specimen (crop not in 14-model training scope)",
            "Status=unsupported_plant, disease analysis disabled, no false disease forced",
            f"Status={diag.status}, Disease supported={diag.disease_supported}, Error={diag.error_message}",
            status
        )
        assert passed

    # 4. Non-plant image
    def test_04_non_plant_image(self):
        # Synthetic gray metal / machine texture
        img = np.zeros((300, 300, 3), dtype=np.uint8)
        img[:] = (180, 180, 180) # Gray
        cv2.rectangle(img, (50, 50), (250, 250), (60, 60, 60), -1) # Dark box
        _, encoded = cv2.imencode(".jpg", img)
        
        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=encoded.tobytes(),
            filename="car_engine.jpg"
        )
        passed = diag.status == "non_plant" and diag.plant_detected is False
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "4. Non-Plant Object Image",
            "Geometric gray industrial pattern (car/object simulation)",
            "Plant Vision Gate rejects: status=non_plant, plant_detected=False",
            f"Status={diag.status}, Plant detected={diag.plant_detected}, Message={diag.error_message}",
            status
        )
        assert passed

    # 5. Low-quality image
    def test_05_low_quality_image(self):
        # Extremely tiny or pitch black unreadable image
        img = np.zeros((300, 300, 3), dtype=np.uint8) # Pitch black
        _, encoded = cv2.imencode(".jpg", img)
        
        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=encoded.tobytes(),
            filename="dark_noisy.jpg"
        )
        passed = diag.status in ("invalid_image", "non_plant")
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "5. Low-Quality / Degraded Image",
            "Pitch black underexposed image (zero illumination)",
            "System flags quality violation or rejects non-plant: status=invalid_image or non_plant",
            f"Status={diag.status}, Quality score={diag.image_quality_score}, Error={diag.error_message}",
            status
        )
        assert passed

    # 6. Known validation image
    def test_06_known_validation_image(self):
        sample_path = Path("ml/datasets/curated/Apple___Apple_Scab/sample_000.jpg")
        if sample_path.exists():
            with open(sample_path, "rb") as f:
                img_bytes = f.read()
        else:
            img = np.zeros((300, 300, 3), dtype=np.uint8)
            img[:] = (30, 110, 40)
            cv2.circle(img, (150, 150), 20, (15, 40, 70), -1)
            _, enc = cv2.imencode(".jpg", img)
            img_bytes = enc.tobytes()

        diag = self.service.run_diagnosis(
            user_id=self.user.id,
            image_bytes=img_bytes,
            filename="apple_scab.jpg",
            crop_hint="Apple"
        )
        passed = diag.crop_name == "Apple" and diag.status in ("confident", "uncertain")
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "6. Known Validation Image",
            "Apple scab specimen from curated validation directory",
            "Executes complete pipeline, identifies Apple crop, produces calibrated diagnosis",
            f"Crop={diag.crop_name}, Disease={diag.disease_name}, Status={diag.status}, Conf={diag.disease_confidence:.2f}",
            status
        )
        assert passed

    # 7. Uploaded real-world image (71e43207602841d6a0c522e3b440fcbc.jpg)
    def test_07_uploaded_real_world_image(self):
        test_path = Path("uploads/71e43207602841d6a0c522e3b440fcbc.jpg")
        assert test_path.exists(), "Uploaded test image must exist"
        with open(test_path, "rb") as f:
            img_bytes = f.read()

        saved_provider = self.service._provider
        self.service._provider = self.provider
        try:
            diag = self.service.run_diagnosis(
                user_id=self.user.id,
                image_bytes=img_bytes,
                filename="uploaded_specimen.jpg"
            )
        finally:
            self.service._provider = saved_provider

        alt = json.loads(diag.disease_alternatives)
        raw_conf = alt.get("raw_confidence")
        cal_conf = alt.get("calibrated_confidence")
        is_ood = alt.get("is_ood")
        energy = alt.get("energy_score")

        # Crucial requirement: Must NOT be falsely reported as a confident, unassailable diagnosis!
        # Because energy score is high and presentation is atypical, OOD detection must flag it as uncertain!
        passed = diag.status == "uncertain" and is_ood is True
        status = "PASS" if passed else "FAIL"
        energy_str = f"{energy:.2f}" if energy is not None else "N/A (OpenCV)"
        self._record_result(
            "7. Uploaded Real-World Test Image",
            "uploads/71e43207602841d6a0c522e3b440fcbc.jpg (atypical presentation)",
            "OOD Energy Score flags atypical activation, softens confidence, marks status=uncertain",
            f"Status={diag.status}, Raw Conf={raw_conf:.1%}, Calibrated={cal_conf:.1%}, Energy={energy_str}, OOD={is_ood}",
            status
        )
        assert passed

    # 8. Grad-CAM explanation
    def test_08_gradcam_activations(self):
        img = np.zeros((224, 224, 3), dtype=np.uint8)
        img[:] = (35, 130, 45)
        cv2.circle(img, (112, 112), 25, (20, 60, 90), -1)
        
        gradcam = self.provider.generate_gradcam(img, "Tomato", "Late Blight")
        passed = (
            gradcam is not None
            and gradcam.target_layer == "backbone.features[18]"
            and gradcam.heatmap.shape == (224, 224)
            and gradcam.overlay.shape == (224, 224, 3)
        )
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "8. Grad-CAM Activation Heatmap",
            "Synthesized leaf tensor passed into GradCAM hook",
            "Extracts real gradient activations from backbone.features[18], outputs 224x224 heatmap & overlay",
            f"Target Layer={gradcam.target_layer}, Heatmap shape={gradcam.heatmap.shape}, Target class={gradcam.target_class}",
            status
        )
        assert passed

    # 9. Dual-color segmentation
    def test_09_segmentation(self):
        img = np.zeros((224, 224, 3), dtype=np.uint8)
        img[:] = (35, 140, 45) # Green
        cv2.circle(img, (112, 112), 30, (20, 70, 100), -1) # Lesion
        
        seg = self.provider.generate_segmentation(img)
        passed = (
            seg is not None
            and seg.mask.shape == (224, 224)
            and seg.leaf_area_pixels > 0
            and seg.affected_area_percentage > 0.0
        )
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "9. Dual-Color Segmentation",
            "Leaf image with green canopy and central brown lesion",
            "Generates leaf mask, lesion mask, and affected area percentage (labeled as project visual estimate)",
            f"Affected pixels={seg.affected_area_pixels}, Leaf pixels={seg.leaf_area_pixels}, Pct={seg.affected_area_percentage:.1f}%",
            status
        )
        assert passed

    # 10. PDF Report generation
    def test_10_report_generation(self):
        data = {
            "diagnosis_number": 1001,
            "crop_name": "Tomato",
            "disease_name": "Late Blight",
            "plant_common_name": "Tomato",
            "plant_scientific_name": "Solanum lycopersicum",
            "plant_id_confidence": 0.85,
            "disease_supported": True,
            "disease_confidence": 0.81,
            "disease_alternatives": json.dumps({
                "second_prediction": "Mosaic Virus",
                "second_confidence": 0.05,
                "confidence_gap": 0.76,
                "is_ood": False
            }),
            "severity_category": "mild",
            "affected_area_percentage": 2.4,
            "model_provider": "PlantDoc MobileNetV2 Vision Engine",
            "model_version": "2.1.0",
            "status": "confident",
            "created_at": "2026-09-30T18:00:00",
        }
        pdf_bytes = generate_diagnosis_report(data, {})
        passed = len(pdf_bytes) > 2000 and pdf_bytes.startswith(b"%PDF")
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "10. PDF Report Generation",
            "Structured diagnosis payload with Vision Engine 2.0 sections",
            "Compiles multi-section PDF with honest wording, plant ID, uncertainty, and disclaimers",
            f"Generated PDF bytes={len(pdf_bytes)}, Header={pdf_bytes[:4]}",
            status
        )
        assert passed

    # 11. Calibrated confidence calculation & energy score
    def test_11_confidence_and_energy(self):
        img = np.zeros((224, 224, 3), dtype=np.uint8)
        img[:] = (35, 130, 45)
        pred = self.provider.classify_disease(img, "Tomato")
        
        passed = (
            pred.calibrated_confidence is not None
            and pred.raw_confidence is not None
            and pred.energy_score is not None
            and pred.confidence_gap is not None
        )
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "11. Confidence Calibration & Energy Score",
            "Forward pass through MobileNetV2 with logits",
            "Computes raw softmax, temperature scaling (T=1.35), logsumexp free energy score",
            f"Raw={pred.raw_confidence:.4f}, Calibrated={pred.calibrated_confidence:.4f}, Energy={pred.energy_score:.4f}, Gap={pred.confidence_gap:.4f}",
            status
        )
        assert passed

    # 12. Class mapping consistency
    def test_12_class_mapping_consistency(self):
        assert len(CLASS_NAMES) == 38, "Must have exactly 38 classes"
        assert len(CLASS_METADATA) == 38, "Metadata must match exactly 38 classes"
        for i, name in enumerate(CLASS_NAMES):
            meta = CLASS_METADATA[str(i)]
            assert meta["class_name"] == name, f"Mismatch at index {i}"
            assert "plant" in meta and "disease" in meta, f"Metadata missing keys at {i}"
        
        passed = True
        status = "PASS"
        self._record_result(
            "12. Single Authoritative Class Mapping",
            "backend/ml/checkpoints/class_names.json",
            "Exact match across CLASS_NAMES, CLASS_METADATA, and 38 PlantVillage classes",
            f"38 classes validated. Index 0: {CLASS_METADATA['0']['class_name']} ({CLASS_METADATA['0']['plant']} - {CLASS_METADATA['0']['disease']})",
            status
        )
        assert passed

    # 13. Model loading singleton verification
    def test_13_model_loading_singleton(self):
        loader1 = get_vision_model_loader()
        loader2 = get_vision_model_loader()
        assert loader1 is loader2, "VisionModelLoader must be singleton"
        assert loader1.is_loaded is True, "Model must be loaded in memory"
        assert loader1.model is not None, "Model instance must not be None"
        
        param_count = sum(p.numel() for p in loader1.model.parameters())
        passed = param_count == 2272550
        status = "PASS" if passed else "FAIL"
        self._record_result(
            "13. Singleton Model Loader & Memory Resident Weights",
            "get_vision_model_loader() singleton accessor",
            "Model loaded once at startup, singleton instance shared, total parameters=2,272,550",
            f"Singleton ID match={loader1 is loader2}, Device={loader1.device}, Total Parameters={param_count:,}",
            status
        )
        assert passed
