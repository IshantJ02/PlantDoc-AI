"""PlantDoc AI — Timeline API Routes"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError, AuthorizationError
from app.models.user import User
from app.models.plant_profile import PlantProfile
from app.schemas.timeline import (
    PlantProfileCreate, PlantProfileResponse,
    HealthObservationResponse, TimelineResponse,
)
from app.repositories.timeline_repository import TimelineRepository

router = APIRouter(prefix="/timeline", tags=["Timeline"])


@router.get("/profiles", response_model=list[PlantProfileResponse])
def list_plant_profiles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all plant profiles for the current user."""
    repo = TimelineRepository(db)
    profiles = repo.list_profiles_by_user(current_user.id)
    return [_profile_response(p) for p in profiles]


@router.post("/profiles", response_model=PlantProfileResponse, status_code=201)
def create_plant_profile(
    data: PlantProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new plant profile for timeline tracking."""
    repo = TimelineRepository(db)
    profile = PlantProfile(
        user_id=current_user.id,
        crop_id=data.crop_id,
        name=data.name,
        location=data.location,
        notes=data.notes,
    )
    profile = repo.create_profile(profile)
    return _profile_response(profile)


@router.get("/profiles/{profile_id}", response_model=TimelineResponse)
def get_timeline(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a plant profile with its complete observation timeline."""
    repo = TimelineRepository(db)
    profile = repo.get_profile_by_id(profile_id)
    if not profile:
        raise NotFoundError("Plant profile", profile_id)
    if profile.user_id != current_user.id:
        raise AuthorizationError()

    observations = [
        HealthObservationResponse(
            id=obs.id,
            plant_profile_id=obs.plant_profile_id,
            diagnosis_id=obs.diagnosis_id,
            observed_at=obs.observed_at.isoformat(),
            severity_category=obs.severity_category,
            severity_score=obs.severity_score,
            affected_area_percentage=obs.affected_area_percentage,
            disease_name=obs.disease_name,
            notes=obs.notes,
        )
        for obs in profile.observations
    ]

    return TimelineResponse(
        plant_profile=_profile_response(profile),
        observations=observations,
    )


def _profile_response(p: PlantProfile) -> PlantProfileResponse:
    obs = list(p.observations) if hasattr(p, 'observations') and p.observations else []
    return PlantProfileResponse(
        id=p.id,
        name=p.name,
        crop_id=p.crop_id,
        crop_name=p.crop.name if p.crop else None,
        location=p.location,
        notes=p.notes,
        observation_count=len(obs),
        latest_severity=obs[-1].severity_category if obs else None,
        created_at=p.created_at.isoformat(),
    )
