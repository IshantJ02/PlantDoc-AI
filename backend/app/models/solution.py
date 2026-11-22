"""PlantDoc AI — Solution and Resource Discovery Models

Stores discovered educational resources, videos, university extension articles,
transcripts, relevance metadata, bookmarks, and user utility feedback.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, Text, Float, ForeignKey, Integer, Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SolutionResource(Base):
    """An educational or management resource discovered for a diagnosis."""
    __tablename__ = "solution_resources"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    diagnosis_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("diagnoses.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    plant_profile_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("plant_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Resource Metadata
    resource_type: Mapped[str] = mapped_column(
        String(30), default="video", nullable=False
    )  # video | web_article | extension_guide
    category: Mapped[str] = mapped_column(
        String(30), default="understand", nullable=False
    )  # understand | identify | manage | prevent | care
    intent: Mapped[str] = mapped_column(
        String(30), default="general", nullable=False
    )  # understand | identify | manage | prevent | care | recovery | general

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)  # YouTube | UC Davis IPM | Cornell Extension | etc.
    channel_or_author: Mapped[str | None] = mapped_column(String(200), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    published_date: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Relevance & Source Quality
    relevance_score: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)
    relevance_reasons: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list of why it was matched
    source_quality_tier: Mapped[str] = mapped_column(
        String(50), default="educational_media", nullable=False
    )  # university_extension | government | research_org | educational_media | general

    # Transcript & Content Analysis (strictly non-hallucinated)
    has_transcript: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    transcript_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_topics: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list of strings
    timestamps: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON list of {seconds: int, label: str}

    # User Interactions
    is_saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    user_rating: Mapped[str | None] = mapped_column(String(20), nullable=True)  # useful | not_useful
    feedback_tag: Mapped[str | None] = mapped_column(String(50), nullable=True)  # relevant | not_relevant | outdated | etc.
    feedback_comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationships
    diagnosis = relationship("Diagnosis", foreign_keys=[diagnosis_id])
    user = relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<SolutionResource {self.category}:{self.title[:30]}>"


class SolutionSearchLog(Base):
    """Anonymous telemetry log for resource searches."""
    __tablename__ = "solution_search_logs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    diagnosis_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("diagnoses.id", ondelete="SET NULL"),
        nullable=True,
    )
    plant_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    disease_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    intent: Mapped[str] = mapped_column(String(50), nullable=False)
    query_executed: Mapped[str] = mapped_column(String(500), nullable=False)
    results_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<SolutionSearchLog {self.plant_name} - {self.disease_name} ({self.intent})>"
