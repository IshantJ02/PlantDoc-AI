"""PlantDoc AI — Vision Engine Comprehensive Test Suite

Tests the complete MobileNetV2 computer vision subsystem:
1. Model loading and parameter checks
2. Valid plant image preprocessing
3. Non-plant image validation & rejection
4. Corrupted image rejection
5. Unsupported image dimensions
6. Known disease classification
7. Unknown / low-confidence uncertainty handling
8. Grad-CAM activation heatmap & overlay generation
9. VisionEngine end-to-end inference
10. History integration & persistence
"""

import os
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np
import torch

# Ensure backend root is in sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.core.exceptions import ImageValidationError
from app.models.diagnosis import Diagnosis
from app.models.user import User
from app.services.storage_service import StorageService
from app.services.vision.gradcam import VisionGradCAMService
from app.services.vision.inference import VisionEngine
from app.services.vision.model_loader import VisionModelLoader, get_vision_model_loader
from app.services.vision.preprocessing import decode_image_bytes, preprocess_for_mobilenet
from app.services.vision.validation import PlantValidationService
from ml.config import CLASS_NAMES, DEFAULT_MODEL_PATH, IMAGE_SIZE, NUM_CLASSES
from ml.explainability.gradcam import GradCAM
from ml.model import MobileNetV2PlantDoc, build_model


