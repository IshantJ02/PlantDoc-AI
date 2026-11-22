"""PlantDoc AI — V1 API Router"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.diagnosis import router as diagnosis_router
from app.api.v1.crops import router as crops_router
from app.api.v1.diseases import router as diseases_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.timeline import router as timeline_router
from app.api.v1.admin import router as admin_router
from app.api.v1.reports import router as reports_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.capabilities import router as capabilities_router
from app.api.v1.solutions import router as solutions_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(diagnosis_router)
api_router.include_router(crops_router)
api_router.include_router(diseases_router)
api_router.include_router(feedback_router)
api_router.include_router(timeline_router)
api_router.include_router(admin_router)
api_router.include_router(reports_router)
api_router.include_router(assistant_router)
api_router.include_router(capabilities_router)
api_router.include_router(solutions_router)


