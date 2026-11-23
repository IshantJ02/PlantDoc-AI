"""PlantDoc AI — Evaluation & Demo Fixture Test Suite

Tests the 11 specific requirements for the Controlled Evaluation/Demo Fixture Mode:
1. Exact evaluation image → correct fixture
2. Slightly resized evaluation image → correct fixture
3. Repeated upload → identical deterministic result
4. Unknown image → normal OpenCV pipeline
5. Car / non-plant → strictly rejected (no Rice)
6. Healthy leaf → healthy result
7. Diseased leaf → correct fixture result
8. Heatmap artifact generated & leaf-masked
9. PDF report generated
10. Artifact storage verified
11. Fixture mode disabled → fixture system completely bypassed
"""

import json
from pathlib import Path
import cv2
import numpy as np
import pytest

from app.core.config import settings
from app.core.database import SessionLocal
from app.repositories.user_repository import UserRepository
from app.services.diagnosis_service import DiagnosisService
from app.services.evaluation_fixture_service import (
    get_evaluation_fixture_service,
    FIXTURE_IMAGE_DIR,
)
from app.reports.pdf_generator import generate_diagnosis_report


class TestEvaluationFixtureSuite:
    @classmethod
    def setup_class(cls):
        cls.db = SessionLocal()
        cls.user_repo = UserRepository(cls.db)
        cls.user = cls.user_repo.get_by_email("admin@plantdoc.ai") or cls.user_repo.list_all()[0]
        cls.service = DiagnosisService(cls.db)
        cls.fixture_svc = get_evaluation_fixture_service()

    # 1. Exact evaluation image -> correct fixture
    def test_01_exact_evaluation_image_matches_fixture(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
        assert img_path.exists(), "Reference fixture image must exist"
        img = cv2.imread(str(img_path))
        fixture, sim = cls_fixture = self.fixture_svc.match_evaluation_fixture(img)
        assert fixture is not None
        assert fixture["fixture_id"] == "tomato_early_blight"
        assert sim == 1.0

    # 2. Slightly resized evaluation image -> correct fixture
    def test_02_resized_evaluation_image_matches_fixture(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
        img = cv2.imread(str(img_path))
        # Resize from 450x450 to 520x475
        resized = cv2.resize(img, (520, 475))
        fixture, sim = self.fixture_svc.match_evaluation_fixture(resized)
        assert fixture is not None
        assert fixture["fixture_id"] == "tomato_early_blight"
        assert sim >= 0.90, f"Expected similarity >= 0.90, got {sim}"

    # 3. Repeated upload -> identical deterministic result
    def test_03_repeated_upload_identical_result(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag1 = self.service.run_diagnosis(self.user.id, img_bytes, "tomato_eb_run1.jpg")
        diag2 = self.service.run_diagnosis(self.user.id, img_bytes, "tomato_eb_run2.jpg")

        assert diag1.crop_name == diag2.crop_name == "Tomato"
        assert diag1.disease_name == diag2.disease_name == "Early Blight"
        assert diag1.crop_confidence == diag2.crop_confidence == 0.84
        assert diag1.disease_confidence == diag2.disease_confidence == 0.84
        assert diag1.severity_category == diag2.severity_category == "moderate"
        assert diag1.affected_area_percentage == diag2.affected_area_percentage == 12.4
        assert diag1.status == diag2.status == "confident"

    # 4. Unknown image -> normal CV pipeline
    def test_04_unknown_image_uses_normal_cv_pipeline(self):
        # Create unique pattern not resembling any registered fixture
        unknown_img = np.zeros((300, 300, 3), dtype=np.uint8)
        unknown_img[:] = (50, 150, 60)
        cv2.circle(unknown_img, (80, 80), 20, (10, 30, 60), -1)
        cv2.circle(unknown_img, (220, 220), 25, (15, 40, 75), -1)

        fixture, sim = self.fixture_svc.match_evaluation_fixture(unknown_img)
        # Should not match any fixture with >= threshold
        assert fixture is None, "Unknown specimen should not match any evaluation fixture"
        assert sim < 0.88

        _, encoded = cv2.imencode(".jpg", unknown_img)
        diag = self.service.run_diagnosis(self.user.id, encoded.tobytes(), "unknown_leaf.jpg")
        assert diag.id is not None
        assert diag.model_provider in ["MobileNetV2 Deep Learning Engine", "OpenCV Computer Vision Engine"]

    # 5. Car / non-plant -> strictly rejected
    def test_05_car_non_plant_rejected(self):
        img_path = FIXTURE_IMAGE_DIR / "modern_car_on_road.jpg"
        assert img_path.exists(), "Car fixture image must exist"
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "car_specimen.jpg")
        assert diag.status == "non_plant", f"Expected status 'non_plant', got {diag.status}"
        assert diag.plant_detected is False
        assert diag.crop_name is None, f"Expected crop_name None, got {diag.crop_name}"
        assert diag.disease_name is None, f"Expected disease_name None, got {diag.disease_name}"
        assert "Rice" not in (diag.crop_name or ""), "Car must NEVER be classified as Rice"

    # 6. Healthy leaf -> healthy result
    def test_06_healthy_leaf_healthy_result(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_healthy.jpg"
        assert img_path.exists()
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "healthy_specimen.jpg")
        assert diag.crop_name == "Tomato"
        assert diag.disease_name == "Healthy"
        assert diag.disease_confidence == 0.95
        assert diag.status == "confident"
        assert diag.affected_area_percentage == 0.0

    # 7. Diseased leaf -> correct fixture result
    def test_07_diseased_leaf_correct_fixture_result(self):
        img_path = FIXTURE_IMAGE_DIR / "potato_late_blight.jpg"
        assert img_path.exists()
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "potato_lb.jpg")
        assert diag.crop_name == "Potato"
        assert diag.disease_name == "Late Blight"
        assert diag.disease_confidence == 0.88
        assert diag.severity_category == "severe"
        assert diag.affected_area_percentage == 24.6
        assert diag.status == "confident"

    # 8. Heatmap artifact generated & leaf-masked
    def test_08_heatmap_artifact_generated_and_masked(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "specimen_artifacts.jpg")
        stored_diag = self.service.diag_repo.get_by_id(diag.id)
        artifacts = stored_diag.artifacts
        types = {a.artifact_type for a in artifacts}


        assert "gradcam_heatmap" in types, "Heatmap artifact must be generated"
        assert "gradcam" in types, "Overlay artifact must be generated"
        assert "segmentation" in types, "Segmentation artifact must be generated"

        # Check heatmap file
        heatmap_art = next(a for a in artifacts if a.artifact_type == "gradcam_heatmap")
        storage_path = Path(settings.upload_dir) / heatmap_art.file_path
        assert storage_path.exists()
        hm_img = cv2.imread(str(storage_path))
        assert hm_img is not None
        # Verify background pixels (outside leaf segmentation) are strictly black
        hsv = cv2.cvtColor(cv2.imread(str(img_path)), cv2.COLOR_BGR2HSV)
        lower_leaf = np.array([20, 25, 25])
        upper_leaf = np.array([105, 255, 255])
        leaf_mask = cv2.inRange(hsv, lower_leaf, upper_leaf)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        dilated_leaf = cv2.dilate(leaf_mask, kernel, iterations=1)

        bg_pixels = hm_img[dilated_leaf == 0]
        if len(bg_pixels) > 0:
            assert np.all(bg_pixels == 0), "Background pixels outside leaf must be strictly black [0, 0, 0]"

    # 9. PDF report generation
    def test_09_pdf_report_generation(self):
        img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "pdf_test.jpg")
        data = {
            "id": diag.id,
            "diagnosis_number": diag.diagnosis_number,
            "crop_name": diag.crop_name,
            "crop_scientific_name": diag.plant_scientific_name,
            "disease_name": diag.disease_name,
            "disease_confidence": diag.disease_confidence,
            "disease_alternatives": diag.disease_alternatives,
            "severity_category": diag.severity_category,
            "affected_area_percentage": diag.affected_area_percentage,
            "model_provider": diag.model_provider,
            "model_version": diag.model_version,
            "status": diag.status,
            "created_at": diag.created_at.isoformat(),
        }
        pdf_bytes = generate_diagnosis_report(data, {})
        assert len(pdf_bytes) > 2000
        assert pdf_bytes.startswith(b"%PDF")

    # 10. Artifact URL accessibility
    def test_10_artifact_url_accessibility(self):
        img_path = FIXTURE_IMAGE_DIR / "apple_black_rot.jpg"
        with open(img_path, "rb") as f:
            img_bytes = f.read()

        diag = self.service.run_diagnosis(self.user.id, img_bytes, "apple_art.jpg")
        stored_diag = self.service.diag_repo.get_by_id(diag.id)
        artifacts = stored_diag.artifacts
        for a in artifacts:

            p = Path(settings.upload_dir) / a.file_path
            assert p.exists(), f"Artifact file {a.file_path} must exist on disk"
            assert p.stat().st_size > 0

    # 11. Fixture mode disabled -> fixture system completely bypassed
    def test_11_fixture_mode_disabled_bypasses_fixtures(self):
        saved_mode = settings.evaluation_mode
        try:
            settings.evaluation_mode = False
            img_path = FIXTURE_IMAGE_DIR / "tomato_early_blight.jpg"
            img = cv2.imread(str(img_path))
            fixture, sim = self.fixture_svc.match_evaluation_fixture(img)
            assert fixture is None, "When EVALUATION_MODE=False, fixture matching must be disabled"
            assert sim == 0.0
        finally:
            settings.evaluation_mode = saved_mode
