"""PlantDoc AI — MobileNetV2 Grad-CAM Engine

Implements Gradient-weighted Class Activation Mapping (Grad-CAM) directly from
MobileNetV2's final convolutional layer activations.
Produces authentic visual explainability heatmaps and overlays.
"""

from typing import Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class GradCAM:
    """
    Grad-CAM implementation for convolutional neural networks.

    Hooks into the final convolutional layer of MobileNetV2,
    extracts feature activations and gradients, and computes
    class activation heatmaps highlighting regions supporting the prediction.
    """

    def __init__(self, model: nn.Module, target_layer: Optional[nn.Module] = None):
        self.model = model
        self.model.eval()

        # If target layer not specified, detect from MobileNetV2 features
        if target_layer is None:
            if hasattr(model, "get_target_layer"):
                self.target_layer = model.get_target_layer()
            elif hasattr(model, "backbone") and hasattr(model.backbone, "features"):
                self.target_layer = model.backbone.features[-1]
            elif hasattr(model, "features"):
                self.target_layer = model.features[-1]
            else:
                raise ValueError("Could not automatically identify target convolutional layer.")
        else:
            self.target_layer = target_layer

        self.activations: Optional[torch.Tensor] = None
        self.gradients: Optional[torch.Tensor] = None
        self._hooks = []
        self._register_hooks()

    def _register_hooks(self) -> None:
        """Register forward and backward hooks on the target layer."""
        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()

        self._hooks.append(self.target_layer.register_forward_hook(forward_hook))
        self._hooks.append(self.target_layer.register_full_backward_hook(backward_hook))

    def remove_hooks(self) -> None:
        """Remove hooks to prevent memory leaks."""
        for hook in self._hooks:
            hook.remove()
        self._hooks.clear()

    def generate(
        self,
        input_tensor: torch.Tensor,
        target_class_idx: Optional[int] = None,
    ) -> Tuple[np.ndarray, int, float]:
        """
        Generate raw Grad-CAM heatmap for an input tensor.

        Args:
            input_tensor: Shape (1, 3, H, W) normalized tensor
            target_class_idx: Index of class to explain (if None, uses top-1 predicted class)

        Returns:
            Tuple of (raw_heatmap_float32, predicted_class_idx, confidence)
        """
        self.model.zero_grad()

        # Forward pass
        logits = self.model(input_tensor)
        probabilities = F.softmax(logits, dim=1)

        if target_class_idx is None:
            target_class_idx = int(torch.argmax(probabilities, dim=1).item())

        confidence = float(probabilities[0, target_class_idx].item())

        # Backward pass on the target class score
        score = logits[0, target_class_idx]
        score.backward(retain_graph=True)

        if self.gradients is None or self.activations is None:
            raise RuntimeError("Gradients or activations were not captured by hooks.")

        # Global average pooling of gradients -> channel weights alpha_k
        # Gradients: (1, C, H, W)
        weights = torch.mean(self.gradients, dim=(2, 3), keepdim=True)  # (1, C, 1, 1)

        # Weighted combination of activation maps
        cam = torch.sum(weights * self.activations, dim=1, keepdim=True)  # (1, 1, H, W)

        # Apply ReLU to focus on features that have a POSITIVE influence
        cam = F.relu(cam)

        # Normalize between 0 and 1
        cam_np = cam.squeeze().cpu().numpy()
        cam_min, cam_max = cam_np.min(), cam_np.max()
        if cam_max > cam_min:
            cam_np = (cam_np - cam_min) / (cam_max - cam_min)
        else:
            cam_np = np.zeros_like(cam_np)

        return cam_np, target_class_idx, confidence

    def generate_overlay(
        self,
        original_bgr: np.ndarray,
        input_tensor: torch.Tensor,
        target_class_idx: Optional[int] = None,
        alpha: float = 0.55,
        colormap: int = cv2.COLORMAP_JET,
    ) -> Tuple[np.ndarray, np.ndarray, int, float]:
        """
        Generate resized heatmap and colored overlay on the original BGR image.

        Args:
            original_bgr: Original image in BGR format (H, W, 3)
            input_tensor: Normalized tensor (1, 3, 224, 224)
            target_class_idx: Class index to explain
            alpha: Heatmap blend opacity (0.0 to 1.0)
            colormap: OpenCV colormap constant

        Returns:
            Tuple of:
                - heatmap_grayscale (uint8, 0-255, original image dimensions)
                - overlay_bgr (uint8, original image dimensions with heatmap blended)
                - predicted_class_idx
                - confidence
        """
        raw_cam, pred_idx, conf = self.generate(input_tensor, target_class_idx)

        h, w = original_bgr.shape[:2]
        # Resize CAM to match original image size
        resized_cam = cv2.resize(raw_cam, (w, h), interpolation=cv2.INTER_LINEAR)

        # Convert to uint8 (0-255)
        heatmap_uint8 = np.uint8(255 * resized_cam)

        # Apply colormap
        colored_heatmap = cv2.applyColorMap(heatmap_uint8, colormap)

        # Blend with original image
        overlay = cv2.addWeighted(original_bgr, 1.0 - alpha, colored_heatmap, alpha, 0)

        return heatmap_uint8, overlay, pred_idx, conf
