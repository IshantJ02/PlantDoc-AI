"""PlantDoc AI — Crop Schemas"""

from pydantic import BaseModel


class CropResponse(BaseModel):
    id: str
    name: str
    scientific_name: str | None
    description: str | None
    family: str | None
    image_url: str | None
    disease_count: int = 0
    is_active: bool

    model_config = {"from_attributes": True}


class CropCreateRequest(BaseModel):
    name: str
    scientific_name: str | None = None
    description: str | None = None
    family: str | None = None
    image_url: str | None = None


class CropUpdateRequest(BaseModel):
    name: str | None = None
    scientific_name: str | None = None
    description: str | None = None
    family: str | None = None
    image_url: str | None = None
    is_active: bool | None = None
