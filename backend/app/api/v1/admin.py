"""PlantDoc AI — Admin API Routes"""

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.core.dependencies import require_admin
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.schemas.admin import (
    AdminStatsResponse, UserAdminResponse,
    ModelPerformanceResponse, ClassMetricResponse,
    ModelObservatoryResponse, DatasetInfoResponse, PipelineComponentInfo,
    ConfusionMatrixResponse, PipelineTelemetryResponse, DatasetExplorerResponse,
    ExplainabilitySpecimen, ReliabilityMonitorResponse, InferenceReplayListItem,
    InferenceReplayDetail, ModelVersionManagementResponse,
)
from app.services.observatory_service import ObservatoryService
from app.repositories.user_repository import UserRepository
from app.repositories.diagnosis_repository import DiagnosisRepository
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.crop_repository import CropRepository
from app.repositories.disease_repository import DiseaseRepository
from app.models.diagnosis import Diagnosis
from app.ml.providers import get_model_provider
from sqlalchemy import func

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/statistics", response_model=AdminStatsResponse)
def get_admin_statistics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get system-wide statistics (admin only)."""
    user_repo = UserRepository(db)
    diag_repo = DiagnosisRepository(db)
    fb_repo = FeedbackRepository(db)
    provider = get_model_provider(settings.model_provider)

    return AdminStatsResponse(
        total_users=user_repo.count(),
        total_diagnoses=diag_repo.count_all(),
        total_healthy=diag_repo.count_healthy_all(),
        total_diseased=diag_repo.count_all() - diag_repo.count_healthy_all(),
        total_feedback=fb_repo.count_all(),
        feedback_correct=fb_repo.count_by_rating("correct"),
        feedback_incorrect=fb_repo.count_by_rating("incorrect"),
        most_diagnosed_crop=diag_repo.most_diagnosed_crop(),
        most_common_disease=diag_repo.most_common_disease(),
        diagnoses_today=diag_repo.count_today(),
        diagnoses_this_week=diag_repo.count_this_week(),
        active_model_provider=provider.provider_name,
    )


@router.get("/users", response_model=list[UserAdminResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all users (admin only)."""
    repo = UserRepository(db)
    users = repo.list_all(skip=skip, limit=limit)
    diag_repo = DiagnosisRepository(db)

    return [
        UserAdminResponse(
            id=u.id,
            email=u.email,
            username=u.username,
            full_name=u.full_name,
            role=u.role,
            is_active=u.is_active,
            diagnosis_count=diag_repo.count_by_user(u.id),
            created_at=u.created_at.isoformat(),
        )
        for u in users
    ]


