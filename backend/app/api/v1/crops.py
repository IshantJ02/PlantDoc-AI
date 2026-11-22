"""PlantDoc AI — Crops API Routes"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.crop import CropResponse
from app.repositories.crop_repository import CropRepository

router = APIRouter(prefix="/crops", tags=["Crops"])


@router.get("", response_model=list[CropResponse])
def list_crops(db: Session = Depends(get_db)):
    """List all active crops."""
    repo = CropRepository(db)
    crops = repo.list_active()
    results = []
    for c in crops:
        results.append(CropResponse(
            id=c.id,
            name=c.name,
            scientific_name=c.scientific_name,
            description=c.description,
            family=c.family,
            image_url=c.image_url,
            disease_count=len([d for d in c.diseases if d.is_active]),
            is_active=c.is_active,
        ))
    return results


@router.get("/{crop_id}", response_model=CropResponse)
def get_crop(crop_id: str, db: Session = Depends(get_db)):
    """Get a single crop with its disease count."""
    repo = CropRepository(db)
    crop = repo.get_by_id(crop_id)
    if not crop:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Crop", crop_id)

    return CropResponse(
        id=crop.id,
        name=crop.name,
        scientific_name=crop.scientific_name,
        description=crop.description,
        family=crop.family,
        image_url=crop.image_url,
        disease_count=len([d for d in crop.diseases if d.is_active]),
        is_active=crop.is_active,
    )
