"""PlantDoc AI — Diagnosis Schemas"""

from pydantic import BaseModel


class PlantIdentificationDetail(BaseModel):
    name: str | None = None
    scientific_name: str | None = None
    confidence: float | None = None
    status: str = "unknown"  # identified | uncertain | unknown | unsupported
    method: str | None = None
    family: str | None = None
    plant_type: str | None = None


class DiseaseDiagnosisDetail(BaseModel):
    name: str | None = None
    confidence: float | None = None
    raw_confidence: float | None = None
    status: str = "unconfirmed"  # confident | unconfirmed | unavailable
    second_prediction: str | None = None
    second_confidence: float | None = None
    confidence_gap: float | None = None


class UncertaintyDetail(BaseModel):
    top2_gap: float | None = None
    ood: bool = False
    energy_score: float | None = None
    confidence_level: str | None = None
    message: str | None = None


class EvidenceDetail(BaseModel):
    gradcam_available: bool = False
    segmentation_available: bool = False
    estimated_visual_region_percentage: float | None = None
    severity_project_estimate: str | None = None
    disclaimer: str = (
        "Severity and affected visual regions are project-defined visual estimates, "
        "not laboratory-confirmed biological measurements."
    )


class ModelDetail(BaseModel):
    name: str = "PlantDoc MobileNetV2 Vision Engine"
    version: str = "2.1.0"
    framework: str = "PyTorch 2.5.1"
    training_scope: str = "38 disease classes across 14 agricultural crops"


class DiagnosisResponse(BaseModel):
    id: str
    diagnosis_number: int
    user_id: str
    
    # Structured Vision Engine 2.0 entities (Section 20)
    plant: PlantIdentificationDetail | None = None
    diagnosis: DiseaseDiagnosisDetail | None = None
    uncertainty: UncertaintyDetail | None = None
    evidence: EvidenceDetail | None = None
    model: ModelDetail | None = None

    # Predictions (disease — backward compatibility)
    crop_name: str | None = None
    disease_name: str | None = None
    prediction: str | None = None
    confidence: float | None = None
    second_prediction: str | None = None
    second_confidence: float | None = None
    confidence_gap: float | None = None
    crop_confidence: float | None = None
    disease_confidence: float | None = None
    crop_alternatives: str | None = None
    disease_alternatives: str | None = None
    debug_info: dict | None = None

    
    # Severity
    severity_category: str | None = None
    severity_score: float | None = None
    affected_area_percentage: float | None = None
    
    # Model info
    model_provider: str | None = None
    model_version: str | None = None
    inference_duration_ms: int | None = None
    
    # Image quality
    image_quality_score: float | None = None
    image_quality_issues: str | None = None
    image_quality_details: str | None = None  # JSON quality dimensions

    # Plant vision gate
    plant_detected: bool | None = True
    plant_detection_confidence: float | None = None
    subject_type: str | None = None

    # General plant identification
    plant_common_name: str | None = None
    plant_scientific_name: str | None = None
    plant_family: str | None = None
    plant_type: str | None = None
    plant_id_confidence: float | None = None
    plant_id_method: str | None = None

    # Disease capability
    disease_supported: bool | None = True

    # Confidence assessment
    confidence_level: str | None = None
    confidence_message: str | None = None

    # Diagnostic trace
    diagnostic_trace: str | None = None
    
    # Status: completed | no_plant | unsupported_plant | failed
    status: str
    error_message: str | None = None
    
    # Crop hint
    user_crop_hint: str | None = None
    
    created_at: str
    
    # Related data
    artifacts: list["ArtifactResponse"] = []
    disease_info: "DiseaseKnowledgeResponse | None" = None
    has_feedback: bool = False

    model_config = {"from_attributes": True}


class ArtifactResponse(BaseModel):
    id: str
    artifact_type: str
    file_url: str
    mime_type: str

    model_config = {"from_attributes": True}


class DiseaseKnowledgeResponse(BaseModel):
    """Knowledge base excerpt included in diagnosis result."""
    name: str
    scientific_name: str | None = None
    symptoms: str | None = None
    visual_symptoms: str | None = None
    causes: str | None = None
    environmental_factors: str | None = None
    prevention: str | None = None
    management: str | None = None
    treatment_info: str | None = None
    references: str | None = None


class DiagnosisSummary(BaseModel):
    """Compact representation for lists and history."""
    id: str
    diagnosis_number: int
    crop_name: str | None = None
    disease_name: str | None = None
    disease_confidence: float | None = None
    severity_category: str | None = None
    affected_area_percentage: float | None = None
    status: str
    model_provider: str | None = None
    plant_common_name: str | None = None
    plant_detected: bool | None = True
    disease_supported: bool | None = True
    created_at: str
    thumbnail_url: str | None = None

    model_config = {"from_attributes": True}


class AnalysisRequest(BaseModel):
    """Optional parameters sent alongside the uploaded image."""
    crop_hint: str | None = None
    plant_profile_id: str | None = None
    notes: str | None = None
