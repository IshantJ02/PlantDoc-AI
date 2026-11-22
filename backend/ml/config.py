"""PlantDoc AI — ML Configuration

Centralized configuration for MobileNetV2 training, evaluation, and inference.
Defines the 33 standardized crop-disease classes aligned with the botanical database.
"""

from pathlib import Path
from typing import List

# Base directory for ML artifacts
ML_ROOT = Path(__file__).resolve().parent
CHECKPOINT_DIR = ML_ROOT / "checkpoints"
DATASET_DIR = ML_ROOT / "datasets"
EVALUATION_DIR = ML_ROOT / "evaluation_results"

# Ensure directories exist
CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
DATASET_DIR.mkdir(parents=True, exist_ok=True)
EVALUATION_DIR.mkdir(parents=True, exist_ok=True)

# Model paths
DEFAULT_MODEL_PATH = CHECKPOINT_DIR / "mobilenet_v2_plantdoc.pt"
MODEL_METADATA_PATH = CHECKPOINT_DIR / "model_version.json"
CLASS_NAMES_PATH = CHECKPOINT_DIR / "class_names.json"

# Image and Preprocessing
IMAGE_SIZE = 224
IMAGE_MEAN = [0.485, 0.456, 0.406]  # ImageNet standard
IMAGE_STD = [0.229, 0.224, 0.225]

# Inference Thresholds
DEFAULT_CONFIDENCE_THRESHOLD = 0.70
HIGH_CONFIDENCE_THRESHOLD = 0.80
MEDIUM_CONFIDENCE_THRESHOLD = 0.55
LOW_CONFIDENCE_THRESHOLD = 0.35

# Training Hyperparameters
BATCH_SIZE = 16
NUM_WORKERS = 0  # 0 for Windows compatibility
PHASE1_EPOCHS = 5
PHASE1_LR = 1e-3
PHASE2_EPOCHS = 5
PHASE2_LR = 1e-4
WEIGHT_DECAY = 1e-4
LABEL_SMOOTHING = 0.1

# Dataset Splits
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15
RANDOM_SEED = 42

def _load_class_metadata() -> tuple[list[str], dict[str, dict]]:
    """Load authoritative class metadata from class_names.json."""
    if CLASS_NAMES_PATH.exists():
        import json
        with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            # Form: {"0": {"index": 0, "class_name": "...", "plant": "...", "disease": "...", "is_healthy": ...}}
            sorted_indices = sorted(data.keys(), key=lambda x: int(x))
            names = [data[k]["class_name"] for k in sorted_indices]
            return names, data
        elif isinstance(data, list):
            names = data
            mapping = {str(i): {"index": i, "class_name": n} for i, n in enumerate(names)}
            return names, mapping

    # Fallback default 38 classes
    fallback_names = [
        "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust", "Apple___healthy",
        "Blueberry___healthy", "Cherry_(including_sour)___Powdery_mildew", "Cherry_(including_sour)___healthy",
        "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn_(maize)___Common_rust_",
        "Corn_(maize)___Northern_Leaf_Blight", "Corn_(maize)___healthy", "Grape___Black_rot",
        "Grape___Esca_(Black_Measles)", "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)", "Grape___healthy",
        "Orange___Haunglongbing_(Citrus_greening)", "Peach___Bacterial_spot", "Peach___healthy",
        "Pepper,_bell___Bacterial_spot", "Pepper,_bell___healthy", "Potato___Early_blight",
        "Potato___Late_blight", "Potato___healthy", "Raspberry___healthy", "Soybean___healthy",
        "Squash___Powdery_mildew", "Strawberry___Leaf_scorch", "Strawberry___healthy",
        "Tomato___Bacterial_spot", "Tomato___Early_blight", "Tomato___Late_blight", "Tomato___Leaf_Mold",
        "Tomato___Septoria_leaf_spot", "Tomato___Spider_mites Two-spotted_spider_mite",
        "Tomato___Target_Spot", "Tomato___Tomato_mosaic_virus", "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
        "Tomato___healthy",
    ]
    return fallback_names, {str(i): {"index": i, "class_name": n} for i, n in enumerate(fallback_names)}


CLASS_NAMES, CLASS_METADATA = _load_class_metadata()
NUM_CLASSES = len(CLASS_NAMES)
CLASS_TO_IDX = {name: i for i, name in enumerate(CLASS_NAMES)}
IDX_TO_CLASS = {i: name for i, name in enumerate(CLASS_NAMES)}


def parse_class_label(class_name: str) -> tuple[str, str]:
    """
    Parse authoritative class label into normalized (Crop, Disease) tuple.
    Aligns directly with database Crop and Disease entity records.
    """
    if "___" in class_name:
        parts = class_name.split("___", 1)
        raw_crop, raw_disease = parts[0], parts[1]

        # Crop mapping
        raw_crop_lower = raw_crop.lower()
        if "corn" in raw_crop_lower or "maize" in raw_crop_lower:
            crop = "Maize"
        elif "pepper" in raw_crop_lower:
            crop = "Pepper"
        elif "cherry" in raw_crop_lower:
            crop = "Cherry"
        else:
            crop = raw_crop.replace("_", " ").strip().title()

        # Disease mapping
        disease_lower = raw_disease.lower().replace("_", " ")
        if "healthy" in disease_lower:
            disease = "Healthy"
        elif "mosaic" in disease_lower:
            disease = "Mosaic Virus"
        elif "yellow leaf curl" in disease_lower:
            disease = "Yellow Leaf Curl Virus"
        elif "spider mite" in disease_lower:
            disease = "Spider Mites"
        elif "early blight" in disease_lower:
            disease = "Early Blight"
        elif "late blight" in disease_lower:
            disease = "Late Blight"
        elif "leaf mold" in disease_lower:
            disease = "Leaf Mold"
        elif "septoria" in disease_lower:
            disease = "Septoria Leaf Spot"
        elif "bacterial spot" in disease_lower:
            disease = "Bacterial Spot"
        elif "target spot" in disease_lower:
            disease = "Target Spot"
        elif "apple scab" in disease_lower:
            disease = "Apple Scab"
        elif "black rot" in disease_lower:
            disease = "Black Rot"
        elif "cedar apple rust" in disease_lower:
            disease = "Cedar Apple Rust"
        elif "black measles" in disease_lower or "esca" in disease_lower:
            disease = "Black Measles"
        elif "leaf blight" in disease_lower or "isariopsis" in disease_lower:
            disease = "Leaf Blight"
        elif "common rust" in disease_lower:
            disease = "Common Rust"
        elif "gray leaf spot" in disease_lower or "cercospora" in disease_lower:
            disease = "Gray Leaf Spot"
        elif "northern leaf blight" in disease_lower:
            disease = "Northern Leaf Blight"
        elif "leaf scorch" in disease_lower:
            disease = "Leaf Scorch"
        elif "powdery mildew" in disease_lower:
            disease = "Powdery Mildew"
        elif "citrus greening" in disease_lower or "haunglongbing" in disease_lower:
            disease = "Citrus Greening"
        else:
            disease = raw_disease.replace("_", " ").strip().title()

        return crop, disease

    return "Unknown", class_name

