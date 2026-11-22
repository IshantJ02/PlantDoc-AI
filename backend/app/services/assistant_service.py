"""PlantDoc AI — Ask PlantDoc Assistant

Context-grounded AI assistant that answers questions about
plant diagnoses using actual model results, knowledge base,
and visual evidence.

Uses Ollama if available, falls back to structured
knowledge-based responses.
"""

import json
from dataclasses import dataclass, field
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger
from app.repositories.diagnosis_repository import DiagnosisRepository
from app.repositories.disease_repository import DiseaseRepository


@dataclass
class AssistantResponse:
    """Structured response from Ask PlantDoc."""
    answer: str
    sections: list[dict] = field(default_factory=list)
    source: str = "knowledge_base"  # ollama | knowledge_base
    context_used: list[str] = field(default_factory=list)


# Pre-built question suggestions
DIAGNOSIS_SUGGESTIONS = [
    "What does this diagnosis mean?",
    "How severe is this condition?",
    "What should I do next?",
    "What caused this disease?",
    "How can I prevent this in the future?",
    "Why did PlantDoc predict this disease?",
    "What are the visual signs of this disease?",
]

PLANT_ONLY_SUGGESTIONS = [
    "Tell me about this plant.",
    "What diseases commonly affect this plant?",
    "How should I care for this plant?",
    "Is this plant commonly cultivated?",
]


