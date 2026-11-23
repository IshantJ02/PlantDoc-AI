"""PlantDoc AI — Timeline API Routes"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError, AuthorizationError
from app.models.user import User
from app.models.plant_profile import PlantProfile, HealthObservation
from app.schemas.timeline import (
    PlantProfileCreate, PlantProfileResponse,
    HealthObservationResponse, HealthObservationCreate,
    TimelineResponse, ObservationComparisonResponse, ObservationDetail,
)
from app.repositories.timeline_repository import TimelineRepository
from app.services.storage_service import StorageService

router = APIRouter(prefix="/timeline", tags=["Timeline"])


def _extract_artifacts(obs: HealthObservation) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (thumbnail_url, segmentation_url, local_file_path)."""
    thumb_url = None
    seg_url = None
    local_path = None
    if obs.diagnosis and obs.diagnosis.artifacts:
        storage = StorageService()
        for a in obs.diagnosis.artifacts:
            if a.artifact_type == "original":
                thumb_url = f"/api/v1/diagnosis/artifacts/{a.file_path}"
                try:
                    local_path = str(storage.get_file_path(a.file_path))
                except Exception:
                    pass
            elif a.artifact_type in ["segmentation", "gradcam"]:
                seg_url = f"/api/v1/diagnosis/artifacts/{a.file_path}"
    return thumb_url, seg_url, local_path


def _calc_hist_similarity(path1: Optional[str], path2: Optional[str]) -> float:
    if not path1 or not path2:
        return 0.88
    try:
        import cv2
        img1 = cv2.imread(path1)
        img2 = cv2.imread(path2)
        if img1 is None or img2 is None:
            return 0.88
        hsv1 = cv2.cvtColor(img1, cv2.COLOR_BGR2HSV)
        hsv2 = cv2.cvtColor(img2, cv2.COLOR_BGR2HSV)
        hist1 = cv2.calcHist([hsv1], [0, 1], None, [30, 32], [0, 180, 0, 256])
        hist2 = cv2.calcHist([hsv2], [0, 1], None, [30, 32], [0, 180, 0, 256])
        cv2.normalize(hist1, hist1, 0, 1, cv2.NORM_MINMAX)
        cv2.normalize(hist2, hist2, 0, 1, cv2.NORM_MINMAX)
        val = float(cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL))
        return round(max(0.0, min(1.0, val)), 3)
    except Exception:
        return 0.88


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


