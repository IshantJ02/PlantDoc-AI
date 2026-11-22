"""PlantDoc AI — Search Query Generator

Generates multi-tier, context-grounded search queries derived from
actual PlantDoc diagnosis context and user intent.

Strictly excludes any personally identifiable information (PII),
private notes, or user IDs.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SearchQuerySet:
    """A collection of targeted queries generated for resource discovery."""
    primary_query: str
    secondary_query: str
    academic_query: str
    category_queries: dict[str, str] = field(default_factory=dict)
    search_context_summary: list[str] = field(default_factory=list)


class SearchQueryEngine:
    """
    Constructs targeted search queries from plant diagnosis context.

    Adapts dynamically depending on:
    - User Intent: understand, identify, manage, prevent, care, recovery
    - Condition type: supported crop disease, unsupported plant, healthy plant
    - Plant part & severity
    """

    INTENT_KEYWORDS = {
        "understand": "disease causes etiology life cycle",
        "identify": "identification visual symptoms leaf diagnosis",
        "manage": "management control treatment agronomy",
        "prevent": "prevention cultural controls crop protection",
        "care": "plant care growing guide maintenance watering nutrition",
        "recovery": "rehabilitation crop recovery revival pruning",
        "general": "disease symptoms management guide",
    }

    def generate(
        self,
        plant_name: str,
        scientific_name: Optional[str] = None,
        disease_name: Optional[str] = None,
        plant_part: str = "leaf",
        severity: Optional[str] = None,
        symptoms: Optional[str] = None,
        intent: str = "manage",
        is_unsupported_plant: bool = False,
        trend: Optional[str] = None,
    ) -> SearchQuerySet:
        """Generate targeted search queries from diagnosis context."""
        intent_clean = (intent or "manage").lower().strip()
        intent_kw = self.INTENT_KEYWORDS.get(intent_clean, "management")

        clean_plant = (plant_name or "Plant").strip()
        is_healthy = bool(disease_name and "healthy" in disease_name.lower())

        context_summary = [f"Plant: {clean_plant}"]
        if scientific_name:
            context_summary.append(f"Species: {scientific_name}")

        # Case 1: Healthy Plant or Plant Care Only
        if is_healthy:
            context_summary.append("Status: Healthy / Maintenance")
            primary = f"{clean_plant} plant care healthy growth maintenance"
            secondary = f"how to care for {clean_plant} optimal growing conditions"
            academic = f"{scientific_name or clean_plant} cultivation extension guide" if scientific_name else f"{clean_plant} agronomy extension guide"
            
            category_queries = {
                "understand": f"{clean_plant} plant biology growth stages",
                "identify": f"{clean_plant} healthy leaf characteristics identification",
                "manage": f"{clean_plant} fertilizer watering pruning guide",
                "prevent": f"{clean_plant} common disease prevention tips",
                "care": f"{clean_plant} complete plant care guide",
            }

        # Case 2: Unsupported Plant (e.g. Rose, Mango - identification only, no confirmed disease model)
        elif is_unsupported_plant or not disease_name:
            context_summary.append("Scope: Botanical Care & Problem Identification")
            primary = f"{clean_plant} {plant_part} problems disease identification care"
            secondary = f"{clean_plant} common leaf diseases symptoms management"
            academic = f"{scientific_name or clean_plant} common diseases university extension"
            
            category_queries = {
                "understand": f"{clean_plant} common diseases etiology",
                "identify": f"{clean_plant} leaf spot diagnosis identification",
                "manage": f"{clean_plant} leaf disease treatment organic management",
                "prevent": f"{clean_plant} disease prevention garden maintenance",
                "care": f"{clean_plant} optimal care growing practices",
            }

        # Case 3: Supported Disease Diagnosis (e.g. Tomato Early Blight)
        else:
            clean_disease = disease_name.strip()
            context_summary.append(f"Detected Condition: {clean_disease}")
            if severity:
                context_summary.append(f"Severity: {severity.replace('_', ' ').title()}")
            context_summary.append(f"Focus Intent: {intent_clean.title()}")

            # Query building with intent emphasis
            if intent_clean == "identify":
                primary = f"{clean_plant} {clean_disease} {plant_part} symptoms identification"
                secondary = f"how to identify {clean_disease} on {clean_plant} leaves"
            elif intent_clean == "prevent":
                primary = f"{clean_plant} {clean_disease} prevention cultural controls"
                secondary = f"preventing {clean_disease} in {clean_plant} organic"
            elif intent_clean == "understand":
                primary = f"{clean_plant} {clean_disease} life cycle causes pathogen"
                secondary = f"what causes {clean_disease} in {clean_plant}"
            elif intent_clean == "care" or intent_clean == "recovery":
                primary = f"{clean_plant} recovery after {clean_disease} pruning care"
                secondary = f"saving {clean_plant} infected with {clean_disease}"
            else: # manage / default
                primary = f"{clean_plant} {clean_disease} management control"
                secondary = f"how to treat {clean_disease} on {clean_plant} {plant_part}s"

            if trend and trend.lower() == "increasing":
                secondary += " severe outbreak progression"

            # Academic / Extension query uses scientific botanical or university extension terms
            if scientific_name:
                academic = f"{scientific_name} {clean_disease} university extension control"
            else:
                academic = f"{clean_plant} {clean_disease} integrated pest management extension"

            category_queries = {
                "understand": f"{clean_plant} {clean_disease} pathogen life cycle causes",
                "identify": f"{clean_plant} {clean_disease} visual leaf symptoms identification",
                "manage": f"{clean_plant} {clean_disease} organic chemical control treatment",
                "prevent": f"{clean_plant} {clean_disease} prevention crop rotation airflow",
                "care": f"{clean_plant} plant care maintenance healthy growth",
            }

        return SearchQuerySet(
            primary_query=primary,
            secondary_query=secondary,
            academic_query=academic,
            category_queries=category_queries,
            search_context_summary=context_summary,
        )
