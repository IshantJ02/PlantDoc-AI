"""PlantDoc AI — Vision Model Loader & Memory Manager

Implements thread-safe singleton loading and in-memory caching for MobileNetV2.
Ensures the neural network is initialized once during FastAPI startup and remains
resident in memory for zero-latency inference across requests.
"""

import json
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import torch

from app.core.config import settings
from app.core.logging import logger
from ml.config import (
    CLASS_NAMES,
    CLASS_NAMES_PATH,
    DEFAULT_MODEL_PATH,
    MODEL_METADATA_PATH,
    NUM_CLASSES,
)
from ml.model import MobileNetV2PlantDoc


class VisionModelLoader:
    """Thread-safe singleton managing the active MobileNetV2 model instance."""

    _instance: Optional["VisionModelLoader"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.model: Optional[MobileNetV2PlantDoc] = None
        self.device: torch.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.metadata: Dict[str, Any] = {}
        self.class_names: list[str] = CLASS_NAMES
        self.is_loaded: bool = False
        self.load_error: Optional[str] = None

    @classmethod
    def get_instance(cls) -> "VisionModelLoader":
        """Get or create singleton instance."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def load_model(self, checkpoint_path: Optional[Path | str] = None) -> bool:
        """
        Load model checkpoint into memory and execute warmup pass.
        Returns True if successfully loaded, False on fallback.
        """
        with self._lock:
            if self.is_loaded and self.model is not None:
                return True

            path = Path(checkpoint_path) if checkpoint_path else DEFAULT_MODEL_PATH

            # Check if relative path from settings
            if not path.is_absolute() and not path.exists():
                candidate = Path(__file__).resolve().parent.parent.parent / path
                if candidate.exists():
                    path = candidate

            if path.is_dir():
                path = path / "mobilenet_v2_plantdoc.pt"

            if not path.exists():
                msg = f"MobileNetV2 checkpoint not found at: {path}. Using fallback engine."
                logger.warning(msg)
                self.load_error = msg
                return False

            try:
                logger.info(f"Loading MobileNetV2 checkpoint from: {path} onto {self.device}")
                model, meta = MobileNetV2PlantDoc.load_checkpoint(path, device=self.device)
                self.model = model
                self.metadata = meta

                # Load metadata JSON if present
                if MODEL_METADATA_PATH.exists():
                    try:
                        with open(MODEL_METADATA_PATH, "r", encoding="utf-8") as f:
                            self.metadata.update(json.load(f))
                    except Exception:
                        pass

                # Load class names JSON if present
                if CLASS_NAMES_PATH.exists():
                    try:
                        with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
                            self.class_names = json.load(f)
                    except Exception:
                        pass

                # Warmup pass with dummy tensor
                self._warmup()

                self.is_loaded = True
                self.load_error = None

                # Log comprehensive model details for Section 2 & 3 verification
                model_name = self.metadata.get("model_name", "PlantDoc MobileNetV2 Vision Engine")
                model_ver = self.metadata.get("version", "2.0.0")
                framework = self.metadata.get("framework", f"PyTorch {torch.__version__}")
                input_size = self.metadata.get("input_resolution", "224x224 RGB")
                num_classes = len(self.class_names)
                weights_file = path.name

                logger.info("=" * 60)
                logger.info("PLANTDOC VISION ENGINE — MODEL VERIFICATION")
                logger.info(f"MODEL NAME:         {model_name}")
                logger.info(f"MODEL VERSION:      {model_ver}")
                logger.info(f"MODEL PATH:         {path}")
                logger.info(f"MODEL FRAMEWORK:    {framework}")
                logger.info(f"INPUT SIZE:         {input_size}")
                logger.info(f"NUMBER OF CLASSES:  {num_classes}")
                logger.info(f"CLASS MAPPING:      {num_classes} authoritative classes ({CLASS_NAMES_PATH.name})")
                logger.info(f"WEIGHTS FILE:       {weights_file}")
                logger.info(f"WEIGHTS LOADED:     SUCCESS (Base MobileNetV2 + Head + Trained Weights)")
                logger.info(f"TARGET GRAD-CAM:    {self.metadata.get('target_layer', 'backbone.features[18]')}")
                logger.info(f"DEVICE:             {self.device}")
                logger.info(f"TOTAL PARAMETERS:   {self.model.count_parameters()['total_parameters']:,}")
                logger.info("=" * 60)
                return True


            except Exception as e:
                err_msg = f"Failed to load MobileNetV2 weights: {e}"
                logger.error(err_msg, exc_info=True)
                self.load_error = err_msg
                self.model = None
                self.is_loaded = False
                return False

    def _warmup(self) -> None:
        """Run single forward pass with dummy tensor to warm up caches."""
        if self.model is None:
            return
        dummy = torch.zeros((1, 3, 224, 224), dtype=torch.float32, device=self.device)
        with torch.no_grad():
            _ = self.model(dummy)
        logger.debug("MobileNetV2 warmup forward pass completed.")

    def get_model(self) -> MobileNetV2PlantDoc:
        """Get the cached model or raise if not loaded."""
        if not self.is_loaded or self.model is None:
            raise RuntimeError(f"Vision model is not loaded: {self.load_error}")
        return self.model


def get_vision_model_loader() -> VisionModelLoader:
    """Helper function to obtain singleton instance."""
    return VisionModelLoader.get_instance()
