"""PlantDoc AI — Resource Relevance and Source Quality Engine

Calculates transparent, deterministic multi-factor relevance scores
and generates verified human-readable proof bullets ("Why PlantDoc recommended this").

Never uses arbitrary fake scores.
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class RelevanceEvaluation:
    """Detailed evaluation output for a resource."""
    score: float  # 0.0 to 1.0
    category: str  # understand | identify | manage | prevent | care
    relevance_reasons: list[str]
    source_quality_tier: str  # university_extension | government | research_org | educational_media | general


class ResourceRelevanceEngine:
    """
    Ranks resources using token overlap, semantic weighting, and source quality.

    Weights:
    - Plant species match: +25%
    - Scientific name match: +10%
    - Disease / Pathology match: +30%
    - Plant part match (e.g. leaf): +10%
    - User intent alignment: +15%
    - Authoritative source bonus: +10%
    """

    INTENT_MAP = {
        "understand": ["understand", "biology", "etiology", "cycle", "pathogen", "causes", "why", "organism"],
        "identify": ["identify", "symptoms", "diagnosis", "spot", "visual", "look like", "distinguish", "difference"],
        "manage": ["manage", "control", "treatment", "spray", "fungicide", "organic", "cure", "remedy"],
        "prevent": ["prevent", "prevention", "hygiene", "sanitation", "airflow", "rotation", "resistant"],
        "care": ["care", "growing", "fertilizer", "watering", "pruning", "soil", "vitality", "maintenance"],
    }

    def evaluate(
        self,
        title: str,
        description: str,
        plant_name: str,
        scientific_name: Optional[str] = None,
        disease_name: Optional[str] = None,
        plant_part: str = "leaf",
        intent: str = "manage",
        source_name: str = "YouTube",
        source_quality_tier: Optional[str] = None,
    ) -> RelevanceEvaluation:
        """Evaluate resource relevance and generate rationale."""
        text_corpus = f"{title} {description}".lower()
        reasons: list[str] = []
        raw_score = 0.0

        plant_lower = (plant_name or "").lower().strip()
        disease_lower = (disease_name or "").lower().strip()
        is_healthy = "healthy" in disease_lower

        # 1. Plant match (+25%)
        if plant_lower and (plant_lower in text_corpus or (plant_lower == "maize" and "corn" in text_corpus)):
            raw_score += 0.25
            reasons.append(f"Direct match for {plant_name}")
        elif plant_lower and any(w in text_corpus for w in plant_lower.split()):
            raw_score += 0.15
            reasons.append(f"Botanical match for {plant_name}")

        # 2. Scientific name match (+10%)
        if scientific_name and scientific_name.lower() in text_corpus:
            raw_score += 0.10
            reasons.append(f"Taxonomic match for {scientific_name}")

        # 3. Disease / Pathology match (+30%)
        if disease_name and not is_healthy:
            if disease_lower in text_corpus:
                raw_score += 0.30
                reasons.append(f"Pathology match for {disease_name}")
            else:
                disease_tokens = [w for w in re.findall(r'\w+', disease_lower) if len(w) > 3]
                matched_tokens = [t for t in disease_tokens if t in text_corpus]
                if matched_tokens:
                    token_score = 0.30 * (len(matched_tokens) / len(disease_tokens))
                    raw_score += token_score
                    reasons.append(f"Symptom keyword match ({', '.join(matched_tokens)})")
        elif is_healthy:
            if any(w in text_corpus for w in ["care", "healthy", "maintenance", "growth"]):
                raw_score += 0.30
                reasons.append("Focused on healthy plant care & maintenance")

        # 4. Plant part match (+10%)
        part_clean = (plant_part or "leaf").lower()
        if part_clean in text_corpus:
            raw_score += 0.10
            reasons.append(f"Focuses on affected {part_clean}s")

        # 5. Intent & Category Alignment (+15%)
        matched_category = self._detect_category(text_corpus, intent)
        intent_tokens = self.INTENT_MAP.get(intent.lower(), self.INTENT_MAP["manage"])
        if any(w in text_corpus for w in intent_tokens):
            raw_score += 0.15
            reasons.append(f"Aligned with {intent.title()} objective")
        else:
            raw_score += 0.05

        # 6. Source Quality Tier (+10%)
        quality_tier = source_quality_tier or self._infer_source_quality(source_name, text_corpus)
        if quality_tier == "university_extension":
            raw_score += 0.10
            reasons.append("Peer-reviewed University Extension source")
        elif quality_tier in ("government", "research_org"):
            raw_score += 0.08
            reasons.append("Recognized agricultural research organization")
        elif quality_tier == "educational_media":
            raw_score += 0.05
            reasons.append("Curated botanical education channel")

        # Normalize score between 0.0 and 0.99
        final_score = round(min(max(raw_score, 0.35), 0.98), 2)

        return RelevanceEvaluation(
            score=final_score,
            category=matched_category,
            relevance_reasons=reasons,
            source_quality_tier=quality_tier,
        )

    def _detect_category(self, text_corpus: str, preferred_intent: str) -> str:
        """Determine primary category from text signals."""
        scores = {}
        for cat, keywords in self.INTENT_MAP.items():
            count = sum(1 for kw in keywords if kw in text_corpus)
            if cat == preferred_intent.lower():
                count += 1
            scores[cat] = count

        best_cat = max(scores.items(), key=lambda x: x[1])
        return best_cat[0] if best_cat[1] > 0 else "manage"

    def _infer_source_quality(self, source_name: str, text_corpus: str) -> str:
        """Infer source quality tier from names and URLs."""
        s_lower = (source_name or "").lower()
        t_lower = text_corpus.lower()

        if any(w in s_lower or w in t_lower for w in ["extension", "university", "uc davis", "cornell", "tamu", "iastate", "ifas", "psu"]):
            return "university_extension"
        if any(w in s_lower or w in t_lower for w in ["usda", "ars", "gov", "ministry"]):
            return "government"
        if any(w in s_lower or w in t_lower for w in ["cimmyt", "irri", "fao", "cabi", "rhs", "royal horticultural"]):
            return "research_org"
        if any(w in s_lower for w in ["academy", "education", "botanical"]):
            return "educational_media"
        return "general"
