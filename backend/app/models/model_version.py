"""PlantDoc AI — Model Version and Metrics Models"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Text, Float, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ModelVersion(Base):
    """Tracks ML model versions used for inference."""
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    architecture: Mapped[str | None] = mapped_column(String(100), nullable=True)
    dataset: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Aggregate metrics
    accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    precision_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    recall: Mapped[float | None] = mapped_column(Float, nullable=True)
    f1: Mapped[float | None] = mapped_column(Float, nullable=True)
    
    num_classes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    training_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    training_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    class_metrics = relationship(
        "ModelClassMetric",
        back_populates="model_version",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<ModelVersion {self.model_name} v{self.version}>"


class ModelClassMetric(Base):
    """Per-class performance metrics for a model version."""
    __tablename__ = "model_class_metrics"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    model_version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("model_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    class_name: Mapped[str] = mapped_column(String(200), nullable=False)
    precision_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    recall_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    f1_val: Mapped[float | None] = mapped_column(Float, nullable=True)
    support: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relationships
    model_version = relationship("ModelVersion", back_populates="class_metrics")

    def __repr__(self) -> str:
        return f"<ModelClassMetric {self.class_name}>"
