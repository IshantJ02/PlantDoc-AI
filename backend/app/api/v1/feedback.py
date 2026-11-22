"""PlantDoc AI — Feedback API Routes"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError, DuplicateError
from app.models.user import User
from app.models.feedback import Feedback
from app.schemas.feedback import FeedbackCreateRequest, FeedbackResponse
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.diagnosis_repository import DiagnosisRepository

router = APIRouter(prefix="/feedback", tags=["Feedback"])


@router.post("", response_model=FeedbackResponse, status_code=201)
def submit_feedback(
    data: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit feedback for a diagnosis."""
    # Verify diagnosis exists and belongs to user
    diag_repo = DiagnosisRepository(db)
    diagnosis = diag_repo.get_by_id(data.diagnosis_id)
    if not diagnosis or diagnosis.user_id != current_user.id:
        raise NotFoundError("Diagnosis", data.diagnosis_id)

    # Check for existing feedback
    fb_repo = FeedbackRepository(db)
    existing = fb_repo.get_by_diagnosis(data.diagnosis_id)
    if existing:
        raise DuplicateError("Feedback", "diagnosis_id")

    feedback = Feedback(
        diagnosis_id=data.diagnosis_id,
        user_id=current_user.id,
        rating=data.rating,
        expected_disease=data.expected_disease,
        comments=data.comments,
    )
    feedback = fb_repo.create(feedback)

    return FeedbackResponse(
        id=feedback.id,
        diagnosis_id=feedback.diagnosis_id,
        user_id=feedback.user_id,
        rating=feedback.rating,
        expected_disease=feedback.expected_disease,
        comments=feedback.comments,
        created_at=feedback.created_at.isoformat(),
    )
