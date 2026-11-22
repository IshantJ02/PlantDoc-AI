"""PlantDoc AI — Plant Profile and Health Observation Models

Supports longitudinal plant health monitoring via timeline.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Text, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PlantProfile(Base):
    """A named plant that a user monitors over time."""
    __tablename__ = "plant_profiles"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    crop_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("crops.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[str | None] = mapped_column(String(300), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user = relationship("User", back_populates="plant_profiles")
    crop = relationship("Crop")
    observations = relationship(
        "HealthObservation",
        back_populates="plant_profile",
        order_by="HealthObservation.observed_at",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<PlantProfile {self.name}>"


class HealthObservation(Base):
    """A single observation in a plant's health timeline."""
    __tablename__ = "health_observations"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    plant_profile_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("plant_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    diagnosis_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("diagnoses.id", ondelete="SET NULL"),
        nullable=True,
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    severity_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    severity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    affected_area_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    disease_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    plant_profile = relationship("PlantProfile", back_populates="observations")
    diagnosis = relationship("Diagnosis", back_populates="health_observation")

    def __repr__(self) -> str:
        return f"<HealthObservation {self.observed_at} - {self.severity_category}>"
