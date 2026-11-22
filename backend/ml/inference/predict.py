"""PlantDoc AI — MobileNetV2 Standalone Inference Engine

Performs classification and optional Grad-CAM explainability for an arbitrary image.
Can be run from the command line:
python -m ml.inference.predict --image path/to/leaf.jpg
"""

import argparse
import json
from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from ml.config import (
    CLASS_NAMES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_MODEL_PATH,
    parse_class_label,
)
from ml.dataset import get_val_transforms
from ml.explainability.gradcam import GradCAM
from ml.model import MobileNetV2PlantDoc


def predict_single_image(
    image_path: Path | str,
    model_path: Path | str = DEFAULT_MODEL_PATH,
    save_gradcam: bool = True,
    output_dir: Path | str | None = None,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> Dict[str, Any]:
    """Run MobileNetV2 prediction and Grad-CAM on a single image."""
    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found at: {image_path}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, metadata = MobileNetV2PlantDoc.load_checkpoint(model_path, device=device)
    model.eval()

    # Load and transform image
    pil_image = Image.open(image_path).convert("RGB")
    transform = get_val_transforms()
    input_tensor = transform(pil_image).unsqueeze(0).to(device)

    # Inference
    with torch.no_grad():
        logits = model(input_tensor)
        probs = F.softmax(logits, dim=1).squeeze().cpu().numpy()

    # Sort probabilities
    top_indices = np.argsort(probs)[::-1]
    top1_idx = int(top_indices[0])
    top1_conf = float(probs[top1_idx])
    top1_class = CLASS_NAMES[top1_idx]

    crop_name, disease_name = parse_class_label(top1_class)

    # Top-K alternatives
    alternatives = []
    for idx in top_indices[1:4]:
        c_name, d_name = parse_class_label(CLASS_NAMES[idx])
        alternatives.append({
            "class_name": CLASS_NAMES[idx],
            "crop": c_name,
            "disease": d_name,
            "confidence": round(float(probs[idx]), 4),
        })

    # Status assessment based on threshold
    if top1_conf >= confidence_threshold:
        status = "confident"
        status_message = "The model produced a high-confidence diagnostic classification."
    elif top1_conf >= 0.40:
        status = "uncertain"
        status_message = "Prediction is below the confidence threshold. Further inspection recommended."
    else:
        status = "unknown"
        status_message = "The condition could not be reliably determined from this image."

    # Grad-CAM Generation
    gradcam_output_path = None
    if save_gradcam:
        try:
            bgr_image = cv2.imread(str(image_path))
            if bgr_image is not None:
                gradcam = GradCAM(model)
                _, overlay, _, _ = gradcam.generate_overlay(bgr_image, input_tensor, target_class_idx=top1_idx)
                gradcam.remove_hooks()

                out_folder = Path(output_dir) if output_dir else image_path.parent
                out_folder.mkdir(parents=True, exist_ok=True)
                gradcam_output_path = str(out_folder / f"{image_path.stem}_gradcam.jpg")
                cv2.imwrite(gradcam_output_path, overlay)
        except Exception as e:
            print(f"Warning: Grad-CAM generation failed: {e}")

    result = {
        "status": status,
        "status_message": status_message,
        "prediction": {
            "class_name": top1_class,
            "crop": crop_name,
            "disease": disease_name,
            "confidence": round(top1_conf, 4),
        },
        "alternatives": alternatives,
        "model": {
            "name": "PlantDoc MobileNetV2",
            "version": "1.0.0",
            "device": str(device),
        },
        "evidence": {
            "gradcam_path": gradcam_output_path,
        },
    }
    return result


def main():
    parser = argparse.ArgumentParser(description="Predict plant disease from image")
    parser.add_argument("--image", type=str, required=True, help="Path to input image")
    parser.add_argument("--model-path", type=str, default=str(DEFAULT_MODEL_PATH), help="Model checkpoint path")
    parser.add_argument("--no-gradcam", action="store_true", help="Disable Grad-CAM overlay")
    parser.add_argument("--threshold", type=float, default=DEFAULT_CONFIDENCE_THRESHOLD, help="Confidence threshold")
    args = parser.parse_args()

    result = predict_single_image(
        image_path=args.image,
        model_path=args.model_path,
        save_gradcam=not args.no_gradcam,
        confidence_threshold=args.threshold,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