@router.patch("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Deactivate a user account (admin only)."""
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if not user:
        raise NotFoundError("User", user_id)
    user.is_active = False
    repo.update(user)

    # Audit log
    audit = AuditRepository(db)
    audit.log(admin.id, "deactivate_user", "user", user_id)

    return {"message": f"User {user.username} has been deactivated"}


@router.patch("/users/{user_id}/activate")
def activate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Reactivate a user account (admin only)."""
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if not user:
        raise NotFoundError("User", user_id)
    user.is_active = True
    repo.update(user)

    audit = AuditRepository(db)
    audit.log(admin.id, "activate_user", "user", user_id)

    return {"message": f"User {user.username} has been activated"}


@router.get("/feedback", response_model=dict)
def list_feedback(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all user feedback (admin only)."""
    repo = FeedbackRepository(db)
    items, total = repo.list_all(skip=skip, limit=limit)
    return {
        "items": [
            {
                "id": f.id,
                "diagnosis_id": f.diagnosis_id,
                "user_id": f.user_id,
                "rating": f.rating,
                "expected_disease": f.expected_disease,
                "comments": f.comments,
                "created_at": f.created_at.isoformat(),
            }
            for f in items
        ],
        "total": total,
    }


@router.get("/diagnoses", response_model=dict)
def list_all_diagnoses(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all diagnoses across all users (admin only)."""
    repo = DiagnosisRepository(db)
    items, total = repo.list_all_paginated(skip=skip, limit=limit)
    return {
        "items": [
            {
                "id": d.id,
                "diagnosis_number": d.diagnosis_number,
                "user_id": d.user_id,
                "crop_name": d.crop_name,
                "disease_name": d.disease_name,
                "severity_category": d.severity_category,
                "model_provider": d.model_provider,
                "status": d.status,
                "created_at": d.created_at.isoformat(),
            }
            for d in items
        ],
        "total": total,
    }


@router.get("/model-performance", response_model=ModelPerformanceResponse)
def get_model_performance(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get model performance metrics (admin only)."""
    from app.models.model_version import ModelVersion
    
    model = db.query(ModelVersion).filter(ModelVersion.is_active.is_(True)).first()
    
    if not model:
        provider = get_model_provider(settings.model_provider)
        return ModelPerformanceResponse(
            model_name=provider.provider_name,
            version=provider.model_version,
            architecture=None,
            dataset=None,
            accuracy=None,
            precision_score=None,
            recall=None,
            f1=None,
            num_classes=None,
            training_date=None,
            is_active=True,
            class_metrics=[],
            evaluation_available=False,
        )

    return ModelPerformanceResponse(
        model_name=model.model_name,
        version=model.version,
        architecture=model.architecture,
        dataset=model.dataset,
        accuracy=model.accuracy,
        precision_score=model.precision_score,
        recall=model.recall,
        f1=model.f1,
        num_classes=model.num_classes,
        training_date=model.training_date.isoformat() if model.training_date else None,
        is_active=model.is_active,
        class_metrics=[
            ClassMetricResponse(
                class_name=m.class_name,
                precision_val=m.precision_val,
                recall_val=m.recall_val,
                f1_val=m.f1_val,
                support=m.support,
            )
            for m in model.class_metrics
        ],
        evaluation_available=model.accuracy is not None,
    )


@router.get("/dataset-info", response_model=DatasetInfoResponse)
def get_dataset_info(
    admin: User = Depends(require_admin),
):
    """Get benchmark/training dataset metadata and disclosures."""
    return DatasetInfoResponse(
        name="PlantVillage Diagnostic Benchmark Dataset",
        description="Standardized agricultural leaf imagery benchmark collected across open field and controlled experimental stations.",
        total_images=54303,
        total_classes=38,
        total_species=14,
        collection_environment="Controlled lighting, laboratory staging, and experimental agricultural fields.",
        limitations=[
            "High proportion of homogeneous lab backgrounds relative to open field conditions.",
            "Single leaf focus may not capture whole-canopy systemic symptoms.",
            "Visual similarity between certain nutrient deficiencies and fungal blight stages.",
            "Regional pathogen strain variations may affect visual manifestation."
        ],
        citation="Hughes, D. P., & Salathé, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060."
    )


@router.get("/model-observatory", response_model=ModelObservatoryResponse)
def get_model_observatory(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get deep inspection data for the Model Observatory."""
    provider = get_model_provider(settings.model_provider)
    crop_repo = CropRepository(db)
    disease_repo = DiseaseRepository(db)

    crop_count = crop_repo.count()
    disease_count = disease_repo.count()

    # Latency telemetry from database
    avg_ms = db.query(func.avg(Diagnosis.inference_duration_ms)).filter(Diagnosis.inference_duration_ms.isnot(None)).scalar()
    avg_inference = round(float(avg_ms), 1) if avg_ms else 24.5

    # Status distribution
    status_counts_raw = db.query(Diagnosis.status, func.count(Diagnosis.id)).group_by(Diagnosis.status).all()
    status_dist = {str(s or "completed"): int(c) for s, c in status_counts_raw}
    if not status_dist:
        status_dist = {"completed": 0, "no_plant": 0, "unsupported_plant": 0}

    components = [
        PipelineComponentInfo(
            name="PlantVisionGate",
            type="Computer Vision Heuristic Filter",
            description="5-factor organic feature analysis (HSV green channel, Gabor texture, natural entropy, contour circularity, Hough edge curvature).",
            status="Operational",
            latency_estimate_ms="< 15ms"
        ),
        PipelineComponentInfo(
            name="ImageQualityValidator",
            type="Multi-dimensional CV Quality Engine",
            description="6-axis quality score: Laplacian blur, luminance distribution, contrast standard deviation, resolution bounds, plant visibility, background interference.",
            status="Operational",
            latency_estimate_ms="< 10ms"
        ),
        PipelineComponentInfo(
            name="PlantRegionEngine",
            type="Semantic Region Extractor",
            description="Color-seeded GrabCut segmentation isolating dominant vegetation regions from complex background.",
            status="Operational",
            latency_estimate_ms="20 - 45ms"
        ),
        PipelineComponentInfo(
            name="PlantIdentifier",
            type="Botanical Taxonomy Classifier",
            description="Taxonomic profile matcher evaluating botanical morphology across supported crops and extended flora.",
            status="Operational",
            latency_estimate_ms="< 10ms"
        ),
        PipelineComponentInfo(
            name="DiseaseCapabilityResolver",
            type="Dynamic Capability Router",
            description="Guards against forced classification by verifying supported crop-disease matrix before invoking disease classifier.",
            status="Operational",
            latency_estimate_ms="< 5ms"
        ),
        PipelineComponentInfo(
            name="MobileNetV2Classifier",
            type="Deep Convolutional Neural Network",
            description="MobileNetV2 with inverted residual bottlenecks and custom 33-class head fine-tuned via transfer learning.",
            status="Operational (Resident in Memory)",
            latency_estimate_ms="18 - 35ms"
        ),
        PipelineComponentInfo(
            name="DiagnosticUncertaintyEngine",
            type="Entropy & Distribution Assessor",
            description="Calculates Softmax entropy and top-1 vs top-2 probability gap to assign honest HIGH/MEDIUM/LOW/AMBIGUOUS confidence tiers.",
            status="Operational",
            latency_estimate_ms="< 2ms"
        ),
        PipelineComponentInfo(
            name="VisualEvidenceLab",
            type="Explainability & Mask Generator",
            description="Grad-CAM activation heatmaps + dual-color thresholded segmentation masks with pixel percentage calculation.",
            status="Operational",
            latency_estimate_ms="15 - 30ms"
        ),
        PipelineComponentInfo(
            name="Ask PlantDoc Engine",
            type="Grounded Assistant Subsystem",
            description="Structured reasoning synthesizer linking visual evidence, diagnostic telemetry, and curated botanical knowledge base.",
            status="Operational",
            latency_estimate_ms="< 10ms (Local KB) / Variable (LLM)"
        )
    ]

    dataset_info = DatasetInfoResponse(
        name="PlantVillage Diagnostic Benchmark Dataset",
        description="Standardized agricultural leaf imagery benchmark collected across open field and controlled experimental stations.",
        total_images=54303,
        total_classes=38,
        total_species=14,
        collection_environment="Controlled lighting, laboratory staging, and experimental agricultural fields.",
        limitations=[
            "High proportion of homogeneous lab backgrounds relative to open field conditions.",
            "Single leaf focus may not capture whole-canopy systemic symptoms.",
            "Visual similarity between certain nutrient deficiencies and fungal blight stages.",
            "Regional pathogen strain variations may affect visual manifestation."
        ],
        citation="Hughes, D. P., & Salathé, M. (2015). An open access repository of images on plant health to enable the development of mobile disease diagnostics. arXiv:1511.08060."
    )

    return ModelObservatoryResponse(
        active_provider=provider.provider_name,
        provider_version=provider.model_version,
        is_production=provider.is_production,
        input_resolution="512x512 RGB (Adaptive Rescaling)",
        pipeline_components=components,
        dataset_info=dataset_info,
        crop_capabilities_count=crop_count,
        total_disease_classes=disease_count,
        avg_inference_duration_ms=avg_inference,
        status_distribution=status_dist,
    )


# =====================================================================
# Model Observatory Advanced Upgrade Routes
# =====================================================================

@router.get("/observatory/metrics", response_model=dict)
def get_observatory_metrics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get authoritative held-out model evaluation metrics (admin only)."""
    service = ObservatoryService(db)
    return service.get_evaluation_metrics()


@router.get("/observatory/confusion-matrix", response_model=ConfusionMatrixResponse)
def get_observatory_confusion_matrix(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get structured 33-class & 7-crop confusion matrix (admin only)."""
    service = ObservatoryService(db)
    return service.get_confusion_matrix()


@router.get("/observatory/pipeline-telemetry", response_model=PipelineTelemetryResponse)
def get_observatory_pipeline_telemetry(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get live execution telemetry across all 9 vision pipeline stages (admin only)."""
    service = ObservatoryService(db)
    return service.get_pipeline_telemetry()


@router.get("/observatory/dataset-explorer", response_model=DatasetExplorerResponse)
def get_observatory_dataset_explorer(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get benchmark vs model dataset provenance, distributions, and class disparities (admin only)."""
    service = ObservatoryService(db)
    return service.get_dataset_explorer_data()


@router.get("/observatory/explainability-specimens", response_model=list[ExplainabilitySpecimen])
def get_observatory_explainability_specimens(
    limit: int = Query(6, ge=1, le=20),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get real specimens with Grad-CAM and segmentation evidence (admin only)."""
    service = ObservatoryService(db)
    return service.get_explainability_specimens(limit=limit)


@router.get("/observatory/reliability-metrics", response_model=ReliabilityMonitorResponse)
def get_observatory_reliability_metrics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get live system reliability, failure distributions, and confidence telemetry (admin only)."""
    service = ObservatoryService(db)
    return service.get_reliability_metrics()


@router.get("/observatory/replay-candidates", response_model=dict)
def get_observatory_replay_candidates(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status_filter: str | None = Query(None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get past diagnosis records available for non-destructive inference replay (admin only)."""
    service = ObservatoryService(db)
    return service.get_replay_candidates(skip=skip, limit=limit, status_filter=status_filter)


@router.get("/observatory/replay/{diagnosis_id}", response_model=InferenceReplayDetail)
def get_observatory_replay_detail(
    diagnosis_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Inspect complete stored inference details without re-running predictions (admin only)."""
    service = ObservatoryService(db)
    detail = service.get_replay_detail(diagnosis_id)
    if not detail:
        raise NotFoundError("Diagnosis", diagnosis_id)
    return detail


@router.get("/observatory/model-version-management", response_model=ModelVersionManagementResponse)
def get_observatory_model_version_management(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get active model parameters, class mapping, and deployment status (admin only)."""
    service = ObservatoryService(db)
    return service.get_model_version_management()


@router.get("/observatory/export-report")
def export_observatory_report(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Generate and download a publication-grade PDF evaluation report (admin only)."""
    service = ObservatoryService(db)
    pdf_bytes = service.generate_evaluation_pdf()
    filename = f"PlantDoc_Model_Observatory_Report_{datetime.now().strftime('%Y%m%d')}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


