"""PlantDoc AI — Admin Schemas"""

from typing import Any, List, Dict, Optional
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


# =====================================================================
# Model Observatory Advanced Upgrade Schemas
# =====================================================================

class ConfusionMatrixResponse(BaseModel):
    summary: dict[str, Any]
    classes: list[str]
    crops: list[str]
    matrix: list[list[int]]
    crop_matrix: list[list[int]]
    class_metrics: dict[str, Any]
    crop_metrics: dict[str, Any]
    top_confusions: list[dict[str, Any]]
    version_comparison: dict[str, Any]


class PipelineStageTelemetry(BaseModel):
    id: str
    name: str
    type: str
    description: str
    status: str
    avg_duration_ms: float
    min_duration_ms: float
    max_duration_ms: float
    p95_duration_ms: float
    input_info: str
    output_info: str
    last_execution_timestamp: str | None
    error_count: int
    error_rate_pct: float
    technical_details: dict[str, Any]


class PipelineTelemetryResponse(BaseModel):
    total_diagnoses_analyzed: int
    stages: list[PipelineStageTelemetry]
    system_status: str
    overall_avg_latency_ms: float


class DatasetExplorerResponse(BaseModel):
    benchmark_dataset: dict[str, Any]
    model_dataset: dict[str, Any]
    crop_distribution: list[dict[str, Any]]
    disease_distribution: list[dict[str, Any]]
    split_distribution: dict[str, Any]
    provenance: dict[str, Any]
    class_disparity_analysis: dict[str, Any]
    limitations: list[str]


class ExplainabilitySpecimen(BaseModel):
    diagnosis_id: str
    diagnosis_number: int
    crop_name: str | None
    disease_name: str | None
    confidence: float | None
    confidence_level: str | None
    severity_category: str | None
    affected_area_percentage: float | None
    alternatives: list[dict[str, Any]]
    original_image_url: str | None
    gradcam_url: str | None
    segmentation_url: str | None
    explanation: str | None
    created_at: str


class ReliabilityMonitorResponse(BaseModel):
    total_diagnoses: int
    completed_count: int
    unsupported_plant_count: int
    no_plant_count: int
    uncertain_count: int
    failed_count: int
    avg_confidence: float
    confidence_histogram: list[dict[str, Any]]
    quality_score_histogram: list[dict[str, Any]]
    daily_failure_trends: list[dict[str, Any]]


class InferenceReplayListItem(BaseModel):
    id: str
    diagnosis_number: int
    crop_name: str | None
    disease_name: str | None
    confidence: float | None
    status: str
    duration_ms: int | None
    created_at: str


class InferenceReplayDetail(BaseModel):
    id: str
    diagnosis_number: int
    created_at: str
    user_id: str
    status: str
    error_message: str | None
    crop_name: str | None
    crop_confidence: float | None
    disease_name: str | None
    disease_confidence: float | None
    confidence_level: str | None
    confidence_message: str | None
    severity_category: str | None
    severity_score: float | None
    affected_area_percentage: float | None
    model_provider: str | None
    model_version: str | None
    inference_duration_ms: int | None
    plant_detected: bool | None
    plant_detection_confidence: float | None
    plant_common_name: str | None
    plant_scientific_name: str | None
    image_quality_score: float | None
    image_quality_details: dict[str, Any] | None
    diagnostic_trace: list[dict[str, Any]]
    artifacts: list[dict[str, Any]]
    alternatives: list[dict[str, Any]]


class ModelVersionManagementResponse(BaseModel):
    active_model: dict[str, Any]
    available_versions: list[dict[str, Any]]
    class_mapping: list[dict[str, Any]]
    safety_notice: str
