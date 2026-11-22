"""PlantDoc AI — Admin Schemas"""

from pydantic import BaseModel


class AdminStatsResponse(BaseModel):
    total_users: int
    total_diagnoses: int
    total_healthy: int
    total_diseased: int
    total_feedback: int
    feedback_correct: int
    feedback_incorrect: int
    most_diagnosed_crop: str | None
    most_common_disease: str | None
    diagnoses_today: int
    diagnoses_this_week: int
    active_model_provider: str


class UserAdminResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: str | None
    role: str
    is_active: bool
    diagnosis_count: int = 0
    created_at: str

    model_config = {"from_attributes": True}


class ModelPerformanceResponse(BaseModel):
    model_name: str
    version: str
    architecture: str | None
    dataset: str | None
    accuracy: float | None
    precision_score: float | None
    recall: float | None
    f1: float | None
    num_classes: int | None
    training_date: str | None
    is_active: bool
    class_metrics: list["ClassMetricResponse"]
    evaluation_available: bool = False


class ClassMetricResponse(BaseModel):
    class_name: str
    precision_val: float | None
    recall_val: float | None
    f1_val: float | None
    support: int | None


class DatasetInfoResponse(BaseModel):
    name: str
    description: str
    total_images: int
    total_classes: int
    total_species: int
    collection_environment: str
    limitations: list[str]
    citation: str


class PipelineComponentInfo(BaseModel):
    name: str
    type: str
    description: str
    status: str
    latency_estimate_ms: str


class ModelObservatoryResponse(BaseModel):
    active_provider: str
    provider_version: str
    is_production: bool
    input_resolution: str
    pipeline_components: list[PipelineComponentInfo]
    dataset_info: DatasetInfoResponse
    crop_capabilities_count: int
    total_disease_classes: int
    avg_inference_duration_ms: float | None
    status_distribution: dict[str, int]

