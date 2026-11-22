"""PlantDoc AI — Models Package

Imports all models so Alembic and SQLAlchemy can discover them.
"""

from app.models.user import User
from app.models.crop import Crop
from app.models.disease import Disease
from app.models.diagnosis import Diagnosis, ImageArtifact
from app.models.feedback import Feedback
from app.models.plant_profile import PlantProfile, HealthObservation
from app.models.model_version import ModelVersion, ModelClassMetric
from app.models.audit_log import AuditLog
from app.models.solution import SolutionResource, SolutionSearchLog

__all__ = [
    "User",
    "Crop",
    "Disease",
    "Diagnosis",
    "ImageArtifact",
    "Feedback",
    "PlantProfile",
    "HealthObservation",
    "ModelVersion",
    "ModelClassMetric",
    "AuditLog",
    "SolutionResource",
    "SolutionSearchLog",
]

