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


class HealthObservationCreate(BaseModel):
    observed_at: str | None = None
    severity_category: str | None = None
    severity_score: float | None = None
    affected_area_percentage: float | None = None
    disease_name: str | None = None
    diagnosis_id: str | None = None
    notes: str | None = None


class ObservationDetail(BaseModel):
    id: str
    observed_at: str
    disease_name: str | None = None
    severity_category: str | None = None
    severity_score: float | None = None
    affected_area_percentage: float | None = None
    notes: str | None = None
    thumbnail_url: str | None = None
    segmentation_url: str | None = None


class ObservationComparisonResponse(BaseModel):
    obs1: ObservationDetail
    obs2: ObservationDetail
    days_elapsed: int
    severity_delta_percentage_points: float
    severity_score_delta: float
    visual_status: str
    color_histogram_similarity: float
    summary: str
    disclaimer: str


class TimelineResponse(BaseModel):
    plant_profile: PlantProfileResponse
    observations: list[HealthObservationResponse]
