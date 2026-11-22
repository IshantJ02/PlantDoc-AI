"""PlantDoc AI — Disease Capability Resolver

Determines whether disease analysis is available for an identified plant.
Uses the database crops/diseases and the plant taxonomy to make this determination.
"""

from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.crop_repository import CropRepository
from app.repositories.disease_repository import DiseaseRepository


@dataclass
class CapabilityResult:
    """Result of disease capability check."""
    is_supported: bool = False
    matched_crop_id: str | None = None
    matched_crop_name: str | None = None
    available_diseases: list[str] = field(default_factory=list)
    disease_count: int = 0
    model_info: str | None = None
    reason: str | None = None


class DiseaseCapabilityResolver:
    """
    Determines if disease analysis is available for a given plant.

    Checks the database for matching crops and their supported diseases.
    Uses fuzzy matching to handle variations in plant names.
    """

    # Name mappings for fuzzy matching
    NAME_ALIASES = {
        "cherry tomato": "tomato",
        "tomato plant": "tomato",
        "corn": "maize",
        "corn plant": "maize",
        "paddy": "rice",
        "rice plant": "rice",
        "grapevine": "grape",
        "grape vine": "grape",
        "apple tree": "apple",
        "wheat plant": "wheat",
        "potato plant": "potato",
    }

    def __init__(self, db: Session):
        self.crop_repo = CropRepository(db)
        self.disease_repo = DiseaseRepository(db)

    def check(self, plant_name: str) -> CapabilityResult:
        """Check if disease analysis is available for the given plant."""
        if not plant_name:
            return CapabilityResult(
                reason="No plant name provided for capability check"
            )

        # Normalize the name
        normalized = plant_name.lower().strip()
        resolved = self.NAME_ALIASES.get(normalized, normalized)

        # Try exact match
        crop = self.crop_repo.get_by_name(resolved)

        # Try with title case
        if not crop:
            crop = self.crop_repo.get_by_name(resolved.title())

        # Try original name
        if not crop and resolved != normalized:
            crop = self.crop_repo.get_by_name(plant_name)

        if not crop:
            return CapabilityResult(
                is_supported=False,
                reason=(
                    f"Disease diagnosis is not currently available for "
                    f"{plant_name}. The system supports disease analysis "
                    f"for specific crops only."
                ),
            )

        if not crop.is_active:
            return CapabilityResult(
                is_supported=False,
                matched_crop_name=crop.name,
                reason=f"Disease analysis for {crop.name} is currently disabled.",
            )

        # Get available diseases
        diseases = self.disease_repo.get_by_crop_id(crop.id)
        disease_names = [d.name for d in diseases if d.is_active]

        return CapabilityResult(
            is_supported=True,
            matched_crop_id=crop.id,
            matched_crop_name=crop.name,
            available_diseases=disease_names,
            disease_count=len(disease_names),
            model_info=f"Disease classifier for {crop.name} ({len(disease_names)} classes)",
        )

    def get_all_capabilities(self) -> list[CapabilityResult]:
        """Get capabilities for all supported crops."""
        crops = self.crop_repo.list_active()
        results = []
        for crop in crops:
            diseases = self.disease_repo.get_by_crop_id(crop.id)
            disease_names = [d.name for d in diseases if d.is_active]
            results.append(CapabilityResult(
                is_supported=True,
                matched_crop_id=crop.id,
                matched_crop_name=crop.name,
                available_diseases=disease_names,
                disease_count=len(disease_names),
            ))
        return results
