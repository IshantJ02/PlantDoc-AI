"""PlantDoc AI — Diagnosis Repository"""

from datetime import datetime, timezone, timedelta

from sqlalchemy import func, desc
from sqlalchemy.orm import Session, joinedload

from app.models.diagnosis import Diagnosis, ImageArtifact
from app.models.feedback import Feedback


class DiagnosisRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, diagnosis_id: str) -> Diagnosis | None:
        return (
            self.db.query(Diagnosis)
            .options(
                joinedload(Diagnosis.artifacts),
                joinedload(Diagnosis.feedback),
                joinedload(Diagnosis.crop),
            )
            .filter(Diagnosis.id == diagnosis_id)
            .first()
        )

    def get_next_number(self) -> int:
        max_num = self.db.query(func.max(Diagnosis.diagnosis_number)).scalar()
        return (max_num or 0) + 1

    def create(self, diagnosis: Diagnosis) -> Diagnosis:
        self.db.add(diagnosis)
        self.db.commit()
        self.db.refresh(diagnosis)
        return diagnosis

    def add_artifact(self, artifact: ImageArtifact) -> ImageArtifact:
        self.db.add(artifact)
        self.db.commit()
        self.db.refresh(artifact)
        return artifact

    def list_by_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
        crop_name: str | None = None,
        disease_name: str | None = None,
        severity: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[list[Diagnosis], int]:
        query = self.db.query(Diagnosis).filter(Diagnosis.user_id == user_id)

        if crop_name:
            query = query.filter(Diagnosis.crop_name.ilike(f"%{crop_name}%"))
        if disease_name:
            query = query.filter(Diagnosis.disease_name.ilike(f"%{disease_name}%"))
        if severity:
            query = query.filter(Diagnosis.severity_category == severity)
        if date_from:
            query = query.filter(Diagnosis.created_at >= date_from)
        if date_to:
            query = query.filter(Diagnosis.created_at <= date_to)

        total = query.count()
        items = (
            query.options(joinedload(Diagnosis.artifacts))
            .order_by(desc(Diagnosis.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def list_recent(self, user_id: str, limit: int = 5) -> list[Diagnosis]:
        return (
            self.db.query(Diagnosis)
            .filter(Diagnosis.user_id == user_id, Diagnosis.status == "completed")
            .order_by(desc(Diagnosis.created_at))
            .limit(limit)
            .all()
        )

    def count_by_user(self, user_id: str) -> int:
        return (
            self.db.query(Diagnosis)
            .filter(Diagnosis.user_id == user_id, Diagnosis.status == "completed")
            .count()
        )

    def count_healthy_by_user(self, user_id: str) -> int:
        return (
            self.db.query(Diagnosis)
            .filter(
                Diagnosis.user_id == user_id,
                Diagnosis.status == "completed",
                Diagnosis.severity_category == "healthy_very_mild",
            )
            .count()
        )

    def count_diseased_by_user(self, user_id: str) -> int:
        return (
            self.db.query(Diagnosis)
            .filter(
                Diagnosis.user_id == user_id,
                Diagnosis.status == "completed",
                Diagnosis.severity_category != "healthy_very_mild",
            )
            .count()
        )

    # Admin queries
    def count_all(self) -> int:
        return self.db.query(Diagnosis).filter(Diagnosis.status == "completed").count()

    def count_today(self) -> int:
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        return (
            self.db.query(Diagnosis)
            .filter(Diagnosis.created_at >= today, Diagnosis.status == "completed")
            .count()
        )

    def count_this_week(self) -> int:
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        return (
            self.db.query(Diagnosis)
            .filter(Diagnosis.created_at >= week_ago, Diagnosis.status == "completed")
            .count()
        )

    def most_diagnosed_crop(self) -> str | None:
        result = (
            self.db.query(Diagnosis.crop_name, func.count(Diagnosis.id).label("cnt"))
            .filter(Diagnosis.status == "completed", Diagnosis.crop_name.isnot(None))
            .group_by(Diagnosis.crop_name)
            .order_by(desc("cnt"))
            .first()
        )
        return result[0] if result else None

    def most_common_disease(self) -> str | None:
        result = (
            self.db.query(Diagnosis.disease_name, func.count(Diagnosis.id).label("cnt"))
            .filter(
                Diagnosis.status == "completed",
                Diagnosis.disease_name.isnot(None),
                Diagnosis.severity_category != "healthy_very_mild",
            )
            .group_by(Diagnosis.disease_name)
            .order_by(desc("cnt"))
            .first()
        )
        return result[0] if result else None

    def count_healthy_all(self) -> int:
        return (
            self.db.query(Diagnosis)
            .filter(
                Diagnosis.status == "completed",
                Diagnosis.severity_category == "healthy_very_mild",
            )
            .count()
        )

    def list_all_paginated(
        self, skip: int = 0, limit: int = 50
    ) -> tuple[list[Diagnosis], int]:
        total = self.db.query(Diagnosis).count()
        items = (
            self.db.query(Diagnosis)
            .order_by(desc(Diagnosis.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total
