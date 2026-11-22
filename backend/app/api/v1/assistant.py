"""PlantDoc AI — Ask PlantDoc Assistant API"""

from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.assistant_service import PlantDocAssistant


router = APIRouter(prefix="/assistant", tags=["Assistant"])


class AskRequest(BaseModel):
    question: str
    diagnosis_id: str | None = None


class AskResponse(BaseModel):
    answer: str
    sections: list[dict] = []
    source: str = "knowledge_base"
    context_used: list[str] = []


@router.post("/ask", response_model=AskResponse)
def ask_plantdoc(
    req: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask PlantDoc a question, optionally about a specific diagnosis."""
    assistant = PlantDocAssistant(db)
    result = assistant.ask(
        question=req.question,
        diagnosis_id=req.diagnosis_id,
        user_id=current_user.id,
    )
    return AskResponse(
        answer=result.answer,
        sections=result.sections,
        source=result.source,
        context_used=result.context_used,
    )


@router.get("/suggestions/{diagnosis_id}", response_model=list[str])
def get_suggestions(
    diagnosis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get contextual question suggestions for a diagnosis."""
    assistant = PlantDocAssistant(db)
    return assistant.get_suggestions(diagnosis_id, current_user.id)