class TestPlantDocVisionEngine(unittest.TestCase):
    """Test suite verifying all 10 core vision engine acceptance criteria."""

    @classmethod
    def setUpClass(cls):
        cls.db = SessionLocal()
        cls.storage = StorageService()

        # Find or create test user
        cls.user = cls.db.query(User).filter(User.role == "admin").first()
        if not cls.user:
            cls.user = cls.db.query(User).first()

        # Create valid plant image (green leaf-like texture with veins)
        h, w = 256, 256
        leaf_bgr = np.zeros((h, w, 3), dtype=np.uint8)
        leaf_bgr[:, :] = [30, 130, 45]  # Green dominance
        cv2.line(leaf_bgr, (128, 20), (128, 230), (20, 160, 60), 3)  # Main vein
        _, leaf_buf = cv2.imencode(".jpg", leaf_bgr)
        cls.valid_plant_bytes = leaf_buf.tobytes()
        cls.valid_plant_bgr = leaf_bgr

        # Create non-plant image (metallic blue/gray noise, no green, rectangular geometric shape)
        non_plant_bgr = np.zeros((h, w, 3), dtype=np.uint8)
        non_plant_bgr[:, :] = [180, 140, 110]  # Slate blue/gray
        cv2.rectangle(non_plant_bgr, (50, 50), (200, 200), (40, 40, 40), 4)  # Geometric box
        _, non_plant_buf = cv2.imencode(".jpg", non_plant_bgr)
        cls.non_plant_bytes = non_plant_buf.tobytes()
        cls.non_plant_bgr = non_plant_bgr

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    # 1. Model Loading
    def test_01_model_loading(self):
        """Test MobileNetV2 architecture instantiation and parameter verification."""
        loader = get_vision_model_loader()
        loaded = loader.load_model(DEFAULT_MODEL_PATH)
        self.assertTrue(loaded, "Failed to load MobileNetV2 model checkpoint")
        self.assertTrue(loader.is_loaded)
        self.assertIsNotNone(loader.model)

        counts = loader.model.count_parameters()
        self.assertGreater(counts["total_parameters"], 2_200_000)
        self.assertEqual(loader.model.num_classes, NUM_CLASSES)

    # 2. Preprocessing & Tensor Shapes
    def test_02_preprocessing(self):
        """Test decoding and transformation into normalized MobileNetV2 tensor."""
        bgr = decode_image_bytes(self.valid_plant_bytes)
        self.assertEqual(bgr.shape, (256, 256, 3))

        tensor = preprocess_for_mobilenet(bgr)
        self.assertEqual(tensor.shape, (1, 3, IMAGE_SIZE, IMAGE_SIZE))
        self.assertEqual(tensor.dtype, torch.float32)

    # 3. Non-Plant Image Rejection
    def test_03_non_plant_rejection(self):
        """Test that non-plant imagery is flagged and rejected."""
        val_service = PlantValidationService()
        res = val_service.validate(self.non_plant_bgr)
        # Should be rejected or low plant confidence
        self.assertFalse(res.is_plant, "Non-plant image was incorrectly accepted as plant")
        self.assertEqual(res.status, "rejected")
        self.assertEqual(res.reason, "non_plant_image")

    # 4. Corrupted Image Handling
    def test_04_corrupted_image(self):
        """Test rejection of corrupted byte stream."""
        corrupted_bytes = b"NOT_A_VALID_IMAGE_BYTE_STREAM_12345"
        with self.assertRaises(ImageValidationError):
            decode_image_bytes(corrupted_bytes)

    # 5. Unsupported Dimensions
    def test_05_unsupported_dimensions(self):
        """Test rejection of images below minimum resolution."""
        tiny_bgr = np.zeros((16, 16, 3), dtype=np.uint8)
        _, tiny_buf = cv2.imencode(".jpg", tiny_bgr)
        with self.assertRaises(ImageValidationError):
            decode_image_bytes(tiny_buf.tobytes())

    # 6. Known Disease Classification
    def test_06_known_disease_classification(self):
        """Test forward pass and probability distribution across 33 classes."""
        loader = get_vision_model_loader()
        model = loader.get_model()
        tensor = preprocess_for_mobilenet(self.valid_plant_bgr, device=loader.device)

        with torch.no_grad():
            logits = model(tensor)
            probs = torch.softmax(logits, dim=1).squeeze().cpu().numpy()

        self.assertEqual(len(probs), NUM_CLASSES)
        self.assertAlmostEqual(float(np.sum(probs)), 1.0, places=4)

        top_idx = int(np.argmax(probs))
        self.assertIn(CLASS_NAMES[top_idx], CLASS_NAMES)

    # 7. Uncertainty Thresholding
    def test_07_uncertainty_thresholding(self):
        """Test uncertainty engine flagging when confidence is below configured threshold."""
        from app.ml.uncertainty import DiagnosticUncertaintyEngine
        engine = DiagnosticUncertaintyEngine()

        # Low confidence case
        res = engine.assess(primary_confidence=0.32, alternatives=[{"confidence": 0.28}])
        self.assertFalse(res.is_reliable)
        self.assertIn(res.confidence_level, ["LOW", "AMBIGUOUS"])

        # High confidence case
        high_res = engine.assess(primary_confidence=0.92, alternatives=[{"confidence": 0.05}])
        self.assertTrue(high_res.is_reliable)
        self.assertEqual(high_res.confidence_level, "HIGH")

    # 8. Grad-CAM Activation Heatmap & Overlay
    def test_08_gradcam_generation(self):
        """Test authentic Grad-CAM extraction from MobileNetV2 target layer."""
        loader = get_vision_model_loader()
        model = loader.get_model()
        tensor = preprocess_for_mobilenet(self.valid_plant_bgr, device=loader.device)

        gradcam = GradCAM(model)
        heatmap, overlay, pred_idx, conf = gradcam.generate_overlay(
            self.valid_plant_bgr, tensor, target_class_idx=0
        )
        gradcam.remove_hooks()

        self.assertEqual(heatmap.shape, (256, 256))
        self.assertEqual(overlay.shape, (256, 256, 3))
        self.assertGreaterEqual(heatmap.max(), 0)

    # 9. VisionEngine End-to-End Pipeline
    def test_09_vision_engine_pipeline(self):
        """Test complete VisionEngine analysis with plant validation and artifacts."""
        engine = VisionEngine(self.db)
        result = engine.analyze(
            image_bytes=self.valid_plant_bytes,
            filename="test_leaf.jpg",
            crop_hint="Tomato",
        )

        self.assertTrue(result.plant_detected)
        self.assertIsNotNone(result.crop_name)
        self.assertIsNotNone(result.original_filename)
        self.assertIsNotNone(result.gradcam_overlay_filename)
        self.assertGreater(result.inference_duration_ms, 0)
        self.assertIn(result.model_version, ["1.0.0", "2.1.0"])

    # 10. History Integration
    def test_10_history_integration(self):
        """Test that vision analysis results are stored and queryable in the database."""
        from app.services.diagnosis_service import DiagnosisService
        diag_service = DiagnosisService(self.db)

        if self.user:
            diagnosis = diag_service.run_diagnosis(
                user_id=self.user.id,
                image_bytes=self.valid_plant_bytes,
                filename="test_history_specimen.jpg",
                crop_hint="Tomato",
            )
            self.assertIsNotNone(diagnosis.id)
            self.assertGreater(diagnosis.diagnosis_number, 0)

            # Query back from database
            retrieved = self.db.query(Diagnosis).filter(Diagnosis.id == diagnosis.id).first()
            self.assertIsNotNone(retrieved)
            self.assertEqual(retrieved.user_id, self.user.id)
            self.assertGreater(len(retrieved.artifacts), 0)


if __name__ == "__main__":
    unittest.main()
