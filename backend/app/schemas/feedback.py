"""PlantDoc AI — Feedback Schemas"""

from pydantic import BaseModel, Field


class FeedbackCreateRequest(BaseModel):
    diagnosis_id: str
    rating: str = Field(..., pattern=r"^(correct|incorrect|unsure)$")
    expected_disease: str | None = None
    comments: str | None = Field(None, max_length=1000)


class FeedbackResponse(BaseModel):
    id: str
    diagnosis_id: str
    user_id: str
    rating: str
    expected_disease: str | None
    comments: str | None
    created_at: str

    model_config = {"from_attributes": True}
