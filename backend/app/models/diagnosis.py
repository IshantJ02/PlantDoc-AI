"""PlantDoc AI — Diagnosis and Related Models"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, Text, Float, ForeignKey, Integer, Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    # Sequential number for display: PD-2026-000001
    diagnosis_number: Mapped[int] = mapped_column(
        Integer, autoincrement=True, nullable=False, unique=True
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Predictions
    crop_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("crops.id", ondelete="SET NULL"),
        nullable=True,
    )
    disease_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("diseases.id", ondelete="SET NULL"),
        nullable=True,
    )
    crop_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    disease_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    crop_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    disease_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Top-k predictions stored as JSON-like text
    crop_alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)
    disease_alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Severity
    severity_category: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # healthy_very_mild | mild | moderate | severe
    severity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    affected_area_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    # Model info
    model_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    inference_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Image quality
    image_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    image_quality_issues: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_quality_details: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON quality dimensions

    # Plant vision gate
    plant_detected: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=True)
    plant_detection_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    subject_type: Mapped[str | None] = mapped_column(String(30), nullable=True)  # leaf, flower, fruit, tree, plant

    # General plant identification
    plant_common_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    plant_scientific_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    plant_family: Mapped[str | None] = mapped_column(String(200), nullable=True)
    plant_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    plant_id_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    plant_id_method: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Disease capability
    disease_supported: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=True)

    # Confidence assessment
    confidence_level: Mapped[str | None] = mapped_column(String(20), nullable=True)  # HIGH, MEDIUM, LOW, AMBIGUOUS
    confidence_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Diagnostic trace (JSON list of timestamped events)
    diagnostic_trace: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(30), default="completed", nullable=False
    )  # pending | processing | completed | failed | no_plant | unsupported_plant
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Optional: user-provided crop hint
    user_crop_hint: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationships
    user = relationship("User", back_populates="diagnoses")
    crop = relationship("Crop", back_populates="diagnoses")
    artifacts = relationship(
        "ImageArtifact", back_populates="diagnosis", cascade="all, delete-orphan"
    )
    feedback = relationship(
        "Feedback", back_populates="diagnosis", uselist=False, cascade="all, delete-orphan"
    )
    health_observation = relationship(
        "HealthObservation", back_populates="diagnosis", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Diagnosis PD-{self.diagnosis_number} {self.disease_name}>"


class ImageArtifact(Base):
    """Stores references to generated image artifacts (original, segmentation, gradcam)."""
    __tablename__ = "image_artifacts"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    diagnosis_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("diagnoses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    artifact_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # original | segmentation | gradcam | gradcam_overlay
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    diagnosis = relationship("Diagnosis", back_populates="artifacts")

    def __repr__(self) -> str:
        return f"<ImageArtifact {self.artifact_type} for {self.diagnosis_id}>"
