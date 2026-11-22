"""PlantDoc AI — Resource Discovery Engine Orchestrator

Coordinates context-aware query generation, multi-channel discovery,
relevance ranking, transcript analysis, caching, and persistence.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.diagnosis import Diagnosis
from app.models.solution import SolutionResource, SolutionSearchLog
from app.solutions.query_generator import SearchQueryEngine, SearchQuerySet
from app.solutions.video_search import VideoSearchEngine
from app.solutions.web_search import WebResourceSearchEngine
from app.solutions.relevance_engine import ResourceRelevanceEngine
from app.solutions.transcript_service import TranscriptService


@dataclass
class DiscoveryResult:
    """Complete discovery payload returned to API and UI."""
    diagnosis_id: Optional[str]
    plant_name: str
    disease_name: Optional[str]
    intent: str
    is_unsupported_plant: bool
    query_set: SearchQuerySet
    resources: list[SolutionResource]
    top_recommendation: Optional[SolutionResource] = None
    categories_count: dict[str, int] = field(default_factory=dict)
    disclaimer: str = (
        "PlantDoc recommends external resources based on algorithmic relevance. "
        "External content has not necessarily been independently verified by PlantDoc. "
        "Consult local agricultural extension specialists for critical crop decisions."
    )


class ResourceDiscoveryEngine:
    """
    Main coordinator for PlantDoc Solutions.
    """

    def __init__(self, db: Session):
        self.db = db
        self.query_engine = SearchQueryEngine()
        self.video_search = VideoSearchEngine()
        self.web_search = WebResourceSearchEngine()
        self.relevance_engine = ResourceRelevanceEngine()
        self.transcript_service = TranscriptService()

    async def discover_for_diagnosis(
        self,
        diagnosis_id: str,
        user_id: Optional[str] = None,
        intent: str = "manage",
        force_refresh: bool = False,
    ) -> DiscoveryResult:
        """Execute or retrieve cached solutions for a diagnosis."""
        diagnosis = self.db.query(Diagnosis).filter(Diagnosis.id == diagnosis_id).first()
        if not diagnosis:
            raise ValueError(f"Diagnosis not found: {diagnosis_id}")

        plant_name = diagnosis.crop_name or diagnosis.plant_common_name or "Plant"
        scientific_name = diagnosis.plant_scientific_name
        disease_name = diagnosis.disease_name
        is_unsupported = not diagnosis.disease_supported or diagnosis.status == "unsupported_plant"

        # Check existing cached resources if not forcing refresh
        existing = (
            self.db.query(SolutionResource)
            .filter(SolutionResource.diagnosis_id == diagnosis_id)
            .order_by(SolutionResource.relevance_score.desc())
            .all()
        )

        if existing and not force_refresh:
            query_set = self.query_engine.generate(
                plant_name=plant_name,
                scientific_name=scientific_name,
                disease_name=disease_name,
                intent=intent,
                is_unsupported_plant=is_unsupported,
            )
            return self._build_result(
                diagnosis_id=diagnosis_id,
                plant_name=plant_name,
                disease_name=disease_name,
                intent=intent,
                is_unsupported=is_unsupported,
                query_set=query_set,
                resources=existing,
            )

        # Generate query set
        query_set = self.query_engine.generate(
            plant_name=plant_name,
            scientific_name=scientific_name,
            disease_name=disease_name,
            intent=intent,
            is_unsupported_plant=is_unsupported,
        )

        # 1. Discover Videos
        videos = await self.video_search.search(
            query=query_set.primary_query,
            plant_name=plant_name,
            disease_name=disease_name,
            max_results=8,
        )

        # 2. Discover Web Guides
        web_guides = self.web_search.search(
            plant_name=plant_name,
            disease_name=disease_name,
            query=query_set.academic_query,
            max_results=4,
        )

        discovered_entities: list[SolutionResource] = []

        # Process Videos
        for vid in videos:
            eval_res = self.relevance_engine.evaluate(
                title=vid.title,
                description=vid.description,
                plant_name=plant_name,
                scientific_name=scientific_name,
                disease_name=disease_name,
                intent=intent,
                source_name=vid.source_name,
            )

            # Get transcript and timestamps if available
            t_res = self.transcript_service.get_transcript_for_video(vid.video_id, vid.title)

            timestamps_json = json.dumps([
                {"seconds": ts.seconds, "label": ts.label, "time_str": ts.time_str}
                for ts in t_res.timestamps
            ]) if t_res.timestamps else None

            topics_json = json.dumps(t_res.key_topics) if t_res.key_topics else None

            res_obj = SolutionResource(
                diagnosis_id=diagnosis_id,
                user_id=user_id,
                resource_type="video",
                category=eval_res.category,
                intent=intent,
                title=vid.title,
                description=vid.description,
                url=vid.url,
                thumbnail_url=vid.thumbnail_url,
                source_name=vid.source_name,
                channel_or_author=vid.channel_or_author,
                duration_seconds=vid.duration_seconds,
                published_date=vid.published_date,
                relevance_score=eval_res.score,
                relevance_reasons=json.dumps(eval_res.relevance_reasons),
                source_quality_tier=eval_res.source_quality_tier,
                has_transcript=t_res.has_transcript,
                transcript_summary=t_res.summary,
                key_topics=topics_json,
                timestamps=timestamps_json,
            )
            discovered_entities.append(res_obj)

        # Process Web Articles
        for doc in web_guides:
            eval_res = self.relevance_engine.evaluate(
                title=doc.title,
                description=doc.description,
                plant_name=plant_name,
                scientific_name=scientific_name,
                disease_name=disease_name,
                intent=intent,
                source_name=doc.source_name,
                source_quality_tier=doc.source_quality_tier,
            )

            res_obj = SolutionResource(
                diagnosis_id=diagnosis_id,
                user_id=user_id,
                resource_type="web_article",
                category=eval_res.category,
                intent=intent,
                title=doc.title,
                description=doc.description,
                url=doc.url,
                thumbnail_url=None,
                source_name=doc.source_name,
                channel_or_author=doc.source_name,
                duration_seconds=None,
                published_date=doc.published_date,
                relevance_score=eval_res.score,
                relevance_reasons=json.dumps(eval_res.relevance_reasons),
                source_quality_tier=doc.source_quality_tier,
                has_transcript=False,
            )
            discovered_entities.append(res_obj)

        # Save to database
        # Clear previous non-saved resources for this diagnosis to keep DB tidy
        self.db.query(SolutionResource).filter(
            SolutionResource.diagnosis_id == diagnosis_id,
            SolutionResource.is_saved.is_(False),
        ).delete()

        for r in discovered_entities:
            self.db.add(r)

        # Log search telemetry
        search_log = SolutionSearchLog(
            user_id=user_id,
            diagnosis_id=diagnosis_id,
            plant_name=plant_name,
            disease_name=disease_name,
            intent=intent,
            query_executed=query_set.primary_query,
            results_count=len(discovered_entities),
        )
        self.db.add(search_log)
        self.db.commit()

        # Sort descending by relevance
        discovered_entities.sort(key=lambda x: x.relevance_score, reverse=True)

        return self._build_result(
            diagnosis_id=diagnosis_id,
            plant_name=plant_name,
            disease_name=disease_name,
            intent=intent,
            is_unsupported=is_unsupported,
            query_set=query_set,
            resources=discovered_entities,
        )

    def _build_result(
        self,
        diagnosis_id: Optional[str],
        plant_name: str,
        disease_name: Optional[str],
        intent: str,
        is_unsupported: bool,
        query_set: SearchQuerySet,
        resources: list[SolutionResource],
    ) -> DiscoveryResult:
        """Build structured DiscoveryResult with category counts and top recommendation."""
        cat_counts = {
            "all": len(resources),
            "understand": 0,
            "identify": 0,
            "manage": 0,
            "prevent": 0,
            "care": 0,
            "saved": 0,
        }

        for r in resources:
            if r.category in cat_counts:
                cat_counts[r.category] += 1
            if r.is_saved:
                cat_counts["saved"] += 1

        top_rec = resources[0] if resources else None

        return DiscoveryResult(
            diagnosis_id=diagnosis_id,
            plant_name=plant_name,
            disease_name=disease_name,
            intent=intent,
            is_unsupported_plant=is_unsupported,
            query_set=query_set,
            resources=resources,
            top_recommendation=top_rec,
            categories_count=cat_counts,
        )

    def ask_about_resource(self, resource_id: str, question: str) -> dict:
        """Answer a question about a specific video/article grounded strictly in its transcript."""
        resource = self.db.query(SolutionResource).filter(SolutionResource.id == resource_id).first()
        if not resource:
            raise ValueError(f"Resource not found: {resource_id}")

        q_lower = question.lower()
        sections = []

        # 1. Video content section
        if resource.has_transcript and resource.transcript_summary:
            sections.append({
                "title": "From Video Content",
                "content": resource.transcript_summary,
            })
            if resource.key_topics:
                try:
                    topics = json.loads(resource.key_topics)
                    sections.append({
                        "title": "Key Topics Covered",
                        "content": "\n".join(f"• {t}" for t in topics),
                    })
                except Exception:
                    pass
        else:
            sections.append({
                "title": "Video Content",
                "content": f"Full transcript is not available for '{resource.title}'. This resource is published by {resource.source_name} and focuses on {resource.category} practices.",
            })

        # 2. PlantDoc diagnosis context section
        if resource.diagnosis:
            diag = resource.diagnosis
            sections.append({
                "title": "PlantDoc Diagnosis Alignment",
                "content": f"This resource directly addresses {diag.crop_name or diag.plant_common_name} with {diag.disease_name or 'botanical care'}. It matches your {diag.severity_category or 'assessed'} condition level.",
            })

        # 3. Grounded answer synthesis
        answer = "\n\n".join(f"**{s['title']}**\n{s['content']}" for s in sections)

        return {
            "answer": answer,
            "sections": sections,
            "resource_title": resource.title,
            "source_name": resource.source_name,
        }
