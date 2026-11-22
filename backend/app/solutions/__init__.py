"""PlantDoc AI — Solutions Package"""

from app.solutions.discovery_engine import ResourceDiscoveryEngine, DiscoveryResult
from app.solutions.query_generator import SearchQueryEngine, SearchQuerySet
from app.solutions.video_search import VideoSearchEngine
from app.solutions.web_search import WebResourceSearchEngine
from app.solutions.relevance_engine import ResourceRelevanceEngine
from app.solutions.transcript_service import TranscriptService

__all__ = [
    "ResourceDiscoveryEngine",
    "DiscoveryResult",
    "SearchQueryEngine",
    "SearchQuerySet",
    "VideoSearchEngine",
    "WebResourceSearchEngine",
    "ResourceRelevanceEngine",
    "TranscriptService",
]