class PlantDocAssistant:
    """
    Context-grounded plant assistant.

    Receives diagnosis context and answers questions using:
    1. Actual model results
    2. Knowledge base information
    3. Visual evidence metadata
    4. Optional LLM (Ollama) for natural language generation
    """

    def __init__(self, db: Session):
        self.db = db
        self.diag_repo = DiagnosisRepository(db)
        self.disease_repo = DiseaseRepository(db)

    def ask(
        self,
        question: str,
        diagnosis_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> AssistantResponse:
        """Answer a question with diagnosis context."""
        context = self._build_context(diagnosis_id, user_id)

        # Try Ollama first
        if settings.ollama_base_url and settings.ollama_model:
            try:
                return self._ask_ollama(question, context)
            except Exception as e:
                logger.warning(f"Ollama unavailable, using knowledge base: {e}")

        # Fallback: structured knowledge-based response
        return self._ask_knowledge_base(question, context)

    def get_suggestions(self, diagnosis_id: str, user_id: str) -> list[str]:
        """Get contextual question suggestions for a diagnosis."""
        diagnosis = self.diag_repo.get_by_id(diagnosis_id)
        if not diagnosis or diagnosis.user_id != user_id:
            return PLANT_ONLY_SUGGESTIONS

        if diagnosis.status == "no_plant":
            return ["What types of images work best?", "What plants can PlantDoc identify?"]

        if diagnosis.disease_supported and diagnosis.disease_name:
            return DIAGNOSIS_SUGGESTIONS
        else:
            return PLANT_ONLY_SUGGESTIONS

    def _build_context(
        self, diagnosis_id: Optional[str], user_id: Optional[str]
    ) -> dict:
        """Build context from diagnosis data."""
        context = {"has_diagnosis": False}

        if not diagnosis_id:
            return context

        diagnosis = self.diag_repo.get_by_id(diagnosis_id)
        if not diagnosis:
            return context

        if user_id and diagnosis.user_id != user_id:
            return context

        context["has_diagnosis"] = True
        context["status"] = diagnosis.status
        context["plant_detected"] = diagnosis.plant_detected
        context["plant_name"] = diagnosis.plant_common_name
        context["plant_scientific"] = diagnosis.plant_scientific_name
        context["plant_family"] = diagnosis.plant_family
        context["disease_supported"] = diagnosis.disease_supported
        context["disease_name"] = diagnosis.disease_name
        context["disease_confidence"] = diagnosis.disease_confidence
        context["severity_category"] = diagnosis.severity_category
        context["severity_score"] = diagnosis.severity_score
        context["affected_area"] = diagnosis.affected_area_percentage
        context["confidence_level"] = diagnosis.confidence_level

        # Load knowledge base
        if diagnosis.disease_id:
            disease = self.disease_repo.get_by_id(diagnosis.disease_id)
            if disease:
                context["kb_symptoms"] = disease.symptoms
                context["kb_causes"] = disease.causes
                context["kb_prevention"] = disease.prevention
                context["kb_management"] = disease.management
                context["kb_treatment"] = disease.treatment_info
                context["kb_environmental"] = disease.environmental_factors

        return context

    def _ask_ollama(self, question: str, context: dict) -> AssistantResponse:
        """Query Ollama with structured context."""
        system_prompt = self._build_system_prompt(context)

        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": question,
                "system": system_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "num_predict": 500,
                },
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        answer = data.get("response", "Unable to generate a response.")

        return AssistantResponse(
            answer=answer,
            source="ollama",
            context_used=list(context.keys()),
        )

    def _build_system_prompt(self, context: dict) -> str:
        """Build a system prompt grounded in diagnosis context."""
        parts = [
            "You are PlantDoc, a plant health assistant.",
            "Answer ONLY based on the provided context.",
            "Never fabricate diagnoses or scientific information.",
            "Clearly distinguish between model predictions and general knowledge.",
            "If unsure, say so explicitly.",
            "",
        ]

        if context.get("has_diagnosis"):
            parts.append("DIAGNOSIS CONTEXT:")
            if context.get("plant_name"):
                parts.append(f"Plant: {context['plant_name']} ({context.get('plant_scientific', 'N/A')})")
            if context.get("disease_name"):
                parts.append(f"Disease prediction: {context['disease_name']}")
                parts.append(f"Confidence: {context.get('confidence_level', 'N/A')}")
            if context.get("severity_category"):
                parts.append(f"Severity: {context['severity_category']}")
            if context.get("affected_area") is not None:
                parts.append(f"Affected area: {context['affected_area']}%")
            if context.get("kb_symptoms"):
                parts.append(f"\nKNOWN SYMPTOMS: {context['kb_symptoms']}")
            if context.get("kb_causes"):
                parts.append(f"\nKNOWN CAUSES: {context['kb_causes']}")
            if context.get("kb_management"):
                parts.append(f"\nMANAGEMENT: {context['kb_management']}")
        else:
            parts.append("No specific diagnosis context available.")
            parts.append("Answer general plant questions only.")

        return "\n".join(parts)

    def _ask_knowledge_base(self, question: str, context: dict) -> AssistantResponse:
        """Generate a structured response from knowledge base."""
        sections = []
        context_used = []
        q = question.lower()

        if not context.get("has_diagnosis"):
            return AssistantResponse(
                answer=(
                    "No diagnosis context is available for this question. "
                    "Please ask a question about a specific diagnosis result."
                ),
                source="knowledge_base",
            )

        # Build response based on question type
        if any(w in q for w in ["what", "mean", "diagnosis", "result", "predict"]):
            sections.append(self._section_observation(context))
            sections.append(self._section_model_result(context))
            if context.get("kb_symptoms"):
                sections.append(self._section_knowledge(context, "symptoms"))
            context_used = ["model_result", "knowledge_base"]

        elif any(w in q for w in ["severe", "severity", "damage", "bad"]):
            sections.append(self._section_severity(context))
            context_used = ["severity", "affected_area"]

        elif any(w in q for w in ["cause", "why", "reason"]):
            if context.get("kb_causes"):
                sections.append(self._section_knowledge(context, "causes"))
            sections.append(self._section_model_result(context))
            context_used = ["knowledge_base", "model_result"]

        elif any(w in q for w in ["prevent", "avoid", "future"]):
            if context.get("kb_prevention"):
                sections.append(self._section_knowledge(context, "prevention"))
            if context.get("kb_management"):
                sections.append(self._section_knowledge(context, "management"))
            context_used = ["knowledge_base"]

        elif any(w in q for w in ["do", "next", "treat", "recommend"]):
            sections.append(self._section_recommendation(context))
            context_used = ["knowledge_base", "severity"]

        elif any(w in q for w in ["sign", "symptom", "visual", "look"]):
            if context.get("kb_symptoms"):
                sections.append(self._section_knowledge(context, "symptoms"))
            context_used = ["knowledge_base"]

        else:
            sections.append(self._section_observation(context))
            sections.append(self._section_model_result(context))
            context_used = ["model_result"]

        # Always add limitation
        sections.append({
            "title": "Limitation",
            "content": (
                "This analysis is based on automated image processing "
                "and should not replace professional agricultural consultation."
            ),
        })

        answer = "\n\n".join(
            f"**{s['title']}**\n{s['content']}" for s in sections
        )

        return AssistantResponse(
            answer=answer,
            sections=sections,
            source="knowledge_base",
            context_used=context_used,
        )

    def _section_observation(self, ctx: dict) -> dict:
        parts = []
        if ctx.get("plant_name"):
            parts.append(f"PlantDoc identified this as {ctx['plant_name']}.")
        if ctx.get("disease_name") and ctx.get("disease_supported"):
            parts.append(f"The disease classifier predicted: {ctx['disease_name']}.")
        elif not ctx.get("disease_supported"):
            parts.append("Disease analysis is not available for this plant.")
        return {"title": "Observation", "content": " ".join(parts) or "No observation available."}

    def _section_model_result(self, ctx: dict) -> dict:
        parts = []
        if ctx.get("disease_name"):
            conf = ctx.get("disease_confidence")
            level = ctx.get("confidence_level", "N/A")
            parts.append(f"Prediction: {ctx['disease_name']}")
            if conf:
                parts.append(f"Confidence: {conf:.1%} ({level})")
        return {"title": "Model Result", "content": "\n".join(parts) or "No disease prediction available."}

    def _section_severity(self, ctx: dict) -> dict:
        parts = []
        if ctx.get("severity_category"):
            parts.append(f"Severity: {ctx['severity_category']}")
        if ctx.get("affected_area") is not None:
            parts.append(f"Estimated affected area: {ctx['affected_area']:.1f}%")
        if ctx.get("severity_score") is not None:
            parts.append(f"Severity score: {ctx['severity_score']:.2f}")
        parts.append(
            "Note: Severity is estimated from image analysis and "
            "represents an application-defined category."
        )
        return {"title": "Severity Assessment", "content": "\n".join(parts)}

    def _section_knowledge(self, ctx: dict, field: str) -> dict:
        titles = {
            "symptoms": "Known Symptoms",
            "causes": "Known Causes",
            "prevention": "Prevention",
            "management": "Management",
        }
        key = f"kb_{field}"
        content = ctx.get(key, "Information not available.")
        return {"title": titles.get(field, field.title()), "content": content}

    def _section_recommendation(self, ctx: dict) -> dict:
        parts = []
        severity = ctx.get("severity_category", "")
        if severity in ("severe",):
            parts.append("Given the severity, consider immediate treatment.")
        elif severity in ("moderate",):
            parts.append("Monitor closely and consider preventive treatment.")
        else:
            parts.append("Continue regular monitoring.")

        if ctx.get("kb_management"):
            parts.append(f"\n{ctx['kb_management']}")
        if ctx.get("kb_treatment"):
            parts.append(f"\n{ctx['kb_treatment']}")

        return {"title": "Recommendation", "content": "\n".join(parts)}
