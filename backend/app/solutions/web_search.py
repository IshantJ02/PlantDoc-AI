"""PlantDoc AI — Web Resource Discovery Engine

Discovers authoritative agronomic articles, university extension fact sheets,
and diagnostic guides from recognized institutions (.edu, USDA, AgriLife, UC Davis, FAO).
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class DiscoveredWebResource:
    """An authoritative web article or extension guide."""
    title: str
    description: str
    url: str
    source_name: str
    published_date: str | None
    source_quality_tier: str  # university_extension | government | research_org | educational_media


AUTHORITATIVE_WEB_REPOSITORY = [
    {
        "title": "Tomato Early Blight (Alternaria solani) — Integrated Pest Management Guidelines",
        "description": "Comprehensive UC IPM guidelines covering biological cycles, resistant varieties, overhead watering risks, and OMRI-listed copper fungicides for commercial and home gardens.",
        "url": "https://ipm.ucanr.edu/agriculture/tomato/early-blight/",
        "source_name": "UC Statewide IPM Program",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["tomato", "early blight", "alternaria solani", "leaf", "manage", "prevent", "organic"],
    },
    {
        "title": "Cornell Extension Fact Sheet: Late Blight on Tomatoes and Potatoes",
        "description": "Cornell University Plant Pathology diagnostic sheet detailing oospore survival, spore trapping networks, sanitation, and targeted fungicides.",
        "url": "https://vegetablemdonline.ppath.cornell.edu/factsheets/Potato_LateBlt.htm",
        "source_name": "Cornell Cooperative Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["tomato", "potato", "late blight", "phytophthora", "leaf", "stem", "manage", "prevent"],
    },
    {
        "title": "Tomato Leaf Mold: Passalora fulva Disease Profile",
        "description": "University of Minnesota Extension agronomy guide on relative humidity management, greenhouse ventilation, and resistant hybrid selections.",
        "url": "https://extension.umn.edu/plant-diseases/tomato-leaf-mold",
        "source_name": "University of Minnesota Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2023",
        "tags": ["tomato", "leaf mold", "passalora", "leaf", "greenhouse", "manage"],
    },
    {
        "title": "Texas A&M AgriLife: Potato Disease Identification and Field Management",
        "description": "Field scout manual covering Early Blight, Late Blight, Blackleg, and Common Scab with economic thresholds and spray schedules.",
        "url": "https://plantpathology.tamu.edu/plant-disease-handbook/food-crops/potato/",
        "source_name": "Texas A&M AgriLife Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["potato", "early blight", "late blight", "leaf", "tuber", "manage", "identify"],
    },
    {
        "title": "Iowa State Integrated Pest Management: Corn Leaf Diseases",
        "description": "Detailed scouting keys for Northern Corn Leaf Blight, Gray Leaf Spot, and Southern Rust in midwestern maize production.",
        "url": "https://crops.extension.iastate.edu/cropnews/corn-leaf-diseases-guide",
        "source_name": "Iowa State University Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["maize", "corn", "northern leaf blight", "gray leaf spot", "leaf", "scouting", "manage"],
    },
    {
        "title": "IRRI Rice Knowledge Bank: Rice Blast and Sheath Blight Management",
        "description": "Global rice pathology handbook from the International Rice Research Institute detailing field drainage, balanced nitrogen fertilization, and varietal selection.",
        "url": "http://www.knowledgebank.irri.org/step-by-step-production/growth/pests-and-diseases/diseases/blast",
        "source_name": "International Rice Research Institute",
        "source_quality_tier": "research_org",
        "published_date": "2024",
        "tags": ["rice", "blast", "magnaporthe", "leaf", "paddy", "manage", "prevent"],
    },
    {
        "title": "USDA-ARS Wheat Disease Compendium: Stripe Rust and Stem Rust",
        "description": "United States Department of Agriculture Agricultural Research Service bulletin on Puccinia pathogen surveillance, airborne spore pathways, and cultivar resistance.",
        "url": "https://www.ars.usda.gov/midwest-area/st-paul-mn/cereal-disease-lab/docs/rusts/wheat-rusts-overview/",
        "source_name": "USDA Agricultural Research Service",
        "source_quality_tier": "government",
        "published_date": "2023",
        "tags": ["wheat", "rust", "stripe rust", "leaf", "puccinia", "manage", "prevent"],
    },
    {
        "title": "Penn State Extension: Apple Scab Management in Commercial Orchards",
        "description": "Fungicide timing, Mills periods, degree-day tracking, and post-harvest leaf shredding to suppress overwintering Venturia inaequalis inoculum.",
        "url": "https://extension.psu.edu/apple-scab-management",
        "source_name": "Penn State Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["apple", "scab", "venturia", "leaf", "fruit", "orchard", "prevent", "manage"],
    },
    {
        "title": "Virginia Tech Viticulture: Grape Disease Management Guide",
        "description": "Annual spray and cultural bulletin for Eastern United States vineyards covering Black Rot, Downy Mildew, and Powdery Mildew control.",
        "url": "https://www.sites.ext.vt.edu/grape-pathology/grape-disease-guide/",
        "source_name": "Virginia Tech Cooperative Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["grape", "black rot", "downy mildew", "vitis", "vineyard", "manage", "prevent"],
    },
    {
        "title": "Royal Horticultural Society: Rose Care and Problem Solver Guide",
        "description": "Botanical guidance on diagnosing Rose Black Spot, Powdery Mildew, Rose Aphids, nutrient balance, mulch application, and pruning protocols.",
        "url": "https://www.rhs.org.uk/plants/roses/growing-guide",
        "source_name": "Royal Horticultural Society",
        "source_quality_tier": "research_org",
        "published_date": "2024",
        "tags": ["rose", "black spot", "leaf", "flower", "care", "pruning", "manage", "prevent"],
    },
    {
        "title": "University of Florida IFAS: Homeowner Guide to Diagnosing Foliage Problems",
        "description": "Systematic diagnostic framework covering watering stress, fungal spots, bacterial blights, and soil pH imbalances across garden ornamental and edible crops.",
        "url": "https://edis.ifas.ufl.edu/publication/EP052",
        "source_name": "UF / IFAS Extension",
        "source_quality_tier": "university_extension",
        "published_date": "2024",
        "tags": ["plant", "general", "care", "leaf spots", "watering", "identify", "understand"],
    },
]


class WebResourceSearchEngine:
    """Discovers authoritative university extension, government, and scientific web guides."""

    def search(
        self, plant_name: str, disease_name: Optional[str], query: str, max_results: int = 4
    ) -> list[DiscoveredWebResource]:
        """Search authoritative extension and institutional web resources."""
        plant_clean = (plant_name or "").lower().strip()
        disease_clean = (disease_name or "").lower().strip()
        query_tokens = set(re.findall(r'\w+', query.lower()))

        scored_matches = []
        for entry in AUTHORITATIVE_WEB_REPOSITORY:
            score = 0
            tags = set(entry["tags"])

            if plant_clean and plant_clean in tags:
                score += 40

            if disease_clean and any(d in disease_clean for d in tags):
                score += 50
            elif "general" in tags and not disease_clean:
                score += 30

            token_overlap = len(query_tokens.intersection(tags))
            score += token_overlap * 5

            if score > 20:
                res = DiscoveredWebResource(
                    title=entry["title"],
                    description=entry["description"],
                    url=entry["url"],
                    source_name=entry["source_name"],
                    published_date=entry["published_date"],
                    source_quality_tier=entry["source_quality_tier"],
                )
                scored_matches.append((score, res))

        scored_matches.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored_matches[:max_results]]
