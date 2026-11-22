"""PlantDoc AI — Solutions API Routes

Provides endpoints for context-aware video & web resource discovery,
relevance breakdowns, transcript summaries, bookmarks, utility feedback,
and grounded Q&A on external educational media.
"""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.solution import SolutionResource, SolutionSearchLog
from app.solutions.discovery_engine import ResourceDiscoveryEngine


router = APIRouter(prefix="/solutions", tags=["Solutions"])


# ============================================
# Schemas
# ============================================

class TimestampItem(BaseModel):
    seconds: int
    label: str
    time_str: str


class SolutionResourceResponse(BaseModel):
    id: str
    diagnosis_id: str | None
    resource_type: str
    category: str
    intent: str
    title: str
    description: str | None
    url: str
    thumbnail_url: str | None
    source_name: str
    channel_or_author: str | None
    duration_seconds: int | None
    published_date: str | None
    relevance_score: float
    relevance_reasons: list[str] = []
    source_quality_tier: str
    has_transcript: bool
    transcript_summary: str | None
    key_topics: list[str] = []
    timestamps: list[TimestampItem] = []
    is_saved: bool
    user_rating: str | None
    created_at: str

    model_config = {"from_attributes": True}


class DiscoverRequest(BaseModel):
    diagnosis_id: str
    intent: str = "manage"
    force_refresh: bool = False


class SolutionDiscoveryResponse(BaseModel):
    diagnosis_id: str | None
    plant_name: str
    disease_name: str | None
    intent: str
    is_unsupported_plant: bool
    primary_query: str
    search_context: list[str]
    categories_count: dict[str, int]
    top_recommendation: Optional[SolutionResourceResponse] = None
    resources: list[SolutionResourceResponse]
    disclaimer: str


class FeedbackSubmitRequest(BaseModel):
    rating: str  # useful | not_useful
    tag: str | None = None
    comments: str | None = None


class AskResourceRequest(BaseModel):
    question: str


class AskResourceResponse(BaseModel):
    answer: str
    sections: list[dict]
    resource_title: str
    source_name: str


class SolutionsAnalyticsResponse(BaseModel):
    total_searches: int
    total_saved_resources: int
    top_searched_plants: list[dict]
    top_searched_diseases: list[dict]
    recent_searches: list[dict]


# ============================================
# Helper Serializer
# ============================================

def _serialize_resource(r: SolutionResource) -> SolutionResourceResponse:
    reasons = []
    if r.relevance_reasons:
        try:
            reasons = json.loads(r.relevance_reasons)
        except Exception:
            reasons = [r.relevance_reasons]

    topics = []
    if r.key_topics:
        try:
            topics = json.loads(r.key_topics)
        except Exception:
            pass

    timestamps = []
    if r.timestamps:
        try:
            raw_ts = json.loads(r.timestamps)
            timestamps = [
                TimestampItem(
                    seconds=t["seconds"],
                    label=t["label"],
                    time_str=t.get("time_str", f"{t['seconds']//60:02d}:{t['seconds']%60:02d}"),
                )
                for t in raw_ts
            ]
        except Exception:
            pass

    return SolutionResourceResponse(
        id=r.id,
        diagnosis_id=r.diagnosis_id,
        resource_type=r.resource_type,
        category=r.category,
        intent=r.intent,
        title=r.title,
        description=r.description,
        url=r.url,
        thumbnail_url=r.thumbnail_url,
        source_name=r.source_name,
        channel_or_author=r.channel_or_author,
        duration_seconds=r.duration_seconds,
        published_date=r.published_date,
        relevance_score=r.relevance_score,
        relevance_reasons=reasons,
        source_quality_tier=r.source_quality_tier,
        has_transcript=r.has_transcript,
        transcript_summary=r.transcript_summary,
        key_topics=topics,
        timestamps=timestamps,
        is_saved=r.is_saved,
        user_rating=r.user_rating,
        created_at=r.created_at.isoformat(),
    )


# ============================================
# Endpoints
# ============================================

