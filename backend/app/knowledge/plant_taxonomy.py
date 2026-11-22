"""PlantDoc AI — Plant Taxonomy Database

Curated plant profiles for general identification.
Each profile contains visual feature expectations that the
PlantIdentifier uses for matching.

This covers:
1. The 7 supported disease-model crops
2. ~20 additional common plants for general identification
"""

from dataclasses import dataclass, field


@dataclass
class PlantTaxonomy:
    """A plant profile with taxonomy and visual features."""
    common_name: str
    scientific_name: str
    family: str
    genus: str
    plant_type: str  # leaf, flower, fruit, tree, shrub, herb, crop
    aliases: list[str] = field(default_factory=list)
    description: str = ""

    # Visual feature expectations for matching
    dominant_color: str = "green"  # green, brown, red, mixed
    has_visible_veins: bool = True
    typical_aspect_ratio: float | None = None  # leaf w/h ratio
    typical_saturation: float | None = None    # 0-255

    # Disease model support
    disease_model_supported: bool = False


# ============================================
# Supported crops (disease analysis available)
# ============================================

SUPPORTED_CROPS = [
    PlantTaxonomy(
        common_name="Tomato",
        scientific_name="Solanum lycopersicum",
        family="Solanaceae",
        genus="Solanum",
        plant_type="crop",
        aliases=["cherry tomato", "tomato plant", "tomato leaf"],
        description="Widely cultivated edible fruit/vegetable crop of the nightshade family.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.85,
        typical_saturation=100.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Potato",
        scientific_name="Solanum tuberosum",
        family="Solanaceae",
        genus="Solanum",
        plant_type="crop",
        aliases=["potato plant", "potato leaf"],
        description="Starchy tuber crop from the nightshade family.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.7,
        typical_saturation=90.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Rice",
        scientific_name="Oryza sativa",
        family="Poaceae",
        genus="Oryza",
        plant_type="crop",
        aliases=["rice plant", "paddy", "rice leaf"],
        description="Cereal grain and staple food crop.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=5.0,
        typical_saturation=80.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Maize",
        scientific_name="Zea mays",
        family="Poaceae",
        genus="Zea",
        plant_type="crop",
        aliases=["corn", "maize plant", "corn plant", "maize leaf"],
        description="Major cereal crop with broad, elongated leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=4.0,
        typical_saturation=95.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Wheat",
        scientific_name="Triticum aestivum",
        family="Poaceae",
        genus="Triticum",
        plant_type="crop",
        aliases=["wheat plant", "wheat grass", "wheat leaf"],
        description="Major cereal grain crop with narrow blade-like leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=8.0,
        typical_saturation=75.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Apple",
        scientific_name="Malus domestica",
        family="Rosaceae",
        genus="Malus",
        plant_type="tree",
        aliases=["apple tree", "apple leaf"],
        description="Deciduous fruit tree with serrated, oval leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.8,
        typical_saturation=85.0,
        disease_model_supported=True,
    ),
    PlantTaxonomy(
        common_name="Grape",
        scientific_name="Vitis vinifera",
        family="Vitaceae",
        genus="Vitis",
        plant_type="crop",
        aliases=["grapevine", "grape leaf", "vine"],
        description="Woody climbing vine with palmate, lobed leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=1.0,
        typical_saturation=90.0,
        disease_model_supported=True,
    ),
]

# ============================================
# Additional plants (identification only)
# ============================================