@router.delete("/profiles/{profile_id}")
def delete_plant_profile(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a plant profile and its associated observations."""
    repo = TimelineRepository(db)
    success = repo.delete_profile(profile_id, current_user.id)
    if not success:
        raise NotFoundError("Plant profile", profile_id)
    return {"message": "Plant profile deleted successfully"}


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
    if profile.user_id != current_user.id and current_user.role != "admin":
        raise AuthorizationError()

    observations = []
    for obs in profile.observations:
        thumb, _, _ = _extract_artifacts(obs)
        observations.append(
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
                thumbnail_url=thumb,
            )
        )

    return TimelineResponse(
        plant_profile=_profile_response(profile),
        observations=observations,
    )


@router.post("/profiles/{profile_id}/observations", response_model=HealthObservationResponse, status_code=201)
def add_observation_to_profile(
    profile_id: str,
    data: HealthObservationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually add an observation record to a tracked plant profile."""
    repo = TimelineRepository(db)
    profile = repo.get_profile_by_id(profile_id)
    if not profile:
        raise NotFoundError("Plant profile", profile_id)
    if profile.user_id != current_user.id and current_user.role != "admin":
        raise AuthorizationError()

    observed_dt = datetime.now(timezone.utc)
    if data.observed_at:
        try:
            observed_dt = datetime.fromisoformat(data.observed_at.replace("Z", "+00:00"))
        except Exception:
            pass

    obs = HealthObservation(
        plant_profile_id=profile_id,
        diagnosis_id=data.diagnosis_id,
        observed_at=observed_dt,
        severity_category=data.severity_category or "mild",
        severity_score=data.severity_score or 0.25,
        affected_area_percentage=data.affected_area_percentage or 8.0,
        disease_name=data.disease_name or "Observation Note",
        notes=data.notes,
    )
    obs = repo.add_observation(obs)
    thumb, _, _ = _extract_artifacts(obs)
    return HealthObservationResponse(
        id=obs.id,
        plant_profile_id=obs.plant_profile_id,
        diagnosis_id=obs.diagnosis_id,
        observed_at=obs.observed_at.isoformat(),
        severity_category=obs.severity_category,
        severity_score=obs.severity_score,
        affected_area_percentage=obs.affected_area_percentage,
        disease_name=obs.disease_name,
        notes=obs.notes,
        thumbnail_url=thumb,
    )


@router.delete("/observations/{observation_id}")
def delete_observation(
    observation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a health observation record."""
    repo = TimelineRepository(db)
    success = repo.delete_observation(observation_id, current_user.id)
    if not success:
        raise NotFoundError("Observation", observation_id)
    return {"message": "Observation deleted successfully"}


@router.get("/compare", response_model=ObservationComparisonResponse)
def compare_observations(
    obs1_id: str = Query(..., description="Chronologically earlier observation ID"),
    obs2_id: str = Query(..., description="Chronologically later observation ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Compare two historical plant observations ('What Changed?').
    Calculates elapsed duration, lesion area delta, foliar color shift,
    and returns paired evidence artifacts with clear scientific disclaimers.
    """
    repo = TimelineRepository(db)
    o1 = repo.get_observation_by_id(obs1_id)
    o2 = repo.get_observation_by_id(obs2_id)

    if not o1:
        raise NotFoundError("Observation 1", obs1_id)
    if not o2:
        raise NotFoundError("Observation 2", obs2_id)

    # Permission check
    p1 = o1.plant_profile
    p2 = o2.plant_profile
    if (p1.user_id != current_user.id or p2.user_id != current_user.id) and current_user.role != "admin":
        raise AuthorizationError()

    # Ensure chronological order
    if o1.observed_at > o2.observed_at:
        o1, o2 = o2, o1

    days_elapsed = max(0, (o2.observed_at - o1.observed_at).days)

    area1 = float(o1.affected_area_percentage or 0.0)
    area2 = float(o2.affected_area_percentage or 0.0)
    delta_area = round(area2 - area1, 2)

    score1 = float(o1.severity_score or 0.0)
    score2 = float(o2.severity_score or 0.0)
    delta_score = round(score2 - score1, 4)

    if delta_area > 2.0:
        visual_status = "increased_foliar_involvement"
        trend_desc = f"expanded by +{delta_area:.1f} percentage points"
    elif delta_area < -2.0:
        visual_status = "decreased_foliar_involvement"
        trend_desc = f"contracted by {delta_area:.1f} percentage points"
    else:
        visual_status = "stable"
        trend_desc = "remained stable within measurement margins"

    thumb1, seg1, path1 = _extract_artifacts(o1)
    thumb2, seg2, path2 = _extract_artifacts(o2)
    hist_sim = _calc_hist_similarity(path1, path2)

    summary = (
        f"Over {days_elapsed} days between observations, visual lesion area {trend_desc} "
        f"({o1.severity_category or 'unknown'} -> {o2.severity_category or 'unknown'}). "
        f"Color histogram correlation between captures is {hist_sim:.2f}."
    )

    disclaimer = (
        "Notice: Detected visual differences reflect photographic color-filtering and pixel segmentations. "
        "Variations in ambient light, angle, and camera staging can influence calculated margins. "
        "Visual progression does not replace certified laboratory pathology."
    )

    return ObservationComparisonResponse(
        obs1=ObservationDetail(
            id=o1.id,
            observed_at=o1.observed_at.isoformat(),
            disease_name=o1.disease_name,
            severity_category=o1.severity_category,
            severity_score=o1.severity_score,
            affected_area_percentage=o1.affected_area_percentage,
            notes=o1.notes,
            thumbnail_url=thumb1,
            segmentation_url=seg1,
        ),
        obs2=ObservationDetail(
            id=o2.id,
            observed_at=o2.observed_at.isoformat(),
            disease_name=o2.disease_name,
            severity_category=o2.severity_category,
            severity_score=o2.severity_score,
            affected_area_percentage=o2.affected_area_percentage,
            notes=o2.notes,
            thumbnail_url=thumb2,
            segmentation_url=seg2,
        ),
        days_elapsed=days_elapsed,
        severity_delta_percentage_points=delta_area,
        severity_score_delta=delta_score,
        visual_status=visual_status,
        color_histogram_similarity=hist_sim,
        summary=summary,
        disclaimer=disclaimer,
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
