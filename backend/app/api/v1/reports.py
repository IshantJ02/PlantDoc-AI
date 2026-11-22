"""PlantDoc AI — Report API Route"""

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.services.diagnosis_service import DiagnosisService
from app.services.storage_service import StorageService
from app.repositories.disease_repository import DiseaseRepository
from app.reports.pdf_generator import generate_diagnosis_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/{diagnosis_id}")
def download_report(
    diagnosis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and download a PDF diagnosis report."""
    service = DiagnosisService(db)
    diagnosis = service.get_diagnosis(diagnosis_id, current_user.id)
    storage = StorageService()

    # Build diagnosis data dict
    disease_info = None
    if diagnosis.disease_id:
        disease_repo = DiseaseRepository(db)
        disease = disease_repo.get_by_id(diagnosis.disease_id)
        if disease:
            disease_info = {
                "symptoms": disease.symptoms,
                "causes": disease.causes,
                "environmental_factors": disease.environmental_factors,
                "prevention": disease.prevention,
                "management": disease.management,
                "treatment_info": disease.treatment_info,
                "references": disease.references,
            }

    # Query solutions
    from app.models.solution import SolutionResource
    solutions = (
        db.query(SolutionResource)
        .filter(SolutionResource.diagnosis_id == diagnosis_id)
        .order_by(SolutionResource.relevance_score.desc())
        .limit(4)
        .all()
    )
    solutions_data = [
        {
            "category": s.category,
            "title": s.title,
            "source_name": s.source_name,
            "url": s.url,
            "relevance_score": s.relevance_score,
        }
        for s in solutions
    ]

    diagnosis_data = {
        "diagnosis_number": diagnosis.diagnosis_number,
        "crop_name": diagnosis.crop_name,
        "disease_name": diagnosis.disease_name,
        "disease_confidence": diagnosis.disease_confidence,
        "severity_category": diagnosis.severity_category,
        "affected_area_percentage": diagnosis.affected_area_percentage,
        "model_provider": diagnosis.model_provider,
        "model_version": diagnosis.model_version,
        "created_at": diagnosis.created_at.isoformat(),
        "disease_info": disease_info,
        "solutions": solutions_data,
    }

    # Resolve image paths
    image_paths = {}
    for artifact in diagnosis.artifacts:
        try:
            path = storage.get_file_path(artifact.file_path)
            image_paths[artifact.artifact_type] = str(path)
        except FileNotFoundError:
            pass

    pdf_bytes = generate_diagnosis_report(diagnosis_data, image_paths)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=PlantDoc_Report_PD-{diagnosis.diagnosis_number:06d}.pdf"
        },
    )
