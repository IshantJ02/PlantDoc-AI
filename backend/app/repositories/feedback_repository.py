"""PlantDoc AI — Feedback Repository"""

from sqlalchemy import func, desc
from sqlalchemy.orm import Session, joinedload

from app.models.feedback import Feedback


class FeedbackRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_diagnosis(self, diagnosis_id: str) -> Feedback | None:
        return (
            self.db.query(Feedback)
            .filter(Feedback.diagnosis_id == diagnosis_id)
            .first()
        )

    def create(self, feedback: Feedback) -> Feedback:
        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)
        return feedback

    def list_all(self, skip: int = 0, limit: int = 50) -> tuple[list[Feedback], int]:
        total = self.db.query(Feedback).count()
        items = (
            self.db.query(Feedback)
            .order_by(desc(Feedback.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def count_by_rating(self, rating: str) -> int:
        return self.db.query(Feedback).filter(Feedback.rating == rating).count()

    def count_all(self) -> int:
        return self.db.query(Feedback).count()
