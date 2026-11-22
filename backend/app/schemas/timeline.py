"""PlantDoc AI — Timeline Schemas"""

from pydantic import BaseModel


class PlantProfileCreate(BaseModel):
    name: str
    crop_id: str | None = None
    location: str | None = None
    notes: str | None = None


class PlantProfileResponse(BaseModel):
    id: str
    name: str
    crop_id: str | None
    crop_name: str | None = None
    location: str | None
    notes: str | None
    observation_count: int = 0
    latest_severity: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class HealthObservationResponse(BaseModel):
    id: str
    plant_profile_id: str
    diagnosis_id: str | None
    observed_at: str
    severity_category: str | None
    severity_score: float | None
    affected_area_percentage: float | None
    disease_name: str | None
    notes: str | None
    thumbnail_url: str | None = None

    model_config = {"from_attributes": True}


class TimelineResponse(BaseModel):
    plant_profile: PlantProfileResponse
    observations: list[HealthObservationResponse]
