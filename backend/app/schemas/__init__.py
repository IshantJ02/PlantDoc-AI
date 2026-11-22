"""PlantDoc AI — Schemas Package"""

from app.schemas.common import ErrorResponse, PaginatedResponse, MessageResponse
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse, UserResponse, UserUpdateRequest,
)
from app.schemas.crop import CropResponse, CropCreateRequest, CropUpdateRequest
from app.schemas.disease import (
    DiseaseResponse, DiseaseCreateRequest, DiseaseUpdateRequest, DiseaseSummary,
)
from app.schemas.diagnosis import (
    DiagnosisResponse, DiagnosisSummary, ArtifactResponse,
    DiseaseKnowledgeResponse, AnalysisRequest,
)
from app.schemas.feedback import FeedbackCreateRequest, FeedbackResponse
from app.schemas.timeline import (
    PlantProfileCreate, PlantProfileResponse,
    HealthObservationResponse, TimelineResponse,
)
from app.schemas.admin import (
    AdminStatsResponse, UserAdminResponse,
    ModelPerformanceResponse, ClassMetricResponse,
)
