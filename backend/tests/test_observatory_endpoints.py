"""PlantDoc AI — Model Observatory Endpoints Tests"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token


@pytest.fixture
def admin_client():
    client = TestClient(app)
    db = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == "admin").first()
        if not admin_user:
            # Create a test admin user if none exists
            from app.core.security import get_password_hash
            admin_user = User(
                email="test_observatory_admin@plantdoc.ai",
                username="observatory_admin",
                hashed_password=get_password_hash("AdminPass123!"),
                role="admin",
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)

        token = create_access_token({"sub": admin_user.id, "role": "admin"})
        client.headers["Authorization"] = f"Bearer {token}"
        return client
    finally:
        db.close()


def test_observatory_metrics(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    assert "accuracy" in data["summary"]
    assert "f1_macro" in data["summary"]
    assert data["summary"]["accuracy"] > 0


def test_observatory_confusion_matrix(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/confusion-matrix")
    assert res.status_code == 200
    data = res.json()
    assert "matrix" in data
    assert "classes" in data
    assert len(data["classes"]) == 33
    assert len(data["crops"]) == 7
    assert len(data["matrix"]) == 33
    assert "version_comparison" in data


def test_observatory_pipeline_telemetry(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/pipeline-telemetry")
    assert res.status_code == 200
    data = res.json()
    assert "stages" in data
    assert len(data["stages"]) == 9
    assert data["stages"][0]["name"] == "PlantVisionGate"
    assert data["stages"][5]["name"] == "MobileNetV2Classifier"
    assert "avg_duration_ms" in data["stages"][0]
    assert data["stages"][0]["status"] == "Operational"


def test_observatory_dataset_explorer(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/dataset-explorer")
    assert res.status_code == 200
    data = res.json()
    assert "benchmark_dataset" in data
    assert "model_dataset" in data
    assert "class_disparity_analysis" in data
    assert "crop_distribution" in data
    assert len(data["crop_distribution"]) == 7


def test_observatory_explainability_specimens(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/explainability-specimens?limit=5")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)


def test_observatory_reliability_metrics(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/reliability-metrics")
    assert res.status_code == 200
    data = res.json()
    assert "total_diagnoses" in data
    assert "completed_count" in data
    assert "confidence_histogram" in data
    assert len(data["confidence_histogram"]) > 0


def test_observatory_replay_candidates(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/replay-candidates?limit=10")
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "total" in data


def test_observatory_model_version_management(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/model-version-management")
    assert res.status_code == 200
    data = res.json()
    assert "active_model" in data
    assert "class_mapping" in data
    assert data["active_model"]["weights_file"] == "mobilenet_v2_plantdoc.pt"


def test_observatory_export_report_pdf(admin_client):
    res = admin_client.get("/api/v1/admin/observatory/export-report")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 1000
    # PDF Magic bytes: %PDF-
    assert res.content.startswith(b"%PDF-")
