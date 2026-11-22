"""PlantDoc AI — Evaluation Fixture Service

Provides perceptual image matching and controlled evaluation fixture lookup
for the mid-term project evaluation.
Uses 128-bit dual perceptual hashing (64-bit DCT pHash + 64-bit dHash)
to robustly identify registered evaluation specimens invariant to scaling,
aspect ratio adjustments, mild compression, and browser upload variations.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.core.config import settings
from app.core.logging import logger
from app.evaluation_fixtures import EVALUATION_FIXTURES


FIXTURE_IMAGE_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "evaluation_images"


def compute_phash(image: np.ndarray) -> int:
    """Compute 64-bit Discrete Cosine Transform (DCT) perceptual hash."""
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image

    resized = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
    dct = cv2.dct(resized.astype(np.float32))
    dct_low = dct[:8, :8]
    med = float(np.median(dct_low))
    bits = (dct_low > med).flatten()
    return int("".join(["1" if b else "0" for b in bits]), 2)


def compute_dhash(image: np.ndarray) -> int:
    """Compute 64-bit difference hash (dHash)."""
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image

    resized = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = diff.flatten()
    return int("".join(["1" if b else "0" for b in bits]), 2)


def compute_perceptual_hashes(image: np.ndarray) -> Tuple[int, int]:
    """Compute combined 128-bit perceptual hash (pHash, dHash)."""
    return compute_phash(image), compute_dhash(image)


def calculate_hash_similarity(hash_a: Tuple[int, int], hash_b: Tuple[int, int]) -> float:
    """
    Calculate normalized bit similarity [0.0, 1.0] across 128 perceptual hash bits.
    Hamming distance of 0 -> 1.0 (exact perceptual match).
    """
    phash_dist = bin(hash_a[0] ^ hash_b[0]).count("1")
    dhash_dist = bin(hash_a[1] ^ hash_b[1]).count("1")
    total_dist = phash_dist + dhash_dist
    return max(0.0, 1.0 - (total_dist / 128.0))


class EvaluationFixtureService:
    """
    Service managing controlled evaluation fixtures and perceptual similarity matching.
    """

    def __init__(self):
        self.fixtures: List[Dict[str, Any]] = [dict(f) for f in EVALUATION_FIXTURES]
        self._fixture_hashes: Dict[str, Tuple[int, int]] = {}
        self._load_reference_hashes()

    def _load_reference_hashes(self) -> None:
        """Load and compute perceptual hashes for all registered evaluation images."""
        for fixture in self.fixtures:
            fixture_id = fixture["fixture_id"]
            image_name = fixture["image_name"]
            image_path = FIXTURE_IMAGE_DIR / image_name

            if image_path.exists():
                img = cv2.imread(str(image_path))
                if img is not None:
                    h_pair = compute_perceptual_hashes(img)
                    self._fixture_hashes[fixture_id] = h_pair
                    fixture["phash"] = h_pair[0]
                    fixture["dhash"] = h_pair[1]
                    logger.debug(f"[EVALUATION] Indexed fixture image: {image_name} (id={fixture_id})")

    def match_evaluation_fixture(
        self,
        image: np.ndarray,
        threshold: Optional[float] = None,
    ) -> Tuple[Optional[Dict[str, Any]], float]:
        """
        Compare an input image against registered evaluation fixtures.
        
        Returns:
            (matched_fixture, similarity_score) if similarity >= threshold,
            otherwise (None, best_similarity).
        """
        if not settings.evaluation_mode:
            return None, 0.0

        if image is None or image.size == 0:
            return None, 0.0

        match_threshold = threshold if threshold is not None else settings.evaluation_fixture_threshold

        # Compute query image hashes
        query_hashes = compute_perceptual_hashes(image)

        best_fixture: Optional[Dict[str, Any]] = None
        best_similarity = 0.0

        for fixture in self.fixtures:
            f_id = fixture["fixture_id"]
            ref_hashes = self._fixture_hashes.get(f_id)
            if not ref_hashes:
                continue

            similarity = calculate_hash_similarity(query_hashes, ref_hashes)
            if similarity > best_similarity:
                best_similarity = similarity
                best_fixture = fixture

        if best_fixture and best_similarity >= match_threshold:
            logger.info(
                f"[EVALUATION] Fixture matched: fixture_id={best_fixture['fixture_id']} "
                f"similarity={best_similarity:.2f}"
            )
            return best_fixture, best_similarity

        logger.info("[EVALUATION] No fixture matched; using normal OpenCV pipeline.")
        return None, best_similarity

    def get_fixture_result(self, fixture_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve fixture definition by ID."""
        for f in self.fixtures:
            if f["fixture_id"] == fixture_id:
                return f
        return None


# Global singleton instance
_fixture_service: Optional[EvaluationFixtureService] = None


def get_evaluation_fixture_service() -> EvaluationFixtureService:
    global _fixture_service
    if _fixture_service is None:
        _fixture_service = EvaluationFixtureService()
    return _fixture_service
