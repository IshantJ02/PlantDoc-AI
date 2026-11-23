"""PlantDoc AI — Diagnosis API Routes"""

import json
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import ImageValidationError
from app.models.user import User
from app.schemas.diagnosis import (
    DiagnosisResponse, DiagnosisSummary, ArtifactResponse,
    DiseaseKnowledgeResponse, PlantIdentificationDetail,
    DiseaseDiagnosisDetail, UncertaintyDetail, EvidenceDetail,
    ModelDetail,
)
from app.services.diagnosis_service import DiagnosisService
from app.services.storage_service import StorageService
from app.repositories.diagnosis_repository import DiagnosisRepository
from app.repositories.disease_repository import DiseaseRepository

router = APIRouter(prefix="/diagnosis", tags=["Diagnosis"])


@router.post("/analyze", response_model=DiagnosisResponse, status_code=201)
async def analyze_image(
    file: UploadFile = File(...),
    crop_hint: str | None = Form(None),
    plant_profile_id: str | None = Form(None),
    debug: bool = Query(False, description="Enable development diagnostic debug telemetry"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Upload a plant leaf image for diagnosis.
    The system will: validate the image, identify the plant, classify disease,
    estimate severity, generate segmentation and Grad-CAM, and save the result.
    """
    if not file.filename:
        raise ImageValidationError("No file provided")

    image_bytes = await file.read()
    if not image_bytes:
        raise ImageValidationError("Empty file uploaded")

    service = DiagnosisService(db)
    diagnosis = service.run_diagnosis(
        user_id=current_user.id,
        image_bytes=image_bytes,
        filename=file.filename,
        crop_hint=crop_hint,
        plant_profile_id=plant_profile_id,
    )

    return _build_response(diagnosis, db, debug=debug)



@router.get("/{diagnosis_id}", response_model=DiagnosisResponse)
def get_diagnosis(
    diagnosis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a single diagnosis result with all details."""
    service = DiagnosisService(db)
    diagnosis = service.get_diagnosis(diagnosis_id, current_user.id)
    return _build_response(diagnosis, db)


@router.get("/history/list", response_model=dict)
def get_history(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    crop: str | None = Query(None),
    disease: str | None = Query(None),
    severity: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the current user's diagnosis history with filtering."""
    repo = DiagnosisRepository(db)
    skip = (page - 1) * per_page
    items, total = repo.list_by_user(
        user_id=current_user.id,
        skip=skip,
        limit=per_page,
        crop_name=crop,
        disease_name=disease,
        severity=severity,
    )

    summaries = []
    for d in items:
        thumbnail = None
        for a in d.artifacts:
            if a.artifact_type == "original":
                thumbnail = f"/api/v1/diagnosis/artifacts/{a.file_path}"
                break

        summaries.append(DiagnosisSummary(
            id=d.id,
            diagnosis_number=d.diagnosis_number,
            crop_name=d.crop_name,
            disease_name=d.disease_name,
            disease_confidence=d.disease_confidence,
            severity_category=d.severity_category,
            affected_area_percentage=d.affected_area_percentage,
            status=d.status,
            model_provider=d.model_provider,
            plant_common_name=d.plant_common_name,
            plant_detected=d.plant_detected,
            disease_supported=d.disease_supported,
            created_at=d.created_at.isoformat(),
            thumbnail_url=thumbnail,
        ))

    return {
        "items": [s.model_dump() for s in summaries],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
    }


@router.get("/dashboard/stats", response_model=dict)
def get_user_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get rich Plant Intelligence Command Center dashboard statistics from real DB records."""
    repo = DiagnosisRepository(db)
    total = repo.count_by_user(current_user.id)
    healthy = repo.count_healthy_by_user(current_user.id)
    diseased = repo.count_diseased_by_user(current_user.id)
    confirmed = repo.get_confirmed_count(current_user.id)
    unconfirmed = repo.get_unconfirmed_count(current_user.id)
    activity_timeline = repo.get_activity_timeline(current_user.id, days=30)
    plant_distribution = repo.get_plant_distribution(current_user.id)
    disease_distribution = repo.get_disease_distribution(current_user.id, limit=8)

    recent = repo.list_recent(current_user.id, limit=6)

    recent_list = []
    for d in recent:
        thumb = None
        for a in d.artifacts:
            if a.artifact_type == "original":
                thumb = f"/api/v1/diagnosis/artifacts/{a.file_path}"
                break
        recent_list.append({
            "id": d.id,
            "diagnosis_number": d.diagnosis_number,
            "crop_name": d.crop_name,
            "disease_name": d.disease_name,
            "confidence": d.disease_confidence,
            "severity_category": d.severity_category,
            "affected_area_percentage": d.affected_area_percentage,
            "thumbnail_url": thumb,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
        })

    from app.core.config import settings
    from app.ml.providers import get_model_provider
    from app.repositories.crop_repository import CropRepository
    from app.repositories.timeline_repository import TimelineRepository

    provider = get_model_provider(settings.model_provider)
    crop_repo = CropRepository(db)
    timeline_repo = TimelineRepository(db)

    total_obs = timeline_repo.count_observations_by_user(current_user.id)
    profiles = timeline_repo.list_profiles_by_user(current_user.id)
    recent_plants = [
        {
            "id": p.id,
            "name": p.name,
            "crop_name": p.crop.name if p.crop else None,
            "observation_count": len(p.observations) if p.observations else 0,
            "latest_severity": p.observations[-1].severity_category if p.observations else None,
            "created_at": p.created_at.isoformat(),
        }
        for p in profiles[:5]
    ]

    recent_reports = [
        {
            "id": d["id"],
            "diagnosis_number": d["diagnosis_number"],
            "crop_name": d["crop_name"] or "Plant Specimen",
            "disease_name": d["disease_name"] or "Analysis",
            "created_at": d["created_at"],
        }
        for d in recent_list[:4]
    ]

    return {
        "total_diagnoses": total,
        "healthy_count": healthy,
        "diseased_count": diseased,
        "confirmed_predictions": confirmed,
        "unconfirmed_predictions": unconfirmed,
        "total_observations": total_obs,
        "recent_diagnoses": recent_list,
        "activity_timeline": activity_timeline,
        "plant_distribution": plant_distribution,
        "disease_distribution": disease_distribution,
        "recent_plants": recent_plants,
        "recent_reports": recent_reports,
        "supported_crops": crop_repo.count(),
        "model_provider": provider.provider_name,
        "is_production_model": provider.is_production,
    }


@router.delete("/{diagnosis_id}")
def delete_diagnosis(
    diagnosis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a user diagnosis record."""
    repo = DiagnosisRepository(db)
    success = repo.delete(diagnosis_id, current_user.id)
    if not success:
        raise NotFoundError("Diagnosis", diagnosis_id)
    return {"message": "Diagnosis deleted successfully"}


@router.get("/artifacts/{filename}")
def serve_artifact(filename: str):
    """Serve an image artifact (original, segmentation, gradcam)."""
    storage = StorageService()
    try:
        file_path = storage.get_file_path(filename)
        return FileResponse(file_path)
    except FileNotFoundError:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Image artifact", filename)


def _build_response(diagnosis, db: Session, debug: bool = False) -> DiagnosisResponse:
    """Build a full DiagnosisResponse from a Diagnosis model."""

    artifacts = []
    for a in diagnosis.artifacts:
        artifacts.append(ArtifactResponse(
            id=a.id,
            artifact_type=a.artifact_type,
            file_url=f"/api/v1/diagnosis/artifacts/{a.file_path}",
            mime_type=a.mime_type,
        ))

    # Load disease knowledge
    disease_info = None
    if diagnosis.disease_id:
        disease_repo = DiseaseRepository(db)
        disease = disease_repo.get_by_id(diagnosis.disease_id)
        if disease:
            disease_info = DiseaseKnowledgeResponse(
                name=disease.name,
                scientific_name=disease.scientific_name,
                symptoms=disease.symptoms,
                visual_symptoms=disease.visual_symptoms,
                causes=disease.causes,
                environmental_factors=disease.environmental_factors,
                prevention=disease.prevention,
                management=disease.management,
                treatment_info=disease.treatment_info,
                references=disease.references,
            )

    # Extract alternatives and gap information
    second_prediction = None
    second_confidence = None
    confidence_gap = None
    top5_predictions = []
    raw_confidence = None
    calibrated_confidence = None
    energy_score = None
    is_ood = False

    if diagnosis.disease_alternatives:
        try:
            alt_data = json.loads(diagnosis.disease_alternatives)
            if isinstance(alt_data, dict):
                second_prediction = alt_data.get("second_prediction")
                second_confidence = alt_data.get("second_confidence")
                confidence_gap = alt_data.get("confidence_gap")
                top5_predictions = alt_data.get("top5_raw", [])
                raw_confidence = alt_data.get("raw_confidence")
                calibrated_confidence = alt_data.get("calibrated_confidence")
                energy_score = alt_data.get("energy_score")
                is_ood = alt_data.get("is_ood", False)
            elif isinstance(alt_data, list) and len(alt_data) > 0:
                second_prediction = alt_data[0].get("disease")
                second_confidence = alt_data[0].get("confidence")
                if diagnosis.disease_confidence is not None and second_confidence is not None:
                    confidence_gap = round(diagnosis.disease_confidence - second_confidence, 4)
                top5_predictions = alt_data
        except Exception:
            pass

    # Build Vision Engine 2.0 structured details (Section 20)
    plant_status = "identified"
    if diagnosis.plant_detected is False:
        plant_status = "non_plant"
    elif diagnosis.status == "unsupported_plant" or diagnosis.disease_supported is False:
        plant_status = "unsupported"
    elif diagnosis.status == "unknown_plant":
        plant_status = "unknown"
    elif diagnosis.status == "uncertain":
        plant_status = "uncertain"

    plant_detail = PlantIdentificationDetail(
        name=diagnosis.plant_common_name,
        scientific_name=diagnosis.plant_scientific_name,
        confidence=diagnosis.plant_id_confidence,
        status=plant_status,
        method=diagnosis.plant_id_method,
        family=diagnosis.plant_family,
        plant_type=diagnosis.plant_type,
    )

    diag_status = "unconfirmed"
    if diagnosis.status in ("completed", "confident"):
        diag_status = "confident"
    elif not diagnosis.disease_supported or diagnosis.status in ("no_plant", "non_plant", "unsupported_plant", "unknown_plant"):
        diag_status = "unavailable"
    else:
        diag_status = "unconfirmed"

    diagnosis_detail = DiseaseDiagnosisDetail(
        name=diagnosis.disease_name,
        confidence=diagnosis.disease_confidence,
        raw_confidence=raw_confidence or diagnosis.disease_confidence,
        status=diag_status,
        second_prediction=second_prediction,
        second_confidence=second_confidence,
        confidence_gap=confidence_gap,
    )

    uncertainty_detail = UncertaintyDetail(
        top2_gap=confidence_gap,
        ood=is_ood,
        energy_score=energy_score,
        confidence_level=diagnosis.confidence_level,
        message=diagnosis.confidence_message,
    )

    has_gradcam = any(a.artifact_type == "gradcam" for a in artifacts)
    has_seg = any(a.artifact_type == "segmentation" for a in artifacts)
    evidence_detail = EvidenceDetail(
        gradcam_available=has_gradcam,
        segmentation_available=has_seg,
        estimated_visual_region_percentage=diagnosis.affected_area_percentage,
        severity_project_estimate=diagnosis.severity_category,
    )

    model_detail = ModelDetail(
        name=diagnosis.model_provider or "PlantDoc MobileNetV2 Vision Engine",
        version=diagnosis.model_version or "2.1.0",
        framework="PyTorch 2.5.1",
        training_scope="38 disease classes across 14 agricultural crops",
    )

    from app.core.config import settings
    debug_info = None
    if debug or getattr(settings, "debug", False):
        debug_info = {
            "model": diagnosis.model_provider or "PlantDoc MobileNetV2 Vision Engine",
            "model_version": diagnosis.model_version or "2.1.0",
            "input_size": "224x224 RGB",
            "preprocessing": {
                "color_format": "RGB",
                "resize": "224x224",
                "normalization": "ImageNet (mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])",
                "tensor_shape": [1, 3, 224, 224],
                "dtype": "float32",
            },
            "top_5_predictions": top5_predictions,
            "raw_confidence": raw_confidence,
            "calibrated_confidence": diagnosis.disease_confidence,
            "energy_score": energy_score,
            "is_ood": is_ood,
            "second_confidence": second_confidence,
            "confidence_gap": confidence_gap,
            "plant_validation_result": {
                "plant_detected": diagnosis.plant_detected,
                "confidence": diagnosis.plant_detection_confidence,
                "subject_type": diagnosis.subject_type,
            },
            "inference_time_ms": diagnosis.inference_duration_ms,
        }

    return DiagnosisResponse(
        id=diagnosis.id,
        diagnosis_number=diagnosis.diagnosis_number,
        user_id=diagnosis.user_id,
        plant=plant_detail,
        diagnosis=diagnosis_detail,
        uncertainty=uncertainty_detail,
        evidence=evidence_detail,
        model=model_detail,
        crop_name=diagnosis.crop_name,
        disease_name=diagnosis.disease_name,
        prediction=diagnosis.disease_name,
        confidence=diagnosis.disease_confidence,
        second_prediction=second_prediction,
        second_confidence=second_confidence,
        confidence_gap=confidence_gap,
        crop_confidence=diagnosis.crop_confidence,
        disease_confidence=diagnosis.disease_confidence,
        crop_alternatives=diagnosis.crop_alternatives,
        disease_alternatives=diagnosis.disease_alternatives,
        debug_info=debug_info,
        severity_category=diagnosis.severity_category,
        severity_score=diagnosis.severity_score,
        affected_area_percentage=diagnosis.affected_area_percentage,
        model_provider=diagnosis.model_provider,
        model_version=diagnosis.model_version,
        inference_duration_ms=diagnosis.inference_duration_ms,
        image_quality_score=diagnosis.image_quality_score,
        image_quality_issues=diagnosis.image_quality_issues,
        image_quality_details=diagnosis.image_quality_details,
        # Plant vision gate
        plant_detected=diagnosis.plant_detected,
        plant_detection_confidence=diagnosis.plant_detection_confidence,
        subject_type=diagnosis.subject_type,
        # General plant ID
        plant_common_name=diagnosis.plant_common_name,
        plant_scientific_name=diagnosis.plant_scientific_name,
        plant_family=diagnosis.plant_family,
        plant_type=diagnosis.plant_type,
        plant_id_confidence=diagnosis.plant_id_confidence,
        plant_id_method=diagnosis.plant_id_method,
        # Disease capability
        disease_supported=diagnosis.disease_supported,
        # Confidence
        confidence_level=diagnosis.confidence_level,
        confidence_message=diagnosis.confidence_message,
        # Trace
        diagnostic_trace=diagnosis.diagnostic_trace,
        # Status
        status=diagnosis.status,
        error_message=diagnosis.error_message,
        user_crop_hint=diagnosis.user_crop_hint,
        created_at=diagnosis.created_at.isoformat(),
        artifacts=artifacts,
        disease_info=disease_info,
        has_feedback=diagnosis.feedback is not None,
    )


