"""PlantDoc AI — Disease Schemas"""

from pydantic import BaseModel


class DiseaseResponse(BaseModel):
    id: str
    crop_id: str
    crop_name: str | None = None
    name: str
    scientific_name: str | None
    description: str | None
    symptoms: str | None
    visual_symptoms: str | None
    causes: str | None
    environmental_factors: str | None
    prevention: str | None
    management: str | None
    treatment_info: str | None
    references: str | None
    class_label: str | None
    is_healthy: bool
    is_active: bool

    model_config = {"from_attributes": True}


class DiseaseCreateRequest(BaseModel):
    crop_id: str
    name: str
    scientific_name: str | None = None
    description: str | None = None
    symptoms: str | None = None
    visual_symptoms: str | None = None
    causes: str | None = None
    environmental_factors: str | None = None
    prevention: str | None = None
    management: str | None = None
    treatment_info: str | None = None
    references: str | None = None
    class_label: str | None = None
    is_healthy: bool = False


class DiseaseUpdateRequest(BaseModel):
    name: str | None = None
    scientific_name: str | None = None
    description: str | None = None
    symptoms: str | None = None
    visual_symptoms: str | None = None
    causes: str | None = None
    environmental_factors: str | None = None
    prevention: str | None = None
    management: str | None = None
    treatment_info: str | None = None
    references: str | None = None
    is_active: bool | None = None


class DiseaseSummary(BaseModel):
    id: str
    name: str
    crop_name: str | None = None
    is_healthy: bool

    model_config = {"from_attributes": True}
