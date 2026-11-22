"""PlantDoc AI — Diseases API Routes"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.schemas.disease import DiseaseResponse, DiseaseSummary
from app.repositories.disease_repository import DiseaseRepository

router = APIRouter(prefix="/diseases", tags=["Diseases"])


@router.get("", response_model=list[DiseaseResponse])
def list_diseases(
    crop_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """List diseases, optionally filtered by crop."""
    repo = DiseaseRepository(db)
    if crop_id:
        diseases = repo.get_by_crop_id(crop_id)
    else:
        diseases = repo.list_active()

    return [_to_response(d) for d in diseases]


@router.get("/search", response_model=list[DiseaseResponse])
def search_diseases(
    q: str = Query(..., min_length=2),
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
):
    """Search the knowledge base by disease name, crop, or symptoms."""
    repo = DiseaseRepository(db)
    diseases = repo.search(q, limit=limit)
    return [_to_response(d) for d in diseases]


@router.get("/{disease_id}", response_model=DiseaseResponse)
def get_disease(disease_id: str, db: Session = Depends(get_db)):
    """Get full disease profile with knowledge base information."""
    repo = DiseaseRepository(db)
    disease = repo.get_by_id(disease_id)
    if not disease:
        raise NotFoundError("Disease", disease_id)
    return _to_response(disease)


def _to_response(d) -> DiseaseResponse:
    return DiseaseResponse(
        id=d.id,
        crop_id=d.crop_id,
        crop_name=d.crop.name if d.crop else None,
        name=d.name,
        scientific_name=d.scientific_name,
        description=d.description,
        symptoms=d.symptoms,
        visual_symptoms=d.visual_symptoms,
        causes=d.causes,
        environmental_factors=d.environmental_factors,
        prevention=d.prevention,
        management=d.management,
        treatment_info=d.treatment_info,
        references=d.references,
        class_label=d.class_label,
        is_healthy=d.is_healthy,
        is_active=d.is_active,
    )
