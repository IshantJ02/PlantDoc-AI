"""PlantDoc AI — Capabilities API

Exposes what the system can and cannot do —
supported crops, disease lists, analysis features.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.ml.providers import get_model_provider
from app.ml.capability_resolver import DiseaseCapabilityResolver
from app.repositories.crop_repository import CropRepository


router = APIRouter(prefix="/capabilities", tags=["Capabilities"])


class CropCapability(BaseModel):
    crop_name: str
    disease_count: int
    diseases: list[str]


class SystemCapabilities(BaseModel):
    supported_crops: list[CropCapability]
    total_supported_crops: int
    total_diseases: int
    general_plant_id: bool
    plant_vision_gate: bool
    image_quality_analysis: bool
    severity_analysis: bool
    segmentation: bool
    gradcam_explainability: bool
    uncertainty_assessment: bool
    diagnostic_trace: bool
    ask_plantdoc: bool
    model_provider: str
    model_version: str
    is_production_model: bool


@router.get("", response_model=SystemCapabilities)
def get_capabilities(db: Session = Depends(get_db)):
    """Get full system capabilities."""
    resolver = DiseaseCapabilityResolver(db)
    all_caps = resolver.get_all_capabilities()
    provider = get_model_provider(settings.model_provider)

    crops = []
    total_diseases = 0
    for cap in all_caps:
        crops.append(CropCapability(
            crop_name=cap.matched_crop_name or "",
            disease_count=cap.disease_count,
            diseases=cap.available_diseases,
        ))
        total_diseases += cap.disease_count

    return SystemCapabilities(
        supported_crops=crops,
        total_supported_crops=len(crops),
        total_diseases=total_diseases,
        general_plant_id=True,
        plant_vision_gate=True,
        image_quality_analysis=True,
        severity_analysis=True,
        segmentation=True,
        gradcam_explainability=True,
        uncertainty_assessment=True,
        diagnostic_trace=True,
        ask_plantdoc=True,
        model_provider=provider.provider_name,
        model_version=provider.model_version,
        is_production_model=provider.is_production,
    )
