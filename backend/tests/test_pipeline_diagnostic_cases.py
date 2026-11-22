"""PlantDoc AI — 6 Core Pipeline Verification Test Cases

Executes the 6 test cases required by the prompt through the full FastAPI diagnosis pipeline:
TEST 1: Known healthy plant
TEST 2: Known diseased plant
TEST 3: Another known disease
TEST 4: Completely unrelated image
TEST 5: Low-quality plant image
TEST 6: Image from outside the training dataset
"""

import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
import json
from app.core.database import SessionLocal
from app.models.user import User
from app.services.diagnosis_service import DiagnosisService
from app.core.config import settings


def get_or_create_test_user(db):
    user = db.query(User).filter(User.email == "test@plantdoc.ai").first()
    if not user:
        user = User(
            email="test@plantdoc.ai",
            username="testuser",
            hashed_password="mock_password",
            full_name="ML Pipeline Tester",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def run_pipeline_test_cases():
    db = SessionLocal()
    user = get_or_create_test_user(db)
    service = DiagnosisService(db)

    print("\n" + "=" * 75)
    print("RUNNING 6 PIPELINE VERIFICATION TEST CASES")
    print("=" * 75)

    test_cases = [
        {
            "name": "TEST 1: Known healthy plant",
            "file": "uploads/0b0c8c367f6e48929683b0c34245c33b.png",
            "expected_behavior": "Plant identified as Potato; disease diagnosed as Healthy; high confidence; completed status",
            "crop_hint": "Potato",
        },
        {
            "name": "TEST 2: Known diseased plant (Tomato Late Blight)",
            "file": "uploads/0ca28129662245a1913aae9746d8dcb8.webp",
            "expected_behavior": "Plant identified as Tomato; disease diagnosed as Late Blight",
            "crop_hint": "Tomato",
        },
        {
            "name": "TEST 3: Another known disease (Apple Scab)",
            "file": "uploads/59808188b8e448dba2a18c5f44d71b08.jpg",
            "expected_behavior": "Plant identified as Apple; disease diagnosed as Apple Scab",
            "crop_hint": "Apple",
        },
        {
            "name": "TEST 4: Completely unrelated image (Non-plant object)",
            "file": "non_plant_synthetic.jpg",
            "expected_behavior": "Plant vision gate rejects image; plant_detected=False; status=no_plant",
            "crop_hint": None,
            "create_image": "metal_texture",
        },
        {
            "name": "TEST 5: Low-quality plant image (Heavy Blur / Low-light)",
            "file": "low_quality_plant.jpg",
            "expected_behavior": "Quality issues detected, lower quality score, uncertainty flagged",
            "crop_hint": "Tomato",
            "create_image": "blur_specimen",
        },
        {
            "name": "TEST 6: Image from outside the training dataset",
            "file": "uploads/8cf4d25278f0436dbb7eaa0b3f34a546.jpg",
            "expected_behavior": "General leaf evaluated honestly; appropriate confidence based on visual features",
            "crop_hint": None,
        }
    ]

    results = []

    for idx, tc in enumerate(test_cases, 1):
        print(f"\n--- {tc['name']} ---")
        
        # Prepare image bytes
        if tc.get("create_image") == "metal_texture":
            # Create completely non-plant image (gray geometric metal surface)
            img = np.zeros((300, 300, 3), dtype=np.uint8)
            img[:] = [128, 128, 128] # Pure gray
            # Add blue-grey grid lines
            for x in range(0, 300, 30):
                cv2.line(img, (x, 0), (x, 300), (180, 160, 140), 2)
                cv2.line(img, (0, x), (300, x), (180, 160, 140), 2)
            _, buf = cv2.imencode(".jpg", img)
            img_bytes = buf.tobytes()
            filename = "metal_texture.jpg"

        elif tc.get("create_image") == "blur_specimen":
            # Load real tomato leaf and apply heavy gaussian blur
            base = cv2.imread("uploads/0ca28129662245a1913aae9746d8dcb8.webp")
            if base is None:
                base = np.zeros((300, 300, 3), dtype=np.uint8)
                base[:, :] = [30, 120, 40]
            blurred = cv2.GaussianBlur(base, (45, 45), 0)
            # Reduce contrast and darken
            blurred = (blurred * 0.4).astype(np.uint8)
            _, buf = cv2.imencode(".jpg", blurred)
            img_bytes = buf.tobytes()
            filename = "low_quality_dark_blur.jpg"

        else:
            img_path = Path(tc["file"])
            if not img_path.exists():
                print(f"Warning: {img_path} not found, skipping...")
                continue
            with open(img_path, "rb") as f:
                img_bytes = f.read()
            filename = img_path.name

        # Run diagnosis through the full pipeline
        diagnosis = service.run_diagnosis(
            user_id=user.id,
            image_bytes=img_bytes,
            filename=filename,
            crop_hint=tc["crop_hint"],
        )

        # Parse alternatives payload
        alt_data = {}
        if diagnosis.disease_alternatives:
            try:
                alt_data = json.loads(diagnosis.disease_alternatives)
            except Exception:
                pass

        second_pred = alt_data.get("second_prediction") if isinstance(alt_data, dict) else None
        second_conf = alt_data.get("second_confidence") if isinstance(alt_data, dict) else None
        gap = alt_data.get("confidence_gap") if isinstance(alt_data, dict) else None

        res_record = {
            "test_case": tc["name"],
            "expected_behavior": tc["expected_behavior"],
            "actual_crop": diagnosis.crop_name,
            "actual_prediction": diagnosis.disease_name,
            "confidence": diagnosis.disease_confidence,
            "second_prediction": second_pred,
            "second_confidence": second_conf,
            "confidence_gap": gap,
            "status": diagnosis.status,
            "plant_detected": diagnosis.plant_detected,
            "quality_score": diagnosis.image_quality_score,
            "quality_issues": diagnosis.image_quality_issues,
            "duration_ms": diagnosis.inference_duration_ms,
        }
        results.append(res_record)

        print(f"  Status:             {diagnosis.status}")
        print(f"  Plant Detected:     {diagnosis.plant_detected} ({diagnosis.plant_detection_confidence})")
        print(f"  Crop:               {diagnosis.crop_name}")
        print(f"  Disease:            {diagnosis.disease_name}")
        print(f"  Confidence:         {diagnosis.disease_confidence}")
        print(f"  Second Prediction:  {second_pred} ({second_conf})")
        print(f"  Confidence Gap:     {gap}")
        print(f"  Quality Score:      {diagnosis.image_quality_score}")
        print(f"  Inference Duration: {diagnosis.inference_duration_ms} ms")

    db.close()

    print("\n" + "=" * 75)
    print("TEST CASES SUMMARY TABLE")
    print("=" * 75)
    print(f"{'Test Case':<32} | {'Prediction':<20} | {'Confidence':<10} | {'Gap':<8} | {'Status':<15}")
    print("-" * 75)
    for r in results:
        pred_str = f"{r['actual_crop']} - {r['actual_prediction']}" if r['actual_prediction'] else "No Disease"
        conf_str = f"{r['confidence']:.2%}" if r['confidence'] is not None else "N/A"
        gap_str = f"{r['confidence_gap']:.2%}" if r['confidence_gap'] is not None else "N/A"
        print(f"{r['test_case'][:32]:<32} | {pred_str[:20]:<20} | {conf_str:<10} | {gap_str:<8} | {r['status']:<15}")
    print("=" * 75)


if __name__ == "__main__":
    run_pipeline_test_cases()