ADDITIONAL_PLANTS = [
    PlantTaxonomy(
        common_name="Rose",
        scientific_name="Rosa spp.",
        family="Rosaceae",
        genus="Rosa",
        plant_type="flower",
        aliases=["rose bush", "rose flower"],
        description="Woody perennial flowering plant of the genus Rosa.",
        dominant_color="red",
        has_visible_veins=True,
        typical_aspect_ratio=0.9,
        typical_saturation=130.0,
    ),
    PlantTaxonomy(
        common_name="Mango",
        scientific_name="Mangifera indica",
        family="Anacardiaceae",
        genus="Mangifera",
        plant_type="tree",
        aliases=["mango tree", "mango leaf"],
        description="Large tropical fruit tree with elongated, leathery leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=3.5,
        typical_saturation=85.0,
    ),
    PlantTaxonomy(
        common_name="Banana",
        scientific_name="Musa spp.",
        family="Musaceae",
        genus="Musa",
        plant_type="tree",
        aliases=["banana plant", "banana tree", "banana leaf"],
        description="Large herbaceous plant with very broad, elongated leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=3.0,
        typical_saturation=90.0,
    ),
    PlantTaxonomy(
        common_name="Sunflower",
        scientific_name="Helianthus annuus",
        family="Asteraceae",
        genus="Helianthus",
        plant_type="flower",
        aliases=["sunflower plant"],
        description="Annual plant with large composite flower heads.",
        dominant_color="mixed",
        has_visible_veins=True,
        typical_aspect_ratio=1.0,
        typical_saturation=120.0,
    ),
    PlantTaxonomy(
        common_name="Neem",
        scientific_name="Azadirachta indica",
        family="Meliaceae",
        genus="Azadirachta",
        plant_type="tree",
        aliases=["neem tree", "neem leaf", "margosa"],
        description="Tropical evergreen tree with compound pinnate leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=2.0,
        typical_saturation=70.0,
    ),
    PlantTaxonomy(
        common_name="Coconut",
        scientific_name="Cocos nucifera",
        family="Arecaceae",
        genus="Cocos",
        plant_type="tree",
        aliases=["coconut palm", "coconut tree"],
        description="Tropical palm tree with long pinnate fronds.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=10.0,
        typical_saturation=80.0,
    ),
    PlantTaxonomy(
        common_name="Tulsi",
        scientific_name="Ocimum tenuiflorum",
        family="Lamiaceae",
        genus="Ocimum",
        plant_type="herb",
        aliases=["holy basil", "basil"],
        description="Aromatic perennial herb sacred in Hindu tradition.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.6,
        typical_saturation=75.0,
    ),
    PlantTaxonomy(
        common_name="Jasmine",
        scientific_name="Jasminum spp.",
        family="Oleaceae",
        genus="Jasminum",
        plant_type="flower",
        aliases=["jasmine plant", "mogra"],
        description="Climbing or trailing shrub with fragrant white flowers.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.8,
        typical_saturation=65.0,
    ),
    PlantTaxonomy(
        common_name="Cactus",
        scientific_name="Cactaceae spp.",
        family="Cactaceae",
        genus="Various",
        plant_type="plant",
        aliases=["succulent"],
        description="Spiny succulent plant adapted to arid environments.",
        dominant_color="green",
        has_visible_veins=False,
        typical_aspect_ratio=0.5,
        typical_saturation=55.0,
    ),
    PlantTaxonomy(
        common_name="Orchid",
        scientific_name="Orchidaceae spp.",
        family="Orchidaceae",
        genus="Various",
        plant_type="flower",
        aliases=["orchid plant"],
        description="Diverse flowering plant family with distinctive blooms.",
        dominant_color="mixed",
        has_visible_veins=True,
        typical_aspect_ratio=0.7,
        typical_saturation=110.0,
    ),
    PlantTaxonomy(
        common_name="Pepper",
        scientific_name="Capsicum annuum",
        family="Solanaceae",
        genus="Capsicum",
        plant_type="crop",
        aliases=["bell pepper", "chili pepper", "chilli"],
        description="Fruit-bearing plant of the nightshade family.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.8,
        typical_saturation=100.0,
    ),
    PlantTaxonomy(
        common_name="Cotton",
        scientific_name="Gossypium spp.",
        family="Malvaceae",
        genus="Gossypium",
        plant_type="crop",
        aliases=["cotton plant"],
        description="Fiber crop with distinctive palmate leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=1.0,
        typical_saturation=85.0,
    ),
    PlantTaxonomy(
        common_name="Soybean",
        scientific_name="Glycine max",
        family="Fabaceae",
        genus="Glycine",
        plant_type="crop",
        aliases=["soy", "soya"],
        description="Leguminous crop with trifoliate leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=0.9,
        typical_saturation=85.0,
    ),
    PlantTaxonomy(
        common_name="Citrus",
        scientific_name="Citrus spp.",
        family="Rutaceae",
        genus="Citrus",
        plant_type="tree",
        aliases=["orange tree", "lemon tree", "lime tree"],
        description="Evergreen fruit tree with glossy, aromatic leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=2.5,
        typical_saturation=90.0,
    ),
    PlantTaxonomy(
        common_name="Tea",
        scientific_name="Camellia sinensis",
        family="Theaceae",
        genus="Camellia",
        plant_type="shrub",
        aliases=["tea plant", "tea bush"],
        description="Evergreen shrub cultivated for its leaves.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=2.0,
        typical_saturation=80.0,
    ),
    PlantTaxonomy(
        common_name="Bamboo",
        scientific_name="Bambusoideae spp.",
        family="Poaceae",
        genus="Various",
        plant_type="tree",
        aliases=["bamboo plant"],
        description="Fast-growing grass family plant with woody stems.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=8.0,
        typical_saturation=70.0,
    ),
    PlantTaxonomy(
        common_name="Cucumber",
        scientific_name="Cucumis sativus",
        family="Cucurbitaceae",
        genus="Cucumis",
        plant_type="crop",
        aliases=["cucumber plant", "cucumber vine", "cucumber leaf"],
        description="Widely cultivated creeping vine plant in the Cucurbitaceae gourd family.",
        dominant_color="green",
        has_visible_veins=True,
        typical_aspect_ratio=1.1,
        typical_saturation=80.0,
        disease_model_supported=False,
    ),
]

# Combined list
PLANT_PROFILES: list[PlantTaxonomy] = SUPPORTED_CROPS + ADDITIONAL_PLANTS
