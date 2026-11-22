"""PlantDoc AI — Disease Model"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, DateTime, Text, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Disease(Base):
    __tablename__ = "diseases"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    crop_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("crops.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    scientific_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Detailed knowledge base fields
    symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    visual_symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    causes: Mapped[str | None] = mapped_column(Text, nullable=True)
    environmental_factors: Mapped[str | None] = mapped_column(Text, nullable=True)
    prevention: Mapped[str | None] = mapped_column(Text, nullable=True)
    management: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatment_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    references: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Classification metadata
    class_label: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # Model output class name
    is_healthy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    severity_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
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
    crop = relationship("Crop", back_populates="diseases")

    def __repr__(self) -> str:
        return f"<Disease {self.name} ({self.crop_id})>"
