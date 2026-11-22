"""PlantDoc AI — Plant Region Engine

Identifies and extracts the relevant plant region from an image
that may contain background, people, or other objects.

Uses OpenCV GrabCut algorithm combined with green-based initial mask
to isolate the dominant plant region.
"""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class PlantRegion:
    """Result of plant region extraction."""
    roi: np.ndarray             # Cropped plant region
    mask: np.ndarray            # Binary mask of plant area
    bbox: tuple[int, int, int, int]  # (x, y, w, h) bounding box
    region_confidence: float    # How confident we are in the extraction
    plant_area_ratio: float     # Ratio of plant pixels to total image
    original_size: tuple[int, int]  # (height, width) of original


class PlantRegionEngine:
    """
    Extracts the dominant plant region from an image.

    Pipeline:
    1. Generate initial mask from green/brown color ranges
    2. Apply GrabCut for refined segmentation
    3. Find largest contour as plant region
    4. Extract bounding box ROI
    """

    MIN_PLANT_RATIO = 0.02  # Minimum 2% of image should be plant

    def extract(self, image: np.ndarray) -> PlantRegion:
        """Extract the dominant plant region from the image."""
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        h, w = image.shape[:2]

        # Generate initial mask from plant-like colors
        initial_mask = self._generate_initial_mask(image)

        # Refine with GrabCut (if image is not too large)
        if h * w < 1_500_000:  # Skip GrabCut for very large images
            refined_mask = self._refine_with_grabcut(image, initial_mask)
        else:
            refined_mask = initial_mask

        # Find dominant plant region
        bbox, contour_mask = self._find_dominant_region(refined_mask, h, w)

        if bbox is None:
            # Fallback: use the whole image
            bbox = (0, 0, w, h)
            contour_mask = np.ones((h, w), dtype=np.uint8) * 255

        x, y, bw, bh = bbox

        # Add padding (10% on each side)
        pad_x = int(bw * 0.10)
        pad_y = int(bh * 0.10)
        x = max(0, x - pad_x)
        y = max(0, y - pad_y)
        bw = min(w - x, bw + 2 * pad_x)
        bh = min(h - y, bh + 2 * pad_y)

        # Extract ROI
        roi = image[y:y + bh, x:x + bw].copy()

        # Calculate metrics
        plant_pixels = float(np.sum(contour_mask > 0))
        total_pixels = float(h * w)
        plant_area_ratio = plant_pixels / total_pixels

        # Confidence based on how clean the extraction is
        region_confidence = min(plant_area_ratio / 0.15, 1.0) * 0.7
        if plant_area_ratio > 0.05:
            region_confidence += 0.3

        return PlantRegion(
            roi=roi,
            mask=contour_mask,
            bbox=(x, y, bw, bh),
            region_confidence=round(float(region_confidence), 4),
            plant_area_ratio=round(float(plant_area_ratio), 4),
            original_size=(h, w),
        )

    def _generate_initial_mask(self, image: np.ndarray) -> np.ndarray:
        """Create an initial mask based on plant-like colors."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # Green vegetation
        green_mask = cv2.inRange(hsv, np.array([25, 25, 25]), np.array([95, 255, 255]))

        # Brown/yellow (diseased leaves, bark)
        brown_mask = cv2.inRange(hsv, np.array([8, 30, 30]), np.array([30, 255, 220]))

        # Dark green (shadows on leaves)
        dark_green = cv2.inRange(hsv, np.array([25, 15, 10]), np.array([95, 255, 100]))

        # Combine
        combined = cv2.bitwise_or(green_mask, brown_mask)
        combined = cv2.bitwise_or(combined, dark_green)

        # Morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
        combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)

        return combined

    def _refine_with_grabcut(
        self, image: np.ndarray, initial_mask: np.ndarray
    ) -> np.ndarray:
        """Refine the mask using GrabCut algorithm."""
        h, w = image.shape[:2]

        # Convert initial mask to GrabCut format
        gc_mask = np.zeros((h, w), dtype=np.uint8)
        gc_mask[:] = cv2.GC_PR_BGD  # Probable background
        gc_mask[initial_mask > 0] = cv2.GC_PR_FGD  # Probable foreground

        # Strong foreground: center of plant-colored regions
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        eroded = cv2.erode(initial_mask, kernel, iterations=2)
        gc_mask[eroded > 0] = cv2.GC_FGD  # Definite foreground

        # Check if we have enough foreground
        fg_count = np.sum((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD))
        if fg_count < 100:
            return initial_mask

        try:
            bgd_model = np.zeros((1, 65), np.float64)
            fgd_model = np.zeros((1, 65), np.float64)
            cv2.grabCut(
                image, gc_mask, None,
                bgd_model, fgd_model,
                iterCount=3,
                mode=cv2.GC_INIT_WITH_MASK,
            )
            result_mask = np.where(
                (gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD),
                255, 0
            ).astype(np.uint8)
            return result_mask
        except cv2.error:
            # GrabCut can fail on certain images
            return initial_mask

    def _find_dominant_region(
        self, mask: np.ndarray, h: int, w: int
    ) -> tuple[tuple[int, int, int, int] | None, np.ndarray]:
        """Find the largest connected plant region."""
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if not contours:
            return None, mask

        # Find largest contour
        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)

        # Check minimum size
        if area < self.MIN_PLANT_RATIO * h * w:
            # Try combining top contours
            contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
            combined_mask = np.zeros((h, w), dtype=np.uint8)
            for c in contours:
                cv2.drawContours(combined_mask, [c], -1, 255, -1)

            # Get bounding rect of combined
            non_zero = cv2.findNonZero(combined_mask)
            if non_zero is not None:
                bbox = cv2.boundingRect(non_zero)
                return bbox, combined_mask
            return None, mask

        # Create mask from largest contour
        contour_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.drawContours(contour_mask, [largest], -1, 255, -1)

        bbox = cv2.boundingRect(largest)
        return bbox, contour_mask