@router.post("/discover", response_model=SolutionDiscoveryResponse)
async def discover_solutions(
    req: DiscoverRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Discover categorized instructional videos and web resources for a diagnosis."""
    engine = ResourceDiscoveryEngine(db)
    try:
        res = await engine.discover_for_diagnosis(
            diagnosis_id=req.diagnosis_id,
            user_id=current_user.id,
            intent=req.intent,
            force_refresh=req.force_refresh,
        )

        serialized_resources = [_serialize_resource(r) for r in res.resources]
        top_rec = _serialize_resource(res.top_recommendation) if res.top_recommendation else None

        return SolutionDiscoveryResponse(
            diagnosis_id=res.diagnosis_id,
            plant_name=res.plant_name,
            disease_name=res.disease_name,
            intent=res.intent,
            is_unsupported_plant=res.is_unsupported_plant,
            primary_query=res.query_set.primary_query,
            search_context=res.query_set.search_context_summary,
            categories_count=res.categories_count,
            top_recommendation=top_rec,
            resources=serialized_resources,
            disclaimer=res.disclaimer,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Discovery failed: {e}")


@router.get("/saved", response_model=list[SolutionResourceResponse])
def get_saved_resources(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all saved/bookmarked resources for the current user."""
    items = (
        db.query(SolutionResource)
        .filter(
            SolutionResource.user_id == current_user.id,
            SolutionResource.is_saved.is_(True),
        )
        .order_by(SolutionResource.created_at.desc())
        .all()
    )
    return [_serialize_resource(r) for r in items]


@router.get("/{diagnosis_id}", response_model=list[SolutionResourceResponse])
def get_diagnosis_solutions(
    diagnosis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve all discovered solutions for a diagnosis."""
    items = (
        db.query(SolutionResource)
        .filter(SolutionResource.diagnosis_id == diagnosis_id)
        .order_by(SolutionResource.relevance_score.desc())
        .all()
    )
    return [_serialize_resource(r) for r in items]


@router.post("/resource/{resource_id}/save", response_model=dict)
def toggle_save_resource(
    resource_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Toggle bookmark on a resource."""
    r = db.query(SolutionResource).filter(SolutionResource.id == resource_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found")

    r.is_saved = not r.is_saved
    r.user_id = current_user.id
    db.commit()
    return {"is_saved": r.is_saved, "message": "Bookmark updated"}


@router.post("/resource/{resource_id}/feedback", response_model=dict)
def submit_resource_feedback(
    resource_id: str,
    req: FeedbackSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit utility feedback rating for a resource."""
    r = db.query(SolutionResource).filter(SolutionResource.id == resource_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found")

    r.user_rating = req.rating
    r.feedback_tag = req.tag
    r.feedback_comments = req.comments
    db.commit()
    return {"status": "success", "message": "Feedback recorded"}


@router.post("/resource/{resource_id}/ask", response_model=AskResourceResponse)
def ask_about_resource(
    resource_id: str,
    req: AskResourceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask PlantDoc a question grounded in a specific video transcript."""
    engine = ResourceDiscoveryEngine(db)
    try:
        res = engine.ask_about_resource(resource_id, req.question)
        return AskResourceResponse(
            answer=res["answer"],
            sections=res["sections"],
            resource_title=res["resource_title"],
            source_name=res["source_name"],
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/admin/analytics", response_model=SolutionsAnalyticsResponse)
def get_solutions_analytics(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get administrative analytics on solutions and queries."""
    total_searches = db.query(SolutionSearchLog).count()
    total_saved = db.query(SolutionResource).filter(SolutionResource.is_saved.is_(True)).count()

    # Top searched plants
    plant_counts = (
        db.query(SolutionSearchLog.plant_name, func.count(SolutionSearchLog.id))
        .filter(SolutionSearchLog.plant_name.isnot(None))
        .group_by(SolutionSearchLog.plant_name)
        .order_by(func.count(SolutionSearchLog.id).desc())
        .limit(5)
        .all()
    )
    top_plants = [{"plant": p or "Unknown", "count": c} for p, c in plant_counts]

    # Top searched diseases
    disease_counts = (
        db.query(SolutionSearchLog.disease_name, func.count(SolutionSearchLog.id))
        .filter(SolutionSearchLog.disease_name.isnot(None))
        .group_by(SolutionSearchLog.disease_name)
        .order_by(func.count(SolutionSearchLog.id).desc())
        .limit(5)
        .all()
    )
    top_diseases = [{"disease": d or "General", "count": c} for d, c in disease_counts]

    # Recent searches
    recent_logs = (
        db.query(SolutionSearchLog)
        .order_by(SolutionSearchLog.created_at.desc())
        .limit(10)
        .all()
    )
    recent = [
        {
            "plant": l.plant_name,
            "disease": l.disease_name,
            "intent": l.intent,
            "query": l.query_executed,
            "results_count": l.results_count,
            "created_at": l.created_at.isoformat(),
        }
        for l in recent_logs
    ]

    return SolutionsAnalyticsResponse(
        total_searches=total_searches,
        total_saved_resources=total_saved,
        top_searched_plants=top_plants,
        top_searched_diseases=top_diseases,
        recent_searches=recent,
    )
